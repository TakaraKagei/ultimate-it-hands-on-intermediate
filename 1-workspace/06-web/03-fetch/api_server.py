"""予約APIと画面のファイルを配るサーバー（できあがったもの。この演習では変更しない）。

起動（06-web/03-fetch フォルダで）:
    uvicorn api_server:app --reload
ブラウザで http://localhost:8000/ を開く。
"""

from datetime import date, time
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
app = FastAPI(title="こもれび珈琲 予約API")


class ReservationIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    day: date
    start: time
    party: int = Field(ge=1, le=8)


class Reservation(ReservationIn):
    id: int


reservations: dict[int, Reservation] = {}


@app.get("/api/reservations")
def list_reservations() -> list[Reservation]:
    return [reservations[k] for k in sorted(reservations)]


@app.post("/api/reservations", status_code=status.HTTP_201_CREATED)
def create_reservation(data: ReservationIn) -> Reservation:
    for r in reservations.values():
        if (r.name, r.day, r.start) == (data.name, data.day, data.start):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="同じ予約がすでにあります")
    reservation = Reservation(id=max(reservations, default=0) + 1, **data.model_dump())
    reservations[reservation.id] = reservation
    return reservation


@app.get("/")
def index() -> FileResponse:
    return FileResponse(HERE / "static" / "index.html")


app.mount("/static", StaticFiles(directory=HERE / "static", check_dir=False), name="static")
