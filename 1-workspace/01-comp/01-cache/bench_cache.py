"""キャッシュがあるときとないときで、200回の読み込みにかかる時間を比べる（読んで、動かして使う）。

使い方:
    python bench_cache.py
"""

import random
import time

from slow_store import SlowMenuStore
from ttl_cache import TTLCache

random.seed(7)
# 人気のメニューほど、よく読まれる（上位のいくつかに集中する）
requests = random.choices([f"item{i}" for i in range(30)], weights=[1 / (i + 1) for i in range(30)], k=200)

store = SlowMenuStore()
start = time.perf_counter()
for item in requests:
    store.get(item)
print(f"キャッシュなし：{time.perf_counter() - start:.2f}秒（データベースを {store.calls} 回読んだ）")

store = SlowMenuStore()
cache = TTLCache(max_items=10, ttl_seconds=30)
start = time.perf_counter()
for item in requests:
    cache.get_or_load(item, store.get)
stats = cache.stats()
print(f"キャッシュあり：{time.perf_counter() - start:.2f}秒（データベースを {store.calls} 回読んだ）")
print(f"ヒット {stats['hits']} 回・ミス {stats['misses']} 回・ヒット率 {stats['hit_rate']:.0%}")
