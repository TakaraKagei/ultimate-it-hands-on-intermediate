"""I01-DB-004-H1 のチェック内容。"""

import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import Session

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def modules():
    models = load("models")
    sys.modules["models"] = models
    sys.path.insert(0, str(TARGET))
    try:
        repo = load("repo")
    finally:
        sys.path.remove(str(TARGET))
    return models, repo


def engine_with(models):
    engine = create_engine("sqlite://")
    models.Base.metadata.create_all(engine)
    return engine


def alembic(db, *args):
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db}", "PYTHONDONTWRITEBYTECODE": "1"}
    r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=TARGET, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"alembic {' '.join(args)} が失敗しました：\n{r.stderr[-800:]}"
    return r


def columns(db, table):
    return {c["name"]: c for c in inspect(create_engine(f"sqlite:///{db}")).get_columns(table)}


def test_1_表をクラスで表せる():
    models = load("models")
    for cls in ["Base", "Customer", "Reservation"]:
        assert hasattr(models, cls), f"models.py に {cls} がありません"
    engine = engine_with(models)
    insp = inspect(engine)
    cols = {c["name"]: c for c in insp.get_columns("reservations")}
    assert {"id", "customer_id", "day", "party", "allergy"} <= set(cols), f"reservations の列が足りません：{sorted(cols)}"
    assert cols["allergy"]["nullable"], "allergy は、空（None）を許す列にしよう（Mapped[str | None]）"
    assert {"id", "name", "phone"} <= {c["name"] for c in insp.get_columns("customers")}, "customers の列が足りません"
    assert hasattr(models.Reservation, "customer") and hasattr(models.Customer, "reservations"), \
        "relationship で、Reservation.customer と Customer.reservations を行き来できるようにしよう"


def test_2_予約を追加できる():
    models, repo = modules()
    engine = engine_with(models)
    with Session(engine) as s:
        r1 = repo.add_reservation(s, phone="090-1111-2222", name="佐藤", day=date(2027, 2, 14), party=2)
        assert r1.id is not None, "add_reservation が返した予約に、番号（id）が付いていません。session.flush() を呼ぼう"
        repo.add_reservation(s, phone="090-1111-2222", name="佐藤", day=date(2027, 2, 15), party=3, allergy="えび")
        repo.add_reservation(s, phone="080-3333-4444", name="鈴木", day=date(2027, 2, 14), party=4)
        s.commit()
    with Session(engine) as s:
        customers = s.query(models.Customer).count()
        assert customers == 2, f"同じ電話番号のお客さまは1人のはずです。お客さまが {customers} 人になりました"
        sato = s.query(models.Customer).filter_by(phone="090-1111-2222").one()
        assert sorted(r.party for r in sato.reservations) == [2, 3], "佐藤さんの予約が2件になっていません"
        assert {r.allergy for r in sato.reservations} == {None, "えび"}, "allergy が保存されていません"


def test_3_その日の予約をまとめて読む():
    models, repo = modules()
    engine = engine_with(models)
    with Session(engine) as s:
        for i in range(10):
            repo.add_reservation(s, phone=f"090-0000-{i:04d}", name=f"お客さま{i}", day=date(2027, 2, 14), party=2)
        repo.add_reservation(s, phone="090-9999-9999", name="別の日", day=date(2027, 2, 15), party=2)
        s.commit()
    count = 0

    def counter(*_):
        nonlocal count
        count += 1

    event.listen(engine, "before_cursor_execute", counter)
    with Session(engine) as s:
        result = repo.reservations_on(s, date(2027, 2, 14))
        names = [r.customer.name for r in result]
    assert names == [f"お客さま{i}" for i in range(10)], f"2月14日の予約が、番号の順に10件返るはずです：{names}"
    assert count <= 2, f"10件の予約のお客さまの名前を出すのに、SQLを {count} 回実行しました（N+1）。selectinload を使おう"


def test_4_変更を当てて戻せる():
    db = Path(tempfile.mkdtemp()) / "migrate.db"
    alembic(db, "upgrade", "head")
    assert "allergy" in columns(db, "reservations"), "alembic upgrade head のあと、reservations に allergy の列がありません"
    assert "0002" in alembic(db, "current").stdout, "いちばん新しい変更の番号が 0002 になっていません。--rev-id 0002 で作ろう"
    alembic(db, "downgrade", "-1")
    cols = columns(db, "reservations")
    assert "allergy" not in cols and "party" in cols, "alembic downgrade -1 で、allergy の列だけが消えるはずです"


def test_5_クラスと表の定義がそろっている():
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    models = load("models")
    db = Path(tempfile.mkdtemp()) / "compare.db"
    alembic(db, "upgrade", "head")
    with create_engine(f"sqlite:///{db}").connect() as conn:
        diffs = compare_metadata(MigrationContext.configure(conn), models.Base.metadata)
    assert not diffs, f"models.py と、変更を当てたあとの表が違います：{diffs[:3]}"
