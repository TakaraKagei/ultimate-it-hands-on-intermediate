"""I01-NET-004-H1 のチェック内容（make_certs.sh で練習用の証明書を作り、https_server.py を動かして確かめる）。"""

import atexit
import shutil
import ssl
import subprocess
import tempfile

from helpers import TARGET, load

_STATE = {}


def setup():
    """証明書を作り、4種類の証明書でサーバーを動かす（1回だけ）。"""
    if _STATE:
        return _STATE
    assert shutil.which("openssl"), "openssl コマンドが見つかりません"
    tmp = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, tmp, True)  # 練習用の鍵を、終わったら消す
    r = subprocess.run(["bash", str(TARGET / "make_certs.sh"), tmp], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, f"make_certs.sh が失敗しました：{r.stderr}"
    server = load("https_server")
    _STATE["ca"] = f"{tmp}/ca.crt"
    for name in ("server", "short", "wronghost", "selfsigned"):
        https, http = server.serve(f"{tmp}/{name}.crt", f"{tmp}/{name}.key", 0, 0)
        _STATE[name] = (https.server_address[1], http.server_address[1])
    return _STATE


def test_1_HTTPを組み立てる():
    m, s = load("tls_check"), setup()
    port = s["server"][0]
    r = m.fetch("127.0.0.1", port, "/api/menu", cafile=s["ca"], server_hostname="localhost")
    assert r["status"] == 200 and r["reason"] == "OK"
    assert r["headers"]["cache-control"] == "max-age=60", "ヘッダーの名前は小文字にそろえよう"
    assert "カフェラテ" in r["body"] and r["tls"]["version"] in ("TLSv1.2", "TLSv1.3")
    head = m.fetch("127.0.0.1", port, "/api/menu", method="HEAD", cafile=s["ca"], server_hostname="localhost")
    assert head["status"] == 200 and head["body"] == "", "HEAD は、ヘッダーだけが返る"


def test_2_メソッドと状態コード():
    m, s = load("tls_check"), setup()
    port = s["server"][0]
    post = m.fetch("127.0.0.1", port, "/api/orders", "POST", '{"item": "latte", "count": 2}', cafile=s["ca"], server_hostname="localhost")
    assert post["status"] == 201 and post["headers"]["location"] == "/api/orders/A-1001", "POST の本文には Content-Length を付けて送ろう"
    bad = m.fetch("127.0.0.1", port, "/api/orders", "POST", '{"item": "coffee-jelly"}', cafile=s["ca"], server_hostname="localhost")
    assert bad["status"] == 400
    delete = m.fetch("127.0.0.1", port, "/api/menu", "DELETE", cafile=s["ca"], server_hostname="localhost")
    assert delete["status"] == 405 and delete["headers"]["allow"] == "GET, HEAD, POST"
    plain = m.fetch("127.0.0.1", s["server"][1], "/api/menu", use_tls=False, server_hostname="localhost")
    assert plain["tls"] is None and plain["status"] == 301 and plain["headers"]["location"].startswith("https://localhost:")


def test_3_証明書を確かめる():
    m, s = load("tls_check"), setup()
    ok = m.inspect_tls("127.0.0.1", s["server"][0], cafile=s["ca"], server_hostname="localhost")
    assert ok["verified"] is True and ok["error"] is None and ok["subject_cn"] == "reserve.komorebi-coffee.example"
    assert "DNS:localhost" in ok["san"] and "IP Address:127.0.0.1" in ok["san"]
    assert 88 <= ok["days_left"] <= 90
    wrong = m.inspect_tls("127.0.0.1", s["wronghost"][0], cafile=s["ca"], server_hostname="localhost")
    assert wrong["verified"] is False and "Hostname mismatch" in wrong["error"], "名前が違う証明書は、確かめられない"
    selfs = m.inspect_tls("127.0.0.1", s["selfsigned"][0], cafile=s["ca"], server_hostname="localhost")
    assert selfs["verified"] is False and "self-signed" in selfs["error"]
    noca = m.inspect_tls("127.0.0.1", s["server"][0], server_hostname="localhost")
    assert noca["verified"] is False, "練習用の認証局を信用しなければ、確かめられない（cafile を渡さないとき）"


def test_4_期限の計算():
    m = load("tls_check")
    now = ssl.cert_time_to_seconds("Mar 12 00:00:00 2027 GMT")
    assert m.days_left("Mar 22 07:16:46 2027 GMT", now) == 10
    assert m.days_left("Mar 12 12:00:00 2027 GMT", now) == 0, "1日に満たないときは 0（切り捨て）"
    assert m.days_left("Mar 11 00:00:00 2027 GMT", now) == -1, "期限を過ぎていたら、マイナス"


def test_5_直すことを並べる():
    m, s = load("tls_check"), setup()
    short = m.inspect_tls("127.0.0.1", s["short"][0], cafile=s["ca"], server_hostname="localhost")
    resp = m.fetch("127.0.0.1", s["short"][0], "/", cafile=s["ca"], server_hostname="localhost")
    redirect = m.fetch("127.0.0.1", s["short"][1], "/", use_tls=False, server_hostname="localhost")
    got = m.findings(short, resp, redirect)
    assert len(got) == 1 and "期限" in got[0], f"期限が30日より近いことだけが見つかるはず：{got}"
    no_hsts = dict(resp, headers={k: v for k, v in resp["headers"].items() if k != "strict-transport-security"})
    no_redirect = dict(redirect, status=200, headers={})
    full = m.findings({"verified": False, "error": "self-signed certificate"}, no_hsts, no_redirect)
    assert any("self-signed" in f for f in full) and any("HSTS" in f for f in full) and any("転送" in f for f in full)
    assert m.findings(m.inspect_tls("127.0.0.1", s["server"][0], cafile=s["ca"], server_hostname="localhost"), None, None) == []
