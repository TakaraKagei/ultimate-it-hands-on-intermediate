"""I01-PROG-005-H1 のチェック内容。"""

import ast
import os
import random
import time
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
RESERVATIONS = [("18:00", "佐藤"), ("12:00", "鈴木"), ("18:00", "高橋"), ("12:00", "田中"), ("15:00", "伊藤")]


def test_1_組み込みのソートを使っていない():
    tree = ast.parse((TARGET / "sorting.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "sorted":
            raise AssertionError("sorted() を使わずに、自分で並べかえよう")
        if isinstance(node, ast.Attribute) and node.attr == "sort":
            raise AssertionError(".sort() を使わずに、自分で並べかえよう")


def check_sort(name):
    f = getattr(load("sorting"), name)
    rng = random.Random(1)
    for n in [0, 1, 2, 7, 50]:
        data = [rng.randint(0, 20) for _ in range(n)]
        original = list(data)
        got = f(data)
        assert got == sorted(original), f"{name}({original[:10]}…) の結果が正しく並んでいません：{got[:10]}…"
        assert data == original, f"{name} が、渡したリストを書きかえています。新しいリストを返そう"
    by_time = f(RESERVATIONS, key=lambda r: r[0])
    expected = [("12:00", "鈴木"), ("12:00", "田中"), ("15:00", "伊藤"), ("18:00", "佐藤"), ("18:00", "高橋")]
    assert by_time == expected, f"{name} で時刻順に並べると {expected} のはずですが、{by_time} でした。同じ時刻は元の順番のまま（安定）にしよう"


def test_2_挿入ソートで正しく並ぶ():
    check_sort("insertion_sort")


def test_3_マージソートで正しく並ぶ():
    check_sort("merge_sort")


def test_4_マージソートは件数が増えても速い():
    f = load("sorting").merge_sort
    rng = random.Random(2)
    data = [rng.random() for _ in range(40000)]
    start = time.perf_counter()
    f(data)
    elapsed = time.perf_counter() - start
    assert elapsed < 3.0, f"4万件で {elapsed:.1f} 秒かかりました。半分に分けて、merge でまとめているか確かめよう"
