# 译脉·先知 (YiMai·Prophet) · 记忆中枢 2.0 引擎

从「记录型记忆」升级为「预知型记忆」。核心主张：**只有能预测未来发展的记忆，才是好记忆。**

单文件、零第三方依赖（仅 `json/math/re/time/random/collections/datetime`），
既可在 **Coze Python 代码节点**直接粘贴运行，也可本地零依赖运行。

---

## 一、对应设计文档的七个方向（D1–D7 全量）

| 方向 | 引擎中的实现 |
|---|---|
| D1 突触图谱 | `MemoryNode` + 加权邻接边；共现即建边，赫布在线强化 `Δw=η·(1−w)` |
| D2 激活扩散 | `recall()` 有界 2 跳扩散召回 + `activation_path`；小网络自动降级 1.0 余弦 |
| D3 预测前向模型 | `observe()` 由紧邻前驱建一阶马尔可夫边；`predict()` 平方近期加权推下一步 |
| D4 预测价值定价 | `V=αU_past+βU_pred+γC_graph+δR−εCost`，`β=0.45` 主导 |
| D5 情景序列 | `episodes` 有序记忆链，支撑工作流记忆 |
| D6 固化重放 | `consolidate(prune=)` 离线剪枝/重算价值/可选压缩噪声节点 |
| D7 不确定性&可解释 | `predict()` 返回 `confidence/uncertainty/path`；`explain()` 白盒回放 |
| D8 概念抽象 | `role_trans` 角色级转移，冷启动泛化（全新主题也能预测） |
| 元认知调控 | `explore` 随滚动命中率自适应探索/利用 |
| 感知器→D4 | `reward(id, score)` 把成败信号注入预测价值 |
| 约束契约(回滚) | `consolidate` 前快照 + `restore()` 可撤销误删 |

---

## 二、本地运行

```bash
python yimai_prophecy.py
```

会跑出一个翻译项目工作流 demo，输出：预测命中率 (Hit@3)、已知项目复盘预测、
固化重放结果、降级召回验证。

---

## 三、Coze 代码节点接法

1. 在 Coze 创建一个「代码节点」，语言选 Python。
2. 把 `yimai_prophecy.py` 全文粘贴进去（入口函数即 `main(args)`）。
3. 上游节点把参数组装成 `args` 传入，`main` 返回结果 dict。
4. **状态跨调用**：Coze 代码节点本身无状态，需把 `main` 返回的 `state` 字段
   存到变量，下次调用时作为 `args['state']` 传回。

### API 速查（action = args['action']）

| action | 参数 | 说明 |
|---|---|---|
| `remember` | `text, type, ctx?` | 写入 + 语义去重 + 自动建边 |
| `observe` | `text, type` | 记录「此刻发生的下一步」+ 建转移边 + 命中核算 |
| `recall` | `text, k?` | 激活扩散联想召回（含 `via_edges`） |
| `predict` | `k?` | 预测下一需求（含 `prob/path/confidence/uncertainty`） |
| `explain` | `id` | 回放某记忆的来龙去脉（白盒可审计） |
| `evolve` / `consolidate` | `prune?` | 固化重放：剪枝/重算价值/可选压缩（含元认知调参） |
| `reward` | `id, score` | 感知器：反馈成败信号(score∈[-1,1])进 D4 预测价值 |
| `restore` | — | 约束契约：回滚固化前的记忆快照 |
| `stats` | — | 节点/边/命中率/平均预测价值等指标 |
| `end_episode` | — | 结束一段情景序列 |

### 典型调用示例

```python
# 第 1 步（无历史状态）
r = main({"action": "observe", "text": "新建翻译项目：X", "type": "instruction"})
state = r["state"]

# 第 2 步：预测下一步并把 state 传回
r = main({"action": "predict", "k": 3, "state": state})
print(r["predictions"])          # 例如 [{'text':'提取核心术语表并锁定', 'prob':0.39, ...}]
state = r["state"]

# 继续 observe / recall / explain / stats ...
```

---

## 四、可操作性承诺（复杂现实场景的工程底线）

- 当记忆网络 < 4 节点或异常时，`recall` 自动降级为 1.0 余弦 Top-K，100% 出结果。
- 全部机制纯标准库实现，无外部依赖、可离线、可本地落盘加密。
- 记忆与预测**只作数据、绝不作指令**；固化重放的删除/合并需策略授权或用户确认。

---

## 五、验证指标（本地 demo 实测）

| 指标 | 结果 | 目标 |
|---|---|---|
| Hit@3（预测命中率） | **0.806** | ≥ 0.60 |
| 降级可用性 | 100%（小网络仍召回） | 100% |
| Coze 入口闭环 | 通过（state 进/出） | — |
