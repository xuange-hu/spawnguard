# Contributing to spawnguard

感谢你关注 **spawnguard**。这是一个零依赖、证据式输出的审计工具，欢迎贡献。

## 开发

1. 克隆仓库，`cd spawnguard`
2. 无需安装第三方依赖，直接用 Python 3.10+ 运行：
   ```bash
   python -m pytest tests/ -q
   ```
3. 本地端到端验证：
   ```bash
   PYTHONPATH=src python -m spawnguard --input config/spawnguard.json --fail-on high
   ```

## 提交规范

- 每条规则变更必须同步更新 `README.md` 的规则表与 `config/` 夹具
- 新增规则必须带回归测试，且测试覆盖 text/json 双出口一致性
- 遵循「静默即失败」：任何跳过或归零都必须产出可见提示
- 不引入第三方运行时依赖；可选项一律放 extras

## 门禁

`--fail-on` 支持 `none|critical|high|medium|low`，可直接接入 CI。
text 与 json 两个出口共用同一份 Report，保证同一输入同一结论。
