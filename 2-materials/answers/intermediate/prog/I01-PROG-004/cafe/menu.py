"""メニューと価格。"""

MENU = {"ブレンド": 480, "カフェラテ": 520, "チーズケーキ": 450, "トースト": 380}


def price_of(item):
    """商品の価格を返す。メニューにない商品なら KeyError を起こす。"""
    if item not in MENU:
        raise KeyError(f"メニューにありません: {item}")
    return MENU[item]
