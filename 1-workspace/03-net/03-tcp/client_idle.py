"""予約APIに、ロードバランサー（idle_lb.py）を通して、2回注文を送る（読んで、動かして使う）。
1回目のあと5秒待つので、そのあいだに、ロードバランサーが接続を切る。

使い方（ターミナルを3つ使う）:
    python server.py
    python idle_lb.py
    python client_idle.py
"""

import socket
import time

sock = socket.create_connection(("127.0.0.1", 9000))
sock.sendall(b"POST /orders\n")
print("1回目：", sock.recv(100))
time.sleep(5)
try:
    sock.sendall(b"POST /orders\n")
    print("2回目：", sock.recv(100))
except OSError as e:
    print("2回目：", type(e).__name__, e)
