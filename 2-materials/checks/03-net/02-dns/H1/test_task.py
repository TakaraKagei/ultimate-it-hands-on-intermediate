"""I01-NET-002-H1 のチェック内容（本物の BIND が返した答えを使う）。"""

from pathlib import Path

from helpers import TARGET, load

R = {p.stem: p.read_bytes() for p in (TARGET / "responses").glob("*.bin")}
KEY = {
    "komorebi-coffee.example.": "apex", "www.komorebi-coffee.example.": "www", "komorebi.hosting.example.": "hosting",
    "reserve.komorebi-coffee.example.": "reserve", "nothing.komorebi-coffee.example.": "nothing",
}


def ask(name, qtype):
    return R[f"{KEY[name]}_{qtype}"]


def test_1_名前を並べる():
    m = load("mini_dns")
    assert m.encode_name("www.example") == b"\x03www\x07example\x00"
    assert m.encode_name("example.") == b"\x07example\x00", "最後の . はあってもなくても同じ"
    for bad in ("a..b", "x" * 64 + ".example"):
        try:
            m.encode_name(bad)
        except ValueError:
            continue
        raise AssertionError(f"encode_name({bad[:20]!r}…) は ValueError にしよう（ラベルは1〜63文字）")


def test_2_問い合わせを作る():
    m = load("mini_dns")
    q = m.build_query("komorebi-coffee.example", "MX", 0x1003)
    assert q.hex() == "100301000001000000000000" "0f6b6f6d6f726562692d636f66666565076578616d706c6500" "000f0001", "ヘッダー（ID・RD・数）＋名前＋種類＋クラスの順に並べよう"
    assert m.build_query("example", "AAAA", 1)[-4:] == bytes.fromhex("001c0001"), "AAAA の種類の番号は 28"


def test_3_名前の圧縮を読む():
    m = load("mini_dns")
    data = R["apex_MX"]
    assert m.decode_name(data, 12) == ("komorebi-coffee.example.", 37)
    name, end = m.decode_name(data, 41)
    assert name == "komorebi-coffee.example." and end == 43, "0xC0 から始まる2バイトは、前に出てきた名前を指すポインター。次の位置は、ポインターの2バイトの後ろ"


def test_4_答えを読む():
    m = load("mini_dns")
    mx = m.parse_response(R["apex_MX"])
    assert mx["id"] == 0x1003 and mx["rcode"] == "NOERROR" and mx["aa"] is True
    assert sorted((r["type"], r["ttl"], r["value"]) for r in mx["answers"]) == [("MX", 3600, "10 mail1.komorebi-coffee.example."), ("MX", 3600, "20 mail2.komorebi-coffee.example.")]
    assert m.parse_response(R["apex_A"])["answers"][0]["value"] == "203.0.113.10"
    assert m.parse_response(R["apex_AAAA"])["answers"][0]["value"] == "2001:db8:10::10"
    assert sorted(r["value"] for r in m.parse_response(R["apex_TXT"])["answers"]) == ["site-verification=practice-0123456789", "v=spf1 ip4:203.0.113.25 ip4:203.0.113.26 -all"], "TXT は、文字の部分をつなげて1つの値にしよう（順番は決まっていない）"
    assert m.parse_response(R["reserve_A"])["answers"][0]["ttl"] == 300
    nx = m.parse_response(R["nothing_A"])
    assert nx["rcode"] == "NXDOMAIN" and nx["answers"] == [] and nx["authority"][0]["type"] == "SOA" and nx["authority"][0]["ttl"] == 300


def test_5_CNAMEをたどる():
    m = load("mini_dns")
    chain = m.resolve("www.komorebi-coffee.example", "A", ask)
    assert [(r["name"], r["type"], r["value"]) for r in chain] == [
        ("www.komorebi-coffee.example.", "CNAME", "komorebi.hosting.example."),
        ("komorebi.hosting.example.", "A", "198.51.100.80"),
    ]
    assert [r["value"] for r in m.resolve("komorebi-coffee.example.", "A", ask)] == ["203.0.113.10"]
    try:
        m.resolve("nothing.komorebi-coffee.example", "A", ask)
    except LookupError as e:
        assert "NXDOMAIN" in str(e)
    else:
        raise AssertionError("NXDOMAIN のときは LookupError にしよう")
