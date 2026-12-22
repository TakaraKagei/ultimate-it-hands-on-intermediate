"""予約のデータベースのバックアップを取り、確かめ、古いものを消し、戻す。"""

import re
import sqlite3
from datetime import datetime
from pathlib import Path

NAME = re.compile(r"^cafe-\d{8}-\d{4}\.db$")


def backup_name(now: datetime) -> str:
    """バックアップのファイル名を返す。例：2027年2月14日3時0分 → cafe-20270214-0300.db"""
    return f"cafe-{now:%Y%m%d-%H%M}.db"


def make_backup(db_path: Path, backup_dir: Path, now: datetime) -> Path:
    """db_path のバックアップを backup_dir に作り、そのパスを返す。

    ファイルのコピーではなく、SQLite のバックアップの機能を使う（動いているデータベースでも安全）。
    """
    backup_dir.mkdir(parents=True, exist_ok=True)
    dest_path = backup_dir / backup_name(now)
    src = sqlite3.connect(db_path)
    dest = sqlite3.connect(dest_path)
    try:
        src.backup(dest)
    finally:
        dest.close()
        src.close()
    return dest_path


def verify(path: Path) -> bool:
    """バックアップが、データベースとして読めて壊れていないなら True。"""
    # ヒント：ないファイルに sqlite3.connect すると、空のデータベースが作られてしまう
    if not path.is_file():
        return False
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            ok = con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            con.execute("SELECT COUNT(*) FROM reservations").fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        return False
    return ok


def rotate(backup_dir: Path, keep: int = 7) -> list[Path]:
    """新しい keep 個のバックアップを残して、古いものを消す。消したファイルのリストを返す。

    バックアップの名前の形（cafe-YYYYMMDD-HHMM.db）でないファイルには触らない。
    """
    backups = sorted(p for p in backup_dir.iterdir() if NAME.match(p.name))
    old = backups[:-keep] if keep > 0 else backups
    for p in old:
        p.unlink()
    return old


def restore(backup_path: Path, db_path: Path) -> None:
    """バックアップから db_path に戻す。壊れたバックアップなら ValueError にして、何も変えない。"""
    if not verify(backup_path):
        raise ValueError(f"{backup_path} は壊れているか、読めません。戻すのをやめました")
    src = sqlite3.connect(backup_path)
    dest = sqlite3.connect(db_path)
    try:
        src.backup(dest)
    finally:
        dest.close()
        src.close()
