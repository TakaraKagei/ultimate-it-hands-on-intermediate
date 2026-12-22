"""毎朝の売上の集計を、何度動かしても同じ結果になり、失敗してもやり直せるように動かす。

inbox/<日付>.csv と inbox/<日付>.done（送り終わった印）を読み、
out/daily/<日付>.csv に店ごとの合計を書く。
"""

import csv
import datetime as dt
import io
import os
import tempfile
import time
from collections import defaultdict
from pathlib import Path


class TransientError(Exception):
    """少し待てば直るかもしれない失敗（ネットワークが一時的に切れた、など）。"""


def write_atomic(path, text):
    """書きかけのファイルが見えないように、同じフォルダの一時ファイルに書いてから置き換える。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def with_retry(func, attempts=3, wait=1.0, sleep=time.sleep):
    """TransientError のときだけ、待つ時間を2倍にしながら、attempts 回まで試す。"""
    for i in range(attempts):
        try:
            return func()
        except TransientError:
            if i == attempts - 1:
                raise
            sleep(wait * 2**i)


def summarize(day, text):
    """1日分の CSV の文字から、店ごとの合計を CSV の文字にする。ほかの日の行があれば ValueError。"""
    totals = defaultdict(lambda: [0, 0])
    for row in csv.DictReader(io.StringIO(text)):
        if row["date"] != day:
            raise ValueError(f"{day} のファイルに {row['date']} の行があります")
        totals[row["store"]][0] += int(row["qty"])
        totals[row["store"]][1] += int(row["amount"])
    if not totals:
        raise ValueError(f"{day} のファイルに、売上の行がありません")
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["date", "store", "qty", "amount"])
    for store in sorted(totals):
        writer.writerow([day, store, *totals[store]])
    return out.getvalue()


def run_day(day, inbox, outdir, read=None, force=False):
    """1日分を集計する。"done"（書いた）・"skipped"（もう書いてある）・"waiting"（まだ届いていない）を返す。"""
    inbox, outdir = Path(inbox), Path(outdir)
    target = outdir / "daily" / f"{day}.csv"
    if target.exists() and not force:
        return "skipped"
    if not (inbox / f"{day}.done").exists():
        return "waiting"
    read = read or (lambda p: Path(p).read_text(encoding="utf-8"))
    text = with_retry(lambda: read(inbox / f"{day}.csv"))
    write_atomic(target, summarize(day, text))
    return "done"


def backfill(start, end, inbox, outdir, read=None):
    """start から end までの毎日を run_day し、{日付: 結果} を返す。"""
    first, last = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    days = [(first + dt.timedelta(n)).isoformat() for n in range((last - first).days + 1)]
    return {day: run_day(day, inbox, outdir, read=read) for day in days}
