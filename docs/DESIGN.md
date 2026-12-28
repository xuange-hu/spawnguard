# Design — spawnguard

## 设计身份

**证据式输出**：每条结论必须带 `file:line`（或 `task:line` / `skill:line` / `ledger:line`）
与规则 ID，让结论可复核而非被信任。

**静默即失败**：跳过、返回零结果、无上限输出，都比显式报错更危险。
所有跳过路径都产出可见提示，输出有上限且写出被抑制数量。

**text/json 双出口共用同一份 Report**：两个出口必须给出同一结论，
避免「同一命令一个退出码一个裸栈」。

**零第三方依赖**：能在标准库内实现的解析不引第三方包。

## 规则表

| 规则 ID | 级别 | 说明 |
|---|---|---|
| `SG001` | critical | 单任务子代理数超过扇出上限 |
| `SG002` | high | 扇出数逼近/无上限 |
| `SG003` | high | 执行日志被自动删除，隐藏失控痕迹 |
| `SG004` | medium | 子代理无超时或成本护栏 |
| `SG005` | medium | 并行扇出爆发超过上限 |
| `SG006` | low | spawn 记录缺少任务或代理标签 |

## 数据流

```
config/spawnguard.json  →  analyze()  →  Report  →  text / json 渲染  →  --fail-on 门禁
```

`analyze()` 是纯函数，输入 dict 输出 Report，无副作用，便于测试。
