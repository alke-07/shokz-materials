# -*- coding: utf-8 -*-
"""定位矩阵：价格 × 运动适配度。

价格用「到手价」（真实快照，见 ../04-价格监控/data/price_snapshot_2026-12-15.csv）。
运动适配度是九维评分的子集加权：稳固 50% + 防护 30% + 续航 20%——运动场景里掉不掉是最硬的一票。
改 WEIGHTS 结论会变，这正是矩阵的意义：它把「谁更运动」变成一个可辩论的算式，而不是一句口号。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

W = {"稳固": 0.50, "防护": 0.30, "续航": 0.20}

# 九维原始分（与 竞品体验报告.md 一致）
RAW = {
    "韶音 OpenRun Pro 2S": {"price": 1298, "稳固": 4.6, "防护": 4.5, "续航": 4.6, "route": "骨传导", "c": "#e2452f"},
    "华为 FreeClip 2": {"price": 1249, "稳固": 4.2, "防护": 4.6, "续航": 4.0, "route": "耳夹", "c": "#2f6f8f"},
    "韶音 OpenDots ONE": {"price": 1168, "稳固": 4.0, "防护": 3.8, "续航": 3.8, "route": "耳夹", "c": "#8a5fb0"},
    "小米 开放式耳机 Pro": {"price": 649, "稳固": 3.4, "防护": 3.4, "续航": 4.6, "route": "挂耳", "c": "#f0a02a"},
    "Apple AirPods 4": {"price": 999, "稳固": 3.2, "防护": 3.4, "续航": 3.0, "route": "半入耳", "c": "#7c8b96"},
}


def main():
    fig, ax = plt.subplots(figsize=(9.2, 5.6), dpi=170)
    xs, ys = [], []
    for name, d in RAW.items():
        sport = sum(d[k] * w for k, w in W.items())
        xs.append(d["price"])
        ys.append(sport)
        ax.scatter(d["price"], sport, s=340, color=d["c"], alpha=0.85, edgecolor="white", linewidth=1.4, zorder=3)
        if name == "韶音 OpenRun Pro 2S":
            ax.annotate(name, (d["price"], sport), textcoords="offset points", xytext=(-26, -26),
                        ha="right", fontsize=9.5, color="#16212b")
        elif name == "小米 开放式耳机 Pro":
            ax.annotate(name, (d["price"], sport), textcoords="offset points", xytext=(0, -24),
                        ha="center", fontsize=9.5, color="#16212b")
        else:
            ax.annotate(name, (d["price"], sport), textcoords="offset points", xytext=(0, 16),
                        ha="center", fontsize=9.5, color="#16212b")
        ax.annotate(f"{sport:.2f}", (d["price"], sport), textcoords="offset points", xytext=(0, -4),
                    ha="center", fontsize=8, color="white", fontweight="bold")

    ax.axhline(4.0, color="#c6cfd6", lw=1, ls="--")
    ax.axvline(1000, color="#c6cfd6", lw=1, ls="--")
    ax.text(700, 4.62, "高运动适配 · 低价区（空白）", fontsize=9, color="#b5351f", ha="center")
    ax.text(1180, 4.62, "高运动适配 · 溢价区（韶音主场）", fontsize=9, color="#5b6a76", ha="center")
    ax.text(760, 3.10, "低运动适配 · 低价区（小米的主场）", fontsize=9, color="#5b6a76", ha="center")

    ax.set_xlabel("到手价（元）")
    ax.set_ylabel("运动适配度（稳固 50% + 防护 30% + 续航 20%）")
    ax.set_title("开放式耳机定位矩阵：谁在「运动 × 价格」上真正占位", fontsize=13, pad=14)
    ax.set_xlim(480, 1450)
    ax.set_ylim(2.9, 4.85)
    ax.grid(alpha=0.2, linestyle="--")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    out = Path(__file__).parent / "定位矩阵.png"
    fig.savefig(out)

    for name, d in RAW.items():
        sport = sum(d[k] * w for k, w in W.items())
        print(f"{name:<22} 到手价 {d['price']:>5}  运动适配 {sport:.2f}")
    print("saved:", out)


if __name__ == "__main__":
    main()
