---
id: I01-ARCH-003
title: 分散システムの難しさ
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
  - title: "Amazon Builders' Library：Making retries safe with idempotent APIs"
    url: "https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/"
  - title: "Stripe API Reference：Idempotent requests"
    url: "https://docs.stripe.com/api/idempotent_requests"
  - title: "SQLAlchemy Docs：Configuring a Version Counter"
    url: "https://docs.sqlalchemy.org/en/20/orm/versioning.html"
  - title: "Amazon SQS Developer Guide：DeleteMessage"
    url: "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_DeleteMessage.html"
---

# 分散システムの難しさ

## このページでできるようになること

- 返事が届かないときの再送で、二重に処理されない仕組み（冪等性キー）を作れる
- 時刻ではなく版番号で、同時の書きかえを見分けられる
- ぶつかったら読み直してやり直す、を書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `16-arch/03-distributed/run_sync.py` | 最初からある（再送と、時計のずれの2つを試す） |
| `16-arch/03-distributed/inventory.py` | 自分で作る |

!!! mydiagram "今回作るアーキテクチャ"

    16章の最初に描いた自分の構成図（`16-arch/01-cache/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の注文APIの「冪等性キー」と、在庫の書きかえの守りです
    - 図に、2つの店舗とネットのお店が、同じ在庫を書きかえる矢印を描き足そう

## 案件の場面

!!! case "Issue #82　「桜の豆の在庫が合わない」"

    **北村さんより：**
    限定の桜の豆を、2つの店舗とネットで売っています。閉店後に数えると、システムの在庫が、本当の数より少ない日と多い日がありました。

    **佐倉さん：** 原因は2つありそうだ。
    1つ目は**再送**。電波の悪い所で注文すると、在庫は減ったのに返事が届かず、アプリがもう一度送る。在庫が2回減るんだ。
    2つ目は**同時の書きかえ**。2つの店舗が同じ在庫を読んで、それぞれ書きかえると、片方の売上が消える。しかも、店舗のパソコンの時計はぴったり同じではない。「新しい時刻のほうを残す」と、本当は後の書きかえが消えることもある。

!!! info "初級の復習"

    分散システム（何台ものコンピュータが協力して動く仕組み）は、初級の「[IT周辺領域を見渡そう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/16-map/01-landscape/)」で地図に載せました。

## まずイメージをつかもう

!!! analogy "例えると"

    **冪等性キー**は、**注文票の番号**です。

    - 同じ番号の注文票が2枚届いたら、厨房は「これはさっき作った」と分かります。2回作らず、「もうできています」と答えます

    **版番号**は、**共有のノートのページの通し番号**です。

    - 「12ページを見て書いたメモ」を持ってきた人に対して、ノートがもう13ページに進んでいたら、「その間に誰かが書いたので、もう一度見てから書いてください」と返します
    - 腕時計の時刻で「新しいほうが勝ち」にすると、腕時計が遅れている人の、本当は後のメモが負けてしまいます

    **例えが合わないところ：** 本当のシステムでは、「届いていない」のか「届いたが返事が消えた」のかを、送った側は見分けられません。だから、送る側ではなく、受ける側で二重を防ぎます。

```mermaid
sequenceDiagram
  participant App as アプリ
  participant API as 在庫のAPI
  App->>API: 注文 order-3（豆1つ）
  API->>API: 在庫を減らす
  API--xApp: 返事（途中で消える）
  App->>API: もう一度 order-3
  API->>API: order-3 は処理済み
  API-->>App: 前と同じ返事（減らさない）
