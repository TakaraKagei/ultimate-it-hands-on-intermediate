"""動いているデータベースを、ファイルのコピーでバックアップすると？を試す（読んで、動かして調べる）。

使い方（07-db/05-backup フォルダで）:
    python copy_demo.py
"""

import shutil
import sqlite3
import tempfile
from pathlib import Path

work = Path(tempfile.mkdtemp())
db = work / "cafe.db"

# 予約のアプリが動いている、という場面を作る（接続したまま、予約を書き込む）
app = sqlite3.connect(db)
app.execute("PRAGMA journal_mode = WAL")  # 書き込みを速くする設定。本番でよく使う
app.execute("CREATE TABLE reservations (id INTEGER PRIMARY KEY, name TEXT)")
app.executemany("INSERT INTO reservations (name) VALUES (?)", [(f"お客さま{i}",) for i in range(100)])
app.commit()
print("アプリが書き込んだ予約：100件（確定済み）")
print("フォルダの中：", sorted(p.name for p in work.iterdir()))

# 1. ファイルをコピーする
shutil.copy(db, work / "copy.db")
# 2. SQLite のバックアップの機能を使う
dest = sqlite3.connect(work / "backup.db")
app.backup(dest)
dest.close()

for name in ["copy.db", "backup.db"]:
    try:
        n = sqlite3.connect(work / name).execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
        print(f"{name}：予約 {n} 件")
    except sqlite3.Error as e:
        print(f"{name}：読めません（{e}）")
