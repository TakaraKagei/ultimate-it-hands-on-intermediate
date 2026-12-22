"""お客さまと予約の表を作る

Revision ID: 0001
Revises:
Create Date: 2027-02-01 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False, unique=True),
    )
    op.create_table(
        "reservations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("party", sa.Integer(), nullable=False),
        sa.CheckConstraint("party BETWEEN 1 AND 8", name="ck_reservations_party"),
    )


def downgrade() -> None:
    op.drop_table("reservations")
    op.drop_table("customers")
