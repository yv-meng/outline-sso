# Outline SSO Gateway CHANGELOG

## 1.0.0 (2026-12-17)

- 初始版本：gateway-kit core 1.0 + adapter `outline`。
- feature：`/_health` 上游健康探测。
- feature：Outline webhook 事件归一化（documents/collections/comments/users/groups/shares/attachments）。
- feature：敏感动作（delete/archive/unpublish/suspend/remove/revoke）severity=high；用户/权限类 medium；内容类 low。
- feature：TOS `.sock` 认证、审计 JSONL、可选 `X-Webhook-Token`、通知通道转发（core 能力）。
