#!/usr/bin/env python3
"""Kiểm tra nhanh Claude API: xác thực key và gửi một tin nhắn ngắn.

Dùng:  python3 scripts/check_claude_api.py [model]
Key lấy từ CLAUDE_API_KEY (hoặc ANTHROPIC_API_KEY). Chỉ dùng thư viện chuẩn.
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.anthropic.com/v1"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "claude-haiku-5-5"


def call(path, body=None):
    key = os.environ.get("CLAUDE_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        sys.exit("Thiếu CLAUDE_API_KEY hoặc ANTHROPIC_API_KEY")
    req = urllib.request.Request(
        f"{API}/{path}",
        data=json.dumps(body).encode() if body else None,
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Lỗi HTTP {e.code} ở /{path}: {e.read().decode()[:300]}")


models = call("models")
print(f"[1/2] Key hợp lệ, {len(models['data'])} model khả dụng")

msg = call("messages", {
    "model": MODEL,
    "max_tokens": 100,
    "messages": [{"role": "user", "content": "Trả lời 1 câu: cờ vua có bao nhiêu ô?"}],
})
text = "".join(b.get("text", "") for b in msg["content"])
u = msg["usage"]
print(f"[2/2] {msg['model']}: {text}")
print(f"      token vào {u['input_tokens']}, ra {u['output_tokens']}")
print("OK")
