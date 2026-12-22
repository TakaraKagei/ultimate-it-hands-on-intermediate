"""I01-AIDEV-002-H1 のチェック内容。Claude Code は起動せず、ファイルの中身だけを確かめる。"""

import json
import re
from pathlib import PurePosixPath

import yaml

from helpers import TARGET

PROJECT = TARGET / "project"
RULE = re.compile(r"^(Bash|Read|Edit|Write|WebFetch|WebSearch|Glob|Grep)(\(.+\))?$")


def read(rel):
    path = PROJECT / rel
    assert path.exists(), f"15-aidev/02-team-settings/project/{rel} を作ろう"
    return path.read_text(encoding="utf-8")


def rule_paths(rel):
    """ルールのファイルの front matter から paths を取り出す。"""
    text = read(rel)
    assert text.startswith("---\n"), f"{rel} の1行目を --- にして、front matter を書こう"
    end = text.find("\n---", 4)
    assert end != -1, f"{rel} の front matter を、--- で閉じよう"
    try:
        meta = yaml.safe_load(text[4:end]) or {}
    except yaml.YAMLError as e:
        raise AssertionError(f"{rel} の front matter が YAML として読めません：{e}") from None
    paths = meta.get("paths")
    assert paths, f"{rel} の front matter に paths を書こう"
    paths = [p.strip() for p in paths.split(",")] if isinstance(paths, str) else paths
    body = text[end + 4:].strip()
    assert body, f"{rel} に、ルールの本文を書こう"
    return paths, body


def matches(paths, file):
    return any(PurePosixPath(file).full_match(p) for p in paths)


def test_1_CLAUDEのメモを短くした():
    text = read("CLAUDE.md")
    assert "practice-not-real" not in text and "COFFEE_PAY_KEY=" not in text, "CLAUDE.md に、キーの値が残っています。キーは .env に書き、CLAUDE.md には書かない"
    lines = len(text.splitlines())
    assert lines <= 40, f"CLAUDE.md が {lines} 行あります。毎回必要なことだけにして、40行以内にしよう"
    assert "python -m pytest" in text, "テストの実行のしかた（python -m pytest）を書こう。Claude が自分で確かめるのに使う"
    assert "src/web/app.js" not in text, "ファイルの一覧は、Claude が自分で調べれば分かるので、書かなくてよい"


def test_2_金額のルールをAPIのコードだけに効かせる():
    paths, body = rule_paths(".claude/rules/api.md")
    assert matches(paths, "src/api/menu.py") and matches(paths, "src/api/payment/card.py"), "src/api/ の下の .py に当てはまる paths にしよう（例：src/api/**/*.py）"
    assert not any(matches(paths, f) for f in ("src/web/app.js", "src/web/server.py", "tests/test_menu.py")), "src/api/ 以外のファイルには、当てはまらないようにしよう"
    assert "円" in body and "float" in body, "CLAUDE.md にあった「金額の計算」のルールを、ここに移そう"
    assert "float" not in read("CLAUDE.md"), "金額のルールは、CLAUDE.md から rules/api.md に移そう（両方に書かない）"


def test_3_テストのルールをテストだけに効かせる():
    paths, body = rule_paths(".claude/rules/tests.md")
    assert matches(paths, "tests/test_menu.py") and matches(paths, "tests/api/test_tax.py")
    assert not matches(paths, "src/api/menu.py")
    assert "期待値" in body, "「テストの期待値を勝手に変えない」というルールを書こう"


def test_4_権限をチームで共有する():
    try:
        settings = json.loads(read(".claude/settings.json"))
    except json.JSONDecodeError as e:
        raise AssertionError(f".claude/settings.json が JSON として読めません（{e.lineno}行目）。最後のカンマやコメントがないか確かめよう") from None
    perms = settings.get("permissions", {})
    for kind in ("allow", "ask", "deny"):
        for rule in perms.get(kind, []):
            assert RULE.match(rule), f"{kind} の「{rule}」は、権限のルールの形（例：Bash(python -m pytest *)）になっていません"
    allow, ask, deny = perms.get("allow", []), perms.get("ask", []), perms.get("deny", [])
    assert any(r.startswith("Bash(") and "pytest" in r for r in allow), "テストの実行（python -m pytest）を、allow に入れよう"
    assert not any(r in ("Bash", "Bash(*)", "Edit", "Read") for r in allow), "allow に、何でも許すルールを入れない"
    assert "Read(./.env)" in deny, ".env を読むこと（Read(./.env)）を、deny に入れよう"
    assert any(r.startswith("Edit(") and "tests" in r for r in ask), "テストのファイルを編集するとき（Edit(./tests/**)）は、毎回確かめる ask にしよう"
    assert not any("tests" in r for r in allow), "テストの編集を、allow で許さない"


def test_5_自分だけの設定はGitに入れない():
    lines = {line.strip() for line in read(".gitignore").splitlines()}
    for name in (".env", ".claude/settings.local.json", "CLAUDE.local.md"):
        assert name in lines, f".gitignore に {name} を入れよう"
    assert not lines & {".claude", ".claude/", ".claude/*", ".claude/settings.json"}, ".claude/settings.json と rules はチームで共有するので、Git から外さない"
