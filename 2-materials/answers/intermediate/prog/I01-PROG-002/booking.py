"""予約の重複を見つけ、空いている時間とテーブルを探す関数。"""


def find_duplicates(reservations):
    """同じ人・同じ日・同じ時刻の予約が2回目以降に出てきたら、その (name, day, time) のタプルをリストで返す。

    reservations は {"name": ..., "day": ..., "time": ...} の辞書のリスト。
    返すリストは、見つけた順に並べる。
    """
    # ヒント：見たことのある予約を、タプルにして集合（set）に入れておく。タプルは集合に入れられるが、辞書やリストは入れられない
    seen = set()
    duplicates = []
    for r in reservations:
        key = (r["name"], r["day"], r["time"])
        if key in seen:
            duplicates.append(key)
        else:
            seen.add(key)
    return duplicates


def free_slots(open_slots, booked):
    """営業時間の枠（open_slots）のうち、予約されていない枠を、open_slots の順のままリストで返す。"""
    # ヒント：booked を集合にしてから in で調べると、予約が多くても速い
    booked_set = set(booked)
    return [slot for slot in open_slots if slot not in booked_set]


def first_fit(tables, party):
    """tables（[(テーブル番号, 席の数), ...]）を前から調べ、party 人が座れる最初のテーブル番号を返す。

    座れるテーブルがなければ None を返す。
    """
    # ヒント：見つかったら、それ以上調べずに break（または return）する
    found = None
    for table_id, seats in tables:
        if seats >= party:
            found = table_id
            break
    return found
