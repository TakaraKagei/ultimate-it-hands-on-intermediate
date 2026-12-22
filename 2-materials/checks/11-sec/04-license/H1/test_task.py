"""I01-SEC-004-H1 のチェック内容。"""

import json
import os
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def policy():
    return json.loads((TARGET / "policy.json").read_text(encoding="utf-8"))


def deps(name):
    return json.loads((TARGET / name).read_text(encoding="utf-8"))


def dep(expr=None, lic="", classifiers=(), name="x"):
    return {"name": name, "version": "1.0", "license_expression": expr, "license": lic, "classifiers": list(classifiers)}


def test_1_ライセンスを読み取る():
    m, p = load("license_check"), policy()
    mit = "License :: OSI Approved :: MIT License"
    cases = [
        (dep("Apache-2.0 OR BSD-2-Clause"), "Apache-2.0 OR BSD-2-Clause", "license_expression を最初に使おう"),
        (dep(None, "MPL-2.0", ["License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)"]), "MPL-2.0", "license が SPDX の識別子なら使おう"),
        (dep(None, "", [mit]), "MIT", "classifier_map で置きかえよう"),
        (dep(None, "BSD license (see license.txt)", ["License :: OSI Approved :: BSD License"]), "UNKNOWN", "どのBSDか分からないものは UNKNOWN"),
        (dep(None, "Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License"), "UNKNOWN", "自由な文は UNKNOWN"),
        (dep(None, "", [mit, "License :: OSI Approved :: Apache Software License"]), "UNKNOWN", "置きかえた結果が2つ以上なら UNKNOWN"),
    ]
    for d, expected, why in cases:
        assert m.license_of(d, p) == expected, why


def test_2_式を判定する():
    m, p = load("license_check"), policy()
    cases = [
        ("MIT", "allowed"), ("MPL-2.0", "review"), ("AGPL-3.0-only", "forbidden"), ("UNKNOWN", "unknown"),
        ("WTFPL", "unknown"), ("Apache-2.0 OR BSD-2-Clause", "allowed"), ("GPL-3.0-only OR MIT", "allowed"),
        ("MIT AND LGPL-3.0-only", "review"), ("MIT AND AGPL-3.0-only", "forbidden"),
        ("AGPL-3.0-only OR MIT AND MPL-2.0", "review"), ("(MIT OR GPL-3.0-only)", "unknown"),
    ]
    for expr, expected in cases:
        assert m.verdict(expr, p) == expected, \
            f"verdict(\"{expr}\") は {expected} のはずです（OR はよいほう、AND は厳しいほう、AND が先にまとまる。かっこは unknown）"


def test_3_人が確かめた結果を使う():
    m, p = load("license_check"), policy()
    reviewed = {"x": {"license": "BSD-3-Clause"}}
    assert m.license_of(dep(None, "", ["License :: OSI Approved :: BSD License"]), p, reviewed) == "BSD-3-Clause", \
        "reviewed に名前があれば、その license を最初に使おう"
    assert m.license_of(dep("MIT", name="y"), p, reviewed) == "MIT", "reviewed にない名前は、ふだんどおり"


def test_4_一覧を厳しい順に並べる():
    m, p = load("license_check"), policy()
    rows = m.report(deps("deps.json") + deps("candidates.json"), p)
    assert all(set(r) >= {"name", "version", "license", "verdict"} for r in rows), "name・version・license・verdict を入れよう"
    order = [r["verdict"] for r in rows]
    rank = {"forbidden": 0, "unknown": 1, "review": 2, "allowed": 3}
    assert order == sorted(order, key=rank.get), "forbidden → unknown → review → allowed の順に並べよう"
    names = [r["name"] for r in rows if r["verdict"] == "allowed"]
    assert names == sorted(names, key=str.lower), "同じ判定の中は、名前の順（大文字・小文字を区別しない）"
    got = {r["name"]: r["verdict"] for r in rows}
    assert got["fpdf2"] == "review" and got["certifi"] == "review" and got["pymupdf"] == "unknown"


def test_5_確かめた記録():
    m, p = load("license_check"), policy()
    path = TARGET / "reviewed.json"
    assert path.exists(), "reviewed.json がありません"
    reviewed = json.loads(path.read_text(encoding="utf-8"))
    entry = reviewed.get("Jinja2")
    assert entry, "Jinja2 を確かめた結果を、reviewed.json に書こう（名前は deps.json と同じ Jinja2）"
    assert entry.get("license") == "BSD-3-Clause", "Jinja2 の LICENSE.txt の条項の数を数えて、SPDX の識別子で書こう"
    assert entry.get("checked_by") and len(entry.get("how", "")) >= 10, "だれが（checked_by）、どうやって確かめたか（how）も書こう"
    rows = {r["name"]: r["verdict"] for r in m.report(deps("deps.json"), p, reviewed)}
    assert rows["Jinja2"] == "allowed"
