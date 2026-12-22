"""I01-AIML-003-H1 のチェック内容。本物の API は呼ばない（練習用の FakeClient だけを使う）。"""

import csv
import math

from helpers import TARGET, load


def rows_and_labels():
    with open(TARGET / "data" / "inquiries.csv", encoding="utf-8", newline="") as f:
        rows = [{"id": r["id"], "text": r["text"]} for r in csv.DictReader(f)]
    with open(TARGET / "data" / "labels.csv", encoding="utf-8", newline="") as f:
        labels = {r["id"]: r["label"] for r in csv.DictReader(f)}
    return rows, labels


def test_1_依頼の形を作る():
    m = load("classify")
    assert m.CATEGORIES == ["予約", "商品", "苦情", "その他"]
    req = m.build_request("席を予約したい")
    assert req["model"] in m.PRICES, "model は、PRICES に料金を書いたモデルにしよう"
    assert isinstance(req["max_tokens"], int) and req["max_tokens"] >= 256, "max_tokens が小さすぎると、考える途中で切れる"
    user = req["messages"][-1]
    assert user["role"] == "user" and "<inquiry>" in user["content"] and "席を予約したい" in user["content"], \
        "お客さまの文は、<inquiry> タグで囲んで user のメッセージに入れよう"
    assert "席を予約したい" not in req.get("system", ""), "お客さまの文を system に混ぜない"
    fmt = req.get("output_config", {}).get("format", {})
    assert fmt.get("type") == "json_schema", "output_config の format で、JSON の形を指定しよう"
    schema = fmt["schema"]
    assert schema["properties"]["category"].get("enum") == m.CATEGORIES, "category は enum で4つに限ろう"
    assert "category" in schema.get("required", []) and schema.get("additionalProperties") is False
    fake = load("fake_client")
    fake.FakeClient().messages.create(**req)  # 知らない名前が入っていれば TypeError


def test_2_返事を確かめて読む():
    m = load("classify")
    fake = load("fake_client")
    ok = fake.make_response('{"category": "苦情", "reason": "接客への不満"}')
    assert m.parse_reply(ok) == {"category": "苦情", "reason": "接客への不満"}, "thinking のブロックを飛ばし、text のブロックを読もう"
    bad = {
        "max_tokens": fake.make_response('{"category": "苦', stop_reason="max_tokens"),
        "max_tokens（JSON は読めるが、止まった理由が違う）": fake.make_response('{"category": "苦情", "reason": "接"}', stop_reason="max_tokens"),
        "refusal": fake.make_response('{"category": "その他", "reason": ""}', stop_reason="refusal"),
        "schema_enforcement_failed": fake.make_response(None, stop_reason="schema_enforcement_failed"),
        "JSON ではない": fake.make_response("苦情だと思います"),
        "知らないカテゴリ": fake.make_response('{"category": "求人", "reason": "x"}'),
        "text がない": fake.make_response(None),
    }
    for name, response in bad.items():
        try:
            m.parse_reply(response)
        except m.ReplyError:
            continue
        except Exception as e:
            raise AssertionError(f"{name} のとき、{type(e).__name__} ではなく ReplyError にしよう") from None
        raise AssertionError(f"{name} の返事を、そのまま使ってしまっている")


def test_3_料金を計算する():
    m = load("classify")
    fake = load("fake_client")
    usage = fake.Usage(input_tokens=1000, output_tokens=200)
    assert math.isclose(m.cost_usd(usage, "claude-opus-5-6"), 0.008), "入力 1000×$4 と 出力 200×$20 を、100万で割って足す"
    assert math.isclose(m.cost_usd(usage, "claude-haiku-5-5"), 0.0002)
    assert m.PRICES["claude-opus-5-6"] == (4.00, 20.00) and m.PRICES["claude-haiku-5-5"] == (0.10, 0.50)


def test_4_まとめて分類する():
    m = load("classify")
    fake = load("fake_client")
    rows, _ = rows_and_labels()
    client = fake.FakeClient()
    results = m.classify_all(client, rows)
    assert len(client.calls) == 24, "1件につき1回だけ呼ぼう（同じ依頼を何度も送らない）"
    assert [r["id"] for r in results] == [r["id"] for r in rows]
    q21 = results[20]
    assert q21["category"] == "要確認", "最後まで答えていない返事は「要確認」にして、次の件に進もう"
    assert q21["output_tokens"] == client.calls[20]["max_tokens"], "使えなかった返事のトークンも、料金に入る"
    assert sum(r["input_tokens"] for r in results) == 8162 and sum(r["output_tokens"] for r in results) == 3089


def test_5_正解率を出す():
    m = load("classify")
    fake = load("fake_client")
    rows, labels = rows_and_labels()
    results = m.classify_all(fake.FakeClient(), rows)
    assert m.accuracy(results, labels) == (21, 23), "「要確認」は、判定した数にも正解の数にも入れない"
    assert m.accuracy([{"id": "Q01", "category": "予約"}, {"id": "Q02", "category": "要確認"}], labels) == (1, 1)
