"""間違えたコミットを、安全なやり方で取り消す。"""

import subprocess


def git(repo, *args):
    """repo で git コマンドを実行し、出力の文字列を返す。失敗したら CalledProcessError を起こす。"""
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def is_pushed(repo, commit):
    """commit が、リモートのどれかのブランチに含まれていれば True を返す。"""
    # ヒント：git branch -r --contains <commit> は、そのコミットを含むリモートのブランチを表示する
    return git(repo, "branch", "-r", "--contains", commit) != ""


def is_head(repo, commit):
    """commit が、今いるブランチの最新のコミット（HEAD）なら True を返す。"""
    # ヒント：git rev-parse で、どちらもコミットの番号（ハッシュ）にしてから比べる
    return git(repo, "rev-parse", commit) == git(repo, "rev-parse", "HEAD")


def choose_undo(repo, commit):
    """取り消し方を "reset" か "revert" で返す。

    まだ push していない最新のコミットなら "reset"、それ以外（push 済み・途中のコミット）は "revert"。
    """
    if not is_pushed(repo, commit) and is_head(repo, commit):
        return "reset"
    return "revert"


def undo(repo, commit):
    """choose_undo で選んだ方法で commit を取り消し、選んだ方法を返す。

    reset は git reset --soft HEAD~1（変更はステージに残す）。revert は git revert --no-edit <commit>。
    """
    way = choose_undo(repo, commit)
    if way == "reset":
        git(repo, "reset", "--soft", "HEAD~1")
    else:
        git(repo, "revert", "--no-edit", commit)
    return way
