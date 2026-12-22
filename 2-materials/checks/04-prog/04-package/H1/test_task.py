"""I01-PROG-004-H1 のチェック内容。"""

import os
import subprocess
import sys
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def run(*args):
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=TARGET, timeout=60)


def test_1_パッケージの形になっている():
    missing = [p for p in ["cafe/__init__.py", "cafe/menu.py", "cafe/orders.py", "cafe/report.py", "main.py"] if not (TARGET / p).exists()]
    assert not missing, f"次のファイルがありません：{missing}"
    load("cafe")


def test_2_役割ごとにモジュールに分かれている():
    report = load("cafe.report")
    assert hasattr(report, "format_report"), "cafe.report に format_report を置こう"
    orders = load("cafe.orders")          # 読み込むと、orders が import した cafe.menu も読み込まれる
    menu = sys.modules.get("cafe.menu") or load("cafe.menu")
    assert menu.price_of("ブレンド") == 480, "cafe.menu に price_of があり、ブレンドは480円のはずです"
    assert hasattr(orders, "read_orders") and hasattr(orders, "totals_by_table"), "cafe.orders に read_orders と totals_by_table を置こう"
    assert "MENU" not in vars(orders) or orders.MENU is menu.MENU, "cafe.orders にメニューを書き写さず、cafe.menu から読み込もう"
    assert "price_of" in vars(orders) and orders.price_of is menu.price_of, \
        "cafe.orders は、price_of を自分で書かずに cafe.menu から import しよう（同じ処理を2か所に書かない）"


def test_3_元のプログラムと同じ結果になる():
    expected = run("original/cafe_app.py")
    got = run("main.py")
    assert got.returncode == 0, "python main.py がエラーで止まりました：\n" + got.stderr[-500:]
    assert got.stdout == expected.stdout, f"python main.py の結果が、元のプログラムと違います。\n期待：\n{expected.stdout}\n実際：\n{got.stdout}"


def test_4_別のフォルダから実行しても動く():
    result = subprocess.run([sys.executable, str(TARGET / "main.py")], capture_output=True, text=True, cwd=TARGET.parent, timeout=60)
    assert result.returncode == 0, "別のフォルダから python …/main.py を実行するとエラーになります。データの場所を __file__ から決めているか確かめよう：\n" + result.stderr[-400:]
