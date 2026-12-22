"""I01-DEVOPS-004-H1 のチェック内容（直したワークフローを読み取って確かめる）。

どの直し忘れかが分かるように、1つの不具合につき1つのチェックにしている。
"""

from helpers import runs, steps_of, uses, workflow

WF = "ci.yml"


def job(name):
    jobs = workflow(WF).get("jobs") or {}
    assert name in jobs, f"jobs に {name} がありません（ジョブの名前は変えずに直そう）"
    return jobs[name]


def test_1_テストのジョブがコードを使える():
    test = job("test")
    steps = steps_of(test)
    names = [str(s.get("uses", "")).split("@")[0] for s in steps]
    assert "actions/checkout" in names, "test のジョブで、コードを取り出していません（requirements.txt が見つからない原因）"
    assert names.index("actions/checkout") < names.index("actions/setup-python"), \
        "checkout は setup-python より前に置こう（cache: pip が requirements.txt を探すため）"


def test_2_テストの失敗で止まる():
    commands = runs(job("test"))
    assert "pytest" in commands, "pytest を実行しよう"
    for line in commands.splitlines():
        if "pytest" in line:
            assert "|| true" not in line and "||true" not in line, "pytest || true だと、テストが落ちても合格になります"
    for s in steps_of(job("test")):
        assert s.get("continue-on-error") is not True, "continue-on-error: true でも、失敗が隠れます"


def test_3_ジョブのつながり():
    needs = job("build").get("needs")
    assert needs == "test" or needs == ["test"], "build の needs が、存在するジョブ test を指していません"


def test_4_mainのときにbuildが動く():
    cond = str(job("build").get("if", ""))
    assert "refs/heads/main" in cond, "github.ref は refs/heads/main の形。'main' と比べると、ずっと false になります"
    assert "push" in cond, "PR では build しない条件（github.event_name == 'push'）は残そう"


def test_5_レジストリに書ける():
    build = job("build")
    perms = build.get("permissions") or {}
    assert perms.get("packages") == "write", "build のジョブに permissions: packages: write がないと、イメージを送れません"
    assert workflow(WF).get("permissions") == {"contents": "read"}, \
        "いちばん上の permissions は contents: read のまま（全部のジョブに書く権限を渡さない）"
    assert uses(build, "docker/build-push-action"), "build-push-action は消さないでおこう"
