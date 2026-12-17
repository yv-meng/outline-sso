"""Outline SSO Gateway 本地测试：文档/评论/用户事件归一化、认证、审计。"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
SOCK = "/tmp/outline-sso-test.sock"
DATA = tempfile.mkdtemp(prefix="outline-sso-test-")


def request(method: str, path: str, body: bytes | None = None, headers: dict | None = None) -> tuple[int, str]:
    import http.client

    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.settimeout(8)
    client.connect(SOCK)

    class UnixConnection(http.client.HTTPConnection):
        def __init__(self):
            super().__init__("localhost")

        def connect(self):
            self.sock = client

    conn = UnixConnection()
    conn.request(method, path, body=body, headers=headers or {})
    response = conn.getresponse()
    payload = response.read().decode("utf-8", "replace")
    conn.close()
    return response.status, payload


def main() -> int:
    if os.path.exists(SOCK):
        os.unlink(SOCK)
    env = {**os.environ, "SOCKET_PATH": SOCK, "DATA_DIR": DATA, "AUTH_DISABLED": "0"}
    proc = subprocess.Popen(
        [sys.executable, str(APP / "bin" / "gateway_server.py"), "--app", "outline-sso", "--adapter", "outline"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    failures = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail[:200]}")
        if not ok:
            failures.append(name)

    try:
        for _ in range(30):
            if os.path.exists(SOCK):
                break
            time.sleep(0.3)
        check("socket_ready", os.path.exists(SOCK))

        status, _ = request("GET", "/api/health")
        check("auth_401", status == 401, str(status))
        auth = {"Cookie": "TMSESSNAME=test; X-Csrf-Token=csrf", "X-Csrf-Token": "csrf"}
        status, body = request("GET", "/api/health", headers=auth)
        check("auth_200", status == 200, body[:120])

        # 健康探测 URL 契约
        sys.path.insert(0, str(ROOT / "gateway-kit"))
        from adapters import outline as outline_adapter  # noqa: E402

        check("health_url", outline_adapter.health_url("http://127.0.0.1:3000/") == "http://127.0.0.1:3000/_health")

        publish = {
            "id": "delivery-1",
            "actorId": "user-1",
            "createdAt": "2026-12-17T10:00:00.000Z",
            "event": "documents.publish",
            "payload": {
                "id": "doc-1",
                "model": {
                    "id": "doc-1",
                    "title": "Q4 Roadmap",
                    "url": "/doc/q4-roadmap-abc",
                    "collectionId": "col-1",
                },
            },
        }
        status, body = request("POST", "/api/webhook/outline", json.dumps(publish).encode(), {"Content-Type": "application/json"})
        check("document_publish", status == 200 and '"event": "document-publish"' in body, body[:200])
        parsed = outline_adapter.parse_event(publish)
        check("parse_publish", parsed["event"] == "document-publish" and parsed["severity"] == "low"
              and "Q4 Roadmap" in parsed["title"] and parsed["project"] == "col-1"
              and parsed["actor"] == "user-1" and parsed["url"] == "/doc/q4-roadmap-abc", json.dumps(parsed))

        delete = {
            "event": "documents.delete",
            "actorId": "user-2",
            "payload": {"id": "doc-2", "model": {"id": "doc-2", "title": "Old notes", "collectionId": "col-1"}},
        }
        status, body = request("POST", "/api/webhook/outline", json.dumps(delete).encode(), {"Content-Type": "application/json"})
        check("document_delete_high", status == 200 and '"event": "document-delete"' in body, body[:200])
        parsed = outline_adapter.parse_event(delete)
        check("parse_delete", parsed["event"] == "document-delete" and parsed["severity"] == "high", json.dumps(parsed))

        signin = {
            "event": "users.signin",
            "payload": {"id": "user-3", "model": {"id": "user-3", "name": "Awa", "email": "awa@example.com"}},
        }
        status, body = request("POST", "/api/webhook/outline", json.dumps(signin).encode(), {"Content-Type": "application/json"})
        check("user_signin", status == 200 and '"event": "user-signin"' in body, body[:200])
        check("parse_signin", outline_adapter.parse_event(signin)["severity"] == "medium"
              and "Awa" in outline_adapter.parse_event(signin)["title"], json.dumps(outline_adapter.parse_event(signin)))

        comment = {
            "event": "comments.create",
            "payload": {"id": "comment-1", "model": {"id": "comment-1", "documentId": "doc-1", "body": "Nice plan"}},
        }
        status, body = request("POST", "/api/webhook/outline", json.dumps(comment).encode(), {"Content-Type": "application/json"})
        check("comment_create", status == 200 and '"event": "comment-create"' in body, body[:200])

        status, body = request("GET", "/api/audit?limit=20", headers=auth)
        check("audit", status == 200 and "outline" in body and "document-publish" in body and "document-delete" in body, body[:200])
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

    print("failures", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
