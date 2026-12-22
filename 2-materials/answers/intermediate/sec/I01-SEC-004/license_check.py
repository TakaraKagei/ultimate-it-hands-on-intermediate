"""依存ライブラリのライセンスを、会社の決まり（policy.json）と照らし合わせる。

使い方（11-sec/04-license フォルダで）:
    python license_check.py deps.json candidates.json

reviewed.json があれば、人が確かめたライセンスを先に使う。
"""

import json
import sys
from pathlib import Path

RANK = {"allowed": 0, "review": 1, "unknown": 2, "forbidden": 3}


def known_ids(policy: dict) -> set[str]:
    return set(policy["allowed"]) | set(policy["review"]) | set(policy["forbidden"])


def license_of(dep: dict, policy: dict, reviewed: dict | None = None) -> str:
    """ライセンスを SPDX の書き方で返す。分からなければ "UNKNOWN"。

    0. reviewed（人が確かめた結果）に名前があれば、その license
    1. license_expression があれば、それ
    2. license が、決まりにある SPDX の識別子そのものなら、それ
    3. classifiers のうち classifier_map で置きかえられるものが、ちょうど1つなら、それ
    """
    if reviewed and dep["name"] in reviewed:
        return reviewed[dep["name"]]["license"]
    if dep.get("license_expression"):
        return dep["license_expression"]
    if dep.get("license", "").strip() in known_ids(policy):
        return dep["license"].strip()
    mapped = {policy["classifier_map"][c] for c in dep.get("classifiers", []) if c in policy["classifier_map"]}
    if len(mapped) == 1:
        return mapped.pop()
    return "UNKNOWN"


def verdict_of_id(license_id: str, policy: dict) -> str:
    for kind in ("allowed", "review", "forbidden"):
        if license_id in policy[kind]:
            return kind
    return "unknown"


def verdict(expression: str, policy: dict) -> str:
    """SPDX の式（OR・AND。かっこは使わない）を判定する。

    AND は OR より先にまとめる。OR はどれか1つを選べるので、いちばんよいもの。
    AND は全部を守るので、いちばん厳しいもの。
    """
    if "(" in expression or ")" in expression:
        return "unknown"  # かっこのある式は、人が確かめる
    best = None
    for choice in expression.split(" OR "):
        worst = max((verdict_of_id(i.strip(), policy) for i in choice.split(" AND ")), key=RANK.get)
        if best is None or RANK[worst] < RANK[best]:
            best = worst
    return best


def report(deps: list[dict], policy: dict, reviewed: dict | None = None) -> list[dict]:
    """名前・版・ライセンス・判定の一覧を、厳しい順（同じなら名前の順）に返す。"""
    rows = []
    for dep in deps:
        lic = license_of(dep, policy, reviewed)
        rows.append({"name": dep["name"], "version": dep["version"], "license": lic, "verdict": verdict(lic, policy)})
    return sorted(rows, key=lambda r: (-RANK[r["verdict"]], r["name"].lower()))


if __name__ == "__main__":
    policy = json.loads(Path("policy.json").read_text(encoding="utf-8"))
    deps = [d for path in sys.argv[1:] for d in json.loads(Path(path).read_text(encoding="utf-8"))]
    reviewed_path = Path("reviewed.json")
    reviewed = json.loads(reviewed_path.read_text(encoding="utf-8")) if reviewed_path.exists() else {}
    rows = report(deps, policy, reviewed)
    for r in rows:
        print(f"{r['verdict']:9} {r['name']:18} {r['version']:8} {r['license']}")
    sys.exit(1 if any(r["verdict"] != "allowed" for r in rows) else 0)
