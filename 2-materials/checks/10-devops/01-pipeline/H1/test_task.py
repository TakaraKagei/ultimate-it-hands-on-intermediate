"""I01-DEVOPS-001-H1 のチェック内容（ワークフローの書き方を読み取って確かめる）。"""

from helpers import runs, uses, workflow

WF = ".github/workflows/ci.yml"


def job(name):
    jobs = workflow(WF).get("jobs") or {}
    assert name in jobs, f"jobs に {name} がありません"
    return jobs[name]


def test_1_動くきっかけ():
    on = workflow(WF).get("on")
    assert isinstance(on, dict), "on: の下に push: と pull_request: を書こう"
    push = on.get("push") or {}
    assert "main" in (push.get("branches") or []), "push は branches: [main] にしよう"
    assert "pull_request" in on, "pull_request: も書いて、PRでもテストしよう"


def test_2_最小の権限():
    perms = workflow(WF).get("permissions")
    assert perms == {"contents": "read"}, "いちばん上に permissions: contents: read を書いて、権限を最小にしよう"


def test_3_テストのジョブ():
    test = job("test")
    assert test.get("runs-on") == "ubuntu-latest", "test は runs-on: ubuntu-latest にしよう"
    assert uses(test, "actions/checkout"), "test で actions/checkout を使って、コードを取り出そう"
    py = uses(test, "actions/setup-python")
    assert py, "test で actions/setup-python を使おう"
    version = (py[0].get("with") or {}).get("python-version")
    assert version == "3.14", 'python-version は "3.14" と、" で囲んで書こう（囲まないと数として読まれ、3.10 が 3.1 になる）'
    commands = runs(test)
    assert "pip install -r requirements.txt" in commands, "pip install -r requirements.txt を実行しよう"
    assert "pytest" in commands, "pytest を実行しよう"


def test_4_合格して_mainのときだけ作る():
    build = job("build")
    needs = build.get("needs")
    assert needs == "test" or needs == ["test"], "build に needs: test を書いて、テストに合格してから動かそう"
    cond = str(build.get("if", ""))
    assert "refs/heads/main" in cond and "push" in cond, \
        "build に if: github.event_name == 'push' && github.ref == 'refs/heads/main' を書いて、PRではイメージを送らないようにしよう"
    assert (build.get("permissions") or {}).get("packages") == "write", "build だけに permissions: packages: write を付けよう"


def test_5_レジストリに送る():
    build = job("build")
    login = uses(build, "docker/login-action")
    assert login, "docker/login-action で、レジストリにログインしよう"
    w = login[0].get("with") or {}
    assert w.get("registry") == "ghcr.io", "registry は ghcr.io にしよう"
    assert w.get("password") == "${{ secrets.GITHUB_TOKEN }}", "password は ${{ secrets.GITHUB_TOKEN }} にしよう（トークンを直接書かない）"
    meta = uses(build, "docker/metadata-action")
    assert meta, "docker/metadata-action でタグを作ろう（イメージ名を小文字にしてくれる）"
    push = uses(build, "docker/build-push-action")
    assert push, "docker/build-push-action で、イメージを作って送ろう"
    pw = push[0].get("with") or {}
    assert pw.get("push") is True, "build-push-action に push: true を書こう"
    assert "steps.meta.outputs.tags" in str(pw.get("tags", "")) or "outputs.tags" in str(pw.get("tags", "")), \
        "tags は metadata-action の出力（${{ steps.meta.outputs.tags }}）を使おう"
