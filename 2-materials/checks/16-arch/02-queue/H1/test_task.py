"""I01-ARCH-002-H1 のチェック内容。練習用のキュー・メール・時計で確かめる（待たない）。"""

import json
import logging

from helpers import load


def setup(flaky=()):
    worker = load("worker")
    queue_lib = load("queue_lib")
    mailer_mod = load("mailer")
    clock = load("clock").Clock()
    log = []
    queue = queue_lib.Queue("receipts", clock, log=log)
    dead = queue_lib.Queue("receipts-dlq", clock, log=log)
    mailer = mailer_mod.FakeMailer(clock, flaky, log)
    return worker, queue, dead, mailer, clock, log


def quiet(func, *args):
    logging.disable(logging.CRITICAL)  # 学習者のコードの警告（ログ）を、チェックの表示に混ぜない
    try:
        return func(*args)
    finally:
        logging.disable(logging.NOTSET)


def test_1_注文はキューに入れるだけですぐ返す():
    worker, queue, dead, mailer, clock, log = setup()
    worker.enqueue_receipt(queue, 1, "guest1@example.com")
    assert len(queue) == 1, "enqueue_receipt で、キューに1つ入れよう（queue.send）"
    assert not any(e[0] == "mailer.send" for e in log), "enqueue_receipt では、まだメールを送らない（送るのはワーカー）"
    job = json.loads(queue.messages[0].body)
    assert job.get("order_id") == 1 and job.get("email") == "guest1@example.com", "メッセージに order_id と email を入れよう"


def test_2_ワーカーが送って消す():
    worker, queue, dead, mailer, clock, log = setup()
    worker.enqueue_receipt(queue, 1, "guest1@example.com")
    assert quiet(worker.work_once, queue, dead, mailer) is True, "処理したら True を返そう"
    assert mailer.sent and mailer.sent[0][0] == "guest1@example.com", "取り出したメッセージの宛先に、メールを送ろう"
    assert len(queue) == 0, "送れたら、メッセージを消そう（queue.delete に receipt_handle を渡す）"
    clock.advance(60)
    assert quiet(worker.work_once, queue, dead, mailer) is False, "処理するものがないときは、False を返そう"
    assert len(mailer.sent) == 1, "同じメールを2回送っている"


def test_3_失敗したら消さずに再試行する():
    worker, queue, dead, mailer, clock, log = setup(flaky={7})
    worker.enqueue_receipt(queue, 7, "guest7@example.com")
    try:
        quiet(worker.work_once, queue, dead, mailer)
    except Exception as e:
        raise AssertionError(f"送れなかったとき、work_once がエラー（{type(e).__name__}）で止まる。ワーカーは止まらずに、次へ進もう") from None
    assert len(queue) == 1, "送れなかったメッセージは消さない。時間がたつと、また見えるようになって再試行される"
    assert not dead.messages, "1回の失敗では、まだDLQに移さない（一時的な障害かもしれない）"
    clock.advance(31)
    quiet(worker.work_once, queue, dead, mailer)
    assert len(mailer.sent) == 1 and len(queue) == 0, "見えるようになったら、もう一度送って、送れたら消そう"


def test_4_何度も失敗したらDLQに移す():
    worker, queue, dead, mailer, clock, log = setup()
    worker.enqueue_receipt(queue, 25, "guest25@invalid")
    for _ in range(10):
        if not quiet(worker.work_once, queue, dead, mailer):
            clock.advance(31)
    tries = sum(1 for entry in log if entry[0] == "mailer.send")
    assert len(dead) == 1, "3回失敗したメッセージは、DLQ（dead_letter）に移そう"
    assert len(queue) == 0, "DLQに移したら、元のキューからは消そう。残すと、ずっと再試行してしまう"
    assert tries == 3, f"送ろうとしたのは {tries} 回。3回目の失敗でDLQに移そう（receive_count を使う）"
    assert json.loads(dead.messages[0].body).get("order_id") == 25, "DLQには、元のメッセージの中身を入れよう（人が後で調べる）"


def test_5_送ってから消す():
    worker, queue, dead, mailer, clock, log = setup()
    worker.enqueue_receipt(queue, 1, "guest1@example.com")
    log.clear()
    quiet(worker.work_once, queue, dead, mailer)
    names = [entry[0] for entry in log]
    assert names.index("mailer.send") < names.index("receipts.delete"), (
        "先に消すと、送る途中でワーカーが止まったとき、メールは送られないまま消えてしまう。送ってから消そう"
    )
