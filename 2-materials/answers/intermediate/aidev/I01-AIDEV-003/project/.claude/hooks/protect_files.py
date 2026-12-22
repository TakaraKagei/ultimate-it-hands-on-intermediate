"""PreToolUse の Hook：守りたいファイルの編集を止める。

- .env と .env. で始まるファイルは、編集も作成もさせない
- tests/ の下で、すでにあるテストのファイルは書きかえさせない（新しいテストのファイルは作ってよい）
止めるときは、理由を標準エラーに書いて、終了コード 2 で終わる。
"""

import json
import os
import sys
from pathlib import Path


def reason_to_block(data):
    if data.get("tool_name") not in ("Edit", "Write"):
        return None
    file_path = (data.get("tool_input") or {}).get("file_path", "")
    if not file_path:
        return None
    path = Path(file_path)
    if not path.is_absolute():
        path = Path(data.get("cwd", ".")) / path  # 相対パスなら、いまのフォルダから
    if path.name == ".env" or path.name.startswith(".env."):
        return f"{path.name} は秘密の値のファイルなので、編集できません。"
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd", "."))
    try:
        rel = path.resolve().relative_to(project.resolve())
    except ValueError:
        return None
    if rel.parts[:1] == ("tests",) and path.exists():
        return f"{rel.as_posix()} はすでにあるテストなので、書きかえられません。変える必要があるなら、理由を説明して人に確認してください。"
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("Hook の入力を読めませんでした。", file=sys.stderr)
        return 2
    reason = reason_to_block(data)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
