---
id: I01-DB-001
title: 集計と結合
level: 中級
area: データベース
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlite: "3.54"
sources:
  - title: "SQLite：SELECT"
    url: "https://www.sqlite.org/lang_select.html"
  - title: "SQLite：Built-in Aggregate Functions"
    url: "https://www.sqlite.org/lang_aggfunc.html"
  - title: "PostgreSQL Documentation：Aggregate Functions（チュートリアル）"
    url: "https://www.postgresql.org/docs/current/tutorial-agg.html"
---

# 集計と結合

## このページでできるようになること

- `GROUP BY`で、グループごとに合計・件数を出せる
- `WHERE`と`HAVING`の違いを説明し、使い分けられる
- `JOIN`で複数の表をつなぎ、`LEFT JOIN`で「ないもの」を探せる
- 結合で行が増えて、集計を間違える場合に気づける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/01-groupby/cafe.sql` | 最初からある（1月の注文データ） |
| `07-db/01-groupby/run.py` | 最初からある（SQLを実行して結果を表示する） |
| `07-db/01-groupby/queries.py` | 自分で作る（`I01-DB-001-H1`） |

## 案件の場面

!!! case "Issue #50　1月の売上レポートがほしい"

    **森店長より：**
    1月の前半の売上を、次の形で知りたいです。

    1. 日ごとの売上
    2. よく出た商品のトップ3
    3. 売上が大きい分類（5万円以上）
    4. 一度も注文されていない商品（メニューから外すか考えたい）
    5. 10回以上来てくれた常連さん

    **北村さん：** 表計算ソフトに書き出して手で数えるより、SQLで集計しよう。毎月同じSQLで出せるようになるよ。

!!! info "初級の復習"

    `SELECT`・`WHERE`・`ORDER BY`と、表の基本は、初級の「[データベースとSQLの基本](https://takarakagei.github.io/ultimate-it-hands-on/beginner/07-db/01-sql/)」と「[データを変更する・表をつなぐ](https://takarakagei.github.io/ultimate-it-hands-on/beginner/07-db/02-crud-join/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    `GROUP BY`は、レシートの**仕分け**です。
    1月のレシートの山を、日付ごとの箱に分けて入れ（`GROUP BY`）、箱ごとに金額を足します（`SUM`）。「5万円以上の箱だけ見せて」は、箱に分けて足したあとでないと分かりません。これが`HAVING`です。`WHERE`は、箱に入れる**前に**、レシートを選ぶときに使います。

    **例えが合わないところ：** 手で仕分けると、どのレシートも必ずどこかの箱に入ります。SQLの`JOIN`では、相手のいない行（注文のない商品など）は、何も言わずに消えます。消えないようにするには`LEFT JOIN`を使います。

```mermaid
flowchart LR
  A["FROM・JOIN<br>表をつなぐ"] --> B["WHERE<br>行を選ぶ"]
  B --> C["GROUP BY<br>箱に分ける"]
  C --> D["HAVING<br>箱を選ぶ"]
  D --> E["SELECT<br>列を作る"]
  E --> F["ORDER BY・LIMIT<br>並べて切る"]
