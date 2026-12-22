"""I01-VIRT-002-H1 のチェック内容（compose.yaml の書き方を読み取って確かめる）。"""

import yaml

from helpers import read


def compose():
    try:
        data = yaml.safe_load(read("compose.yaml"))
    except yaml.YAMLError as e:
        raise AssertionError(f"compose.yaml の書き方に誤りがあります（字下げを確かめよう）：{e}") from None
    assert isinstance(data, dict) and isinstance(data.get("services"), dict), "compose.yaml に services: を書こう"
    return data


def service(name):
    s = compose()["services"].get(name)
    assert isinstance(s, dict), f"services に {name} がありません"
    return s


def env(s):
    e = s.get("environment") or {}
    if isinstance(e, list):
        e = dict(item.split("=", 1) for item in e if "=" in item)
    return {k: str(v) for k, v in e.items()}


def test_1_3つのサービス():
    api, db, cache = service("api"), service("db"), service("cache")
    build = api.get("build")
    context = build.get("context") if isinstance(build, dict) else build
    assert str(context).rstrip("/") in ("./api", "api"), "api は build: ./api で、api フォルダからイメージを作ろう"
    assert db.get("image") == "postgres:18", f"db のイメージは postgres:18 にしよう（今は {db.get('image')}）"
    assert cache.get("image") == "redis:8", f"cache のイメージは redis:8 にしよう（今は {cache.get('image')}）"


def test_2_データベースのデータを残す():
    db = service("db")
    vols = [str(v) for v in db.get("volumes") or []]
    if any(v.endswith("/var/lib/postgresql/data") for v in vols):
        raise AssertionError("postgres:18 では、ボリュームは /var/lib/postgresql につなぐ（/data を付けない）")
    assert "db-data:/var/lib/postgresql" in vols, "db の volumes に db-data:/var/lib/postgresql を書こう"
    assert "db-data" in (compose().get("volumes") or {}), "いちばん下に volumes: と db-data: を書いて、名前付きボリュームを作ろう"
    assert not db.get("ports"), "db のポートは外に出さない（ports を書かない）"
    assert not service("cache").get("ports"), "cache のポートも外に出さない"


def test_3_パスワードはenvファイルから():
    db_env, api_env = env(service("db")), env(service("api"))
    assert db_env.get("POSTGRES_PASSWORD") in ("${POSTGRES_PASSWORD}", "$POSTGRES_PASSWORD"), \
        "パスワードを compose.yaml に直接書かず、POSTGRES_PASSWORD: ${POSTGRES_PASSWORD} で .env から読もう"
    url = api_env.get("DATABASE_URL", "")
    assert url, "api の environment に DATABASE_URL を書こう"
    assert "${POSTGRES_PASSWORD}" in url, "DATABASE_URL のパスワードも ${POSTGRES_PASSWORD} にしよう"
    assert "@db:5432/" in url, f"DATABASE_URL は、サービスの名前（db）でデータベースを指そう（今は {url}）"
    redis_url = api_env.get("REDIS_URL", "")
    assert redis_url.startswith("redis://cache:6379"), f"REDIS_URL は redis://cache:6379/0 にしよう（今は {redis_url or 'なし'}）"


def test_4_準備ができてから起動する():
    for name, word in [("db", "pg_isready"), ("cache", "redis-cli")]:
        hc = service(name).get("healthcheck") or {}
        test = hc.get("test")
        text = " ".join(test) if isinstance(test, list) else str(test or "")
        assert word in text, f"{name} に healthcheck を書き、test で {word} を使おう"
    deps = service("api").get("depends_on")
    assert isinstance(deps, dict), "api の depends_on は、db: と cache: の下に condition: service_healthy を書く形にしよう"
    for name in ["db", "cache"]:
        cond = (deps.get(name) or {}).get("condition")
        assert cond == "service_healthy", f"api の depends_on の {name} に condition: service_healthy を書こう"


def test_5_APIだけを外に出す():
    ports = [str(p) for p in service("api").get("ports") or []]
    assert "8000:8000" in ports, "api の ports に \"8000:8000\" を書こう"
    text = read("compose.yaml")
    assert "practice" not in text, "compose.yaml にパスワード（practice）が書かれています。.env に書こう"
