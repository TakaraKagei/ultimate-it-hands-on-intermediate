"""遠くにあるメニューのデータベース（のつもり）。1回読むのに 0.05 秒かかる。"""

import time

MENU = {f"item{i}": {"name": f"メニュー{i}", "price": 400 + i * 10} for i in range(30)}


class SlowMenuStore:
    def __init__(self):
        self.calls = 0

    def get(self, item_id: str) -> dict:
        self.calls += 1
        time.sleep(0.05)
        return dict(MENU[item_id])
