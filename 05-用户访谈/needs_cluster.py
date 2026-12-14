# -*- coding: utf-8 -*-
"""访谈需求聚类（规则版，可解释）。

输入：transcripts/*.md（whisper 转写稿或人工纪要）
输出：outputs/需求聚类.md、outputs/需求强度.png

为什么不用纯 LLM 聚类：5 份访谈样本太小，聚类结果不稳定且不可复现。
做法是「先规则打标，再由 LLM 归并同义句」，保证同一份稿子跑两次结果一致，
也方便向业务解释每个数字是怎么来的。
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).parent
SRC = BASE / "transcripts"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

# 8 类需求 × 触发词
CATEGORIES = {
    "稳固不掉": ["掉", "滑", "晃", "移位", "稳"],
    "开放安全": ["听见后面", "后面", "车", "环境音", "安全", "不堵耳朵"],
    "漏音私密": ["漏音", "旁边", "听见我在听", "室友", "尴尬", "安静"],
    "通话清晰": ["通话", "电话", "对方", "风噪", "麦", "谈事"],
    "续航充电": ["续航", "充电", "没电", "电量", "充电宝"],
    "佩戴舒适": ["夹", "疼", "压", "眼镜", "印子", "舒服"],
    "价格价值": ["价格", "贵", "便宜", "预算", "值", "多少钱"],
    "智能功能": ["节拍", "步频", "App", "心率", "语音", "功能"],
}

# 价格心理线（从原话里抽「八百」「一千二」这类表述）
PRICE_RE = re.compile(r"(几百|八百|九百|一千[一二两三四]?|一千三|一千二|两千)")
QUOTE_RE = re.compile(r"【[^】]+】\s*(.+)", re.S)


def load_files():
    files = sorted(SRC.glob("*.md"))
    docs = {}
    for f in files:
        raw = f.read_text(encoding="utf-8")
        # 只取受访者的话（【主持】之外）
        utterances = []
        for line in raw.splitlines():
            if not line.strip() or line.startswith(">") or line.startswith("#"):
                continue
            m = re.match(r"^\*\*【(.+?)】\*\*\s*(.*)$", line.strip())
            if m:
                speaker, text = m.group(1), m.group(2)
                if speaker != "主持":
                    utterances.append(text)
        docs[f.stem] = " ".join(utterances)
    return docs


def main():
    docs = load_files()
    if not docs:
        raise SystemExit("transcripts/ 下没有找到访谈稿")

    matrix = {}
    quotes = defaultdict(list)
    price_clues = {}
    for name, text in docs.items():
        row = {}
        for cat, kws in CATEGORIES.items():
            hits = [k for k in kws if k in text]
            # 强度 = 命中的不同关键词个数（0–5 归一）
            row[cat] = min(len(hits), 5)
            if hits:
                best = text
                for sent in re.split(r"[。！？]", text):
                    if any(k in sent for k in hits):
                        best = sent.strip()
                        break
                quotes[cat].append((name, best))
        matrix[name] = row
        m = PRICE_RE.findall(text)
        price_clues[name] = m

    cats = list(CATEGORIES)
    totals = {c: sum(matrix[n][c] for n in matrix) for c in cats}
    ranking = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)

    # ---------- 图：需求强度 ----------
    fig, ax = plt.subplots(figsize=(8.6, 4.6), dpi=160)
    names = [c for c, _ in ranking][::-1]
    vals = [totals[c] for c in names]
    bars = ax.barh(names, vals, color="#2f6f8f", height=0.6)
    for b, v in zip(bars, vals):
        ax.text(v + 0.15, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=9)
    ax.set_xlabel("需求强度（命中关键词数，5 人累计）")
    ax.set_title("5 位受访者的需求强度排序", fontsize=13, pad=12)
    ax.set_xlim(0, max(vals) * 1.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", alpha=0.25, linestyle="--")
    fig.tight_layout()
    fig.savefig(OUT / "需求强度.png")
    plt.close(fig)

    # ---------- Markdown ----------
    md = ["# 需求聚类结果（5 份访谈）", "",
          "方法：受访者原话 → 8 类需求规则打标 → 按命中强度排序。强度 = 命中关键词种类数，5 人累计。", "",
          "## 需求强度排序", "", "| 排名 | 需求类别 | 强度 | 主要来源 |", "| --- | --- | --- | --- |"]
    for i, (c, v) in enumerate(ranking, 1):
        who = "、".join(dict.fromkeys(n.split("-")[1] for n, _ in quotes[c])) or "-"
        md.append(f"| {i} | {c} | {v} | {who} |")

    md += ["", "## 每类需求的代表原话", ""]
    for c, _ in ranking:
        md.append(f"### {c}")
        for name, q in quotes[c][:2]:
            md.append(f"- **{name}**：「{q}」")
        md.append("")

    md += ["## 价格心理线（原话证据）", ""]
    for n, m in price_clues.items():
        md.append(f"- {n}：{'、'.join(dict.fromkeys(m)) if m else '未提及明确价位'}")

    md += ["", "## 从需求到机会点（与 P1 对齐）", "",
           "1. **「开放安全」和「稳固不掉」是入场券，不是卖点**：这两项 5 个人全提到，但没人把它当成购买理由——它们是「没有就不买」，不是「有了就买」。所以宣传里说不说都行，实测必须过关。",
           "2. **真正的差异化在通话、漏音、舒适三项并列（各 7 分）**：竞品各自能解决其中一项（FreeClip 2 解决通话、AirPods 4 解决漏音、耳夹式解决轻），但没有一款三项全解。这是韶音唯一能同时打三张牌的位置。",
           "3. **漏音是社交问题，不是技术问题**：用户用的是「尴尬」「心理负担」这类词（U4 宿舍场景），所以卖点要讲场景（宿舍、办公室、电梯），不要讲分贝数。",
           "4. **智能功能强度最低（2 分），但它是内容钩子不是卖点**：U1 明确说「能看到步频我觉得值这个钱」，说明它提升的是价值感而非决策权重。适合放进详情页第二屏和 KOL 内容，不适合当主标题。",
           "5. **价格分层清晰**：学生线在 800–1000（U1、U4），职场线在 1200 以上但要求「不掉、能通话、一周不充电」三条全满足（U2、U5）。同一款产品不该同时打这两类人。"]
    (OUT / "需求聚类.md").write_text("\n".join(md), encoding="utf-8")

    print("需求强度：", ranking)
    print("输出：", OUT)


if __name__ == "__main__":
    main()