# -*- coding: utf-8 -*-
"""九维体验雷达图。改 SCORES 与 WEIGHTS 即可重算结论。"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

DIMS = ["佩戴稳固", "久戴舒适", "音质", "漏音控制", "通话风噪",
        "运动防护", "续航", "连接编解码", "交互与App"]
WEIGHTS = [0.20, 0.10, 0.10, 0.10, 0.12, 0.15, 0.12, 0.05, 0.06]

SCORES = {
    "韶音 OpenRun Pro 2S": [4.6, 4.2, 3.6, 4.0, 3.5, 4.5, 4.6, 3.6, 4.6],
    "华为 FreeClip 2": [4.2, 4.6, 3.5, 3.6, 4.2, 4.6, 4.0, 4.3, 4.2],
    "小米 开放式耳机 Pro": [3.4, 4.0, 3.8, 3.5, 3.4, 3.4, 4.6, 4.4, 3.8],
}

COLORS = {"韶音 OpenRun Pro 2S": "#e2452f", "华为 FreeClip 2": "#2f6f8f", "小米 开放式耳机 Pro": "#f0a02a"}


def main():
    n = len(DIMS)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles += angles[:1]

    fig = plt.figure(figsize=(7.2, 6.4), dpi=170)
    ax = plt.subplot(111, polar=True)
    for name, vals in SCORES.items():
        v = vals + vals[:1]
        w = np.array(vals) * np.array(WEIGHTS)
        ax.plot(angles, v, lw=1.8, label=f"{name}（加权 {w.sum() / sum(WEIGHTS):.2f}）", color=COLORS[name])
        ax.fill(angles, v, alpha=0.10, color=COLORS[name])
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(DIMS, fontsize=9.5)
    ax.set_ylim(0, 5)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_yticklabels(["1", "2", "3", "4", "5"], fontsize=8, color="#888")
    ax.set_title("九维体验对比（运动线权重）", fontsize=13, pad=22)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.16), fontsize=8.5, frameon=False, ncol=3)
    fig.tight_layout()
    out = Path(__file__).parent / "九维雷达图.png"
    fig.savefig(out)
    print("saved:", out)


if __name__ == "__main__":
    main()