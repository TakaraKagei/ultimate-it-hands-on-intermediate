"""I01-AIDEV-003-H1 のチェック内容。Claude Code は起動せず、Hook のスクリプトに Claude Code と同じ形の入力を渡して確かめる。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from helpers import TARGET

PROJECT = TARGET / "project"


def need(rel):
    path = PROJECT / rel
    assert path.exists(), f"15-aidev/03-hooks/project/{rel} を作ろう"
    return path


def copy_project():
    tmp = Path(tempfile.mkdtemp())
    shutil.copytree(PROJECT, tmp / "project", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return tmp / "project"


def run_hook(script, project, event, tool, tool_input):
    data = {"session_id": "check", "cwd": str(project), "hook_event_name": event,
            "tool_name": tool, "tool_input": tool_input}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    return subprocess.run([sys.executable, str(project / ".claude/hooks" / script)], input=json.dumps(data),
                          capture_output=True, text=True, timeout=180, env=env, cwd=project)


def settings():
    try:
        return json.loads(need(".claude/settings.json").read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise AssertionError(f".claude/settings.json が JSON として読めません（{e.lineno}行目）") from None


def test_1_守りたいファイルの編集を止める():
    need(".claude/hooks/protect_files.py")
    p = copy_project()
    try:
        def code(tool, rel, **extra):
            return run_hook("protect_files.py", p, "PreToolUse", tool, {"file_path": str(p / rel), **extra})
        r = code("Edit", "tests/test_menu.py", old_string="1580", new_string="1000")
        assert r.returncode == 2, "すでにある tests/test_menu.py の編集は、終了コード 2 で止めよう"
        assert r.stderr.strip(), "止めるときは、理由を標準エラー（stderr）に書こう。Claude はそれを読んで、やり方を変える"
        assert code("Write", ".env", content="KEY=x").returncode == 2, ".env の作成・編集も止めよう"
        assert code("Edit", ".env.production", old_string="a", new_string="b").returncode == 2, ".env. で始まるファイルも止めよう"
        assert code("Write", "tests/test_tax.py", content="").returncode == 0, "新しいテストのファイルを作るのは、止めない"
        assert code("Edit", "src/api/menu.py", old_string="480", new_string="500").returncode == 0, "ふつうのコードの編集は、止めない"
        r = run_hook("protect_files.py", p, "PreToolUse", "Read", {"file_path": str(p / "tests/test_menu.py")})
        assert r.returncode == 0, "読むこと（Read）は止めない。Edit と Write だけを見よう"
    finally:
        shutil.rmtree(p.parent)


def test_2_編集したらテストを実行する():
    need(".claude/hooks/run_tests.py")
    p = copy_project()
    try:
        r = run_hook("run_tests.py", p, "PostToolUse", "Edit", {"file_path": str(p / "src/api/menu.py")})
        assert r.returncode == 0, "テストが通るときは、終了コード 0 で終わろう：\n" + r.stderr[-300:]
        menu = p / "src/api/menu.py"
        menu.write_text(menu.read_text(encoding="utf-8").replace('"latte": 550', '"latte": 560'), encoding="utf-8")
        r = run_hook("run_tests.py", p, "PostToolUse", "Edit", {"file_path": str(menu)})
        assert r.returncode == 2, "テストが失敗したら、終了コード 2 で終わろう（Claude に結果が伝わる）"
        assert "failed" in r.stderr, "テストの結果を、標準エラー（stderr）に書こう"
        r = run_hook("run_tests.py", p, "PostToolUse", "Write", {"file_path": str(p / "README.md")})
        assert r.returncode == 0, ".py 以外のファイルでは、テストを実行しない"
    finally:
        shutil.rmtree(p.parent)


def test_3_Hookを設定に登録する():
    hooks = settings().get("hooks", {})

    def entries(event, script):
        found = []
        for group in hooks.get(event, []):
            for h in group.get("hooks", []):
                if h.get("type") == "command" and script in h.get("command", ""):
                    found.append((group.get("matcher", ""), h["command"]))
        return found

    for event, script in (("PreToolUse", "protect_files.py"), ("PostToolUse", "run_tests.py")):
        found = entries(event, script)
        assert found, f"hooks の {event} に、{script} を実行する command を登録しよう"
        matcher, command = found[0]
        names = set(matcher.split("|"))
        assert {"Edit", "Write"} <= names, f"{event} の matcher を、Edit と Write に合うように書こう（例：Edit|Write）"
        assert "CLAUDE_PROJECT_DIR" in command, f"{script} の場所は、$CLAUDE_PROJECT_DIR から書こう（Claude が cd しても見つかるように）"


def test_4_読むだけのレビュー担当を作る():
    text = need(".claude/agents/reviewer.md").read_text(encoding="utf-8")
    assert text.startswith("---\n") and "\n---" in text[4:], "front matter を --- で囲んで書こう"
    end = text.find("\n---", 4)
    meta = yaml.safe_load(text[4:end]) or {}
    assert meta.get("name") == "reviewer", "name を reviewer にしよう"
    assert meta.get("description"), "description に、いつ任せるか（Claude が選ぶ手がかり）を書こう"
    tools = meta.get("tools")
    assert tools, "tools を書いて、使える道具を限ろう"
    tools = {t.strip() for t in tools.split(",")} if isinstance(tools, str) else set(tools)
    assert "Read" in tools, "ファイルを読む Read は入れよう"
    assert not tools & {"Edit", "Write", "Bash", "NotebookEdit"}, "レビュー担当には、ファイルを変える道具（Edit・Write・Bash）を渡さない"
    assert text[end + 4:].strip(), "front matter の後に、レビューの観点（指示）を書こう"


def test_5_MCPサーバーをチームで共有する():
    try:
        config = json.loads(need(".mcp.json").read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise AssertionError(f".mcp.json が JSON として読めません（{e.lineno}行目）") from None
    server = config.get("mcpServers", {}).get("menu")
    assert server, ".mcp.json の mcpServers に、menu という名前でサーバーを登録しよう"
    args = [a.replace("${CLAUDE_PROJECT_DIR:-.}", str(PROJECT)) for a in server.get("args", [])]
    assert any("tools/menu_server.py" in a for a in args), "args に tools/menu_server.py を入れよう"
    assert "/Users/" not in json.dumps(config) and "/home/" not in json.dumps(config), "自分のパソコンだけのパスを書かない（チームで共有するファイル）"
    command = sys.executable if server.get("command") in ("python3", "python") else server.get("command")
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    r = subprocess.run([command, *args], input="\n".join(json.dumps(m) for m in messages) + "\n",
                       capture_output=True, text=True, timeout=30, cwd=tempfile.gettempdir())
    replies = [json.loads(line) for line in r.stdout.splitlines() if line.strip()]
    tools = [t["name"] for rep in replies if rep.get("id") == 2 for t in rep["result"]["tools"]]
    assert "get_menu" in tools, "登録した command と args で、サーバーが起動しません。パスを確かめよう：\n" + r.stderr[-300:]
