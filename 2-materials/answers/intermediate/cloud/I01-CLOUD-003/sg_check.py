"""セキュリティグループと置き場所（サブネットの層）から、だれがだれに届くかを判定し、危ないところを見つける。

構成（arch）の形：
    {"resources": {名前: {"tier": "public"|"app"|"db", "security_group": グループ名, "port": 番号,
                          "entry": 入口なら true, "publicly_accessible": 公開設定}},
     "security_groups": {グループ名: {"inbound": [{"port": 番号, "from": "0.0.0.0/0" または グループ名}]}}}
"""

ANYONE = "0.0.0.0/0"
ADMIN_PORTS = {22, 3389}  # SSH と リモートデスクトップ


def rule_allows(rule, port, source_group):
    """1つの受け入れのルールが、source_group（インターネットなら None）からの port を通すか。"""
    if rule["port"] != port:
        return False
    return rule["from"] == ANYONE or (source_group is not None and rule["from"] == source_group)


def can_reach(arch, src, dst, port):
    """src（"internet" か リソースの名前）から、dst の port に届くかを返す。

    - セキュリティグループは「通してよいもの」だけを書く。どのルールにも合わなければ届かない
    - インターネットからは、公開の層（public）に置いたものにしか、道がない
    """
    target = arch["resources"][dst]
    rules = arch["security_groups"][target["security_group"]]["inbound"]
    if src == "internet":
        if target["tier"] != "public":
            return False
        source_group = None
    else:
        source_group = arch["resources"][src]["security_group"]
    return any(rule_allows(rule, port, source_group) for rule in rules)


def find_risks(arch):
    """危ないところを (リソースの名前, 種類) のリストで返す。名前の順、その中で見つけた順。

    種類：
        "インターネットから直接届く"   入口ではないのに、インターネットから届く
        "管理用のポートを全員に開けている"  22番や3389番を 0.0.0.0/0 に開けている
        "入口ではないのに全員に開けている"  入口ではないのに 0.0.0.0/0 を通すルールがある（今は届かなくても）
        "データベースが公開の設定"       publicly_accessible が true
    """
    risks = []
    for name in sorted(arch["resources"]):
        res = arch["resources"][name]
        rules = arch["security_groups"][res["security_group"]]["inbound"]
        entry = res.get("entry", False)
        if not entry and can_reach(arch, "internet", name, res["port"]):
            risks.append((name, "インターネットから直接届く"))
        if any(r["from"] == ANYONE and r["port"] in ADMIN_PORTS for r in rules):
            risks.append((name, "管理用のポートを全員に開けている"))
        if not entry and any(r["from"] == ANYONE for r in rules):
            risks.append((name, "入口ではないのに全員に開けている"))
        if res.get("publicly_accessible"):
            risks.append((name, "データベースが公開の設定"))
    return risks
