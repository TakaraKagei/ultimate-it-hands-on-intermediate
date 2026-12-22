"""予約のデータを出し入れする関数（画面やAPIからは、これを呼ぶ）。"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Customer, Reservation


def add_reservation(session: Session, *, phone: str, name: str, day: date, party: int,
                    allergy: str | None = None) -> Reservation:
    """予約を追加する。電話番号のお客さまがいなければ、お客さまも追加する。"""
    customer = session.scalar(select(Customer).where(Customer.phone == phone))
    if customer is None:
        customer = Customer(name=name, phone=phone)
        session.add(customer)
    reservation = Reservation(customer=customer, day=day, party=party, allergy=allergy)
    session.add(reservation)
    session.flush()  # 番号（id）を付けるために、データベースに送る（確定はまだ）
    return reservation


def reservations_on(session: Session, day: date) -> list[Reservation]:
    """その日の予約を、番号の順に返す。お客さまの情報も、まとめて読み込んでおく。"""
    # ヒント：selectinload を付けないと、r.customer を使うたびにSQLが1回ずつ走る（N+1）
    stmt = (
        select(Reservation)
        .where(Reservation.day == day)
        .order_by(Reservation.id)
        .options(selectinload(Reservation.customer))
    )
    return list(session.scalars(stmt))
