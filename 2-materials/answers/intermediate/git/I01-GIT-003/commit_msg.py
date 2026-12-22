"""チームのコミットメッセージとブランチ名の決まりを確かめる。

commit-msg フックとして使う:
    python commit_msg.py .git/COMMIT_EDITMSG
"""

import re
import sys

TYPES = ("feat", "fix", "docs", "refactor", "test", "chore")
SUBJECT = re.compile(r"^(" + "|".join(TYPES) + r")(\([a-z0-9-]+\))?: \S")
BRANCH = re.compile(r"^(feature|fix|docs)/\d+-[a-z0-9-]+$")
MAX_SUBJECT = 50


def check_message(message):
    """コミットメッセージの問題を、日本語の文のリストで返す。問題がなければ空のリスト。

    1行目は「種類: 要約」または「種類(範囲): 要約」で、50文字以内。本文があるなら、2行目は空行。
    """
    # ヒント：# で始まる行は Git のコメントなので、先に取り除く
    lines = [line for line in message.splitlines() if not line.startswith("#")]
    problems = []
    if not lines or not lines[0].strip():
        return ["メッセージが空です"]
    subject = lines[0]
    if not SUBJECT.match(subject):
        problems.append(f"1行目は「種類: 要約」の形にしてください（種類：{', '.join(TYPES)}）")
    if len(subject) > MAX_SUBJECT:
        problems.append(f"1行目は{MAX_SUBJECT}文字以内にしてください（今は{len(subject)}文字）")
    if len(lines) > 1 and lines[1].strip():
        problems.append("本文を書くときは、2行目を空行にしてください")
    return problems


def check_branch(name):
    """ブランチ名が「feature/12-short-name」の形なら True を返す（種類は feature・fix・docs）。"""
    return bool(BRANCH.match(name))


def main(argv):
    """commit-msg フックの入口。問題があれば表示して 1 を返す（コミットが止まる）。"""
    with open(argv[1], encoding="utf-8") as f:
        problems = check_message(f.read())
    for p in problems:
        print(f"コミットメッセージ：{p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
