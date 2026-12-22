"""I01-WEB-002-H1 のチェック内容。"""

from fastapi.testclient import TestClient

from helpers import load

OK = {"name": "佐藤", "day": "2027-01-15", "start": "18:30", "party": 4}


def client():
    return TestClient(load("app").app)


def test_1_予約を作って一覧に出る():
    c = client()
    r = c.post("/reservations", json=OK)
    assert r.status_code == 201, f"POST /reservations は 201 を返すはずですが、{r.status_code} でした"
    body = r.json()
    assert body["id"] == 1 and body["name"] == "佐藤" and body["party"] == 4, f"作った予約に番号（id: 1）が付いて返るはずです：{body}"
    c.post("/reservations", json={**OK, "name": "鈴木"})
    names = [x["name"] for x in c.get("/reservations").json()]
    assert names == ["佐藤", "鈴木"], f"GET /reservations で、作った順に2件が返るはずですが、{names} でした"


def test_2_正しくない入力は422():
    c = client()
    for bad, why in [({**OK, "party": 9}, "人数9人"), ({**OK, "party": 0}, "人数0人"), ({**OK, "name": ""}, "名前が空"), ({**OK, "day": "1月15日"}, "日付の形が違う")]:
        r = c.post("/reservations", json=bad)
        assert r.status_code == 422, f"{why}の予約は 422 になるはずですが、{r.status_code} でした。Pydantic のモデルと Field で決めよう"


def test_3_同じ予約は409():
    c = client()
    c.post("/reservations", json=OK)
    r = c.post("/reservations", json=OK)
    assert r.status_code == 409, f"同じ名前・日・時刻の予約は 409 になるはずですが、{r.status_code} でした"


def test_4_1件の取得と取り消し():
    c = client()
    c.post("/reservations", json=OK)
    assert c.get("/reservations/1").json()["name"] == "佐藤", "GET /reservations/1 で、1番の予約が返るはずです"
    assert c.get("/reservations/99").status_code == 404, "ない番号は 404 のはずです"
    assert c.delete("/reservations/1").status_code == 204, "DELETE /reservations/1 は 204 のはずです"
    assert c.get("/reservations").json() == [], "取り消したあと、一覧は空のはずです"
    assert c.delete("/reservations/1").status_code == 404, "もうない予約の取り消しは 404 のはずです"


def test_5_APIの説明書が作られる():
    paths = client().get("/openapi.json").json()["paths"]
    assert "/reservations" in paths and "/reservations/{reservation_id}" in paths, "OpenAPI の説明書に、2つのパスがあるはずです"
