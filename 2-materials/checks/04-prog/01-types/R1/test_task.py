"""I01-PROG-001-R1 のチェック内容。"""

from helpers import load


def test_1_テーブルごとに別の注文の記録になる():
    m = load("order_log")
    t1 = m.add_order("ブレンド")
    t2 = m.add_order("カフェラテ")
    assert t1 == ["ブレンド"], f"テーブル1の注文は ['ブレンド'] のはずですが、{t1!r} でした。デフォルト引数の [] が、呼び出しのたびに作り直されるか考えよう"
    assert t2 == ["カフェラテ"], f"テーブル2の注文は ['カフェラテ'] のはずですが、{t2!r} でした"


def test_2_渡した記録には追加される():
    m = load("order_log")
    orders = ["トースト"]
    result = m.add_order("ブレンド", orders)
    assert result is orders and orders == ["トースト", "ブレンド"], "orders を渡したときは、そのリストに追加して返すはずです"


def test_3_日ごとの記録が混ざらない():
    m = load("order_log")
    monday = m.new_day()
    monday["ドリンク"].append("ブレンド")
    tuesday = m.new_day()
    assert tuesday == {"ドリンク": [], "フード": []}, f"火曜日の記録は空のはずですが、{tuesday!r} でした。copy() は中のリストまでコピーするか考えよう"
    assert m.TEMPLATE == {"ドリンク": [], "フード": []}, "ひな形（TEMPLATE）が書きかわっています"
