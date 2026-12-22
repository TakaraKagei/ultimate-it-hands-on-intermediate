"""メニューを Redis にキャッシュして、ピークの時間でも速く返す（キャッシュアサイド）。

store は redis-py の Redis（decode_responses=True）か、練習用の FakeRedis。
db は MenuDB（load_menu・update_price を持つ）。
"""

import json
import logging

MENU_KEY = "menu:v1"
TTL_SECONDS = 30

log = logging.getLogger(__name__)


def get_menu(store, db):
    """キャッシュにあればそれを返し、なければデータベースから読んで、TTL付きでキャッシュに置く。"""
    try:
        cached = store.get(MENU_KEY)
    except Exception as e:  # キャッシュが止まっていても、データベースから答える
        log.warning("キャッシュを読めません（%s）。データベースから読みます", e)
        return db.load_menu()
    if cached is not None:
        return json.loads(cached)
    menu = db.load_menu()
    try:
        store.set(MENU_KEY, json.dumps(menu), ex=TTL_SECONDS)
    except Exception as e:
        log.warning("キャッシュに置けませんでした（%s）", e)
    return menu


def update_price(store, db, item, price):
    """値段を変える。データベースを先に変えてから、キャッシュを消す。"""
    db.update_price(item, price)
    store.delete(MENU_KEY)
