"""captures/ の記録を、接続ごとにまとめて表示する（読んで、動かして使う）。

使い方:
    python show_captures.py
"""

from pathlib import Path

from tcp_tools import connections, describe

for path in sorted(Path("captures").glob("*.txt")):
    print(f"== {path.name}")
    for packets in connections(path.read_text(encoding="utf-8").splitlines()):
        d = describe(packets)
        print(f"  {d['client']} → {d['server']}")
        print(f"    ハンドシェイク：{'できた' if d['handshake'] else 'できなかった'}　結果：{d['result']}　閉じた側：{d['closed_by']}")
        print(f"    送ったバイト数：{d['bytes']}　SYNの送り直し：{d['syn_retries']}回　いちばん長い無言：{d['longest_idle']}秒")
