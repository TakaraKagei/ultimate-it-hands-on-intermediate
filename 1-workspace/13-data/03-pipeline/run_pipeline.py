"""pipeline.py を使って、決めた期間の集計を動かす（読んで、動かして使う）。

使い方: python run_pipeline.py 2027-03-24 2027-03-28
毎朝 cron や systemd のタイマーで動かすときも、このように期間を決めて動かす。
"""

import sys

from pipeline import backfill

LABELS = {"done": "書いた", "skipped": "もう書いてある", "waiting": "まだ届いていない"}

start, end = sys.argv[1], sys.argv[2]
for day, status in backfill(start, end, "inbox", "out").items():
    print(f"{day}：{LABELS[status]}")
