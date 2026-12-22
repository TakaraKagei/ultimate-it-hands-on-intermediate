"""ORMで「N+1」の問題が起きる様子を見る（読んで、動かして調べる）。

使い方（07-db/04-orm フォルダで）:
    python demo_n_plus_one.py
"""

from datetime import date

from sqlalchemy import ForeignKey, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class Reservation(Base):
    __tablename__ = "reservations"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    day: Mapped[date]
    customer: Mapped[Customer] = relationship()


engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
sql_count = 0


@event.listens_for(engine, "before_cursor_execute")
def count_sql(conn, cursor, statement, parameters, context, executemany):
    global sql_count
    sql_count += 1


with Session(engine) as session:
    for i in range(20):
        session.add(Reservation(customer=Customer(name=f"お客さま{i}"), day=date(2027, 2, 14)))
    session.commit()

for label, stmt in [
    ("そのまま", select(Reservation)),
    ("selectinload を付ける", select(Reservation).options(selectinload(Reservation.customer))),
]:
    with Session(engine) as session:
        sql_count = 0
        names = [r.customer.name for r in session.scalars(stmt)]  # r.customer を使う
        print(f"{label}：予約 {len(names)} 件の名前を出すのに、SQLを {sql_count} 回実行しました")