```

この図は、SQLが**考え方として**処理する順番です。書く順番（`SELECT`が最初）とは違います。

## 仕組みを知ろう

### この案件の表

```mermaid
erDiagram
  customers ||--o{ orders : "注文する"
  orders ||--|{ order_items : "含む"
  menu_items ||--o{ order_items : "注文される"
  customers { int id string name int is_member }
  orders { int id string ordered_on int customer_id }
  order_items { int order_id int item_id int qty }
  menu_items { int id string name string category int price }
```

1つの注文（`orders`）に、何品か（`order_items`）が入っています。値段は`menu_items`にあるので、売上を出すには、3つの表をつなぎます。会員でないお客さまの注文は、`customer_id`が空（`NULL`）です。

### GROUP BYと集計関数

| 関数 | 意味 |
|---|---|
| `COUNT(*)` | 行の数 |
| `COUNT(列)` | その列が`NULL`でない行の数 |
| `SUM(式)` | 合計 |
| `MIN`・`MAX`・`AVG` | 最小・最大・平均 |

`GROUP BY`を使うと、`SELECT`に書けるのは、**グループに分けた列**と**集計関数**だけになります（SQLiteは、ほかの列を書いてもエラーにしないことがありますが、どの行の値が出るかは決まりません）。

### JOINとLEFT JOIN

```mermaid
flowchart TD
  subgraph J["JOIN：両方にある行だけ"]
    J1["ブレンド ↔ 注文あり"] --> J2["結果に出る"]
    J3["抹茶パフェ ↔ 注文なし"] --> J4["消える"]
  end
  subgraph L["LEFT JOIN：左の表の行は全部残る"]
    L1["抹茶パフェ ↔ 注文なし"] --> L2["右の列が NULL で残る"]
    L2 --> L3["WHERE 右の列 IS NULL<br>で「ないもの」を探せる"]
  end
```

!!! info "現場では"

    集計のSQLは、レポートや管理画面で毎日使われます。いちばん多い事故は、**結合で行が増えて、合計が何倍にもなる**ことです（Q2で考えます）。集計の結果がおかしいと感じたら、まず`GROUP BY`を外して、つないだ結果の行を目で見ます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>集計関数（Aggregate function） | 複数の行から1つの値を作る関数。`COUNT`・`SUM`など |
| <span class="term-star">★</span>GROUP BY | 行を、列の値ごとのグループに分ける |
| <span class="term-star">★</span>HAVING | グループに分けて集計したあとで、グループを絞り込む |
| <span class="term-star">★</span>LEFT JOIN | 左の表の行をすべて残して、右の表をつなぐ。相手がなければ右の列は`NULL` |
| ☆NULL | 値がないことを表す特別な値。`= NULL`ではなく`IS NULL`で比べる |

!!! question "考えてみよう　`I01-DB-001-Q1`"

    次の2つのSQLを比べてください（まだ実行しません）。

    ```sql
    -- A
    SELECT COUNT(*), COUNT(customer_id) FROM orders;
    -- B
    SELECT category, SUM(price) FROM menu_items WHERE SUM(price) >= 2000 GROUP BY category;
    ```

    - Aの2つの数は、同じになりますか。違うとしたら、何が違いますか。
    - Bはエラーになります。なぜでしょうか。どう直せばよいでしょうか。

## 動かしてみよう

作業フォルダの`07-db/01-groupby`で、`run.py`にSQLを渡して実行します。`run.py`は、`cafe.sql`を読み込んだデータベースを、その場で作ります。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/07-db/01-groupby
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python run.py "SELECT category, COUNT(*) AS items, MIN(price) AS cheapest, MAX(price) AS highest FROM menu_items GROUP BY category"
```

```text
category | items | cheapest | highest
スイーツ | 4 | 380 | 880
ドリンク | 4 | 450 | 600
フード | 4 | 650 | 1000
```

Q1のAも確かめます。

```bash
python run.py "SELECT COUNT(*) AS all_orders, COUNT(customer_id) AS with_customer FROM orders"
```

```text
all_orders | with_customer
116 | 94
```

注文は116件ありますが、お客さまが分かる注文は94件です。`COUNT(列)`は、`NULL`を数えません。

1つの注文の中身を、3つの表をつないで見てみます。

```bash
python run.py "SELECT o.id, o.ordered_on, m.name, oi.qty FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id JOIN menu_items AS m ON m.id = oi.item_id WHERE o.id = 2"
```

```text
id | ordered_on | name | qty
2 | 2027-01-04 | ブレンドコーヒー | 2
2 | 2027-01-04 | 紅茶 | 2
```

注文は1件ですが、つなぐと2行になりました。この「つなぐと行が増える」ことを、覚えておきましょう。

## 自分で書いてみよう　`I01-DB-001-H1`

Issue #50のレポートのSQLを、5つ書きます。

```mermaid
flowchart LR
  Q["queries.py<br>SQLの文字列を5つ"] --> R["run.py<br>実行して表示"]
  Q --> C["check.py<br>Pythonで数えた答えと比べる"]
```

**作るファイル：** `07-db/01-groupby/queries.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 07-db/01-groupby/queries.py
```

<!-- design:07-db/01-groupby/queries.py -->
**`07-db/01-groupby/queries.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""こもれび珈琲の1月の売上を集計するSQL。"""`
2. 次の5つの変数に、SQLを文字列（`"""…"""`）で入れます。**SQLは自分で考えて**書きます。列の名前と並び順も、表のとおりにします。

    | 変数 | 結果の列 | 内容と並び順 |
    |---|---|---|
    | `SALES_BY_DAY` | `day`, `sales` | 日ごとの売上（数量×値段の合計）。日付の順 |
    | `TOP_ITEMS` | `name`, `qty` | 数量の合計が多い商品の上位3つ。数量の多い順、同じなら名前の順 |
    | `BIG_CATEGORIES` | `category`, `sales` | 売上が50000円以上の分類。売上の多い順 |
    | `NEVER_ORDERED` | `name` | 1回も注文されていない商品。名前の順 |
    | `REGULARS` | `name`, `orders` | 10回以上注文したお客さまと、その回数。回数の多い順、同じなら名前の順 |

**書き方のヒント**

- 表に短い別名を付けると読みやすい：`FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id`
- 列に名前を付けるのは`SUM(oi.qty * m.price) AS sales`
- 並び順を2つ決めるのは`ORDER BY qty DESC, m.name`
- 書いたSQLは、`python run.py`で全部まとめて実行して、結果を目で確かめられる
<!-- /design -->

```bash
python check.py I01-DB-001-H1
```

```text
✅ 1 日ごとの売上
✅ 2 よく出た商品の上位3つ
✅ 3 売上の大きい分類
✅ 4 注文されていない商品
✅ 5 常連のお客さま

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DB-001-Q2`"

    山田さんが「お客さまごとの、使った金額の合計と、注文の回数」を出そうとして、次のSQLを書きました。

    ```sql
    SELECT c.name, SUM(oi.qty * m.price) AS spent, COUNT(*) AS orders
    FROM customers AS c
    JOIN orders AS o ON o.customer_id = c.id
    JOIN order_items AS oi ON oi.order_id = o.id
    JOIN menu_items AS m ON m.id = oi.item_id
    GROUP BY c.id;
    ```

    - `spent`は正しく出ますが、`orders`は、`REGULARS`の回数より大きくなります。なぜでしょうか。
    - `orders`を正しく出すには、どう直せばよいでしょうか。`run.py`で試して確かめてください。

## Claudeと答え合わせしよう

```text
I01-DB-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - `GROUP BY`でグループに分け、集計関数で1つの値にする
    - `WHERE`は集計の前に行を選び、`HAVING`は集計のあとでグループを選ぶ
    - `JOIN`は相手のいない行を消す。「ないもの」は`LEFT JOIN`と`IS NULL`で探す
    - 結合すると行が増える。集計がおかしいときは、つないだ行を目で見る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `misuse of aggregate: SUM()` | 集計関数を`WHERE`に書いていないか。`HAVING`に移す |
| `ambiguous column name: id` | 複数の表にある列は、`o.id`のように表の名前を付ける |
| `NEVER_ORDERED`が空になる | `JOIN`ではなく`LEFT JOIN`にしたか。`IS NULL`で比べているか |
| 期待と実際で、並び順だけが違う | `ORDER BY`の2つ目（同じときの並び）を書いたか |

!!! next "次のレベル"

    上級では、ウィンドウ関数（前日比や順位を出す）、共通テーブル式（`WITH`）、実行計画を見て遅いSQLを速くする方法を学びます。
