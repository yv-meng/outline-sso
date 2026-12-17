# gateway-kit CHANGELOG

格式：`版本 (日期) — 变更类型：说明`。变更类型：breaking / feature / fix。

## 1.0 (2026-12-14)

- 初始契约版本（见 CONTRACT.md v1）。
- feature：core 支持 `/api/webhook/<source>` 子路径，注入 `_source`。
- feature：core 支持可选 `forward` 钩子，投递结果写入 `kind=delivery` 审计。
- feature：core 支持 `webhook_token` 校验（`X-Webhook-Token`）。
- feature：config 支持 `channels`、`routes`、`webhook_token`、`quiet_hours`、`dedup_seconds`。
- feature：adapters 新增 `notify`（跨应用事件归一化 + gotify/ntfy/webhook/SMTP 投递）。
- feature：adapters 新增 `outline`（/_health 健康检查 + documents/collections/comments/users webhook 事件归一化；敏感动作 high）。
- fix：service 模板 `ReadWritePaths` 对不存在的 `/tmp/api` 使用 `-/tmp/api`，避免 226/NAMESPACE。
- fix：generate 复制整个 adapters 包，避免注册表 import 缺文件。
- fix：generate 参数解析去掉前导 `--`（此前 `--app=` 会被当成 `--app` 键）。

## 0.x（无版本记录，2026-12-13 前）

- wekan / pocketbase 适配器与 Deb 打包的初始实现。