```

## 仕組みを知ろう

### ネットワークでは、3つのことが区別できない

送った側から見ると、次の3つは、どれも「返事が来ない」です。

| 本当に起きたこと | 受けた側の在庫 | もう一度送ると |
|---|---|---|
| 注文が届かなかった | 減っていない | 1回減る（正しい） |
| 届いて減ったが、返事が消えた | 減っている | もう1回減る（二重） |
| 届いたが、処理に時間がかかっている | これから減る | もう1回減る（二重） |

前のレッスンのキューも同じで、SQSの標準キューは同じメッセージを2回渡すことがあります。だから「何回届いても、結果は1回分」という性質（**冪等性**）を、受ける側に持たせます。

### 冪等性キー

アプリが注文ごとに一意のキー（例：`order-3`）を付けて送ります。受ける側は、キーと結果を覚えておきます。

```mermaid
flowchart TD
  R["reserve(key, 品物, 数)"] --> K{"key を<br>覚えている？"}
  K -->|"はい・中身も同じ"| SAME["前と同じ結果を返す<br>（在庫は変えない）"]
  K -->|"はい・中身がちがう"| ERR["ValueError<br>（キーの使いまちがい）"]
  K -->|"いいえ"| DO["在庫を減らす<br>key と結果を覚える"]
```

- AWSのBuilders' Libraryでは、呼ぶ側が一意のリクエストIDを付けるやり方を、好ましい方法として紹介しています
- 決済サービスのStripeは、同じキーで中身のちがうリクエストをエラーにします。キーは24時間以上たつと消され、その後は新しいリクエストとして扱われます

### 時刻ではなく、版番号で比べる

コンピュータの時計は、少しずつずれます。ネットワークで時刻を合わせても（NTP）、何台ものコンピュータの時計が、ぴったり同じになるとは限りません。時刻で「新しいほうを残す」と、時計の遅れた店舗の、本当は後の書きかえが消えます。

そこで、データに**版番号**を付けます。

```mermaid
sequenceDiagram
  participant A as A店
  participant DB as 在庫（10, 版1）
  participant B as B店
  A->>DB: read → 10, 版1
  B->>DB: read → 10, 版1
  A->>DB: write 7（版1のはず）
  DB-->>A: OK → 7, 版2
  B->>DB: write 8（版1のはず）
  DB-->>B: 断る（もう版2）
  B->>DB: read → 7, 版2
  B->>DB: write 5（版2のはず）
  DB-->>B: OK → 5, 版3
```

「読んだときの版のままなら書きかえる。変わっていたら断る」やり方を、**楽観的ロック**と言います。7章で使ったSQLAlchemyにも、`version_id_col`で同じことをする機能があります。版が合わないと、`StaleDataError`になります。

!!! info "現場では"

    - 冪等性キーとその結果は、データベースに保存します。注文を処理するのと同じトランザクションで保存すると、「処理したのにキーを覚えていない」ことを防げます
    - 在庫を「7に書きかえる」より「3減らす」のほうが、ぶつかりにくい場面もあります。SQLの`UPDATE … SET stock = stock - 3 WHERE stock >= 3`は、データベースの中で読みと書きを一度に行います
    - 時刻は、記録や表示には使えます。どちらが先かの判断に使うときは、時計のずれを考えます

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>冪等性（Idempotency） | 同じ操作を何回行っても、1回行ったときと同じ結果になる性質 |
| <span class="term-star">★</span>冪等性キー（Idempotency key） | 同じリクエストかどうかを見分けるために、呼ぶ側が付ける一意の値 |
| <span class="term-star">★</span>楽観的ロック（Optimistic locking） | 版番号を比べて、読んだ後にほかの書きかえがあったら、書きかえを断るやり方 |
| ☆時計のずれ（Clock skew） | コンピュータごとに、時計の時刻が少しずつちがうこと |

!!! question "考えてみよう　`I01-ARCH-003-Q1`"

    山田さんは「再送で二重になるなら、アプリが再送しなければいい」と言いました。

    - 再送をやめると、何が起きますか。お客さまには、どう見えますか。
    - 冪等性キーは、アプリが注文ボタンを押した時に作るのと、送るたびに作るのと、どちらが正しいですか。理由も答えてください。

## 自分で書いてみよう　`I01-ARCH-003-H1`

再送と、同時の書きかえに強い在庫`inventory.py`を作ります。

```mermaid
flowchart LR
  subgraph Inventory
    RS["reserve(key, item, qty)<br>冪等性キーで1回だけ"]
    RD["read(item)<br>→ (在庫, 版)"]
    WR["write(item, value, expected_version)<br>版が合えば書く"]
  end
  AD["adjust(inventory, item, delta)<br>断られたら読み直す"] --> RD
  AD --> WR
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`inventory.py`に、いくつものお店から同時に使われる在庫を、正しく扱う仕組みを書きます。

