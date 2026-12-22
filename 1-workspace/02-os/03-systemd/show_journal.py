"""journalctl の出力をまとめて表示する（読んで、動かして使う）。

使い方:
    python show_journal.py journal.txt
"""

import sys
from pathlib import Path

from journal_report import summarize

s = summarize(Path(sys.argv[1]).read_text(encoding="utf-8").splitlines())
print(f"起動した回数　　：{s['starts']}")
print(f"異常で止まった回数：{s['failures']}（終了コード：{s['exit_codes']}）")
print(f"自動で起動し直した回数の最大：{s['max_restart_counter']}")
print(f"起動し直しをあきらめた：{'はい' if s['gave_up'] else 'いいえ'}")
print(f"最後の状態　　　：{s['last_state']}")
print("アプリのエラー：")
for message, count in s["app_errors"].items():
    print(f"  {count:3} {message}")
