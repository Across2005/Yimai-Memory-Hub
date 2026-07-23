# -*- coding: utf-8 -*-
"""
三领域真实翻译场景演示 (译脉·先知 Python 原版)
================================================
用「文学 / 前沿科技 / 医药」三个领域各 5 轮真实双语翻译内容驱动引擎，
验证 predict(预测下一步) / recall(联想召回术语) / explain(白盒可解释)。

所有输出均来自真实引擎运行（random.seed 固定，结果可复现），无任何编造。
运行: python domain_scenario_demo.py
"""
import json
import random
from yimai_prophecy import ProphecyEngine

random.seed(20260723)

# 每个领域：通用工作流(步骤2-6 跨项目共享, 去重为同一节点) + 领域术语表(中英) + 5 个项目名
DOMAINS = {
    "文学": {
        "workflow": [
            ("启动文学翻译项目：%s", "instruction"),
            ("提取专有名词：人名、地名、意象", "fact"),
            ("对齐文学风格：保留修辞与韵律", "preference"),
            ("按章节分段翻译", "fact"),
            ("处理对白与内心独白语气", "instruction"),
            ("质检文学性与一致性", "instruction"),
            ("导出双语对照文本", "instruction"),
        ],
        "glossary": [
            ("主人公 → protagonist", "fact"),
            ("叙事视角 → narrative perspective", "fact"),
            ("隐喻 → metaphor", "fact"),
            ("意象 → imagery", "fact"),
            ("章节回目 → chapter", "fact"),
        ],
        "projects": [
            "长篇科幻《星渊》", "现实主义《城与年》", "历史小说《长河》",
            "悬疑《夜行》", "散文集《微光》",
        ],
        # 召回探针：一句含领域术语的源文，验证能否召回对应中英术语
        "recall_query": "译文需体现主人公面对命运时使用的隐喻与意象",
        "recall_expect": "主人公 → protagonist",
        # 冷启动探针：同领域但训练期未出现过的第 6 个项目
        "cold_project": "诗歌集《潮汐表》",
    },
    "前沿科技": {
        "workflow": [
            ("启动前沿科技翻译项目：%s", "instruction"),
            ("提取核心术语表并锁定", "fact"),
            ("对齐术语风格：正式技术中性", "preference"),
            ("按章节分段翻译", "fact"),
            ("处理公式、图表与代码注释", "instruction"),
            ("质检术语与风格一致性", "instruction"),
            ("导出中英双语交付物", "instruction"),
        ],
        "glossary": [
            ("大语言模型 → large language model (LLM)", "fact"),
            ("神经网络 → neural network", "fact"),
            ("量子比特 → qubit", "fact"),
            ("推理 → inference", "fact"),
            ("泛化能力 → generalization", "fact"),
        ],
        "projects": [
            "AI 安全白皮书", "量子计算综述", "脑机接口报告",
            "具身智能技术文档", "可控核聚变规范",
        ],
        "recall_query": "文中需统一大语言模型的推理与泛化表述",
        "recall_expect": "大语言模型 → large language model (LLM)",
        "cold_project": "光子计算芯片手册",
    },
    "医药": {
        "workflow": [
            ("启动医药翻译项目：%s", "instruction"),
            ("提取核心术语表：解剖与病理", "fact"),
            ("对齐术语风格：严谨合规", "preference"),
            ("按章节分段翻译", "fact"),
            ("核对剂量、禁忌与不良反应", "instruction"),
            ("质检术语与合规一致性", "instruction"),
            ("导出中英双语交付物", "instruction"),
        ],
        "glossary": [
            ("生物相容性 → biocompatibility", "fact"),
            ("灭菌 → sterilization", "fact"),
            ("禁忌症 → contraindication", "fact"),
            ("药代动力学 → pharmacokinetics", "fact"),
            ("不良反应 → adverse reaction", "fact"),
        ],
        "projects": [
            "心血管器械说明书", "抗肿瘤药物标签", "疫苗临床试验方案",
            "骨科植入物手册", "诊断试剂指南",
        ],
        "recall_query": "段落需说明材料的生物相容性与灭菌要求",
        "recall_expect": "生物相容性 → biocompatibility",
        "cold_project": "基因治疗申报资料",
    },
}


