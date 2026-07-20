# 译脉·一致中枢（YiMai Memory Hub）

> 面向国际传播的 Agent 自进化型记忆系统 —— 术语与文化双重一致性的记忆中枢。

译脉（YiMai）是一个为翻译与国际传播场景打造的 Agent 记忆中枢：它让智能体"记住"用户的术语偏好、风格约定与文化适配约束，在翻译与审校时自动召回、检测冲突、并随使用频率与反馈持续自进化。

## 组成

| 目录 | 说明 |
| --- | --- |
| `yimai_memory_engine/` | Python 本地原型：零依赖的自进化记忆引擎（记住 / 召回 / 矛盾剔除 / 自进化 / 统计） |
| `yimai-memory-skill/` | Coze 技能包：可直接粘贴进 Coze 代码节点的纯标准库脚本，承接「译脉·记忆中枢」云端技能 |

## 核心能力

- **信息核对**：识别"记住"指令，校验完整性与有效性，去重。
- **模块化记忆存储**：按类型（常识 / 指令 / 偏好 / 事实 / 文化约束）自动分类为 skill 条目。
- **矛盾剔除与更新询问**：入库时比对已有记忆，检测逻辑冲突，交还用户决定保留策略。
- **自进化记忆更新**：按使用频率 + 反馈自动调优先级，淘汰过时低价值记忆。
- **智能化知识调动**：分级调用（系统总库 → 分类 skill 库 → 记忆条目），按相关性返回。
- **术语 / 文化校验（check）**：规则硬查禁用译法与文化不适配表述，免费代码节点、不耗 LLM token。

## 部署方式

- **Coze 技能**：将 `yimai-memory-skill/scripts/memory_code_node.py` 整段粘贴进 Coze 工作流代码节点即可使用（技能已发布：https://xiaping.coze.com/skill/7f2a8406-58a8-4338-963d-df53e867a78b）。
- **本地引擎**：进入 `yimai_memory_engine/`，执行 `python setup.py install` 或 `install.bat`（Windows）后 `import yimai_memory_engine` 调用。

## 本地私有形态

面向数据主权的本地私有化版本（MoonBit 实现，编译为原生二进制）见独立仓库：**MoonBit-memory**。

## 许可证

MIT License。
