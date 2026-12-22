"""山田さんが書いた、席の予約の処理（PR #61）。"""

import sqlite3


def reserve(path, slot, name):
    """slot の席を1つ予約する。予約できたら True、満席なら False。"""
    con = sqlite3.connect(path, timeout=10)
    try:
        left = con.execute("SELECT left_count FROM seats WHERE slot = ?", (slot,)).fetchone()[0]
        if left < 1:
            return False
        con.execute("UPDATE seats SET left_count = ? WHERE slot = ?", (left - 1, slot))
        con.execute("INSERT INTO reservations (slot, name) VALUES (?, ?)", (slot, name))
        con.commit()
        return True
    finally:
        con.close()
