"""08章の動作確認で使う共通部品。

Dockerがなくても確かめられるように、シェルスクリプトや設定ファイルの書き方を読み取って確認する。
（実際に動くかは、レッスンの手順どおりに Docker で動かして確かめる）
"""

import os
import shlex
from pathlib import Path

TARGET = Path(os.environ.get("UITHO_TARGET", "."))
SEPARATORS = {"&&", "||", ";", "|"}


def read(name: str) -> str:
    path = TARGET / name
    assert path.exists(), f"{name} がありません"
    text = path.read_text(encoding="utf-8")
    assert "____" not in text, f"{name} に ____ が残っています"
    return text


def commands(name: str) -> list[list[str]]:
    """シェルスクリプトの中のコマンドを、単語のリストにして返す。

    コメントを除き、行末の \\ でつながった行を1行にし、&& || ; | で区切る。
    """
    lines, current = [], ""
    for raw in read(name).splitlines():
        line = raw.strip()
        if not current and (not line or line.startswith("#")):
            continue
        if line.endswith("\\"):
            current += line[:-1] + " "
            continue
        lines.append(current + line)
        current = ""
    result = []
    for line in lines:
        try:
            words = shlex.split(line, comments=True)
        except ValueError as e:
            raise AssertionError(f"{name} の次の行を読み取れません（{e}）：{line}") from None
        cmd = []
        for w in words:
            if w in SEPARATORS:
                if cmd:
                    result.append(cmd)
                cmd = []
            else:
                cmd.append(w.rstrip(";"))
        if cmd:
            result.append(cmd)
    return result


def docker(cmds, *sub):
    """docker のあとが sub で始まるコマンドだけを返す。"""
    n = len(sub)
    return [c for c in cmds if c[:1] == ["docker"] and c[1 : 1 + n] == list(sub)]


def option_values(cmd, *names):
    """コマンドの中の、オプション names の値のリストを返す（-v x と --volume=x の両方に対応）。"""
    values = []
    for i, w in enumerate(cmd):
        for n in names:
            if w == n and i + 1 < len(cmd):
                values.append(cmd[i + 1])
            elif w.startswith(n + "=") and n.startswith("--"):
                values.append(w.split("=", 1)[1])
    return values
