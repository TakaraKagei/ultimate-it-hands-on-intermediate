"""I01-DATA-002-H1 のチェック内容。"""

import math
import sqlite3
import tempfile
from pathlib import Path

from helpers import TARGET, load

CSV = TARGET / "data" / "sales.csv"


def row(df, **where):
    part = df
    for k, v in where.items():
        part = part[part[k] == v]
    assert len(part) == 1, f"{where} の行が1つになりません（{len(part)}行）"
    return part.iloc[0]


def test_1_SQLiteに入れる():
    conn = load("trend").load(CSV)
    assert isinstance(conn, sqlite3.Connection), "load は sqlite3 の接続を返そう"
    count, total = conn.execute("SELECT COUNT(*), SUM(amount) FROM sales").fetchone()
    assert count == 1002 and total == 8467670, f"sales 表の行数・合計が違う：{count}行・{total}円"
    assert conn.execute("SELECT typeof(amount), typeof(qty) FROM sales LIMIT 1").fetchone() == ("integer", "integer"), "数の列は INTEGER で入れよう"


def test_2_売れなかった日も並べる():
    m = load("trend")
    d = m.daily(m.load(CSV))
    assert list(d.columns) == ["date", "store", "amount"]
    assert len(d) == 56 * 3, "56日×3店＝168行になるはず（売れなかった日も 0 で並べる）"
    assert int(row(d, date="2027-02-23", store="北山")["amount"]) == 0, "北山店の休みの日（2月23日）は 0 にしよう"
    assert int(row(d, date="2027-02-22", store="三条")["amount"]) == 48850


def test_3_移動平均():
    m = load("trend")
    conn = m.load(CSV)
    ma = m.moving_average(conn)
    assert list(ma.columns) == ["date", "store", "amount", "ma"]
    first = ma[ma["date"] < "2027-02-07"]
    assert first["ma"].isna().all(), "7日そろわない最初の6日は、平均を出さない（NULL）"
    assert math.isclose(row(ma, date="2027-02-07", store="三条")["ma"], 52878.6)
    assert math.isclose(row(ma, date="2027-02-23", store="北山")["ma"], 36430.0), "休みの日も 0 として、7日の平均に入れよう"
    three = m.moving_average(conn, days=3)
    daily = m.daily(conn)
    kita = daily[daily["store"] == "北山"].set_index("date")["amount"]
    expect = round(kita.loc[["2027-02-23", "2027-02-24", "2027-02-25"]].mean(), 1)
    assert math.isclose(row(three, date="2027-02-25", store="北山")["ma"], expect), "days を変えたら、その日数の平均にしよう"


def test_4_前週比():
    m = load("trend")
    w = m.week_over_week(m.load(CSV))
    assert list(w.columns) == ["week", "store", "amount", "vs_prev"]
    assert len(w) == 8 * 3
    assert sorted(set(w["week"]))[:2] == ["2027-02-01", "2027-02-08"], "週は月曜日の日付で表そう"
    assert w[w["week"] == "2027-02-01"]["vs_prev"].isna().all(), "最初の週は、比べる週がない（NULL）"
    assert math.isclose(row(w, week="2027-03-01", store="駅前")["vs_prev"], 131.3)
    assert int(row(w, week="2027-02-22", store="北山")["amount"]) == 252620


def test_5_グラフを保存する():
    m = load("trend")
    with tempfile.TemporaryDirectory() as t:
        path = Path(t) / "chart.png"
        m.plot_moving_average(m.moving_average(m.load(CSV)), path)
        data = path.read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", "PNG の画像として保存しよう"
        assert len(data) > 10_000, "グラフが描かれていないようです"
