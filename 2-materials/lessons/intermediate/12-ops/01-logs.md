---
id: I01-OPS-001
title: 構造化ログと検索
level: 中級
area: 運用
required: true
time_min: 110
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Python documentation：logging"
    url: "https://docs.python.org/3/library/logging.html"
  - title: "Python documentation：Logging Cookbook"
    url: "https://docs.python.org/3/howto/logging-cookbook.html"
  - title: "Python documentation：contextvars"
    url: "https://docs.python.org/3/library/contextvars.html"
  - title: "OWASP Cheat Sheet Series：Logging"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html"
---

# 構造化ログと検索

## このページでできるようになること

- 案件の構成を図に描き、AIのレビューを手がかりに直せる
- 文だけのログと構造化ログの違いを、調べやすさで説明できる
- 1行に1つのJSONで、ログを書ける
- 同じリクエストのログに、共通の印（リクエストID）を付けられる
- ログを検索・集計して、失敗した注文の原因までたどれる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `12-ops/01-logs/old_app.log` | 最初からある（今のログ） |
| `12-ops/01-logs/orders.json`、`run_orders.py` | 最初からある（注文を処理して、ログを書く） |
| `12-ops/01-logs/jsonlog.py` | 自分で作る（`I01-OPS-001-H1`） |
| `12-ops/01-logs/search_logs.py` | 自分で作る（`I01-OPS-001-H1`） |
| `12-ops/01-logs/architecture.drawio` | 自分で描く（`I01-OPS-001-D1`） |

## 案件の場面

!!! case "お客さまからの問い合わせ　「注文したのに、決済されていないみたいです」"

    **森店長より：**
    お昼ごろに注文したお客さまから、「注文できたか分からない」と電話がありました。どの注文でしょうか。

    **北村さん：** ログを見たけど、これじゃ分からないね。

    ```text
    2027-02-14 11:58:02 ERROR 決済に失敗しました
    2027-02-14 11:58:03 ERROR 決済に失敗しました
    ```

    どの注文で、だれの、何が原因で失敗したのかが、どこにも書いてない。同じ時刻に、ほかの注文の処理も混ざっている。ログを、あとで**調べられる形**に変えよう。

