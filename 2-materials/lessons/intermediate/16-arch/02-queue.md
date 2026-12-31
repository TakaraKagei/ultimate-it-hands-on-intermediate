---
id: I01-ARCH-002
title: メッセージキューで分ける
level: 中級
area: システム設計
required: true
time_min: 75
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Amazon SQS Developer Guide：Visibility timeout"
    url: "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html"
  - title: "Amazon SQS Developer Guide：Dead-letter queues"
    url: "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html"
  - title: "Amazon SQS Developer Guide：At-least-once delivery"
    url: "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html"
---

# メッセージキューで分ける

## このページでできるようになること

- 時間のかかる処理をキューに入れて、受け付けをすぐ返せる
- ワーカーで、処理してから消す・失敗したら再試行する、を書ける
- 何度も失敗するメッセージを、DLQ（失敗したものの置き場）に分けられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `16-arch/02-queue/queue_lib.py` | 最初からある（練習用のメッセージキュー。SQSと同じ考え方） |
| `16-arch/02-queue/mailer.py` | 最初からある（練習用のメール送信。1通2秒。ときどき失敗する） |
| `16-arch/02-queue/clock.py`・`run_rush.py` | 最初からある（練習用の時計と、ピークの比べ方） |
| `16-arch/02-queue/worker.py` | 自分で作る |

!!! mydiagram "今回作るアーキテクチャ"

    16章の最初に描いた自分の構成図（`16-arch/01-cache/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の「キュー → ワーカー → メール」とDLQのところです
    - 図のワーカーに、送れたら消す・3回失敗したらDLQ、を書きこもう

## 案件の場面

!!! case "Issue #78　「注文ボタンを押すと、くるくるが長い」"

    **山田さんより：**
    注文を確定すると、レシートのメールを送り終わるまで画面が固まります。メールのサーバーが混んでいると、注文そのものがエラーになりました。注文は通っているのに、お客さまにはエラーが出ています。

    **佐倉さん：** 注文の受け付けと、メールの送信を分けよう。受け付けでは「メールを送る」という仕事を**キュー**に入れるだけにして、すぐ返す。送るのは**ワーカー**の役目だ。失敗したら、時間をおいてやり直せばいい。

!!! info "初級の復習"

    キュー（先に入れたものが先に出る）は、初級の「[IT周辺領域を見渡そう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/16-map/01-landscape/)」で作りました。

## まずイメージをつかもう

!!! analogy "例えると"

    メッセージキューは、**厨房の注文票のレール**です。

    - レジの人は、注文票をレールに挟むだけで、次のお客さまに向かえます（受け付けをすぐ返す）
    - 厨房の人（ワーカー）は、レールから1枚取って作ります。作り終わったら、票を捨てます（処理してから消す）
    - 作っている途中で倒れたら、票はレールに戻され、別の人が作ります（見えなくなる時間・再試行）
    - 何度作っても失敗する注文（材料がない）は、店長の机に回します（DLQ）

    **例えが合わないところ：** 本当のキューでは、同じ票が2回届くことがまれにあります。厨房なら「同じ注文を2回作った」で済みますが、システムでは二重の支払いになりかねません。これは次のレッスンで扱います。

```mermaid
flowchart LR
  API["注文の受け付け<br>すぐ返す"] -->|"send"| Q[("キュー<br>receipts")]
  Q -->|"receive"| W["ワーカー<br>メールを送る"]
  W -->|"送れた → delete"| OK["おしまい"]
  W -->|"3回失敗"| DLQ[("DLQ<br>人が調べる")]
```

## 仕組みを知ろう

### 見えなくなる時間（visibility timeout）

ワーカーがメッセージを取り出しても、キューからはすぐに消えません。しばらく**ほかのワーカーから見えなくなる**だけです。

```mermaid
sequenceDiagram
  participant Q as キュー
  participant W as ワーカー
  W->>Q: receive
  Q-->>W: メッセージ（30秒見えなくなる）
  W->>W: メールを送る
  alt 送れた
    W->>Q: delete（消す）
  else 失敗した・ワーカーが止まった
    Note over Q: 30秒たつと、また見える
    W->>Q: receive（2回目）
  end
