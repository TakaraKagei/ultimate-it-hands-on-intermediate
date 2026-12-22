"""予約APIの、HTTPSのサーバー（練習用）。HTTPで来たら、HTTPSへ転送する（読んで、動かして使う）。

使い方:
    python https_server.py certs/server.crt certs/server.key
    （HTTPS は 8443 番、HTTP は 8080 番で待ち受ける）
"""

import json
import ssl
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MENU = [{"id": "latte", "name": "カフェラテ", "price": 550}, {"id": "blend", "name": "ブレンド", "price": 450}]
SECURITY_HEADERS = {
    "Strict-Transport-Security": "max-age=31536000",
    "X-Content-Type-Options": "nosniff",
}


class Api(BaseHTTPRequestHandler):
    server_version = "KomorebiAPI/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def send(self, status, body=b"", content_type="application/json; charset=utf-8", headers=None):
        self.send_response(status)
        for k, v in {**SECURITY_HEADERS, **(headers or {})}.items():
            self.send_header(k, v)
        if body or status not in (204, 304):
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/menu":
            self.send(200, json.dumps(MENU, ensure_ascii=False).encode(), headers={"Cache-Control": "max-age=60"})
        elif self.path == "/":
            self.send(200, "<h1>こもれび珈琲 予約</h1>".encode(), "text/html; charset=utf-8", {"Cache-Control": "no-cache"})
        else:
            self.send(404, b'{"error": "not found"}')

    do_HEAD = do_GET

    def do_POST(self):
        if self.path != "/api/orders":
            self.send(405, b'{"error": "method not allowed"}', headers={"Allow": "GET, HEAD"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        order = json.loads(self.rfile.read(length) or b"{}")
        if order.get("item") not in {m["id"] for m in MENU}:
            self.send(400, b'{"error": "unknown item"}')
            return
        self.send(201, json.dumps({"order_id": "A-1001", **order}).encode(), headers={"Location": "/api/orders/A-1001", "Cache-Control": "no-store"})

    def do_DELETE(self):
        self.send(405, b'{"error": "method not allowed"}', headers={"Allow": "GET, HEAD, POST"})


class Redirect(BaseHTTPRequestHandler):
    https_port = 8443
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        host = self.headers.get("Host", "localhost").split(":")[0]
        port = "" if self.https_port == 443 else f":{self.https_port}"
        self.send_response(301)
        self.send_header("Location", f"https://{host}{port}{self.path}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_HEAD = do_GET


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        """証明書を信用しなかった相手が、途中で切ったときなどの表示を出さない。"""


def serve(cert, key, https_port=8443, http_port=8080):
    """HTTPS と HTTP（転送だけ）のサーバーを、裏で動かし始めて、2つを返す。"""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert, key)
    https = QuietServer(("127.0.0.1", https_port), Api)
    https.socket = ctx.wrap_socket(https.socket, server_side=True)
    handler = type("R", (Redirect,), {"https_port": https.server_address[1]})
    http = QuietServer(("127.0.0.1", http_port), handler)
    for s in (https, http):
        threading.Thread(target=s.serve_forever, daemon=True).start()
    return https, http


if __name__ == "__main__":
    https, http = serve(sys.argv[1], sys.argv[2])
    print(f"HTTPS: https://localhost:{https.server_address[1]}/  HTTP: http://localhost:{http.server_address[1]}/（Ctrl+C で止める）")
    threading.Event().wait()
