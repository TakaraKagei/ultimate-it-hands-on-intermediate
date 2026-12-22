"""SSHの公開鍵・known_hosts・authorized_keys を調べる道具。

使い方（11-sec/02-ssh フォルダで）:
    python ssh_tools.py
"""

import base64
import binascii
import hashlib
import struct
from pathlib import Path


def parse_public_key(line: str) -> tuple[str, bytes, str]:
    """「種類 base64 コメント」の1行を、(種類, 鍵のバイト列, コメント) にする。

    鍵のバイト列の先頭には、種類の名前が入っている。それが行の種類と違えば ValueError。
    """
    parts = line.strip().split(maxsplit=2)
    if len(parts) < 2:
        raise ValueError("公開鍵の行は「種類 base64 コメント」の形です")
    key_type, b64 = parts[0], parts[1]
    comment = parts[2] if len(parts) == 3 else ""
    try:
        blob = base64.b64decode(b64, validate=True)
    except binascii.Error:
        raise ValueError("base64 の部分が壊れています") from None
    if len(blob) < 4:
        raise ValueError("鍵のデータが短すぎます")
    (length,) = struct.unpack(">I", blob[:4])
    if blob[4:4 + length].decode("ascii", "replace") != key_type:
        raise ValueError(f"行の種類（{key_type}）と、鍵の中の種類が違います")
    return key_type, blob, comment


def fingerprint(line: str) -> str:
    """ssh-keygen -lf と同じ形の指紋（SHA256:…）を返す。"""
    _, blob, _ = parse_public_key(line)
    digest = hashlib.sha256(blob).digest()
    return "SHA256:" + base64.b64encode(digest).decode().rstrip("=")


def check_host(known_hosts: str, host: str, key_line: str) -> str:
    """サーバーの鍵を known_hosts と比べ、"known"・"changed"・"unknown" のどれかを返す。

    host は "komorebi-prod" や "[203.0.113.10]:2222" の形。
    known_hosts の1行目は「ホスト名,ホスト名 種類 base64」。# の行とハッシュ化した行（|1|…）は見ない。
    """
    key_type, blob, _ = parse_public_key(key_line)
    seen_other = False
    for line in known_hosts.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "|")):
            continue
        hosts, rest = line.split(maxsplit=1)
        if host not in hosts.split(","):
            continue
        k_type, k_blob, _ = parse_public_key(rest)
        if k_type != key_type:
            continue
        if k_blob == blob:
            return "known"
        seen_other = True
    return "changed" if seen_other else "unknown"


def audit_authorized_keys(text: str, revoked: list[str]) -> list[str]:
    """authorized_keys の問題を、「N行目：…」の文のリストで返す。

    revoked は、もう使わせない鍵の指紋のリスト。
    """
    problems, seen = [], {}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            fp = fingerprint(line)
            comment = parse_public_key(line)[2]
        except ValueError as e:
            problems.append(f"{number}行目：読めない鍵です（{e}）")
            continue
        if fp in revoked:
            problems.append(f"{number}行目：使わせない鍵が残っています（{comment or fp}）")
        if not comment:
            problems.append(f"{number}行目：コメントがなく、だれの鍵か分かりません（{fp}）")
        if fp in seen:
            problems.append(f"{number}行目：{seen[fp]}行目と同じ鍵です")
        else:
            seen[fp] = number
    return problems


if __name__ == "__main__":
    keys = Path("keys")
    known = (keys / "known_hosts").read_text(encoding="utf-8")
    for name in ("host_key_today.pub", "host_key_suspicious.pub"):
        line = (keys / name).read_text(encoding="utf-8")
        print(f"{name}：{fingerprint(line)} → {check_host(known, '[203.0.113.10]:2222', line)}")
    revoked = [fingerprint((keys / "revoked_sato.pub").read_text(encoding="utf-8"))]
    for problem in audit_authorized_keys((keys / "authorized_keys").read_text(encoding="utf-8"), revoked):
        print(problem)
