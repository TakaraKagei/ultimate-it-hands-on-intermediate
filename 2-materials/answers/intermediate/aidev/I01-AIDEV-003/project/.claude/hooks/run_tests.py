"""PostToolUse の Hook：.py のファイルを編集したら、テストを実行する。

CLAUDE_PROJECT_DIR（プロジェクトのフォルダ）でテストを実行し、失敗したら、結果の最後の部分を標準エラーに書いて、終了コード 2 で終わる。
PostToolUse では編集はもう済んでいるので止まらないが、Claude が結果を読んで直せる。
"""

import json
import os
import subprocess
import sys


def main():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    file_path = (data.get("tool_input") or {}).get("file_path", "")
    if not file_path.endswith(".py"):
        return 0
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd", "."), capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        print("テストが失敗しました。直してください：\n" + result.stdout[-1500:], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
