"""お店が営業中かを表示するプログラム（今のもの）。

使い方:
    python hours_legacy.py
"""

from datetime import datetime


def status_message():
    """今が営業中かどうかの案内文を返す。火曜日は定休日、営業は8時から20時まで。"""
    now = datetime.now()
    if now.weekday() != 1 and 8 <= now.hour < 20:
        return "営業中です（20:00まで）"
    return "準備中です"


if __name__ == "__main__":
    print(status_message())
