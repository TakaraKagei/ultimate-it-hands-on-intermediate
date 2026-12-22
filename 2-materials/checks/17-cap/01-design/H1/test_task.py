"""I01-CAP-001-H1 のチェック内容。要件・APIの表・テーブルの設計を確かめる。"""

import re
import sqlite3

from helpers import TARGET


def read(rel):
    path = TARGET / rel
    assert path.exists(), f"17-cap/app/{rel} を作ろう"
    return path.read_text(encoding="utf-8")


def sections(text):
    """見出し（## ）ごとに本文を分ける。"""
    parts = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            parts[current] = []
        elif current is not None:
            parts[current].append(line)
    return {k: "\n".join(v) for k, v in parts.items()}


def section(parts, word):
    for title, body in parts.items():
        if word in title:
            return body
    raise AssertionError(f"requirements.md に、「{word}」の見出し（## ）を作ろう")


def table_rows(body):
    rows = [line for line in body.splitlines() if line.strip().startswith("|")]
    return [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.fullmatch(r"[\s|:\-]+", r)]


def test_1_要件の見出しがそろっている():
    parts = sections(read("docs/requirements.md"))
    for word in ("目的", "利用者", "機能", "やらないこと", "決まり", "受け入れ条件", "決めていないこと"):
        body = section(parts, word)
        assert body.strip(), f"「{word}」の見出しの下に、中身を書こう"


def test_2_やらないことを書く():
    body = section(sections(read("docs/requirements.md")), "やらないこと")
    assert "決済" in body or "支払" in body, "打ち合わせで「ネットで払う仕組みはいらない」と決まった。やらないことに書こう"
    assert "ポイント" in body, "ポイントカードは「今回はいい」と決まった。やらないことに書こう"
    rules = section(sections(read("docs/requirements.md")), "決まり")
    for word, why in (("8", "人数（1〜8人）"), ("20", "1つの時刻の席（20席）"), ("30", "30分きざみ")):
        assert word in rules, f"決まりに、{why}を書こう"


def test_3_受け入れ条件を表にする():
    rows = table_rows(section(sections(read("docs/requirements.md")), "受け入れ条件"))
    assert rows and all(w in "".join(rows[0]) for w in ("前提", "操作", "結果")), "受け入れ条件は、「前提 | 操作 | 結果」の表にしよう"
    data = rows[1:]
    assert len(data) >= 6, f"受け入れ条件を、6つ以上書こう（今は {len(data)} つ）。うまくいく場合だけでなく、断る場合も書く"
    text = "\n".join(" ".join(r) for r in data)
    for word, why in (("満席", "席が足りないとき"), ("ログイン", "ログインしていないとき")):
        assert word in text, f"受け入れ条件に、{why}の場合を書こう（「{word}」）"
    assert re.search(r"ほか|別の|他の", text), "受け入れ条件に、ほかのお客さまの予約を取り消そうとした場合を書こう"


def test_4_APIを表で決める():
    rows = table_rows(read("docs/api.md"))
    assert rows, "api.md に、API の表を書こう"
    header = rows[0]
    try:
        mi, pi, li = header.index("メソッド"), header.index("パス"), header.index("ログイン")
    except ValueError:
        raise AssertionError("API の表の見出しに、「メソッド」「パス」「ログイン」の列を作ろう") from None
    found = {(r[mi].upper(), r[pi].strip("`")): r[li] for r in rows[1:] if len(r) > max(mi, pi, li)}
    need = {("POST", "/signup"): "不要", ("POST", "/login"): "不要", ("GET", "/me"): "必要",
            ("GET", "/reservations"): "必要", ("POST", "/reservations"): "必要", ("DELETE", "/reservations/{id}"): "必要"}
    for (method, path), login in need.items():
        assert (method, path) in found, f"API の表に、{method} {path} を書こう"
        assert login in found[(method, path)], f"{method} {path} のログインの列は「{login}」にしよう"


def test_5_テーブルで決まりを守る():
    sql = read("db/schema.sql")
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    try:
        db.executescript(sql)
    except sqlite3.Error as e:
        raise AssertionError(f"schema.sql を実行できません：{e}") from None
    cols = {t: [r[1] for r in db.execute(f"PRAGMA table_info({t})")] for t in ("users", "sessions", "reservations")}
    for table, names in (("users", ["id", "email", "password_hash"]), ("sessions", ["token", "user_id", "expires_at"]),
                         ("reservations", ["id", "user_id", "date", "time", "people"])):
        assert cols[table], f"テーブル {table} を作ろう"
        for name in names:
            assert name in cols[table], f"テーブル {table} に、列 {name} を作ろう"
    assert "password" not in cols["users"], "パスワードそのものの列（password）は作らない。ハッシュ（password_hash）だけを保存する"
    db.execute("INSERT INTO users (email, password_hash) VALUES ('a@example.com', 'x')")

    def refused(stmt, why):
        try:
            db.execute(stmt)
        except sqlite3.IntegrityError:
            return
        raise AssertionError(f"{why}を、データベースが断るようにしよう")

    refused("INSERT INTO users (email, password_hash) VALUES ('a@example.com', 'y')", "同じメールアドレスの登録（UNIQUE）")
    refused("INSERT INTO users (email) VALUES ('b@example.com')", "パスワードのハッシュがない登録（NOT NULL）")
    refused("INSERT INTO reservations (user_id, date, time, people) VALUES (1, '2027-01-15', '12:00', 9)", "9人の予約（CHECK）")
    refused("INSERT INTO reservations (user_id, date, time, people) VALUES (1, '2027-01-15', '12:00', 0)", "0人の予約（CHECK）")
    refused("INSERT INTO reservations (user_id, date, time, people) VALUES (99, '2027-01-15', '12:00', 2)", "いないお客さまの予約（外部キー）")
    db.execute("INSERT INTO reservations (user_id, date, time, people) VALUES (1, '2027-01-15', '12:00', 8)")
