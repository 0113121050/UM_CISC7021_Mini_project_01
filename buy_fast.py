import requests
import time
import json
from tenacity import retry, stop_after_attempt, wait_random
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# -------------------------- 全局基础配置（关键参数可调整）--------------------------
BASE_URL = "http://10.113.178.219:5000"
USER_EMAIL = "test@um.edu.mo"
USER_PASSWORD = "test"

with open('target_products.json', 'r', encoding='utf-8') as f:
    TARGET_PRODUCTS = json.load(f)

# --- 抢购策略参数 ---
QUANTITY_PER_ATTEMPT = 1  # 每次尝试购买的数量
THREAD_POOL_SIZE = min(len(TARGET_PRODUCTS), 300)  # 每个线程监听一个商品
TOTAL_PURCHASE_DURATION = 1000  # 总抢购时长
PRICE_THRESHOLD_MULTIPLIER = 1. # 当前价格低于原价的这个比例时才下单（例如0.95表示价格低于原价95%时下单）


PRINT_LOCK = threading.Lock()  # 打印锁，避免多线程打印混乱


# -------------------------- 1. 核心工具函数 --------------------------
def get_headers(auth_token=None):
    """生成请求头（关闭连接池，降低延迟）"""
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip, deflate",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Cache-Control": "no-cache",
        "Connection": "close",  # 关键：关闭连接池复用，减少延迟
        "Content-Type": "application/json",
        "Host": BASE_URL.replace("http://", ""),
        "Origin": BASE_URL,
        "Pragma": "no-cache",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0"
    }
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
    return headers


# -------------------------- 2. 登录模块 --------------------------
def login():
    """登录获取Token（仅执行一次，提前完成）"""
    login_url = "http://10.113.178.219:3000/api/users/login"
    payload = {"email": USER_EMAIL, "password": USER_PASSWORD}
    headers = get_headers()
    headers["Referer"] = f"{BASE_URL}/login"

    try:
        response = requests.post(
            url=login_url,
            json=payload,
            headers=headers,
            timeout=3  # 缩短超时，快速失败
        )
        response.raise_for_status()
        login_data = response.json()
        auth_token = login_data.get("token")

        if not auth_token:
            with PRINT_LOCK:
                print(f"❌ 登录失败：无Token！响应：{json.dumps(login_data, ensure_ascii=False)[:300]}...")
            return None

        with PRINT_LOCK:
            print(f"✅ 登录成功！用户：{login_data.get('name', 'mc56465')}（{USER_EMAIL}）")
            # print(f"  Token（前30位）：{auth_token[:30]}...") # 可注释掉，避免泄露
        return auth_token

    except requests.exceptions.HTTPError as e:
        error_msg = response.text[:300] if response.text else str(e)
        with PRINT_LOCK:
            print(f"❌ 登录HTTP错误：{response.status_code}，详情：{error_msg}")
        return None
    except Exception as e:
        with PRINT_LOCK:
            print(f"❌ 登录异常：{str(e)}")
        return None


# -------------------------- 3. 商品模块（获取实时库存和价格）--------------------------
def get_latest_product_info(auth_token, product_id):
    """获取目标商品的实时信息（含库存、价格）"""
    product_url = f"{BASE_URL}/api/products/{product_id}"

    headers = get_headers(auth_token)
    headers["Referer"] = f"{BASE_URL}/products/{product_id}"

    try:
        response = requests.get(url=product_url, headers=headers, timeout=2)
        response.raise_for_status()
        product_info = response.json()

        # 提取关键信息（含库存，无库存字段则默认一个大数）
        return {
            "id": product_info["_id"],
            "name": product_info["name"],
            "price": product_info["price"],
            "stock": product_info.get("stock"),
            "image": product_info.get("image", "")
        }

    except Exception:
        return None


