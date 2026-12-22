"""予約システムのログイン（認証）と、操作してよいかの判定（認可）。

- パスワードは scrypt（塩つき・遅いハッシュ）で保存する
- ログインできたら、署名つきのトークンを渡す
- トークンの中身（だれ・役割・店）で、操作してよいかを決める
"""

import base64
import hashlib
import hmac
import json
import secrets

N, R, P = 2**17, 8, 1  # OWASP の Password Storage Cheat Sheet の scrypt の最小の設定
MAXMEM = 2**28


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str, *, n: int = N) -> str:
    """パスワードを "scrypt$n$r$p$塩$ハッシュ" の形にする。塩は毎回ちがう16バイト。"""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=R, p=P, maxmem=MAXMEM, dklen=32)
    return f"scrypt${n}${R}${P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    """保存した形から設定と塩を取り出して計算し直し、同じなら True。"""
    try:
        name, n, r, p, salt, digest = stored.split("$")
    except ValueError:
        return False
    if name != "scrypt":
        return False
    again = hashlib.scrypt(password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), maxmem=MAXMEM, dklen=32)
    return hmac.compare_digest(again, _unb64(digest))


def needs_rehash(stored: str) -> bool:
    """今の設定より弱い形で保存されていれば True（次のログインのときに作り直す）。"""
    parts = stored.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return True
    return (int(parts[1]), int(parts[2]), int(parts[3])) != (N, R, P)


def make_token(claims: dict, secret: bytes, expires_at: int) -> str:
    """claims に期限（exp）を足して JSON にし、HMAC-SHA256 で署名した "本文.署名" を返す。"""
    body = _b64(json.dumps({**claims, "exp": expires_at}, sort_keys=True, ensure_ascii=False).encode())
    sig = _b64(hmac.new(secret, body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token: str, secret: bytes, now: int) -> dict:
    """署名と期限を確かめて claims を返す。おかしければ ValueError。"""
    try:
        body, sig = token.split(".")
    except ValueError:
        raise ValueError("トークンの形が違います") from None
    expected = _b64(hmac.new(secret, body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        raise ValueError("署名が合いません（書きかえられたトークンです）")
    claims = json.loads(_unb64(body))
    if now >= claims["exp"]:
        raise ValueError("トークンの期限が切れています")
    return claims


def authorize(claims: dict, action: str, reservation: dict) -> bool:
    """操作してよいかを返す。決まりにないものは、すべて False（決めていないことは許さない）。

    - customer：自分の予約（user_id が同じ）だけを view・cancel できる
    - staff：自分の店（shop が同じ）の予約を view できる
    - manager：自分の店の予約を view・cancel・edit できる
    """
    role = claims.get("role")
    if role == "customer":
        return action in ("view", "cancel") and reservation["user_id"] == claims.get("sub")
    if role == "staff":
        return action == "view" and reservation["shop"] == claims.get("shop")
    if role == "manager":
        return action in ("view", "cancel", "edit") and reservation["shop"] == claims.get("shop")
    return False
