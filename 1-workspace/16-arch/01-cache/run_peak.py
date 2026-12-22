"""ランチのピーク（60秒・300回の「メニューを見る」）を、3つのやり方で比べる。

    python run_peak.py           練習用の偽物の Redis で比べる（待たずに、すぐ終わる）
    python run_peak.py --redis   本物の Redis（localhost:6379）を使う（Docker で起動しておく）

20秒の時点で、ラテの値段を 550 円から 580 円に変える。
"""

import sys

import cache
from fake_redis import FakeRedis
from menu_db import Clock, MenuDB

REQUESTS = 300
INTERVAL = 0.2  # 0.2秒ごとに1回
CHANGE_AT = 20.0


def simulate(mode, store=None):
    clock = Clock()
    db = MenuDB(clock)
    if store is None:
        store = FakeRedis(clock)
    wait, stale, changed = 0.0, 0, False
    for i in range(REQUESTS):
        t = i * INTERVAL
        if not changed and t >= CHANGE_AT:
            if mode == "キャッシュ＋無効化":
                cache.update_price(store, db, "latte", 580)
            else:
                db.update_price("latte", 580)  # データベースだけを変える
            changed = True
        clock.now = t
        start = clock()
        menu = db.load_menu() if mode == "キャッシュなし" else cache.get_menu(store, db)
        wait += clock() - start
        if menu["latte"] != db.menu["latte"]:
            stale += 1
    return db.reads, wait, stale


def main():
    store_factory = lambda: None
    if "--redis" in sys.argv:
        import redis

        real = redis.Redis(host="localhost", port=6379, decode_responses=True)
        real.ping()

        def store_factory():
            real.flushdb()  # 練習用の Redis の中身を空にする（本番では使わない）
            return real

        print("本物の Redis を使います（TTL は本物の時計で数えるので、偽物の時計の60秒の間には切れません）")
    for mode in ("キャッシュなし", "キャッシュ（TTLだけ）", "キャッシュ＋無効化"):
        reads, wait, stale = simulate(mode, store_factory())
        print(f"{mode}：DB読み出し {reads}回、待ち時間の合計 {wait:.1f}秒、古い値段を返した回数 {stale}回")


if __name__ == "__main__":
    main()
