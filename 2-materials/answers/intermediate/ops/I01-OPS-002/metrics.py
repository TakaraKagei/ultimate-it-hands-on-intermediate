"""リクエストの記録から、1分ごとのメトリクスを作り、アラートの決まりを当てはめる。

使い方:
    python metrics.py requests.csv alerts.yml
"""

import csv
import math
import sys
from pathlib import Path

import yaml

OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b}


def load_requests(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [{**r, "status": int(r["status"]), "latency_ms": int(r["latency_ms"])} for r in csv.DictReader(f)]


def percentile(values: list[float], p: float):
    """nearest-rank 法のパーセンタイル。小さい順に並べて、ceil(p/100 × 個数) 番目。空なら None。"""
    if not values:
        return None
    if not 0 < p <= 100:
        raise ValueError("p は 0 より大きく 100 以下にしてください")
    ordered = sorted(values)
    return ordered[math.ceil(p / 100 * len(ordered)) - 1]


def per_minute(requests: list[dict]) -> list[dict]:
    """1分ごとに、数・エラー率（5xx の割合）・平均・p50・p95 をまとめ、時刻の順に返す。"""
    groups: dict[str, list[dict]] = {}
    for r in requests:
        groups.setdefault(r["time"][11:16], []).append(r)
    series = []
    for minute in sorted(groups):
        rows = groups[minute]
        latencies = [r["latency_ms"] for r in rows]
        errors = sum(1 for r in rows if r["status"] >= 500)
        series.append({
            "minute": minute,
            "count": len(rows),
            "error_rate": round(errors / len(rows), 4),
            "avg_ms": round(sum(latencies) / len(latencies)),
            "p50_ms": percentile(latencies, 50),
            "p95_ms": percentile(latencies, 95),
        })
    return series


def evaluate(series: list[dict], rule: dict) -> list[tuple[str, str]]:
    """決まりを1分ずつ当てはめ、(分, "firing" か "resolved") のリストを返す。

    条件を for_minutes 分続けて満たした分に firing（for_minutes が 0 なら、満たした最初の分）。
    firing のあと、条件を満たさなくなった分に resolved。
    """
    events, streak, firing = [], 0, False
    need = max(rule.get("for_minutes", 0), 1)
    check = OPS[rule["op"]]
    for point in series:
        if check(point[rule["metric"]], rule["threshold"]):
            streak += 1
            if not firing and streak >= need:
                firing = True
                events.append((point["minute"], "firing"))
        else:
            streak = 0
            if firing:
                firing = False
                events.append((point["minute"], "resolved"))
    return events


if __name__ == "__main__":
    series = per_minute(load_requests(sys.argv[1]))
    rules = yaml.safe_load(Path(sys.argv[2]).read_text(encoding="utf-8"))["rules"]
    for rule in rules:
        for minute, state in evaluate(series, rule):
            print(f"{minute}  {state:8} {rule['name']}（{rule['severity']}）")
