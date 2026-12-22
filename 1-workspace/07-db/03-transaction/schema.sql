-- 席の予約の表
CREATE TABLE seats (
    slot       TEXT PRIMARY KEY,                          -- 例：2027-02-14 18:30
    left_count INTEGER NOT NULL CHECK (left_count >= 0)   -- 残りの席の数
);

CREATE TABLE reservations (
    id   INTEGER PRIMARY KEY,
    slot TEXT NOT NULL REFERENCES seats(slot),
    name TEXT NOT NULL CHECK (name <> '')
);
