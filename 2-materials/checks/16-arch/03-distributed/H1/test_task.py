"""I01-ARCH-003-H1 のチェック内容。"""

from helpers import load


def fresh(stock=10):
    mod = load("inventory")
    return mod, mod.Inventory({"beans": stock, "milk": 5})


def test_1_在庫を減らす():
    mod, inv = fresh()
    result = inv.reserve("o1", "beans", 3)
    assert result.get("ok") is True and result.get("left") == 7, "reserve で在庫を減らし、{'ok': True, 'left': 残り} を返そう"
    short = inv.reserve("o2", "beans", 8)
    assert short.get("ok") is False, "在庫が足りないときは、ok を False にしよう"
    assert inv.read("beans")[0] == 7, "在庫が足りないときは、在庫を減らさない"


def test_2_同じ注文が2回届いても1回だけ減らす():
    mod, inv = fresh()
    first = inv.reserve("o1", "beans", 3)
    second = inv.reserve("o1", "beans", 3)
    assert inv.read("beans")[0] == 7, "同じ冪等性キーの注文が2回届いても、在庫は1回だけ減らそう"
    assert second == first, "2回目には、1回目と同じ結果を返そう（アプリは、届かなかった返事の代わりにこれを受け取る）"
    inv.reserve("o2", "beans", 2)
    assert inv.read("beans")[0] == 5, "ちがうキーの注文は、それぞれ減らそう（同じ品物でも、別の注文）"


def test_3_同じキーでちがう注文ならエラー():
    mod, inv = fresh()
    inv.reserve("o1", "beans", 3)
    try:
        inv.reserve("o1", "beans", 5)
    except ValueError:
        pass
    else:
        raise AssertionError("同じキーで中身がちがう注文は、まちがいなので ValueError にしよう（黙って前の結果を返さない）")
    assert inv.read("beans")[0] == 7, "エラーのときは、在庫を変えない"


def test_4_版番号が合うときだけ書きかえる():
    mod, inv = fresh()
    value, version = inv.read("beans")
    assert value == 10, "read は (在庫, 版番号) を返そう"
    assert inv.write("beans", 7, version) is True, "版番号が合うときは、書きかえて True を返そう"
    value2, version2 = inv.read("beans")
    assert value2 == 7 and version2 != version, "書きかえたら、版番号を進めよう"
    assert inv.write("beans", 8, version) is False, "古い版番号での書きかえは、断って False を返そう"
    assert inv.read("beans")[0] == 7, "断ったときは、在庫を変えない"
    inv.reserve("o1", "beans", 1)
    assert inv.read("beans")[1] != version2, "reserve で在庫を減らしたときも、版番号を進めよう"


def test_5_ぶつかったら読み直してやり直す():
    mod, inv = fresh()
    original = inv.write
    calls = {"n": 0}

    def sneaky(item, value, expected_version):
        calls["n"] += 1
        if calls["n"] == 1:  # 読んでから書くまでの間に、別の店舗が3つ売る
            v, ver = inv.read(item)
            original(item, v - 3, ver)
        return original(item, value, expected_version)

    inv.write = sneaky
    mod.adjust(inv, "beans", -2)
    assert inv.read("beans")[0] == 5, "別の店舗とぶつかったら、読み直してやり直そう（10 - 3 - 2 = 5）"

    mod2, inv2 = fresh()
    inv2.write = lambda item, value, expected_version: False
    try:
        mod2.adjust(inv2, "beans", -1)
    except RuntimeError:
        pass
    else:
        raise AssertionError("何度やってもうまくいかないときは、あきらめて RuntimeError にしよう（いつまでも続けない）")
