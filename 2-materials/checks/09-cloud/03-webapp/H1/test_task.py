"""I01-CLOUD-003-H1 のチェック内容（届くかの判定・危ないところの発見・直した構成）。"""

import copy
import json

from helpers import TARGET, load

BASE = {
    "resources": {
        "alb": {"tier": "public", "security_group": "sg-alb", "port": 443, "entry": True},
        "app": {"tier": "app", "security_group": "sg-app", "port": 8000},
        "db": {"tier": "db", "security_group": "sg-db", "port": 5432, "publicly_accessible": False},
    },
    "security_groups": {
        "sg-alb": {"inbound": [{"port": 443, "from": "0.0.0.0/0"}]},
        "sg-app": {"inbound": [{"port": 8000, "from": "sg-alb"}]},
        "sg-db": {"inbound": [{"port": 5432, "from": "sg-app"}]},
    },
}


def sg():
    return load("sg_check")


def arch(**changes):
    a = copy.deepcopy(BASE)
    for key, value in changes.items():
        group_or_res, field = key.split("__")
        target = a["security_groups"] if group_or_res.startswith("sg_") else a["resources"]
        name = group_or_res.replace("_", "-")
        target[name][field] = value
    return a


def test_1_グループを指定したルールで届くかを決める():
    m = sg()
    a = arch()
    assert m.can_reach(a, "alb", "app", 8000), "sg-app が sg-alb からの 8000 番を通すので、alb → app は届く"
    assert m.can_reach(a, "app", "db", 5432), "sg-db が sg-app からの 5432 番を通すので、app → db は届く"
    assert not m.can_reach(a, "alb", "db", 5432), "sg-db は sg-app からしか通さないので、alb → db は届かない"
    assert not m.can_reach(a, "alb", "app", 9000), "ポートが違えば、届かない"
    wide = arch(sg_db__inbound=[{"port": 5432, "from": "0.0.0.0/0"}])
    assert m.can_reach(wide, "alb", "db", 5432), "0.0.0.0/0 を通すルールは、だれからでも通す"


def test_2_インターネットからは公開の層にだけ道がある():
    m = sg()
    a = arch()
    assert m.can_reach(a, "internet", "alb", 443), "公開の層の alb は、0.0.0.0/0 の 443 番でインターネットから届く"
    assert not m.can_reach(a, "internet", "app", 8000), "app はインターネットから届かない"
    hidden = arch(sg_db__inbound=[{"port": 5432, "from": "0.0.0.0/0"}])
    assert not m.can_reach(hidden, "internet", "db", 5432), "db の層に置いたものには、ルールが 0.0.0.0/0 でも、インターネットからの道がない"
    exposed = arch(sg_db__inbound=[{"port": 5432, "from": "0.0.0.0/0"}], db__tier="public")
    assert m.can_reach(exposed, "internet", "db", 5432), "公開の層に置き、0.0.0.0/0 を通すと、インターネットから届く"


def test_3_山田さんの構成の危ないところを全部見つける():
    yamada = json.loads((TARGET / "yamada_arch.json").read_text(encoding="utf-8"))
    got = sg().find_risks(yamada)
    want = [
        ("app", "インターネットから直接届く"),
        ("app", "管理用のポートを全員に開けている"),
        ("app", "入口ではないのに全員に開けている"),
        ("db", "インターネットから直接届く"),
        ("db", "入口ではないのに全員に開けている"),
        ("db", "データベースが公開の設定"),
    ]
    missing = [w for w in want if w not in got]
    extra = [g for g in got if g not in want]
    assert not missing, f"見つけられていない危ないところがあります：{missing}"
    assert not extra, f"危なくないものまで挙げています：{extra}"
    assert got == want, "名前の順、その中で「直接届く → 管理用のポート → 全員に開けている → 公開の設定」の順に並べよう"


def test_4_届かなくても開けすぎは見つける():
    m = sg()
    assert m.find_risks(arch()) == [], "問題のない構成では、空のリストを返そう"
    hidden = arch(sg_db__inbound=[{"port": 5432, "from": "0.0.0.0/0"}])
    assert m.find_risks(hidden) == [("db", "入口ではないのに全員に開けている")], "db の層にあって今は届かなくても、0.0.0.0/0 は開けすぎ（設定を1つ間違えると届いてしまう）"
    rdp = arch(sg_app__inbound=[{"port": 8000, "from": "sg-alb"}, {"port": 3389, "from": "0.0.0.0/0"}])
    assert ("app", "管理用のポートを全員に開けている") in m.find_risks(rdp), "3389番（リモートデスクトップ）も、管理用のポート"
    admin_alb = arch(sg_alb__inbound=[{"port": 443, "from": "0.0.0.0/0"}, {"port": 22, "from": "0.0.0.0/0"}])
    assert m.find_risks(admin_alb) == [("alb", "管理用のポートを全員に開けている")], "入口でも、22番を全員に開けるのは危ない。443番を開けるのは入口の役目なので問題なし"


def test_5_直した構成を書く():
    path = TARGET / "arch.json"
    assert path.exists(), "arch.json を作ろう（山田さんの構成を直したもの）"
    try:
        fixed = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise AssertionError(f"arch.json が JSON として読めません：{e}") from None
    m = sg()
    res = fixed.get("resources", {})
    assert {"alb", "app", "db"} <= set(res), "arch.json に、alb・app・db の3つを書こう"
    for src, dst in (("internet", "alb"), ("alb", "app"), ("app", "db")):
        assert m.can_reach(fixed, src, dst, res[dst]["port"]), f"{src} → {dst} が届かなくなっています。お店が動きません"
    for src, dst in (("internet", "app"), ("internet", "db"), ("alb", "db")):
        assert not m.can_reach(fixed, src, dst, res[dst]["port"]), f"{src} → {dst} は届かないようにしよう"
    risks = m.find_risks(fixed)
    assert risks == [], f"危ないところが残っています：{risks}"
    assert res["app"]["tier"] == "app" and res["db"]["tier"] == "db", "app は app の層、db は db の層に置こう"
    groups = fixed["security_groups"]
    assert any(r["from"] == res["alb"]["security_group"] for r in groups[res["app"]["security_group"]]["inbound"]), "app のグループは、alb のグループを名指しして通そう"
    assert any(r["from"] == res["app"]["security_group"] for r in groups[res["db"]["security_group"]]["inbound"]), "db のグループは、app のグループを名指しして通そう"
