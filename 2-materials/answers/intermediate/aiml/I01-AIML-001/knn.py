"""来店数を、似ている日の平均で予測する（標準化と k 近傍法を、自分で書く）。"""

import csv
import math

FEATURES = ["weekend", "temp", "rain_mm", "event_people"]


def load(path):
    """CSV を読み、[{"date": 文字, "x": [特徴の数…], "y": 来店数}, …] を返す。"""
    with open(path, encoding="utf-8", newline="") as f:
        return [{"date": r["date"], "x": [float(r[c]) for c in FEATURES], "y": float(r["visitors"])} for r in csv.DictReader(f)]


def split_by_date(rows, cutoff):
    """cutoff より前の日を学習用、cutoff 以降の日をテスト用に分ける。"""
    return [r for r in rows if r["date"] < cutoff], [r for r in rows if r["date"] >= cutoff]


def fit_scaler(xs):
    """列ごとの平均と標準偏差（母標準偏差）を求める。標準偏差が 0 の列は 1 にする。"""
    n = len(xs)
    means = [sum(col) / n for col in zip(*xs)]
    stds = []
    for col, m in zip(zip(*xs), means):
        std = math.sqrt(sum((v - m) ** 2 for v in col) / n)
        if std == 0:
            std = 1.0
        stds.append(std)
    return means, stds


def transform(xs, scaler):
    """(値 - 平均) / 標準偏差 にそろえる。"""
    means, stds = scaler
    return [[(v - m) / s for v, m, s in zip(x, means, stds)] for x in xs]


def distance(a, b):
    """ユークリッド距離。"""
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(a, b)))


def knn_predict(train_x, train_y, x, k):
    """x にいちばん近い k 個の学習データの y の平均。距離が同じなら、先に出てきたものを選ぶ。"""
    order = sorted(range(len(train_x)), key=lambda i: distance(train_x[i], x))
    return sum(train_y[i] for i in order[:k]) / k


def mae(y_true, y_pred):
    """平均絶対誤差。"""
    return sum(abs(t - p) for t, p in zip(y_true, y_pred)) / len(y_true)
