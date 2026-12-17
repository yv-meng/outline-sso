# Outline SSO Gateway

TOS 7 Deb 应用（iframe / .sock）：outline 的 TOS 认证网关、访问审计与 webhook 事件入口。

## 集成点

- 健康检查：`GET /api/status` 探测上游（默认 `http://127.0.0.1:3000`）
- 事件入口：`POST /v2/proxy/outline-sso/api/webhook`（配置到 outline 的 outgoing webhook）
- 审计：`GET /api/audit`，记录访问与 webhook 事件（JSONL，2MB 轮转）
- 认证：平台 `Cookie` + `X-Csrf-Token`（缺失返回 401）

## 构建与提交

```bash
python3 tos-apps/gateway-kit/generate.py --app=outline-sso
# 产物：tos-apps/outline-sso/（4 文件 + DEBIAN + bin + webui.bz2）
```

## 权限与运行时清单

| 权限/路径 | 用途 |
|---|---|
| Unix socket `/var/api/outline-sso.sock` | 平台代理 |
| `/usr/local/outline-sso/data` | 配置与审计日志 |
| User `outline-sso` | 隔离运行 |
| Shared Folder: None | 不使用共享文件夹 |
