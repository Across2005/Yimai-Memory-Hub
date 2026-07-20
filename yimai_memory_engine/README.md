# OpenClaw 本地自进化记忆系统（可运行原型）

本地私有、模块化、自进化的 Agent 长期记忆基座。零强制依赖，纯 Python 3.10+ 即可运行。

## 快速开始

```bash
cd yimai_memory_engine
python -m yimai_memory_engine remember "用户偏好中文技术文档，术语统一用简体" --type preference
python -m yimai_memory_engine remember "翻译时必须保留原文段落编号"
python -m yimai_memory_engine recall "术语怎么处理"
python -m yimai_memory_engine evolve
python -m yimai_memory_engine stats
```

记忆默认存于当前目录 `memory/`，可用环境变量 `OPENCLAW_MEMORY_ROOT` 或 `--root` 指定。

## 加密（可选）

```bash
python -m yimai_memory_engine --passphrase "你的口令" remember "敏感偏好" --type preference
```
依赖 `cryptography`（未安装时自动回退为轻量混淆，仅演示用）。

## 运行测试

```bash
python -m yimai_memory_engine.tests.test_system
```

## 模块映射

见 `OpenClaw自进化记忆系统_实现落地与可行性扩展.md`。
