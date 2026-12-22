"""I01-OS-001-H1 のチェック内容（report.sh を bash で動かして、表示を確かめる）。"""

import shutil
import subprocess
import tempfile
from pathlib import Path

from helpers import TARGET

SCRIPT = TARGET / "report.sh"
LOGS = TARGET / "logs"
SECTIONS = ["--- ステータス別の件数 ---", "--- 500エラーが多いパス（上位3件） ---", "--- ERRORが多いメッセージ（上位3件） ---"]


def run(*args, cwd=None):
    assert SCRIPT.exists(), f"{SCRIPT} がありません"
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, cwd=cwd, timeout=30)


def parse(stdout):
    """表示を {"files": 数, セクション名: {キー: 件数}} にする（uniq -c の空白の違いは気にしない）。"""
    lines = stdout.splitlines()
    files = [ln for ln in lines if ln.startswith(".log のファイル：")]
    assert files, f"「.log のファイル：N個」の行がありません：\n{stdout}"
    result = {"files": int(files[0].removeprefix(".log のファイル：").removesuffix("個"))}
    current = None
    for ln in lines:
        if ln in SECTIONS:
            current = ln
            result[current] = {}
        elif current and ln.strip():
            count, _, key = ln.strip().partition(" ")
            assert count.isdigit(), f"「件数 中身」の形になっていません：{ln!r}"
            assert key not in result[current], f"{key} が2回出ています（sort してから uniq -c しよう）"
            result[current][key] = int(count)
    for s in SECTIONS:
        assert s in result, f"「{s}」の見出しがありません"
    return result


def check_order(section):
    counts = list(section.values())
    assert counts == sorted(counts, reverse=True), f"多い順に並べよう：{section}"


def test_1_使い方とエラー():
    with tempfile.TemporaryDirectory() as tmp:
        for args in ((), ("logs", "2027-03-12", "extra"), ("no_such_folder",)):
            r = run(*args, cwd=tmp)
            assert r.returncode == 2, f"引数が {list(args)} のときは、終了コード2で終わろう（いまは {r.returncode}）"
            assert r.stdout == "" and r.stderr.strip(), "エラーのメッセージは、標準エラー（>&2）に出そう"
        assert "使い方" in run(cwd=tmp).stderr, "引数がないときは「使い方」を表示しよう"


def test_2_全部のログをまとめる():
    r = run(str(LOGS))
    assert r.returncode == 0, r.stderr
    got = parse(r.stdout)
    assert got["files"] == 8, ".log で終わるファイルだけを、下のフォルダまで探そう（.log.bak や README.txt は数えない）"
    assert got[SECTIONS[0]] == {"200": 990, "201": 50, "500": 26, "404": 16}
    assert got[SECTIONS[1]] == {"/api/orders": 18, "/api/menu": 8}
    assert got[SECTIONS[2]] == {"order failed: payment timeout": 18, "menu cache unavailable": 8}, "order= や key= から後ろを消してから数えよう"
    for s in SECTIONS:
        check_order(got[s])


def test_3_日付で絞る():
    got = parse(run(str(LOGS), "2027-03-12").stdout)
    assert got["files"] == 2
    assert got[SECTIONS[0]] == {"200": 319, "500": 17, "201": 16, "404": 8}
    assert got[SECTIONS[1]] == {"/api/orders": 17}
    assert got[SECTIONS[2]] == {"order failed: payment timeout": 17}


def test_4_見つからなくても最後まで動く():
    for day in ("2027-03-10", "2027-01-01"):
        r = run(str(LOGS), day)
        assert r.returncode == 0, f"日付 {day}：ERROR が1件もないとき、grep は終了コード1を返す。pipefail で止まらないようにしよう"
        got = parse(r.stdout)
        assert got[SECTIONS[2]] == {}
    assert parse(run(str(LOGS), "2027-03-10").stdout)[SECTIONS[0]] == {"200": 339, "201": 16, "404": 5}


def test_5_スペースの入ったフォルダ():
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "my logs"
        shutil.copytree(LOGS, target)
        r = run(str(target), cwd=tmp)
        assert r.returncode == 0 and "binary operator" not in r.stderr, f"変数は \"$dir\" のように \" で囲もう：{r.stderr}"
        got = parse(r.stdout)
        assert got["files"] == 8 and got[SECTIONS[1]] == {"/api/orders": 18, "/api/menu": 8}, "スペースの入ったフォルダでも動くように、変数を \" で囲もう"


def test_6_安全の設定():
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.startswith("#!/usr/bin/env bash") or text.startswith("#!/bin/bash"), "1行目に #!/usr/bin/env bash を書こう"
    assert "set -euo pipefail" in text, "set -euo pipefail を書こう"
    if shutil.which("shellcheck"):
        r = subprocess.run(["shellcheck", str(SCRIPT)], capture_output=True, text=True)
        assert r.returncode == 0, f"shellcheck の指摘があります：\n{r.stdout}"
