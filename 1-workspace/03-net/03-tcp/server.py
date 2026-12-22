"""予約APIのつもりの小さなサーバー。1行受け取るたびに OK を返す（読んで、動かして使う）。"""
import socket
srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 8080)); srv.listen()
while True:
    c, _ = srv.accept()
    with c:
        while True:
            data = c.recv(1024)
            if not data:
                break
            c.sendall(b"OK\n")
