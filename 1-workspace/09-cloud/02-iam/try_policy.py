"""ポリシーで、予約APIのサーバーの操作が許されるかを一覧にする（読んで、動かして使う）。

使い方（09-cloud/02-iam フォルダで）:
    python try_policy.py policies/app_policy.json
    python try_policy.py policies/app_policy.json policies/guardrail.json   # 2つを一緒に付けたとき
"""

import sys

from iam_eval import evaluate, load_policy

CASES = [
    ("s3:GetObject", "arn:aws:s3:::komorebi-menu/images/latte.jpg", "メニューの写真を読む"),
    ("s3:PutObject", "arn:aws:s3:::komorebi-reports/daily/2027-02-14.csv", "日報を書く"),
    ("s3:ListBucket", "arn:aws:s3:::komorebi-reports", "日報の一覧を見る"),
    ("s3:DeleteObject", "arn:aws:s3:::komorebi-reports/daily/2027-02-14.csv", "日報を消す"),
    ("s3:GetObject", "arn:aws:s3:::komorebi-reports/payroll/2027-02.csv", "給与の表を読む"),
    ("s3:GetObject", "arn:aws:s3:::komorebi-customers/list.csv", "お客さまの名簿を読む"),
    ("s3:DeleteBucket", "arn:aws:s3:::komorebi-menu", "メニューのバケットごと消す"),
    ("iam:CreateUser", "arn:aws:iam::123456789012:user/hacker", "新しいユーザーを作る"),
]

policies = [load_policy(p) for p in sys.argv[1:]]
for action, resource, label in CASES:
    print(f"{evaluate(policies, action, resource):13} {label}（{action}）")
