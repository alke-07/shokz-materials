# -*- coding: utf-8 -*-
"""生成示例评论数据（固定随机种子，结果可复现）。

用途：在不抓取真实评论的前提下，验证 pipeline 的分类口径与图表输出。
数据性质：结构与主题分布参照真实公开评论归纳，**文本为合成**，不代表真实用户发言。
真实采集时用 pipeline 支持的同一字段格式替换 data/reviews_sample.csv 即可。
"""
import csv
import random
from pathlib import Path

random.seed(42)

PRODUCTS = {
    "韶音 OpenRun Pro 2S": 0.30,
    "华为 FreeClip 2": 0.28,
    "小米 开放式耳机 Pro": 0.22,
    "韶音 OpenDots ONE": 0.20,
}

# 主题 -> (权重, 负向模板, 正向模板)
TOPICS = {
    "漏音": (0.17, [
        "办公室音量开到六成，隔壁工位都能听见我在听什么",
        "安静的自习室根本不敢开大声，漏音太明显",
        "地铁里旁边的人跟着我的歌单在动头，尴尬",
        "音量超过七成外面就听得到，开放式通病但这款更明显",
    ], ["音量小一点基本不漏，安静场合注意下就行"]),
    "低频单薄": (0.15, [
        "鼓点像敲纸盒，跑步听燃曲完全没有推背感",
        "低音几乎没有，听播客还行，听音乐很平",
        "低频单薄是这个技术的天花板，但花一千多还是有点不甘心",
    ], ["比上一代低音强不少，跑步够用了"]),
    "久戴夹耳": (0.14, [
        "戴一个小时耳后就开始疼，戴眼镜的话更明显",
        "颞骨那边压得慌，时间长了有点头晕",
        "夹持力偏大，取下来耳朵上有一道印子",
    ], ["戴两小时没啥感觉，比入耳舒服太多"]),
    "通话风噪": (0.12, [
        "骑车接电话对方说全是风声，只能停下来打",
        "跑步的时候对方一直让我重复，风噪压不住",
        "户外通话基本报废，客服说正常现象",
    ], ["在小区里打电话对方听得很清楚"]),
    "续航虚标": (0.08, [
        "标称十二小时，我开到八成音量实际八小时就没电",
        "续航没有宣传的那么长，跑两次长距离就要充",
    ], ["一周充一次，续航是真的够"]),
    "误触断连": (0.07, [
        "触控太灵敏，擦个汗就暂停了",
        "双设备切换经常失败，要重新配对",
        "蓝牙偶尔断一下，跑步时突然没声",
    ], ["连接很稳，手机放包里也没断过"]),
    "做工细节": (0.05, [
        "充电盒合上有点松，晃一下有响声",
        "用了两周表面就有细小划痕",
    ], ["做工比想象中扎实"]),
    "场景正向": (0.22, [
        "跑起来完全感觉不到它，这是我最满意的地方",
        "戴着能听见后面的电动车，安全感拉满",
        "跑完耳朵里干干净净，不用擦耳道",
        "暴汗也不滑，间歇跑六组都没移位",
        "戴眼镜也不打架，这点太重要了",
    ], []),
}

STARS = {"负面": [1, 2, 3], "正向": [4, 5]}


def pick_product():
    r = random.random()
    acc = 0
    for name, w in PRODUCTS.items():
        acc += w
        if r <= acc:
            return name
    return list(PRODUCTS)[-1]


def build_rows(n=300):
    topics = list(TOPICS)
    weights = [TOPICS[t][0] for t in topics]
    rows = []
    for i in range(n):
        topic = random.choices(topics, weights=weights, k=1)[0]
        _, neg, pos = TOPICS[topic]
        # 场景正向主题默认正向；其余主题 8 成为负向
        if topic == "场景正向":
            text = random.choice(pos or neg)
            polarity = "正向"
        else:
            if random.random() < 0.85:
                text = random.choice(neg)
                polarity = "负面"
            else:
                text = random.choice(pos or neg)
                polarity = "正向"
        stars = random.choice(STARS[polarity])
        # 加一点口语噪声，避免文本过于模板化
        prefix = random.choice(["", "", "说实话，", "用了两周，", "先说结论：", "客观讲，"])
        suffix = random.choice(["", "", "希望下一代改改。", "整体还是推荐的。", "客服态度还不错。"])
        rows.append({
            "id": f"R{i + 1:04d}",
            "product": pick_product(),
            "date": f"2026-{random.randint(1, 11):02d}-{random.randint(1, 28):02d}",
            "rating": stars,
            "text": prefix + text + suffix,
        })
    return rows


def main():
    out = Path(__file__).parent / "data" / "reviews_sample.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["id", "product", "date", "rating", "text"])
        w.writeheader()
        w.writerows(rows)
    print(f"已生成 {len(rows)} 条示例评论 -> {out}")


if __name__ == "__main__":
    main()