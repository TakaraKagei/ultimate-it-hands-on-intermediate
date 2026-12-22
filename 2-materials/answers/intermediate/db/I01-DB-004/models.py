"""お客さまと予約の表を、Pythonのクラスで表す（SQLAlchemy）。"""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str] = mapped_column(String(20), unique=True)

    reservations: Mapped[list["Reservation"]] = relationship(back_populates="customer")


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (CheckConstraint("party BETWEEN 1 AND 8", name="ck_reservations_party"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    day: Mapped[date]
    party: Mapped[int]
    allergy: Mapped[str | None] = mapped_column(String(100))  # Issue #55 で追加

    customer: Mapped[Customer] = relationship(back_populates="reservations")
