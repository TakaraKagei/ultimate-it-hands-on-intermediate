"""I01-AIML-001-H1 のチェック内容（標準化は numpy の計算と比べる）。"""

import copy
import math

import numpy as np

from helpers import TARGET, load

CSV = TARGET / "data" / "visits.csv"


def data():
    m = load("knn")
    train, test = m.split_by_date(m.load(CSV), "2027-03-01")
    return m, [r["x"] for r in train], [r["y"] for r in train], [r["x"] for r in test], [r["y"] for r in test]


def test_1_読み込んで分ける():
    m = load("knn")
    rows = m.load(CSV)
    assert len(rows) == 365 and set(rows[0]) == {"date", "x", "y"}
    assert rows[0]["x"] == [0.0, 13.1, 0.0, 0.0] and rows[0]["y"] == 107.0, "x は weekend, temp, rain_mm, event_people の順の数のリスト"
    train, test = m.split_by_date(rows, "2027-03-01")
    assert len(train) == 334 and len(test) == 31
    assert max(r["date"] for r in train) < "2027-03-01" <= min(r["date"] for r in test), "日付で分けよう（未来のデータで学習しない）"


def test_2_標準化():
    m, tx, _, _, _ = data()
    means, stds = m.fit_scaler(tx)
    arr = np.array(tx)
    assert np.allclose(means, arr.mean(axis=0)) and np.allclose(stds, arr.std(axis=0)), "平均と、母標準偏差（n で割る）を求めよう"
    before = copy.deepcopy(tx)
    z = np.array(m.transform(tx, (means, stds)))
    assert tx == before, "transform は、元のリストを書き換えない"
    assert np.allclose(z.mean(axis=0), 0) and np.allclose(z.std(axis=0), 1), "標準化した列は、平均0・標準偏差1になるはず"
    flat = m.fit_scaler([[1.0, 5.0], [2.0, 5.0]])
    assert flat[1][1] == 1.0, "全部同じ値の列は、標準偏差を 1 にして、0 で割らないようにしよう"


def test_3_距離と近い順():
    m = load("knn")
    assert math.isclose(m.distance([0, 0], [3, 4]), 5.0)
    xs = [[0.0], [10.0], [1.0], [1.0], [5.0]]
    ys = [100, 200, 10, 20, 50]
    assert m.knn_predict(xs, ys, [0.9], 1) == 10, "いちばん近いのは 1.0（先に出てきたほう）"
    assert m.knn_predict(xs, ys, [0.9], 3) == (10 + 20 + 100) / 3
    assert m.mae([1, 2, 3], [2, 2, 5]) == 1.0


def test_4_標準化すると良くなる():
    m, tx, ty, qx, qy = data()
    raw = m.mae(qy, [m.knn_predict(tx, ty, x, 5) for x in qx])
    sc = m.fit_scaler(tx)
    stx, sqx = m.transform(tx, sc), m.transform(qx, sc)
    std = m.mae(qy, [m.knn_predict(stx, ty, x, 5) for x in sqx])
    assert math.isclose(raw, 24.25, abs_tol=0.01), f"標準化しないときの誤差が違う：{raw:.2f}"
    assert math.isclose(std, 8.54, abs_tol=0.01), f"標準化したときの誤差が違う：{std:.2f}"
