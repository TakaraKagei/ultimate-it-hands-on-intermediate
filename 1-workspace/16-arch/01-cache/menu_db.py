"""練習用の、時間のかかるデータベース（のつもり）。

メニューの読み出し（load_menu）は、1回 0.3 秒かかる。本当には待たず、時計（Clock）を進める。
"""

import time

START_MENU = {"blend": 480, "latte": 550, "sandwich": 620, "sakura_latte": 600}
READ_SECONDS = 0.3


class Clock:
    """練習用の時計。advance で進める。"""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class MenuDB:
    def __init__(self, clock=None, log=None):
        self.clock = clock
        self.menu = dict(START_MENU)
        self.reads = 0
        self.log = log if log is not None else []

    def load_menu(self):
        self.reads += 1
        self.log.append(("db.load_menu",))
        if self.clock is not None:
            self.clock.advance(READ_SECONDS)
        else:
            time.sleep(READ_SECONDS)
        return dict(self.menu)

    def update_price(self, item, price):
        if item not in self.menu:
            raise KeyError(item)
        self.log.append(("db.update_price", item, price))
        self.menu[item] = price
