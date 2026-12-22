"""I01-CLOUD-001-H1 のチェック内容。"""

from helpers import load


def test_1_使えるアドレスの数():
    m = load("vpc_plan")
    for cidr, n in [("10.20.0.0/24", 251), ("10.20.0.0/28", 11), ("10.20.0.0/20", 4091)]:
        assert m.usable_hosts(cidr) == n, f"usable_hosts(\"{cidr}\") は {n} のはずです（AWSは5つ予約する）。今は {m.usable_hosts(cidr)}"


def test_2_サブネットの割り当て():
    m = load("vpc_plan")
    plan = m.make_plan("10.20.0.0/16", ["a", "c"], ["public", "app", "db"])
    assert list(plan) == ["public-a", "public-c", "app-a", "app-c", "db-a", "db-c"], \
        f"名前は「層-ゾーン」で、層の順・その中でゾーンの順にしよう：{list(plan)}"
    assert plan["public-a"] == "10.20.0.0/24" and plan["db-c"] == "10.20.5.0/24", f"小さいアドレスから順に割り当てよう：{plan}"
    small = m.make_plan("10.30.0.0/22", ["a"], ["public", "app"], prefix=26)
    assert small == {"public-a": "10.30.0.0/26", "app-a": "10.30.0.64/26"}, f"prefix=26 の結果が違います：{small}"
    try:
        m.make_plan("10.40.0.0/24", ["a", "c"], ["public", "app", "db"], prefix=26)
    except ValueError:
        pass
    else:
        raise AssertionError("/24 に /26 を6個は作れません。足りないときは ValueError にしよう")


def test_3_設計の問題を見つける():
    m = load("vpc_plan")
    assert m.find_problems("10.20.0.0/16", {"a": "10.20.0.0/24", "b": "10.20.1.0/24"}) == [], "問題がなければ空のリストのはずです"
    cases = [
        ({"x": "10.21.0.0/24"}, "はみ出し"),
        ({"x": "10.20.0.0/29"}, "/16〜/28"),
        ({"x": "10.20.0.0/24", "y": "10.20.0.0/23"}, "重な"),
    ]
    for subnets, word in cases:
        problems = m.find_problems("10.20.0.0/16", subnets)
        assert len(problems) == 1 and word in problems[0], f"{subnets} の問題は「{word}」を含む1つの文のはずです：{problems}"
    many = m.find_problems("10.20.0.0/16", {"a": "10.20.0.0/24", "b": "10.20.0.0/25", "c": "10.20.0.128/25"})
    assert len(many) == 2, f"a と b、a と c の2つの重なりを見つけるはずです：{many}"


def test_4_層ごとの道順():
    m = load("vpc_plan")
    assert m.default_route("public") == "igw", "public の 0.0.0.0/0 は igw（インターネットゲートウェイ）"
    assert m.default_route("app") == "nat", "app の 0.0.0.0/0 は nat（NATゲートウェイ）"
    assert m.default_route("db") is None, "db はインターネットに出さないので None"


def test_5_つなぐネットワークとの重なり():
    m = load("vpc_plan")
    assert m.conflicts_with("10.20.0.0/16", ["192.168.1.0/24", "10.0.0.0/8", "10.20.5.0/24", "172.16.0.0/12"]) == \
        ["10.0.0.0/8", "10.20.5.0/24"], "VPCと重なるネットワークだけを、渡された順に返そう"
