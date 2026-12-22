"""こもれび珈琲の予約API（FastAPI）。

起動（06-web/02-fastapi フォルダで）:
    uvicorn app:app --reload
"""

from datetime import date, time

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="こもれび珈琲 予約API")


class ReservationIn(BaseModel):
    """予約を作るときに受け取るデータ。"""

    name: str = Field(min_length=1, max_length=50)
    day: date
    start: time
    party: int = Field(ge=1, le=8)


class Reservation(ReservationIn):
    """保存した予約（番号付き）。"""

    id: int


reservations: dict[int, Reservation] = {}
next_id = 1


@app.get("/reservations")
def list_reservations() -> list[Reservation]:
    """予約の一覧を、番号の順に返す。"""
    return [reservations[k] for k in sorted(reservations)]


@app.post("/reservations", status_code=status.HTTP_201_CREATED)
def create_reservation(data: ReservationIn) -> Reservation:
    """予約を作り、番号を付けて返す。同じ日・同じ時刻・同じ名前の予約があれば 409。"""
    # ヒント：Reservation(id=..., **data.model_dump()) で、番号付きの予約を作れる
    global next_id
    for r in reservations.values():
        if (r.name, r.day, r.start) == (data.name, data.day, data.start):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同じ予約がすでにあります")
    reservation = Reservation(id=next_id, **data.model_dump())
    reservations[next_id] = reservation
    next_id += 1
    return reservation


@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: int) -> Reservation:
    """番号の予約を返す。なければ 404。"""
    if reservation_id not in reservations:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="予約が見つかりません")
    return reservations[reservation_id]


@app.delete("/reservations/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reservation(reservation_id: int) -> None:
    """番号の予約を取り消す。なければ 404。"""
    if reservations.pop(reservation_id, None) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="予約が見つかりません")
