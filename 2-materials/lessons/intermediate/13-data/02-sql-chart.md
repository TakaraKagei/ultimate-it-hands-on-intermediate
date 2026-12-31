---
id: I01-DATA-002
title: SQLで集計してグラフにする
level: 中級
area: データ
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlite: "3.54（Python に入っているもの）"
  matplotlib: "3.11"
sources:
  - title: "SQLite：Window Functions"
    url: "https://sqlite.org/windowfunctions.html"
  - title: "SQLite：The WITH Clause（再帰）"
    url: "https://sqlite.org/lang_with.html"
  - title: "SQLite：Date And Time Functions"
    url: "https://sqlite.org/lang_datefunc.html"
  - title: "Python documentation：sqlite3"
    url: "https://docs.python.org/3/library/sqlite3.html"
  - title: "pandas：read_sql_query"
    url: "https://pandas.pydata.org/docs/reference/api/pandas.read_sql_query.html"
  - title: "Matplotlib：savefig"
    url: "https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.savefig.html"
  - title: "Matplotlib：Fonts in Matplotlib"
    url: "https://matplotlib.org/stable/users/explain/text/fonts.html"
---

# SQLで集計してグラフにする

## このページでできるようになること

- SQLのウィンドウ関数で、移動平均と前週比を出せる
- 「売れなかった日」が抜けていると、集計がずれる理由を説明し、日付の表で埋められる
- 集計した結果を、傾向が読み取れるグラフにして保存できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `13-data/02-sql-chart/data/sales.csv` | 最初からある（3店舗・商品ごとの日々の売上。2027年2月1日〜3月28日の8週間） |
| `13-data/02-sql-chart/try_lag.py` | 最初からある（「7行前」と比べると、どうなるか） |
| `13-data/02-sql-chart/show_trend.py` | 最初からある（結果を表示し、グラフを保存する） |
| `13-data/02-sql-chart/trend.py` | 自分で作る（`I01-DATA-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    13章の最初に描いた自分の構成図（`13-data/01-pandas/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のSQLite・集計・グラフのところです
    - 図の集計に、作る数字（7日の移動平均・前週比）を書きこもう

## 案件の場面

!!! case "Issue #47　「駅前店のキャンペーン、効果はあった？」"

    **森店長より：**
    3月1日から、駅前店だけで「朝のセット割」を始めました。売上は増えているのでしょうか。日によってばらつくので、よく分かりません。

    **佐倉さん：** 毎日の売上は、土日に増えて平日に減るので、そのままでは傾向が見えにくいんだ。7日の**移動平均**でならすと、曜日の波が消えて、流れが見える。あと、北山店は2月23日に機械の点検で休んでいるから、そこで集計がずれないように気をつけよう。

