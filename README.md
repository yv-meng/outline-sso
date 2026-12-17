# Outline SSO Gateway

在 Outline 知识库之上增加 TOS 单点登录、访问审计与文档事件接入的 Deb 应用。

## 为什么

Outline 是团队文档与知识库的集中地，但：

- 没有 TOS 单点登录，用户要单独维护一套账号；
- 没有平台级访问审计；
- 文档发布/删除、评论、成员登录等事件无法进入 NAS 的统一审计链路。

本应用补上这三件事，不修改 Outline 本身。

## 与现有集成版的差异

| 维度 | Wekan | PocketBase | Gitea | Uptime Kuma | Changedetection.io | Vaultwarden | Outline |
|---|---|---|---|---|---|---|---|
| 健康检查 | `/api/info` | `/api/health` | `/api/healthz` | `/` | `/` | `/alive` | `/_health` |
| 事件模型 | card/list/board | collection/record | push/PR/issue/release | monitor down/up/pending | watch-changed/watch-test | login/export/breach | document/collection/comment/user |
| 关键字段 | board/card/user | collection/record/action | ref/commits/PR/issue/tag | heartbeat/monitor | watch.uuid/title/url + diff | user/device/ip | event/payload.id/payload.model/actorId |
| 审计语义 | 看板操作 | 数据记录变更 | 代码协作事件 | 监控状态变化 | 页面内容变更（diff 摘要） | 安全事件风险分级 | 内容发布/删除 + 成员/权限变更 |

适配器、事件语义、健康检查均独立，不是同一模板改名。

## 事件映射

Outline webhook payload：`{"event":"documents.publish","actorId":...,"payload":{"id":...,"model":{...}}}`。

| Outline event | 归一化 event | severity |
|---|---|---|
| `documents.publish` / `update` / `create` | `document-<action>` | low |
| `documents.delete` / `archive` / `unpublish` | `document-<action>` | high |
| `collections.*` | `collection-<action>` | low（delete=high） |
| `comments.create` | `comment-create` | low |
| `users.signin` / `create` / `update` | `user-<action>` | medium |
| `users.delete` / `suspend` | `user-<action>` | high |
| `groups.*` / `shares.*` | `group-<action>` / `share-<action>` | medium |

字段：`project=collectionId||documentId||model id`；`actor=actorId||model.createdBy.id`；`url=model.url`。

## TOS 集成点

- `.sock` 模式：`/var/api/outline-sso.sock`（0660），平台 nginx 8181 代理。
- 认证契约：`Cookie`（TMSESSNAME）+ `X-Csrf-Token`，缺失 401。
- iframe 管理页：`webui.bz2`，配置上游、查看健康与事件审计。
- 审计：JSONL，2MB 轮转。
- 打包：Deb 单包。
- 健康检查：`GET {upstream}/_health`（Outline 官方健康端点，返回 `OK`）。
- 事件入口：`/v2/proxy/outline-sso/api/webhook/outline`（在 Outline Settings → Webhooks 配置，可选 `X-Webhook-Token`）。

## 结构

```
gateway-kit/     # 共享组件（socket/认证/审计/适配器/打包）
app/             # 生成的 Outline 集成应用包（Deb 源码）
```

## 构建与测试

```bash
python3 gateway-kit/generate.py \
  --app=outline-sso --name='Outline SSO Gateway' \
  --adapter=outline --upstream=http://127.0.0.1:3000 \
  --repo=https://github.com/yv-meng/outline-sso

# 本地 socket 测试
python3 test_outline_sso.py
```

## 配置

| 路径 | 用途 |
|---|---|
| `/var/api/outline-sso.sock` | 平台代理 socket（0660） |
| `/usr/local/outline-sso/data` | 配置与审计 |
| `/usr/local/outline-sso/logs` | 日志 |
| Shared Folder: None | 不使用共享文件夹 |

## 隐私

不接收、不存储文档正文之外的内容；审计只记录事件元数据（事件名、model 标题/URL/collectionId、actorId、时间）。数据留在 NAS 本地。

## 许可

- 应用代码：MIT（见 LICENSE）
- Outline 上游：见上游仓库许可（不作为本仓库代码分发）