# -------------------------- 4. 订单模块（适配动态购买数量）--------------------------
@retry(
    stop=stop_after_attempt(2),  # 失败重试2次
    wait=wait_random(min=0.05, max=0.1),
    reraise=True
)
def create_order(auth_token, product_info, buy_quantity):
    """创建订单（支持动态购买数量）"""
    order_url = f"{BASE_URL}/api/orders"
    headers = get_headers(auth_token)
    headers["Referer"] = f"{BASE_URL}/cart"

    unit_price = product_info["price"]
    items_price = round(unit_price * buy_quantity, 2)
    tax_price = round(items_price * 0.15, 2)
    total_price = round(items_price + tax_price, 2)

    payload = {
        "orderItems": [
            {
                "product": product_info["id"],
                "name": product_info["name"],
                "image": product_info["image"],
                "price": unit_price,
                "qty": buy_quantity
            }
        ],
        "shippingAddress": {
            "address": "123 Main Street",
            "city": "Hong Kong",
            "postalCode": "999077",
            "country": "China"
        },
        "paymentMethod": "PayPal",
        "itemsPrice": items_price,
        "taxPrice": tax_price,
        "shippingPrice": 0,
        "totalPrice": total_price
    }

    try:
        response = requests.post(url=order_url, json=payload, headers=headers, timeout=2)
        response.raise_for_status()
        order_data = response.json()
        order_id = order_data.get("_id")

        if not order_id:
            raise Exception(f"无订单ID！")

        with PRINT_LOCK:
            print(f"✅ 下单成功！ID:{order_id[:8]}... | 数量:{buy_quantity} | 总价:${total_price}")
        return order_data

    except requests.exceptions.HTTPError as e:
        error_msg = response.text if response.text else str(e)
        if "stock" in error_msg.lower():
            raise Exception(f"库存不足") from e
        raise


# -------------------------- 5. 支付模块 --------------------------
@retry(
    stop=stop_after_attempt(2),
    wait=wait_random(min=0.05, max=0.1),
    reraise=True
)
def pay_order(auth_token, order_data):
    """支付订单"""
    order_id = order_data.get("_id")
    if not order_id:
        raise Exception("无订单ID，无法支付")

    pay_url = f"{BASE_URL}/api/orders/{order_id}/pay"
    headers = {
        "accept": "application/json, text/plain, */*",
        "authorization": f"Bearer {auth_token}",
        "content-type": "application/json",
        "Referer": f"{BASE_URL}/order/{order_id}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0"
    }

    payload = {
        "id": "1",
        "status": "success",
        "update_time": str(int(time.time() * 1000)),
        "payer": {"email_address": USER_EMAIL}
    }

    try:
        response = requests.put(url=pay_url, json=payload, headers=headers, timeout=2)
        response.raise_for_status()
        paid_order = response.json()

        if not paid_order.get("isPaid"):
            raise Exception(f"支付未成功标记")

        with PRINT_LOCK:
            pass  # print(f"🎉 支付成功！ID:{order_id[:8]}...")
        return paid_order

    except requests.exceptions.HTTPError as e:
        error_msg = response.text if response.text else str(e)
        raise Exception(f"支付HTTP错误: {error_msg}") from e


