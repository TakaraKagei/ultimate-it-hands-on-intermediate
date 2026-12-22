"""ロードバランサーのつもり。3秒なにも流れない接続は、RSTで切る。"""
import select, socket, struct, threading
IDLE = 3.0
def handle(client):
    up = socket.create_connection(("127.0.0.1", 8080))
    while True:
        r, _, _ = select.select([client, up], [], [], IDLE)
        if not r:
            client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            client.close(); up.close(); return
        for s in r:
            data = s.recv(4096)
            if not data:
                client.close(); up.close(); return
            (up if s is client else client).sendall(data)
srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 9000)); srv.listen()
while True:
    c, _ = srv.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
