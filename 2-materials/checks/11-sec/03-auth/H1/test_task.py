"""I01-SEC-003-H1 のチェック内容。"""

import base64
import json

from helpers import load

KEY = b"k" * 32
FAST = 2**14  # チェックを速くするため、多くの場面では小さい設定で試す


def test_1_パスワードを保存する形():
    m = load("auth")
    assert (m.N, m.R, m.P) == (2**17, 8, 1), "N・R・P は OWASP の最小の設定（2**17・8・1）にしよう"
    stored = m.hash_password("latte-2027")
    parts = stored.split("$")
    assert len(parts) == 6 and parts[:4] == ["scrypt", "131072", "8", "1"], "\"scrypt$n$r$p$塩$ハッシュ\" の形にしよう"
    assert "latte-2027" not in stored, "パスワードそのものを保存しないようにしよう"
    assert m.hash_password("latte-2027", n=FAST) != m.hash_password("latte-2027", n=FAST), "塩は毎回ちがう値にしよう"


def test_2_パスワードを確かめる():
    m = load("auth")
    stored = m.hash_password("latte-2027", n=FAST)
    assert m.verify_password("latte-2027", stored) is True
    assert m.verify_password("latte-2028", stored) is False
    assert m.verify_password("latte-2027", "8d969eef6ecad3c29a3a629280e686cf") is False, "形が違う保存の値なら False にしよう"
    assert m.verify_password("latte-2027", m.hash_password("latte-2027")) is True, "保存した値の n を使って計算し直そう"


def test_3_古い形を作り直す():
    m = load("auth")
    assert m.needs_rehash(m.hash_password("x", n=FAST)) is True, "今より弱い n なら True"
    assert m.needs_rehash("8d969eef6ecad3c29a3a629280e686cf") is True, "scrypt でない古い形なら True"
    assert m.needs_rehash(f"scrypt${2**17}$8$1$AAAA$AAAA") is False, "今の設定と同じなら False"


def test_4_トークンの署名と期限():
    m = load("auth")
    claims = {"sub": "tanaka", "role": "customer", "shop": "honten"}
    token = m.make_token(claims, KEY, 1800000000)
    got = m.read_token(token, KEY, 1700000000)
    assert {k: got[k] for k in claims} == claims and got["exp"] == 1800000000, "claims と exp を読めるようにしよう"
    body, sig = token.split(".")
    data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    data["role"] = "manager"
    forged = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=") + "." + sig
    for bad, now, why in [(forged, 1700000000, "書きかえた本文"), (token, 1800000000, "期限ちょうど"),
                          (token.replace(".", ""), 1700000000, "形が違う"), (token, 1700000000, "違う鍵")]:
        try:
            m.read_token(bad, b"x" * 32 if why == "違う鍵" else KEY, now)
        except ValueError:
            continue
        raise AssertionError(f"{why}のトークンは ValueError にしよう")


def test_5_操作してよいかの判定():
    m = load("auth")
    r = {"id": 7, "user_id": "tanaka", "shop": "honten"}
    other_shop = {"id": 8, "user_id": "hanako", "shop": "ekimae"}
    cases = [
        ({"sub": "tanaka", "role": "customer"}, "view", r, True, "お客さまは自分の予約を見られる"),
        ({"sub": "tanaka", "role": "customer"}, "cancel", r, True, "お客さまは自分の予約を取り消せる"),
        ({"sub": "mori", "role": "customer"}, "view", r, False, "お客さまは他人の予約を見られない"),
        ({"sub": "tanaka", "role": "customer"}, "edit", r, False, "お客さまは edit できない"),
        ({"sub": "s1", "role": "staff", "shop": "honten"}, "view", r, True, "店員は自分の店の予約を見られる"),
        ({"sub": "s1", "role": "staff", "shop": "honten"}, "cancel", r, False, "店員は取り消せない"),
        ({"sub": "s1", "role": "staff", "shop": "honten"}, "view", other_shop, False, "店員は他の店の予約を見られない"),
        ({"sub": "m1", "role": "manager", "shop": "honten"}, "edit", r, True, "店長は自分の店の予約を edit できる"),
        ({"sub": "m1", "role": "manager", "shop": "honten"}, "cancel", other_shop, False, "店長も他の店は操作できない"),
        ({"sub": "m1", "role": "manager", "shop": "honten"}, "delete_all", r, False, "決まりにない操作は許さない"),
        ({"sub": "x", "role": "admin"}, "view", r, False, "決まりにない役割は許さない"),
        ({"sub": "x"}, "view", r, False, "役割がなければ許さない"),
    ]
    for claims, action, res, expected, label in cases:
        assert m.authorize(claims, action, res) is expected, f"{label}（authorize が {not expected} を返しています）"
