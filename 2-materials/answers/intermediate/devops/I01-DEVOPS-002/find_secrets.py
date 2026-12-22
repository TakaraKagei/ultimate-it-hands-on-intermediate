"""コードや設定ファイルに書かれてしまった秘密を探す。

使い方:
    python find_secrets.py project
"""

import re
import sys
from pathlib import Path

PATTERNS = [
    ("決済の鍵", re.compile(r"kpay_(live|test)_[A-Za-z0-9]{20,}")),
    ("URLの中のパスワード", re.compile(r"://[^/\s:@]+:([^/\s@]+)@")),
    ("パスワードや鍵の値", re.compile(
        r"(?i)(password|passwd|secret|api_key|token)[\"']?\s*[:=]\s*[\"']?([^\s\"'#]+)")),
]
PLACEHOLDERS = {"change-me", "changeme", "xxx", "dummy", "example"}
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}


def looks_like_placeholder(value: str) -> bool:
    """値が、本物の秘密ではなさそう（環境変数の参照・空・見本の値）なら True。"""
    v = value.strip("\"'")
    return (not v or v.startswith("${") or v.startswith("os.environ") or v.startswith("os.getenv")
            or v.lower() in PLACEHOLDERS)


def scan_text(text: str) -> list[tuple[int, str]]:
    """文字列の中の秘密らしいものを、(行番号, 種類) のリストで返す。1行に1つまで。"""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in PATTERNS:
            m = pattern.search(line)
            if not m:
                continue
            value = m.group(m.lastindex) if m.lastindex else m.group(0)
            if kind != "決済の鍵" and looks_like_placeholder(value):
                continue
            found.append((number, kind))
            break
    return found


def scan_dir(folder: Path) -> list[tuple[str, int, str]]:
    """フォルダの中のテキストファイルを調べ、(相対パス, 行番号, 種類) のリストを、パスの順に返す。"""
    results = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or any(part in SKIP_DIRS for part in path.relative_to(folder).parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # 画像などのテキストでないファイルは飛ばす
        rel = path.relative_to(folder).as_posix()
        results += [(rel, n, kind) for n, kind in scan_text(text)]
    return results


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    results = scan_dir(folder)
    for rel, n, kind in results:
        print(f"{rel}:{n}  {kind}")
    print(f"見つかった数：{len(results)}")
    sys.exit(1 if results else 0)
