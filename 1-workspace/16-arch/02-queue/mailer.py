"""練習用のメール送信（のつもり）。本当には送らない。

- 1通送るのに 2 秒かかる（Clock を進める）
- 宛先が @invalid で終わると、何度送っても失敗する（宛先の間違い）
- flaky に入れた注文番号は、最初の1回だけ失敗する（一時的な障害）
"""


class MailError(Exception):
    pass


SEND_SECONDS = 2.0


class FakeMailer:
    def __init__(self, clock=None, flaky=(), log=None):
        self.clock = clock
        self.flaky = set(flaky)
        self.sent = []
        self.log = log if log is not None else []

    def send(self, to, subject, order_id=None):
        if self.clock is not None:
            self.clock.advance(SEND_SECONDS)
        self.log.append(("mailer.send", to))
        if to.endswith("@invalid"):
            raise MailError(f"宛先が見つかりません：{to}")
        if order_id in self.flaky:
            self.flaky.discard(order_id)
            raise MailError("メールのサーバーが混んでいます（一時的）")
        self.sent.append((to, subject))
