"""I01-DB-002-H1 のチェック内容。"""

import csv
import os
import sqlite3
from pathlib import Path

import pytest

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
CSV = TARGET / "orders_flat.csv"


def flat_rows():
    with open(CSV, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fresh():
    m = load("load")
    con = m.create_db()
    assert con.execute("PRAGMA foreign_keys").fetchone()[0] == 1, "create_db で PRAGMA foreign_keys = ON にしよう"
    return m, con


def loaded():
    m, con = fresh()
    m.load(con, CSV)
    return con


def columns(con, table):
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def test_1_4つの表がある():
    _, con = fresh()
    need = {
        "customers": {"id", "name", "phone"},
        "menu_items": {"id", "name", "category", "price"},
        "orders": {"id", "ordered_on", "customer_id"},
        "order_items": {"order_id", "item_id", "unit_price", "qty"},
    }
    for table, cols in need.items():
        have = columns(con, table)
        assert have, f"表 {table} がありません"
        assert cols <= have, f"表 {table} に、列 {sorted(cols - have)} がありません"


def test_2_制約で間違ったデータを断る():
    _, con = fresh()
    con.execute("INSERT INTO customers (id, name, phone) VALUES (1, '佐藤', '090-0000-0000')")
    con.execute("INSERT INTO menu_items (id, name, category, price) VALUES (1, 'ブレンド', 'ドリンク', 450)")
    con.execute("INSERT INTO orders (id, ordered_on, customer_id) VALUES (1, '2027-02-01', 1)")
    cases = [
        ("INSERT INTO customers (name, phone) VALUES ('佐藤2', '090-0000-0000')", "同じ電話番号のお客さま（UNIQUE）"),
        ("INSERT INTO menu_items (name, category, price) VALUES ('ブレンド', 'ドリンク', 500)", "同じ名前の商品（UNIQUE）"),
        ("INSERT INTO order_items (order_id, item_id, unit_price, qty) VALUES (1, 1, 450, 0)", "数量0（CHECK）"),
        ("INSERT INTO order_items (order_id, item_id, unit_price, qty) VALUES (99, 1, 450, 1)", "ない注文の明細（外部キー）"),
        ("INSERT INTO orders (id, ordered_on, customer_id) VALUES (2, '2027-02-01', 99)", "いないお客さまの注文（外部キー）"),
        ("INSERT INTO menu_items (name, category, price) VALUES ('水', 'ドリンク', NULL)", "値段が空（NOT NULL）"),
    ]
    for sql, why in cases:
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(sql)
            raise AssertionError(f"{why}が、断られずに入ってしまいました。schema.sql に制約を書こう")


def test_3_重ならずに入る():
    con = loaded()
    rows = flat_rows()
    expect = {
        "customers": len({r["customer_phone"] for r in rows if r["customer_phone"]}),
        "menu_items": len({r["item_name"] for r in rows}),
        "orders": len({r["order_id"] for r in rows}),
        "order_items": len(rows),
    }
    for table, n in expect.items():
        got = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        assert got == n, f"表 {table} は {n} 行のはずですが、{got} 行でした"


def test_4_つなぐと元の表に戻る():
    con = loaded()
    got = sorted(
        tuple(str(v) if v is not None else "" for v in r)
        for r in con.execute(
            "SELECT o.id, o.ordered_on, c.name, c.phone, m.name, m.category, oi.unit_price, oi.qty "
            "FROM order_items AS oi JOIN orders AS o ON o.id = oi.order_id "
            "JOIN menu_items AS m ON m.id = oi.item_id LEFT JOIN customers AS c ON c.id = o.customer_id"
        )
    )
    expected = sorted(tuple(r.values()) for r in flat_rows())
    assert got == expected, "4つの表をつなぎ直しても、元のCSVの行に戻りません。注文したときの値段（unit_price）や、会員でない注文（customer_id が NULL）を確かめよう"


def test_5_商品の値段は今の値段():
    con = loaded()
    latest = {}
    for r in flat_rows():
        latest[r["item_name"]] = int(r["price"])
    got = dict(con.execute("SELECT name, price FROM menu_items"))
    assert got == latest, f"menu_items の値段は、いちばん新しい注文の値段（今の値段）のはずです。カフェラテ：期待 {latest.get('カフェラテ')}、実際 {got.get('カフェラテ')}"
