"""こもれび珈琲の予約API（練習用の小さなサーバー）。"""

import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "8080"))
SECRET = os.environ.get("APP_SECRET")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = b'{"status": "ok"}\n'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/crash":
            print("ERROR 予期しないエラーで止まります（練習用）", flush=True)
            os._exit(1)
        else:
            self.send_error(404)

    def log_message(self, fmt, *args):
        print("INFO " + fmt % args, flush=True)


if SECRET is None:
    print("ERROR APP_SECRET がありません。EnvironmentFile を確かめてください", file=sys.stderr, flush=True)
    sys.exit(1)
print(f"INFO 予約APIを {PORT} 番ポートで起動しました（ユーザー：{os.environ.get('USER', '?')}）", flush=True)
HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
