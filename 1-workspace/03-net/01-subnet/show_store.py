"""お店のネットワークの設計・機器の設定・経路を、まとめて確かめる（読んで、動かして使う）。

使い方:
    python show_store.py
"""

import json
from pathlib import Path

from netcalc import diagnose, lookup, split, subnet_info

segments = json.loads(Path("segments.json").read_text(encoding="utf-8"))
devices = json.loads(Path("devices.json").read_text(encoding="utf-8"))
routes = json.loads(Path("routes.json").read_text(encoding="utf-8"))

print("== 192.168.10.0/24 を4つに分けると")
for cidr in split("192.168.10.0/24", 26):
    info = subnet_info(cidr)
    print(f"{cidr:18} 使える {info['first_host']}〜{info['last_host']}（{info['hosts']}台） ブロードキャスト {info['broadcast']}")

print("\n== 機器の設定の問題")
for p in diagnose(devices, segments):
    print(f"{p['device']:10} {p['problem']}")

print("\n== 店のルーターは、どこへ送る？")
for dest in ["192.168.10.140", "10.0.1.25", "10.0.2.8", "1.1.1.1"]:
    r = lookup(routes, dest)
    print(f"{dest:15} → {r['dest']:18} {r['iface']:8} {r['note']}")
