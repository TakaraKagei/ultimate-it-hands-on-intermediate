"""DNSの問い合わせを作り、返ってきた答えを読む、小さなリゾルバ（RFC 1035 の形）。"""

import ipaddress
import struct

TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}
NAMES = {v: k for k, v in TYPES.items()}
RCODES = {0: "NOERROR", 2: "SERVFAIL", 3: "NXDOMAIN", 5: "REFUSED"}


def encode_name(name: str) -> bytes:
    """"www.example" を、長さつきのラベルの並び（b"\\x03www\\x07example\\x00"）にする。"""
    out = b""
    for label in name.rstrip(".").split("."):
        raw = label.encode("ascii")
        if not 1 <= len(raw) <= 63:
            raise ValueError(f"ラベルの長さは1〜63です：{label!r}")
        out += bytes([len(raw)]) + raw
    return out + b"\x00"


def build_query(name: str, qtype: str, qid: int) -> bytes:
    """問い合わせのメッセージを作る（再帰を頼む RD を立てる）。"""
    header = struct.pack(">HHHHHH", qid, 0x0100, 1, 0, 0, 0)
    return header + encode_name(name) + struct.pack(">HH", TYPES[qtype], 1)


def decode_name(data: bytes, offset: int) -> tuple[str, int]:
    """offset から名前を読み、(名前, 名前の次の位置) を返す。圧縮（ポインター）にも対応する。"""
    labels = []
    end = None
    jumps = 0
    while True:
        length = data[offset]
        if length & 0xC0 == 0xC0:
            if end is None:
                end = offset + 2
            offset = (length & 0x3F) << 8 | data[offset + 1]
            jumps += 1
            if jumps > 20:
                raise ValueError("ポインターがループしています")
            continue
        if length == 0:
            offset += 1
            break
        labels.append(data[offset + 1:offset + 1 + length].decode("ascii"))
        offset += 1 + length
    return ".".join(labels) + ".", end if end is not None else offset


def _rdata(data: bytes, rtype: int, start: int, length: int) -> str:
    raw = data[start:start + length]
    if rtype == 1:
        return ".".join(str(b) for b in raw)
    if rtype == 28:
        return str(ipaddress.IPv6Address(raw))
    if rtype in (2, 5):
        return decode_name(data, start)[0]
    if rtype == 15:
        return f"{struct.unpack('>H', raw[:2])[0]} {decode_name(data, start + 2)[0]}"
    if rtype == 16:
        parts, i = [], 0
        while i < len(raw):
            parts.append(raw[i + 1:i + 1 + raw[i]].decode("utf-8"))
            i += 1 + raw[i]
        return "".join(parts)
    return raw.hex()


def parse_response(data: bytes) -> dict:
    """答えのメッセージを {id, rcode, aa, answers, authority} にする。"""
    qid, flags, qd, an, ns, _ar = struct.unpack(">HHHHHH", data[:12])
    offset = 12
    for _ in range(qd):
        _, offset = decode_name(data, offset)
        offset += 4
    sections = []
    for count in (an, ns):
        records = []
        for _ in range(count):
            name, offset = decode_name(data, offset)
            rtype, _cls, ttl, rdlen = struct.unpack(">HHIH", data[offset:offset + 10])
            offset += 10
            records.append({"name": name, "type": NAMES.get(rtype, str(rtype)), "ttl": ttl, "value": _rdata(data, rtype, offset, rdlen)})
            offset += rdlen
        sections.append(records)
    return {"id": qid, "rcode": RCODES.get(flags & 0xF, str(flags & 0xF)), "aa": bool(flags & 0x0400), "answers": sections[0], "authority": sections[1]}


def resolve(name: str, qtype: str, ask, max_cname: int = 8) -> list[dict]:
    """ask(name, qtype) で問い合わせ、CNAME をたどって、最後までの記録を全部返す。"""
    chain = []
    current = name if name.endswith(".") else name + "."
    for _ in range(max_cname + 1):
        result = parse_response(ask(current, qtype))
        if result["rcode"] != "NOERROR":
            raise LookupError(f"{current} {qtype}：{result['rcode']}")
        records = [r for r in result["answers"] if r["name"] == current]
        chain += records
        wanted = [r for r in records if r["type"] == qtype]
        cname = [r for r in records if r["type"] == "CNAME"]
        if wanted or not cname:
            return chain
        current = cname[0]["value"]
    raise LookupError("CNAME が長すぎます")
