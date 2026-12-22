"""受け入れ条件（docs/requirements.md）を、API のテストにしたもの。

    python -m pytest -q
"""

import pytest
from fastapi.testclient import TestClient

PASSWORD = "komorebi-2027"
OK = {"date": "2027-01-15", "time": "12:00", "people": 4}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CAFE_DB", str(tmp_path / "test.db"))  # テストごとに新しいデータベース
    import main
    return TestClient(main.app)


def login(client, email):
    client.post("/signup", json={"email": email, "password": PASSWORD})
    token = client.post("/login", json={"email": email, "password": PASSWORD}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_登録するとログインできる(client):
    assert client.post("/signup", json={"email": "mori@example.com", "password": PASSWORD}).status_code == 201
    assert client.post("/login", json={"email": "mori@example.com", "password": PASSWORD}).status_code == 200


def test_同じメールアドレスは登録できない(client):
    client.post("/signup", json={"email": "mori@example.com", "password": PASSWORD})
    assert client.post("/signup", json={"email": "mori@example.com", "password": PASSWORD}).status_code == 409


def test_予約すると一覧に出る(client):
    h = login(client, "mori@example.com")
    assert client.post("/reservations", json=OK, headers=h).status_code == 201
    assert [r["time"] for r in client.get("/reservations", headers=h).json()] == ["12:00"]


@pytest.mark.parametrize("people", [0, 9])
def test_人数は1から8人(client, people):
    h = login(client, "mori@example.com")
    assert client.post("/reservations", json={**OK, "people": people}, headers=h).status_code == 422


def test_8人は予約できる(client):
    h = login(client, "mori@example.com")
    assert client.post("/reservations", json={**OK, "people": 8}, headers=h).status_code == 201


def test_満席なら断る_ちょうど20席までは予約できる(client):
    h = login(client, "mori@example.com")
    for people in (8, 8, 2):
        client.post("/reservations", json={**OK, "people": people}, headers=h)
    assert client.post("/reservations", json={**OK, "people": 4}, headers=h).status_code == 409
    assert client.post("/reservations", json={**OK, "people": 2}, headers=h).status_code == 201


def test_ログインしていないと一覧を見られない(client):
    assert client.get("/reservations").status_code == 401


def test_ほかの人の予約は見えない(client):
    a = login(client, "mori@example.com")
    b = login(client, "kita@example.com")
    client.post("/reservations", json=OK, headers=a)
    assert client.get("/reservations", headers=b).json() == []


def test_ほかの人の予約は取り消せない(client):
    a = login(client, "mori@example.com")
    b = login(client, "kita@example.com")
    rid = client.post("/reservations", json=OK, headers=a).json()["id"]
    assert client.delete(f"/reservations/{rid}", headers=b).status_code == 404
    assert client.delete(f"/reservations/{rid}", headers=a).status_code == 204