- `Inventory.reserve`：在庫を減らす。同じキーで2回呼ばれても（通信のやり直しなど）、2回目は前の結果を返すだけにする（冪等性）
- `Inventory.read`・`Inventory.write`：在庫と版番号を読む／版番号が読んだときのままなら書きかえる（楽観的ロック）
- `adjust`：書きかえがぶつかったら、読み直して、決めた回数までやり直す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 写しを持つ・同じ値で始める | `__init__`で、受け取った在庫の写しを持ち、品物ごとの版番号を1で始める |
| 2 | タプルで比べる・やり直す | `reserve`で前と同じ依頼かを比べ、`adjust`で決めた回数までやり直す |
| 3 | `RuntimeError` | `adjust`で、やり直してもだめなときに起こす |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 写しを持つ・同じ値で始める

**目的：** `Inventory`は、受け取った在庫の辞書を、外から変えられないように写して持ちます。また、品物ごとに「何回書きかえたか」を表す版番号を、1から始めます。

`dict(辞書)`は、辞書の写しを作ります。外の辞書が後で変わっても、写しは変わりません。`{item: 1 for item in 辞書}`は、どのキーも1で始まる辞書です。

```pycon
>>> stock = {"beans": 10, "milk": 5}
>>> mine = dict(stock)
>>> stock["beans"] = 0
>>> mine
{'beans': 10, 'milk': 5}
>>> {item: 1 for item in mine}
{'beans': 1, 'milk': 1}
```

| 行 | すること |
|---|---|
| `mine = dict(stock)` | 在庫の写しを作る |
| `stock["beans"] = 0` | 外の辞書を変えても、写しの`mine`は変わらない |
| `{item: 1 for item in mine}` | どの品物も版番号1で始める（`__init__`） |

#### 2. タプルで比べる・やり直す

**目的：** `reserve`は、同じキーで前と違う中身（品物や数）が来たらおかしいので、`(品物, 数)`をまとめて比べます。`adjust`は、書きかえがぶつかったら読み直してやり直しますが、回数に上限を付けます。

タプルどうしは`==`や`!=`で、中身をまとめて比べられます。`for _ in range(回数):`は、番号を使わずに、決まった回数だけくり返す書き方です（`_`は「使わない変数」の印）。

```pycon
>>> ("beans", 2) != ("beans", 2)
False
>>> ("beans", 2) != ("beans", 3)
True
>>> tries = 0
>>> for _ in range(5):
...     tries += 1
...     if tries == 3:
...         break
...
>>> tries
3
```

#### 3. `RuntimeError`

**目的：** `adjust`は、上限の回数までやり直してもだめなら、あきらめてエラーにします。そのときに使う例外です。

`RuntimeError`は、「動かしている途中で、どうにもならなくなった」ことを表す例外です。決まった回数やってもだめなときに、`raise RuntimeError("説明の文")`のように使います。

```pycon
>>> try:
...     raise RuntimeError("beans の在庫を、5 回やってもうまく書きかえられませんでした")
... except RuntimeError as e:
...     print(e)
...
beans の在庫を、5 回やってもうまく書きかえられませんでした
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `16-arch/03-distributed/inventory.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/16-arch/03-distributed
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
touch inventory.py
```

<!-- design:16-arch/03-distributed/inventory.py -->
**`16-arch/03-distributed/inventory.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。
2. クラス`Inventory`：
    - `__init__(self, stock)`：在庫の辞書（例：`{"beans": 10}`）を受け取って持ちます。品物ごとの版番号（はじめは1）と、冪等性キーの結果を覚える辞書も作ります
    - `reserve(self, key, item, qty)`：
        - `key`を覚えていて、中身（`item`と`qty`）も同じなら、前と同じ結果を返す
        - `key`を覚えていて、中身がちがうなら、`ValueError`にする
        - 初めての`key`なら、在庫が足りるときだけ減らし、版番号を1つ進める。結果は`{"ok": True, "left": 残り}`、足りなければ`{"ok": False, "reason": "在庫不足", "left": 残り}`。結果を`key`と一緒に覚えて返す
    - `read(self, item)`：`(在庫, 版番号)`を返します
    - `write(self, item, value, expected_version)`：版番号が`expected_version`と同じなら、在庫を`value`にし、版番号を進めて`True`。ちがえば何もせず`False`
