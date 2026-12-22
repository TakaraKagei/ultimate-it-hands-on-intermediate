"""I01-COMP-003-H1 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, load

EXPORTS = TARGET / "exports"
TEXT = "日付,商品\n2027-03-01,季節のタルト～苺～\n"


def test_1_改行を数える():
    m = load("textcheck")
    assert m.count_newlines(b"a\r\nb\nc\rd\r\n") == {"CRLF": 2, "LF": 1, "CR": 1}, "CRLF の中の LF・CR は、LF・CR として数えない"
    assert m.newline_kind(b"a\r\nb\r\n") == "CRLF" and m.newline_kind(b"a\nb\n") == "LF" and m.newline_kind(b"a\rb\r") == "CR"
    assert m.newline_kind(b"a\r\nb\n") == "mixed" and m.newline_kind(b"abc") == "none"


def test_2_文字コードを推測する():
    m = load("textcheck")
    assert m.guess_encoding(TEXT.encode("utf-8-sig")) == "utf-8-sig", "BOM（EF BB BF）があれば utf-8-sig"
    assert m.guess_encoding(TEXT.encode("utf-8")) == "utf-8"
    assert m.guess_encoding(b"date,item\n") == "utf-8", "英数字だけなら UTF-8 として読める"
    assert m.guess_encoding(TEXT.encode("cp932")) == "cp932", "UTF-8で読めず、cp932で読めれば cp932"
    assert m.guess_encoding(TEXT.encode("utf-8") + "苺\n".encode("cp932")) == "unknown", "どちらでも読めなければ unknown"


def test_3_読めない行を見つける():
    m = load("textcheck")
    data = "1行目\n2行目\n".encode() + "3行目\n".encode("cp932") + "4行目\n".encode()
    assert m.bad_lines(data, "utf-8") == [3], "行番号は1から数える"
    assert m.bad_lines(TEXT.encode(), "utf-8") == []


def test_4_UTF8とLFにそろえる():
    m = load("textcheck")
    for enc, nl in (("utf-8-sig", "\r\n"), ("cp932", "\r\n"), ("utf-8", "\r"), ("utf-8", "\n")):
        got = m.to_text(TEXT.replace("\n", nl).encode(enc))
        assert got == TEXT, f"{enc}・{nl!r} のファイルを、BOMなし・LF の文字にそろえよう（{got[:12]!r}…）"
    try:
        m.to_text(TEXT.encode() + "苺\n".encode("cp932"))
    except ValueError:
        pass
    else:
        raise AssertionError("文字コードが分からないときは ValueError にしよう（勝手に読まない）")


def test_5_exportsフォルダを調べる():
    m = load("textcheck")
    got = {p.name: m.inspect(p) for p in sorted(EXPORTS.glob("*.csv"))}
    want = {
        "broken.csv": ("unknown", "LF", 4, [3]),
        "excel_saved.csv": ("utf-8-sig", "CRLF", 3, []),
        "mixed_newlines.csv": ("utf-8", "mixed", 3, []),
        "pos_export.csv": ("cp932", "CRLF", 5, [1, 2, 3, 4, 5]),
        "reserve_export.csv": ("utf-8", "LF", 3, []),
    }
    for name, (enc, nl, lines, bad) in want.items():
        info = got[name]
        assert info["file"] == name
        assert (info["encoding"], info["newline"], info["lines"], info["bad_utf8_lines"]) == (enc, nl, lines, bad), f"{name} の結果：{info}"
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "empty.csv"
        p.write_bytes(b"")
        assert m.inspect(p)["newline"] == "none" and m.inspect(p)["lines"] == 0
