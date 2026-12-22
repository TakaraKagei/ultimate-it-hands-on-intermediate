"""ブランチが、PRを出せる状態かを調べる。"""

import subprocess


def git(repo, *args):
    """repo で git コマンドを実行し、出力の文字列を返す。"""
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def ahead_behind(repo, branch, base):
    """branch が base より何コミット進んでいて、何コミット遅れているかを (ahead, behind) で返す。"""
    # ヒント：git rev-list --left-right --count base...branch は「遅れ 進み」の2つの数を表示する
    behind, ahead = git(repo, "rev-list", "--left-right", "--count", f"{base}...{branch}").split()
    return int(ahead), int(behind)


def has_merge_commits(repo, branch, base):
    """base から branch までのあいだに、マージコミットがあれば True を返す。"""
    # ヒント：git rev-list --merges base..branch は、マージコミットだけを表示する
    return git(repo, "rev-list", "--merges", f"{base}..{branch}") != ""


def changed_files(repo, branch, base):
    """branch で変更したファイルの名前を、並べたリストで返す。"""
    # ヒント：git diff --name-only base...branch（点3つ）は、分かれたところからの変更だけを表示する
    output = git(repo, "diff", "--name-only", f"{base}...{branch}")
    return sorted(output.splitlines()) if output else []


def ready_for_pr(repo, branch, base):
    """PRを出せる状態なら True。base より進んでいて、遅れがなく、マージコミットがないこと。"""
    ahead, behind = ahead_behind(repo, branch, base)
    return ahead > 0 and behind == 0 and not has_merge_commits(repo, branch, base)
