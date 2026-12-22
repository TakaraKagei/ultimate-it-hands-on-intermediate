"""I01-NET-001-H1 のチェック内容（Python の ipaddress モジュールの答えと比べる）。"""

import ipaddress
import json
import random

from helpers import TARGET, load


def raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_1_アドレスと数():
    m = load("netcalc")
    assert m.ip_to_int("192.168.10.5") == 3232238085 and m.ip_to_int("0.0.0.0") == 0 and m.ip_to_int("255.255.255.255") == 2**32 - 1
    assert m.int_to_ip(3232238085) == "192.168.10.5"
    for bad in ("192.168.10", "192.168.10.256", "a.b.c.d", "192.168.10.5.1", "-1.0.0.0"):
        assert raises(m.ip_to_int, bad), f"ip_to_int(\"{bad}\") は ValueError にしよう"
    assert raises(m.int_to_ip, 2**32)


def test_2_サブネットの計算():
    m = load("netcalc")
    assert m.subnet_info("192.168.10.0/26") == {
        "network": "192.168.10.0", "broadcast": "192.168.10.63", "netmask": "255.255.255.192",
        "first_host": "192.168.10.1", "last_host": "192.168.10.62", "hosts": 62,
    }
    rng = random.Random(42)
    for _ in range(200):
        prefix = rng.randint(1, 30)
        ip = ipaddress.IPv4Address(rng.getrandbits(32))
        net = ipaddress.ip_network(f"{ip}/{prefix}", strict=False)
        got = m.subnet_info(f"{ip}/{prefix}")
        want = {"network": str(net.network_address), "broadcast": str(net.broadcast_address), "netmask": str(net.netmask),
                "first_host": str(net.network_address + 1), "last_host": str(net.broadcast_address - 1), "hosts": net.num_addresses - 2}
        assert got == want, f"{ip}/{prefix}：{got} ≠ {want}"
    for bad in ("192.168.10.0", "192.168.10.0/33", "192.168.10.0/31", "192.168.10.0/0"):
        assert raises(m.subnet_info, bad), f"subnet_info(\"{bad}\") は ValueError にしよう（/1〜/30 だけ）"


def test_3_入っているか_分ける():
    m = load("netcalc")
    assert m.contains("192.168.10.64/26", "192.168.10.127") and not m.contains("192.168.10.64/26", "192.168.10.128")
    assert m.contains("0.0.0.0/0", "8.8.8.8") and m.contains("10.0.2.8/32", "10.0.2.8")
    assert m.split("192.168.10.0/24", 26) == ["192.168.10.0/26", "192.168.10.64/26", "192.168.10.128/26", "192.168.10.192/26"]
    assert m.split("10.0.0.0/16", 18) == [str(n) for n in ipaddress.ip_network("10.0.0.0/16").subnets(new_prefix=18)]
    assert raises(m.split, "192.168.10.5/24", 26), "ネットワークのアドレスでないものは ValueError"
    assert raises(m.split, "192.168.10.0/24", 23), "もとより大きくは分けられない"


def test_4_いちばん細かい経路を選ぶ():
    m = load("netcalc")
    routes = json.loads((TARGET / "routes.json").read_text(encoding="utf-8"))
    pick = lambda dest: m.lookup(routes, dest)["iface"]  # noqa: E731
    assert pick("192.168.10.140") == "vlan30"
    assert pick("10.0.1.25") == "vpn-aws"
    assert pick("10.0.2.8") == "vpn-hq", "10.0.0.0/16 と 10.0.2.0/24 の両方に合うときは、細かい /24 を選ぼう"
    assert pick("1.1.1.1") == "wan", "どれにも合わなければ、0.0.0.0/0（デフォルトルート）"
    assert m.lookup([r for r in routes if r["dest"] != "0.0.0.0/0"], "1.1.1.1") is None, "合う経路がなければ None"


def test_5_機器の設定を調べる():
    m = load("netcalc")
    segments = json.loads((TARGET / "segments.json").read_text(encoding="utf-8"))
    devices = json.loads((TARGET / "devices.json").read_text(encoding="utf-8"))
    got = [(p["device"], p["problem"]) for p in m.diagnose(devices, segments)]
    names = [d for d, _ in got]
    assert names == ["pos-2", "pos-2", "printer", "office-pc", "tablet", "camera-2"], f"問題のある機器（順番）：{names}"
    text = dict()
    for d, p in got:
        text.setdefault(d, []).append(p)
    assert any("外" in p for p in text["pos-2"]) and any("ゲートウェイ" in p for p in text["pos-2"])
    assert "ブロードキャスト" in text["printer"][0] and "ネットワークのアドレス" in text["tablet"][0]
    assert "/24" in text["office-pc"][0] and "camera-1" in text["camera-2"][0]
