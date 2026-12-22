"""04章の動作確認で使う共通部品。"""

import importlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET = Path(os.environ.get("UITHO_TARGET", "."))


def load(name: str, folder: Path | None = None):
    """学習者のフォルダから、モジュール name（例："money"、"cafe.menu"）を新しく読み込む。"""
    folder = folder or TARGET
    for key in [k for k in sys.modules if k == name.split(".")[0] or k.startswith(name.split(".")[0] + ".")]:
        del sys.modules[key]
    sys.path.insert(0, str(folder))
    try:
        return importlib.import_module(name)
    except SyntaxError as e:
        raise AssertionError(f"{e.filename} の {e.lineno}行目に、書き方の誤りがあります") from None
    finally:
        sys.path.remove(str(folder))


def run_learner_tests(test_file: Path, module_name: str, module_source: str) -> subprocess.CompletedProcess:
    """学習者のテストを、module_source の中身の module_name.py と一緒に、別のフォルダで実行する。"""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(test_file, Path(tmp) / test_file.name)
        (Path(tmp) / f"{module_name}.py").write_text(module_source, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test_file.name],
            capture_output=True, text=True, timeout=60, cwd=tmp,
        )


GIT_ENV = {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
           "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com"}
os.environ.update(GIT_ENV)   # 学習者のプログラムが git commit・revert しても動くように


def git(repo, *args):
    """テスト用：repo で git を実行し、出力を返す。"""
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def commit(repo, name, text, message):
    """ファイル name に text を書いてコミットする。"""
    (Path(repo) / name).parent.mkdir(parents=True, exist_ok=True)
    (Path(repo) / name).write_text(text, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", message)


def new_repo():
    """空のリポジトリを作って、その場所を返す。"""
    repo = Path(tempfile.mkdtemp())
    git(repo, "init", "-q", "-b", "main")
    return repo
