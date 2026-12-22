"""こもれび珈琲のクラウドのネットワーク（VPC）を設計し、点検する。"""

import ipaddress

RESERVED = 5           # AWSは、サブネットごとに5つのアドレスを予約する（最初の4つと最後の1つ）
SMALLEST_PREFIX = 28   # サブネットは /16 〜 /28
LARGEST_PREFIX = 16


def usable_hosts(cidr: str) -> int:
    """サブネットで、サーバーなどに使えるアドレスの数を返す（AWSの決まり）。"""
    return ipaddress.ip_network(cidr).num_addresses - RESERVED


def make_plan(vpc_cidr: str, zones: list[str], tiers: list[str], prefix: int = 24) -> dict[str, str]:
    """VPCを prefix の大きさのサブネットに分け、「層-ゾーン」の名前を付けて返す。

    層の順、その中でゾーンの順に、小さいアドレスから割り当てる。
    例：{"public-a": "10.20.0.0/24", "public-c": "10.20.1.0/24", "app-a": "10.20.2.0/24", ...}
    """
    vpc = ipaddress.ip_network(vpc_cidr)
    names = [f"{tier}-{zone}" for tier in tiers for zone in zones]
    blocks = vpc.subnets(new_prefix=prefix)
    plan = {}
    for name in names:
        try:
            plan[name] = str(next(blocks))
        except StopIteration:
            raise ValueError(f"{vpc_cidr} に /{prefix} のサブネットを {len(names)} 個は作れません") from None
    return plan


def find_problems(vpc_cidr: str, subnets: dict[str, str]) -> list[str]:
    """サブネットの設計の問題を、見つけた順に文で返す。問題がなければ空のリスト。

    調べること：VPCの外にはみ出していないか、大きさが /16〜/28 か、ほかのサブネットと重なっていないか。
    """
    vpc = ipaddress.ip_network(vpc_cidr)
    problems = []
    nets = {name: ipaddress.ip_network(cidr) for name, cidr in subnets.items()}
    for name, net in nets.items():
        if not net.subnet_of(vpc):
            problems.append(f"{name}（{net}）は、VPC（{vpc}）の外にはみ出しています")
        if not LARGEST_PREFIX <= net.prefixlen <= SMALLEST_PREFIX:
            problems.append(f"{name}（{net}）の大きさは、/16〜/28 にしてください")
    names = list(nets)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if nets[a].overlaps(nets[b]):
                problems.append(f"{a}（{nets[a]}）と {b}（{nets[b]}）が重なっています")
    return problems


def default_route(tier: str) -> str | None:
    """層ごとの、インターネット向け（0.0.0.0/0）の行き先を返す。

    public → "igw"（インターネットゲートウェイ）、app → "nat"（NATゲートウェイ）、db → None（外に出さない）
    """
    return {"public": "igw", "app": "nat", "db": None}[tier]


def conflicts_with(vpc_cidr: str, other_cidrs: list[str]) -> list[str]:
    """つなぐ予定のほかのネットワーク（お店の社内LANなど）のうち、VPCと重なるものを返す。"""
    vpc = ipaddress.ip_network(vpc_cidr)
    return [c for c in other_cidrs if vpc.overlaps(ipaddress.ip_network(c))]


if __name__ == "__main__":
    plan = make_plan("10.20.0.0/16", ["a", "c"], ["public", "app", "db"])
    for name, cidr in plan.items():
        tier = name.split("-")[0]
        print(f"{name:10} {cidr:16} 使える数 {usable_hosts(cidr):4}  0.0.0.0/0 → {default_route(tier)}")
    print("問題：", find_problems("10.20.0.0/16", plan) or "なし")
    print("社内LANと重なる：", conflicts_with("10.20.0.0/16", ["192.168.1.0/24", "10.0.0.0/8"]))
