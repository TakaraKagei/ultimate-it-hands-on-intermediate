"""I01-CAP-004-H1 のチェック内容。Docker や GitHub は動かさず、ファイルの中身を確かめる。"""

import re
from pathlib import PurePosixPath

import yaml

from helpers import TARGET


def read(rel):
    path = TARGET / rel
    assert path.exists(), f"17-cap/app/{rel} を作ろう"
    return path.read_text(encoding="utf-8")


def lines(rel):
    return [l.strip() for l in read(rel).splitlines() if l.strip() and not l.strip().startswith("#")]


def load_yaml(rel):
    try:
        return yaml.safe_load(read(rel)) or {}
    except yaml.YAMLError as e:
        raise AssertionError(f"{rel} が YAML として読めません：{e}") from None


def dockerfile():
    """最後の FROM から後の命令を (命令, 引数) の並びで返す。行の続き（\\）もつなぐ。"""
    text = re.sub(r"\\\n\s*", " ", read("Dockerfile"))
    steps = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        op, _, arg = line.partition(" ")
        steps.append((op.upper(), arg.strip()))
    froms = [i for i, (op, _) in enumerate(steps) if op == "FROM"]
    assert froms, "Dockerfile に FROM を書こう"
    return steps, steps[froms[-1]:]


def test_1_ライブラリを固定する():
    run = lines("requirements.txt")
    for name in ("fastapi", "uvicorn"):
        assert any(re.fullmatch(rf"{name}(\[[^\]]+\])?==[\w.]+", l) for l in run), f"requirements.txt に、{name}==バージョン の形で書こう（同じ版を入れるため）"
    assert not any(l.startswith("pytest") for l in run), "pytest は動かすのには要らない。requirements-dev.txt に分けよう"
    dev = lines("requirements-dev.txt")
    assert "-r requirements.txt" in dev, "requirements-dev.txt の最初に -r requirements.txt を書いて、動かす分も入れよう"
    assert any(re.fullmatch(r"pytest==[\w.]+", l) for l in dev), "requirements-dev.txt に、pytest==バージョン を書こう"
    ignore = lines(".dockerignore")
    for pattern, why in ((".venv", "手元の仮想環境"), ("*.db", "手元のデータベース"), (".env", "秘密の値のファイル")):
        assert any(l.rstrip("/") == pattern for l in ignore), f".dockerignore に {pattern} を書いて、{why}をイメージに入れない"


def test_2_小さく安全なイメージを作る():
    steps, final = dockerfile()
    base = final[0][1].split()[0]
    assert re.fullmatch(r"python:3\.14[\w.-]*-slim[\w.-]*", base), f"動かす段の FROM は、python:3.14-slim にしよう（今は {base}）"
    def index(pred):
        return next((i for i, s in enumerate(steps) if pred(s)), None)
    req = index(lambda s: s[0] == "COPY" and ("requirements.txt" in s[1] or s[1].split()[0] == "."))
    pip = index(lambda s: s[0] == "RUN" and "pip install" in s[1])
    app = index(lambda s: s[0] == "COPY" and ("main.py" in s[1] or s[1].split()[0] == "."))
    assert req is not None and pip is not None, "requirements.txt を COPY して、pip install -r requirements.txt しよう"
    assert app is not None and req < pip < app, "requirements.txt のコピーと pip install を、アプリのコピーより先にしよう（キャッシュが効いて、ビルドが速くなる）"
    users = [arg for op, arg in final if op == "USER"]
    assert users and users[-1] not in ("root", "0"), "USER で、root ではないユーザーに切り替えよう"
    cmd = next((arg for op, arg in final if op == "CMD"), "")
    assert "uvicorn" in cmd and "web:app" in cmd and "0.0.0.0" in cmd, "CMD で、uvicorn web:app を --host 0.0.0.0 で起動しよう（コンテナの外から届くように）"
    env = " ".join(arg for op, arg in final if op == "ENV")
    assert re.search(r"CAFE_DB[= ]/\S+", env), "ENV で、CAFE_DB をボリュームに置く場所（例：/data/cafe.db）にしよう"
    assert not re.search(r"(PASSWORD|SECRET|TOKEN|_KEY)\s*[= ]", env, re.I), "秘密の値を ENV に書かない（イメージに残る）"


