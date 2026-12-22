"""I01-CAP-005-H1 のチェック内容。クラウドは使わず、見積もりの計算と計画書を確かめる。"""

from helpers import TARGET, load

PRICING = {"items": {
    "cpu": {"unit_price": 0.5, "free": 100},
    "db": {"unit_price": 3.0, "free": 0},
    "egress": {"unit_price": 18.0, "free": 1},
}}


def cost():
    return load("cost", TARGET / "deploy")


def test_1_無料の量を引いて見積もる():
    c = cost()
    result = c.estimate(PRICING, {"cpu": 300, "db": 10, "egress": 3})
    assert result["items"] == {"cpu": 100.0, "db": 30.0, "egress": 36.0}, f"項目ごとの費用は、（使う量 - 無料の量）× 単価 にしよう：{result['items']}"
    assert result["total"] == 166, f"合計は 166 円のはずですが、{result['total']} でした"
    small = c.estimate(PRICING, {"cpu": 50, "egress": 0.5})
    assert small["items"]["cpu"] == 0 and small["items"]["egress"] == 0, "無料の量より少なければ、0 円にしよう（マイナスにしない）"
    assert small["items"]["db"] == 0, "使う量に書いていない項目は、0 として計算しよう"


def test_2_合計を切り上げて抜けを防ぐ():
    c = cost()
    assert c.estimate(PRICING, {"cpu": 101})["total"] == 1, "合計の端数は切り上げよう（0.5 円 → 1 円）。見積もりは少なめに出さない"
    try:
        c.estimate(PRICING, {"cpu": 10, "gpu": 5})
    except ValueError:
        pass
    else:
        raise AssertionError("値段の分からない項目（gpu）があるときは、ValueError にしよう。黙って 0 円にすると、見積もりから抜け落ちる")


def test_3_予算の知らせを決める():
    c = cost()
    assert c.alerts(1000, 3000) == [], "予算の 50% に届かなければ、知らせはなし（[]）"
    assert c.alerts(1500, 3000) == [50], "ちょうど 50% になったら、[50] を返そう"
    assert c.alerts(2700, 3000) == [50, 90], "90% を超えたら、[50, 90]"
    assert c.alerts(3600, 3000) == [50, 90, 100], "予算を超えたら、[50, 90, 100]"


def test_4_月末の見込みを出す():
    c = cost()
    assert c.forecast(1400, day=12, days_in_month=30) == 3500, "12日で 1400 円なら、30日で 3500 円の見込み"
    assert c.forecast(1000, day=3, days_in_month=31) == 10334, "見込みも、端数は切り上げよう"
    try:
        c.forecast(100, day=0, days_in_month=30)
    except (ValueError, ZeroDivisionError) as e:
        assert isinstance(e, ValueError), "day が 0 のときは、ZeroDivisionError ではなく、分かる ValueError にしよう"
    else:
        raise AssertionError("day が 0 のときは、ValueError にしよう")


def test_5_公開の計画を書く():
    path = TARGET / "deploy" / "plan.md"
    assert path.exists(), "17-cap/app/deploy/plan.md を作ろう"
    text = path.read_text(encoding="utf-8")
    parts, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:]
            parts[current] = ""
        elif current:
            parts[current] += line + "\n"

    def body(word):
        found = [v for k, v in parts.items() if word in k]
        assert found and found[0].strip(), f"plan.md に、「{word}」の見出し（## ）と中身を書こう"
        return found[0]

    body("構成")
    data = body("データ")
    assert "バックアップ" in data, "データの置き場所に、バックアップのしかたを書こう"
    assert "消え" in data, "データの置き場所に、コンテナのファイルが消えることへの対策を書こう"
    assert "HTTPS" in body("HTTPS"), "HTTPS の見出しの下に、HTTPS で公開することを書こう"
    money = body("予算")
    assert "%" in money or "％" in money, "費用と予算に、知らせを出す線（50%・90%・100% など）を書こう"
    assert "止め" in money, "予算の知らせは、使うのを止めてくれない。そのとき誰が何をするかを書こう"
    body("監視")
    assert "削除" in body("片付け"), "片付けの手順に、何を削除するかを書こう（消し忘れると費用がかかり続ける）"
