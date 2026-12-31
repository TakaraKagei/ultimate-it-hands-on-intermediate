---
id: I01-OPS-002
title: メトリクスとアラート
level: 中級
area: 運用
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Google SRE Book：Monitoring Distributed Systems（The Four Golden Signals）"
    url: "https://sre.google/sre-book/monitoring-distributed-systems/"
  - title: "Prometheus：Alerting rules"
    url: "https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/"
  - title: "Prometheus：Histograms and summaries"
    url: "https://prometheus.io/docs/practices/histograms/"
---

# メトリクスとアラート

## このページでできるようになること

- ログとメトリクスの違いと、それぞれの使いどころを説明できる
- 平均ではなくパーセンタイルで、遅さを見られる
- 「一定時間続いたら知らせる」アラートの決まりを書ける
- 人を呼ぶべきアラートと、あとで見ればよいアラートを分けられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `12-ops/02-metrics/requests.csv` | 最初からある（ある日のお昼の1時間の、リクエストの記録。練習用に作ったデータ） |
| `12-ops/02-metrics/metrics.py` | 自分で作る（`I01-OPS-002-H1`） |
| `12-ops/02-metrics/alerts.yml` | 自分で作る（`I01-OPS-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    12章の最初に描いた自分の構成図（`12-ops/01-logs/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のメトリクスと、アラートの決まりです
    - 図のアラートの決まりに、firingとresolved（鳴る・おさまる）の条件を書きこもう

## 案件の場面

!!! case "森店長の依頼　「遅くなったら、知らせてほしい」"

    **森店長より：**
    昨日のお昼、お客さまから「予約の画面がなかなか進まない」と言われました。お店で気づいたのは、30分後です。遅くなったら、すぐ分かるようにしてもらえませんか。

    **北村さん：** 1時間分のリクエストの記録がある。まず1分ごとの数字にして、どの数字で、いつ知らせるかを決めよう。ただし、知らせすぎもよくない。夜中に何度も鳴って、何も起きていなかったら、みんな通知を見なくなるからね。

