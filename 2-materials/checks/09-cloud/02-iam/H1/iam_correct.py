"""IAMのポリシーで、操作が許されるかを判定する（AWSの決まりを簡単にしたもの）。

扱うのは、ユーザーやロールに付けるポリシー（アイデンティティベース）の Effect・Action・Resource だけ。
Condition や NotAction、リソースベースのポリシーなどは扱わない。
"""

import json
import re
from pathlib import Path


def matches(pattern: str, value: str, ignore_case: bool = False) -> bool:
    """pattern（* は何文字でも、? は1文字）が value 全体に当てはまるなら True。"""
    regex = re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".")
    flags = re.IGNORECASE if ignore_case else 0
    return re.fullmatch(regex, value, flags) is not None


def as_list(value) -> list:
    return value if isinstance(value, list) else [value]


def statement_applies(statement: dict, action: str, resource: str) -> bool:
    """文（Statement）が、この操作とリソースに当てはまるなら True。Action は大文字・小文字を区別しない。"""
    action_ok = any(matches(p, action, ignore_case=True) for p in as_list(statement["Action"]))
    resource_ok = any(matches(p, resource) for p in as_list(statement["Resource"]))
    return action_ok and resource_ok


def evaluate(policies: list[dict], action: str, resource: str) -> str:
    """"ExplicitDeny"・"Allow"・"ImplicitDeny" のどれかを返す。

    1. 当てはまる Deny が1つでもあれば ExplicitDeny（Allow があっても負ける）
    2. なければ、当てはまる Allow が1つでもあれば Allow
    3. どちらもなければ ImplicitDeny（何も書いていなければ、許されない）
    """
    statements = [s for p in policies for s in as_list(p["Statement"])]
    applies = [s for s in statements if statement_applies(s, action, resource)]
    if any(s["Effect"] == "Deny" for s in applies):
        return "ExplicitDeny"
    if any(s["Effect"] == "Allow" for s in applies):
        return "Allow"
    return "ImplicitDeny"


def load_policy(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
