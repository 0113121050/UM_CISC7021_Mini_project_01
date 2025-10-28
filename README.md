# CDS Shop Automation Project

This repository contains a **Selenium automation project** for interacting with a demo e-commerce site (CDS Shop). The project is organized as a set of practical web automation tasks, such as logging in, placing orders, scraping product data, and handling special events like flash sales.

## Project Description

The goal of this project is to practice and demonstrate skills in **web automation** and **browser scripting** using Selenium in Python. The code is structured as a Jupyter Notebook (`mini_proj1.ipynb`) with clear step-by-step tasks.

By completing this project, you will learn how to:

- Automate login and form filling on websites
- Navigate multi-page product listings
- Scrape and process product data (names, prices, quantities)
- Simulate typical e-commerce flows: add to cart, checkout, and payment
- Handle special scenarios like captchas (using OCR) and flash sales under time constraints
- Interact with dynamic web elements and browser tabs

## Main Features

- **Selenium WebDriver** automation with Chrome
- Example solutions and code templates for:
  - **Login automation**
  - **Placing orders for specific products**
  - **Bulk product data scraping**
  - **Automated checkout and payment (captcha included)**
  - **Flash sale participation (bonus task)**
- Designed for educational use in web automation and software testing courses

## Tasks Overview

1. **Task 0: Login (Demo)**
   - Automate the login process for the CDS Shop using test credentials.

2. **Task 1: Place an Order**
   - Find and order 5 units of the last product in the shop.

3. **Task 2: Scrape Products by Stock**
   - Find and record all products with at least 20 units in stock.

4. **Task 3: Buy the 10 Most Expensive Products**
   - Find, add, and purchase the 10 priciest items, with captcha handling during payment.

5. **Task 4: Flash Sale (Bonus)**
   - Rapidly detect and purchase discounted items during a competitive flash sale event.

## Technologies Used

- **Python 3**
- **Selenium WebDriver**
- **ddddocr** (for captcha recognition)

## Setup Instructions

1. **Install dependencies:**
   ```bash
   pip install selenium ddddocr
   ```
2. **Download ChromeBrowser** 
3. **Clone or download** this repository.
4. **Open `mini_proj1.ipynb`** in Jupyter Notebook or VS Code.
5. **Replace demo credentials** with your own test account for the CDS Shop.
6. **Run and modify** notebook cells as required by your assignment.

## Educational Use

This project is intended for students learning web automation, QA automation, or software testing. **Do not** use this code for unauthorized automation on real commercial sites.

---

**For questions, please contact TA(paklonip).**


# Multi-threaded Price Monitoring and Purchase System (Task 4)

## Overview
This is a Python-based multi-threaded price monitoring and automatic purchase system that can real-time monitor the price and inventory status of specified products, and automatically execute ordering and payment operations when the price is below the set threshold. The system uses multi-threaded concurrent processing and can monitor multiple products simultaneously to improve purchase efficiency.

## Features
- Automatic login to obtain authentication token
- Multi-threaded concurrent monitoring of multiple products
- Automatic order triggering mechanism based on price threshold
- Automatic order creation and payment process
- Real-time printing of operation logs and result statistics
- Configurable purchase strategy parameters

## Requirements
- Python 3.x
- Required dependencies:
  - requests
  - tenacity
  - concurrent.futures

## Configuration Instructions
Key parameters of the system can be configured at the top of the code:
- `BASE_URL`: Target website base URL
- `USER_EMAIL` and `USER_PASSWORD`: Login account information
- `TARGET_PRODUCTS`: List of target products read from JSON file
- `QUANTITY_PER_ATTEMPT`: Quantity for each purchase attempt
- `THREAD_POOL_SIZE`: Thread pool size (maximum 300 threads)
- `TOTAL_PURCHASE_DURATION`: Total purchase duration (seconds)
- `PRICE_THRESHOLD_MULTIPLIER`: Price threshold multiplier (place order when current price is below this ratio of original price)

## Usage
1. Ensure required dependencies are installed
2. Configure the `target_products.json` file and add product information to be monitored
3. Modify login information and other necessary configurations in the code
4. Run the script: `python buy_fast.py`

## Notes
- Please comply with the usage rules and relevant laws and regulations of the target website
- Excessively high request frequency may result in temporary IP blocking
- The system will output log information in real-time during operation for easy progress monitoring

# 多线程价格监控与抢购系统(任务4)

## 概述
这是一个基于Python的多线程价格监控与自动抢购系统，能够实时监控指定商品的价格和库存状态，当价格低于设定阈值时自动执行下单单和支付操作。系统采用多线程并发处理，可同时监控多个商品，提高抢购效率。

## 功能特点
- 自动登录获取认证令牌
- 多线程并发监控多个商品
- 基于价格阈值的自动下单触发机制
- 自动完成订单创建和支付流程
- 实时打印操作日志和结果统计
- 可配置的抢购策略参数

## 环境要求
- Python 3.x
- 所需依赖包：
  - requests
  - tenacity
  - concurrent.futures

## 配置说明
系统关键参数可在代码头部进行配置：
- `BASE_URL`: 目标网站基础URL
- `USER_EMAIL` 和 `USER_PASSWORD`: 登录账号信息
- `TARGET_PRODUCTS`: 从JSON文件读取的目标商品列表
- `QUANTITY_PER_ATTEMPT`: 每次尝试购买的数量
- `THREAD_POOL_SIZE`: 线程池大小（最多300个线程）
- `TOTAL_PURCHASE_DURATION`: 总抢购时长（秒）
- `PRICE_THRESHOLD_MULTIPLIER`: 价格阈值倍数（当前价格低于原价的此比例时下单）

## 使用方法
1. 确保已安装所需依赖包
2. 配置`target_products.json`文件，添加需要监控的商品信息
3. 修改代码中的登录信息和其他必要配置
4. 运行脚本：`python buy_fast.py`

## 注意事项
- 请遵守目标网站的使用规则和相关法律法规
- 过高的请求频率可能导致IP被暂时封禁
- 系统运行过程中会实时输出日志信息，方便监控进度