"""営業時間の判定。今の時刻を外から受け取るので、どんな日時でもテストできる。"""

from datetime import datetime, time, timedelta

OPEN = time(8, 0)
CLOSE = time(20, 0)
CLOSED_WEEKDAYS = {1}  # 火曜日（月曜日が0）


def is_open(now: datetime) -> bool:
    """now が営業中なら True を返す。定休日と、OPEN より前・CLOSE 以降は営業していない。"""
    # ヒント：now.weekday() で曜日、now.time() で時刻が分かる。20:00ちょうどは閉店
    return now.weekday() not in CLOSED_WEEKDAYS and OPEN <= now.time() < CLOSE


def next_open(now: datetime) -> datetime:
    """now が営業中なら now を、そうでなければ次に開店する日時を返す。"""
    # ヒント：今日の開店時刻を過ぎていれば明日から探す。定休日なら、さらに次の日へ進める
    if is_open(now):
        return now
    day = now.date()
    if now.time() >= OPEN:
        day += timedelta(days=1)
    while day.weekday() in CLOSED_WEEKDAYS:
        day += timedelta(days=1)
    return datetime.combine(day, OPEN)


def status_message(clock=datetime.now) -> str:
    """clock() で今の日時を受け取り、案内文を返す。

    営業中：「営業中です（20:00まで）」
    準備中：「準備中です（次の開店：1月20日 08:00）」
    """
    # ヒント：テストでは、決まった日時を返す関数を clock に渡す
    now = clock()
    if is_open(now):
        return f"営業中です（{CLOSE:%H:%M}まで）"
    n = next_open(now)
    return f"準備中です（次の開店：{n.month}月{n.day}日 {n:%H:%M}）"
