"""練習用のメッセージキュー。AWS SQS の標準キューと同じ考え方で動く（とても小さくしたもの）。

- send(body)：メッセージを入れる（body は文字列）
- receive()：見えているメッセージを1つ取り出す。取り出したメッセージは、visibility_timeout 秒の間、
  ほかのワーカーから見えなくなる。その間に delete しないと、また見えるようになる（再試行される）
- delete(receipt_handle)：処理が終わったメッセージを消す
- 時計（clock）を外から渡せるので、待たずに「30秒後」を試せる
"""

import itertools
import time
from dataclasses import dataclass


@dataclass
class Message:
    message_id: str
    body: str
    receipt_handle: str = ""
    receive_count: int = 0
    visible_at: float = 0.0


class Queue:
    def __init__(self, name, clock=time.monotonic, visibility_timeout=30, log=None):
        self.name = name
        self.clock = clock
        self.visibility_timeout = visibility_timeout
        self.messages = []
        self.log = log if log is not None else []
        self._ids = itertools.count(1)

    def send(self, body):
        if not isinstance(body, str):
            raise TypeError(f"メッセージの body は文字列にしよう（{type(body).__name__} は送れません）。json.dumps を使おう")
        message = Message(f"{self.name}-{next(self._ids)}", body, visible_at=self.clock())
        self.messages.append(message)
        self.log.append((f"{self.name}.send", message.message_id))
        return message.message_id

    def receive(self):
        now = self.clock()
        for message in self.messages:
            if message.visible_at <= now:
                message.receive_count += 1
                message.visible_at = now + self.visibility_timeout
                message.receipt_handle = f"{message.message_id}#{message.receive_count}"
                self.log.append((f"{self.name}.receive", message.message_id))
                return message
        return None

    def delete(self, receipt_handle):
        for message in self.messages:
            if message.receipt_handle == receipt_handle:
                self.messages.remove(message)
                self.log.append((f"{self.name}.delete", message.message_id))
                return True
        return False

    def __len__(self):
        return len(self.messages)
