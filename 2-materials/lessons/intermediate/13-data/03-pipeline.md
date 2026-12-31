---
id: I01-DATA-003
title: パイプラインを自動で動かす
level: 中級
area: データ
required: true
time_min: 95
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Python documentation：os.replace"
    url: "https://docs.python.org/3/library/os.html"
  - title: "Python documentation：tempfile.mkstemp"
    url: "https://docs.python.org/3/library/tempfile.html"
  - title: "rename(2) — Linux manual page"
    url: "https://man7.org/linux/man-pages/man2/rename.2.html"
  - title: "crontab(5) — Linux manual page"
    url: "https://man7.org/linux/man-pages/man5/crontab.5.html"
  - title: "systemd.timer"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html"
---

# パイプラインを自動で動かす

## このページでできるようになること

- 何度動かしても同じ結果になる（冪等な）集計の仕組みを作れる
- 書きかけのファイルを見せない書き方（一時ファイル→置き換え）を使える
- 一時的な失敗だけを、待つ時間を延ばしながらやり直せる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `13-data/03-pipeline/inbox/` | 最初からある（レジから届く1日分のCSVと、送り終わった印の`.done`） |
| `13-data/03-pipeline/naive_job.py` | 最初からある（前の担当者が書いた集計） |
| `13-data/03-pipeline/run_pipeline.py` | 最初からある（期間を決めて集計を動かす） |
| `13-data/03-pipeline/pipeline.py` | 自分で作る（`I01-DATA-003-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    13章の最初に描いた自分の構成図（`13-data/01-pandas/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の「毎朝6時に自動で動かす」ところです
    - 図に、印のファイル（.done）がないときと、もう書いてあるときの流れを描き足そう

## 案件の場面

!!! case "Issue #49　「朝の売上の表が、ときどきおかしい」"

    **森店長より：**
    毎朝6時に、前の日の売上の表が自動でできるようにしてもらいました。でも、ときどき同じ日が2回入っていたり、1店舗だけ足りなかったりします。

    **北村さん：** 前の担当者の`naive_job.py`を見たよ。動かすたびに、表の最後に書き足しているんだ。失敗して2回動かすと二重になるし、レジがまだCSVを送っている途中に動くと、途中までの数字が入ってしまう。**何回動かしても同じ結果**になるように作り直そう。

