"""練習用の、Redis の代わり（偽物）。本物の redis-py と同じ形で get・set・delete を呼べる。

- 値は文字列で入れて、文字列で返す（本物の redis.Redis(decode_responses=True) と同じ）
- set(key, value, ex=秒) で、期限（TTL）を付けられる。期限を過ぎると、get は None を返す
- 時計（clock）を外から渡せるので、待たずに「30秒後」を試せる
- down = True にすると、Redis が止まったときのように、どの操作もエラーになる
"""

import time


class FakeConnectionError(Exception):
    """Redis に接続できないときのエラー。本物の redis.exceptions.ConnectionError と同じく、
    Python に最初からある ConnectionError の仲間ではない（Exception の仲間）。"""


class FakeRedis:
    def __init__(self, clock=time.monotonic, log=None):
        self.clock = clock
        self.data = {}  # key → (value, 期限の時刻 or None)
        self.log = log if log is not None else []
        self.down = False

    def _check(self):
        if self.down:
            raise FakeConnectionError("Error 61 connecting to localhost:6379. Connection refused.（練習用）")

    def get(self, key):
        self._check()
        self.log.append(("cache.get", key))
        item = self.data.get(key)
        if item is None:
            return None
        value, expires_at = item
        if expires_at is not None and self.clock() >= expires_at:
            del self.data[key]
            return None
        return value

    def set(self, key, value, ex=None):
        self._check()
        if not isinstance(value, (str, bytes, int, float)):
            raise TypeError(f"Redis に入れられるのは文字列や数だけです（{type(value).__name__} は入れられません）。json.dumps で文字列にしよう")
        self.log.append(("cache.set", key))
        expires_at = None if ex is None else self.clock() + ex
        self.data[key] = (str(value), expires_at)
        return True

    def delete(self, *keys):
        self._check()
        self.log.append(("cache.delete", *keys))
        count = 0
        for key in keys:
            if self.data.pop(key, None) is not None:
                count += 1
        return count

    def ttl(self, key):
        """残りの秒数。キーがなければ -2、期限がなければ -1（本物と同じ）。"""
        item = self.data.get(key)
        if item is None:
            return -2
        if item[1] is None:
            return -1
        return max(0, round(item[1] - self.clock()))
