"""山田さんの設計案（yamada_plan.json）を、自分で書いた vpc_plan.py で点検する（読んで、動かして使う）。

使い方（09-cloud/01-vpc フォルダで）:
    python review_plan.py
"""

import json
from pathlib import Path

import vpc_plan

plan = json.loads((Path(__file__).resolve().parent / "yamada_plan.json").read_text(encoding="utf-8"))
print(f"VPC：{plan['vpc']}")
for problem in vpc_plan.find_problems(plan["vpc"], plan["subnets"]):
    print("問題：", problem)
for cidr in vpc_plan.conflicts_with(plan["vpc"], plan["office_lan"]):
    print("問題：お店の社内LAN", cidr, "とVPCが重なっています（つなげなくなります）")