!!! info "初級の復習"

    データの流れ（集める→ためる→加工→見せる）は、初級の「[データ活用の全体像](https://takarakagei.github.io/ultimate-it-hands-on/beginner/13-data/01-pipeline/)」で学びました。決まった時刻に動かす仕組み（systemdのタイマー）は、02章03とつながります。

## まずイメージをつかもう

!!! analogy "例えると"

    毎朝の集計は、**日めくりの日誌**です。

    - 前の担当者のやり方は、1冊のノートの最後に、毎回書き足すやり方です。2回書けば2回分残り、途中で呼ばれて書きかけのまま閉じれば、それも残ります
    - 新しいやり方は、**1日1枚の紙**に書き、下書きができてから、その日の場所に差し替えます。同じ日を何回書いても、その日の紙が1枚あるだけです
    - 材料（その日のCSV）が届いたという**受け取りの印**（`.done`）がなければ、まだ書きません

    **例えが合わないところ：** 紙なら、差し替えている途中を人が見ることはまずありません。コンピュータでは、書いている途中のファイルを、ほかのプログラムが読んでしまうことがあります。だから「書いてから、一瞬で差し替える」仕組みを使います。

```mermaid
flowchart LR
  I["inbox/2027-03-26.csv<br>＋ 2027-03-26.done"] --> R["run_day"]
  R -->|"印がない"| W["waiting<br>次に動かしたとき"]
  R -->|"もう書いてある"| S["skipped"]
  R -->|"集計して<br>一時ファイル→置き換え"| O["out/daily/2027-03-26.csv"]
```

## 仕組みを知ろう

### 書き足すやり方の問題

`naive_job.py`を、3月26日の分で2回、まだ送っている途中の3月27日の分で1回動かしました。

```text
2027-03-26：3店ぶんを書き足しました
2027-03-26：3店ぶんを書き足しました
2027-03-27：2店ぶんを書き足しました
--- summary.csv
2027-03-26,三条,42210
2027-03-26,北山,34720
2027-03-26,駅前,36230
2027-03-26,三条,42210
2027-03-26,北山,34720
2027-03-26,駅前,36230
2027-03-27,三条,28690
2027-03-27,北山,29300
```

| 問題 | 原因 | 直し方 |
|---|---|---|
| 3月26日が二重 | 動かすたびに書き足す | 1日1ファイルにして、同じ日は上書き（または飛ばす） |
| 3月27日は2店だけ | 送っている途中のファイルを読んだ | 送り終わった印（`.done`）を見てから読む |
| 途中で止まると、書きかけが残る | 書いている途中のファイルが、そのまま見える | 一時ファイルに書いてから置き換える |

### 冪等（べきとう）

**何回やっても、1回やったときと同じ結果になる**ことを、冪等といいます。自動で動く仕組みは、失敗・二重起動・やり直しが必ず起きるので、冪等にしておくと安心です。

```mermaid
flowchart TD
  subgraph A["書き足す（冪等でない）"]
    A1["1回目"] --> A2["3行"] --> A3["2回目"] --> A4["6行"]
  end
  subgraph B["日ごとに置き換える（冪等）"]
    B1["1回目"] --> B2["3行"] --> B3["2回目"] --> B4["3行のまま"]
  end
```

### 一時ファイルに書いてから置き換える

Pythonの`os.replace(src, dst)`は、成功すれば、名前の付け替えを**一度に**（アトミックに）行います（POSIXの決まり。Pythonの説明書のとおり）。読む側からは、「前のファイル」か「新しいファイル」のどちらかしか見えません。

```mermaid
sequenceDiagram
  participant P as pipeline
  participant T as .2027-03-26.csv.xxxx.tmp
  participant F as 2027-03-26.csv
  P->>T: 全部書く
  Note over T: 途中で止まっても<br>F は前のまま
  P->>F: os.replace（一度に置き換え）
```

ただし、置き換えは**同じファイルシステムの中**でだけ一度にできます。一時ファイルは、書き込む先と同じフォルダに作ります。

### 待ってやり直す

ファイルを読むときに、ネットワークの一時的な失敗も起きます。少し待てば直る失敗だけを、待つ時間を2倍にしながらやり直します（指数バックオフ）。

| 失敗 | やり直す？ | 理由 |
|---|---|---|
| つながらない・時間切れ（一時的） | やり直す | 待てば直るかもしれない |
| データがおかしい（`ValueError`） | やり直さない | 何回やっても同じ。人が見る必要がある |

!!! info "現場では"

    - 毎朝の実行は、cron（`0 6 * * * …`）や、systemdのタイマー（`OnCalendar=*-*-* 06:00:00`）で決めます。どちらでも、`pipeline.py`は冪等なので、二重に動いても困りません
    - 「昨日の分だけ」ではなく「ここ数日のうち、まだできていない日」をまとめて動かす（バックフィル）と、1日失敗しても、次の日に追いつきます
    - `tempfile.mkstemp`で作ったファイルは、作った人だけが読み書きできる権限になります（説明書のとおり。手元では`-rw-------`でした）。ほかの人やプログラムが読むなら、置き換える前に権限を決めます（02章02）

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>冪等（Idempotent） | 何回やっても、1回やったときと同じ結果になること |
| <span class="term-star">★</span>アトミック（Atomic） | 途中の状態が見えず、全部できたか、何もしなかったかのどちらかになること |
| ☆指数バックオフ（Exponential backoff） | やり直すたびに、待つ時間を2倍などに延ばすこと |
| ☆バックフィル（Backfill） | できていない過去の分を、あとからまとめて処理すること |

!!! question "考えてみよう　`I01-DATA-003-Q1`"

    北村さんは、「すでに`out/daily/2027-03-26.csv`があれば、何もしない（`skipped`）」ようにしました。

    - これで二重に数えることはなくなります。でも、レジの会社から「3月26日のデータに間違いがあったので、送り直しました」と連絡が来たら、どうなりますか。
    - そのときに、どう動かせばよいですか。「いつも上書きする」ようにしなかったのは、なぜだと思いますか。

## 自分で書いてみよう　`I01-DATA-003-H1`

何回動かしても同じ結果になり、失敗してもやり直せる、毎朝の集計を作ります。

```mermaid
flowchart TD
  B["backfill<br>期間の毎日"] --> R["run_day<br>1日分"]
  R --> RT["with_retry<br>一時的な失敗だけやり直す"]
  R --> S["summarize<br>店ごとの合計"]
  R --> WA["write_atomic<br>一時ファイル→置き換え"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`pipeline.py`に、毎日の売上のCSVを集計する、止まっても安全にやり直せる処理（パイプライン）を書きます。

- `write_atomic`：一時ファイルに書いてから置き換えて、書きかけのファイルを残さない
- `with_retry`：一時的な失敗なら、待つ時間を2倍にしながら、決めた回数までやり直す
- `summarize`：1日分のCSVから、店ごとの個数と金額の合計をCSVにする
- `run_day`・`backfill`：1日分を処理する（終わっていれば飛ばし、データが届いていなければ待つ）／何日分もまとめて処理する

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 文字をファイルのように読み書きする | `summarize`で、CSVの文字を読み、結果のCSVの文字を作る |
| 2 | はじめの値を決めた辞書 | `summarize`で、店ごとに`[個数, 金額]`を足していく |
| 3 | 一時ファイルに書いてから置き換える | `write_atomic` |
| 4 | 失敗したら片付けて、エラーをそのまま伝える | `write_atomic`で、失敗したら一時ファイルを消す |
| 5 | 待つ時間を2倍にする・ないときだけ決める | `with_retry`で待つ時間を決め、`run_day`で`read`がなければふつうの読み方にする |
| 6 | 日付を1日ずつ進める | `backfill`で、`start`から`end`までの毎日を作る |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 文字をファイルのように読み書きする

**目的：** `summarize`は、ファイルではなく、CSVの中身の文字を受け取り、結果をCSVの文字で返します。ファイルを作らずに、文字に対して`csv`モジュールで読み書きする方法を試します。

`io.StringIO()`は、メモリの中の「文字のファイル」です。`csv.writer`で書きこみ、`getvalue()`で、書いた文字全部を取り出せます。`lineterminator="\n"`で、行の終わりを`\n`にします。読むときは、`csv.DictReader(io.StringIO(文字))`と渡します。

```pycon
>>> import csv, io
>>> out = io.StringIO()
>>> writer = csv.writer(out, lineterminator="\n")
>>> writer.writerow(["date", "store", "qty"])
15
>>> writer.writerow(["2027-03-01", "三条", 12])
17
>>> out.getvalue()
'date,store,qty\n2027-03-01,三条,12\n'
>>> [row["store"] for row in csv.DictReader(io.StringIO(out.getvalue()))]
['三条']
```

`writerow`が返す数は、書いた文字の数です。

| 行 | すること |
|---|---|
| `out = io.StringIO()` | メモリの中に、文字を書くためのファイルを作る |
| `csv.writer(out, lineterminator="\n")` | そこにCSVを書く。行の終わりは`\n` |
| `out.getvalue()` | 書いた文字を全部取り出す（`summarize`が返す文字） |
| `csv.DictReader(io.StringIO(文字))` | CSVの文字を、1行ずつ辞書にして読む（`summarize`が受け取った文字を読む） |

`writerow`が返す数は、書いた文字の数です。

#### 2. はじめの値を決めた辞書

**目的：** `summarize`は、店ごとに`[個数, 金額]`を足していきます。初めて出てきた店でも、`[0, 0]`から足し始められる辞書を使うと、「まだなければ作る」を書かずに済みます。

`collections.defaultdict(関数)`は、ないキーを読んだとき、関数で作った値を入れてくれる辞書です。`lambda: [0, 0]`なら、`[個数, 金額]`の入れ物が自動でできます。

```pycon
>>> from collections import defaultdict
>>> totals = defaultdict(lambda: [0, 0])
>>> totals["三条"][0] += 3
>>> totals["三条"][1] += 1440
>>> totals["北山"][0] += 1
>>> dict(totals)
{'三条': [3, 1440], '北山': [1, 0]}
>>> ["2027-03-01", "三条", *totals["三条"]]
['2027-03-01', '三条', 3, 1440]
```

| 行 | すること |
|---|---|
| `defaultdict(lambda: [0, 0])` | ないキーを読むと、`[0, 0]`を入れてくれる辞書 |
| `totals["三条"][0] += 3` | 初めての`三条`でも、`[0, 0]`ができてから足される |
| `["2027-03-01", "三条", *totals["三条"]]` | 日付・店・個数・金額の1行にする（`summarize`の結果の行） |

#### 3. 一時ファイルに書いてから置き換える

**目的：** 書いている途中で止まると、中身が半分だけのファイルが残り、次の処理がそれを読んでしまいます。`write_atomic`は、同じフォルダの一時ファイルに書き終えてから、名前を一度に置き換えます。

`tempfile.mkstemp(dir=フォルダ)`は、そのフォルダに、ほかと重ならない名前の一時ファイルを作り、（番号, パス）を返します。`os.fdopen(番号, "w", …)`で、その番号のファイルを開いて書きます。`os.replace(元, 先)`は、名前を一度に置き換えます（読む人には、書きかけのファイルが見えません）。

```pycon
>>> import os, tempfile
>>> from pathlib import Path
>>> fd, tmp = tempfile.mkstemp(dir=".", prefix=".try.", suffix=".tmp")
>>> with os.fdopen(fd, "w", encoding="utf-8") as f:
...     f.write("できあがり\n")
...
6
```

`6`は、書いた文字の数です。ここまでで、一時ファイルに書き終わりました。

次に、一時ファイルの名前を`try.csv`に置き換えて、中身を確かめます。最後の`os.unlink(パス)`は、ファイルを消します（試しに作ったファイルの片付けです）。

```pycon
>>> os.replace(tmp, "try.csv")
>>> Path("try.csv").read_text(encoding="utf-8")
'できあがり\n'
>>> os.unlink("try.csv")
```

| 行 | すること |
|---|---|
| `tempfile.mkstemp(dir=".", …)` | 同じフォルダに、重ならない名前の一時ファイルを作る |
| `os.fdopen(fd, "w", …)` | その一時ファイルに書く |
| `os.replace(tmp, "try.csv")` | 名前を一度に置き換える。読む人には、書き終わったファイルだけが見える |
| `os.unlink("try.csv")` | 試しに作ったファイルを消す |

#### 4. 失敗したら片付けて、エラーをそのまま伝える

**目的：** `write_atomic`は、書いている途中で失敗したら、一時ファイルを消します。そのうえで、エラーを隠さずに、呼んだ側へそのまま伝えます。

`except BaseException:`は、どんな中断（Ctrl+Cも）でも受け止めます。片付けたあと、`raise`だけを書くと、受け止めたエラーを、そのままもう一度起こします。

```pycon
>>> try:
...     try:
...         1 / 0
...     except BaseException:
...         print("片付けた")
...         raise
... except ZeroDivisionError as e:
...     print("外まで届いた：", e)
...
片付けた
外まで届いた： division by zero
```

#### 5. 待つ時間を2倍にする・ないときだけ決める

**目的：** `with_retry`は、1秒・2秒・4秒…と、待つ時間を2倍にしながらやり直します。`run_day`は、テストで読み方を差しかえられるように`read`を受け取り、渡されなければふつうにファイルを読む関数を使います。

`2**i`は2の`i`乗です（`i`が0, 1, 2なら1, 2, 4）。`read or (lambda p: …)`は、`read`が`None`なら、後ろの関数を使います。

```pycon
>>> [1.0 * 2**i for i in range(3)]
[1.0, 2.0, 4.0]
>>> read = None
>>> read = read or (lambda p: f"{p} を読んだ")
>>> read("inbox/2027-03-01.csv")
'inbox/2027-03-01.csv を読んだ'
```

#### 6. 日付を1日ずつ進める

**目的：** `backfill`は、`2027-03-01`から`2027-03-03`までのように、両はしを含む毎日の日付を作って、1日ずつ`run_day`します。

`import datetime as dt`は、`datetime`モジュールを`dt`という短い名前で読み込みます。`dt.timedelta(n)`は、n日です。

```pycon
>>> import datetime as dt
>>> first, last = dt.date.fromisoformat("2027-03-01"), dt.date.fromisoformat("2027-03-03")
>>> (last - first).days
2
>>> [(first + dt.timedelta(n)).isoformat() for n in range((last - first).days + 1)]
['2027-03-01', '2027-03-02', '2027-03-03']
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `13-data/03-pipeline/pipeline.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 13-data/03-pipeline/pipeline.py
```

<!-- design:13-data/03-pipeline/pipeline.py -->
**`13-data/03-pipeline/pipeline.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`csv`・`datetime`・`io`・`os`・`tempfile`・`time`・`pathlib`を使います。
2. `TransientError`という例外のクラスを作ります（少し待てば直るかもしれない失敗）。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `write_atomic(path, text)` | フォルダがなければ作る。同じフォルダに一時ファイルを作って`text`を書き、`os.replace`で置き換える。失敗したら一時ファイルを消して、例外をそのまま投げる |
    | `with_retry(func, attempts=3, wait=1.0, sleep=time.sleep)` | `func()`を呼ぶ。`TransientError`のときだけ、`wait`・`wait×2`・`wait×4`…秒待って、全部で`attempts`回まで試す。最後も失敗したら、その例外を投げる。ほかの例外は、すぐに投げる |
    | `summarize(day, text)` | 1日分のCSVの文字から、店ごとの`qty`と`amount`の合計を、下の形のCSVの文字にする。ほかの日の行がある・売上の行がないときは`ValueError` |
    | `run_day(day, inbox, outdir, read=None, force=False)` | `outdir/daily/<day>.csv`が、もうあれば`"skipped"`（`force=True`なら作り直す）。`inbox/<day>.done`がなければ`"waiting"`。そうでなければ、`with_retry`で`inbox/<day>.csv`を読み、集計して`write_atomic`で書き、`"done"` |
    | `backfill(start, end, inbox, outdir, read=None)` | `start`から`end`まで（両方を含む）の毎日を`run_day`し、`{日付: 結果}`を返す |

    `summarize`が返す文字（店の名前の順。行の終わりは`\n`）：

    ```text
    date,store,qty,amount
    2027-03-26,三条,80,42210
    2027-03-26,北山,69,34720
    2027-03-26,駅前,71,36230
    ```

    `run_day`の`read`は、ファイルを読む関数（パスを受け取り、文字を返す）です。`None`なら、ふつうにファイルを読みます。テストでは、ここに「ときどき失敗する関数」を渡します。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="13-data/03-pipeline/pipeline.py（ファイル全体の形）"
"""毎朝の売上の集計を、何度動かしても同じ結果になり、失敗してもやり直せるように動かす。"""

import csv
import datetime as dt
import io
import os
import tempfile
import time
from collections import defaultdict
from pathlib import Path


class TransientError(Exception):
    """少し待てば直るかもしれない失敗（ネットワークが一時的に切れた、など）。"""


def write_atomic(path, text):
    """書きかけのファイルが見えないように、同じフォルダの一時ファイルに書いてから置き換える。"""
    ...  # 自分で書く


def with_retry(func, attempts=3, wait=1.0, sleep=time.sleep):
    """TransientError のときだけ、待つ時間を2倍にしながら、attempts 回まで試す。"""
    ...  # 自分で書く


def summarize(day, text):
    """1日分の CSV の文字から、店ごとの合計を CSV の文字にする。ほかの日の行があれば ValueError。"""
    ...  # 自分で書く


def run_day(day, inbox, outdir, read=None, force=False):
    """1日分を集計する。"done"（書いた）・"skipped"（もう書いてある）・"waiting"（まだ届いていない）を返す。"""
    ...  # 自分で書く


def backfill(start, end, inbox, outdir, read=None):
    """start から end までの毎日を run_day し、{日付: 結果} を返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 一時ファイルは`tempfile.mkstemp(dir=path.parent)`で作る
- 返ってきた番号は`os.fdopen(fd, "w", encoding="utf-8", newline="")`で開く
- 失敗したときの後片付けは`try: … except BaseException: os.unlink(tmp); raise`
- 文字をCSVとして読むのは`csv.DictReader(io.StringIO(text))`、書くのは`csv.writer(io.StringIO(), lineterminator="\n")`
- 日付を1日ずつ進めるのは`dt.date.fromisoformat(start) + dt.timedelta(n)`
<!-- /design -->

```bash
cd 13-data/03-pipeline
python run_pipeline.py 2027-03-24 2027-03-28
python run_pipeline.py 2027-03-24 2027-03-28
cat out/daily/2027-03-26.csv
```

```text
2027-03-24：書いた
2027-03-25：書いた
2027-03-26：書いた
2027-03-27：まだ届いていない
2027-03-28：まだ届いていない
2027-03-24：もう書いてある
2027-03-25：もう書いてある
2027-03-26：もう書いてある
2027-03-27：まだ届いていない
2027-03-28：まだ届いていない
date,store,qty,amount
2027-03-26,三条,80,42210
2027-03-26,北山,69,34720
2027-03-26,駅前,71,36230
```

2回目は、何も書き直さずに終わりました。3月27日は、送り終わった印がないので、待っています。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DATA-003-H1
```

```text
✅ 1 1日分を集計する
✅ 2 書きかけを残さない
✅ 3 何度動かしても同じ
✅ 4 待ってやり直す
✅ 5 読み込みの失敗と作り直し

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DATA-003-Q2`"

    3月27日の`.done`は、朝6時になっても届きませんでした。`run_pipeline.py`は「まだ届いていない」と表示して、正常に終わっています。

    - このままだと、何が困りますか。
    - 誰が・いつ・どうやって気づけるようにしますか（12章の監視とアラートを思い出してください）。

## Claudeと答え合わせしよう

```text
I01-DATA-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 自動で動く仕組みは、二重起動・やり直しが起きる前提で、冪等に作る
    - 書き足すのではなく、日ごとのファイルを置き換える
    - 一時ファイルに書いてから`os.replace`で置き換え、書きかけを見せない
    - やり直すのは、一時的な失敗だけ。待つ時間を延ばしながら、回数を決めて

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 「一時ファイルを残さないように」と出る | 失敗したときに、`os.unlink`で一時ファイルを消したか |
| `OSError`の`Errno 18`（cross-device link）が出る | 一時ファイルを、書き込む先と別の場所（別のファイルシステム）に作っていないか |
| 3月27日が`done`になる | `.csv`ではなく、`.done`があるかで判断したか |
| `ValueError`でも、何回もやり直してしまう | `except TransientError:`だけでやり直しているか |
| 待つ時間が1秒・1秒…のまま | `wait * 2 ** i`のように、回数で延ばしたか |

## 片付け

`out/`フォルダは、Gitには入りません。いらなければ消してかまいません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
rm -rf 13-data/03-pipeline/out
```

!!! next "次のレベル"

    上級では、ワークフローのツール（AirflowやDagsterなど）での依存関係とスケジュール、データの到着を待つ仕組み、失敗したときの通知と、どこからやり直すかの管理を学びます。
