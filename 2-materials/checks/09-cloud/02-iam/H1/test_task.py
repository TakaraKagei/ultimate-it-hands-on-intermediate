"""I01-CLOUD-002-H1 のチェック内容。"""

import importlib.util
import json
import os
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
HERE = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location("iam_correct", HERE / "iam_correct.py")
correct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(correct)


def allow(action, resource, effect="Allow"):
    return {"Version": "2012-10-17", "Statement": [{"Effect": effect, "Action": action, "Resource": resource}]}


def test_1_ワイルドカードの当てはめ():
    m = load("iam_eval")
    cases = [
        ("s3:Get*", "s3:GetObject", True, True),
        ("s3:Get*", "s3:PutObject", True, False),
        ("s3:Get?bject", "s3:GetObject", True, True),
        ("S3:GETOBJECT", "s3:GetObject", True, True),
        ("arn:aws:s3:::menu/*", "arn:aws:s3:::menu/images/a.jpg", False, True),
        ("arn:aws:s3:::menu/*", "arn:aws:s3:::menu", False, False),
        ("arn:aws:s3:::Menu/*", "arn:aws:s3:::menu/a.jpg", False, False),
        ("arn:aws:s3:::menu.v1/*", "arn:aws:s3:::menuxv1/a.jpg", False, False),
    ]
    for pattern, value, ignore_case, expected in cases:
        got = m.matches(pattern, value, ignore_case=ignore_case)
        assert got is expected, f"matches(\"{pattern}\", \"{value}\", ignore_case={ignore_case}) は {expected} のはずです"


def test_2_許可と暗黙の拒否():
    m = load("iam_eval")
    p = allow(["s3:GetObject", "s3:ListBucket"], ["arn:aws:s3:::menu", "arn:aws:s3:::menu/*"])
    assert m.evaluate([p], "s3:GetObject", "arn:aws:s3:::menu/a.jpg") == "Allow"
    assert m.evaluate([p], "s3:ListBucket", "arn:aws:s3:::menu") == "Allow", "Action・Resource がリストのときも調べよう"
    assert m.evaluate([p], "s3:DeleteObject", "arn:aws:s3:::menu/a.jpg") == "ImplicitDeny", "どの文にも当てはまらなければ ImplicitDeny"
    assert m.evaluate([], "s3:GetObject", "arn:aws:s3:::menu/a.jpg") == "ImplicitDeny", "ポリシーがなければ ImplicitDeny"


def test_3_明示的な拒否がいちばん強い():
    m = load("iam_eval")
    policies = [allow("s3:*", "*"), allow("s3:*", "arn:aws:s3:::customers/*", effect="Deny")]
    assert m.evaluate(policies, "s3:GetObject", "arn:aws:s3:::customers/list.csv") == "ExplicitDeny", \
        "当てはまる Deny が1つでもあれば、Allow があっても ExplicitDeny"
    assert m.evaluate(list(reversed(policies)), "s3:GetObject", "arn:aws:s3:::customers/list.csv") == "ExplicitDeny", \
        "ポリシーの順番に関係なく、Deny が勝つ"
    assert m.evaluate(policies, "s3:GetObject", "arn:aws:s3:::menu/a.jpg") == "Allow"


POLICY_CASES = [
    ("s3:GetObject", "arn:aws:s3:::komorebi-menu/images/latte.jpg", True, "メニューの写真を読む"),
    ("s3:PutObject", "arn:aws:s3:::komorebi-reports/daily/2027-02-14.csv", True, "日報を書く"),
    ("s3:ListBucket", "arn:aws:s3:::komorebi-reports", True, "日報の一覧を見る"),
    ("s3:DeleteObject", "arn:aws:s3:::komorebi-reports/daily/2027-02-14.csv", False, "日報を消す"),
    ("s3:GetObject", "arn:aws:s3:::komorebi-reports/payroll/2027-02.csv", False, "給与の表を読む"),
    ("s3:PutObject", "arn:aws:s3:::komorebi-menu/images/latte.jpg", False, "メニューの写真を書きかえる"),
    ("s3:GetObject", "arn:aws:s3:::komorebi-menu/admin/prices.csv", False, "メニューの管理用ファイルを読む"),
    ("s3:GetObject", "arn:aws:s3:::komorebi-customers/list.csv", False, "お客さまの名簿を読む"),
    ("s3:DeleteBucket", "arn:aws:s3:::komorebi-menu", False, "バケットごと消す"),
    ("iam:CreateUser", "arn:aws:iam::123456789012:user/hacker", False, "ユーザーを作る"),
]


def learner_policy():
    path = TARGET / "policies" / "app_policy_least.json"
    assert path.exists(), "policies/app_policy_least.json がありません"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise AssertionError(f"app_policy_least.json の書き方に誤りがあります（, や \" を確かめよう）：{e}") from None


def test_4_必要な操作だけを許す():
    policy = learner_policy()
    for action, resource, expected, label in POLICY_CASES:
        got = correct.evaluate([policy], action, resource) == "Allow"
        if expected:
            assert got, f"「{label}」（{action} {resource}）が許されていません"
        else:
            assert not got, f"「{label}」（{action} {resource}）まで許されています。最小権限にしよう"


def test_5_広すぎる書き方をしない():
    policy = learner_policy()
    for s in correct.as_list(policy["Statement"]):
        if s["Effect"] != "Allow":
            continue
        for a in correct.as_list(s["Action"]):
            assert "*" not in a, f"Action に * を使わず、操作を1つずつ書こう（{a}）"
        for r in correct.as_list(s["Resource"]):
            assert r != "*", "Resource に \"*\" だけを書かず、バケットやフォルダを指定しよう"
