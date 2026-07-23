# -*- coding: utf-8 -*-
"""
单领域 · 3 次迭代实操演示 (译脉·先知 Python 原版)
================================================
领域：游戏本地化（Game Localization）—— 既有 README 的「三领域 5 轮」之外新增的独立领域。
演示形式：把 6 步本地化工作流作为一个 episode，连续做 3 次迭代
（每次迭代 = 一个完整项目）。重点展示引擎如何"边做边学"：
  · 边权(突触)随赫布学习逐迭代增强（0.30 → 0.51 → 0.657…）
  · 角色级转移(跨项目通用规律)逐迭代累积
  · D8 概念抽象在迭代 1 之后即可冷启动泛化
所有输出来自真实引擎运行（random.seed 固定，可复现），无编造。

运行: python domain_3iter_demo.py
"""
import random
from yimai_prophecy import ProphecyEngine

random.seed(20260724)

# 游戏本地化 6 步工作流（步骤 0 为项目名占位 %s）
WORKFLOW = [
    ("启动游戏本地化项目：%s", "instruction"),
    ("提取术语与命名规范（建术语库）", "fact"),
    ("本地化文本抽取与上下文标注", "fact"),
    ("翻译并对齐语气与角色人设", "instruction"),
    ("LQA 语言质量保障与植入测试", "instruction"),
    ("交付多语言包并回写术语库", "instruction"),
]
# 领域术语表（中英），在「提取术语」步骤后注入，与提取步骤共现建边
GLOSSARY = [
    ("技能 → skill", "fact"),
    ("副本 → dungeon", "fact"),
    ("氪金 → microtransaction", "fact"),
    ("主线剧情 → main story", "fact"),
    ("数值平衡 → stat balancing", "fact"),
]
PROJECTS = ["二次元 RPG《星轨》", "开放世界《尘途》", "卡牌对战《牌局》"]
COLD_PROJECT = "叙事解谜《回声》"   # 训练期从未出现的第 4 个项目（D8 冷启动探针）


def _mid_of(eng, substr):
    for mid, m in eng.memories.items():
        if substr in m["text"]:
            return mid
    return None


def _edge_weight(eng, a_sub, b_sub):
    """返回 b 节点指向 a 节点的边权（双向边，取其一即可）。"""
    ma, mb = _mid_of(eng, a_sub), _mid_of(eng, b_sub)
    if not ma or not mb:
        return 0.0
    return eng.memories[mb]["edges"].get(ma, 0.0)


def train_project(eng, proj):
    """训练一个项目：predict(预测下一步) 在 observe(揭示当前步) 之前，
    命中核算交由引擎自动完成。返回本次迭代逐步 (步序, 命中, Top1, 置信度, 不确定性)。"""
    eng.end_episode()
    trace = []
    for i, (tpl, tp) in enumerate(WORKFLOW):
        text = tpl % proj if "%s" in tpl else tpl
        pred = eng.predict(k=3)
        top1 = pred["predictions"][0]["text"] if pred["predictions"] else "(空)"
        conf, unc = pred["confidence"], pred["uncertainty"]
        eng.observe(text, tp)
        if "提取术语" in text:           # 注入领域术语表
            for g, gt in GLOSSARY:
                eng.observe(g, gt)
        hit = text in [p["text"] for p in pred["predictions"]]
        trace.append((i + 1, hit, top1, conf, unc))
    return trace


def run():
    eng = ProphecyEngine()
    print("=" * 78)
    print("单领域演示：游戏本地化（Game Localization）—— 3 次迭代")
    print("=" * 78)

    rows = []
    for it in range(1, 4):
        proj = PROJECTS[it - 1]
        print("\n----- 迭代 %d / 3 ：项目 %s -----" % (it, proj))
        trace = train_project(eng, proj)
        hits = sum(1 for _, h, _, _, _ in trace if h)
        total = len(trace)
        for step, h, top1, conf, unc in trace:
            mark = "✓" if h else "✗"
            print("  步%-2d %s Top1=%-24s conf=%.3f unc=%.3f"
                  % (step, mark, top1[:24], conf, unc))
        sv = eng.stats_view()
        w = _edge_weight(eng, "提取术语", "本地化文本")
        print("  迭代%d 小结: 命中 %d/%d | 累计节点=%d 边=%d 累计总命中率=%.3f"
              % (it, hits, total, sv["nodes"], sv["edges"], sv["predict_hit_rate"]))
        print("        ▸ 关键边 [提取术语→本地化文本] 权重 = %.3f" % w)
        rows.append((it, proj, hits, total, sv["nodes"], sv["edges"],
                     round(sv["predict_hit_rate"], 3), round(w, 3)))

    # 跨迭代对比
    print("\n" + "=" * 78)
    print("跨迭代学习对比")
    print("=" * 78)
    print("  %-3s %-16s %-7s %-6s %-8s %-8s %-8s" %
          ("迭", "项目", "命中/步", "累计节点", "累计边", "关键边权", "累计命中率"))
    for it, proj, h, t, n, e, hr, w in rows:
        print("  %-3d %-16s %d/%-4d %-8d %-8d %.3f    %.3f" %
              (it, proj[:16], h, t, n, e, w, hr))

    # D8 冷启动：训练期从未出现的第 4 个项目，应泛化预测出"提取术语"
    print("\n----- D8 冷启动：未训练项目 %s -----" % COLD_PROJECT)
    eng.end_episode()
    eng.observe(WORKFLOW[0][0] % COLD_PROJECT, "instruction")
    cold = eng.predict(k=3)
    print("  预测 Top-3:")
    for x in cold["predictions"]:
        print("    · p=%.4f | %s" % (x["prob"], x["text"][:30]))
    cold_ok = any("提取术语" in x["text"] for x in cold["predictions"])
    print("  冷启动泛化(预测出'提取术语'类步骤): %s" % ("✓" if cold_ok else "✗"))

    # 白盒：解释"提取术语"节点的预测价值与出边
    print("\n----- 白盒解释：'提取术语与命名规范'节点 -----")
    mid = _mid_of(eng, "提取术语")
    if mid:
        ex = eng.explain(mid)
        print("  预测价值=%.4f 命中率=%.3f 出边数=%d"
              % (ex["predictive_value"], ex["hit_rate"], len(ex["out_edges"])))
        print("  出边(下一步→权重): %s" % ex["out_edges"][:4])
    return {"cold_ok": cold_ok}


if __name__ == "__main__":
    run()
