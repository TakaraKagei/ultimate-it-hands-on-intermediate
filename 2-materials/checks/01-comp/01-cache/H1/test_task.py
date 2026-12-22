"""I01-COMP-001-H1 のチェック内容（時計を外から渡して、待たずに確かめる）。"""

from helpers import load


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make(max_items=3, ttl=10):
    m = load("ttl_cache")
    clock = FakeClock()
    return m.TTLCache(max_items=max_items, ttl_seconds=ttl, clock=clock), clock


def test_1_入れて取り出す():
    cache, _ = make()
    assert cache.get("latte") is None, "ないものは None"
    cache.set("latte", 550)
    assert cache.get("latte") == 550
    cache.set("latte", 580)
    assert cache.get("latte") == 580 and len(cache) == 1, "同じ key は上書き（数は増えない）"
    m = load("ttl_cache")
    for bad in ({"max_items": 0, "ttl_seconds": 10}, {"max_items": 3, "ttl_seconds": 0}):
        try:
            m.TTLCache(**bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} は ValueError にしよう")


def test_2_期限が過ぎたら消える():
    cache, clock = make(ttl=10)
    cache.set("latte", 550)
    clock.now += 9.9
    assert cache.get("latte") == 550, "期限の前は取り出せる"
    clock.now += 0.1
    assert cache.get("latte") is None, "入れてから ttl_seconds たったら、なかったことにしよう"
    assert len(cache) == 0, "期限切れのものは、取り出そうとしたときに消そう"


def test_3_いっぱいになったら_使われていないものから追い出す():
    cache, _ = make(max_items=3)
    for k in ("a", "b", "c"):
        cache.set(k, k.upper())
    cache.get("a")              # a を使ったので、いちばん使われていないのは b
    cache.set("d", "D")
    assert cache.get("b") is None, "いちばん長く使われていないもの（b）を追い出そう"
    assert cache.get("a") == "A" and cache.get("c") == "C" and cache.get("d") == "D"
    assert len(cache) == 3


def test_4_なければ読んで入れる():
    cache, _ = make()
    calls = []

    def loader(key):
        calls.append(key)
        return {"name": key}

    assert cache.get_or_load("latte", loader) == {"name": "latte"}
    assert cache.get_or_load("latte", loader) == {"name": "latte"}
    assert calls == ["latte"], "2回目はキャッシュから返し、loader を呼ばないようにしよう"
    cache.invalidate("latte")
    cache.invalidate("nothing")
    cache.get_or_load("latte", loader)
    assert calls == ["latte", "latte"], "invalidate したら、次は読み直そう（ない key でもエラーにしない）"


def test_5_ヒット率():
    cache, clock = make(ttl=10)
    assert cache.stats() == {"hits": 0, "misses": 0, "hit_rate": 0.0}, "まだ何もなければ、ヒット率は 0.0"
    cache.get("x")
    cache.set("x", 1)
    cache.get("x")
    cache.get("x")
    clock.now += 10
    cache.get("x")
    s = cache.stats()
    assert (s["hits"], s["misses"]) == (2, 2), "ないとき・期限切れのときはミス、取り出せたらヒット"
    assert s["hit_rate"] == 0.5
