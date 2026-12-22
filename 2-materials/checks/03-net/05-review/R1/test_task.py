"""I01-NET-005-R1 のチェック内容（直した設定と、報告を確かめる）。"""

import re

from helpers import TARGET

CONFIG = TARGET / "config"
OLD_SERIAL = 2027031001


def records(text):
    """ゾーンの中身を、(名前, 種類, 値) のリストにする（コメントと SOA は読み飛ばす）。"""
    out = []
    body = re.sub(r";.*", "", text)
    body = re.sub(r"\([^)]*\)", "", body, flags=re.S)
    for line in body.splitlines():
        m = re.match(r"^(\S*)\s+(?:\d+\s+)?IN\s+(\w+)\s+(\S+)", line)
        if m:
            out.append((m.group(1), m.group(2), m.group(3)))
    return out


def test_1_報告を書いた():
    path = TARGET / "report.md"
    assert path.exists(), "03-net/05-review/report.md に、障害の報告を書こう"
    text = path.read_text(encoding="utf-8")
    assert len(text.strip()) >= 300, "原因・証拠・直し方・次から防ぐことを書こう"
    for words, hint in [(("シリアル", "serial"), "DNS の原因"), (("www", "SAN"), "証明書の原因"), (("80",), "ファイアウォールの原因")]:
        assert any(w in text for w in words), f"report.md に、{hint}が書かれていないようです"


def test_2_ゾーンを直した():
    text = (CONFIG / "komorebi-coffee.zone").read_text(encoding="utf-8")
    m = re.search(r"(\d{10})\s*;\s*serial", text)
    assert m, "SOA のシリアル（; serial の行）が見つかりません"
    assert int(m.group(1)) > OLD_SERIAL, "シリアルが上がっていません。セカンダリ（ns2）は、シリアルが上がったときだけ写し直します"
    rec = records(text)
    assert ("reserve", "A", "203.0.113.40") in rec, "reserve は、新しいサーバー 203.0.113.40 を指すはずです"
    assert not any(r[2] == "203.0.113.20" for r in rec), "古いサーバー 203.0.113.20 が残っています"
    assert ("www", "CNAME", "reserve.komorebi-coffee.example.") in rec, "www の CNAME は、そのままでよいはずです"
    assert {r[2] for r in rec if r[1] == "NS"} == {"ns1.komorebi-coffee.example.", "ns2.komorebi-coffee.example."}


def test_3_ファイアウォールを直した():
    text = re.sub(r"#.*", "", (CONFIG / "firewall.nft").read_text(encoding="utf-8"))
    assert re.search(r"policy\s+drop", text), "policy drop は残そう（全部を開けるのではなく、使うポートだけを許す）"
    ports = set()
    for m in re.finditer(r"^\s*tcp dport (\{[^}]*\}|\d+) accept\s*$", text, flags=re.M):
        ports |= {int(p) for p in re.findall(r"\d+", m.group(1))}
    assert {80, 443} <= ports, "誰からでも、80番（HTTPS への転送）と443番につなげるようにしよう"
    assert 22 not in ports, "SSH（22番）は、誰からでもではなく、店舗の VPN からだけのままにしよう"
    assert re.search(r"ip saddr 10\.0\.0\.0/16 tcp dport 22 accept", text), "管理用の SSH の行は、そのまま残そう"


def test_4_証明書の名前を直した():
    text = (CONFIG / "cert.cnf").read_text(encoding="utf-8")
    m = re.search(r"^subjectAltName\s*=\s*(.+)$", text, flags=re.M)
    assert m, "subjectAltName の行が見つかりません"
    names = {n.strip() for n in m.group(1).split(",")}
    assert {"DNS:reserve.komorebi-coffee.example", "DNS:www.komorebi-coffee.example"} <= names, "証明書の名前（SAN）に、お客さまが使う名前を全部入れよう"
