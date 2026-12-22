"""I01-VIRT-003-H1 のチェック内容（Dockerfile と .dockerignore の書き方を読み取って確かめる）。"""

import json

from helpers import read


def instructions():
    """(命令, 引数) のリストを返す。行末の \\ でつながった行は1つにする。"""
    result, current = [], ""
    for raw in read("Dockerfile").splitlines():
        line = raw.strip()
        if not current and (not line or line.startswith("#")):
            continue
        if line.endswith("\\"):
            current += line[:-1] + " "
            continue
        line = current + line
        current = ""
        name, _, args = line.partition(" ")
        result.append((name.upper(), args.strip()))
    return result


def stages():
    """FROM ごとに区切った命令のリストを返す。"""
    out = []
    for ins in instructions():
        if ins[0] == "FROM":
            out.append([])
        if out:
            out[-1].append(ins)
    return out


def test_1_小さい土台で2段に分ける():
    froms = [a for n, a in instructions() if n == "FROM"]
    assert froms, "Dockerfile に FROM がありません"
    for f in froms:
        image = f.split()[0]
        assert image == "python:3.14-slim", f"土台のイメージは python:3.14-slim にしよう（今は {image}）"
    assert len(froms) >= 2, "FROM を2つ書いて、ライブラリを入れる段と、動かす段に分けよう（マルチステージ）"
    last = stages()[-1]
    assert any(n == "COPY" and "--from=" in a for n, a in last), "最後の段で、COPY --from=… で前の段からライブラリを持ってこよう"
    for n, a in last:
        if n == "RUN":
            assert "apt-get install" not in a, "最後の段で、apt-get install で道具を入れないようにしよう"


def test_2_rootで動かさない():
    last = stages()[-1]
    users = [(i, a) for i, (n, a) in enumerate(last) if n == "USER"]
    assert users, "最後の段に USER を書いて、root 以外のユーザーで動かそう"
    i, user = users[-1]
    assert user.split(":")[0] not in ("root", "0"), "USER に root を指定してはいけません"
    assert any(n == "RUN" and ("useradd" in a or "adduser" in a) for n, a in last[:i]), \
        "USER の前に、RUN useradd … で、動かすためのユーザーを作ろう"


def test_3_止める合図が届く書き方():
    cmds = [a for n, a in instructions() if n in ("CMD", "ENTRYPOINT")]
    assert cmds, "CMD がありません"
    try:
        value = json.loads(cmds[-1])
    except json.JSONDecodeError:
        value = None
    assert isinstance(value, list), \
        'CMD は ["uvicorn", "app:app", …] のように、JSONのリストで書こう（シェルを通さないので、止める合図が届く）'
    assert value[:2] == ["uvicorn", "app:app"] and "0.0.0.0" in value, f"CMD で uvicorn app:app --host 0.0.0.0 --port 8000 を起動しよう（今は {value}）"


def test_4_秘密をイメージに入れない():
    for n, a in instructions():
        if n in ("ENV", "ARG"):
            low = a.lower()
            assert "password" not in low and "practice" not in low and "database_url" not in low, \
                f"{n} {a}：パスワードや接続先は、イメージに入れず、起動するときに環境変数で渡そう"
    ignore = [l.strip() for l in read(".dockerignore").splitlines() if l.strip() and not l.startswith("#")]
    assert ".env" in ignore, ".dockerignore に .env を書いて、パスワードのファイルをイメージに入れないようにしよう"
    for need in ["tests", ".git"]:
        assert any(l.rstrip("/").lstrip("/") == need for l in ignore), f".dockerignore に {need} も書こう"


def test_5_キャッシュが効く順番():
    ins = instructions()
    pos = {}
    for i, (n, a) in enumerate(ins):
        if n == "COPY" and a.split()[0] == "requirements.txt":
            pos.setdefault("req", i)
        if n == "RUN" and "pip install" in a:
            pos.setdefault("pip", i)
            assert "--no-cache-dir" in a, "pip install に --no-cache-dir を付けて、ダウンロードした一時ファイルを残さないようにしよう"
        if n == "COPY" and "app.py" in a.split():
            pos.setdefault("app", i)
        if n == "COPY" and a.split()[0] == ".":
            raise AssertionError("COPY . はフォルダの中身を全部入れてしまう。COPY requirements.txt と COPY app.py に分けよう")
    assert {"req", "pip", "app"} <= set(pos), "COPY requirements.txt → RUN pip install → COPY app.py の3つを書こう"
    assert pos["req"] < pos["pip"] < pos["app"], \
        "COPY requirements.txt → RUN pip install → COPY app.py の順にしよう（app.py を直しても、ライブラリを入れ直さずに済む）"