!!! info "初級の復習"

    監視とアラートの基本は、初級の「[運用と監視](https://takarakagei.github.io/ultimate-it-hands-on/beginner/12-ops/01-monitoring/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    ログは、1枚1枚の**伝票**です。メトリクスは、伝票をまとめた**レジの集計**（1分ごとのお客さまの数、待ち時間、トラブルの割合）です。全体の調子は集計で見て、おかしいと思ったら伝票を調べます。
    待ち時間は、**平均**だと、ほとんどのお客さまが早く済んだせいで、ひどく待たされた人がいても目立ちません。「100人中95人は、この時間までに済んだ」（**95パーセンタイル**）で見ると、待たされた人に気づけます。
    アラートは、店長を呼ぶ**呼び鈴**です。レジが一瞬詰まっただけで毎回呼ぶと、店長は呼び鈴を気にしなくなります。「**5分続いたら**呼ぶ」と決めておきます。

    **例えが合わないところ：** レジの集計は閉店後に見ますが、メトリクスは、数十秒〜1分ごとに集めて、すぐ見ます。

```mermaid
flowchart LR
  R["リクエストの記録<br>（1件ずつ）"] --> M["1分ごとのメトリクス<br>数・エラー率・p95"]
  M --> RULE{"アラートの決まり<br>p95 > 800ms が<br>5分続いた？"}
  RULE -->|"はい"| PAGE["人を呼ぶ（page）"]
  RULE -->|"いいえ"| WAIT["待つ"]
```

## 仕組みを知ろう

### 何を測るか

GoogleのSREの本は、ユーザーに向けたシステムで測るべきものとして、4つ（**4つのゴールデンシグナル**）を挙げています。

| シグナル | 意味 | このレッスンの数字 |
|---|---|---|
| レイテンシー（Latency） | リクエストにかかる時間 | `p50_ms`・`p95_ms` |
| トラフィック（Traffic） | どれだけ使われているか | `count` |
| エラー（Errors） | 失敗したリクエストの割合 | `error_rate`（5xxの割合） |
| サチュレーション（Saturation） | どれだけ「いっぱい」か | （CPU・メモリ・接続数など。このレッスンでは扱わない） |

### 平均とパーセンタイル

```mermaid
flowchart TD
  V["10件の待ち時間（ms）<br>100, 110, 120, 130, 140, 150, 160, 170, 180, 900"] --> AVG["平均：216ms<br>（900の人が見えにくい）"]
  V --> P50["p50：140ms<br>（半分の人は140ms以内）"]
  V --> P95["p95：900ms<br>（遅い人が見える）"]
```

パーセンタイルの計算のしかたには、いくつかの方法があります。このレッスンでは、いちばん簡単な**nearest-rank法**（小さい順に並べて、`ceil(p/100 × 個数)`番目）を使います。

### アラートの決まり

| 項目 | 意味 | 例 |
|---|---|---|
| `metric` | どの数字を見るか | `p95_ms` |
| `op`・`threshold` | どうなったら | `>`・`800` |
| `for_minutes` | 何分続いたら | `5` |
| `severity` | どう知らせるか | `page`（すぐ人を呼ぶ）・`ticket`（あとで対応） |

Prometheusなどの監視の道具にも、同じ考え方の`for`があります。条件を満たしても、決めた時間が過ぎるまでは「保留（pending）」で、続いたときに初めて「発火（firing）」になります。このレッスンの`metrics.py`は、それを1分ごとに簡単にまねたものです。

!!! info "現場では"

    人を呼ぶアラート（page）は、「お客さまに影響が出ていて、今すぐ人が何かをする必要がある」ものだけにします。CPUの使用率が高いなど、お客さまへの影響がまだないものは、チケット（あとで対応）にします。アラートごとに、「鳴ったら何を見て、何をするか」を書いた手順書（ランブック）を用意します。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>メトリクス（Metrics） | 一定の時間ごとにまとめた数字（数・割合・時間など） |
| <span class="term-star">★</span>パーセンタイル（Percentile） | 小さい順に並べたとき、全体の何％がその値以下かを表す値。p95なら95％ |
| <span class="term-star">★</span>アラート（Alert） | 決まりを満たしたときに、人に知らせること |
| ☆4つのゴールデンシグナル | レイテンシー・トラフィック・エラー・サチュレーション |
| ☆ランブック（Runbook） | アラートが鳴ったときに、何を見て何をするかを書いた手順書 |
| ☆アラート疲れ（Alert fatigue） | 知らせが多すぎて、大事な知らせまで無視されるようになること |

!!! question "考えてみよう　`I01-OPS-002-Q1`"

    山田さんは、「平均の待ち時間が800msを超えたら、すぐ知らせる」という決まりを考えました。

    - 平均で見ると、どんな問題がありますか。
    - 「すぐ知らせる」（`for_minutes: 0`）にすると、どんな問題がありますか。

## 自分で書いてみよう　`I01-OPS-002-H1`

1分ごとのメトリクスを作り、アラートの決まりを当てはめる`metrics.py`と、決まりを書いた`alerts.yml`を作ります。

```mermaid
flowchart TD
  CSV["requests.csv"] --> L["load_requests"]
  L --> PM["per_minute<br>数・エラー率・平均・p50・p95"]
  PM --> EV["evaluate（決まりごと）<br>firing / resolved"]
  Y["alerts.yml"] --> EV
  EV --> OUT["12:34 firing 予約APIが遅い"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`metrics.py`に、リクエストの記録から1分ごとの指標を作り、アラートのルールを当てはめる関数を書きます。ルールは`alerts.yml`に書きます。

- `load_requests`・`percentile`：CSVを読む／p50・p95のようなパーセンタイルを求める
- `per_minute`：1分ごとに、リクエスト数・エラーの割合・平均・p50・p95をまとめる
- `evaluate`：`error_rate > 0.05`のような条件を、決めた分数続けて満たしたら`firing`（知らせる）、満たさなくなったら`resolved`（直った）にする

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | パーセンタイル（nearest-rank法） | `percentile`。`per_minute`で、時刻から`HH:MM`を切り出してまとめる |
| 2 | 記号から関数を選ぶ | `evaluate`で、ルールの`op`（`>`か`<`）から比べ方を選ぶ |
| 3 | YAMLを読む | 最後の部分で、`alerts.yml`のルールを読む |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. パーセンタイル（nearest-rank法）

**目的：** 平均だけを見ると、ほとんどが速くて1件だけとても遅いときに気づけません。`percentile`は、「小さい順に並べて、ちょうど95%の位置の値」のようなパーセンタイルを求めます。`per_minute`は、時刻の`HH:MM`の部分でまとめます。

小さい順に並べて、`ceil(p / 100 × 個数)`番目の値です。`math.ceil`は切り上げです（初級12章01）。リストの番号は0から始まるので、`- 1`します。

```pycon
>>> import math
>>> values = sorted([120, 80, 300, 95, 110, 2000, 90, 100, 105, 85])
>>> values
[80, 85, 90, 95, 100, 105, 110, 120, 300, 2000]
>>> values[math.ceil(50 / 100 * len(values)) - 1]
100
>>> values[math.ceil(95 / 100 * len(values)) - 1]
2000
>>> "2027-02-14T12:30:05"[11:16]
'12:30'
```

10件のうち1件だけ2000ミリ秒でも、p50は100ミリ秒です。p95は、遅い1件をつかまえています。

| 行 | すること |
|---|---|
| `values = sorted([...])` | 小さい順に並べる |
| `values[math.ceil(50 / 100 * len(values)) - 1]` | 10件の50%は5番目。番号は0からなので`- 1`する。p50は100 |
| `values[math.ceil(95 / 100 * len(values)) - 1]` | 9.5を切り上げて10番目。p95は2000 |
| `"2027-02-14T12:30:05"[11:16]` | 時刻の`HH:MM`の部分を切り出す（`per_minute`でまとめる単位） |

10件のうち1件だけ2000ミリ秒でも、p50は100ミリ秒です。p95は、遅い1件をつかまえています。

#### 2. 記号から関数を選ぶ

**目的：** `alerts.yml`のルールには、`op: ">"`のように、比べ方が記号で書いてあります。`evaluate`は、その記号から、比べる関数を選んで使います。`if`を並べずに済みます。

辞書の値に`lambda`を入れておくと、`">"`のような文字から、比べる関数を選べます。

```pycon
>>> OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b}
>>> check = OPS[">"]
>>> check(0.08, 0.05)
True
>>> OPS["<"](0.08, 0.05)
False
```

| 行 | すること |
|---|---|
| `OPS = {">": lambda a, b: a > b, …}` | 記号と、比べる関数の組 |
| `check = OPS[">"]` | 記号から関数を取り出す（`evaluate`で、ルールの`op`から選ぶ） |
| `check(0.08, 0.05)` | エラーの割合0.08が、しきい値0.05より大きいので`True` |

#### 3. YAMLを読む

**目的：** アラートのルールは、人が読み書きしやすいYAMLで`alerts.yml`に書きます。最後の部分は、それを辞書とリストにして読みこみます。

`yaml.safe_load(文字)`は、YAMLの文字を、辞書やリストにします（`pyyaml`というライブラリ。`requirements.txt`で入っています）。

```pycon
>>> import yaml
>>> yaml.safe_load("rules:\n  - name: high_error\n    op: \">\"\n    threshold: 0.05\n")
{'rules': [{'name': 'high_error', 'op': '>', 'threshold': 0.05}]}
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `12-ops/02-metrics/metrics.py`
- `12-ops/02-metrics/alerts.yml`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 12-ops/02-metrics/metrics.py 12-ops/02-metrics/alerts.yml
```

<!-- design:12-ops/02-metrics/metrics.py -->
**`12-ops/02-metrics/metrics.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。`csv`・`math`・`sys`・`Path`・`yaml`を使います。
2. `OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b}`を書きます。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `load_requests(path)` | CSVを読み、`status`と`latency_ms`を`int`にした辞書のリストを返す |
    | `percentile(values, p)` | nearest-rank法。空なら`None`。`p`が0以下か100より大きければ`ValueError` |
    | `per_minute(requests)` | `time`の`HH:MM`ごとにまとめ、`minute`・`count`・`error_rate`（5xxの割合を`round(…, 4)`）・`avg_ms`（`round`）・`p50_ms`・`p95_ms`の辞書を、時刻の順に返す |
    | `evaluate(series, rule)` | 1分ずつ`rule`の条件を当てはめ、`(分, "firing")`・`(分, "resolved")`のリストを返す。条件を`for_minutes`分続けて満たした分に`firing`（`for_minutes`が0なら、満たした最初の分）。`firing`のあと、満たさなくなった分に`resolved` |

