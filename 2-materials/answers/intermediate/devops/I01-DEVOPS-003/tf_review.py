"""Terraformの plan と state（JSON）を読んで、レビューに要ることをまとめる。

使い方:
    python tf_review.py samples/plan.json samples/state.json
"""

import json
import sys
from pathlib import Path

KINDS = ("create", "update", "replace", "delete")


def load_json(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def kind_of(actions: list[str]) -> str:
    """plan の actions を、create・update・replace・delete・no-op のどれかにする。"""
    if "delete" in actions and "create" in actions:
        return "replace"
    if actions == ["create"]:
        return "create"
    if actions == ["delete"]:
        return "delete"
    if actions == ["update"]:
        return "update"
    return "no-op"


def summarize(plan: dict) -> dict:
    """変更の種類ごとの数を返す（no-op と read は数えない）。"""
    counts = dict.fromkeys(KINDS, 0)
    for change in plan.get("resource_changes", []):
        kind = kind_of(change["change"]["actions"])
        if kind in counts:
            counts[kind] += 1
    return counts


def destructive(plan: dict) -> list[str]:
    """消える（作り直しを含む）リソースのアドレスを、名前の順に返す。"""
    return sorted(c["address"] for c in plan.get("resource_changes", [])
                  if kind_of(c["change"]["actions"]) in ("replace", "delete"))


def moves(plan: dict) -> list[tuple[str, str]]:
    """名前が変わったリソースを (前のアドレス, 新しいアドレス) のリストで返す。"""
    return [(c["previous_address"], c["address"]) for c in plan.get("resource_changes", [])
            if c.get("previous_address")]


def state_secrets(state: dict) -> list[str]:
    """state に、値が入ったまま保存されている sensitive な属性を「アドレス.属性」で返す。"""
    found = []
    for resource in state.get("resources", []):
        address = f"{resource['type']}.{resource['name']}"
        if resource.get("module"):
            address = f"{resource['module']}.{address}"
        for instance in resource.get("instances", []):
            attributes = instance.get("attributes", {})
            for path in instance.get("sensitive_attributes", []):
                name = path[0]["value"]
                if attributes.get(name) not in (None, ""):
                    found.append(f"{address}.{name}")
    return sorted(found)


def review(plan: dict, state: dict, allow_destroy: bool = False) -> list[str]:
    """レビューで止めるべきことを、文のリストで返す。なければ空。"""
    problems = []
    gone = destructive(plan)
    if gone and not allow_destroy:
        problems.append(f"消えるリソースがあります：{', '.join(gone)}（よければ allow_destroy で明示する）")
    for address in state_secrets(state):
        problems.append(f"state に秘密が平文で入っています：{address}（state を Git に入れない・置き場所を守る）")
    return problems


if __name__ == "__main__":
    plan, state = load_json(sys.argv[1]), load_json(sys.argv[2])
    counts = summarize(plan)
    print("変更：" + "、".join(f"{k} {v}" for k, v in counts.items()))
    for before, after in moves(plan):
        print(f"名前の変更：{before} → {after}")
    problems = review(plan, state)
    for p in problems:
        print("要確認：" + p)
    sys.exit(1 if problems else 0)
