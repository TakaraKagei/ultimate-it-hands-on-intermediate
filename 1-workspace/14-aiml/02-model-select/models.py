"""比べるモデル（読んで使う）。

どのモデルも「学習用の x・y と、予測したい x を受け取り、予測のリストを返す関数」にしてある。
標準化は、渡された学習用のデータだけで、そのたびに決める。
"""

import csv
import math

import numpy as np

FEATURES = ["weekend", "temp", "rain_mm", "event_people"]


def load(path):
    """CSV を読み、(日付のリスト, x のリスト, y のリスト) を返す。"""
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return [r["date"] for r in rows], [[float(r[c]) for c in FEATURES] for r in rows], [float(r["visitors"]) for r in rows]


def _scale(train_x, test_x):
    arr = np.array(train_x)
    mean, std = arr.mean(axis=0), arr.std(axis=0)
    std[std == 0] = 1.0
    return (arr - mean) / std, (np.array(test_x) - mean) / std


def mean_model():
    """いつも、学習用の y の平均を答える。"""
    def predict(train_x, train_y, test_x):
        return [sum(train_y) / len(train_y)] * len(test_x)
    return predict


def knn_model(k):
    """標準化してから、近い k 個の平均を答える（01 の knn.py と同じ計算）。"""
    def predict(train_x, train_y, test_x):
        n = len(train_x)
        means = [sum(col) / n for col in zip(*train_x)]
        stds = [math.sqrt(sum((v - m) ** 2 for v in col) / n) or 1.0 for col, m in zip(zip(*train_x), means)]
        scale = lambda xs: [[(v - m) / s for v, m, s in zip(x, means, stds)] for x in xs]  # noqa: E731
        tx, qx = scale(train_x), scale(test_x)
        out = []
        for q in qx:
            order = sorted(range(n), key=lambda i: math.dist(tx[i], q))
            out.append(sum(train_y[i] for i in order[:k]) / k)
        return out
    return predict


def linear_model():
    """y = w0 + w1*x1 + … の直線（平面）を、最小二乗法で当てはめる。"""
    def predict(train_x, train_y, test_x):
        tx, qx = _scale(train_x, test_x)
        a = np.column_stack([np.ones(len(tx)), tx])
        w, *_ = np.linalg.lstsq(a, np.array(train_y), rcond=None)
        return [float(v) for v in np.column_stack([np.ones(len(qx)), qx]) @ w]
    return predict


def mae(y_true, y_pred):
    return sum(abs(t - p) for t, p in zip(y_true, y_pred)) / len(y_true)


def rmse(y_true, y_pred):
    return math.sqrt(sum((t - p) ** 2 for t, p in zip(y_true, y_pred)) / len(y_true))
