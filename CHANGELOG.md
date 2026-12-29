# Changelog

## [0.1.1] - 2026-12-29

### Fixed
- 修复 findings 文本渲染按严重度排序（此前 medium 被字典序排到 low 之后）
- 修复 spawns 非 list 时抛 TypeError，改为记 note 并置空
## [0.1.0] - 2026-12-28

### Added
- 初始版本：6 条审计规则（SG001, SG002, SG003, SG004, SG005, SG006）
- 零第三方依赖，text/json 双出口共用同一份 Report
- `--fail-on` 门禁退出码，可直接接入 CI
- 证据式输出：每条结论带 `file:line` 与规则 ID，可自行复核
- 英文 README + 中文快速入门、CONTRIBUTING、DESIGN、MIT LICENSE
- GitHub Actions CI（4 条 Python 版本腿 + badge-check）
