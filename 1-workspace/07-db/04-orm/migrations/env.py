"""Alembic が変更を当てるときに実行するファイル（この演習では変更しない）。"""

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)  # alembic.ini の設定で、進み具合を表示する
if os.environ.get("DATABASE_URL"):
    config.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])

try:
    # models.py の表の定義と、データベースを比べられるようにする（--autogenerate で使う）
    from models import Base

    target_metadata = Base.metadata
except ImportError:
    target_metadata = None


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,  # SQLite でも列の変更ができるようにする
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
