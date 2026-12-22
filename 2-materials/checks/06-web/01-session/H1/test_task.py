"""I01-WEB-001-H1 のチェック内容。"""

from datetime import datetime, timedelta

from helpers import load

T0 = datetime(2027, 1, 15, 12, 0)


def test_1_セッションを作って取り出せる():
    m = load("session")
    store = m.SessionStore()
    sid = store.create("sato", T0)
    assert store.get(sid, T0) == "sato", "作ったセッションIDで、ユーザー名が取り出せるはずです"
    assert store.get("unknown", T0) is None, "知らないセッションIDなら None のはずです"


def test_2_セッションIDは推測できない():
    m = load("session")
    store = m.SessionStore()
    ids = {store.create("sato", T0) for _ in range(50)}
    assert len(ids) == 50, "セッションIDが重なっています。毎回ちがう値にしよう"
    assert all(len(i) >= 32 for i in ids), "セッションIDが短すぎます。secrets.token_urlsafe(32) を使おう"
    assert not any(i.isdigit() for i in ids), "セッションIDが数字だけです。連番は推測されやすいので、secrets を使おう"


def test_3_30分なにもしないとログアウトする():
    m = load("session")
    store = m.SessionStore()
    sid = store.create("sato", T0)
    assert store.get(sid, T0 + timedelta(minutes=29)) == "sato", "29分後は、まだ使えるはずです"
    assert store.get(sid, T0 + timedelta(minutes=58)) == "sato", "使うたびに時刻が更新されるので、29分後に使えば58分後もまだ使えるはずです"
    assert store.get(sid, T0 + timedelta(minutes=89)) is None, "最後に使ってから31分たったら、None のはずです"
    sid2 = store.create("suzuki", T0)
    store.destroy(sid2)
    assert store.get(sid2, T0) is None, "destroy したセッションは、None のはずです"
    store.destroy("unknown")


def test_4_Cookieを読み書きできる():
    m = load("session")
    assert m.parse_cookie("a=1; session_id=abc=; theme=dark") == {"a": "1", "session_id": "abc=", "theme": "dark"}, \
        "parse_cookie の結果が正しくありません。値に = が入っていても、最初の = で分けよう"
    assert m.parse_cookie("") == {}, "空の Cookie ヘッダーなら {} のはずです"
    header = m.set_cookie_header("xyz")
    assert header.startswith("session_id=xyz"), "Set-Cookie は session_id=セッションID で始まるはずです"
    for attr in ["HttpOnly", "Secure", "SameSite=Lax", "Path=/"]:
        assert attr in header, f"Set-Cookie に {attr} を付けよう"