def train_domain(name, spec, rounds):
    """训练一个领域：每轮 = 一个项目(episode)，含工作流 + 术语表。"""
    eng = ProphecyEngine()
    for r in range(rounds):
        eng.end_episode()
        proj = spec["projects"][r % len(spec["projects"])]
        for i, (tpl, tp) in enumerate(spec["workflow"]):
            text = tpl % proj if "%s" in tpl else tpl
            eng.predict(k=3)          # 先预测下一步
            eng.observe(text, tp)     # 再揭示当前步
            # 在「提取术语」步骤后插入领域术语表(作为 fact 写入, 与提取步骤共现建边)
            if "提取" in text:
                for g, gt in spec["glossary"]:
                    eng.observe(g, gt)
    return eng


def run():
    results = {}
    for name, spec in DOMAINS.items():
        print("\n" + "=" * 72)
        print("领域：%s  (5 轮 × 项目，含领域术语表)" % name)
        print("=" * 72)

        eng = train_domain(name, spec, rounds=5)
        sv = eng.stats_view()
        print("训练后 stats: 节点=%d 边=%d 情景=%d 类型分布=%s 预测命中率=%.3f"
              % (sv["nodes"], sv["edges"], sv["episodes"], sv["by_type"], sv["predict_hit_rate"]))
        print("写入(remember)总数: %d" % sv["remembers"])

        # —— 召回探针：用一句含领域术语的源文，验证能否召回对应中英术语 ——
        print("\n[召回] 源文: %s" % spec["recall_query"])
        rec = eng.recall(spec["recall_query"], k=3)
        for x in rec:
            print("   · score=%.4f 激活=%.4f | %s" % (x["score"], x["activation"], x["text"]))
        top1_text = rec[0]["text"] if rec else ""
        recall_ok = spec["recall_expect"] in top1_text

        # —— 预测探针：复盘一个训练过的项目开场, 应预测出「提取术语」类下一步 ——
        print("\n[预测] 复盘已知项目: %s" % spec["projects"][0])
        eng.observe(spec["workflow"][0][0] % spec["projects"][0], "instruction")
        pred = eng.predict(k=3)
        print("   上下文: %s" % [eng.memories[m]["text"][:14] for m in eng.context])
        for x in pred["predictions"]:
            print("   · p=%.4f | %s | path=%s" % (x["prob"], x["text"][:30], x["path"]))
        pred_top1 = pred["predictions"][0]["text"] if pred["predictions"] else ""
        pred_ok = ("提取" in pred_top1)

        # —— 冷启动探针：同领域但训练期未出现的第 6 个项目 ——
        print("\n[冷启动] 未训练项目: %s" % spec["cold_project"])
        eng.observe(spec["workflow"][0][0] % spec["cold_project"], "instruction")
        cold = eng.predict(k=3)
        for x in cold["predictions"]:
            print("   · p=%.4f | %s" % (x["prob"], x["text"][:30]))
        cold_ok = any("提取" in x["text"] for x in cold["predictions"])

        # —— 白盒解释：解释召回 Top1 术语节点 ——
        print("\n[解释] Top1 召回术语节点: %s" % top1_text)
        # 找到该文本对应 mid
        tgt = None
        for mid, m in eng.memories.items():
            if m["text"] == top1_text:
                tgt = mid
                break
        if tgt:
            ex = eng.explain(tgt)
            print("   预测价值=%.4f 命中率=%.3f 出边数=%d"
                  % (ex["predictive_value"], ex["hit_rate"], len(ex["out_edges"])))
            print("   出边(邻居→权重): %s" % ex["out_edges"][:3])

        results[name] = {
            "nodes": sv["nodes"], "edges": sv["edges"],
            "predict_hit_rate": round(sv["predict_hit_rate"], 3),
            "recall_top1": top1_text, "recall_ok": recall_ok,
            "pred_top1": pred_top1, "pred_ok": pred_ok,
            "cold_ok": cold_ok,
        }
        print("\n小结: 召回命中=%s 预测命中=%s 冷启动泛化=%s"
              % (recall_ok, pred_ok, cold_ok))

    # 汇总
    print("\n" + "=" * 72)
    print("三领域汇总")
    print("=" * 72)
    for name, r in results.items():
        print("  %s: 节点=%d 边=%d Hit@3=%.3f | 召回=%s 预测=%s 冷启动=%s"
              % (name, r["nodes"], r["edges"], r["predict_hit_rate"],
                 r["recall_ok"], r["pred_ok"], r["cold_ok"]))
    return results


if __name__ == "__main__":
    run()
