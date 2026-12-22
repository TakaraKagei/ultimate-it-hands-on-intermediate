"""注文のレシートのメールを、キューとワーカーで送る。

注文の受け付けでは、キューに入れるだけにして、すぐ返す。
ワーカーが取り出して送り、送れたら消す。失敗したら消さずに、見えるようになるのを待って再試行する。
何度も失敗するメッセージは、DLQ（失敗したものの置き場）に移して、人が調べる。
"""

import json
import logging

MAX_ATTEMPTS = 3

log = logging.getLogger(__name__)


def enqueue_receipt(queue, order_id, email):
    """レシートの仕事を、JSON の文字列にしてキューに入れる。"""
    body = json.dumps({"type": "receipt", "order_id": order_id, "email": email})
    return queue.send(body)


def work_once(queue, dead_letter, mailer):
    """メッセージを1つ処理する。処理するものがなければ False を返す。"""
    message = queue.receive()
    if message is None:
        return False
    job = json.loads(message.body)
    try:
        mailer.send(job["email"], f"ご注文 {job['order_id']} のレシート", job["order_id"])
    except Exception as e:
        log.warning("送れませんでした（%s 回目）：%s", message.receive_count, e)
        if message.receive_count >= MAX_ATTEMPTS:
            dead_letter.send(message.body)
            queue.delete(message.receipt_handle)
        return True
    queue.delete(message.receipt_handle)
    return True
