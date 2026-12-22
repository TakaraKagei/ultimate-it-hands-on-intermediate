"""古いシステムの保存方法（塩なしの SHA-256）が、どれだけ破られやすいかを試す（練習用）。

使い方:
    python crack_demo.py
"""

import csv
import hashlib
import time
from pathlib import Path

words = Path("common_passwords.txt").read_text(encoding="utf-8").split()
table = {hashlib.sha256(w.encode()).hexdigest(): w for w in words}  # 先に全部計算しておける

start = time.perf_counter()
with open("old_users.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
for row in rows:
    found = table.get(row["password_sha256"])
    print(f"{row['login']:9} {row['password_sha256'][:16]}…  → {found or '（見つからない）'}")
print(f"かかった時間：{time.perf_counter() - start:.4f}秒")
