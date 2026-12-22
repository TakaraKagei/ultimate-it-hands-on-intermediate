"""TCPの接続を調べる道具：tcpdump の記録を読み、接続ごとに何が起きたかをまとめる。"""

import re
import socket

LINE = re.compile(
    r"^\s*(?P<h>\d+):(?P<m>\d+):(?P<s>\d+\.\d+) IP (?P<src>[\d.]+)\.(?P<sport>\d+) > (?P<dst>[\d.]+)\.(?P<dport>\d+): "
    r"Flags \[(?P<flags>[^\]]*)\].*?length (?P<length>\d+)"
)


def parse_line(line: str) -> dict | None:
    """tcpdump -nn -ttttt の1行を {time, src, dst, flags, length} にする。形が違えば None。"""
    m = LINE.match(line)
    if not m:
        return None
    return {
        "time": int(m["h"]) * 3600 + int(m["m"]) * 60 + float(m["s"]),
        "src": f"{m['src']}:{m['sport']}",
        "dst": f"{m['dst']}:{m['dport']}",
        "flags": m["flags"],
        "length": int(m["length"]),
    }


def connections(lines: list[str]) -> list[list[dict]]:
    """パケットを、接続（2つの端の組）ごとに分ける。最初に出てきた順。"""
    groups: dict[frozenset, list[dict]] = {}
    for line in lines:
        p = parse_line(line)
        if p:
            groups.setdefault(frozenset((p["src"], p["dst"])), []).append(p)
    return list(groups.values())


def describe(packets: list[dict]) -> dict:
    """1つの接続で起きたことをまとめる。最初に SYN を送った側を client とする。"""
    first = packets[0]
    client, server = first["src"], first["dst"]
    side = lambda p: "client" if p["src"] == client else "server"  # noqa: E731
    flags = [(side(p), p["flags"]) for p in packets]
    handshake = flags[:3] == [("client", "S"), ("server", "S."), ("client", ".")]
    data = {"client": 0, "server": 0}
    for p in packets:
        data[side(p)] += p["length"]
    closed_by = None
    result = "open"
    for who, f in flags:
        if "R" in f:
            result = "refused" if not handshake else f"reset_by_{who}"
            closed_by = who
            break
        if "F" in f:
            result, closed_by = "closed", who
            break
    if not handshake and result == "open" and all(f == "S" for _, f in flags):
        result = "timeout"
    gaps = [b["time"] - a["time"] for a, b in zip(packets, packets[1:])]
    return {
        "client": client,
        "server": server,
        "handshake": handshake,
        "result": result,
        "closed_by": closed_by,
        "syn_retries": sum(1 for who, f in flags if who == "client" and f == "S") - 1,
        "bytes": data,
        "longest_idle": round(max(gaps), 3) if gaps else 0.0,
    }


def probe(host: str, port: int, timeout: float = 1.0) -> str:
    """つながるか試す。"open"・"refused"・"timeout" のどれか。"""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "open"
    except ConnectionRefusedError:
        return "refused"
    except TimeoutError:
        return "timeout"
