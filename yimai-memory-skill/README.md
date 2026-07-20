# 译脉·记忆中枢（YiMai Memory Hub）— Coze 技能

OpenClaw 创新挑战赛道 · 技能类提交物。面向翻译与国际传播场景的 Agent 自进化长期记忆底座，可直接在 Coze（coze.cn）云端运行，零服务器、零外部依赖。

## 文件清单
- `SKILL.md` — 技能元信息与说明（可导入为 Agent 技能 / 人设引用）。
- `scripts/memory_code_node.py` — Coze 代码节点脚本（方式一，纯云端，方案 B）。
- `README.md` — 本文。

> 本地优先版本（API 插件 / 方案 A，真·私有，由 MoonBit 版承接）见仓库 `openclaw-memory-skill/references/` 与 `AL-world-moonbit/`。

## 在 Coze 上直接使用（推荐参赛路径）

1. 打开 Bot → 工作流 → 新建，拖入「代码节点」，语言选 **Python**。
2. 将 `scripts/memory_code_node.py` 的**全部内容**粘贴进代码框。
3. 输入参数（与代码 `args.params` 对应）：
   - `action`：`remember` / `recall` / `evolve` / `stats`
   - `content`：记忆原文或检索问句
   - `store`：记忆库 JSON 字符串（用「工作流变量」`memory_store` 承接并回传）
   - 可选：`mtype`（强制类型）、`top_k`
4. 输出参数：`result`、`store`、`isSuccess`。
5. 新建变量 `memory_store`（初始值 `{}`），连成「开始 → 代码节点 → 结束」，把节点返回 `store` 写回变量，下一轮再作为输入，即可**跨轮持久记忆**。
6. 在「人设与回复逻辑」中引用该工作流，或用「选择器/意图」按 action 路由。

## 验收（已闭环自检）
用模拟 Coze `Args/Output` 的本地桩已跑通全链路：
- `remember` 写入并自动分类（术语→common_sense、风格→preference）
- `stats` 正确计数与分类
- `recall` 返回带优先级/相似度排序的相关记忆
- `evolve` 重算优先级并标记淘汰
- 重复写入自动去重（相似度 ≥ 0.92 跳过）
- 全部返回 `isSuccess=true` 且含 `result`/`store` 字段 → 可直接上 Coze 代码节点

## 与本地原型的区别
本技能把 `yimai_memory_engine` 原型引擎的核心算法（分类/去重/矛盾检测/分级检索/自进化）**内联进 Coze 云端代码节点**，二者行为一致；记忆存于 Coze 工作流变量（方案 B），本地私有能力由 MoonBit 版（AL-world-moonbit）独立承接。

## 提交到 OpenClaw 创新赛道（技能类）清单
- 项目类型：技能（Skills）
- 项目名称：译脉·记忆中枢
- 项目简介：见《A 方案初赛设计文档》
- 项目链接：Coze 公开永久分享链接（在 coze.cn 发布 Bot 后获取）
- 设计方案：思路 / 功能 / 优势（本 SKILL.md + A 方案文档）
- 试用效果：**技能文件夹 + 对话记录**（本文件夹 + 《译脉_试用效果_对话记录.md》）
