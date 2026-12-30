# spawnguard

![tests](https://img.shields.io/badge/tests-13%20passing-brightgreen)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

**30-second pitch (copy-paste)**
Stop an AI agent from spawning an unbounded swarm of sub-agents and burning your budget. spawnguard reads agent session logs and counts every sub-agent spawn per task, then fires a deterministic alert when fan-out exceeds the ceiling, when execution logs get deleted, or when a single task spins up more agents than it should — each finding carries a rule ID and the exact spawn line, so you can verify the runaway instead of trusting the meter. Zero-dependency Python, one command, exit=1 on critical for CI.

> **守护 AI Agent 的子代理扇出失控，用确定性上限拦截「一句提示烧掉 7.8 万美元」式灾难。**

**解决谁的什么痛点**：一句提示衍生 826 个平行子代理、烧掉 7.8 万美元，或 639 个子代理烧掉单次会话 58% 额度，且执行日志被自动删除。

## 为什么需要它

一句提示衍生 826 个平行子代理、烧掉 7.8 万美元，或 639 个子代理烧掉单次会话 58% 额度，且执行日志被自动删除。

spawnguard 把这些信号变成**可复核的证据**：每条结论带 `file:line` 与规则 ID，
你不必信任工具，可以自己验证。

## 快速开始（中文）

```bash
# 1. 安装（零依赖，Python 3.10+）
pip install -e .

# 2. 跑一次审计（用自带的真实夹具）
spawnguard --input config/spawnguard.json --fail-on none

# 3. 接入 CI 门禁
spawnguard --input config/spawnguard.json --fail-on critical
```

输出含 tasks/spawns/findings，每条带 task:line 与 spawn 计数

## Installation

```bash
pip install -e .
```

Requires Python 3.10+. Zero third-party dependencies.

## Quick Start

```bash
spawnguard --input config/spawnguard.json --fail-on critical
```

## Rules

| 规则 ID | 级别 | 说明 |
|---|---|---|
| `SG001` | critical | 单任务子代理数超过扇出上限 |
| `SG002` | high | 扇出数逼近/无上限 |
| `SG003` | high | 执行日志被自动删除，隐藏失控痕迹 |
| `SG004` | medium | 子代理无超时或成本护栏 |
| `SG005` | medium | 并行扇出爆发超过上限 |
| `SG006` | low | spawn 记录缺少任务或代理标签 |

## Design identity

- **Evidence-based output** — every finding carries a `file:line` and rule ID, reproducible not trusted.
- **Silence is failure** — skips and zero-results always emit a visible note.
- **text/json share one Report** — both exits give the same conclusion.
- **Zero dependencies** — standard library only.

## Limitations

- 输入格式为 JSON 台账/清单，不直接解析各 AI CLI 的原生日志格式。
- 阈值（ceiling/tolerance）为默认值，需按实际环境调参。
- 不做运行时拦截，只做离线审计与门禁判定。

## License

MIT
