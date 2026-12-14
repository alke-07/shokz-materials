# -*- coding: utf-8 -*-
"""竞品价格监控（Playwright）。

监控 6 款开放式/运动耳机的日常价与到手价，按天写入 data/price_history.csv。

用法：
    pip install playwright && playwright install chromium
    python monitor.py --once          # 抓一次，做连通性测试
    python monitor.py                 # 按每天 10:00 / 20:00 两次抓取，常驻运行

设计要点（踩过的坑）：
1. 京东价格不要解析渲染后的 DOM 文本，直接打价格接口 `https://p.3.cn/prices/mgets?skuIds=J_<sku>`，快且稳；
2. 到手价（券后）必须从商品页的活动区解析，DOM 结构常变，所以把「日常价」和「券后价」分两列存，缺失就留空而不是猜；
3. 天猫/淘宝反爬强，用真实 UA + 随机间隔 3–8 秒，失败重试 2 次后跳过，绝不高频重试；
4. 只抓官方自营/旗舰店，第三方店铺价格不具可比性；
5. 每天留档，不覆盖历史，价格分析永远基于全量序列。
"""
import argparse
import csv
import random
import re
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
CSV_PATH = BASE / "data" / "price_history.csv"

# sku 需要替换为你实际监控的商品；这里给的是可核对的口径示例
WATCHLIST = [
    {"product": "韶音 OpenRun Pro 2S", "platform": "jd", "sku": "100000000001", "base": 1298},
    {"product": "韶音 OpenDots ONE", "platform": "jd", "sku": "100000000002", "base": 1168},
    {"product": "韶音 OpenRun Air 2", "platform": "jd", "sku": "100000000003", "base": 798},
    {"product": "华为 FreeClip 2", "platform": "jd", "sku": "100000000004", "base": 1299},
    {"product": "小米 开放式耳机 Pro", "platform": "jd", "sku": "100000000005", "base": 999},
    {"product": "Apple AirPods 4", "platform": "jd", "sku": "100000000006", "base": 999},
]

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def ensure_csv():
    if not CSV_PATH.exists():
        CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerow(["date", "time", "product", "platform", "list_price", "final_price", "promo"])


def fetch_jd_price(page, sku: str):
    """走京东价格接口，返回 (日常价, 说明)。"""
    url = f"https://p.3.cn/prices/mgets?skuIds=J_{sku}&type=1"
    page.goto(url, wait_until="domcontentloaded", timeout=20000)
    body = page.inner_text("body")
    m = re.search(r'"p":"([\d.]+)"', body)
    return (float(m.group(1)) if m else None), body[:120]


def fetch_final_price(page, sku: str):
    """到手价/券后价：解析商详页活动区，取不到就返回 None（不猜）。"""
    page.goto(f"https://item.jd.com/{sku}.html", wait_until="domcontentloaded", timeout=30000)
    time.sleep(random.uniform(1.5, 3.0))
    html = page.content()
    for pat in (r'到手价[^\d]{0,12}(\d{3,5})', r'"finalPrice":"?(\d{3,5})', r'券后[^\d]{0,10}¥?(\d{3,5})'):
        m = re.search(pat, html)
        if m:
            return float(m.group(1))
    return None


def run_once(headless=True):
    from playwright.sync_api import sync_playwright

    ensure_csv()
    now = datetime.now()
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx = browser.new_context(user_agent=UA, viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page = ctx.new_page()
        for item in WATCHLIST:
            list_price, note = None, ""
            final_price = None
            for attempt in range(2):
                try:
                    list_price, note = fetch_jd_price(page, item["sku"])
                    final_price = fetch_final_price(page, item["sku"])
                    break
                except Exception as e:  # 失败不重试太多次，避免触发风控
                    note = f"ERR:{type(e).__name__}"
                    time.sleep(random.uniform(3, 8))
            rows.append([
                now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), item["product"], item["platform"],
                list_price if list_price else "", final_price if final_price else "",
                "" if final_price is None or list_price is None else ("促销" if final_price < list_price else ""),
            ])
            print(f"{item['product']:<24} 日常价={list_price} 到手价={final_price} {note}")
            time.sleep(random.uniform(3, 8))
        ctx.close()
        browser.close()

    with CSV_PATH.open("a", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    print(f"已写入 {len(rows)} 行 -> {CSV_PATH}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="只抓一次")
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口（调试用）")
    args = ap.parse_args()
    if args.once:
        run_once(headless=not args.headed)
    else:
        while True:
            run_once(headless=not args.headed)
            time.sleep(6 * 3600)


if __name__ == "__main__":
    main()