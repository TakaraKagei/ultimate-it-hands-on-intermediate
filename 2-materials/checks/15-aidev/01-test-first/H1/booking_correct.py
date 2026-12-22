"""席の予約を受け付けてよいかを判定する。"""

OPEN = 10 * 60
CLOSE = 20 * 60
MAX_PEOPLE = 8


def to_minutes(hhmm):
    """"18:30" → 1110（0:00からの分）。"""
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def overlaps(a, b):
    """2つの予約の時間が重なるか。終わった時間に始まるのは、重ならない。"""
    a_start, b_start = to_minutes(a["start"]), to_minutes(b["start"])
    return a_start < b_start + b["minutes"] and b_start < a_start + a["minutes"]


def check_booking(existing, new, seats=20):
    """受け付けられない理由のリストを返す。受け付けられるなら []。"""
    reasons = []
    if not 1 <= new["people"] <= MAX_PEOPLE:
        reasons.append("人数")
    start = to_minutes(new["start"])
    end = start + new["minutes"]
    if start % 30 or start < OPEN or end > CLOSE:
        reasons.append("時間")
    used = sum(r["people"] for r in existing if overlaps(r, new))
    if used + new["people"] > seats:
        reasons.append("満席")
    return reasons
