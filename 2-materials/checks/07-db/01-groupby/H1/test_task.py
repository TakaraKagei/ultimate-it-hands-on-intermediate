"""I01-DB-001-H1 のチェック内容。

正しい答えは、SQLを使わずにPythonで数えて作り、学習者のSQLの結果と比べる。
"""

import os
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def db():
    con = sqlite3.connect(":memory:")
    con.executescript((TARGET / "cafe.sql").read_text(encoding="utf-8"))
    return con


def tables():
    con = db()
    menu = {i: (n, c, p) for i, n, c, p in con.execute("SELECT * FROM menu_items")}
    customers = {i: n for i, n, _ in con.execute("SELECT * FROM customers")}
    orders = {i: (d, c) for i, d, c in con.execute("SELECT * FROM orders")}
    items = list(con.execute("SELECT * FROM order_items"))
    return menu, customers, orders, items


def run(name):
    sql = getattr(load("queries"), name, None)
    assert isinstance(sql, str), f"queries.py に {name} = \"\"\"SELECT ...\"\"\" を書こう"
    try:
        return [tuple(r) for r in db().execute(sql).fetchall()]
    except sqlite3.Error as e:
        raise AssertionError(f"{name} のSQLでエラーになりました：{e}") from None


def test_1_日ごとの売上():
    menu, _, orders, items = tables()
    sales = defaultdict(int)
    for oid, iid, qty in items:
        sales[orders[oid][0]] += qty * menu[iid][2]
    expected = sorted(sales.items())
    got = run("SALES_BY_DAY")
    assert got == expected, f"SALES_BY_DAY の結果が違います。最初の3行：期待 {expected[:3]}、実際 {got[:3]}"


def test_2_よく出た商品の上位3つ():
    menu, _, _, items = tables()
    qty = Counter()
    for _, iid, q in items:
        qty[menu[iid][0]] += q
    expected = sorted(qty.items(), key=lambda x: (-x[1], x[0]))[:3]
    got = run("TOP_ITEMS")
    assert got == expected, f"TOP_ITEMS の結果が違います：期待 {expected}、実際 {got}"


def test_3_売上の大きい分類():
    menu, _, _, items = tables()
    sales = defaultdict(int)
    for _, iid, q in items:
        sales[menu[iid][1]] += q * menu[iid][2]
    expected = sorted(((c, s) for c, s in sales.items() if s >= 50000), key=lambda x: -x[1])
    got = run("BIG_CATEGORIES")
    assert got == expected, f"BIG_CATEGORIES の結果が違います：期待 {expected}、実際 {got}。HAVING で、集計したあとに絞り込もう"


def test_4_注文されていない商品():
    menu, _, _, items = tables()
    ordered = {iid for _, iid, _ in items}
    expected = sorted((n,) for i, (n, _, _) in menu.items() if i not in ordered)
    got = run("NEVER_ORDERED")
    assert got == expected, f"NEVER_ORDERED の結果が違います：期待 {expected}、実際 {got}。LEFT JOIN を使おう"


def test_5_常連のお客さま():
    _, customers, orders, _ = tables()
    count = Counter(customers[c] for _, c in orders.values() if c is not None)
    expected = sorted(((n, k) for n, k in count.items() if k >= 10), key=lambda x: (-x[1], x[0]))
    got = run("REGULARS")
    assert got == expected, f"REGULARS の結果が違います：期待 {expected}、実際 {got}"
