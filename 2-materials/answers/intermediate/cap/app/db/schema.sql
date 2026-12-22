-- こもれび珈琲の席の予約（SQLite）
-- 使う前に PRAGMA foreign_keys = ON; を実行すること（SQLite は既定で外部キーを確かめない）

CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE sessions (
    token      TEXT    PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT    NOT NULL
);

CREATE TABLE reservations (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date       TEXT    NOT NULL,
    time       TEXT    NOT NULL,
    people     INTEGER NOT NULL CHECK (people BETWEEN 1 AND 8),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_reservations_slot ON reservations (date, time);
CREATE INDEX idx_reservations_user ON reservations (user_id);
