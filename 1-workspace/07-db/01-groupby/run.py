"""queries.py のSQLを、cafe.sql のデータで実行して、結果を表示する（読んで、動かして使う）。

使い方（07-db/01-groupby フォルダで）:
    python run.py              # queries.py のすべてのSQLを実行する
    python run.py "SELECT ..." # 書いたSQLを1つだけ試す
"""

import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def connect():
    """cafe.sql を読み込んだ、メモリの中のデータベースを返す。"""
    con = sqlite3.connect(":memory:")
    con.executescript((HERE / "cafe.sql").read_text(encoding="utf-8"))
    return con


def show(con, sql):
    cur = con.execute(sql)
    print(" | ".join(d[0] for d in cur.description))
    for row in cur.fetchall():
        print(" | ".join(str(v) for v in row))


if __name__ == "__main__":
    con = connect()
    if len(sys.argv) > 1:
        show(con, sys.argv[1])
    else:
        sys.path.insert(0, str(HERE))
        import queries

        for name in ["SALES_BY_DAY", "TOP_ITEMS", "BIG_CATEGORIES", "NEVER_ORDERED", "REGULARS"]:
            print(f"--- {name}")
            show(con, getattr(queries, name))
