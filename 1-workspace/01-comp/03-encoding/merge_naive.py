"""exports/ のCSVを、全部UTF-8だと思って1つにまとめる（読んで、動かして使う）。うまくいかない。

使い方:
    python merge_naive.py
"""

import csv
from pathlib import Path

rows = []
for path in sorted(Path("exports").glob("*.csv")):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        rows.extend(reader)
print(f"{len(rows)} 行をまとめました")