!!! info "初級の復習"

    SQLの`GROUP BY`は、この中級の07章01、データの流れの全体は、初級の「[データ活用の全体像](https://takarakagei.github.io/ultimate-it-hands-on/beginner/13-data/01-pipeline/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    移動平均は、<strong>体重計の「1週間の平均」</strong>です。毎朝の体重は、前の日に何を食べたかで上がったり下がったりします。でも、7日分の平均を毎日計算すれば、本当に増えているのか減っているのかが分かります。

    前週比は、**先週の同じ曜日と比べる**ことです。月曜日と土曜日を比べても意味がないので、7日前と比べます。

    **例えが合わないところ：** 体重は毎日量れますが、お店は休む日があります。休んだ日を「なかったこと」にすると、「7日前」が8日前になってしまいます。

```mermaid
flowchart LR
  A["日ごとの売上<br>土日に上がり、平日に下がる"] --> B["7日の移動平均<br>曜日の波が消える"]
  A --> C["週ごとの合計"] --> D["前週比<br>先週と比べて何%か"]
  B --> G["グラフ"]
```

## 仕組みを知ろう

### ウィンドウ関数

`GROUP BY`は、行をまとめて1行にします。**ウィンドウ関数**は、行はそのままにして、「まわりの行」を見た計算を足します。

```sql title="一般形"
SELECT 列名,
       関数(列名) OVER (                 -- AVG（平均）・SUM（合計）・LAG（1つ前の行の値）など
           PARTITION BY 列名             -- この列ごとに分けて計算する（なくてもよい）
           ORDER BY 列名                 -- この列の順に並べる
           ROWS BETWEEN 数 PRECEDING AND CURRENT ROW   -- 数行前から今の行までを見る（なくてもよい）
       ) AS 別名
FROM 表名
```

`AVG(列名)`は平均です。たとえば、店ごとの7日の移動平均は、次のようになります。

```sql
SELECT date, store, amount,
       AVG(amount) OVER (
           PARTITION BY store              -- 店ごとに
           ORDER BY date                   -- 日付の順に並べて
           ROWS BETWEEN 6 PRECEDING AND CURRENT ROW  -- 6行前から今の行まで
       ) AS ma
FROM daily
```

| 部分 | 意味 |
|---|---|
| `PARTITION BY store` | 店ごとに分けて計算する |
| `ORDER BY date` | 日付の順に並べる |
| `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` | 今の行と、その前の6行（合わせて7行）を見る |
| `LAG(amount) OVER (...)` | 1つ前の行の値 |

SQLiteは、3.25.0からウィンドウ関数を使えます（Pythonに入っているSQLiteは、それより新しいものです）。

### 抜けている日に気をつける

ウィンドウ関数の`ROWS`や`LAG`は、**行**を数えます。日付を数えるわけではありません。北山店の、売れた日だけの表で「7行前」を見ると、こうなりました（`try_lag.py`）。

```text
日付        売上    7行前の日付  7行前の売上
2027-02-28   58770  2027-02-20    65860
2027-03-01   33620  2027-02-21    55540
2027-03-02   33770  2027-02-22    33780
2027-03-03   41470  2027-02-24    31190
```

3月1日（月曜日）の「7行前」は、2月21日（日曜日）になっています。2月23日の行がないので、そこから後ろが1日ずれました。月曜日の売上を日曜日と比べてしまい、北山店の売上が大きく下がったように見えます。

```mermaid
flowchart TD
  A["日付の表を作る<br>2/1, 2/2, …, 3/28<br>（WITH RECURSIVE）"] --> C["CROSS JOIN<br>日付 × 店"]
  B["店の一覧"] --> C
  C --> D["LEFT JOIN 売上<br>ない日は 0"]
  D --> E["ここで初めて<br>ROWS・LAG を使う"]
```

まず「すべての日付 × すべての店」の表を作り、売上を`LEFT JOIN`でつなぎ、ない日は`COALESCE(..., 0)`で0にします。こうすれば、1行＝1日になり、「7行前」＝「7日前」になります。

### 週ごとにまとめる

週を「月曜日はじまり」で表すには、その日から、月曜日までの日数を引きます。SQLiteの`strftime('%w', date)`の値：日曜日＝0、月曜日＝1…土曜日＝6。

```sql
date(date, '-' || ((CAST(strftime('%w', date) AS INTEGER) + 6) % 7) || ' days')
```

| 曜日 | `%w` | `(%w + 6) % 7` | 引く日数 |
|---|---|---|---|
| 月 | 1 | 0 | 0日（その日） |
| 水 | 3 | 2 | 2日 |
| 日 | 0 | 6 | 6日 |

### グラフの文字

matplotlibの最初の設定のフォントには、日本語の文字がありません。そのまま日本語のラベルを付けると、次の警告が出て、文字が四角になりました。

```text
UserWarning: Glyph 19977 (\N{CJK UNIFIED IDEOGRAPH-4E09}) missing from font(s) DejaVu Sans.
```

このレッスンでは、どの環境でも同じに描けるように、ラベルを英語（`Sanjo`など）にします。日本語で描きたいときは、日本語のフォントを入れて、matplotlibに指定します。

!!! info "現場では"

    - 「売上が0の日」と「データがない日」は違います。休みの日は0でよいですが、レジのデータが届いていない日は、0にすると間違えます。どちらかを確かめてから埋めます
    - 平均は、休みの日の0に引っ張られます。休みが多い店では、「営業日だけの平均」も一緒に出すことがあります
    - グラフは、生の値を薄く、移動平均を濃く重ねると、ばらつきと傾向が同時に見えます

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ウィンドウ関数（Window function） | 行をまとめずに、まわりの行を見た計算（平均・前の行の値など）を足す |
| <span class="term-star">★</span>移動平均（Moving average） | 直前の決まった期間の平均を、1日ずつずらしながら出したもの |
| ☆前週比（Week over week） | 今週の値が、先週の何%か |
| ☆日付の表（Calendar table） | 抜けのない日付の一覧。集計の土台にする |

!!! question "考えてみよう　`I01-DATA-002-Q1`"

    北山店の2月23日（休み）の売上を0として、7日の移動平均を出しました。2月23日から3月1日までの7日間、移動平均は36,000円ほどに下がっています。

    - 「北山店の売上が、この週だけ落ちた」と言ってよいですか。
    - 休みの日を0にする代わりに、行ごと外して平均を出すと、どんな問題がありますか。どちらの出し方がよいかは、何によって決まりますか。

## 自分で書いてみよう　`I01-DATA-002-H1`

売上をSQLiteに入れ、SQLで集計し、グラフにする道具を作ります。

```mermaid
flowchart TD
  L["load<br>CSV → SQLite の sales 表"] --> D["daily<br>日付 × 店、ない日は 0"]
  D --> M["moving_average<br>7日の平均"]
  D --> W["week_over_week<br>週の合計と前週比"]
  M --> P["plot_moving_average<br>PNG に保存"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`trend.py`で、売上をSQLで集計し、移動平均を折れ線グラフにして保存します。

- `load`・`daily`：売上のCSVをSQLiteに入れ、日ごと・店ごとの売上を出す（売れなかった日は0）
- `moving_average`・`week_over_week`：直前7日の平均と、前の週との比を、SQLで求める
- `plot_moving_average`：移動平均を、店ごとの折れ線グラフにしてPNGで保存する

集計はSQLで行い、結果をpandasの表で受け取って、matplotlibでグラフにします。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | SQLの結果を表で受け取る | `daily`・`moving_average`・`week_over_week`で、SQLの結果を表で返す |
| 2 | 画面のない所で、ファイルに描く準備 | ファイルの最初。`plot_moving_average`で、画面を使わずにPNGに描く |
| 3 | 図と、描く場所を作る | `plot_moving_average`の最初 |
| 4 | 店ごとに折れ線を描く | `plot_moving_average`で、店ごとに線を描く |
| 5 | 軸の名前・線の名前の一覧・目盛りの線を付ける | `plot_moving_average`で、グラフを読みやすくする |
| 6 | ファイルに保存して、閉じる | `plot_moving_average`の最後 |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. SQLの結果を表で受け取る

**目的：** `daily`などの関数は、SQLで集計した結果を、pandasの表にして返します。表にしておくと、そのまま表示したり、グラフにしたりできます。

`pd.read_sql_query(SQL, 接続)`は、SQLの結果を、pandasの表にします。

```pycon
>>> import sqlite3
>>> import pandas as pd
>>> conn = sqlite3.connect(":memory:")
>>> conn.execute("CREATE TABLE sales (date TEXT, store TEXT, amount INTEGER)")
<sqlite3.Cursor object at 0x109e4aac0>
>>> conn.executemany("INSERT INTO sales VALUES (?, ?, ?)", [("2027-03-01", "三条", 480), ("2027-03-02", "三条", 960), ("2027-03-01", "北山", 550)])
<sqlite3.Cursor object at 0x109e4ab40>
>>> df = pd.read_sql_query("SELECT date, store, SUM(amount) AS amount FROM sales GROUP BY date, store ORDER BY date, store", conn)
>>> df
         date store  amount
0  2027-03-01    三条     480
1  2027-03-01    北山     550
2  2027-03-02    三条     960
```

`conn.execute(…)`の行に出る`<sqlite3.Cursor …>`は、気にしなくてかまいません（07章02）。

#### 2. 画面のない所で、ファイルに描く準備

**目的：** `plot_moving_average`は、グラフを画面へ出さずに、PNGのファイルとして描きます。テストや、画面のないサーバーでも動くようにするための設定です。

`matplotlib.use("Agg")`は、画面へ出さず、ファイルへ描くための設定です。`import matplotlib.pyplot`より前に書きます。ファイル全体の形にある`# noqa: E402`は、書き方を調べる道具に「`import`が途中にあるのは、わざとです」と伝える印です。

```pycon
>>> import matplotlib
>>> matplotlib.use("Agg")
>>> import matplotlib.pyplot as plt
```

#### 3. 図と、描く場所を作る

**目的：** `plot_moving_average`は、まず図（グラフ全体）と、グラフを描く場所を作ってから、そこに線を描きます。

`fig, ax = plt.subplots()`で、図（fig）と、グラフを描く場所（ax）を作ります。`figsize=(横, 縦)`は、図の大きさ（インチ）です。

```pycon
>>> fig, ax = plt.subplots(figsize=(6, 3))
```

#### 4. 店ごとに折れ線を描く

**目的：** `plot_moving_average`は、店ごとに、日付を横、売上の移動平均を縦にした折れ線を描きます。表を店ごとに分けて取り出す書き方と、線を描く書き方を試します。

`df.groupby("store")`を`for`で回すと、店の名前と、その店の行だけの表が、順に取り出せます。`ax.plot(横, 縦, label=線の名前)`で折れ線を描きます。`plot`は描いた線のリストを返すので、`[0]`で1本目を取り出します。線の`get_color()`で、その線の色が分かります（同じ店の2本の線を、同じ色でそろえるのに使います）。

```pycon
>>> LABELS = {"三条": "Sanjo", "北山": "Kitayama"}
>>> for store, part in df.groupby("store"):
...     line = ax.plot(pd.to_datetime(part["date"]), part["amount"], label=LABELS.get(store, store))[0]
...     print(store, line.get_color())
...
三条 (0.12156862745098039, 0.4666666666666667, 0.7058823529411765)
北山 (1.0, 0.4980392156862745, 0.054901960784313725)
```

色は、赤・緑・青の割合（0〜1）のタプルで表されます。線の名前は、上の「グラフの文字」のとおり、英語にしています（日本語の文字がないフォントだと、表示できないため）。

#### 5. 軸の名前・線の名前の一覧・目盛りの線を付ける

**目的：** 線を描いただけでは、何のグラフか分かりません。`plot_moving_average`は、軸の名前・どの線がどの店か・目盛りの線を付けます。

`set_xlabel`・`set_ylabel`は軸の名前、`legend()`は線の名前の一覧、`grid`は目盛りの線です（`alpha`は線の濃さ）。

```python title="一般形"
ax.set_xlabel("横の軸の名前")
ax.set_ylabel("縦の軸の名前")
ax.legend()                     # 線の名前の一覧を出す
ax.grid(alpha=濃さ)             # 目盛りの線（濃さは 0〜1）
fig.savefig("ファイル名", dpi=細かさ)   # 図をファイルに保存する
```

```pycon
>>> ax.set_xlabel("date")
Text(0.5, 0, 'date')
>>> ax.set_ylabel("sales (JPY)")
Text(0, 0.5, 'sales (JPY)')
>>> ax.legend()
<matplotlib.legend.Legend object at 0x10f66be00>
>>> ax.grid(alpha=0.3)
```

`Text(…)`や`<matplotlib.legend.Legend …>`は、作ったものの表示なので、気にしなくてかまいません。

#### 6. ファイルに保存して、閉じる

**目的：** 最後に、図をPNGのファイルに保存し、図を閉じてメモリを空けます。

`tight_layout()`は、文字がはみ出さないように並べます。`savefig`はファイルに保存（`dpi`は細かさ）、`plt.close(fig)`は図を閉じてメモリを空けます。

```pycon
>>> fig.tight_layout()
>>> fig.savefig("try_plot.png", dpi=100)
>>> plt.close(fig)
```

作業フォルダにできた`try_plot.png`を開いて見てから、消してかまいません。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `13-data/02-sql-chart/trend.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 13-data/02-sql-chart/trend.py
```

<!-- design:13-data/02-sql-chart/trend.py -->
**`13-data/02-sql-chart/trend.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`csv`・`sqlite3`・`pandas`・`matplotlib`を使います。matplotlibは、画面のない環境でも描けるように、`matplotlib.use("Agg")`を`pyplot`より先に書きます。
2. 次の関数を、**中身を自分で考えて**書きます。集計は、SQLで書きます。

    | 関数 | すること |
    |---|---|
    | `load(csv_path)` | メモリの中のSQLite（`":memory:"`）に`sales`表（`date`, `store`, `item`, `qty`, `amount`。数の列は`INTEGER`）を作り、CSVを入れて、接続を返す |
    | `daily(conn)` | 最初の日から最後の日までのすべての日 × すべての店の売上。売れなかった日は0。列は`date`, `store`, `amount` |
    | `moving_average(conn, days=7)` | `daily`の表に、その日を含む直前`days`日の平均`ma`（小数1けた）を足す。`days`日そろわない最初の日は`NULL` |
    | `week_over_week(conn)` | 週（月曜日の日付で表す）ごと・店ごとの合計`amount`と、前の週との比`vs_prev`（%、小数1けた）。最初の週は`NULL`。列は`week`, `store`, `amount`, `vs_prev` |
    | `plot_moving_average(df, path)` | `moving_average`の結果を、店ごとの折れ線グラフにして、PNGで`path`に保存する |

    SQLの結果は、`pd.read_sql_query(sql, conn)`で、pandasの表にして返します。どの表も、日付（週）・店の順に並べます。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="13-data/02-sql-chart/trend.py（ファイル全体の形）"
"""売上をSQLiteに入れ、SQLで日ごと・7日の移動平均・前週比を出して、グラフにする。"""

import csv
import sqlite3

import matplotlib

matplotlib.use("Agg")  # 画面のない環境でも、ファイルに描けるようにする
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def load(csv_path):
    """CSV を、メモリの中の SQLite の sales 表に入れて、接続を返す。"""
    ...  # 自分で書く


def daily(conn):
    """すべての日・すべての店の売上（売れなかった日は 0）。列は date, store, amount。"""
    ...  # 自分で書く


def moving_average(conn, days=7):
    """日ごとの売上に、直前 days 日（その日を含む）の平均 ma を足す。そろわない最初の日は NULL。"""
    ...  # 自分で書く


def week_over_week(conn):
    """週（月曜はじまり）ごと・店ごとの売上と、前の週との比（%、小数1けた）。最初の週は NULL。"""
    ...  # 自分で書く


def plot_moving_average(df, path):
    """moving_average の結果を、店ごとの折れ線グラフにして PNG に保存する。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 日付の表は、次のように作れる

    ```sql
    WITH RECURSIVE days(date) AS (
        SELECT MIN(date) FROM sales
        UNION ALL
        SELECT date(date, '+1 day') FROM days WHERE date < (SELECT MAX(date) FROM sales)
    )
    ```

- 同じ`OVER (...)`を何度も書くときは、`WINDOW w AS (...)`で名前を付けられる
- 「そろった数」は`COUNT(*) OVER w`で数えられる。`CASE WHEN ... THEN ... END`の`ELSE`を書かなければ`NULL`になる
- 前の週の値は`LAG(amount) OVER (PARTITION BY store ORDER BY week)`
- グラフは`fig, ax = plt.subplots()`、`ax.plot(...)`、`fig.savefig(path)`、最後に`plt.close(fig)`
<!-- /design -->

```bash
cd 13-data/02-sql-chart
python show_trend.py
```

```text
== 7日の移動平均（3月1日〜3日）
      date store  amount      ma
2027-03-01    三条   43560 54755.7
2027-03-01    北山   33620 36065.7
2027-03-01    駅前   47940 47687.1
（途中は省略）

== 前週比（%）
store          三条     北山     駅前
week
2027-02-01    NaN    NaN    NaN
2027-02-08  110.7  105.0   94.7
2027-02-15   98.0   96.7   99.0
2027-02-22   96.7   86.2  102.4
2027-03-01   98.9  115.7  131.3
2027-03-08  101.1  108.4   97.6
2027-03-15  102.4   92.7  103.7
2027-03-22  101.1   99.9   97.0

chart.png に保存しました
```

保存された`chart.png`は、手元では次のようになりました。

![3店舗の売上と7日の移動平均。駅前店の線が、3月1日から上がっている](img/moving_average.png)

駅前店（緑）の移動平均は、2月は47,000円前後でしたが、3月1日から上がり、60,000円前後で続いています。3月1日の週の前週比は131.3%で、その後は100%前後です。上がった水準が、そのまま続いていると読めます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DATA-002-H1
```

```text
✅ 1 SQLiteに入れる
✅ 2 売れなかった日も並べる
✅ 3 移動平均
✅ 4 前週比
✅ 5 グラフを保存する

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DATA-002-Q2`"

    森店長が「駅前店のセット割で、売上が3割増えた。ほかの店でも始めよう」と言いました。

    - このグラフと前週比から、言えることと、まだ言えないことは何ですか。
    - セット割の効果を、もっと確かめるには、どんなデータや比べ方があるとよいですか。

## Claudeと答え合わせしよう

```text
I01-DATA-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ウィンドウ関数は、行をまとめずに、まわりの行を見た計算ができる
    - `ROWS`や`LAG`は行を数える。抜けている日を、日付の表で埋めてから使う
    - 曜日の波は、7日の移動平均や、同じ曜日との比較でならす
    - 「0の日」と「データがない日」を区別する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `daily`が165行になる | 北山店の休みの日を、日付の表と`LEFT JOIN`で埋めたか |
| 最初の6日にも平均が出る | そろった数（`COUNT(*) OVER w`）が`days`のときだけ出しているか |
| 週の日付が日曜日になる | `%w`は日曜日が0。`(%w + 6) % 7`日を引いたか |
| グラフの文字が四角になる | 日本語のフォントがない。ラベルを英語にするか、日本語のフォントを指定する |

## 片付け

`chart.png`は、Gitには入りません。いらなければ消してかまいません。

!!! next "次のレベル"

    上級では、効果を正しく比べる方法（A/Bテスト・比較対象を置く）、季節の波を取り除く時系列の分析、BIツールやダッシュボードでの見せ方を学びます。
