"""予約APIの決済の部分（山田さんのPR #78）。"""

import os

PAYMENT_API_KEY = "kpay_live_8f3k2m9q7w1x5c4v6b0n2z7a"  # こもれび決済の本番用の鍵
DATABASE_URL = os.environ["DATABASE_URL"]


def charge(amount):
    headers = {"Authorization": f"Bearer {PAYMENT_API_KEY}"}
    return headers, amount
