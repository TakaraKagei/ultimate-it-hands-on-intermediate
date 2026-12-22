"""テーブルごとの注文を記録するプログラム（北村さんのレビュー待ち）。

使い方:
    python order_log.py
"""

import copy

TEMPLATE = {"ドリンク": [], "フード": []}


def add_order(item, orders=None):
    """注文を orders に追加して返す。orders を渡さなければ、新しい注文の記録を作る。"""
    if orders is None:
        orders = []
    orders.append(item)
    return orders


def new_day():
    """その日の売り上げの記録を、ひな形から作る。"""
    return copy.deepcopy(TEMPLATE)


if __name__ == "__main__":
    table1 = add_order("ブレンド")
    table2 = add_order("カフェラテ")
    print("テーブル1:", table1)
    print("テーブル2:", table2)

    monday = new_day()
    monday["ドリンク"].append("ブレンド")
    tuesday = new_day()
    print("火曜日の記録:", tuesday)
