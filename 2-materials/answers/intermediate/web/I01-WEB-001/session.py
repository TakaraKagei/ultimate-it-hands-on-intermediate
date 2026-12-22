"""ログインしたままにするための、セッションの仕組み。"""

import secrets
from datetime import datetime, timedelta

IDLE_LIMIT = timedelta(minutes=30)  # 30分なにもしなければ、ログアウトする
COOKIE_NAME = "session_id"


class SessionStore:
    """サーバーの中に、セッションID → (ユーザー名, 最後に使った時刻) を覚えておく入れ物。"""

    def __init__(self):
        self._sessions = {}

    def create(self, user, now):
        """新しいセッションを作り、推測できないセッションIDを返す。"""
        # ヒント：secrets.token_urlsafe(32) で、推測できない文字列を作る。連番や時刻は使わない
        session_id = secrets.token_urlsafe(32)
        self._sessions[session_id] = (user, now)
        return session_id

    def get(self, session_id, now):
        """セッションIDのユーザー名を返す。ない・期限切れなら None。使ったら、最後に使った時刻を now にする。"""
        # ヒント：期限切れのセッションは、見つけたときに消しておく
        if session_id not in self._sessions:
            return None
        user, last = self._sessions[session_id]
        if now - last > IDLE_LIMIT:
            del self._sessions[session_id]
            return None
        self._sessions[session_id] = (user, now)
        return user

    def destroy(self, session_id):
        """セッションを消す（ログアウト）。ないIDでもエラーにしない。"""
        self._sessions.pop(session_id, None)


def parse_cookie(header):
    """Cookie ヘッダー（"a=1; session_id=abc"）を、辞書 {"a": "1", "session_id": "abc"} にして返す。"""
    # ヒント："; " で分けてから、それぞれを最初の "=" で2つに分ける
    cookies = {}
    for part in header.split(";"):
        if "=" in part:
            name, value = part.strip().split("=", 1)
            cookies[name] = value
    return cookies


def set_cookie_header(session_id):
    """ログインしたときに返す Set-Cookie ヘッダーの値を返す。

    HttpOnly（JavaScriptから読めない）、Secure（HTTPSだけで送る）、SameSite=Lax、Path=/ を付ける。
    """
    return f"{COOKIE_NAME}={session_id}; HttpOnly; Secure; SameSite=Lax; Path=/"