```

| できごと | どうなるか |
|---|---|
| 処理して`delete`した | 消える（おしまい） |
| 失敗して`delete`しなかった | 見えなくなる時間が過ぎると、また取り出せる（再試行） |
| ワーカーが途中で止まった | 同じく、また取り出せる。仕事はなくならない |

SQSでは、見えなくなる時間は既定で30秒です。処理にかかる時間より長くします。短すぎると、処理の途中で別のワーカーにも渡ってしまいます。

**順番が大事です。** 先に`delete`してから送ると、送る途中でワーカーが止まったとき、メールは送られないまま、仕事が消えてしまいます。**処理してから消します。**

### DLQ：何度も失敗するもの

宛先の間違いのように、何度やり直しても失敗するメッセージがあります。放っておくと、ずっと再試行して、ワーカーの時間を使い続けます。決まった回数（SQSでは`maxReceiveCount`）だけ取り出されたら、**DLQ**に移し、人が調べます。

| 失敗の種類 | 例 | どうする |
|---|---|---|
| 一時的 | メールのサーバーが混んでいる | 時間をおいて再試行すれば、成功する |
| ずっと続く | 宛先の間違い | 何回かで諦めて、DLQへ。人が直す |

!!! info "現場では"

    - キューは、AWSのSQS、Google CloudのPub/Sub、RabbitMQ、Redisを使ったものなどがあります。どれも「受け付けと処理を分ける」考え方は同じです
    - DLQにメッセージが入ったら、監視（12章）で通知します。入ったまま気づかないと、お客さまにメールが届かないままです
    - SQSの標準キューは、同じメッセージを2回以上渡すことがあります（at-least-once）。AWSのドキュメントは、2回処理されても困らない作り（冪等）を勧めています

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ワーカー（Worker） | キューから仕事を取り出して、処理するプログラム |
| <span class="term-star">★</span>DLQ（Dead-letter queue） | 何度も失敗したメッセージを移しておく、別のキュー |
| ☆見えなくなる時間（Visibility timeout） | 取り出したメッセージが、ほかのワーカーから見えなくなる時間 |
| ☆非同期処理（Asynchronous processing） | 頼んだ処理の終わりを待たずに、先に進むやり方 |

!!! question "考えてみよう　`I01-ARCH-002-Q1`"

    キューで分けた後、森店長から質問がありました。「注文の画面に『ご注文を受け付けました。レシートはメールで送ります』と出るけど、メールが届かなかったら、お客さまはどう分かるの？」

    - キューで分けると、お客さまにとって何が変わりますか。良いことと、気をつけることを挙げてください。
    - メールが届かないとき（DLQに入ったとき）、誰が、どうやって気づけばよいですか。

## 自分で書いてみよう　`I01-ARCH-002-H1`

レシートのメールを、キューとワーカーで送る`worker.py`を作ります。

```mermaid
flowchart TD
  E["enqueue_receipt<br>JSON にして send"] --> R["work_once<br>receive"]
  R -->|"なし"| F["False を返す"]
  R --> S["メールを送る"]
  S -->|"成功"| D["delete → True"]
  S -->|"失敗・3回目未満"| K["消さない → True"]
  S -->|"失敗・3回目"| L["DLQ に send<br>→ delete → True"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`worker.py`に、レシートのメール送信を、キューを使って後回しにする関数を書きます。

- `enqueue_receipt`：送る仕事の中身をJSONの文字にして、キューに入れる（メールはまだ送らない）
- `work_once`：キューから仕事を1つ取り出して、メールを送る。送れたら消し、何度も失敗した仕事はDLQ（失敗した仕事の置き場）に移す。失敗しても、プログラムは止めない

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | メッセージの形 | `work_once`で、取り出したメッセージから中身・消すための札・取り出された回数を読む |
| 2 | 失敗しても外へ出さない | `work_once`で、メールを送れなかったときにログを出して`True`を返す |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. メッセージの形

**目的：** `work_once`は、キューから取り出したメッセージの中身（JSONの文字）を読み、送り終わったら札で消し、何回取り出されたかでDLQに移すかを決めます。本物のキューを使わずに試せるように、同じ形のメッセージを自分で作ります。

キューから取り出したメッセージは、3つのものを持っています。`message.body`（中身の文字）・`message.receipt_handle`（消すときの札）・`message.receive_count`（何回取り出されたか）です。ここでは、`types.SimpleNamespace`で、同じ形のものを作って試します（14章03）。

```pycon
>>> import json
>>> from types import SimpleNamespace
>>> body = json.dumps({"type": "receipt", "order_id": "A-1001", "email": "guest@example.com"})
>>> message = SimpleNamespace(body=body, receipt_handle="h-1", receive_count=3)
>>> job = json.loads(message.body)
>>> f"ご注文 {job['order_id']} のレシート"
'ご注文 A-1001 のレシート'
>>> message.receive_count >= 3
True
```

| 行 | すること |
|---|---|
| `body = json.dumps({...})` | 仕事の中身を文字にする（`enqueue_receipt`が入れる形） |
| `message = SimpleNamespace(…)` | キューから取り出したメッセージと同じ形のものを作る |
| `job = json.loads(message.body)` | 中身を辞書に戻す |
| `f"ご注文 {job['order_id']} のレシート"` | メールの件名を作る |
| `message.receive_count >= 3` | 3回以上取り出された（`MAX_ATTEMPTS`以上）なら、DLQに移す |

#### 2. 失敗しても外へ出さない

**目的：** メールのサーバーにつながらなくても、ワーカーのプログラムが止まると、ほかの仕事まで処理できなくなります。`work_once`は、エラーを受け止めてログを出し、外へは出さずに`True`を返します。消さなかった仕事は、あとでもう一度取り出されます。

`try`の中で例外が起きたら、`except`で受け止めて、ログを出して`return True`します。`except`の中で`return`すると、その下の行は動きません。例では、`raise OSError("説明の文")`で、つながらないときのエラー（`OSError`は、OSや通信の失敗を表すエラー）を起こしてみます。

```pycon
>>> def work(fail):
...     try:
...         if fail:
...             raise OSError("メールのサーバーにつながらない")
...     except Exception as e:
...         print("送れなかった：", e)
...         return True
...     print("消す")
...     return True
...
>>> work(False)
消す
True
>>> work(True)
送れなかった： メールのサーバーにつながらない
True
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `16-arch/02-queue/worker.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/16-arch/02-queue
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
touch worker.py
```

<!-- design:16-arch/02-queue/worker.py -->
**`16-arch/02-queue/worker.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`json`と`logging`を読み込み、定数`MAX_ATTEMPTS = 3`を作ります。
2. 関数`enqueue_receipt(queue, order_id, email)`：仕事の中身を辞書にします。`{"type": "receipt", "order_id": …, "email": …}`の形です。`json.dumps`で文字列にして、`queue.send`で入れます。メールはまだ送りません。
3. 関数`work_once(queue, dead_letter, mailer)`：
    - `queue.receive()`で1つ取り出す。`None`なら`False`を返す
    - `json.loads(message.body)`で中身を読み、`mailer.send(email, 件名, order_id)`で送る。件名は`f"ご注文 {order_id} のレシート"`
    - 送れたら、`queue.delete(message.receipt_handle)`で消して、`True`を返す
    - 送れなかったら（例外が起きたら）、警告のログを出す。`message.receive_count`が`MAX_ATTEMPTS`以上なら、`dead_letter.send(message.body)`でDLQに移し、元のキューから消す。どちらの場合も、例外は外へ出さず、`True`を返す
ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="16-arch/02-queue/worker.py（ファイル全体の形）"
"""注文のレシートのメールを、キューとワーカーで送る。"""

import json
import logging

MAX_ATTEMPTS = 3

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def enqueue_receipt(queue, order_id, email):
    """レシートの仕事を、JSON の文字列にしてキューに入れる。"""
    ...  # 自分で書く


def work_once(queue, dead_letter, mailer):
    """メッセージを1つ処理する。処理するものがなければ False を返す。"""
    ...  # 自分で書く
```

<!-- /design -->

できたら、ランチのピーク（30件の注文）で比べます。注文7・14・21は、メールのサーバーが混んでいて最初の1回だけ失敗します。注文25は、メールアドレスの間違いです。

```bash
python run_rush.py
```

```text
その場で送る：受け付けの待ち時間 平均 2.00秒、エラーになった注文 4件、送れたメール 26通
キューで分ける：受け付けの待ち時間 平均 0.01秒、エラーになった注文 0件、送れたメール 29通、DLQ 1件、すべて終わるまで 112秒
```

- その場で送ると、全員が2秒待ちます。メールの失敗が、注文のエラーとしてお客さまに見えます（4件）
- キューで分けると、受け付けは0.01秒です。一時的な失敗（7・14・21）は再試行で送れ、宛先の間違い（25）だけがDLQに入りました
- そのかわり、すべてのメールを送り終わるまでに112秒かかっています。メールは「すぐ」ではなく「少し後」に届きます

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-ARCH-002-H1
```

```text
✅ 1 注文はキューに入れるだけですぐ返す
✅ 2 ワーカーが送って消す
✅ 3 失敗したら消さずに再試行する
✅ 4 何度も失敗したらDLQに移す
✅ 5 送ってから消す

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-ARCH-002-Q2`"

    メールを送るのに、たまに40秒かかることが分かりました。見えなくなる時間は30秒のままです。

    - 何が起きますか。お客さまには、どう見えますか。
    - どう直しますか。見えなくなる時間を長くする以外の対策も考えてください。

## Claudeと答え合わせしよう

```text
I01-ARCH-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 時間のかかる処理はキューに入れて、受け付けをすぐ返す
    - ワーカーは、処理してから消す。失敗したら消さずに、再試行に任せる
    - 何度も失敗するものはDLQに分けて、人が気づけるようにする
    - キューは「少し後に必ずやる」仕組み。すぐの結果が必要な処理には向かない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `TypeError`（body は文字列に） | 辞書を`json.dumps`で文字列にしたか |
| 同じメールが2通届く | 送れた後に`delete`したか。`receipt_handle`を渡したか |
| ワーカーが止まる | 送信の失敗を`try`で受けたか |
| 宛先の間違いを、ずっと再試行する | `receive_count`を見て、DLQに移したか。移した後、元のキューから消したか |

!!! next "次のレベル"

    上級では、順番を守るキュー（FIFO）、再試行の間隔を少しずつ延ばす方法（指数バックオフ）、DLQから戻すやり方、イベント駆動の設計（Pub/Sub）を学びます。
