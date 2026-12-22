"""DNSサーバーに、UDPで1回問い合わせる（読んで、動かして使う）。

使い方:
    python ask.py サーバーのIPアドレス 名前 種類
    例：python ask.py 1.1.1.1 example.com A
"""

import random
import socket
import sys

from mini_dns import build_query, parse_response

server, name, qtype = sys.argv[1], sys.argv[2], sys.argv[3].upper()
query = build_query(name, qtype, random.randrange(65536))
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    sock.settimeout(3)
    sock.sendto(query, (server, 53))
    data, _ = sock.recvfrom(4096)
result = parse_response(data)
print(f"状態：{result['rcode']}　権威のある答え：{'はい' if result['aa'] else 'いいえ'}")
for r in result["answers"]:
    print(f"{r['name']:32} {r['ttl']:6} {r['type']:5} {r['value']}")
for r in result["authority"]:
    print(f"（権威）{r['name']:26} {r['ttl']:6} {r['type']:5} {r['value']}")
