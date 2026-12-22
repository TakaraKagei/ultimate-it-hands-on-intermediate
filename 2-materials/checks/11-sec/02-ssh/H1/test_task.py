"""I01-SEC-002-H1 のチェック内容。"""

import base64
import os
import shutil
import subprocess
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
KEYS = TARGET / "keys"
HOST = "[203.0.113.10]:2222"


def key(name):
    return (KEYS / name).read_text(encoding="utf-8").strip()


def test_1_公開鍵を読む():
    m = load("ssh_tools")
    line = key("host_key_today.pub")
    key_type, blob, comment = m.parse_public_key(line)
    assert (key_type, comment) == ("ssh-ed25519", "prod-host"), "(種類, バイト列, コメント) を返そう"
    assert isinstance(blob, bytes) and blob[4:15] == b"ssh-ed25519", "2つ目は、base64 を戻したバイト列にしよう"
    assert m.parse_public_key(line.rsplit(" ", 1)[0])[2] == "", "コメントがなければ空の文字列にしよう"
    rsa_blob = base64.b64encode(b"\x00\x00\x00\x07ssh-rsa" + b"\x00" * 20).decode()
    for bad in ("ssh-ed25519", "ssh-ed25519 %%%%", f"ssh-ed25519 {rsa_blob} x"):
        try:
            m.parse_public_key(bad)
        except ValueError:
            continue
        raise AssertionError(f"「{bad[:30]}…」は ValueError にしよう（形・base64・中の種類を確かめる）")


def test_2_指紋を計算する():
    m = load("ssh_tools")
    expected = {
        "host_key_today.pub": "SHA256:+f10UinjhDjV6GSMeGmrX+HMRN9R/ZW5+YWYOiU4jTo",
        "host_key_suspicious.pub": "SHA256:evW6D2Ek/2zHCVLijL5niZ60s3HwiuzplUlZk54FqUI",
    }
    for name, fp in expected.items():
        assert m.fingerprint(key(name)) == fp, f"{name} の指紋が違います（sha256 → base64 → 最後の = を取る）"
    if shutil.which("ssh-keygen"):
        out = subprocess.run(["ssh-keygen", "-lf", str(KEYS / "revoked_sato.pub")], capture_output=True, text=True).stdout
        assert m.fingerprint(key("revoked_sato.pub")) == out.split()[1], "ssh-keygen -lf の結果と同じになるようにしよう"


def test_3_サーバーの鍵を確かめる():
    m = load("ssh_tools")
    known = (KEYS / "known_hosts").read_text(encoding="utf-8")
    assert m.check_host(known, HOST, key("host_key_today.pub")) == "known"
    assert m.check_host(known, "komorebi-prod", key("host_key_today.pub")) == "known", "カンマで並んだ別の名前でも探そう"
    assert m.check_host(known, HOST, key("host_key_suspicious.pub")) == "changed", "同じホストに違う鍵があれば changed"
    assert m.check_host(known, "203.0.113.99", key("host_key_today.pub")) == "unknown", "ホストがなければ unknown"
    assert m.check_host("|1|abc=|def= " + key("host_key_today.pub") + "\n", HOST, key("host_key_today.pub")) == "unknown", \
        "ハッシュ化した行（|1| で始まる）は見ないでおこう"


def test_4_ログインを許す鍵の点検():
    m = load("ssh_tools")
    revoked = [m.fingerprint(key("revoked_sato.pub"))]
    problems = m.audit_authorized_keys((KEYS / "authorized_keys").read_text(encoding="utf-8"), revoked)
    joined = "\n".join(problems)
    assert len(problems) == 3, f"問題は3つのはずです（今は {len(problems)} 個）：\n{joined}"
    assert problems[0].startswith("4行目") and "sato-retired" in problems[0], "使わせない鍵（4行目）を見つけよう"
    assert problems[1].startswith("5行目"), "コメントのない鍵（5行目）を見つけよう"
    assert problems[2].startswith("7行目") and "2行目" in problems[2], "7行目が2行目と同じ鍵であることを見つけよう"
    assert m.audit_authorized_keys("ssh-ed25519 %%%%\n", [])[0].startswith("1行目"), "読めない行も、問題として返そう"


def ssh_options():
    path = TARGET / "config"
    assert path.exists(), "config がありません"
    if shutil.which("ssh"):
        out = subprocess.run(["ssh", "-G", "-F", str(path), "komorebi-prod"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        assert out.returncode == 0, f"config を ssh が読めません：{out.stderr.strip()}"
        opts = {}
        for line in out.stdout.splitlines():
            k, _, v = line.partition(" ")
            opts.setdefault(k, v)
        return opts
    opts, active = {}, False  # ssh がないときは、簡単に読む
    for line in path.read_text(encoding="utf-8").splitlines():
        words = line.split()
        if not words or words[0].startswith("#"):
            continue
        if words[0].lower() == "host":
            active = "komorebi-prod" in words[1:]
        elif active:
            opts.setdefault(words[0].lower(), " ".join(words[1:]).lower())
    return opts


def test_5_SSHの設定ファイル():
    o = ssh_options()
    assert o.get("hostname") == "203.0.113.10", "HostName を 203.0.113.10 にしよう"
    assert o.get("user") == "deploy" and o.get("port") == "2222", "User deploy・Port 2222 にしよう"
    assert o.get("identityfile") == "~/.ssh/id_komorebi", "IdentityFile を ~/.ssh/id_komorebi にしよう"
    assert o.get("identitiesonly") == "yes", "IdentitiesOnly yes で、ほかの鍵を試さないようにしよう"
    assert o.get("passwordauthentication") == "no", "PasswordAuthentication no にしよう"
    assert o.get("stricthostkeychecking") in ("yes", "true"), "StrictHostKeyChecking yes にしよう"
