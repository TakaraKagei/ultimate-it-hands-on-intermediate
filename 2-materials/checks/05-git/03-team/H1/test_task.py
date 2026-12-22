"""I01-GIT-003-H1 のチェック内容。"""

import fnmatch
import os
import stat
import subprocess
import sys
from pathlib import Path

from helpers import commit, git, load, new_repo

TARGET = Path(os.environ["UITHO_TARGET"])


def test_1_コミットメッセージの決まりを確かめる():
    m = load("commit_msg")
    assert m.check_message("feat: クーポンを追加") == [], "「feat: クーポンを追加」は問題なしのはずです"
    assert m.check_message("fix(menu): 価格の誤りを直す\n\n理由を書く\n") == [], "範囲（menu）と本文がある形も問題なしのはずです"
    assert m.check_message("# コメント\nchore: 依存を更新\n") == [], "# で始まる行は無視するはずです"
    assert m.check_message("クーポンを追加"), "種類がないメッセージは、問題ありのはずです"
    assert m.check_message("update: 直した"), "決まっていない種類（update）は、問題ありのはずです"
    assert m.check_message("feat: " + "あ" * 50), "1行目が50文字を超えたら、問題ありのはずです"
    assert m.check_message("feat: 追加\n本文がすぐ続く"), "2行目が空行でなければ、問題ありのはずです"
    assert m.check_message(""), "空のメッセージは、問題ありのはずです"


def test_2_ブランチ名の決まりを確かめる():
    m = load("commit_msg")
    for name in ["feature/12-coupon", "fix/7-price-bug", "docs/30-readme"]:
        assert m.check_branch(name) is True, f"{name} は決まりどおりのはずです"
    for name in ["coupon", "feature/coupon", "feature/12_Coupon", "hotfix/1-x"]:
        assert m.check_branch(name) is False, f"{name} は決まりどおりではないはずです"


def test_3_フックとしてコミットを止められる():
    repo = new_repo()
    commit(repo, "README.md", "x\n", "chore: 最初のコミット")
    hook = repo / ".git" / "hooks" / "commit-msg"
    hook.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{TARGET / "commit_msg.py"}" "$1"\n', encoding="utf-8")
    hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    git(repo, "add", "a.txt")
    bad = subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "いろいろ直した"], capture_output=True, text=True)
    assert bad.returncode != 0, "決まりに合わないメッセージでも、コミットできてしまいます。main が問題のときに 1 を返しているか確かめよう"
    good = subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "feat: a を追加"], capture_output=True, text=True)
    assert good.returncode == 0, "決まりどおりのメッセージなのに、コミットが止まります：" + good.stdout + good.stderr


def owners(path):
    """CODEOWNERS を読み、path のレビュー担当を返す（GitHub と同じく、最後に当てはまった行が優先）。"""
    result = []
    for line in (TARGET / "CODEOWNERS").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pattern, *who = line.split()
        if pattern.endswith("/"):
            hit = ("/" + path).startswith(pattern if pattern.startswith("/") else "/" + pattern) or f"/{pattern}" in "/" + path
        elif pattern.startswith("/"):
            hit = "/" + path == pattern
        else:
            hit = fnmatch.fnmatch(Path(path).name, pattern) or fnmatch.fnmatch(path, pattern)
        if hit:
            result = who
    return sorted(result)


def test_4_CODEOWNERSで担当が決まる():
    cases = {
        "README.md": ["@komorebi-dev/leads"],
        "cafe/orders.py": ["@komorebi-dev/backend"],
        "docs/guide.md": ["@komorebi-dev/pm"],
        "cafe/menu.py": ["@komorebi-dev/backend", "@komorebi-dev/pm"],
    }
    for path, expected in cases.items():
        got = owners(path)
        assert got == expected, f"{path} の担当は {expected} のはずですが、{got} になります。下にある行ほど優先されることに気をつけよう"
