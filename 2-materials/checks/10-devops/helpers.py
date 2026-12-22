"""10章の動作確認で使う共通部品。"""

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


def workflow(rel: str) -> dict:
    """GitHub Actions のワークフローを読んで辞書で返す。"""
    import yaml

    path = TARGET / rel
    assert path.exists(), f"{rel} がありません"
    text = path.read_text(encoding="utf-8")
    assert "____" not in text, f"{rel} に ____ が残っています"
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise AssertionError(f"{rel} の書き方に誤りがあります（字下げを確かめよう）：{e}") from None
    assert isinstance(data, dict), f"{rel} が空か、形が違います"
    if True in data and "on" not in data:  # YAML 1.1 では on: が True と読まれる
        data["on"] = data.pop(True)
    return data


def steps_of(job: dict) -> list[dict]:
    return [s for s in job.get("steps") or [] if isinstance(s, dict)]


def uses(job: dict, name: str) -> list[dict]:
    """job の中で、name（例："actions/checkout"）を使っているステップを返す。"""
    return [s for s in steps_of(job) if str(s.get("uses", "")).split("@")[0] == name]


def runs(job: dict) -> str:
    return "\n".join(str(s.get("run", "")) for s in steps_of(job))
