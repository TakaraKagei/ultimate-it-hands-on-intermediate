"""I01-OPS-002-H1 のチェック内容。"""

import os
from pathlib import Path

import yaml

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def test_1_パーセンタイル():
    m = load("metrics")
    values = [100, 900, 120, 110, 130, 140, 150, 160, 170, 180]
    assert m.percentile(values, 50) == 140, "nearest-rank：小さい順に並べて ceil(p/100×個数) 番目"
    assert m.percentile(values, 95) == 900
    assert m.percentile(values, 90) == 180
    assert m.percentile([5], 99) == 5 and m.percentile([], 95) is None, "1個ならその値、空なら None"
    assert m.percentile(values, 100) == 900
    try:
        m.percentile(values, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("p が 0 以下なら ValueError にしよう")


def req(t, status, ms):
    return {"time": f"2027-02-14T{t}", "path": "/reservations", "status": status, "latency_ms": ms}


def test_2_1分ごとにまとめる():
    m = load("metrics")
    rows = [req("12:01:05", 200, 100), req("12:00:10", 200, 300), req("12:00:50", 500, 200),
            req("12:00:30", 404, 100), req("12:01:59", 502, 300)]
    a, b = m.per_minute(rows)
    assert a["minute"] == "12:00" and b["minute"] == "12:01", "分（HH:MM）ごとに、時刻の順に並べよう"
    assert a["count"] == 3 and a["error_rate"] == 0.3333, "エラー率は 5xx の割合（404 は数えない）。小数第4位まで"
    assert a["avg_ms"] == 200 and a["p50_ms"] == 200 and a["p95_ms"] == 300
    assert b["error_rate"] == 0.5 and b["p95_ms"] == 300


def series(values, key="error_rate"):
    return [{"minute": f"12:{i:02d}", key: v} for i, v in enumerate(values)]


def test_3_続いたら知らせる():
    m = load("metrics")
    rule = {"name": "x", "metric": "error_rate", "op": ">", "threshold": 0.05, "for_minutes": 3, "severity": "page"}
    s = series([0, 0.2, 0.2, 0, 0.1, 0.1, 0.1, 0.1, 0.01, 0.2])
    assert m.evaluate(s, rule) == [("12:06", "firing"), ("12:08", "resolved")], \
        "3分続けて満たした分（12:06）に firing、満たさなくなった分（12:08）に resolved。2分だけ（12:01〜02）では知らせない"
    assert m.evaluate(s, {**rule, "for_minutes": 0}) == [("12:01", "firing"), ("12:03", "resolved"), ("12:04", "firing"),
                                                         ("12:08", "resolved"), ("12:09", "firing")], "for_minutes が 0 なら、満たした最初の分に知らせよう"
    low = {"name": "y", "metric": "count", "op": "<", "threshold": 10, "for_minutes": 2, "severity": "ticket"}
    assert m.evaluate(series([40, 3, 2, 50], "count"), low) == [("12:02", "firing"), ("12:03", "resolved")], "op が \"<\" の決まりも扱おう"


def rules():
    path = TARGET / "alerts.yml"
    assert path.exists(), "alerts.yml がありません"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    assert isinstance(data.get("rules"), list), "alerts.yml に rules: のリストを書こう"
    return {r.get("name"): r for r in data["rules"]}


def test_4_アラートの決まり():
    r = rules()
    expected = {
        "予約APIが遅い": ("p95_ms", ">", 800, 5, "page"),
        "エラーが多い": ("error_rate", ">", 0.05, 3, "page"),
        "リクエストが少ない": ("count", "<", 10, 5, "ticket"),
    }
    for name, (metric, op, threshold, for_minutes, severity) in expected.items():
        assert name in r, f"「{name}」の決まりがありません"
        got = r[name]
        assert (got.get("metric"), got.get("op"), got.get("threshold"), got.get("for_minutes"), got.get("severity")) == \
            (metric, op, threshold, for_minutes, severity), f"「{name}」の中身を、表のとおりにしよう"


def test_5_本物の記録で確かめる():
    m = load("metrics")
    s = m.per_minute(m.load_requests(TARGET / "requests.csv"))
    assert len(s) == 60
    got = {name: m.evaluate(s, rule) for name, rule in rules().items()}
    assert got["予約APIが遅い"] == [("12:34", "firing"), ("12:42", "resolved")]
    assert got["エラーが多い"] == [("12:50", "firing"), ("12:54", "resolved")], "12:12〜12:13 の一瞬のエラーでは、知らせないはずです"
    assert got["リクエストが少ない"] == []
