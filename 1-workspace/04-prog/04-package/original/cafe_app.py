"""こもれび珈琲の、テーブルごとの売り上げ集計（1つのファイルに全部入っている）。

使い方（04-package フォルダで）:
    python original/cafe_app.py
"""

import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "orders.csv"

# ---- メニュー ----
MENU = {"ブレンド": 480, "カフェラテ": 520, "チーズケーキ": 450, "トースト": 380}


def price_of(item):
    """商品の価格を返す。メニューにない商品なら KeyError を起こす。"""
    if item not in MENU:
        raise KeyError(f"メニューにありません: {item}")
    return MENU[item]


# ---- 注文 ----
def read_orders(path=DATA):
    """注文のCSVを読み、{"table": int, "item": str, "quantity": int} のリストを返す。"""
    with open(path, encoding="utf-8", newline="") as f:
        return [
            {"table": int(row["table"]), "item": row["item"], "quantity": int(row["quantity"])}
            for row in csv.DictReader(f)
        ]


def order_amount(order):
    """1つの注文の金額（価格 × 個数）を返す。"""
    return price_of(order["item"]) * order["quantity"]


def totals_by_table(orders):
    """テーブル番号ごとの合計金額を辞書で返す。"""
    totals = {}
    for order in orders:
        totals[order["table"]] = totals.get(order["table"], 0) + order_amount(order)
    return totals


# ---- レポート ----
def format_report(totals):
    """集計結果を、店長に見せる文章（複数行の文字列）にする。"""
    lines = ["テーブル別の売り上げ"]
    for table in sorted(totals):
        lines.append(f"  テーブル{table}: {totals[table]:,}円")
    lines.append(f"  合計: {sum(totals.values()):,}円")
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_report(totals_by_table(read_orders())))
