---
id: I01-DB-002
title: 表の設計と正規化
level: 中級
area: データベース
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlite: "3.54"
sources:
  - title: "SQLite：CREATE TABLE"
    url: "https://www.sqlite.org/lang_createtable.html"
  - title: "SQLite：Foreign Key Support"
    url: "https://www.sqlite.org/foreignkeys.html"
  - title: "SQLite：UPSERT"
    url: "https://www.sqlite.org/lang_upsert.html"
  - title: "PostgreSQL Documentation：Constraints"
    url: "https://www.postgresql.org/docs/current/ddl-constraints.html"
---

# 表の設計と正規化

## このページでできるようになること

- 1枚の大きな表で起きる問題（更新の漏れ・矛盾）を説明できる
- 「1つの事実は1か所に」の考え方（正規化）で、表を分けられる
- 主キー・外部キー・`UNIQUE`・`CHECK`・`NOT NULL`で、データベースに間違ったデータを断らせられる
- 「今の値段」と「注文したときの値段」のように、時間で変わる値を正しく持てる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/02-normalize/orders_flat.csv` | 最初からある（今まで表計算ソフトで管理していた注文） |
| `07-db/02-normalize/schema.sql` | 自分で作る（`I01-DB-002-H1`） |
| `07-db/02-normalize/load.py` | 自分で作る（`I01-DB-002-H1`） |

## 案件の場面

!!! case "Issue #52　表計算ソフトの注文表を、データベースに移す"

    **森店長より：**
    今は、注文を表計算ソフトの1枚の表で管理しています。鈴木さんの電話番号が変わったので直したら、直し忘れた行が残っていて、どれが正しいか分からなくなりました。
    それと、2月10日からカフェラテを550円に値上げしたのですが、前の注文の金額まで変わってしまうと困ります。

    **北村さん：** 表を分けて、データベースに移そう。分け方を間違えると、あとで直すのがとても大変だから、ここは丁寧に設計しよう。

## まずイメージをつかもう

!!! analogy "例えると"

    正規化は、お店の**台帳を分ける**ことです。
    注文のたびに、お客さまの名前・電話番号・商品の分類まで、毎回全部書いている注文票を想像してください。電話番号が変わったら、過去の注文票を全部書き直す必要があります。
    そこで、**お客さま台帳**・**メニュー台帳**・**注文台帳**に分けます。注文票には「お客さま番号3」「商品番号2」とだけ書きます。電話番号は、お客さま台帳の1か所だけ直せば済みます。

    **例えが合わないところ：** 紙の台帳なら、注文票に番号を書き間違えても、だれも止めてくれません。データベースは、**外部キー**の制約で「お客さま台帳にない番号」を断ってくれます。

```mermaid
flowchart LR
  subgraph FLAT["1枚の表"]
    F1["注文1 鈴木 080-… カフェラテ ドリンク 520"]
    F2["注文1 鈴木 080-… プリン スイーツ 380"]
    F3["注文5 鈴木 080-… カフェラテ ドリンク 520"]
  end
  FLAT --> C["customers<br>鈴木 080-…（1か所）"]
  FLAT --> M["menu_items<br>カフェラテ ドリンク 550（今の値段）"]
  FLAT --> O["orders / order_items<br>注文1 → 鈴木の番号<br>カフェラテの番号 520円（そのときの値段）"]
