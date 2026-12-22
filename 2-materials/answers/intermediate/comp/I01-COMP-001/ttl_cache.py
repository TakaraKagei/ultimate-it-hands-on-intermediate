"""期限（TTL）と、入れられる数の上限があるキャッシュ。

- 期限が過ぎたものは、なかったことにする
- いっぱいになったら、いちばん長く使われていないもの（LRU）を追い出す
"""

import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, max_items: int, ttl_seconds: float, clock=time.monotonic):
        if max_items < 1 or ttl_seconds <= 0:
            raise ValueError("max_items は1以上、ttl_seconds は0より大きくしてください")
        self.max_items = max_items
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._data: OrderedDict = OrderedDict()  # key → (値, 期限の時刻)
        self.hits = 0
        self.misses = 0

    def get(self, key):
        """あって期限内なら値を返し、使った印として最後に動かす。なければ None。"""
        item = self._data.get(key)
        if item is None:
            self.misses += 1
            return None
        value, expires_at = item
        if self.clock() >= expires_at:
            del self._data[key]
            self.misses += 1
            return None
        self._data.move_to_end(key)
        self.hits += 1
        return value

    def set(self, key, value) -> None:
        """値を入れる。多すぎたら、いちばん長く使われていないものを追い出す。"""
        self._data[key] = (value, self.clock() + self.ttl_seconds)
        self._data.move_to_end(key)
        while len(self._data) > self.max_items:
            self._data.popitem(last=False)

    def get_or_load(self, key, loader):
        """キャッシュになければ loader(key) で読み、入れてから返す。"""
        value = self.get(key)
        if value is None:
            value = loader(key)
            self.set(key, value)
        return value

    def invalidate(self, key) -> None:
        """その key を消す（元のデータが変わったとき）。なくてもエラーにしない。"""
        self._data.pop(key, None)

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {"hits": self.hits, "misses": self.misses, "hit_rate": self.hits / total if total else 0.0}

    def __len__(self) -> int:
        return len(self._data)