!!! info "初級の復習"

    ログと監視の基本は、初級の「[運用と監視](https://takarakagei.github.io/ultimate-it-hands-on/beginner/12-ops/01-monitoring/)」と「[障害を調べよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/12-ops/02-incident/)」で学びました。

## まず想像で構成図を描こう　`I01-OPS-001-D1`

仕組みを学ぶ前に、この案件の構成を、頭の中にあるイメージで図にしてみます。まちがえてかまいません。描いた図はClaudeにレビューしてもらって直し、**この章で作るアーキテクチャ**として、章の最後まで使います。

**作るファイル：** `12-ops/01-logs/architecture.drawio`

!!! tip "draw.ioの使い方"

    使い方は、03章の「[まず想像で構成図を描こう](../03-net/01-subnet.md)」にまとめてあります。図形には役割の分かる名前を付け、矢印の両端を図形につなぎます。AIに見えている形は、`python diagram.py 12-ops/01-logs/architecture.drawio`で確かめられます。

### 描くもの

こもれび珈琲の予約・注文のシステムを、見張る仕組みを図にします。ログを調べられる形で残し、遅くなったら人を呼び、あとで振り返ります。

描き方は2つから選べます。何も見ずに描きたい人は、1つめのタブだけを読もう。

=== "流れから描く"

    次の流れが、図から読み取れるようにします。

    - 予約・注文のAPIが、調べられるログ（JSON）を残し、1つの注文の流れをたどれるまで
    - リクエストの記録から、1分ごとの数字を作り、遅くなったら人を呼ぶまで
    - 障害のあと、記録を集めて振り返る（ポストモーテム）まで

=== "文章を図に直す"

    次の文章を、図に直そう。太字が図形、「〜に」「〜から」が矢印です。

    1. **予約・注文のAPI**は、1行に1つのJSONで**ログ**を書く。order_idやrequest_idを必ず入れる
    2. **ログの検索**で、order_idやrequest_idから、1つの注文の流れをたどる
    3. リクエストの記録から、1分ごとの**メトリクス**（数・エラー率・p95）を作る。**アラートの決まり**（p95が800msを超えた状態が5分続く）に当てはまったら、**担当者**を呼ぶ
    4. 障害のあと、担当者は、ログ・メトリクス・チャットから**ポストモーテム**を書く

### 確かめる

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-OPS-001-D1
```

チェックが見るのは、骨組み（だれが、何を通って、どこにつながるか）だけです。足りない部品や、もっと良い置き方は、Claudeに見てもらいます。

### Claudeにレビューしてもらう

```text
I01-OPS-001-D1
architecture.drawio をレビューしてください。「描くもの」の流れに合わないところや、足りない部品を教えてください。答えは言わずに、ヒントからお願いします。
```

言われたことは、すぐに直さないで、どの流れに関係するかを確かめてから直そう。

!!! mydiagram "これが、この章で作るアーキテクチャ"

    レビューで直した図を、この章のあいだ使います。このあとのレッスンでは、最初にこの図を開き、「今回作るのは図のどこか」を確かめてから進めます。

    このレッスンを読み終えたら、もう一度図を見直そう。分かったことを書きこんだり、まちがいに気づいたところを直したりしてかまいません。

## まずイメージをつかもう

!!! analogy "例えると"

    今のログは、店員さんが**自由に書いた日誌**です。「お昼、お会計でトラブル」としか書いていないと、どのお客さまの、どの伝票かが分かりません。
    構造化ログは、**決まった欄のある伝票**です。「時刻」「伝票番号」「お客さま」「起きたこと」「理由」の欄が必ずあるので、あとから「伝票番号A-1003のものだけ」「エラーだけ」を、すぐ探せます。
    さらに、1つの注文の流れ（受付 → 調理 → お会計）に、同じ**整理券番号**（リクエストID）を書いておけば、途中で何が起きたかを、順にたどれます。

    **例えが合わないところ：** 紙の伝票は人が読みますが、構造化ログは、まず機械（検索の道具）が読みます。人が読みやすい文より、機械が分けやすい形（JSON）を優先します。

```mermaid
flowchart LR
  subgraph OLD["今のログ（文だけ）"]
    O1["11:58:02 ERROR 決済に失敗しました"]
  end
  subgraph NEW["構造化ログ（JSON）"]
    N1["level: ERROR<br>message: 決済に失敗しました<br>order_id: A-1003<br>user: mori<br>request_id: 45710cfc<br>reason: カードが使えません"]
  end
  OLD -->|"欄を決める"| NEW
  NEW --> Q["order_id=A-1003 で探す<br>level ごとに数える<br>request_id でたどる"]
```

## 仕組みを知ろう

### 何を書くか

| 欄 | 例 | なぜ要るか |
|---|---|---|
| `time` | `2027-02-14T02:58:02.123+00:00` | 順番と、ほかのシステムとの照らし合わせ。タイムゾーンも書く |
| `level` | `INFO`・`WARNING`・`ERROR` | 重さで絞り込む |
| `message` | `決済に失敗しました` | 何が起きたか。**変わらない文**にする（値は別の欄へ） |
| `request_id` | `45710cfc` | 同じリクエストのログを、まとめてたどる |
| 業務の値 | `order_id`・`user`・`total` | 問い合わせに答える |
| 原因 | `reason`・`error_type`・`traceback` | 直すため |

`message`に値を入れて「注文A-1003の決済に失敗しました」と書くと、注文ごとに文が変わり、「決済の失敗が何件あったか」を数えにくくなります。値は別の欄に分けます。

### 書いてはいけないもの

パスワード・トークン・カード番号などは、ログに書きません。ログは、多くの人や道具が読み、長く残るからです。うっかり渡されたときのために、`****`へ置きかえてから書く仕組みを入れておきます。

### リクエストIDを、すべてのログに付ける

```mermaid
sequenceDiagram
  participant H as 注文の処理
  participant B as bind（リクエストID）
  participant L as ログ
  H->>B: with bind(request_id="45710cfc", user="mori")
  H->>L: 注文の処理を始めます
  L-->>L: request_id・user が自動で入る
  H->>L: 決済に失敗しました
  L-->>L: request_id・user が自動で入る
  H->>B: with を出る（元に戻る）
```

ログを書く場所ごとにリクエストIDを渡すのは大変です。Pythonの`contextvars`を使うと、「この処理の中で書くログすべてに足す値」を、1か所で決められます。

!!! info "現場では"

    ログは、サーバーのファイルに置いたままにせず、集めて検索できる場所（CloudWatch Logs、Elasticsearch／OpenSearch、Lokiなど）に送ります。構造化ログなら、そこで「`level=ERROR`かつ`order_id=A-1003`」のように、欄で検索できます。複数のサービスをまたぐときは、リクエストIDを次のサービスにも渡して、全体をたどります（分散トレーシング）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>構造化ログ（Structured logging） | 決まった欄を持つ形（JSONなど）で書くログ |
| <span class="term-star">★</span>ログレベル（Log level） | ログの重さ。DEBUG・INFO・WARNING・ERROR・CRITICAL |
| <span class="term-star">★</span>リクエストID（Request ID） | 1つのリクエストの処理で書くログに、共通で付ける印 |
| ☆ログの集約（Log aggregation） | 複数のサーバーのログを、1か所に集めて検索できるようにすること |
| ☆トレースバック（Traceback） | 例外が起きたときの、呼び出しの道すじ |

!!! question "考えてみよう　`I01-OPS-001-Q1`"

    北村さんが見たログは、`2027-02-14 11:58:02 ERROR 決済に失敗しました`でした。

    - このログから、森店長の問い合わせに答えるために、足りない情報を挙げてください。
    - 「注文A-1003の決済に失敗しました（カードの期限切れ）」のように、文の中に全部書けば、構造化ログは要らないでしょうか。

## 自分で書いてみよう　`I01-OPS-001-H1`

JSONでログを書く`jsonlog.py`と、ログを検索・集計する`search_logs.py`を作ります。

```mermaid
flowchart TD
  R["run_orders.py<br>注文を処理"] --> J["jsonlog.py<br>JsonFormatter・get_logger・bind"]
  J --> F["app.log<br>1行に1つの JSON"]
  F --> S["search_logs.py<br>read_logs・where・count_by・trace"]
  S --> A["失敗した注文の原因"]
```

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `12-ops/01-logs/jsonlog.py`
- `12-ops/01-logs/search_logs.py`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 12-ops/01-logs/jsonlog.py 12-ops/01-logs/search_logs.py
```

<!-- design:12-ops/01-logs/jsonlog.py -->
**`12-ops/01-logs/jsonlog.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。`contextvars`・`json`・`logging`・`sys`・`contextmanager`・`datetime`・`timezone`を使います。
2. 決まった値を書きます。

    ```python
    _context: contextvars.ContextVar[dict] = contextvars.ContextVar("log_context", default={})

    # logging.LogRecord がもともと持っている属性（extra で足したものと見分けるため）
    _STANDARD = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime", "taskName"}
    SECRET_KEYS = {"password", "token", "card_number", "authorization"}
    ```

3. 次のものを、**中身を自分で考えて**書きます。

    | 名前 | すること |
    |---|---|
    | `JsonFormatter`（`logging.Formatter`を継ぐ） | `format(record)`で、`time`（UTCのISO 8601、ミリ秒まで）・`level`・`logger`・`message`の辞書を作る。`_context`の値と、`extra`で足した値（`_STANDARD`にない属性）を足す。`SECRET_KEYS`の欄は`"****"`にする。例外があれば`error_type`（例外の名前）と`traceback`を足す。`json.dumps(…, ensure_ascii=False, default=str)`を返す |
    | `get_logger(name, stream=None)` | `logging.getLogger(name)`に、`JsonFormatter`を付けた`StreamHandler`（`stream`か標準出力）を足して返す。**同じ名前で何度呼んでも、ハンドラーは1つ**。レベルは`INFO`、`propagate = False` |
    | `bind(**fields)`（`@contextmanager`） | `_context`に、今の値と`fields`を合わせたものを`set`し、`with`を出るときに`reset`で元に戻す |

**書き方のヒント**

- `vars(record)`で、その記録の属性を辞書で見られる。`extra={"order_id": …}`で渡した値も、ここに入る
- 時刻は`datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds")`
- 例外の文は`self.formatException(record.exc_info)`。改行が入っても、`json.dumps`が`\n`にするので1行のまま
- ハンドラーを1つにするには、足したハンドラーに印（属性）を付け、もうあれば足さない
<!-- /design -->

<!-- design:12-ops/01-logs/search_logs.py -->
**`12-ops/01-logs/search_logs.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。
2. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `read_logs(text)` | 1行ずつJSONとして読み、辞書のリストを返す。空の行は飛ばす。読めない行は`{"level": "UNPARSED", "raw": 行}` |
    | `where(records, **conditions)` | すべての条件（キー=値）に合うものを返す。値は`str`にして比べる |
    | `count_by(records, key)` | `key`の値ごとの数を、多い順の辞書で返す。`key`がないものは数えない |
    | `trace(records, order_id)` | その`order_id`を持つログの`request_id`を集め、その`request_id`のログを全部、書かれた順に返す |

3. `if __name__ == "__main__":`の中は、使い方のとおりに表示します。
    - 引数がない：レベルごとの数
    - `キー=値`：条件に合う行
    - `--trace 注文番号`：そのリクエストのログ（`traceback`があれば、その最後の1行も）

**書き方のヒント**

- 多い順の数は`collections.Counter(…).most_common()`
<!-- /design -->

書けたら、注文を処理してログを書き、調べます。

```bash
cd 12-ops/01-logs
python run_orders.py > app.log
head -2 app.log
python search_logs.py app.log
```

```text
{"time": "2026-12-22T06:01:37.556+00:00", "level": "INFO", "logger": "orders", "message": "注文の処理を始めます", "request_id": "d4f19049", "user": "tanaka", "order_id": "A-1001"}
{"time": "2026-12-22T06:01:37.557+00:00", "level": "INFO", "logger": "orders", "message": "注文を受け付けました", "request_id": "d4f19049", "user": "tanaka", "order_id": "A-1001", "total": 450}
{'INFO': 9, 'ERROR': 2, 'WARNING': 1}
```

（時刻とリクエストIDは、動かすたびに変わります。）エラーが2件あります。1件目を、注文番号で探します。

```bash
python search_logs.py app.log order_id=A-1003
```

```text
{"time": "2026-12-22T06:01:37.557+00:00", "level": "INFO", "logger": "orders", "message": "注文の処理を始めます", "request_id": "45710cfc", "user": "mori", "order_id": "A-1003"}
{"time": "2026-12-22T06:01:37.557+00:00", "level": "ERROR", "logger": "orders", "message": "決済に失敗しました", "request_id": "45710cfc", "user": "mori", "order_id": "A-1003", "reason": "カードが使えません（expired）"}
```

森店長に「A-1003の注文は、カードの期限が切れていて、決済できていません」と答えられます。もう1件は、予期しないエラーです。リクエストをたどります。

```bash
python search_logs.py app.log --trace A-1006
```

```text
INFO 注文の処理を始めます {'logger': 'orders', 'request_id': 'fa5feef5', 'user': 'sato', 'order_id': 'A-1006'}
ERROR 予期しないエラー {'logger': 'orders', 'request_id': 'fa5feef5', 'user': 'sato', 'order_id': 'A-1006', 'error_type': 'TypeError'}
TypeError: unsupported operand type(s) for +: 'int' and 'str'
```

`orders.json`のA-1006を見ると、値段が`"480円"`と文字で入っていました。不具合の原因まで、ログだけでたどり着けました。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-OPS-001-H1
```

```text
✅ 1 1行に1つのJSON
✅ 2 同じリクエストの項目を足す
✅ 3 秘密を伏せて例外を残す
✅ 4 ログを読んで探す
✅ 5 集計とリクエストの追跡

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-OPS-001-Q2`"

    ログを構造化したら、山田さんが「せっかくなので、全部のリクエストの中身（注文の内容・お客さまの名前・電話番号）を、DEBUGで全部ログに出しましょう」と言いました。

    - この考えの、よいところと危ないところは何ですか。
    - ログに何を残し、何を残さないか、チームの決まりを3つ考えてください。

## Claudeと答え合わせしよう

```text
I01-OPS-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ログは「あとで調べる」ために書く。決まった欄を持つ形（JSON）にする
    - `message`は変わらない文にし、値は別の欄に分ける
    - 同じリクエストのログに、リクエストIDを付けて、流れをたどれるようにする
    - パスワードや個人情報など、書いてはいけないものを決め、仕組みで伏せる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 同じログが2回ずつ出る | `get_logger`を呼ぶたびに、ハンドラーを足していないか。`propagate = False`にしたか |
| `TypeError: Object of type datetime is not JSON serializable` | `json.dumps`に`default=str`を渡したか |
| `bind`の値が、`with`を出ても残る | `finally`で`_context.reset(token)`したか |
| `extra`の項目がログに出ない | `_STANDARD`に入っていない属性を、全部足しているか |

## 片付け

`app.log`は、練習で作ったファイルです。消してかまいません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
rm 12-ops/01-logs/app.log
```

!!! next "次のレベル"

    上級では、OpenTelemetryを使ったログ・メトリクス・トレースのつなぎ方、サービスをまたぐ分散トレーシング、ログを残す期間と費用の考え方を学びます。
