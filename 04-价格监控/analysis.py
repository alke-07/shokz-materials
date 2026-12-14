# -*- coding: utf-8 -*-
"""价格带与促销分析。

输入：data/price_history.csv
输出：outputs/价格带分析.png、outputs/价格走势.png、outputs/价格带分析.md
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).parent
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BANDS = [(0, 599, "599 以下"), (600, 799, "600–799"), (800, 999, "800–999"),
         (1000, 1199, "1000–1199"), (1200, 1499, "1200–1499")]


def band_of(p):
    for lo, hi, name in BANDS:
        if lo <= p <= hi:
            return name
    return "1500+"


def main():
    df = pd.read_csv(BASE / "data" / "price_history.csv", parse_dates=["date"])
    df["final_price"] = pd.to_numeric(df["final_price"], errors="coerce")
    df = df.dropna(subset=["final_price"])

    g = df.groupby("product")["final_price"]
    stat = pd.DataFrame({
        "最高": g.max(), "最低": g.min(), "均价": g.mean().round(0),
        "促销天数": df[df["final_price"] < df.groupby("product")["list_price"].transform("first") * 0.995]
                    .groupby("product").size(),
        "最大降幅": (g.max() - g.min()),
    })
    stat["降幅%"] = (stat["最大降幅"] / stat["最高"] * 100).round(1)
    stat = stat.sort_values("均价", ascending=False)

    # ---- 图 1：30 天价格走势 ----
    fig, ax = plt.subplots(figsize=(11, 5.4), dpi=160)
    for p, d in df.groupby("product"):
        d = d.sort_values("date")
        ax.plot(d["date"], d["final_price"], marker="o", ms=2.6, lw=1.6, label=p)
    ax.set_title("6 款开放式/运动耳机 30 天到手价走势（示例数据）", fontsize=13, pad=12)
    ax.set_ylabel("到手价（元）")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=3))
    ax.grid(alpha=0.25, linestyle="--")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=8, ncol=3, frameon=False, loc="upper right")
    fig.autofmt_xdate(rotation=40)
    fig.tight_layout()
    fig.savefig(OUT / "价格走势.png")
    plt.close(fig)

    # ---- 图 2：价格带分布（按天数占比）----
    df["band"] = df["final_price"].map(band_of)
    band_days = df.groupby(["product", "band"]).size().unstack(fill_value=0)
    order = [b[2] for b in BANDS if b[2] in band_days.columns]
    band_days = band_days[order]

    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=160)
    bottom = None
    colors = ["#c9d9e3", "#8fb8cc", "#5b93ad", "#2f6f8f", "#1b4a60", "#102f3d"]
    for i, b in enumerate(order):
        vals = band_days[b].values
        ax.barh(band_days.index, vals / 30 * 100, left=bottom, color=colors[i % len(colors)],
                label=b, height=0.6)
        bottom = vals / 30 * 100 if bottom is None else bottom + vals / 30 * 100
    ax.set_xlabel("30 天中处于该价格带的天数占比（%）")
    ax.set_title("各产品价格带停留结构", fontsize=13, pad=12)
    ax.set_xlim(0, 100)
    ax.legend(fontsize=8, ncol=5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "价格带分析.png")
    plt.close(fig)

    # ---- Markdown ----
    md = ["# 价格带分析（30 天，示例数据）", "",
          f"样本：{df['product'].nunique()} 款 × {df['date'].nunique()} 天 = {len(df)} 条到手价记录", "",
          "| 产品 | 均价 | 最高 | 最低 | 最大降幅 | 降幅% | 促销天数 |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for p, r in stat.iterrows():
        md.append(f"| {p} | {r['均价']:.0f} | {r['最高']:.0f} | {r['最低']:.0f} | "
                  f"{r['最大降幅']:.0f} | {r['降幅%']:.1f}% | {int(r['促销天数'])} |")
    s2s_low = stat.loc["韶音 OpenRun Pro 2S", "最低"]
    clip_low = stat.loc["华为 FreeClip 2", "最低"]
    mi_low = stat.loc["小米 开放式耳机 Pro", "最低"]
    air_low = stat.loc["韶音 OpenRun Air 2", "最低"]
    gap = s2s_low - air_low

    md += ["", "## 三条读图结论", "",
           f"1. **1200 元以上是体验之争，不是价格之争**：韶音 2S（日常 1298）与 FreeClip 2（日常 1299）几乎重叠，30 天内最低分别落到 {s2s_low:.0f} 元和 {clip_low:.0f} 元——都在促销，但都没杀进千元以下，说明两家在守价，比拼的是体验叙事。",
           f"2. **千元以下被小米打成持久战**：小米开放式 Pro 从 11/16 起连续 29 天在 709 元以下，单日闪购低至 {mi_low:.0f} 元（与官方到手价一致）。这不是短期促销，而是长期价格站位。",
           f"3. **韶音的价格梯度正在被自己挤压**：Air 2 促销低至 {air_low:.0f} 元，2S 促销低至 {s2s_low:.0f} 元，中间只有 {gap:.0f} 元空档。2S 再做深度促销，先掉量的一定是 Air 2。", "",
           "## 对 GTM 的直接影响", "",
           "- 2S 的促销下限守在 1148 元，不进入 1098 元（OpenRun Pro 2 的渠道价），否则自我蚕食。",
           "- 对小米的价格战不跟价，改打「IP57 + 12h + 骨传导稳固」的差异，用 Air 2 承接价格敏感人群。",
           "- 600–800 元档需要补厚 SKU，否则这个价格带的话语权会整体让给小米。"]
    (OUT / "价格带分析.md").write_text("\n".join(md), encoding="utf-8")

    print(stat)
    print("输出：", OUT)


if __name__ == "__main__":
    main()