"""本地 HTTP 入口：把消息丢进来就记，不等人确认。默认只监听本机。"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import classify as C
from .digest import build as build_digest
from .store import Vault

INDEX = """<!doctype html><meta charset="utf-8"><title>半肥猫记事员</title>
<style>body{font-family:-apple-system,"PingFang SC",sans-serif;max-width:720px;margin:40px auto;padding:0 20px;line-height:1.8}
h1{font-size:22px}textarea{width:100%;height:80px;font-size:15px;padding:10px}
button{padding:8px 18px;font-size:15px;margin-top:8px}pre{background:#f5f5f5;padding:12px;border-radius:6px;white-space:pre-wrap}</style>
<h1>半肥猫记事员</h1>
<p>只做记录，不做建议。</p>
<textarea id="t" placeholder="丢一句话进来"></textarea><br>
<button onclick="send()">记下来</button>
<pre id="o"></pre>
<script>async function send(){const r=await fetch('/note',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:document.getElementById('t').value})});document.getElementById('o').textContent=await r.text();document.getElementById('t').value='';}</script>
"""


def make_handler(vault: Vault):
    class H(BaseHTTPRequestHandler):
        def _send(self, code: int, body: str, ctype: str = "text/plain; charset=utf-8"):
            b = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path.startswith("/digest"):
                text, _ = build_digest(vault)
                return self._send(200, text)
            return self._send(200, INDEX, "text/html; charset=utf-8")

        def do_POST(self):
            if not self.path.startswith("/note"):
                return self._send(404, "not found")
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n).decode("utf-8", "replace")
            try:
                data = json.loads(raw)
                text = (data.get("text") or "").strip()
            except Exception:
                text = raw.strip()
            if not text:
                return self._send(400, "空的了。")
            if C.is_chitchat(text):
                return self._send(200, "（闲聊，不记）")
            cat = C.classify(text)
            vault.add(text, category=cat or C.INBOX)
            return self._send(200, "记下了，归到%s类。" % cat if cat else "记下了，先放收件箱。")

        def log_message(self, *a):
            pass
    return H


def serve(vault: Vault, port: int = 8787, host: str = "127.0.0.1"):
    httpd = HTTPServer((host, port), make_handler(vault))
    print("半肥猫记事员：http://%s:%d  (Ctrl+C 停)" % (host, port))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n收了。")
    finally:
        httpd.server_close()
