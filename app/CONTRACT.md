# Outline SSO Gateway — 应用契约

## 1. 为什么

Outline（团队知识库）是企业内网中内容资产最集中的 Web 应用之一。本应用把 Outline 接入 TOS 的
`.sock` 认证与审计框架：在 TOS 桌面内以 iframe 打开 Outline，同时把 Outline 的 webhook 事件
（文档发布/删除、评论、成员登录/变更）归一化为可审计事件，并可转发到通知通道。

它**不**替代 Outline 自身部署（Outline 仍是独立容器栈）；本应用是 TOS 生态集成入口，在
`gateway-kit` v1 上只新增一个适配器 `outline`，不修改 core。

## 2. 是什么

- 类型：Deb（单包），`application_type=deb`，`type=iframe`，`path=/outline-sso/`
- 默认上游：`http://127.0.0.1:3000`（可在配置页修改）
- 健康探测：`GET {upstream}/_health`（Outline 官方健康端点，返回 `OK`）
- 事件入口：`POST /api/webhook[/outline]`（可选 `X-Webhook-Token`）
- 适配器：`gateway-kit/adapters/outline.py`（`name=outline`）

## 3. 事件映射（Outline webhook → 归一化事件）

Outline 标准 payload：

```json
{"id":"<delivery>","actorId":"<user>","createdAt":"<iso>","event":"<namespace>.<action>",
 "payload":{"id":"<model-id>","model":{...}}}
```

| Outline event | 归一化 event | severity | title/label 来源 |
|---|---|---|---|
| `documents.publish` / `documents.update` / `documents.create` | `document-<action>` | low | `model.title` |
| `documents.delete` / `documents.archive` / `documents.unpublish` | `document-<action>` | high | `model.title` |
| `collections.*` | `collection-<action>` | low（delete=high） | `model.name` |
| `comments.create` | `comment-create` | low | `model.documentId` |
| `users.signin` / `users.create` / `users.update` | `user-<action>` | medium | `model.name` 或 `model.email` |
| `users.delete` / `users.suspend` | `user-<action>` | high | `model.name` 或 `model.email` |
| `groups.*` / `shares.*` | `group-<action>` / `share-<action>` | medium | `model.name` / id |
| 未知/缺事件 | `outline-event` | medium | — |

字段：`project = collectionId || documentId || model id`；`actor = actorId || model.createdBy.id`；
`url = model.url`；`body = model.body || model.description || model.text`，否则回退为 url/collectionId 摘要。
兼容扁平 payload（`{"event": ..., "model": {...}}` 或 `payload` 直接是 model）。

## 4. 边界

- 能碰：`/usr/local/outline-sso/{data,logs}`、`/var/api/outline-sso.sock`、出站 HTTP（健康探测/通知）。
- 不碰：其他应用目录、`/etc`、`/boot`、`docker.sock`、特权/宿主网络；不读写 Outline 数据库。
- 非 root：`User=outline-sso`（`gateway-kit/generate.py` 生成的 systemd 用户隔离 + `ProtectSystem=strict`）。

## 5. 检查项（真实 deb S4）

1. 构建 deb（`/tmp`），`dpkg -i` 安装，systemd 启动 active
2. socket 就绪，认证 401/200
3. `POST /api/config` 写上游 → `GET /api/status` 探测 `/_health` 成功
4. `POST /api/webhook` 标准 `documents.publish` payload → 200 且事件 `document-publish`
5. 审计（`/api/audit`）含 webhook 事件
6. `webui.bz2` 无 `__APP_ID__` 占位符
7. 停止/卸载/清理无残留

## 6. 测试

- 本地 socket：`python3 s1/prod22_umbrel/test_outline_sso.py`（12 项）
- 真实 deb S4：`wsl -u root python3 s1/prod22_umbrel/test_deb_local.py outline-sso reports/outline-work`
- 提交：`bash s1/prod22_umbrel/run_outline_submit.sh`（必须先有 pass 的 `reports/outline-work/s4_result.json`）
