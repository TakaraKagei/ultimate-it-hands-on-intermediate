"""JSON のログを読んで、検索・集計する。

使い方:
    python search_logs.py app.log                      # レベルごとの数
    python search_logs.py app.log order_id=A-1003      # 条件に合う行
    python search_logs.py app.log --trace A-1003       # その注文のリクエストのログを全部
"""

import json
import sys
from collections import Counter
from pathlib import Path


def read_logs(text: str) -> list[dict]:
    """1行ずつ JSON として読む。読めない行は {"level": "UNPARSED", "raw": 行} にする。"""
    records = []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            records.append({"level": "UNPARSED", "raw": line})
    return records


def where(records: list[dict], **conditions) -> list[dict]:
    """すべての条件（キー=値）に合うものを返す。値は文字にして比べる。"""
    return [r for r in records if all(str(r.get(k)) == str(v) for k, v in conditions.items())]


def count_by(records: list[dict], key: str) -> dict:
    """key の値ごとの数を、多い順の辞書で返す（key がないものは数えない）。"""
    return dict(Counter(r[key] for r in records if key in r).most_common())


def trace(records: list[dict], order_id: str) -> list[dict]:
    """order_id を含むログの request_id を探し、その request_id のログを全部、書かれた順に返す。"""
    ids = {r["request_id"] for r in records if r.get("order_id") == order_id and "request_id" in r}
    return [r for r in records if r.get("request_id") in ids]


if __name__ == "__main__":
    records = read_logs(Path(sys.argv[1]).read_text(encoding="utf-8"))
    args = sys.argv[2:]
    if not args:
        print(count_by(records, "level"))
    elif args[0] == "--trace":
        for r in trace(records, args[1]):
            print(r["level"], r["message"], {k: v for k, v in r.items() if k not in ("time", "level", "message", "traceback")})
            if "traceback" in r:
                print(r["traceback"].splitlines()[-1])
    else:
        conditions = dict(a.split("=", 1) for a in args)
        for r in where(records, **conditions):
            print(json.dumps(r, ensure_ascii=False))
