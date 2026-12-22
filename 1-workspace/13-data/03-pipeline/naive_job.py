"""前の担当者が書いた、毎朝の集計の仕組み（読んで、動かして使う）。

使い方: python naive_job.py 2027-03-26
inbox/<日付>.csv を読み、店ごとの売上を summary.csv の最後に書き足す。
"""

import csv
import sys
from collections import defaultdict

day = sys.argv[1]
totals = defaultdict(int)
with open(f"inbox/{day}.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        totals[row["store"]] += int(row["amount"])

with open("summary.csv", "a", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    for store, amount in sorted(totals.items()):
        writer.writerow([day, store, amount])
print(f"{day}：{len(totals)}店ぶんを書き足しました")
