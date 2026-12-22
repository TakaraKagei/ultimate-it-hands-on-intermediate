"""障害のできごとの記録から、タイムラインと、かかった時間を作る。

使い方:
    python timeline.py incident_events.json
"""

import json
import sys
from datetime import datetime
from pathlib import Path

KINDS = {"change": "変更", "start": "発生", "detect": "検知", "ack": "対応開始", "action": "対応",
         "resolve": "復旧", "customer": "連絡"}


def load_events(path) -> list[dict]:
    events = json.loads(Path(path).read_text(encoding="utf-8"))
    return sorted(events, key=lambda e: e["time"])


def _first(events: list[dict], kind: str) -> datetime:
    for e in events:
        if e["kind"] == kind:
            return datetime.fromisoformat(e["time"])
    raise ValueError(f"{kind} のできごとがありません")


def durations(events: list[dict]) -> dict:
    """発生→検知、検知→対応開始、発生→復旧 の分数を返す。"""
    start, detect = _first(events, "start"), _first(events, "detect")
    ack, resolve = _first(events, "ack"), _first(events, "resolve")
    minutes = lambda a, b: int((b - a).total_seconds() // 60)
    return {"detect_min": minutes(start, detect), "ack_min": minutes(detect, ack), "resolve_min": minutes(start, resolve)}


def to_markdown(events: list[dict]) -> str:
    """「| 時刻 | 種類 | できごと |」の表を返す。時刻は HH:MM。"""
    lines = ["| 時刻 | 種類 | できごと |", "|---|---|---|"]
    for e in events:
        lines.append(f"| {e['time'][11:16]} | {KINDS.get(e['kind'], e['kind'])} | {e['text']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    events = load_events(sys.argv[1])
    d = durations(events)
    print(to_markdown(events))
    print()
    print(f"発生から検知まで {d['detect_min']}分、検知から対応開始まで {d['ack_min']}分、発生から復旧まで {d['resolve_min']}分")
