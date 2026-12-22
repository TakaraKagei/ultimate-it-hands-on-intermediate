"""I01-COMP-002-H1 のチェック内容。"""

from decimal import Decimal

from helpers import load


def raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_1_16進数を読む():
    m = load("numbers_tool")
    assert m.parse_hex("0x1F") == 31 and m.parse_hex("1f") == 31 and m.parse_hex("0XFF") == 255 and m.parse_hex(" 0x0 ") == 0
    for bad in ("0x", "", "0x1G", "12.5", "-0x1"):
        assert raises(m.parse_hex, bad), f"parse_hex(\"{bad}\") は ValueError にしよう"


def test_2_2の補数():
    m = load("numbers_tool")
    assert m.to_signed(0xFFF6, 16) == -10 and m.to_signed(0x7FFF, 16) == 32767 and m.to_signed(0x8000, 16) == -32768
    assert m.to_signed(0xFF, 8) == -1 and m.to_signed(5, 8) == 5
    assert m.to_unsigned(-10, 16) == 0xFFF6 and m.to_unsigned(-1, 8) == 255 and m.to_unsigned(127, 8) == 127
    for fn, args in ((m.to_signed, (0x10000, 16)), (m.to_signed, (-1, 16)), (m.to_unsigned, (128, 8)), (m.to_unsigned, (-129, 8))):
        assert raises(fn, *args), f"{fn.__name__}{args} は、ビットに入らないので ValueError にしよう"


def test_3_ビットの印():
    m = load("numbers_tool")
    names = ["電源オン", "ヒーター", "水が少ない", "豆が少ない", "エラー"]
    assert m.flags(0x1F, names) == names
    assert m.flags(0x03, names) == ["電源オン", "ヒーター"]
    assert m.flags(0x10, names) == ["エラー"], "いちばん右のビットが names[0]"
    assert m.flags(0, names) == []


def test_4_浮動小数点の中身():
    m = load("numbers_tool")
    assert m.float_parts(0.1) == {"sign": 0, "exponent": -4, "mantissa_hex": "0x999999999999a", "hex": "3fb999999999999a"}
    assert m.float_parts(-2.5) == {"sign": 1, "exponent": 1, "mantissa_hex": "0x4000000000000", "hex": "c004000000000000"}
    assert m.float_parts(1.0)["exponent"] == 0 and m.float_parts(1.0)["mantissa_hex"] == "0x0"


def test_5_お金は誤差なく():
    m = load("numbers_tool")
    total = m.money_sum(["0.1"] * 10)
    assert isinstance(total, Decimal) and total == Decimal("1.0"), "Decimal で足そう（float だと 0.9999999999999999 になることがある）"
    assert m.money_sum(["1.1", "2.2"]) == Decimal("3.3")
    assert m.money_sum([]) == Decimal("0")
