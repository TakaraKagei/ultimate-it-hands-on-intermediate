"""Cookie のやり取りを見るための、小さなサーバー（読んで、動かして調べる）。

使い方:
    python demo_server.py
    （別のターミナルで）curl -i http://localhost:8001/
"""

from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        cookie = self.headers.get("Cookie", "")
        visits = 1
        for part in cookie.split(";"):
            name, _, value = part.strip().partition("=")
            if name == "visits" and value.isdigit():
                visits = int(value) + 1
        body = f"{visits}回目の来店です\n".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Set-Cookie", f"visits={visits}; Path=/; HttpOnly")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("http://localhost:8001/ で待っています（止めるときは Ctrl+C）")
    HTTPServer(("localhost", 8001), Handler).serve_forever()
