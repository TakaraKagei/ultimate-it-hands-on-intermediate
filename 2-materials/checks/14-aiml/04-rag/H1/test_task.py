"""I01-AIML-004-H1 のチェック内容。本物の API は呼ばない。"""

import csv
import math

from helpers import TARGET, load


def data(name):
    with open(TARGET / "data" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_1_文字の組に分ける():
    m = load("rag")
    assert m.ngrams("さくらラテ") == ["さく", "くら", "らラ", "ラテ"]
    assert m.ngrams("ＷｉＦｉ 無料！") == ["wi", "if", "fi", "i無", "無料"], "全角・半角と大文字・小文字をそろえ、空白や記号を除こう"
    assert m.ngrams("あ") == []


def test_2_文書をベクトルにする():
    m = load("rag")
    index = m.build_index(data("docs.csv"))
    assert len(index["vectors"]) == 20
    assert len(index["idf"]) == 486, "見出し（title）と本文（text）を、空白でつないで使おう"
    assert index["idf"]["ます"] < index["idf"]["ラテ"], "多くの文書に出る組ほど、idf を小さくしよう"
    for v in index["vectors"]:
        assert math.isclose(math.sqrt(sum(x * x for x in v.values())), 1.0), "ベクトルの長さを1にそろえよう"
    assert "ゾウ" not in m.vectorize("ゾウのラテ", index["idf"]), "idf にない組は使わない"


def test_3_コサイン類似度():
    m = load("rag")
    assert math.isclose(m.cosine({"a": 1.0}, {"a": 3.0}), 1.0), "向きが同じなら1"
    assert m.cosine({"a": 1.0}, {"b": 1.0}) == 0.0
    assert math.isclose(m.cosine({"a": 1.0, "b": 1.0}, {"a": 1.0}), 1 / math.sqrt(2))
    assert m.cosine({}, {"a": 1.0}) == 0.0, "空のベクトルでも、0で割らないようにしよう"


def test_4_近い文書を探す():
    m = load("rag")
    index = m.build_index(data("docs.csv"))
    top = m.search(index, "20人で貸し切りにしたいです", 3)
    assert [i for i, _ in top][0] == "D09" and len(top) == 3
    assert math.isclose(top[0][1], 0.60, abs_tol=0.01), f"類似度が違う：{top[0][1]:.2f}"
    assert top[0][1] >= top[1][1] >= top[2][1], "類似度の大きい順に並べよう"
    assert len(m.search(index, "さくらラテ", 5)) == 5
    assert math.isclose(m.hit_rate(index, data("questions.csv"), 3), 10 / 13), "上位3件に正解が入ったのは13問中10問のはず"


def test_5_資料つきの依頼を作る():
    m = load("rag")
    docs = data("docs.csv")
    req = m.build_request("PayPayは使えますか", [docs[10], docs[2]])
    assert set(req) <= {"model", "max_tokens", "system", "messages", "output_config"}
    content = req["messages"][-1]["content"]
    assert '<document id="D11">' in content and '<document id="D03">' in content, "文書は id 付きの <document> タグで囲もう"
    assert content.index("D11") < content.index("D03"), "探した順に並べよう"
    assert "<question>" in content and "PayPayは使えますか" in content
    assert "PayPay" not in req["system"], "質問を system に混ぜない"
    assert m.NOT_FOUND in req["system"], "資料に答えがないときの答え方を、system に書こう"
