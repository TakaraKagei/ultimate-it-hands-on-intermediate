"""I01-GIT-002-H1 のチェック内容。"""

from helpers import commit, git, load, new_repo


def repo_with_feature():
    """main から feature を作り、feature に2つ、main に1つコミットしたリポジトリ。"""
    repo = new_repo()
    commit(repo, "README.md", "こもれび珈琲\n", "最初のコミット")
    git(repo, "switch", "-q", "-c", "feature/12-coupon")
    commit(repo, "coupon.py", "x = 1\n", "feat: クーポンを追加")
    commit(repo, "test_coupon.py", "y = 1\n", "test: クーポンのテスト")
    git(repo, "switch", "-q", "main")
    commit(repo, "menu.txt", "ブレンド\n", "docs: メニュー")
    return repo


def test_1_進みと遅れを数える():
    m = load("branch_status")
    repo = repo_with_feature()
    got = m.ahead_behind(repo, "feature/12-coupon", "main")
    assert got == (2, 1), f"feature は main より2つ進み、1つ遅れているので (2, 1) のはずですが、{got!r} でした"


def test_2_変更したファイルの一覧():
    m = load("branch_status")
    got = m.changed_files(repo_with_feature(), "feature/12-coupon", "main")
    assert got == ["coupon.py", "test_coupon.py"], f"feature で変更したのは coupon.py と test_coupon.py のはずですが、{got!r} でした。main の変更（menu.txt）は入れない"


def test_3_rebaseするとPRを出せる状態になる():
    m = load("branch_status")
    repo = repo_with_feature()
    assert m.ready_for_pr(repo, "feature/12-coupon", "main") is False, "main より遅れているあいだは False のはずです"
    git(repo, "switch", "-q", "feature/12-coupon")
    git(repo, "rebase", "-q", "main")
    assert m.ahead_behind(repo, "feature/12-coupon", "main") == (2, 0), "rebase のあとは (2, 0) のはずです"
    assert m.ready_for_pr(repo, "feature/12-coupon", "main") is True, "rebase のあとは True のはずです"


def test_4_マージコミットを見つける():
    m = load("branch_status")
    repo = repo_with_feature()
    git(repo, "switch", "-q", "feature/12-coupon")
    git(repo, "merge", "-q", "--no-edit", "main")
    assert m.has_merge_commits(repo, "feature/12-coupon", "main") is True, "main を merge したので、マージコミットがあるはずです"
    assert m.ready_for_pr(repo, "feature/12-coupon", "main") is False, "マージコミットがあるときは False のはずです（この演習の決まり）"
