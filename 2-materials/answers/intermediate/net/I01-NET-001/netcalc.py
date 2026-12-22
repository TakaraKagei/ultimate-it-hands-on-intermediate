"""IPv4のアドレスとサブネットを、ビットの計算で扱う道具。"""

BITS = 32
ALL = (1 << BITS) - 1


def ip_to_int(text: str) -> int:
    """"192.168.10.5" を 32ビットの数にする。"""
    parts = text.split(".")
    if len(parts) != 4 or not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        raise ValueError(f"IPv4アドレスではありません：{text}")
    n = 0
    for p in parts:
        n = n << 8 | int(p)
    return n


def int_to_ip(n: int) -> str:
    """32ビットの数を "192.168.10.5" にする。"""
    if not 0 <= n <= ALL:
        raise ValueError(f"32ビットに入りません：{n}")
    return ".".join(str(n >> shift & 255) for shift in (24, 16, 8, 0))


def parse_cidr(cidr: str) -> tuple[int, int]:
    """"192.168.10.66/26" を (アドレスの数, プレフィックス長) にする。"""
    address, sep, prefix = cidr.partition("/")
    if not sep or not prefix.isdigit() or not 0 <= int(prefix) <= 32:
        raise ValueError(f"CIDRの書き方ではありません：{cidr}")
    return ip_to_int(address), int(prefix)


def mask_of(prefix: int) -> int:
    """プレフィックス長から、サブネットマスクの数を作る（/26 → 上から26ビットが1）。"""
    return ALL ^ (ALL >> prefix)


def subnet_info(cidr: str) -> dict:
    """ネットワーク・ブロードキャスト・マスク・使える範囲と台数を返す（/1〜/30）。"""
    address, prefix = parse_cidr(cidr)
    if not 1 <= prefix <= 30:
        raise ValueError("このツールは /1〜/30 を扱います")
    mask = mask_of(prefix)
    network = address & mask
    broadcast = network | (ALL ^ mask)
    return {
        "network": int_to_ip(network),
        "broadcast": int_to_ip(broadcast),
        "netmask": int_to_ip(mask),
        "first_host": int_to_ip(network + 1),
        "last_host": int_to_ip(broadcast - 1),
        "hosts": broadcast - network - 1,
    }


def contains(cidr: str, ip: str) -> bool:
    """ip が cidr のネットワークに入っているか。"""
    address, prefix = parse_cidr(cidr)
    mask = mask_of(prefix)
    return ip_to_int(ip) & mask == address & mask


def split(cidr: str, new_prefix: int) -> list[str]:
    """cidr を、new_prefix の大きさのサブネットに、小さいアドレスから順に分ける。"""
    address, prefix = parse_cidr(cidr)
    if address & mask_of(prefix) != address:
        raise ValueError(f"ネットワークのアドレスから書いてください：{cidr}")
    if not prefix <= new_prefix <= 32:
        raise ValueError("new_prefix は、もとのプレフィックス長以上・32以下にしてください")
    size = 1 << (BITS - new_prefix)
    return [f"{int_to_ip(address + i * size)}/{new_prefix}" for i in range(1 << (new_prefix - prefix))]


def lookup(routes: list[dict], dest: str) -> dict | None:
    """宛先に合う経路のうち、いちばん長いプレフィックス（いちばん細かい）ものを返す。"""
    best = None
    for r in routes:
        if contains(r["dest"], dest):
            if best is None or parse_cidr(r["dest"])[1] > parse_cidr(best["dest"])[1]:
                best = r
    return best


def diagnose(devices: list[dict], segments: dict) -> list[dict]:
    """機器の設定の問題を、機器の順に返す。"""
    problems = []
    seen: dict[str, str] = {}
    for d in devices:
        seg = segments[d["segment"]]
        address, prefix = parse_cidr(d["ip"])
        ip = int_to_ip(address)
        seg_prefix = parse_cidr(seg["cidr"])[1]
        info = subnet_info(seg["cidr"])
        found = []
        if not contains(seg["cidr"], ip):
            found.append(f"アドレスが {d['segment']}（{seg['cidr']}）の外")
        elif ip == info["network"]:
            found.append("ネットワークのアドレスを使っている")
        elif ip == info["broadcast"]:
            found.append("ブロードキャストのアドレスを使っている")
        if prefix != seg_prefix:
            found.append(f"プレフィックス長が /{prefix}（正しくは /{seg_prefix}）")
        if not contains(d["ip"], d["gateway"]):
            found.append(f"ゲートウェイ {d['gateway']} が、自分のネットワークの外")
        if ip in seen:
            found.append(f"{seen[ip]} とアドレスが重なっている")
        seen.setdefault(ip, d["name"])
        problems += [{"device": d["name"], "problem": p} for p in found]
    return problems
