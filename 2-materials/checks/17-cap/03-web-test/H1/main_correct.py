"""こもれび珈琲の席の予約 API（ログイン付き）。

    uvicorn main:app --reload

データベースは SQLite。ファイルの場所は環境変数 CAFE_DB（なければ cafe.db）。
初めて使うときに、db/schema.sql でテーブルを作る。
"""

import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator

SCHEMA = Path(__file__).parent / "db" / "schema.sql"
SEATS_PER_SLOT = 20
TOKEN_HOURS = 24
# OWASP の推奨（scrypt：N=2^17・r=8・p=1）。約128MiBのメモリを使うので、maxmem を広げる
SCRYPT = {"n": 2**17, "r": 8, "p": 1, "maxmem": 2**28}
FIRST_SLOT, LAST_SLOT = "10:00", "19:30"

app = FastAPI(title="こもれび珈琲 席の予約")


# ---- データベース ----

def get_db():
    db = sqlite3.connect(os.environ.get("CAFE_DB", "cafe.db"))
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'users'").fetchone() is None:
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
    try:
        yield db
    finally:
        db.close()


DB = Annotated[sqlite3.Connection, Depends(get_db)]


# ---- パスワード ----

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    _, salt_hex, digest_hex = stored.split("$")
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), **SCRYPT)
    return hmac.compare_digest(digest.hex(), digest_hex)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ---- 入力の形 ----

class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=128)


class ReservationIn(BaseModel):
    date: date
    time: str = Field(pattern=r"^\d{2}:(00|30)$")
    people: int = Field(ge=1, le=8)

    @field_validator("time")
    @classmethod
    def within_hours(cls, value: str) -> str:
        if not FIRST_SLOT <= value <= LAST_SLOT:
            raise ValueError(f"予約できる時刻は {FIRST_SLOT}〜{LAST_SLOT} です")
        return value


# ---- ログインしている人 ----

def current_user(db: DB, authorization: Annotated[str | None, Header()] = None) -> sqlite3.Row:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "ログインしてください",
                                 headers={"WWW-Authenticate": "Bearer"})
    if not authorization or not authorization.startswith("Bearer "):
        raise unauthorized
    token = authorization.removeprefix("Bearer ")
    user = db.execute(
        "SELECT users.* FROM sessions JOIN users ON users.id = sessions.user_id "
        "WHERE sessions.token = ? AND sessions.expires_at > ?",
        (token, now_utc().isoformat()),
    ).fetchone()
    if user is None:
        raise unauthorized
    return user


User = Annotated[sqlite3.Row, Depends(current_user)]


# ---- API ----

@app.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(body: Credentials, db: DB):
    try:
        with db:
            cur = db.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)",
                             (body.email.lower(), hash_password(body.password)))
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "このメールアドレスは登録済みです") from None
    return {"id": cur.lastrowid, "email": body.email.lower()}


@app.post("/login")
def login(body: Credentials, db: DB):
    user = db.execute("SELECT * FROM users WHERE email = ?", (body.email.lower(),)).fetchone()
    if user is None or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "メールアドレスかパスワードがちがいます")
    token = secrets.token_urlsafe(32)
    expires = now_utc() + timedelta(hours=TOKEN_HOURS)
    with db:
        db.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
                   (token, user["id"], expires.isoformat()))
    return {"token": token, "token_type": "bearer"}


@app.get("/me")
def me(user: User):
    return {"id": user["id"], "email": user["email"]}


def as_dict(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "date": row["date"], "time": row["time"], "people": row["people"]}


@app.get("/reservations")
def list_reservations(user: User, db: DB):
    rows = db.execute("SELECT * FROM reservations WHERE user_id = ? ORDER BY date, time, id",
                      (user["id"],)).fetchall()
    return [as_dict(r) for r in rows]


@app.post("/reservations", status_code=status.HTTP_201_CREATED)
def create_reservation(body: ReservationIn, user: User, db: DB):
    day = body.date.isoformat()
    with db:
        db.execute("BEGIN IMMEDIATE")  # 席の数を数えてから入れるまで、ほかの書き込みを待たせる
        taken = db.execute("SELECT COALESCE(SUM(people), 0) FROM reservations WHERE date = ? AND time = ?",
                           (day, body.time)).fetchone()[0]
        if taken + body.people > SEATS_PER_SLOT:
            raise HTTPException(status.HTTP_409_CONFLICT, f"満席です（残り {SEATS_PER_SLOT - taken} 席）")
        cur = db.execute("INSERT INTO reservations (user_id, date, time, people) VALUES (?, ?, ?, ?)",
                         (user["id"], day, body.time, body.people))
    row = db.execute("SELECT * FROM reservations WHERE id = ?", (cur.lastrowid,)).fetchone()
    return as_dict(row)


@app.delete("/reservations/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reservation(reservation_id: int, user: User, db: DB):
    with db:
        cur = db.execute("DELETE FROM reservations WHERE id = ? AND user_id = ?", (reservation_id, user["id"]))
    if cur.rowcount == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "予約が見つかりません")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
