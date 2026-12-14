# -*- coding: utf-8 -*-
"""生成 30 天价格序列（示例数据，用于验证分析脚本）。

锚点：各产品日常价取自公开渠道价；促销窗口与折扣深度为模拟，
真实数据请用 monitor.py 抓满 30 天后替换 data/price_history.csv。
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(7)

BASE = Path(__file__).parent
OUT = BASE / "price_history.csv"

PRODUCTS = [
    ("韶音 OpenRun Pro 2S", 1298, [(date(2026, 11, 27), date(2026, 11, 30), 100), (date(2026, 12, 10), date(2026, 12, 13), 150)]),
    ("韶音 OpenDots ONE", 1168, [(date(2026, 11, 27), date(2026, 11, 30), 70), (date(2026, 12, 10), date(2026, 12, 13), 120)]),
    ("韶音 OpenRun Air 2", 798, [(date(2026, 12, 10), date(2026, 12, 13), 60)]),
    ("华为 FreeClip 2", 1299, [(date(2026, 11, 20), date(2026, 12, 2), 50), (date(2026, 12, 10), date(2026, 12, 13), 80)]),
    ("小米 开放式耳机 Pro", 999, [(date(2026, 11, 16), date(2026, 12, 14), 300)]),
    ("Apple AirPods 4", 999, [(date(2026, 11, 25), date(2026, 11, 30), 50), (date(2026, 12, 1), date(2026, 12, 14), 80)]),
]

# 单日闪购（叠加在常驻促销之上，制造一个「最低点」）
FLASH = {("小米 开放式耳机 Pro", date(2026, 12, 1)): 350}

START = date(2026, 11, 15)
DAYS = 30

rows = []
for product, base, promos in PRODUCTS:
    for i in range(DAYS):
        d = START + timedelta(days=i)
        price, on_promo = base + random.choice([0, 0, 0, 10, -10]), False
        for s, e, depth in promos:
            if s <= d <= e:
                price, on_promo = base - depth, True
                break
        if (product, d) in FLASH:
            price, on_promo = base - FLASH[(product, d)], True
        final = price if (on_promo or random.random() < 0.6) else price - random.choice([20, 30, 50])
        rows.append([d.isoformat(), "10:00", product, "jd", price, max(final, 0),
                     "促销" if final < base else ""])

with OUT.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["date", "time", "product", "platform", "list_price", "final_price", "promo"])
    w.writerows(rows)

print(f"已生成 {len(rows)} 行价格序列 -> {OUT}")