def test_3_データを残して動かす():
    _, final = dockerfile()
    env = " ".join(arg for op, arg in final if op == "ENV")
    db_dir = str(PurePosixPath(re.search(r"CAFE_DB[= ](/\S+)", env).group(1)).parent) if re.search(r"CAFE_DB[= ](/\S+)", env) else None
    compose = load_yaml("compose.yaml")
    services = compose.get("services") or {}
    built = [s for s in services.values() if isinstance(s, dict) and "build" in s]
    assert built, "compose.yaml の services に、build: . で作るサービスを書こう"
    app = built[0]
    ports = [str(p) for p in app.get("ports", [])]
    assert any(p.endswith(":8000") for p in ports), "ports で、コンテナの 8000 番を外に出そう（例：\"8000:8000\"）"
    mounts = [str(v) for v in app.get("volumes", [])]
    named = [m.split(":")[0] for m in mounts if ":" in m and not m.startswith((".", "/", "~"))]
    assert named, "volumes で、名前付きのボリュームをつなごう（例：cafe-data:/data）"
    assert named[0] in (compose.get("volumes") or {}), f"いちばん下の volumes: に、{named[0]} を書こう"
    if db_dir:
        assert any(m.split(":")[1].rstrip("/") == db_dir for m in mounts if ":" in m), f"ボリュームを、CAFE_DB のフォルダ（{db_dir}）につなごう。つながないと、作り直したときに予約が消える"
    assert (app.get("healthcheck") or {}).get("test"), "healthcheck で、アプリが答えているかを確かめよう"


def test_4_CIでテストしてからビルドする():
    ci = load_yaml(".github/workflows/ci.yml")
    on = ci.get("on", ci.get(True))  # YAML では on が true として読まれることがある
    triggers = on if isinstance(on, (dict, list)) else [on]
    assert "push" in triggers and "pull_request" in triggers, "on: に push と pull_request を書こう"
    jobs = ci.get("jobs") or {}
    def runs(job):
        return " \n".join(str(s.get("run", "")) for s in job.get("steps", []))
    test_jobs = [name for name, job in jobs.items() if "pytest" in runs(job)]
    assert test_jobs, "テストを実行する job を作ろう（python -m pytest）"
    test_job = jobs[test_jobs[0]]
    assert "requirements-dev.txt" in runs(test_job), "テストの job で、pip install -r requirements-dev.txt をしよう"
    setup = [s for s in test_job.get("steps", []) if str(s.get("uses", "")).startswith("actions/setup-python")]
    assert setup and str((setup[0].get("with") or {}).get("python-version")) == "3.14", "actions/setup-python で、python-version を \"3.14\" にしよう"
    build = [job for job in jobs.values() if "docker build" in runs(job)]
    assert build, "イメージを作る job（docker build）を作ろう"
    needs = build[0].get("needs")
    needs = [needs] if isinstance(needs, str) else (needs or [])
    assert test_jobs[0] in needs, f"ビルドの job に needs: {test_jobs[0]} を書いて、テストに合格してから動かそう"


def test_5_READMEに手順を書く():
    text = read("README.md")
    heads = [l[3:] for l in text.splitlines() if l.startswith("## ")]
    for word in ("起動", "テスト", "設定"):
        assert any(word in h for h in heads), f"README.md に、「{word}」の見出し（## ）を作ろう"
    for cmd, why in (("docker compose up", "起動のコマンド"), ("pytest", "テストのコマンド"),
                     ("requirements-dev.txt", "テストに必要なものの入れ方"), ("CAFE_DB", "環境変数の説明")):
        assert cmd in text, f"README.md に、{why}（{cmd}）を書こう"
