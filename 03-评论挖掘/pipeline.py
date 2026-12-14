# -*- coding: utf-8 -*-
"""开放式耳机评论挖掘 pipeline。

输入：data/reviews_sample.csv（字段 id, product, date, rating, text）
输出：outputs/painpoints_top10.md、outputs/痛点分布.png、outputs/场景词云.png

方法说明：
1. jieba 分词 + 停用词过滤，得到词频；
2. 规则词典做「痛点主题」归类（可解释、可控，比无监督聚类更适合给业务看）；
3. 情感判定用「星级 + 负向词典」双重校验，避免单一信号误判；
4. 按主题聚合得到占比、情绪结构、代表评论，导出 TOP10。

真实采集时只需替换 csv；分类词典按新品类增补关键词即可。
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

import jieba
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from wordcloud import WordCloud

BASE = Path(__file__).parent
DATA = BASE / "data" / "reviews_sample.csv"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

FONT = "C:/Windows/Fonts/msyh.ttc"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

STOPWORDS = set("""
的 了 是 在 我 有 和 就 都 也 很 还 这 那 一个 什么 没有 觉得 感觉 用 买 说 是 真的 比较
其实 但是 就是 而且 因为 所以 这个 那个 一下 时候 已经 可以 还是 有点 一点 两个 一次 一直
""".split())

# 痛点主题词典：命中即归类，按顺序匹配（先具体后笼统）
ASPECT_RULES = [
    ("漏音", ["漏音", "旁边的人", "隔壁", "听得到我", "外放", "安静", "自习室", "办公室"]),
    ("通话风噪", ["风噪", "通话", "打电话", "对方听", "接电话", "麦克风"]),
    ("久戴夹耳", ["夹耳", "夹得", "压迫", "疼", "头晕", "印子", "压得", "颞骨", "戴眼镜", "夹持"]),
    ("低频单薄", ["低音", "低频", "鼓点", "没劲", "声音平", "音质", "闷"]),
    ("续航", ["续航", "没电", "电量", "充电", "小时就没"]),
    ("连接与误触", ["断连", "断一下", "蓝牙", "触控", "误触", "切换", "配对", "暂停"]),
    ("做工细节", ["做工", "充电盒", "划痕", "松", "异响", "质感"]),
    ("稳固性", ["掉", "滑", "移位", "晃", "稳固", "不滑"]),
]

NEG_WORDS = set("""
漏音 单薄 没劲 疼 夹耳 尴尬 报废 虚标 失败 断 松 划痕 异响 不敢 压不住 明显 不够 差 后悔 退货 失望 一般
""".split())

POS_WORDS = set("""
满意 舒服 稳 扎实 清楚 喜欢 推荐 干净 安全感 够用 强 好 不错 值得
""".split())

SCENE_LEXICON = {
    "跑步": ["跑步", "跑", "配速", "间歇", "晨跑", "夜跑", "半马", "公里", "km"],
    "骑行": ["骑行", "骑车", "风"],
    "暴汗": ["汗", "暴汗", "湿手"],
    "戴眼镜": ["眼镜"],
    "地铁通勤": ["地铁", "通勤", "公交"],
    "办公室": ["办公室", "自习室", "工位", "会议"],
    "健身房": ["健身", "力量", "器械"],
    "雨天": ["下雨", "雨"],
}

PAIN_LEXICON = {
    "漏音": ["漏音", "隔壁", "旁边的人", "听得到我"],
    "低频单薄": ["低音", "低频", "鼓点", "没劲"],
    "夹耳": ["夹耳", "夹得", "压迫", "印子", "压得"],
    "风噪": ["风噪", "通话", "打电话"],
    "续航": ["续航", "没电", "电量", "充电"],
    "误触断连": ["断连", "断一下", "触控", "误触", "配对"],
    "稳固": ["掉", "滑", "移位", "晃"],
    "做工": ["做工", "充电盒", "划痕", "异响"],
}


def load() -> pd.DataFrame:
    df = pd.read_csv(DATA)
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"].str.len() >= 5].copy()
    return df


def classify(text: str) -> str:
    for name, kws in ASPECT_RULES:
        if any(k in text for k in kws):
            return name
    return "其他"


def sentiment(row) -> str:
    """星级为主，词典做修正：3 星但负向词多 -> 负向；4 星带明确负向 -> 中性偏负。"""
    text, stars = row["text"], row["rating"]
    neg = sum(1 for w in NEG_WORDS if w in text)
    pos = sum(1 for w in POS_WORDS if w in text)
    if stars <= 2:
        return "负向"
    if stars >= 4 and pos >= neg:
        return "正向"
    if neg > pos:
        return "负向"
    if neg == pos == 0:
        return "正向" if stars >= 4 else "中性"
    return "中性"


def tokens(text: str):
    words = jieba.lcut(re.sub(r"[^\u4e00-\u9fa5a-zA-Z]", " ", text))
    return [w for w in words if len(w) >= 2 and w not in STOPWORDS and not w.isdigit()]


def main():
    df = load()
    df["aspect"] = df["text"].map(classify)
    df["sentiment"] = df.apply(sentiment, axis=1)

    # ---------- 1. 主题聚合 ----------
    neg = df[df["sentiment"] == "负向"]
    total = len(df)
    agg = defaultdict(lambda: {"n": 0, "neg": 0, "products": Counter(), "samples": []})
    for _, r in df.iterrows():
        a = agg[r["aspect"]]
        a["n"] += 1
        a["products"][r["product"]] += 1
        if r["sentiment"] == "负向":
            a["neg"] += 1
            if len(a["samples"]) < 2:
                a["samples"].append(r["text"])
    rows = [
        {
            "主题": k,
            "提及数": v["n"],
            "占比": v["n"] / total,
            "负向率": (v["neg"] / v["n"]) if v["n"] else 0,
            "主要产品": v["products"].most_common(1)[0][0] if v["products"] else "-",
            "代表评论": v["samples"][0] if v["samples"] else "",
        }
        for k, v in agg.items()
    ]
    res = pd.DataFrame(rows).sort_values("提及数", ascending=False)
    res = res[res["主题"] != "其他"]

    # ---------- 2. 导出 TOP10 ----------
    md = ["# 评论痛点 TOP10（自动生成）", "",
          f"样本量：{total} 条｜负向占比：{len(neg) / total:.1%}｜生成脚本：`pipeline.py`", "",
          "| # | 痛点主题 | 提及数 | 占比 | 负向率 | 集中产品 | 代表评论 |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for i, r in enumerate(res.head(10).itertuples(), 1):
        md.append(
            f"| {i} | {r.主题} | {r.提及数} | {r.占比:.1%} | {r.负向率:.0%} | {r.主要产品} | {r.代表评论} |"
        )
    md += ["", "## 按产品拆分的痛点结构", "",
           "| 产品 | 样本 | 第一痛点 | 第二痛点 | 第三痛点 |", "| --- | --- | --- | --- | --- |"]
    for p, g in df.groupby("product"):
        top3 = g["aspect"].value_counts().head(3)
        md.append(f"| {p} | {len(g)} | " + " | ".join(f"{k}（{v}）" for k, v in top3.items()) + " |")
    (OUT / "painpoints_top10.md").write_text("\n".join(md), encoding="utf-8")

    # ---------- 3. 痛点分布图 ----------
    top = res.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.6), dpi=160)
    bars = ax.barh(top["主题"], top["占比"] * 100, color="#2f6f8f", height=0.62)
    ax.set_xlabel("提及占比（%）")
    ax.set_title("开放式耳机评论痛点分布（样本 %d 条）" % total, fontsize=13, pad=12)
    for b, v in zip(bars, top["占比"] * 100):
        ax.text(v + 0.3, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)
    ax.set_xlim(0, max(top["占比"] * 100) * 1.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", alpha=0.25, linestyle="--")
    fig.tight_layout()
    fig.savefig(OUT / "痛点分布.png")
    plt.close(fig)

    # ---------- 4. 场景词云 ----------
    # 词云只画「场景词 + 痛点词」，不画分词后的口语碎片：
    # 口语碎片（"说实话""两周"）会盖过真正有信息量的词，这是做评论挖掘时最容易犯的错。
    scene_freq = Counter()
    for _, r in df.iterrows():
        for label, kws in SCENE_LEXICON.items():
            if any(k in r["text"] for k in kws):
                scene_freq[label] += 2
        for label, kws in PAIN_LEXICON.items():
            if any(k in r["text"] for k in kws):
                scene_freq[label] += 1

    wc = WordCloud(
        font_path=FONT, width=1400, height=900, background_color="white",
        colormap="viridis", max_words=160, prefer_horizontal=0.92,
        relative_scaling=0.4, margin=4,
    ).generate_from_frequencies(scene_freq)
    wc.to_file(str(OUT / "场景词云.png"))

    print(f"样本 {total} 条，负向 {len(neg)} 条（{len(neg) / total:.1%}）")
    print(res.head(10)[["主题", "提及数", "占比"]].to_string(index=False))
    print("输出：", OUT)


if __name__ == "__main__":
    main()