"""席の予約と取り消し（同時に予約されても、席の数を超えない）。"""

import sqlite3


def reserve(path, slot, name):
    """slot の席を1つ予約する。予約できたら True、満席なら False。

    席を減らすことと、予約を記録することを、1つのトランザクションで行う。
    """
    con = sqlite3.connect(path, timeout=10)
    try:
        with con:  # 最後まで成功したら確定（commit）、例外が起きたら取り消し（rollback）
            # 「残りが1以上なら1減らす」を1つのSQLで行う。読んでから書くと、そのあいだに他の人が割り込む
            cur = con.execute(
                "UPDATE seats SET left_count = left_count - 1 WHERE slot = ? AND left_count >= 1",
                (slot,),
            )
            if cur.rowcount == 0:
                return False
            con.execute("INSERT INTO reservations (slot, name) VALUES (?, ?)", (slot, name))
        return True
    finally:
        con.close()


def cancel(path, reservation_id):
    """予約を取り消して、席を1つ戻す。取り消せたら True、その予約がなければ False。"""
    con = sqlite3.connect(path, timeout=10)
    try:
        with con:
            row = con.execute(
                "DELETE FROM reservations WHERE id = ? RETURNING slot", (reservation_id,)
            ).fetchone()
            if row is None:
                return False
            con.execute("UPDATE seats SET left_count = left_count + 1 WHERE slot = ?", (row[0],))
        return True
    finally:
        con.close()
