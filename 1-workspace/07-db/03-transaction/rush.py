"""バレンタインの夜、残り5席に30人が同時に予約したら？を試す（読んで、動かして使う）。

使い方（07-db/03-transaction フォルダで）:
    python rush.py booking_naive   # 山田さんの処理で試す
    python rush.py booking_db      # 自分で書いた処理で試す
"""

import importlib
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOT = "2027-02-14 18:30"
SEATS = 5
PEOPLE = 30


def main(module_name):
    sys.path.insert(0, str(HERE))
    module = importlib.import_module(module_name)
    path = Path(tempfile.mkdtemp()) / "rush.db"
    con = sqlite3.connect(path)
    con.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    con.execute("INSERT INTO seats VALUES (?, ?)", (SLOT, SEATS))
    con.commit()

    results = []
    start = threading.Barrier(PEOPLE)  # 30人がそろってから、一斉に予約する

    def customer(i):
        start.wait()
        results.append(module.reserve(path, SLOT, f"お客さま{i}"))

    threads = [threading.Thread(target=customer, args=(i,)) for i in range(PEOPLE)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    booked = con.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
    left = con.execute("SELECT left_count FROM seats").fetchone()[0]
    print(f"席の数：{SEATS}　予約できたと返事した人：{results.count(True)}人")
    print(f"予約の表の行：{booked}行　残りの席：{left}")
    print("OK：席の数だけ予約できました" if booked == SEATS and left == 0 else "NG：席の数と予約の数が合いません")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "booking_naive")
