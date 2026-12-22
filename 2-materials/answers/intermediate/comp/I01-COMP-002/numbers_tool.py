"""16進数・2の補数・浮動小数点・お金の計算を扱う小さな道具。"""

import struct
from decimal import Decimal


def parse_hex(text: str) -> int:
    """"0x1F"・"1f"・"0X1F" を数にする。16進数でなければ ValueError。"""
    t = text.strip().lower()
    if t.startswith("0x"):
        t = t[2:]
    if not t or any(c not in "0123456789abcdef" for c in t):
        raise ValueError(f"16進数ではありません：{text}")
    return int(t, 16)


def to_signed(value: int, bits: int) -> int:
    """bits ビットの符号なしの値を、2の補数として符号つきの数にする。"""
    if not 0 <= value < (1 << bits):
        raise ValueError(f"{value} は {bits} ビットに入りません")
    return value - (1 << bits) if value >= (1 << (bits - 1)) else value


def to_unsigned(n: int, bits: int) -> int:
    """符号つきの数を、bits ビットの2の補数の形（符号なし）にする。"""
    if not -(1 << (bits - 1)) <= n < (1 << (bits - 1)):
        raise ValueError(f"{n} は {bits} ビットの符号つきの数に入りません")
    return n & ((1 << bits) - 1)


def flags(status: int, names: list[str]) -> list[str]:
    """ビットが立っているものの名前を返す（いちばん右のビットが names[0]）。"""
    return [name for i, name in enumerate(names) if status >> i & 1]


def float_parts(x: float) -> dict:
    """64ビットの浮動小数点数（IEEE 754）を、符号・指数・仮数に分ける。"""
    raw = struct.unpack(">Q", struct.pack(">d", x))[0]
    return {
        "sign": raw >> 63,
        "exponent": ((raw >> 52) & 0x7FF) - 1023,
        "mantissa_hex": hex(raw & ((1 << 52) - 1)),
        "hex": f"{raw:016x}",
    }


def money_sum(amounts: list[str]) -> Decimal:
    """お金の文字（"0.1" など）を、誤差なく足す。"""
    return sum((Decimal(a) for a in amounts), Decimal("0"))
