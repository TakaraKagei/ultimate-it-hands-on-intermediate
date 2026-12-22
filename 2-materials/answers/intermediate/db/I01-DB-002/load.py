"""1枚の表（orders_flat.csv）のデータを、正規化した表に入れる。"""

import csv
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent


def create_db(path=":memory:"):
    """schema.sql で表を作った接続を返す。外部キーの確認を有効にする。"""
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    return con


def load(con, csv_path):
    """CSVの行を、4つの表に入れる。同じお客さま・商品・注文は1回だけ入れる。"""
    # ヒント：INSERT ... ON CONFLICT DO NOTHING で、すでにある行は入れない
    with open(csv_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with con:  # 全部入るか、何も入らないか（途中で失敗したら取り消す）
        for row in rows:
            customer_id = None
            if row["customer_phone"]:
                con.execute(
                    "INSERT INTO customers (name, phone) VALUES (?, ?) ON CONFLICT (phone) DO NOTHING",
                    (row["customer_name"], row["customer_phone"]),
                )
                customer_id = con.execute(
                    "SELECT id FROM customers WHERE phone = ?", (row["customer_phone"],)
                ).fetchone()[0]
            # 商品の値段は、CSVのあとの行（新しい注文）の値段で上書きする ＝ 今の値段
            con.execute(
                "INSERT INTO menu_items (name, category, price) VALUES (?, ?, ?) "
                "ON CONFLICT (name) DO UPDATE SET price = excluded.price",
                (row["item_name"], row["category"], int(row["price"])),
            )
            item_id = con.execute("SELECT id FROM menu_items WHERE name = ?", (row["item_name"],)).fetchone()[0]
            con.execute(
                "INSERT INTO orders (id, ordered_on, customer_id) VALUES (?, ?, ?) ON CONFLICT (id) DO NOTHING",
                (int(row["order_id"]), row["ordered_on"], customer_id),
            )
            con.execute(
                "INSERT INTO order_items (order_id, item_id, unit_price, qty) VALUES (?, ?, ?, ?)",
                (int(row["order_id"]), item_id, int(row["price"]), int(row["qty"])),
            )


if __name__ == "__main__":
    con = create_db()
    load(con, HERE / "orders_flat.csv")
    for table in ["customers", "menu_items", "orders", "order_items"]:
        print(table, con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
