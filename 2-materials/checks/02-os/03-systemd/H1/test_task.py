"""I01-OS-003-H1 のチェック内容。"""

from helpers import TARGET, load


def read_unit():
    """ユニットファイルを {セクション: {キー: [値, …]}} にする（同じキーを何回も書けるので、リストにする）。"""
    path = TARGET / "komorebi-api.service"
    assert path.exists(), f"{path} がありません"
    unit: dict[str, dict[str, list[str]]] = {}
    section = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            unit.setdefault(section, {})
            continue
        assert section, f"セクション（[Unit] など）より前に書いています：{line}"
        assert "=" in line, f"「キー=値」の形になっていません：{line}"
        key, _, value = line.partition("=")
        unit[section].setdefault(key.strip(), []).append(value.strip())
    return unit


def one(unit, section, key):
    values = unit.get(section, {}).get(key)
    assert values, f"[{section}] に {key}= を書こう"
    return values[-1]


def test_1_ユニットの形():
    unit = read_unit()
    for s in ("Unit", "Service", "Install"):
        assert s in unit, f"[{s}] セクションを書こう"
    assert one(unit, "Unit", "Description"), "Description= に、何のサービスかを書こう"
    assert one(unit, "Install", "WantedBy") == "multi-user.target", "サーバーが起動したときに動くように、WantedBy=multi-user.target を書こう（ないと enable できない）"


def test_2_どこで誰が動かすか():
    unit = read_unit()
    exec_start = one(unit, "Service", "ExecStart").split()
    assert exec_start[0].startswith("/"), "ExecStart= のプログラムは、/usr/bin/python3 のように絶対パスで書こう"
    assert "/opt/komorebi/app.py" in exec_start, "動かすファイルも /opt/komorebi/app.py と絶対パスで書こう"
    assert one(unit, "Service", "WorkingDirectory") == "/opt/komorebi"
    user = one(unit, "Service", "User")
    assert user == "app", "root ではなく、専用のユーザー app で動かそう"


def test_3_設定と秘密の値():
    unit = read_unit()
    assert one(unit, "Service", "EnvironmentFile") == "/etc/komorebi/api.env", "設定は EnvironmentFile=/etc/komorebi/api.env から読もう"
    for value in unit["Service"].get("Environment", []):
        assert "SECRET" not in value.upper() and "PASSWORD" not in value.upper(), "秘密の値をユニットファイルに直接書かない（ユニットファイルは誰でも読めることが多い）"


def test_4_止まったら起動し直す():
    unit = read_unit()
    assert one(unit, "Service", "Restart") in ("on-failure", "always"), "Restart=on-failure で、異常で止まったら起動し直そう"
    assert one(unit, "Service", "RestartSec"), "RestartSec= で、起動し直すまで少し待とう"
    burst = int(one(unit, "Unit", "StartLimitBurst"))
    interval = one(unit, "Unit", "StartLimitIntervalSec")
    assert 1 <= burst <= 10 and interval, "設定が壊れているときに起動し直しが止まらないように、[Unit] に StartLimitIntervalSec= と StartLimitBurst= を書こう"
    after, wants = one(unit, "Unit", "After"), one(unit, "Unit", "Wants")
    assert "network-online.target" in after and "network-online.target" in wants, "ネットワークの準備ができてから動くように、After= と Wants= に network-online.target を書こう"


def test_5_ログを読む():
    m = load("journal_report")
    first = "2026-12-22T06:51:17+00:00 9992caa031ac systemd[1]: Started komorebi-api.service - こもれび珈琲 予約API."
    assert m.parse_line(first) == {"time": "2026-12-22T06:51:17+00:00", "host": "9992caa031ac", "source": "systemd", "pid": 1, "message": "Started komorebi-api.service - こもれび珈琲 予約API."}
    assert m.parse_line("-- Boot 8fd59b0e2f4b492bb54498add18bb91e --") is None and m.parse_line("") is None
    s = m.summarize((TARGET / "journal.txt").read_text(encoding="utf-8").splitlines())
    assert (s["starts"], s["failures"]) == (19, 17), f"Started の行と Main process exited の行を数えよう：{s['starts']}, {s['failures']}"
    assert s["exit_codes"] == {"1/FAILURE": 17}
    assert s["max_restart_counter"] == 12 and s["gave_up"] is True and s["last_state"] == "failed"
    assert s["app_errors"] == {"APP_SECRET がありません。EnvironmentFile を確かめてください": 16, "予期しないエラーで止まります（練習用）": 1}
    assert list(s["app_errors"])[0].startswith("APP_SECRET"), "アプリのエラーは、多い順に並べよう"
    assert m.summarize([first])["last_state"] == "running"