4. `if __name__ == "__main__":`の中で、引数のCSVとYAMLを読み、決まりごとに「分・状態・名前（severity）」を表示します。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="12-ops/02-metrics/metrics.py（ファイル全体の形）"
"""リクエストの記録から、1分ごとのメトリクスを作り、アラートの決まりを当てはめる。"""

import csv
import math
import sys
from pathlib import Path

import yaml

OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b}


def load_requests(path) -> list[dict]:
    ...  # 自分で書く


def percentile(values: list[float], p: float):
    """nearest-rank 法のパーセンタイル。小さい順に並べて、ceil(p/100 × 個数) 番目。空なら None。"""
    ...  # 自分で書く


def per_minute(requests: list[dict]) -> list[dict]:
    """1分ごとに、数・エラー率（5xx の割合）・平均・p50・p95 をまとめ、時刻の順に返す。"""
    ...  # 自分で書く


def evaluate(series: list[dict], rule: dict) -> list[tuple[str, str]]:
    """決まりを1分ずつ当てはめ、(分, "firing" か "resolved") のリストを返す。"""
    ...  # 自分で書く


if __name__ == "__main__":
    series = per_minute(load_requests(sys.argv[1]))
    rules = yaml.safe_load(Path(sys.argv[2]).read_text(encoding="utf-8"))["rules"]
    for rule in rules:
        for minute, state in evaluate(series, rule):
            print(f"{minute}  {state:8} {rule['name']}（{rule['severity']}）")