```

## 仕組みを知ろう

### 1枚の表で起きる問題

| 問題 | 例 |
|---|---|
| **更新の漏れ** | 鈴木さんの電話番号が10行にある。1行直し忘れると、矛盾する |
| **登録できない** | まだ注文されていない新メニューを、どこにも書けない |
| **消すと消える** | 田中さんの注文を全部消すと、田中さんの電話番号も消える |

原因は、**1つの事実（鈴木さんの電話番号）が、何か所にも書いてある**ことです。正規化は、「1つの事実は1か所に」書くように表を分けることです。

### 分けるときの考え方

1. **繰り返しを外に出す**：1つの注文に何品も入るなら、品ごとの行（`order_items`）に分ける
2. **キーに関係ない情報を外に出す**：電話番号は「注文」ではなく「お客さま」の情報なので、`customers`に移す。分類は「商品」の情報なので、`menu_items`に移す
3. **時間で変わる値に気をつける**：今の値段は`menu_items`に置く。注文したときの値段は、あとから変わってはいけないので、`order_items`に**わざと**残す

3つ目は、「1か所に」の例外に見えますが、そうではありません。「今の値段」と「2月1日に売ったときの値段」は、**違う事実**です。

```mermaid
erDiagram
  customers ||--o{ orders : "注文する"
  orders ||--|{ order_items : "含む"
  menu_items ||--o{ order_items : "注文される"
  customers { int id PK string name string phone UK }
  menu_items { int id PK string name UK string category int price }
  orders { int id PK string ordered_on int customer_id FK }
  order_items { int order_id PK int item_id PK int unit_price int qty }
```

### 制約：データベースに断らせる

| 制約 | 意味 | この案件での例 |
|---|---|---|
| `PRIMARY KEY` | 行を見分ける列。重ならず、空でない | `orders.id`、`order_items`は`(order_id, item_id)`の組 |
| `REFERENCES`（外部キー） | ほかの表にある値しか入れられない | `orders.customer_id`は`customers.id`にある番号だけ |
| `UNIQUE` | 同じ値を2回入れられない | 電話番号、商品の名前 |
| `CHECK` | 条件に合う値だけ | `qty >= 1`、`price > 0` |
| `NOT NULL` | 空を入れられない | 商品の名前、値段 |

プログラムでも確かめますが、プログラムにはバグがあるかもしれません。データベースの制約は、**どのプログラムから入れても必ず働く、最後の砦**です。

!!! warning "SQLiteの外部キー"

    SQLiteは、外部キーの確認が**最初は無効**です。接続するたびに`PRAGMA foreign_keys = ON`を実行します。PostgreSQLでは、いつも有効です。

!!! info "現場では"

    表の設計は、あとから変えるのがいちばん大変な部分です。データが何百万行も入ってから表を分け直すと、移す作業に何時間もかかり、そのあいだサービスを止めることもあります。設計の段階で、ER図を描いてチームでレビューします。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>正規化（Normalization） | 1つの事実を1か所に書くように、表を分けること |
| <span class="term-star">★</span>主キー（Primary key） | 表の中で、行を1つに決められる列（または列の組） |
| <span class="term-star">★</span>外部キー（Foreign key） | ほかの表の主キーを指す列。ない値を入れられなくする |
| <span class="term-star">★</span>制約（Constraint） | 表に入れてよい値の決まり。決まりに合わないデータを断る |
| ☆ER図 | 表（Entity）と、表どうしの関係（Relationship）を描いた図 |
| ☆UPSERT | なければ追加し、あれば更新する（または何もしない）書き方 |

!!! question "考えてみよう　`I01-DB-002-Q1`"

    `orders_flat.csv`の1行目は、次のようになっています。

    ```text
    order_id,ordered_on,customer_name,customer_phone,item_name,category,price,qty
    ```

    - それぞれの列は、「注文」「お客さま」「商品」「注文の中の1品」のどれについての情報でしょうか。
    - `price`は、「商品」の情報でしょうか、「注文の中の1品」の情報でしょうか。店長の2つ目の困りごとを読んで考えてください。

## 動かしてみよう

作業フォルダの`07-db/02-normalize`で、1枚の表の中を見てみます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/07-db/02-normalize
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
grep -c "鈴木" orders_flat.csv
grep "鈴木" orders_flat.csv | head -4
```

```text
10
1,2027-02-01,鈴木,080-3333-4444,カフェラテ,ドリンク,520,2
1,2027-02-01,鈴木,080-3333-4444,プリン,スイーツ,380,1
1,2027-02-01,鈴木,080-3333-4444,紅茶,ドリンク,480,2
5,2027-02-03,鈴木,080-3333-4444,カフェラテ,ドリンク,520,2
```

鈴木さんの電話番号は、10か所に書いてあります。カフェラテの値段も見てみましょう。

```bash
grep "カフェラテ" orders_flat.csv
```

2月10日の注文から、値段が550円になっています。この「注文したときの値段」は、正規化したあとも残す必要があります。

## 自分で書いてみよう　`I01-DB-002-H1`

Issue #52のために、表を設計して、データを移します。

```mermaid
flowchart TD
  R["CSVの1行"] --> C{"電話番号がある？"}
  C -->|"ある"| C1["customers に入れる<br>（あれば何もしない）"]
  C -->|"ない"| C2["customer_id = NULL"]
  C1 --> M["menu_items に入れる<br>（あれば値段を上書き＝今の値段）"]
  C2 --> M
  M --> O["orders に入れる<br>（あれば何もしない）"]
  O --> I["order_items に入れる<br>unit_price ＝ この行の値段"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと、1つの大きなCSV（注文の記録）を、正規化した4つの表（顧客・商品・注文・注文の明細）に分けて入れます。`schema.sql`に表の形を書き、`load.py`に入れるプログラムを書きます。

- `create_db`：データベースにつなぎ、外部キーの確認を有効にして、`schema.sql`を実行する
- `load`：CSVを1行ずつ読み、顧客と商品はまだなければ入れ、その番号を使って注文と明細を入れる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | SQLをまとめて実行する・外部キーを確かめる | `create_db`で、`schema.sql`の全部の`CREATE TABLE`を実行する |
| 2 | あれば何もしない・あれば上書き | `load`で、同じ顧客や商品を2回入れないようにする |
| 3 | 入れた行の番号を取り出す | `load`で、顧客や商品の番号を調べて、注文や明細に入れる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. SQLをまとめて実行する・外部キーを確かめる

**目的：** `create_db`は、`schema.sql`に書いたいくつもの`CREATE TABLE`を、まとめて実行します。SQLiteは、はじめは外部キー（ほかの表の番号を指す列）を確かめないので、確かめるように設定します。

`sqlite3.connect(":memory:")`は、ファイルを作らず、メモリの中だけにデータベースを作ります（試すのに便利です）。`executescript(SQLの文字)`は、`;`で区切った、いくつものSQLをまとめて実行します。`PRAGMA foreign_keys = ON`は、SQLiteで外部キーの確認を有効にする命令です（SQLiteは、はじめは確かめません）。

```pycon
>>> import sqlite3
>>> con = sqlite3.connect(":memory:")
>>> con.execute("PRAGMA foreign_keys = ON")
<sqlite3.Cursor object at 0x107b56c40>
>>> con.executescript("CREATE TABLE menu (id INTEGER PRIMARY KEY, name TEXT UNIQUE, price INTEGER); CREATE TABLE sold (item_id INTEGER REFERENCES menu(id));")
<sqlite3.Cursor object at 0x107b56cc0>
>>> con.execute("INSERT INTO sold VALUES (99)")
Traceback (most recent call last):
  ...
sqlite3.IntegrityError: FOREIGN KEY constraint failed
```

番号99の商品は`menu`にないので、外部キーの確認でエラーになりました。

| 行 | すること |
|---|---|
| `sqlite3.connect(":memory:")` | ファイルを作らず、メモリの中にデータベースを作る（試すのに便利） |
| `con.execute("PRAGMA foreign_keys = ON")` | 外部キーの確認を有効にする（`create_db`） |
| `con.executescript("CREATE TABLE …; CREATE TABLE …;")` | `;`で区切った2つのSQLを、まとめて実行する（`create_db`） |
| `con.execute("INSERT INTO sold VALUES (99)")` | `menu`にない番号を入れようとすると、エラーで止まる |

`<sqlite3.Cursor object at …>`は、`execute`が返したもの（カーソル）の表示です。数字は毎回変わります。気にしなくてかまいません。

#### 2. あれば何もしない・あれば上書き

**目的：** CSVには、同じ顧客や同じ商品が何度も出てきます。`load`は、まだなければ入れ、もうあれば入れないようにします（商品の値段は、新しいほうで上書きできます）。

`ON CONFLICT (列) DO NOTHING`は、同じ値がもうあれば何もしません。`DO UPDATE SET price = excluded.price`は、あれば値段を、入れようとした値（`excluded`）で上書きします。

```pycon
>>> con.execute("INSERT INTO menu (name, price) VALUES ('ブレンド', 450)")
<sqlite3.Cursor object at 0x107b56dc0>
>>> con.execute("INSERT INTO menu (name, price) VALUES ('ブレンド', 480) ON CONFLICT (name) DO NOTHING")
<sqlite3.Cursor object at 0x107b56cc0>
>>> con.execute("SELECT name, price FROM menu").fetchall()
[('ブレンド', 450)]
>>> con.execute("INSERT INTO menu (name, price) VALUES ('ブレンド', 480) ON CONFLICT (name) DO UPDATE SET price = excluded.price")
<sqlite3.Cursor object at 0x107b56cc0>
>>> con.execute("SELECT name, price FROM menu").fetchall()
[('ブレンド', 480)]
```

| 行 | すること |
|---|---|
| `INSERT … ('ブレンド', 450)` | 1回目は、そのまま入る |
| `INSERT … ON CONFLICT (name) DO NOTHING` | 同じ名前があるので、何もしない。値段は450のまま |
| `INSERT … ON CONFLICT (name) DO UPDATE SET price = excluded.price` | 同じ名前があるので、入れようとした480で上書きする |

#### 3. 入れた行の番号を取り出す

**目的：** 注文の表には顧客の番号を、明細の表には商品の番号を入れます。`load`は、名前から番号を調べて取り出します。

`fetchone()`は1行をタプルで返すので、`[0]`で1つめの列を取り出します。

```pycon
>>> con.execute("SELECT id FROM menu WHERE name = ?", ("ブレンド",)).fetchone()
(1,)
>>> con.execute("SELECT id FROM menu WHERE name = ?", ("ブレンド",)).fetchone()[0]
1
```

`("ブレンド",)`のように、1つだけのタプルには、最後に`,`が要ります。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `07-db/02-normalize/schema.sql`
- `07-db/02-normalize/load.py`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 07-db/02-normalize/schema.sql 07-db/02-normalize/load.py
```

<!-- design:07-db/02-normalize/schema.sql -->
**`07-db/02-normalize/schema.sql`の設計**

上のER図の4つの表を、`CREATE TABLE`で作ります。**制約は自分で考えて**付けます。次の間違ったデータが、すべて断られるようにします。

| 断るデータ | 使う制約 |
|---|---|
| 同じ電話番号のお客さまを、もう1人登録する | ？ |
| 同じ名前の商品を、もう1つ登録する | ？ |
| 数量が0の明細 | ？ |
| 存在しない注文の明細、存在しないお客さまの注文 | ？ |
| 値段が空の商品 | ？ |

**書き方のヒント**

- 2つの列の組を主キーにするのは、列を書いたあとに`PRIMARY KEY (order_id, item_id)`
- 外部キーは、列の後ろに`REFERENCES customers(id)`
- `orders.customer_id`は、会員でない注文のために`NULL`を許す（`NOT NULL`を付けない）
<!-- /design -->

<!-- design:07-db/02-normalize/load.py -->
**`07-db/02-normalize/load.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。
2. `import csv`、`import sqlite3`、`from pathlib import Path`と、`HERE = Path(__file__).resolve().parent`を書きます。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `create_db(path=":memory:")` | 接続を作り、`PRAGMA foreign_keys = ON`を実行し、`schema.sql`を`executescript`で実行して、接続を返す |
    | `load(con, csv_path)` | CSVの行を、上の図の順番で4つの表に入れる |

4. 最後に、`if __name__ == "__main__":`の中で、`create_db()`と`load()`を呼び、4つの表の行の数を表示します。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="07-db/02-normalize/load.py（ファイル全体の形）"
"""1枚の表（orders_flat.csv）のデータを、正規化した表に入れる。"""

import csv
import sqlite3
from pathlib import Path

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def create_db(path=":memory:"):
    """schema.sql で表を作った接続を返す。外部キーの確認を有効にする。"""
    ...  # 自分で書く


def load(con, csv_path):
    """CSVの行を、4つの表に入れる。同じお客さま・商品・注文は1回だけ入れる。"""
    ...  # 自分で書く


if __name__ == "__main__":
    con = create_db()
    load(con, HERE / "orders_flat.csv")
    for table in ["customers", "menu_items", "orders", "order_items"]:
        print(table, con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
```

**書き方のヒント**

- CSVは`csv.DictReader`で、1行を`{"order_id": "1", …}`の辞書として読める
- 「あれば何もしない」は`INSERT … ON CONFLICT (phone) DO NOTHING`
- 「あれば値段を上書き」は`ON CONFLICT (name) DO UPDATE SET price = excluded.price`（`excluded`は、入れようとした値）
- 入れたお客さまの番号は、`SELECT id FROM customers WHERE phone = ?`で取り出す
- `with con:`の中で入れると、途中で失敗したとき、全部取り消される（次のレッスンで詳しく学ぶ）
<!-- /design -->

書けたら実行します。

```bash
cd 07-db/02-normalize
python load.py
```

```text
customers 4
menu_items 7
orders 30
order_items 63
```

63行あった表が、お客さま4人・商品7つ・注文30件・明細63行に分かれました。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DB-002-H1
```

```text
✅ 1 4つの表がある
✅ 2 制約で間違ったデータを断る
✅ 3 重ならずに入る
✅ 4 つなぐと元の表に戻る
✅ 5 商品の値段は今の値段

合格：5/5。Claudeと答え合わせをしてみよう。
```

「つなぐと元の表に戻る」は、分けた表を`JOIN`でつなぎ直して、元のCSVと同じ行になるかを確かめています。正しく分けた表からは、元の情報を失わずに戻せます。

!!! question "考えてみよう　`I01-DB-002-Q2`"

    山田さんが「`menu_items`に値段があるんだから、`order_items`の`unit_price`は要らないのでは？1か所に書くのが正規化ですよね」と言いました。

    - `unit_price`を消して、売上を`menu_items.price`で計算すると、2月の売上はどうなりますか。
    - 山田さんに、どう説明しますか。

## Claudeと答え合わせしよう

```text
I01-DB-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 1つの事実が何か所にもあると、更新の漏れや矛盾が起きる。「1つの事実は1か所に」表を分ける
    - 「今の値段」と「そのときの値段」は違う事実。時間で変わる値は、記録した時点の値も残す
    - 主キー・外部キー・`UNIQUE`・`CHECK`・`NOT NULL`で、データベース自身に間違いを断らせる
    - SQLiteは、接続ごとに`PRAGMA foreign_keys = ON`

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `UNIQUE constraint failed: customers.phone` | `ON CONFLICT (phone) DO NOTHING`を付けたか |
| 「ない注文の明細」が断られない | `create_db`で`PRAGMA foreign_keys = ON`を、`executescript`の前に実行したか |
| `ON CONFLICT clause does not match any PRIMARY KEY or UNIQUE constraint` | `ON CONFLICT (列)`の列に、`UNIQUE`か`PRIMARY KEY`を付けたか |
| 「つなぐと元の表に戻る」が不合格 | `unit_price`にCSVの行の値段を入れたか。会員でない注文の`customer_id`が`NULL`か |

!!! next "次のレベル"

    上級では、正規形（第1〜第3正規形、BCNF）の定義、性能のために**わざと**正規化を崩す判断、履歴を持つ表（いつからいつまで有効か）の設計を学びます。
