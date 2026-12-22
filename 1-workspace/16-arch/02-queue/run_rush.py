"""ランチのピーク（30件の注文）で、注文の受け付けとレシートのメールを、2つのやり方で比べる。

    python run_rush.py

- その場で送る：注文の受け付けの中で、メールを送る。送り終わるまで、お客さまは待つ
- キューで分ける：注文の受け付けではキューに入れるだけ。ワーカーが後で送る
注文7・14・21は、メールのサーバーが一時的に混んでいて、最初の1回だけ失敗する。
注文25のお客さまは、メールアドレスを間違えている（@invalid）。
"""

import logging

import worker
from clock import Clock
from mailer import FakeMailer, MailError
from queue_lib import Queue

ORDERS = 30
FLAKY = {7, 14, 21}


def email_for(order_id):
    return "guest25@invalid" if order_id == 25 else f"guest{order_id}@example.com"


def inline():
    clock = Clock()
    mailer = FakeMailer(clock, FLAKY)
    waits, errors = [], 0
    for order_id in range(1, ORDERS + 1):
        start = clock()
        try:
            mailer.send(email_for(order_id), f"ご注文 {order_id} のレシート", order_id)
        except MailError:
            errors += 1  # お客さまの画面にはエラーが出る
        waits.append(clock() - start)
    print(f"その場で送る：受け付けの待ち時間 平均 {sum(waits) / len(waits):.2f}秒、"
          f"エラーになった注文 {errors}件、送れたメール {len(mailer.sent)}通")


def queued():
    clock = Clock()
    queue = Queue("receipts", clock)
    dead = Queue("receipts-dlq", clock)
    mailer = FakeMailer(clock, FLAKY)
    waits = []
    for order_id in range(1, ORDERS + 1):
        start = clock()
        worker.enqueue_receipt(queue, order_id, email_for(order_id))
        clock.advance(0.01)  # キューに入れるのにかかる時間（のつもり）
        waits.append(clock() - start)
    rounds = 0
    while len(queue) and rounds < 1000:
        if not worker.work_once(queue, dead, mailer):
            clock.advance(1)  # 見えるメッセージがないので、1秒待つ
        rounds += 1
    print(f"キューで分ける：受け付けの待ち時間 平均 {sum(waits) / len(waits):.2f}秒、"
          f"エラーになった注文 0件、送れたメール {len(mailer.sent)}通、"
          f"DLQ {len(dead)}件、すべて終わるまで {clock():.0f}秒")


if __name__ == "__main__":
    logging.disable(logging.WARNING)
    inline()
    queued()
