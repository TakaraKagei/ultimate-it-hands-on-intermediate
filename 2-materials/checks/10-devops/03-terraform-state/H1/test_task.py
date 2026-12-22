"""I01-DEVOPS-003-H1 のチェック内容。"""

import fnmatch
import os
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])


def change(address, actions, previous=None):
    c = {"address": address, "change": {"actions": actions}}
    if previous:
        c["previous_address"] = previous
    return c


PLAN = {"resource_changes": [
    change("aws_s3_bucket.menu", ["no-op"]),
    change("aws_db_instance.main", ["delete", "create"]),
    change("aws_instance.api", ["update"]),
    change("aws_iam_role.app", ["create"]),
    change("aws_iam_role.ci", ["create"]),
    change("aws_sqs_queue.old", ["delete"]),
    change("aws_lb.front", ["create", "delete"], previous="aws_lb.web"),
    change("data.aws_ami.base", ["read"]),
]}

STATE = {"resources": [
    {"type": "random_password", "name": "db", "instances": [{
        "attributes": {"result": "abc", "bcrypt_hash": "$2a$x", "length": 20},
        "sensitive_attributes": [[{"type": "get_attr", "value": "bcrypt_hash"}], [{"type": "get_attr", "value": "result"}]]}]},
    {"type": "local_file", "name": "menu", "instances": [{
        "attributes": {"content": "ブレンド", "sensitive_content": None},
        "sensitive_attributes": [[{"type": "get_attr", "value": "sensitive_content"}]]}]},
    {"module": "module.db", "type": "aws_db_instance", "name": "main", "instances": [{
        "attributes": {"password": "p@ss", "engine": "postgres"},
        "sensitive_attributes": [[{"type": "get_attr", "value": "password"}]]}]},
]}


def test_1_変更の種類を数える():
    m = load("tf_review")
    assert m.summarize(PLAN) == {"create": 2, "update": 1, "replace": 2, "delete": 1}, \
        "delete と create の両方があれば replace（順番はどちらでも）。no-op と read は数えない"
    assert m.summarize({"resource_changes": []}) == {"create": 0, "update": 0, "replace": 0, "delete": 0}, \
        "変更がなくても、4つの種類を 0 で返そう"


def test_2_消えるリソースを見つける():
    m = load("tf_review")
    assert m.destructive(PLAN) == ["aws_db_instance.main", "aws_lb.front", "aws_sqs_queue.old"], \
        "作り直し（replace）と削除（delete）のアドレスを、名前の順に返そう"


def test_3_名前の変更を見つける():
    m = load("tf_review")
    assert m.moves(PLAN) == [("aws_lb.web", "aws_lb.front")], "previous_address があるものを (前, 新) で返そう"


def test_4_stateの中の秘密を見つける():
    m = load("tf_review")
    assert m.state_secrets(STATE) == [
        "module.db.aws_db_instance.main.password",
        "random_password.db.bcrypt_hash",
        "random_password.db.result",
    ], "sensitive_attributes の属性で、値が入っているものを返そう（None や空は除く。module があれば前に付ける。名前の順）"
    problems = m.review(PLAN, STATE)
    assert len(problems) == 4 and "aws_db_instance.main" in problems[0], \
        "review は、消えるリソースの文1つと、秘密ごとの文を返そう"
    assert len(m.review(PLAN, STATE, allow_destroy=True)) == 3, "allow_destroy=True なら、消えるリソースの文は出さない"
    assert m.review({"resource_changes": []}, {"resources": []}) == [], "問題がなければ空のリスト"


def ignored(patterns, path):
    name = path.rstrip("/").split("/")[-1]
    result = False
    for p in patterns:
        negate = p.startswith("!")
        p = p.lstrip("!")
        if p.endswith("/"):
            hit = path.endswith("/") and fnmatch.fnmatch(name, p.rstrip("/"))
        else:
            hit = fnmatch.fnmatch(name, p)
        if hit:
            result = not negate
    return result


def test_5_GitIgnoreでstateを守る():
    path = TARGET / ".gitignore"
    assert path.exists(), ".gitignore がありません"
    patterns = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.strip().startswith("#")]
    for p in ("terraform.tfstate", "terraform.tfstate.backup", "prod.tfvars", ".terraform/"):
        assert ignored(patterns, p), f"{p} を Git に入れないようにしよう"
    for p in (".terraform.lock.hcl", "main.tf", "variables.tf"):
        assert not ignored(patterns, p), f"{p} は Git に入れよう（無視しない）"
