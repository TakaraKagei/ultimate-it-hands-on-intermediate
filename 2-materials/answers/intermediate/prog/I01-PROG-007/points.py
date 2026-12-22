"""こもれび珈琲のポイントカード。

決まっているのは PointCard の使い方（earn・use・balance）だけで、中の分け方は自分で考える。
これは分け方の一例。
"""

from datetime import date

YEN_PER_POINT = 100  # 100円ごとに1ポイント
BIRTHDAY_RATE = 2  # 誕生月はポイント2倍
EXPIRE_DAYS = 365  # 最後に使った・ためた日から365日を過ぎると消える


def points_for(amount: int, birthday_month: bool) -> int:
    """会計の金額から、たまるポイントを計算する（端数は切り捨て）。"""
    base = amount // YEN_PER_POINT
    return base * BIRTHDAY_RATE if birthday_month else base


def is_expired(last_used: date | None, today: date) -> bool:
    """最後に使った・ためた日から EXPIRE_DAYS 日を過ぎていれば True。"""
    return last_used is not None and (today - last_used).days > EXPIRE_DAYS


def require_not_negative(value: int, label: str) -> None:
    """マイナスの値なら ValueError を起こす。"""
    if value < 0:
        raise ValueError(f"{label}はマイナスにできません")


class PointCard:
    """1人分のポイントカード。"""

    def __init__(self, birth_month: int) -> None:
        if not 1 <= birth_month <= 12:
            raise ValueError("誕生月は1〜12にしてください")
        self.birth_month = birth_month
        self._points = 0
        self._last_used: date | None = None

    def _refresh(self, today: date) -> None:
        """期限が切れていれば、残高を0にする。"""
        if is_expired(self._last_used, today):
            self._points = 0

    def balance(self, today: date) -> int:
        """today の時点のポイント残高を返す。"""
        self._refresh(today)
        return self._points

    def earn(self, amount: int, today: date) -> int:
        """amount 円の会計でポイントをため、たまったポイントを返す。"""
        require_not_negative(amount, "金額")
        self._refresh(today)
        earned = points_for(amount, today.month == self.birth_month)
        self._points += earned
        self._last_used = today
        return earned

    def use(self, points: int, bill: int, today: date) -> int:
        """points ポイントを bill 円の会計に使い、支払う金額を返す。

        残高より多く、または会計の金額より多くは使えない（ValueError）。
        """
        require_not_negative(points, "ポイント")
        require_not_negative(bill, "金額")
        self._refresh(today)
        if points > self._points:
            raise ValueError("ポイントが足りません")
        if points > bill:
            raise ValueError("会計の金額より多くは使えません")
        self._points -= points
        self._last_used = today
        return bill - points
