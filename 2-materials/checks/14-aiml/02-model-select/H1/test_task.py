"""I01-AIML-002-H1 のチェック内容。"""

import math

from helpers import TARGET, load


def test_1_順番のまま分ける():
    m = load("model_select")
    folds = m.kfold(10, 3)
    assert [v for _, v in folds] == [[0, 1, 2, 3], [4, 5, 6], [7, 8, 9]], "余りは前のかたまりから1つずつ足そう"
    assert folds[1][0] == [0, 1, 2, 3, 7, 8, 9], "学習の番号は、確かめの番号以外の全部"
    big = m.kfold(334, 5)
    assert [len(v) for _, v in big] == [67, 67, 67, 67, 66]
    assert sorted(i for _, v in big for i in v) == list(range(334)), "どの番号も、ちょうど1回ずつ確かめに使う"


def test_2_時間の順を守る():
    m = load("model_select")
    assert m.rolling_origin(10, 4, 3) == [([0, 1, 2, 3], [4, 5, 6]), ([0, 1, 2, 3, 4, 5, 6], [7, 8, 9])]
    folds = m.rolling_origin(334, 150, 30)
    assert len(folds) == 6, "確かめが最後まで入りきらない分は、作らない"
    assert folds[0] == (list(range(150)), list(range(150, 180)))
    assert folds[-1][1] == list(range(300, 330))
    assert all(max(t) < min(v) for t, v in folds), "学習には、確かめる期間より前のデータだけを使う"


def test_3_学習と確かめを分けて計算する():
    m = load("model_select")
    x = [[float(i)] for i in range(6)]
    y = [10.0 * i for i in range(6)]
    seen = []

    def fake(train_x, train_y, test_x):
        seen.append((train_x, train_y, test_x))
        return [0.0] * len(test_x)

    scores = m.cross_validate(fake, x, y, [([0, 1, 2], [3, 4]), ([0, 1, 2, 3, 4], [5])], lambda t, p: sum(t) / len(t))
    assert scores == [35.0, 50.0], "分け方ごとに、確かめの y と予測で score を計算しよう"
    assert seen[0] == ([[0.0], [1.0], [2.0]], [0.0, 10.0, 20.0], [[3.0], [4.0]]), "モデルには、学習の x・y と、確かめの x だけを渡す（確かめの y は渡さない）"


def test_4_比べて並べる():
    m = load("model_select")
    models = load("models")
    dates, x, y = models.load(TARGET / "data" / "visits.csv")
    cut = dates.index("2027-03-01")
    table = m.compare(
        {"平均": models.mean_model(), "k3": models.knn_model(3), "直線": models.linear_model()},
        x[:cut], y[:cut], m.rolling_origin(cut, 150, 30), models.mae,
    )
    assert [r[0] for r in table] == ["直線", "k3", "平均"], "平均の小さい順に並べよう"
    name, avg, scores = table[0]
    assert len(scores) == 6 and math.isclose(avg, sum(scores) / 6)
    assert math.isclose(avg, 9.06, abs_tol=0.01), f"直線の平均の誤差が違う：{avg:.2f}"
    assert math.isclose(table[1][1], 10.16, abs_tol=0.01)