# -------------------------- 6. 单线程价格监控与抢购任务 --------------------------
def single_monitoring_task(auth_token, product_record, end_time):
    """
    单个线程的监控任务：
    - 持续获取实时价格
    - 如果价格低于原价的阈值，则下单支付
    """
    original_price = product_record["original_price"]
    threshold_price = original_price * PRICE_THRESHOLD_MULTIPLIER

    total_bought = 0
    total_spent = 0.0

    while time.time() < end_time:
        # 1. 获取实时价格
        product_info = get_latest_product_info(auth_token, product_record["id"])

        if not product_info:
            time.sleep(0.1)
            continue

        current_price = product_info["price"]

        # 2. 判断价格是否满足条件
        if current_price < threshold_price:
            with PRINT_LOCK:
                print(
                    f"💰 价格满足条件！商品：{product_info['name']} | 原价：${original_price} | 当前价：${current_price} | 阈值：${threshold_price:.2f}")

            # 3. 计算购买数量（跳过库存检查，直接尝试最大购买量）
            buy_quantity = QUANTITY_PER_ATTEMPT
            if buy_quantity <= 0:
                time.sleep(0.1)
                continue

            # 4. 尝试下单和支付
            try:
                order_data = create_order(auth_token, product_info, buy_quantity)
                paid_order = pay_order(auth_token, order_data)
                total_bought += buy_quantity
                total_spent += paid_order.get("totalPrice", 0.0)

                # 成功下单后，可能需要调整逻辑（例如只买一次，或继续监控）
                # 这里我们继续监控直到时间结束
            except Exception as e:
                if "库存不足" in str(e):
                    with PRINT_LOCK:
                        print(f"⏹️ 商品 {product_info['name']} 库存不足，停止监控。")
                    break
                else:
                    with PRINT_LOCK:
                        print(f"⚠️ 价格满足但下单失败: {e}")
                    time.sleep(0.05)  # 短暂等待后重试
        else:
            # 价格未满足条件，短暂休眠后继续监控
            time.sleep(0.1)

    return {"total_bought": total_bought, "total_spent": total_spent}


# -------------------------- 7. 定时与多线程调度主函数 --------------------------
def run_price_monitoring():
    """主函数：启动多线程价格监控"""
    with PRINT_LOCK:
        print("=" * 60)
        print(f"💰 多线程价格监控与抢购系统启动！")
        print(
            f"  配置：线程数={THREAD_POOL_SIZE} | 单次尝试={QUANTITY_PER_ATTEMPT}件 | 监控时长={TOTAL_PURCHASE_DURATION}秒 | 价格阈值={PRICE_THRESHOLD_MULTIPLIER * 100}%")
        print("=" * 60)

    # 1. 提前登录
    auth_token = login()
    if not auth_token:
        return

    # 2. 高频检查商品，确保存在
    with PRINT_LOCK:
        print(f"\n⚠️  开始检查目标商品...")
    for product in TARGET_PRODUCTS:
        product_info = get_latest_product_info(auth_token, product["id"])
        if product_info:
            threshold_price = product["original_price"] * PRICE_THRESHOLD_MULTIPLIER
            with PRINT_LOCK:
                print(
                    f"✅ 确认目标商品：{product_info['name']} | 原价：${product['original_price']} | 当前价：${product_info['price']} | 阈值：${threshold_price:.2f}")
        else:
            with PRINT_LOCK:
                print(f"❌ 未找到商品：{product['name']} (ID: {product['id']})")

    # 3. 启动多线程监控
    end_time = time.time() + TOTAL_PURCHASE_DURATION
    with PRINT_LOCK:
        print(f"\n🔍 价格监控开始！将持续 {TOTAL_PURCHASE_DURATION} 秒...")
        print("-" * 60)

    results = []
    with ThreadPoolExecutor(max_workers=THREAD_POOL_SIZE) as executor:
        # 为每个目标商品启动一个监控线程
        tasks = [executor.submit(single_monitoring_task, auth_token, TARGET_PRODUCTS[i], end_time) for i in
                 range(min(len(TARGET_PRODUCTS), THREAD_POOL_SIZE))]
        for task in as_completed(tasks):
            results.append(task.result())

    # 5. 统计最终结果
    global_total_bought = sum(res["total_bought"] for res in results)
    global_total_spent = sum(res["total_spent"] for res in results)

    with PRINT_LOCK:
        print("\n" + "=" * 60)
        print("🏆 多线程价格监控结束！全局战报：")
        print("-" * 60)
        print(f"  🎯 总购买数量：{global_total_bought} 件")
        print(f"  💰 总花费金额：${global_total_spent:.2f}")
        print("=" * 60)


# -------------------------- 启动入口 --------------------------
if __name__ == "__main__":
    # 运行价格监控系统（无需定时，立即开始）
    run_price_monitoring()



