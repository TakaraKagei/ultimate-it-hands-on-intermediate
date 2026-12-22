"""exports/ のCSVを調べてから、1つの merged.csv にまとめる（読んで、動かして使う）。

- 文字コードが分からないファイルは、まとめずに、どの行がおかしいかを表示する
- merged.csv は、Excelで開けるように、BOMつきのUTF-8で書く

使い方:
    python merge_csv.py
"""

import csv
import io
from pathlib import Path

from textcheck import inspect, to_text

print(f"{'ファイル':22} {'文字コード':10} {'改行':6} {'行数':>4}  UTF-8で読めない行")
rows = []
for path in sorted(Path("exports").glob("*.csv")):
    info = inspect(path)
    print(f"{info['file']:22} {info['encoding']:10} {info['newline']:6} {info['lines']:>4}  {info['bad_utf8_lines'] or ''}")
    if info["encoding"] == "unknown":
        continue
    reader = csv.reader(io.StringIO(to_text(path.read_bytes())))
    next(reader)
    rows.extend(reader)

with open("merged.csv", "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["日付", "商品", "数量", "金額"])
    writer.writerows(sorted(rows))
print(f"\nmerged.csv に {len(rows)} 行を書きました（BOMつきUTF-8・CRLF）")