```

**書き方のヒント**

- `ceil`は`math.ceil`。リストの番号は0から始まるので、`ceil(…) - 1`番目
- 時刻`"2027-02-14T12:30:05"`の`HH:MM`は、`[11:16]`で取り出せる
- `evaluate`は、「何分続いているか」と「今、知らせている最中か」の2つを覚えながら進める
<!-- /design -->

<!-- design:12-ops/02-metrics/alerts.yml -->
**`12-ops/02-metrics/alerts.yml`の設計**

`rules:`の下に、次の3つの決まりを書きます。各決まりの上に、理由をコメント（`#`）で書きます。ファイルの形は、次のとおりです。

```yaml title="一般形"
rules:
  # この決まりの理由
  - name: 決まりの名前
    metric: 見る値の名前
    op: "比べ方"            # ">" か "<"
    threshold: 境目の値
    for_minutes: 分         # 何分続いたら知らせるか
    severity: 重さ          # page（すぐ呼ぶ）か ticket（あとで対応）
  - name: 次の決まりの名前
    …
```

| `name` | `metric` | `op` | `threshold` | `for_minutes` | `severity` |
|---|---|---|---|---|---|
| 予約APIが遅い | `p95_ms` | `">"` | `800` | `5` | `page` |
| エラーが多い | `error_rate` | `">"` | `0.05` | `3` | `page` |
| リクエストが少ない | `count` | `"<"` | `10` | `5` | `ticket` |

**書き方のヒント**

- `>`と`<`は、YAMLでは`">"`のように`"`で囲む
- 08章の`compose.yaml`と同じで、字下げはスペース2つずつ
<!-- /design -->

```bash
cd 12-ops/02-metrics
python metrics.py requests.csv alerts.yml
```

```text
12:34  firing   予約APIが遅い（page）
12:42  resolved 予約APIが遅い（page）
12:50  firing   エラーが多い（page）
12:54  resolved エラーが多い（page）
```

1分ごとの数字の一部を見ると、次のとおりです。

| 分 | count | error_rate | avg_ms | p95_ms | 何が起きていたか |
|---|---|---|---|---|---|
| 12:12 | 40 | 0.3 | 155 | 262 | 一瞬だけエラーが増えた（2分で戻った） |
| 12:20 | 43 | 0.0 | 167 | 302 | ふだん |
| 12:31 | 43 | 0.0 | 506 | 1031 | データベースが遅い |
| 12:42 | 41 | 0.0 | 160 | 285 | 戻った |
| 12:48 | 37 | 0.2162 | 149 | 236 | 決済の外部サービスの障害 |

遅かった12:30〜12:41のあいだ、平均は一度も800msに届いていません。p95で見たので、気づけました。12:12〜12:13の一瞬のエラーでは、人を呼んでいません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-OPS-002-H1
```

```text
✅ 1 パーセンタイル
✅ 2 1分ごとにまとめる
✅ 3 続いたら知らせる
✅ 4 アラートの決まり
✅ 5 本物の記録で確かめる

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-OPS-002-Q2`"

    遅さのアラートは12:34に鳴りました。でも、遅くなり始めたのは12:30です。

    - 4分遅れて知らせることの、よい点と悪い点は何ですか。`for_minutes`は、何で決めるとよいでしょうか。
    - 「予約APIが遅い」が鳴ったときのランブック（手順書）に、何を書きますか。3〜5行で書いてください。

## Claudeと答え合わせしよう

```text
I01-OPS-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 全体の調子はメトリクスで見て、原因はログで調べる
    - 遅さは平均ではなくパーセンタイル（p95など）で見る
    - アラートは「一定時間続いたら」にして、一瞬の揺れで人を呼ばない
    - 人を呼ぶのは、お客さまに影響があり、すぐ何かをする必要があるものだけ。手順書を用意する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `percentile`の値が1つずれる | `ceil(…)`のあとに`- 1`したか（リストの番号は0から） |
| エラー率が高すぎる | `404`など4xxまで数えていないか（`status >= 500`だけ） |
| 12:12にもエラーのアラートが鳴る | 条件を満たさなかった分に、続いた数を0に戻したか |
| `yaml.scanner.ScannerError` | `">"`を`"`で囲んだか。字下げがそろっているか |

!!! next "次のレベル"

    上級では、SLO（サービスの目標）とエラーバジェット、目標を使ったアラート（バーンレート）、Prometheusのヒストグラムと集計、ダッシュボードの設計を学びます。
