"""I01-VIRT-001-H1 のチェック内容（up.sh と down.sh の書き方を読み取って確かめる）。"""

from helpers import commands, docker, option_values


def run_of(cmds, name):
    runs = [c for c in docker(cmds, "run") if name in option_values(c, "--name")]
    assert runs, f"up.sh に、--name {name} の docker run がありません"
    return runs[0]


def image_of(cmd):
    """docker run の最後の、オプションでない単語（イメージ）を返す。"""
    skip_value = {"--name", "--network", "-v", "--volume", "-e", "--env", "-p", "--publish", "--mount"}
    words = cmd[2:]
    i, image = 0, None
    while i < len(words):
        w = words[i]
        if w in skip_value:
            i += 2
            continue
        if w.startswith("-"):
            i += 1
            continue
        image = w
        break
    return image


def test_1_ネットワークを作る():
    cmds = commands("up.sh")
    assert any("cafe-net" in c for c in docker(cmds, "network", "create")), "docker network create cafe-net で、ネットワークを作ろう"


def test_2_データベースのデータをボリュームに残す():
    db = run_of(commands("up.sh"), "cafe-db")
    assert image_of(db) == "postgres:18", f"cafe-db のイメージは postgres:18 にしよう（今は {image_of(db)}）"
    mounts = option_values(db, "-v", "--volume")
    mounts += [m for m in option_values(db, "--mount")]
    ok = any(m == "cafe-data:/var/lib/postgresql" for m in mounts) or any(
        "cafe-data" in m and "/var/lib/postgresql" in m and "/data" not in m and m.startswith("type=volume") for m in mounts)
    if any(m.endswith("/var/lib/postgresql/data") for m in mounts):
        raise AssertionError("postgres:18 では、ボリュームは /var/lib/postgresql につなぐ（/data を付けない）")
    assert ok, "cafe-db に -v cafe-data:/var/lib/postgresql を付けて、データをボリュームに残そう"
    assert any(e.startswith("POSTGRES_PASSWORD=") for e in option_values(db, "-e", "--env")), "cafe-db に -e POSTGRES_PASSWORD=… を付けよう"
    assert "cafe-net" in option_values(db, "--network"), "cafe-db に --network cafe-net を付けよう"
    assert not option_values(db, "-p", "--publish"), "データベースのポートは外に出さない（-p を付けない）。APIからはネットワークの中で使える"


def test_3_APIはデータベースを名前で指す():
    cmds = commands("up.sh")
    assert any(c[-1].rstrip("/") in ("api", "./api") and "cafe-api" in option_values(c, "-t", "--tag")
               for c in docker(cmds, "build")), "docker build -t cafe-api api で、APIのイメージを作ろう"
    api = run_of(cmds, "cafe-api")
    assert image_of(api) == "cafe-api", f"cafe-api のイメージは cafe-api にしよう（今は {image_of(api)}）"
    assert "cafe-net" in option_values(api, "--network"), "cafe-api にも --network cafe-net を付けよう"
    assert "8000:8000" in option_values(api, "-p", "--publish"), "cafe-api に -p 8000:8000 を付けて、ブラウザから使えるようにしよう"
    urls = [e.split("=", 1)[1] for e in option_values(api, "-e", "--env") if e.startswith("DATABASE_URL=")]
    assert urls, "cafe-api に -e DATABASE_URL=… を付けよう"
    assert "@localhost" not in urls[0] and "@127.0.0.1" not in urls[0], \
        "コンテナの中の localhost は、そのコンテナ自身のこと。データベースはコンテナの名前（cafe-db）で指そう"
    assert "@cafe-db:5432/" in urls[0], f"DATABASE_URL は postgresql://postgres:パスワード@cafe-db:5432/postgres の形にしよう（今は {urls[0]}）"
    db = run_of(cmds, "cafe-db")
    password = [e.split("=", 1)[1] for e in option_values(db, "-e", "--env") if e.startswith("POSTGRES_PASSWORD=")][0]
    assert f"postgres:{password}@" in urls[0], "DATABASE_URL のパスワードを、POSTGRES_PASSWORD と同じにしよう"


def test_4_順番と待ち合わせ():
    cmds = commands("up.sh")
    index = {id(c): i for i, c in enumerate(cmds)}
    net = min(index[id(c)] for c in docker(cmds, "network", "create"))
    db = index[id(run_of(cmds, "cafe-db"))]
    api = index[id(run_of(cmds, "cafe-api"))]
    wait = [i for i, c in enumerate(cmds) if "pg_isready" in c]
    assert net < db < api, "ネットワークを作る → データベースを起動する → APIを起動する、の順にしよう"
    assert any(db < i < api for i in wait), "データベースを起動してからAPIを起動するまでに、pg_isready で準備ができるのを待とう"


def test_5_止めてもデータは残す():
    cmds = commands("down.sh")
    removed = {w for c in docker(cmds, "rm") + docker(cmds, "stop") for w in c[2:] if not w.startswith("-")}
    assert {"cafe-api", "cafe-db"} <= removed, "down.sh で、cafe-api と cafe-db を止めて消そう（docker rm -f cafe-api cafe-db）"
    assert not docker(cmds, "volume", "rm") and not docker(cmds, "volume", "prune"), "down.sh で、ボリュームを消してはいけません（データが消えます）"
    assert not any("-v" in c or "--volumes" in c for c in docker(cmds, "rm")), "docker rm に -v を付けると、ボリュームも消えます"
    assert not docker(cmds, "system", "prune"), "down.sh で docker system prune を使うと、ほかのデータまで消えることがあります"
