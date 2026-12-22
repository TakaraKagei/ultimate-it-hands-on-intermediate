"""こもれび珈琲の予約API（08章で、コンテナに入れて動かすもの）。

環境変数:
    DATABASE_URL  PostgreSQL の場所（例：postgresql://postgres:practice@cafe-db:5432/postgres）
    REDIS_URL     キャッシュ（Redis）の場所。なければキャッシュを使わない
"""

import json
import os
import time
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Response

DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.environ.get("REDIS_URL")
MENU = [("ブレンドコーヒー", 450), ("カフェラテ", 550), ("チーズケーキ", 480)]


def db():
    return psycopg.connect(DATABASE_URL)


@asynccontextmanager
async def lifespan(app):
    with db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS visits (id serial PRIMARY KEY, at timestamptz DEFAULT now())")
        con.execute("CREATE TABLE IF NOT EXISTS menu (name text PRIMARY KEY, price int NOT NULL)")
        con.cursor().executemany("INSERT INTO menu VALUES (%s, %s) ON CONFLICT DO NOTHING", MENU)
    yield


app = FastAPI(title="こもれび珈琲 予約API", lifespan=lifespan)


@app.get("/")
def index():
    """来た回数を数えて返す（回数はデータベースに保存する）。"""
    with db() as con:
        con.execute("INSERT INTO visits DEFAULT VALUES")
        count = con.execute("SELECT count(*) FROM visits").fetchone()[0]
    return {"message": "こもれび珈琲 予約API", "visits": count, "host": os.environ.get("HOSTNAME")}


@app.get("/menu")
def menu(response: Response):
    """メニューを返す。REDIS_URL があれば、30秒キャッシュする。"""
    cache = None
    if REDIS_URL:
        import redis

        cache = redis.Redis.from_url(REDIS_URL)
        hit = cache.get("menu")
        if hit:
            response.headers["X-Cache"] = "HIT"
            return json.loads(hit)
    time.sleep(0.5)  # 重い集計のつもり
    with db() as con:
        items = [{"name": n, "price": p} for n, p in con.execute("SELECT name, price FROM menu ORDER BY name")]
    if cache:
        cache.set("menu", json.dumps(items), ex=30)
        response.headers["X-Cache"] = "MISS"
    return items


@app.get("/health")
def health():
    """データベースとキャッシュにつながるかを返す。"""
    with db() as con:
        con.execute("SELECT 1")
    status = {"db": "ok", "cache": "なし"}
    if REDIS_URL:
        import redis

        redis.Redis.from_url(REDIS_URL).ping()
        status["cache"] = "ok"
    return status
