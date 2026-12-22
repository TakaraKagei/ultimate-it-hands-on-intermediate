"""ファイルの文字コードと改行コードを調べる道具。

文字コードは、ファイルの中に書いていないので、「読めるかどうか」で推測する。
"""

from pathlib import Path

BOM = b"\xef\xbb\xbf"


def count_newlines(data: bytes) -> dict:
    """CRLF・LF だけ・CR だけ、の数を数える。"""
    crlf = data.count(b"\r\n")
    return {"CRLF": crlf, "LF": data.count(b"\n") - crlf, "CR": data.count(b"\r") - crlf}


def newline_kind(data: bytes) -> str:
    """"CRLF"・"LF"・"CR"・"mixed"（まざっている）・"none"（改行がない）のどれか。"""
    used = [kind for kind, n in count_newlines(data).items() if n]
    if not used:
        return "none"
    return used[0] if len(used) == 1 else "mixed"


def _decodes(data: bytes, encoding: str) -> bool:
    try:
        data.decode(encoding)
    except UnicodeDecodeError:
        return False
    return True


def guess_encoding(data: bytes) -> str:
    """"utf-8-sig"（BOMつき）・"utf-8"・"cp932"・"unknown" のどれか。"""
    if data.startswith(BOM):
        return "utf-8-sig" if _decodes(data, "utf-8-sig") else "unknown"
    for encoding in ("utf-8", "cp932"):
        if _decodes(data, encoding):
            return encoding
    return "unknown"


def bad_lines(data: bytes, encoding: str) -> list[int]:
    """その文字コードで読めない行の番号（1から）を返す。"""
    return [i for i, line in enumerate(data.split(b"\n"), start=1) if not _decodes(line, encoding)]


def to_text(data: bytes) -> str:
    """推測した文字コードで読み、BOMを除き、改行を LF にそろえる。分からなければ ValueError。"""
    encoding = guess_encoding(data)
    if encoding == "unknown":
        raise ValueError(f"文字コードが分かりません（UTF-8で読めない行：{bad_lines(data, 'utf-8')}）")
    return data.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")


def inspect(path) -> dict:
    """1つのファイルを調べた結果をまとめる。"""
    path = Path(path)
    data = path.read_bytes()
    encoding = guess_encoding(data)
    lines = len(data.decode(encoding).splitlines()) if encoding != "unknown" else len(data.splitlines())
    return {
        "file": path.name,
        "encoding": encoding,
        "newline": newline_kind(data),
        "lines": lines,
        "bad_utf8_lines": bad_lines(data, "utf-8"),
    }
