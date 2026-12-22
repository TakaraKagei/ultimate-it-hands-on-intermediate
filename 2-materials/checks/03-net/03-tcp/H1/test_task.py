"""I01-NET-003-H1 のチェック内容（本物の tcpdump の記録を使う）。"""

import socket

from helpers import TARGET, load


def lines(name):
    return (TARGET / "captures" / name).read_text(encoding="utf-8").splitlines()


def test_1_1行を読む():
    m = load("tcp_tools")
    first = lines("normal.txt")[0]
    assert m.parse_line(first) == {"time": 0.0, "src": "127.0.0.1:33718", "dst": "127.0.0.1:8080", "flags": "S", "length": 0}
    p = m.parse_line(lines("normal.txt")[3])
    assert p["flags"] == "P." and p["length"] == 10 and abs(p["time"] - 0.000061) < 1e-9
    assert m.parse_line(lines("idle_reset.txt")[14])["time"] == 3.015431, "時刻は「時:分:秒」を秒にそろえよう"
    assert m.parse_line("tcpdump: listening on lo") is None and m.parse_line("") is None


def test_2_接続ごとに分ける():
    m = load("tcp_tools")
    conns = m.connections(lines("idle_reset.txt"))
    assert len(conns) == 2, "idle_reset.txt には、クライアント↔ロードバランサーと、ロードバランサー↔サーバーの2つの接続がある"
    assert conns[0][0]["dst"] == "127.0.0.1:9000" and conns[1][0]["dst"] == "127.0.0.1:8080", "最初に出てきた順に並べよう"
    assert [len(c) for c in conns] == [8, 10]


def test_3_いつもの接続と_断られた接続():
    m = load("tcp_tools")
    d = m.describe(m.connections(lines("normal.txt"))[0])
    assert d["client"] == "127.0.0.1:33718" and d["server"] == "127.0.0.1:8080"
    assert d["handshake"] is True and d["result"] == "closed" and d["closed_by"] == "client"
    assert d["bytes"] == {"client": 10, "server": 3} and d["syn_retries"] == 0
    r = m.describe(m.connections(lines("refused.txt"))[0])
    assert r["handshake"] is False and r["result"] == "refused" and r["closed_by"] == "server", "SYN に RST が返ってきたら refused"


def test_4_黙っている相手と_切られた接続():
    m = load("tcp_tools")
    t = m.describe(m.connections(lines("timeout.txt"))[0])
    assert t["result"] == "timeout" and t["closed_by"] is None and t["syn_retries"] == 6, "返事がなく、SYN を送り直しているだけなら timeout"
    lb, backend = (m.describe(c) for c in m.connections(lines("idle_reset.txt")))
    assert lb["result"] == "reset_by_server" and lb["closed_by"] == "server", "つながったあとに相手から RST が来たら reset_by_server"
    assert lb["longest_idle"] == 3.013, "パケットの間で、いちばん長くあいた時間（小数3けたに丸める）"
    assert backend["result"] == "closed" and backend["closed_by"] == "client"


def test_5_つながるか試す():
    m = load("tcp_tools")
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen()
    port = srv.getsockname()[1]
    try:
        assert m.probe("127.0.0.1", port) == "open"
    finally:
        srv.close()
    assert m.probe("127.0.0.1", port) == "refused", "待ち受けていないポートは refused"
