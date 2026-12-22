"""予約のデータの形を、データクラスと型ヒントで決める。"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

MAX_PARTY = 8
STAY_MINUTES = 90


@dataclass(frozen=True)
class Reservation:
    """1件の予約。作ったあとは変更できない（frozen=True）。"""

    name: str
    day: date
    start: time
    party: int

    def __post_init__(self) -> None:
        """作った直後に、値が正しいか確かめる。正しくなければ ValueError を起こす。"""
        # ヒント：名前が空（空白だけも含む）、人数が 1〜MAX_PARTY の外なら ValueError
        if not self.name.strip():
            raise ValueError("名前を入れてください")
        if not 1 <= self.party <= MAX_PARTY:
            raise ValueError(f"人数は1〜{MAX_PARTY}人にしてください")

    def end(self, minutes: int = STAY_MINUTES) -> time:
        """席を使い終わる時刻を返す（start の minutes 分後）。"""
        # ヒント：time どうしは足し算できないので、datetime.combine(day, start) にしてから timedelta を足す
        return (datetime.combine(self.day, self.start) + timedelta(minutes=minutes)).time()


def from_dict(data: dict[str, str]) -> Reservation:
    """フォームから届いた文字列だけの辞書を、Reservation にして返す。

    例：{"name": "佐藤", "day": "2027-01-15", "start": "18:30", "party": "4"}
    """
    # ヒント：date.fromisoformat、time.fromisoformat、int を使う
    return Reservation(
        name=data["name"],
        day=date.fromisoformat(data["day"]),
        start=time.fromisoformat(data["start"]),
        party=int(data["party"]),
    )


def overlaps(a: Reservation, b: Reservation, minutes: int = STAY_MINUTES) -> bool:
    """2つの予約が、同じ日に、席を使う時間が重なっていれば True を返す。

    a が終わる時刻ちょうどに b が始まるときは、重ならない（False）。
    """
    # ヒント：「a の開始 < b の終了」かつ「b の開始 < a の終了」なら重なる
    if a.day != b.day:
        return False
    return a.start < b.end(minutes) and b.start < a.end(minutes)
