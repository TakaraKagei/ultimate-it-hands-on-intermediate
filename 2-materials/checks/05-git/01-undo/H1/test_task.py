"""I01-GIT-001-H1 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import commit, git, load


def pushed_repo():
    """リモート（origin）に2つpushし、そのあと1つだけ自分でコミットしたリポジトリを返す。"""
    remote = Path(tempfile.mkdtemp())
    git(remote, "init", "-q", "--bare", "-b", "main")
    repo = Path(tempfile.mkdtemp())
    git(repo, "clone", "-q", str(remote), ".")
    git(repo, "symbolic-ref", "HEAD", "refs/heads/main")
    commit(repo, "menu.txt", "ブレンド 480\n", "メニューを追加")
    commit(repo, "menu.txt", "ブレンド 0\n", "ブレンドを0円にしてしまった")
    git(repo, "push", "-q", "-u", "origin", "main")
    commit(repo, "hours.txt", "8:00-20:00\n", "営業時間をついか")
    return repo


def test_1_pushしたかどうかを判定できる():
    m = load("undo")
    repo = pushed_repo()
    assert m.is_pushed(repo, "HEAD~1") is True, "push したコミット（HEAD~1）は True のはずです"
    assert m.is_pushed(repo, "HEAD") is False, "まだ push していないコミット（HEAD）は False のはずです"


def test_2_取り消し方を選べる():
    m = load("undo")
    repo = pushed_repo()
    assert m.choose_undo(repo, "HEAD") == "reset", "まだ push していない最新のコミットは \"reset\" のはずです"
    assert m.choose_undo(repo, "HEAD~1") == "revert", "push したコミットは \"revert\" のはずです（みんなの履歴を書きかえない）"
    git(repo, "push", "-q")
    assert m.choose_undo(repo, "HEAD") == "revert", "push したあとの最新のコミットは \"revert\" のはずです"


def test_3_pushしたコミットはrevertで取り消す():
    m = load("undo")
    repo = pushed_repo()
    before = int(git(repo, "rev-list", "--count", "HEAD"))
    assert m.undo(repo, "HEAD~1") == "revert"
    assert (repo / "menu.txt").read_text(encoding="utf-8") == "ブレンド 480\n", "revert で、ブレンドの価格が480円に戻るはずです"
    assert int(git(repo, "rev-list", "--count", "HEAD")) == before + 1, "revert は、取り消しのコミットを1つ足すはずです（履歴は消さない）"
    assert (repo / "hours.txt").exists(), "あとのコミット（営業時間）は残るはずです"


def test_4_まだpushしていない最新のコミットはresetで戻す():
    m = load("undo")
    repo = pushed_repo()
    assert m.undo(repo, "HEAD") == "reset"
    assert git(repo, "log", "-1", "--format=%s") == "ブレンドを0円にしてしまった", "reset のあと、最新のコミットは1つ前になるはずです"
    assert git(repo, "diff", "--cached", "--name-only") == "hours.txt", "--soft で、取り消したコミットの変更はステージに残るはずです"
