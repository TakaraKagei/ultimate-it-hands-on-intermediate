"""メモリ・ファイル・データベース・ネットワークから読む時間を測る（読んで、動かして使う）。

使い方:
    python measure.py
"""

import json, sqlite3, threading, time, urllib.request
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

menu = {f"item{i}": {"name": f"メニュー{i}", "price": 400 + i} for i in range(50)}
Path("menu.json").write_text(json.dumps(menu, ensure_ascii=False), encoding="utf-8")
con = sqlite3.connect("cafe.db")
con.execute("CREATE TABLE IF NOT EXISTS menu (id TEXT PRIMARY KEY, name TEXT, price INT)")
con.execute("DELETE FROM menu")
con.executemany("INSERT INTO menu VALUES (?,?,?)", [(k, v["name"], v["price"]) for k, v in menu.items()])
con.commit()

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = HTTPServer(("127.0.0.1", 0), Quiet)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}/menu.json"

def bench(label, fn, n):
    fn()
    t = time.perf_counter()
    for _ in range(n): fn()
    per = (time.perf_counter() - t) / n
    print(f"{label:28} {per*1e6:10.2f} マイクロ秒")
    return per

base = bench("メモリ（辞書から1件）", lambda: menu["item7"], 1_000_000)
bench("ファイル（読んでJSONにする）", lambda: json.loads(Path("menu.json").read_text(encoding="utf-8"))["item7"], 2000)
bench("SQLite（1件を検索）", lambda: con.execute("SELECT name, price FROM menu WHERE id=?", ("item7",)).fetchone(), 20000)
bench("HTTP（同じPCのサーバー）", lambda: urllib.request.urlopen(url).read(), 300)
srv.shutdown()
