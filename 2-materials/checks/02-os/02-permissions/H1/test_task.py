"""I01-OS-002-H1 のチェック内容。"""

import json

from helpers import TARGET, load

USERS = {"root": ["root"], "mori": ["mori", "manager", "staff"], "yamada": ["yamada", "staff"], "app": ["app"]}


def entry(mode, owner="mori", group="staff", kind="file", path="/s/f"):
    return {"path": path, "type": kind, "owner": owner, "group": group, "mode": mode}


def test_1_権限の書き方():
    m = load("perm")
    assert m.parse_mode("750") == 0o750 and m.parse_mode("644") == 0o644
    assert m.parse_mode("rwxr-x---") == 0o750 and m.parse_mode("rw-r--r--") == 0o644
    assert m.to_symbolic(0o750) == "rwxr-x---" and m.to_symbolic(0o640) == "rw-r-----" and m.to_symbolic(0o777) == "rwxrwxrwx"
    for bad in ("75", "789", "rwxrwxrwz", "wrxr-x---"):
        try:
            m.parse_mode(bad)
        except ValueError:
            continue
        raise AssertionError(f"parse_mode(\"{bad}\") は ValueError にしよう")


def test_2_当てはまるのは1つだけ():
    m = load("perm")
    assert m.bits_for("mori", entry("640"), USERS) == 6, "所有者には、所有者の3ビット"
    assert m.bits_for("yamada", entry("640"), USERS) == 4, "グループの人には、グループの3ビット"
    assert m.bits_for("app", entry("640"), USERS) == 0, "どちらでもない人には、その他の3ビット"
    assert m.bits_for("mori", entry("470"), USERS) == 4, "所有者は、グループの権限が広くても、所有者の分だけ（グループは見ない）"
    assert m.bits_for("root", entry("000"), USERS) == 7, "root は、何でもできる"


def test_3_フォルダの権限():
    m = load("perm")
    tree = [entry("711", kind="dir", path="/s"), entry("644", path="/s/f")]
    assert m.allowed("yamada", "read", "/s/f", tree, USERS), "フォルダに x があれば、名前を知っているファイルは読める"
    assert not m.allowed("yamada", "list", "/s", tree, USERS), "中の一覧を見るには、フォルダの r と x が要る"
    tree[0]["mode"] = "744"
    assert not m.allowed("yamada", "read", "/s/f", tree, USERS), "途中のフォルダに x がなければ、中には入れない"
    tree[0]["mode"] = "755"
    assert not m.allowed("yamada", "create", "/s", tree, USERS)
    tree[0]["mode"] = "775"
    assert m.allowed("yamada", "create", "/s", tree, USERS), "ファイルを作るには、フォルダの w と x が要る"
    for bad in (("yamada", "delete", "/s/f"), ("yamada", "read", "/nothing"), ("yamada", "read", "/s")):
        try:
            m.allowed(*bad, tree, USERS)
        except ValueError:
            continue
        raise AssertionError(f"{bad} は ValueError にしよう（知らない操作・パス、ファイルとフォルダの取り違え）")


def test_4_決めたとおりの設計():
    m = load("perm")
    users = json.loads((TARGET / "users.json").read_text(encoding="utf-8"))
    reqs = json.loads((TARGET / "requirements.json").read_text(encoding="utf-8"))
    tree = json.loads((TARGET / "shared_fixed.json").read_text(encoding="utf-8"))
    original = json.loads((TARGET / "shared.json").read_text(encoding="utf-8"))
    assert [e["path"] for e in tree] == [e["path"] for e in original], "shared.json と同じパスを、同じ順に並べよう"
    wrong = [f"{r['who']} {r['action']} {r['path']}（{r['why']}）" for r in reqs if m.allowed(r["who"], r["action"], r["path"], tree, users) != r["expect"]]
    assert not wrong, "決めたとおりになっていません：\n" + "\n".join(wrong)


def test_5_広すぎる権限がない():
    m = load("perm")
    tree = json.loads((TARGET / "shared_fixed.json").read_text(encoding="utf-8"))
    for e in tree:
        mode = m.parse_mode(e["mode"])
        assert not mode & 0o002, f"{e['path']}：その他の人が書ける（{e['mode']}）"
        if e["path"].startswith("/srv/komorebi/") and e["path"].count("/") >= 3:
            assert not mode & 0o007, f"{e['path']}：その他の人には、何の権限も要らない（{e['mode']}）"
    cmds = m.to_commands(tree)
    assert cmds[0] == "sudo chown root:root /srv/komorebi" and cmds[1] == "sudo chmod 755 /srv/komorebi", cmds[:2]
    assert len(cmds) == 2 * len(tree)
