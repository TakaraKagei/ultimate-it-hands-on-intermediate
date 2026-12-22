"""I01-CAP-002-H1 のチェック内容。毎回、新しい SQLite のファイルで確かめる。"""

import os
import sqlite3
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from helpers import TARGET, load

PASSWORD = "komorebi-2027"
OK = {"date": "2027-01-15", "time": "12:00", "people": 4}


def client():
    assert (TARGET / "db" / "schema.sql").exists(), "17-cap/app/db/schema.sql がありません（01 のレッスンで作るファイル）"
    path = Path(tempfile.mkdtemp()) / "cafe.db"
    os.environ["CAFE_DB"] = str(path)
    return TestClient(load("main").app), path


def signup_login(c, email):
    r = c.post("/signup", json={"email": email, "password": PASSWORD})
    assert r.status_code == 201, f"POST /signup は 201 を返そう（今は {r.status_code}：{r.text[:200]}）"
    r = c.post("/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200 and "token" in r.json(), f"POST /login は、200 と token を返そう（今は {r.status_code}：{r.text[:200]}）"
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_1_登録してログインできる():
    c, path = client()
    r = c.post("/signup", json={"email": "mori@example.com", "password": PASSWORD})
    assert r.status_code == 201, f"POST /signup は 201 を返そう（今は {r.status_code}：{r.text[:200]}）"
    assert PASSWORD not in r.text, "登録の返事に、パスワードを入れない"
    assert c.post("/signup", json={"email": "mori@example.com", "password": PASSWORD}).status_code == 409, "同じメールアドレスの登録は 409 にしよう"
    assert c.post("/signup", json={"email": "kita@example.com", "password": "short"}).status_code == 422, "短すぎるパスワード（8文字未満）は 422 にしよう"
    assert c.post("/login", json={"email": "mori@example.com", "password": "wrong-password"}).status_code == 401, "パスワードがちがうログインは 401 にしよう"
    assert c.post("/login", json={"email": "nobody@example.com", "password": PASSWORD}).status_code == 401, "登録していないメールアドレスのログインは 401 にしよう"
    stored = sqlite3.connect(path).execute("SELECT password_hash FROM users").fetchone()[0]
    assert PASSWORD not in stored, "パスワードをそのまま保存している。hashlib.scrypt でハッシュにしよう"
    other = sqlite3.connect(path)
    c.post("/signup", json={"email": "kita@example.com", "password": PASSWORD})
    hashes = [row[0] for row in other.execute("SELECT password_hash FROM users ORDER BY id")]
    assert hashes[0] != hashes[1], "同じパスワードでも、ハッシュが同じになっている。人ごとにちがうソルトを使おう"


def test_2_ログインしないと使えない():
    c, path = client()
    h = signup_login(c, "mori@example.com")
    assert c.get("/reservations").status_code == 401, "トークンなしの GET /reservations は 401 にしよう"
    assert c.get("/reservations", headers={"Authorization": "Bearer nonsense"}).status_code == 401, "でたらめなトークンは 401 にしよう"
    r = c.get("/me", headers=h)
    assert r.status_code == 200 and r.json().get("email") == "mori@example.com", "GET /me は、ログインしている人のメールアドレスを返そう"
    db = sqlite3.connect(path)
    db.execute("UPDATE sessions SET expires_at = '2000-01-01T00:00:00+00:00'")
    db.commit()
    assert c.get("/me", headers=h).status_code == 401, "期限（expires_at）が過ぎたトークンは、401 にしよう"


def test_3_自分の予約だけが見える():
    c, path = client()
    a = signup_login(c, "mori@example.com")
    b = signup_login(c, "kita@example.com")
    r = c.post("/reservations", json=OK, headers=a)
    assert r.status_code == 201, f"POST /reservations は 201 を返そう（今は {r.status_code}：{r.text[:200]}）"
    body = r.json()
    assert body.get("people") == 4 and body.get("time") == "12:00" and "id" in body, f"作った予約（id・date・time・people）を返そう：{body}"
    assert len(c.get("/reservations", headers=a).json()) == 1, "自分の予約の一覧に、作った予約を出そう"
    assert c.get("/reservations", headers=b).json() == [], "ほかの人の予約が見えている。自分（user_id）の予約だけを返そう"


def test_4_決まりを守る():
    c, path = client()
    a = signup_login(c, "mori@example.com")
    for bad, why in (({**OK, "people": 9}, "9人"), ({**OK, "people": 0}, "0人"), ({**OK, "time": "12:15"}, "30分きざみでない時刻"),
                     ({**OK, "time": "09:30"}, "開店前"), ({**OK, "time": "20:00"}, "最後の予約（19:30）より後"),
                     ({**OK, "date": "1月15日"}, "日付の形がちがう")):
        r = c.post("/reservations", json=bad, headers=a)
        assert r.status_code == 422, f"{why}の予約は 422 にしよう（今は {r.status_code}）"
    for _ in range(2):
        c.post("/reservations", json={**OK, "people": 8}, headers=a)
    c.post("/reservations", json={**OK, "people": 2}, headers=a)
    r = c.post("/reservations", json={**OK, "people": 4}, headers=a)
    assert r.status_code == 409, f"18席が埋まった時刻に4人の予約は、満席なので 409 にしよう（今は {r.status_code}）"
    r = c.post("/reservations", json={**OK, "people": 2}, headers=a)
    assert r.status_code == 201, "18席が埋まった時刻でも、2人ならちょうど20席なので予約できる"
    assert c.post("/reservations", json={**OK, "time": "12:30"}, headers=a).status_code == 201, "ちがう時刻の席は、別に数えよう"


def test_5_ほかの人の予約は取り消せない():
    c, path = client()
    a = signup_login(c, "mori@example.com")
    b = signup_login(c, "kita@example.com")
    rid = c.post("/reservations", json=OK, headers=a).json()["id"]
    r = c.delete(f"/reservations/{rid}", headers=b)
    assert r.status_code == 404, f"ほかの人の予約の取り消しは 404 にしよう（予約があることも知らせない。今は {r.status_code}）"
    assert len(c.get("/reservations", headers=a).json()) == 1, "ほかの人が、予約を取り消せてしまった"
    assert c.delete(f"/reservations/{rid}", headers=a).status_code == 204, "自分の予約の取り消しは 204 にしよう"
    assert c.delete(f"/reservations/{rid}", headers=a).status_code == 404, "もうない予約の取り消しは 404 にしよう"
    assert c.delete(f"/reservations/{rid}").status_code == 401, "ログインしていない取り消しは 401 にしよう"
