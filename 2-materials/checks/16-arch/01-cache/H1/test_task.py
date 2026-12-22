"""I01-ARCH-001-H1 のチェック内容。練習用の FakeRedis と、時計を進める MenuDB で確かめる（待たない）。"""

import logging

from helpers import load


def setup():
    cache = load("cache")
    fake = load("fake_redis")
    menu_db = load("menu_db")
    clock = menu_db.Clock()
    log = []
    store = fake.FakeRedis(clock, log)
    db = menu_db.MenuDB(clock, log)
    return cache, store, db, clock, log


def test_1_二回目はキャッシュから返す():
    cache, store, db, clock, log = setup()
    first = cache.get_menu(store, db)
    assert first == db.menu, "get_menu は、データベースと同じメニュー（辞書）を返そう"
    assert db.reads == 1, "キャッシュにないときは、データベースから1回読もう"
    assert store.data, "読んだメニューを、キャッシュ（store.set）に置こう"
    second = cache.get_menu(store, db)
    assert db.reads == 1, "2回目は、データベースを読まずに、キャッシュから返そう"
    assert second == first and isinstance(second["latte"], int), "キャッシュから返すときも、値段は数（int）の辞書に戻そう（json.loads）"


def test_2_期限を付ける():
    cache, store, db, clock, log = setup()
    cache.get_menu(store, db)
    key = next(iter(store.data))
    ttl = store.ttl(key)
    assert ttl != -1, "set の ex= で、期限（TTL）を付けよう。付けないと、ずっと古いままになることがある"
    assert ttl == 30, f"期限は30秒にしよう（今は {ttl} 秒）"
    clock.advance(31)
    cache.get_menu(store, db)
    assert db.reads == 2, "期限が切れたら、データベースから読み直そう"


def test_3_値段を変えたらすぐ新しい値段を返す():
    cache, store, db, clock, log = setup()
    cache.get_menu(store, db)
    cache.update_price(store, db, "latte", 580)
    assert db.menu["latte"] == 580, "update_price で、データベースの値段を変えよう"
    assert cache.get_menu(store, db)["latte"] == 580, "値段を変えた直後に、古い値段（キャッシュ）を返している。キャッシュを消そう"


def test_4_データベースを先に変えてからキャッシュを消す():
    cache, store, db, clock, log = setup()
    cache.get_menu(store, db)
    log.clear()
    cache.update_price(store, db, "latte", 580)
    names = [entry[0] for entry in log]
    assert "cache.delete" in names, "update_price で、キャッシュのキーを消そう（store.delete）"
    assert names.index("db.update_price") < names.index("cache.delete"), (
        "先にキャッシュを消すと、データベースを変えるまでの間に、別のお客さまの読み出しが古いメニューをまた置いてしまう。データベースを先に変えよう"
    )


def test_5_キャッシュが止まってもメニューを返す():
    cache, store, db, clock, log = setup()
    store.down = True
    logging.disable(logging.CRITICAL)  # 学習者のコードの警告（ログ）を、チェックの表示に混ぜない
    try:
        menu = cache.get_menu(store, db)
    except Exception as e:
        raise AssertionError(f"キャッシュが止まると、get_menu がエラー（{type(e).__name__}）になる。キャッシュは無くても動くようにしよう") from None
    finally:
        logging.disable(logging.NOTSET)
    assert menu == db.menu, "キャッシュが止まっているときは、データベースから読んで返そう"