3. 関数`adjust(inventory, item, delta, max_tries=5)`：`read`して`write(item, 在庫 + delta, 版)`を試します。`False`なら、読み直してやり直します。`max_tries`回だめなら`RuntimeError`にします。成功したら、新しい在庫を返します。
ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="16-arch/03-distributed/inventory.py（ファイル全体の形）"
"""いくつもの店舗から使われる在庫。再送と、同時の書きかえに強くする。"""


class Inventory:
    def __init__(self, stock):
        ...  # 自分で書く

    def reserve(self, key, item, qty):
        """在庫を qty 減らす。同じ key なら、2回目からは前と同じ結果を返すだけ。"""
        ...  # 自分で書く

    def read(self, item):
        """(在庫, 版番号) を返す。"""
        ...  # 自分で書く

    def write(self, item, value, expected_version):
        """版番号が expected_version のままなら書きかえて True。変わっていたら何もせず False。"""
        ...  # 自分で書く


def adjust(inventory, item, delta, max_tries=5):
    """在庫を delta だけ増減する。ほかの店舗とぶつかったら、読み直してやり直す。"""
    ...  # 自分で書く
```

<!-- /design -->

できたら、2つの問題を試します。

```bash
python run_sync.py
```

```text
1. 再送（20件の注文。5件は返事が消えて、もう一度送る）
   キーなし　　　：在庫 30 → 5（正しくは 10）
   冪等性キーあり：在庫 30 → 10
2. 時計のずれ（在庫10。A店が3つ、B店が2つ、ほぼ同時に売る。B店の時計は5分遅れ）
   時刻で新しいほうを残す：在庫 7（A店の書き込みが残り、正しくは 5）
   版番号で確かめる　　　：在庫 5
```

- キーなしでは、返事が消えた5件の分を二重に減らし、在庫は5つ少なくなりました
- 時刻で新しいほうを残すと、B店の時計が遅れているので、本当は後だったB店の売上（2つ）が消えました
- 版番号で確かめると、B店は断られ、読み直してやり直すので、両方の売上が残ります

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-ARCH-003-H1
```

```text
✅ 1 在庫を減らす
✅ 2 同じ注文が2回届いても1回だけ減らす
✅ 3 同じキーでちがう注文ならエラー
✅ 4 版番号が合うときだけ書きかえる
✅ 5 ぶつかったら読み直してやり直す

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックの5番目では、`write`の途中に、別の店舗の書きかえを割り込ませて確かめます。

!!! question "考えてみよう　`I01-ARCH-003-Q2`"

    `reserve`で覚えた冪等性キーは、いつまでも辞書に残ります。お店が1年続くと、キーは何十万個にもなります。

    - キーを消すとしたら、いつ消してよいですか。消した後に同じキーが届いたら、どうなりますか。
    - サーバーを3台にしたとき、キーをそれぞれのサーバーのメモリに覚えていたら、何が起きますか。どこに覚えればよいですか。

## Claudeと答え合わせしよう

```text
I01-ARCH-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ネットワークでは、「届かなかった」と「返事が消えた」を、送った側は見分けられない
    - 再送は必要。だから、受ける側を冪等にする（冪等性キーと結果を覚える）
    - どちらが先かを、別々のコンピュータの時刻で決めない。版番号で比べ、ぶつかったら読み直してやり直す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 2回目の`reserve`で在庫が減る | キーを覚える前に、覚えているかを確かめたか |
| `write`がいつも`False` | `read`で受け取った版番号を、そのまま渡したか |
| `reserve`の後の`write`が通ってしまう | `reserve`で在庫を変えたときも、版番号を進めたか |
| `adjust`が終わらない | 回数の上限（`max_tries`）で止めたか |

!!! next "次のレベル"

    上級では、複数のサービスにまたがる処理（Sagaパターン）、合意の仕組み（Raft）、CAP定理、論理時計（ランポート時計）を学びます。
