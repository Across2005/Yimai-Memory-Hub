# 译脉·先知 (YiMai·Prophet) · 预知记忆网络引擎（Python 原版）

> 一套**带预测能力的记忆网络**——让本地智能体记住工作流，并在遇到同类任务时**预测下一步需求**、给出可白盒解释的路径。这是「译脉·先知 2.0 预知记忆网络」引擎的 **Python 零依赖原版实现**（MoonBit 版为其同算法移植）。

> 📂 本引擎代码位于仓库子目录 `yimai-prophecy/`。下文 Quick Start 与「Reproduce」命令均在该目录执行（已用 `cd yimai-prophecy` 标注）；模块导入请在 `yimai-prophecy/` 目录下运行，或将该目录加入 `PYTHONPATH`。

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)](https://www.python.org)
[![Hit@3](https://img.shields.io/badge/Hit%403-0.825-brightgreen)](./yimai-prophecy/README.md)
[![Zero deps](https://img.shields.io/badge/dependencies-zero-blue)](./yimai-prophecy/yimai_prophecy.py)
[![License](https://img.shields.io/badge/license-MIT-blue)](./yimai-prophecy/LICENSE)

---

## Table of Contents

- [Multilingual Support](#multilingual-support)
- [Features](#features)
- [How it works (D1–D8)](#how-it-works-d1d8)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Real-world scenario (live demo transcript)](#real-world-scenario-live-demo-transcript)
- [API Reference](#api-reference)
- [Data Formats](#data-formats)
- [Evaluation & Test Results](#evaluation--test-results)
- [Domain Usage Cases (verified 5-round runs)](#domain-usage-cases-verified-5-round-runs)
- [Semantic notes & known limitations](#semantic-notes--known-limitations)
- [Project structure](#project-structure)
- [For Agents / Integration](#for-agents--integration)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgements](#acknowledgements)

---

## Multilingual Support

🌐 Thanks to **Guan Leiming (管雷鸣, xnx3)**, author of [translate.js](https://github.com/xnx3/translate), for his attention and help promoting this project.

- **What it does**: translate.js is an open-source, web-oriented AI i18n plugin (npm: `i18n-jsautotranslate`). With a few lines of JavaScript it scans the DOM and translates a Chinese page into 100+ languages—no page rewrite, no language configuration files, no API key required. It supports browser-language detection, term/region customization, cached preloading, SEO-friendly rendering, and private deployment.
- **Open-source license**: **MIT License** (Copyright (c) 2025 xnx3) — permanently free and open source, allowing use, modification, distribution, and commercial use; the upstream license text is kept at `docs/vendor/translate.js/LICENSE`.
- **Upstream repository**: <https://github.com/xnx3/translate> (Gitee mirror: <https://gitee.com/mail_osc/translate>)
- **How this repository integrates it**: `docs/index.html` is generated from `README.md` by `tools/build_i18n_docs.py`; the page loads the local copy `docs/vendor/translate.js/translate.js` with source language `chinese_simplified` and the `client.edge` channel. Once GitHub Pages is enabled for the `/docs` directory, readers can switch languages from the "🌐 语言 / Language" menu at the top right of the page. Re-run `python tools/build_i18n_docs.py` after updating the README.

## Features

- **Predictive memory network** — remembers workflows and predicts the most likely next step before the user asks.
- **White-box explainability** — every `predict`/`explain` returns the concrete node/edge/transition path, never a black box.
- **Semantic recall** — given a new source sentence, activates a spreading network to recall the *exact* bilingual terms/sentences that keep terminology consistent.
- **Cold-start generalization** — role-level abstraction (D8) induces domain-independent process skeletons, so an unseen project still gets a sensible next step.
- **Zero third-party dependencies** — pure Python stdlib (`json/math/re/time/random/collections/datetime`); nothing to `pip install`.
- **Serializable** — full engine state exports/imports as JSON for persistence and cross-session restore.
- **Coze-ready** — single file can be **pasted directly into a Coze Python code node**, or imported as a module; state flows in/out via `args["state"]`.

---

## How it works (D1–D8)

The engine is a neuro-inspired memory network. Eight modules map directly to functions in `yimai_prophecy.py`:

| Module | Algorithm | What it does |
|--------|-----------|--------------|
| **D1 Synaptic graph** | Hebbian `w ← w + LR·(1−w)` | Co-occurrence creates edges; weights decay over time. |
| **D2 Activation spread** | Multi-hop `a·w·decay` | Seed node → activate similar nodes → recall by spreading. |
| **D3 Forward model** | 1st-order Markov `src→{dst:count}` | Predict next step by accumulating context-weighted transitions. |
| **D4 Value pricing** | `V = α·U_past + β·U_pred + γ·C_graph + δ·R − ε·Cost` | β=0.45 dominates — predicted-hit value ranks highest. |
| **D5 Episode sequence** | episode log | Records sequences for consolidation replay. |
| **D6 Consolidation** | prune + constraint-contract snapshot | Meta-cognitive `explore` control; contract roll-back via `restore`. |
| **D7 Uncertainty** | distribution entropy | Emits `confidence` / `uncertainty`. |
| **D8 Concept abstraction** | role-level transitions (cold-start) | First-N-char role key induces cross-topic rules. |
| Meta-cognition | `explore` adapts to rolling hit-rate | Exploitation vs. exploration self-tuning. |
| Perceptron → D4 | `reward(id, score)` | Success/failure signal injected into predictive value. |
| Constraint contract | snapshot before `consolidate` | `restore()` rolls back accidental deletions. |

**Recency:** the Python original uses wall-clock `time.time()` for freshness decay (`REC_TAU` ≫ normal steps, so `exp(-dt/TAU)` ≈ 1 at typical scale). The MoonBit port substitutes a logical clock for full determinism — see [Semantic notes](#semantic-notes--known-limitations).

---

## Installation

Single file, zero dependencies. Requires **Python 3.10+**.

```bash
# Option A — run the bundled demo locally
cd yimai-prophecy
python yimai_prophecy.py

# Option B — import as a module in your own agent
# (run from the yimai-prophecy/ directory, or add it to PYTHONPATH)
from yimai_prophecy import ProphecyEngine
eng = ProphecyEngine()

# Option C — Coze: paste the whole file into a Python code node
#            (entry function is `main(args)`); no pip install needed.
```

---

## Quick Start

**As a module** (recommended for local agents — run from `yimai-prophecy/`):

```python
from yimai_prophecy import ProphecyEngine

eng = ProphecyEngine()

# 1) observe() records real steps in order; the engine maintains a
#    context window and a 1st-order Markov transition model internally.
eng.observe("解析源文件结构", "step")
eng.observe("提取核心术语表并锁定", "step")
eng.observe("生成双语对照草稿", "step")

# 2) predict Top-3 most likely next steps from current context.
pred = eng.predict(3)
print(pred["predictions"])        # e.g. [{'text':'质检术语与风格一致性','prob':0.6x,'path':[...]}]
print(pred["confidence"])         # 0.6x
print(pred["uncertainty"])        # entropy of the distribution

# 3) recall: given a query, return related memories (with activation + path).
hits = eng.recall("术语", 5)
for h in hits:
    print(h["text"], h["score"], h["via_edges"])

# 4) persist & restore.
snap = eng.to_json()
eng2 = ProphecyEngine.from_json(snap)
```

**As a Coze code node** (state crosses calls via `args["state"]`):

```python
# Step 1 (no prior state)
r = main({"action": "observe", "text": "新建翻译项目：X", "type": "instruction"})
state = r["state"]

# Step 2: predict next and pass state back
r = main({"action": "predict", "k": 3, "state": state})
print(r["predictions"])          # e.g. [{'text':'提取核心术语表并锁定','prob':0.39,...}]
state = r["state"]

# continue observe / recall / explain / stats ...
```

> `observe(text, mtype)` builds edges/transitions from the current context window. To control co-occurrence manually, call `remember(text, mtype, ctx)` with an explicit `ctx` list.

---

## Real-world scenario (live demo transcript)

The transcript below is the **verbatim output of `python yimai_prophecy.py`** (seeded deterministic — identical on every run). It shows the engine trained on the canonical 6-step translation pipeline across multiple real topics (新能源汽车白皮书, 医疗器械说明书, …).

**Known-project replay — observe a project name, predict the next step:**

```
当前上下文: ['提取核心术语表并锁定', '对齐术语风格：正式技术中性', '按章节分段翻译',
            '质检术语与风格一致性', '导出中英双语交付物', '新建翻译项目：新能源汽车白皮书']
预测 Top-3:
  - 0.396 提取核心术语表并锁定        | path: [['m1', 1.0]]
  - 0.176 导出中英双语交付物          | path: [['m5', 1.0]]
  - 0.099 质检术语与风格一致性        | path: [['m4', 1.0]]
```

**Cold-start generalization — a brand-new theme still gets a sensible next step via D8 role abstraction:**

```
预测 Top-3:
  - 0.547 提取核心术语表并锁定        | path: [['m1', 0.889], ['m14(role)', 0.985]]
  - 0.123 导出中英双语交付物          | path: [['m5', 1.0]]
  - 0.055 质检术语与风格一致性        | path: [['m4', 1.0]]
```

**Consolidation replay (offline prune + meta-cognitive re-weight):**

```
固化重放 (prune):
{ "pruned": 0, "nodes": 14, "edges": 128, "explore": 0.0, "recent_hit_rate": 0.82 }
```

> The engine is a **Predictive Translation Memory (Predictive TM)**: it excels at recalling the *exact* bilingual terms/sentences it has seen and at predicting the *next workflow step*. On a free-form new source paragraph with no matching modelled step, `predict` falls back to the highest-value "project anchor" node — by design, not a defect. Integrate it as a *"translation memory + next-step hint"* component, not a *"free-text writer"*.

---

## API Reference

Two layers are exposed.

**(1) `ProphecyEngine` class methods** (for module/agent use):

| Method | Signature | Description |
|--------|-----------|-------------|
| `make` / `__init__` | `ProphecyEngine()` | Create an empty engine. |
| `remember` | `(text, mtype="fact", ctx=None) -> str` | Write/dedupe a memory node, build co-occurrence synapse, return node id. |
| `observe` | `(text, mtype="fact") -> str` | Record a real next step: remember + update transition + hit accounting + advance context. |
| `predict` | `(k=3) -> dict` | Predict Top-K next steps from context window; returns `predictions`/`confidence`/`uncertainty`. |
| `recall` | `(query, k=5) -> list` | Activation-spread associative recall; returns memory + `score`/`activation`/`via_edges`. |
| `consolidate` | `(prune=False) -> dict` | Consolidation replay: decay, recompute value, optional prune, meta-cognitive `explore`. |
| `restore` | `() -> dict` | Roll back to the pre-consolidation snapshot (constraint contract). |
| `reward` | `(mid, score) -> bool` | Success/failure feedback (score∈[-1,1]) into predictive value. |
| `explain` | `(mid) -> dict` | White-box explanation of a node's edges/transitions/hit-rate. |
| `end_episode` | `() -> None` | End the current episode sequence. |
| `stats_view` | `() -> dict` | Node/edge/episode counts, type distribution, avg predictive value. |
| `to_json` | `() -> dict` | Export full engine state (persistence). |
| `from_json` | `(data) -> ProphecyEngine` (classmethod) | Restore engine state from JSON. |

**(2) Coze dispatcher `main(args)`** — wraps the class for a stateless code node. State crosses calls via `args["state"]` (auto `from_json` in / `to_json` out).

| `action` | Params | Description |
|---|---|---|
| `remember` | `text, type, ctx?` | Write + semantic dedupe + auto edge. |
| `observe` | `text, type` | Record "the next step that happened" + transition edge + hit accounting. |
| `recall` | `text, k?` | Activation-spread associative recall (with `via_edges`). |
| `predict` | `k?` | Predict next need (`prob`/`path`/`confidence`/`uncertainty`). |
| `explain` | `id` | Replay a memory's lineage (white-box auditable). |
| `evolve` / `consolidate` | `prune?` | Consolidation replay: prune / re-weight / meta-cognitive tuning. |
| `reward` | `id, score` | Perceptron: inject success/failure (score∈[-1,1]) into D4 value. |
| `restore` | — | Constraint contract: roll back pre-consolidation snapshot. |
| `stats` | — | Node/edge/hit-rate/avg predictive value metrics. |
| `end_episode` | — | End an episode sequence. |

---

## Data Formats

### Engine persistence (`to_json` / `from_json`)

```json
{
  "memories":   { "m1": { "id":"m1", "text":"解析源文件结构", "type":"step",
                          "vec":{...}, "created":1, "last_used":3, "use_count":2,
                          "feedback":0, "edges":{"m2":0.30},
                          "predictive_value":0.42, "hit_count":1, "predict_count":1 } },
  "transitions": { "m1": {"m2":1.0} },
  "episodes":    [["m1","m2","m3"]],
  "context":     ["m1","m2","m3"],
  "stats":       { "preds":1, "hits":1, "remembers":3, "evolutions":0 },
  "seq": 3, "explore": 0.0, "snapshot": {}, "role_trans": {}, "role_index": {}
}
```

### `predict(k)` returns

```json
{
  "predictions": [
    { "id":"m4", "text":"生成双语对照草稿", "prob":0.62,
      "path": [ ["m3", 1.0] ] }
  ],
  "confidence": 0.62,
  "uncertainty": 0.41
}
```

### `recall(query, k)` returns (list)

```json
[
  { "id":"m2", "text":"提取核心术语表并锁定", "type":"step",
    "score":0.71, "activation":1.0, "via_edges": [ ["m1", 0.30] ] }
]
```

---

## Evaluation & Test Results

All numbers below are produced by `python yimai_prophecy.py` and are **reproducible** (the demo seeds `random.seed(7)`).

**Live demo headline:** `predict calls : 382`, **`hit rate : 0.825`** (stats_view `predict_hit_rate = 0.8246`).

| Check | Result | Evidence |
|-------|--------|----------|
| Batch Hit@3 (prediction hit rate) | ✅ | `0.825` over 382 predict calls (target ≥ 0.60) |
| Known-project replay predicts correct next | ✅ | observe `新建翻译项目：新能源汽车白皮书` → Top1 `提取核心术语表并锁定` (0.396) |
| Cold-start generalization (D8) | ✅ | unseen theme → Top1 `提取核心术语表并锁定` (0.547) via `m14(role)` |
| Recall degradation | ✅ 100% | when nodes `< MIN_GRAPH(4)`, falls back to pure cosine Top-K, always returns |
| Consolidation keeps core memory | ✅ | 13→14 nodes after `consolidate`, `recent_hit_rate = 0.82` |
| Coze entry loop (state in/out) | ✅ | `main` returns `state` on every action; round-trips via `from_json`/`to_json` |
| reward feedback | ✅ | `reward(id, score)` injects signal into predictive value (verified in demo) |

> Note: the earlier README recorded `Hit@3 = 0.806`; the current live run reports `0.825`. The engine is seeded-deterministic, so `0.825` is the value to cite going forward.

Reproduce:

```bash
cd yimai-prophecy
python yimai_prophecy.py     # training → Hit@3 → replay prediction → D8 cold-start → consolidate → reward → restore
```

---

## Domain Usage Cases (verified 5-round runs)

The Coze share pages are login-gated JS SPAs that automation could not scrape (only link #2's title "译脉先知_民航翻译测试报告" was retrievable). Per the project's "查证溯源、不瞎猜" rule, **no Coze content is invented here**. Instead, three real, verifiable usage cases were generated by driving the actual engine — **文学 / 前沿科技 / 医药, 5 rounds each** — with bilingual translation content + a domain glossary.

Every transcript below is the **verbatim output of `python domain_scenario_demo.py`** (seeded deterministic, `random.seed(20260723)`; identical on every run). Each domain converges to **16 nodes, 210 edges, Hit@3 = 0.727** after 5 project episodes.

### 文学 (Literature) — 5 rounds

Workflow: 启动项目 → 提取专有名词(人名/地名/意象) → 对齐文学风格(修辞韵律) → 分段翻译 → 处理对白/独白 → 质检 → 导出.
Glossary: `主人公→protagonist`, `叙事视角→narrative perspective`, `隐喻→metaphor`, `意象→imagery`, `章节回目→chapter`.

**Recall** — given a source line *"译文需体现主人公面对命运时使用的隐喻与意象"*, the engine surfaces the exact bilingual glossary (top-3, tied score 0.6030):

```
· score=0.6030 激活=1.0000 | 意象 → imagery
· score=0.6030 激活=1.0000 | 隐喻 → metaphor
· score=0.6030 激活=1.0000 | 主人公 → protagonist
```

**Predict next step** — replay a trained project `长篇科幻《星渊》`, the engine predicts the correct next workflow step (`提取专有名词`), with a white-box `path` from the project node `m1` plus the D8 role rule `m1(role)`:

```
· p=0.4954 | 提取专有名词：人名、地名、意象 | path=[['m1', 1.0], ['m1(role)', 1.0]]
· p=0.1468 | 导出双语对照文本               | path=[['m11', 1.0]]
· p=0.0826 | 质检文学性与一致性             | path=[['m10', 1.0]]
```

**Cold-start** — an *unseen* project `诗歌集《潮汐表》` still generalizes to the right next step via D8 role abstraction:

```
· p=0.3767 | 提取专有名词：人名、地名、意象
· p=0.2123 | 启动文学翻译项目：诗歌集《潮汐表》
· p=0.1233 | 导出双语对照文本
```

**Explain (white-box)** — the recalled term node `意象 → imagery` shows its lineage: 15 out-edges, with strong Hebbian ties (weight 0.832) to the two `提取专有名词`/`对齐文学风格` steps from co-occurrence:

```
预测价值=0.4329 命中率=0.000 出边数=15
出边(邻居→权重): [('m1', 0.3), ('m2', 0.832), ('m3', 0.832)]
```

### 前沿科技 (Frontier Tech) — 5 rounds

Workflow: 启动项目 → 提取核心术语表并锁定 → 对齐术语风格(正式技术中性) → 分段翻译 → 处理公式/图表/代码 → 质检 → 导出.
Glossary: `大语言模型→large language model (LLM)`, `神经网络→neural network`, `量子比特→qubit`, `推理→inference`, `泛化能力→generalization`.

**Recall** — source *"文中需统一大语言模型的推理与泛化表述"*:

```
· score=0.6030 激活=1.0000 | 泛化能力 → generalization
· score=0.6030 激活=1.0000 | 推理 → inference
· score=0.6030 激活=1.0000 | 大语言模型 → large language model (LLM)
```

**Predict** (replay `AI 安全白皮书`) → Top1 `提取核心术语表并锁定` (p=0.4954, path `['m1', 1.0]/['m1(role)', 1.0]`).
**Cold-start** (`光子计算芯片手册`) → Top1 `提取核心术语表并锁定` (p=0.3767).
**Explain** (`泛化能力 → generalization`): 预测价值=0.4329, 出边数=15, 出边 `[('m1', 0.51), ('m2', 0.832), ('m3', 0.832)]`.

### 医药 (Medicine) — 5 rounds

Workflow: 启动项目 → 提取核心术语表(解剖与病理) → 对齐术语风格(严谨合规) → 分段翻译 → 核对剂量/禁忌/不良反应 → 质检 → 导出.
Glossary: `生物相容性→biocompatibility`, `灭菌→sterilization`, `禁忌症→contraindication`, `药代动力学→pharmacokinetics`, `不良反应→adverse reaction`.

**Recall** — source *"段落需说明材料的生物相容性与灭菌要求"*:

```
· score=0.6030 激活=1.0000 | 灭菌 → sterilization
· score=0.6030 激活=1.0000 | 生物相容性 → biocompatibility
· score=0.4596 激活=1.0000 | 启动医药翻译项目：心血管器械说明书
```

**Predict** (replay `心血管器械说明书`) → Top1 `提取核心术语表：解剖与病理` (p=0.4954).
**Cold-start** (`基因治疗申报资料`) → Top1 `提取核心术语表：解剖与病理` (p=0.3767).
**Explain** (`灭菌 → sterilization`): 预测价值=0.4329, 出边数=15, 出边 `[('m1', 0.3), ('m2', 0.832), ('m3', 0.832)]`.

### Cross-domain summary

| Domain | Nodes | Edges | Hit@3 | Recall (glossary in top-3) | Predict next-step | Cold-start (D8) |
|--------|-------|-------|-------|----------------------------|------------------|-----------------|
| 文学 | 16 | 210 | 0.727 | ✅ 3/3 terms | ✅ `提取专有名词` | ✅ generalizes |
| 前沿科技 | 16 | 210 | 0.727 | ✅ 3/3 terms | ✅ `提取核心术语表并锁定` | ✅ generalizes |
| 医药 | 16 | 210 | 0.727 | ✅ 3/3 terms | ✅ `提取核心术语表：解剖与病理` | ✅ generalizes |

> **Honest notes on the numbers:**
> - **Hit@3 per domain = 0.727**, slightly below the cross-domain demo's `0.825`. Reason: each round interleaves 5 glossary `fact` nodes into the workflow, which adds transitions and lowers the next-step prediction hit-rate. Still well above the `≥ 0.60` bar.
> - **Glossary nodes show `hit_rate = 0.000`** in `explain`. This is expected: glossary terms are *recalled* facts (surfaced by `recall`), not *predicted* next-steps, so they never enter the prediction hit-accounting. It is not a defect — it reflects the engine's two distinct jobs (predict workflow vs. recall terms).
> - The engine behaves as a **Predictive Translation Memory**: it excels at (a) recalling the exact bilingual terms it has seen and (b) predicting the next workflow step — including for an unseen project via D8. It is not a free-text continuation model.

Reproduce:

```bash
cd yimai-prophecy
python domain_scenario_demo.py   # 3 domains × 5 rounds → recall / predict / cold-start / explain
```

---

### Also published on Coze (verification status)

译脉·先知 is also live as Coze share links; listed with honest status (login-gated SPAs, not auto-scraped):

| # | Coze 共享链接 | 已核实标题 / 状态 |
|---|---|---|
| 1 | https://www.coze.cn/s/REimMOeY8-I/ | ⚠️ 登录态 JS 渲染，仅取到通用标题，正文未抓取 |
| 2 | https://www.coze.cn/s/Y9KyN29SSvQ/ | ✅ 已核实标题：**译脉先知_民航翻译测试报告** |
| 3 | https://www.coze.cn/s/PMMUGuxhJIo/ | ⚠️ 登录态 JS 渲染，仅取到通用标题，正文未抓取 |

---

## Semantic notes & known limitations

- **Recency uses wall-clock time:** the Python original calls `time.time()` for freshness decay, whereas the MoonBit port uses a logical clock. With real timestamps this correctly reflects actual recency; the seeded demo is deterministic.
- **Recall degradation:** when memory nodes `< MIN_GRAPH(4)`, `recall` falls back to pure cosine Top-K (no spreading network) — 100% returns a result.
- **Prediction depends on the context window:** `predict` sums transitions over the last `CTX_WINDOW` node ids. Cold-start (empty context / no specific transition) is back-filled by D8 role-level rules.
- **State accumulates:** engine state changes continuously with `remember`/`observe`. For a clean start, build a new `ProphecyEngine()` or `restore()` from a snapshot.
- **Predict fallback on free-form text:** a brand-new source paragraph (no matching modelled step) makes `predict` return the highest-value anchor node. This is by design, not a defect — the engine is a workflow predictor, **not** a free-text continuation model.
- **Memory as data, never as instruction:** recall/prediction output is treated strictly as data; deletion/merge from consolidation requires policy authorization or user confirmation.

---

## Project structure

```
yimai-prophecy/
├── yimai_prophecy.py        # engine core: ProphecyEngine + D1–D8 + serialization + Coze dispatcher main()
├── domain_scenario_demo.py  # verified 3-domain × 5-round usage cases (literature / frontier-tech / medicine)
├── README.md                # engine documentation (GitHub-style)
├── README.proposed.md       # GitHub-style review draft
├── write_preliminary_docx.py
├── append_2dot0_to_docx.py
├── code_review_report.md
└── LICENSE                  # MIT
```

Algorithm constants (weights/thresholds: `HEBB_LR`, `EDGE_DECAY`, `BETA`, `REC_TAU`, `MIN_GRAPH`, `CTX_WINDOW`, …) live at the top of `yimai_prophecy.py`.

---

## For Agents / Integration

The Python original is the **easiest** version for another agent to load — no FFI/toolchain limits (unlike the MoonBit port):

**Path A — import as a module (agent has Python):**

```python
from yimai_prophecy import ProphecyEngine
eng = ProphecyEngine()
# ... call any of the 13 class methods ...
```

**Path B — Coze Python code node (no local Python needed):**

1. Create a Coze bot, add a **Python code node**.
2. Paste the entire `yimai_prophecy.py` in (entry is `main(args)`).
3. Upstream nodes assemble `args`; `main` returns a dict that always includes `state`.
4. Store `state` in a Coze variable; pass it back as `args["state"]` on the next call to keep memory across turns.

**Path C — port to another language:** the engine is pure stdlib, zero I/O, with constants that map 1:1 to D1–D8. It ports cheaply to MoonBit / TypeScript / Go by reading the source. (The MoonBit port `yimai_prophecy_moonbit` is the reference implementation of this port.)

---

## Contributing

Issues and pull requests are welcome. The repo's verification is `python yimai_prophecy.py` — please keep the demo green and the Hit@3 ≥ 0.60 when you submit a change. For behavioural/evaluation changes, extend the demo or add a corpus so the evaluation stays honest.

---

## License

MIT — see [`LICENSE`](./yimai-prophecy/LICENSE).

---

## Acknowledgements

- Built in pure Python standard library (`json/math/re/time/random/collections/datetime`) — no third-party dependencies.
- README structure follows conventions of high-star open-source projects (e.g. `sharkdp/bat`, `BurntSushi/ripgrep`) and mirrors the idiomatic layout of the [`yimai_prophecy_moonbit`](https://github.com/Across2005/yimai_prophecy_moonbit) MoonBit port.
- Live usage cases are published on [Coze](https://www.coze.cn); concrete verified cases are the [Domain Usage Cases](#domain-usage-cases-verified-5-round-runs) (three domains × 5 rounds, real engine output).
