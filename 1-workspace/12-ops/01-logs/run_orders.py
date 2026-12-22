"""注文を処理して、jsonlog.py のロガーでログを書く（読んで、動かして使う）。

使い方:
    python run_orders.py > app.log
"""

import json
import uuid
from pathlib import Path

from jsonlog import bind, get_logger

log = get_logger("orders")


class PaymentError(Exception):
    pass


def charge(order):
    if order["card"] != "ok":
        raise PaymentError(f"カードが使えません（{order['card']}）")


def handle(order):
    total = sum(item["price"] for item in order["items"])
    if total == 0:
        log.warning("空の注文です", extra={"order_id": order["order_id"]})
        return
    charge(order)
    log.info("注文を受け付けました", extra={"order_id": order["order_id"], "total": total})


for order in json.loads(Path("orders.json").read_text(encoding="utf-8")):
    with bind(request_id=uuid.uuid4().hex[:8], user=order["user"]):
        log.info("注文の処理を始めます", extra={"order_id": order["order_id"]})
        try:
            handle(order)
        except PaymentError as e:
            log.error("決済に失敗しました", extra={"order_id": order["order_id"], "reason": str(e)})
        except Exception:
            log.exception("予期しないエラー", extra={"order_id": order["order_id"]})
