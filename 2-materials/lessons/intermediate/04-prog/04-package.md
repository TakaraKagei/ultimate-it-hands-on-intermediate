---
id: I01-PROG-004
title: パッケージとモジュール
level: 中級
area: プログラミング
required: true
time_min: 60
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Python documentation：Modules"
    url: "https://docs.python.org/3/tutorial/modules.html"
  - title: "Python documentation：The import system"
    url: "https://docs.python.org/3/reference/import.html"
---

# パッケージとモジュール

## このページでできるようになること

- 1つの大きなファイルを、役割ごとのモジュールに分ける理由を説明できる
- パッケージ（`__init__.py`のあるフォルダ）を作り、`import`で使える
- Pythonが`import`するモジュールをどこから探すかを説明し、`ModuleNotFoundError`を直せる
- 分けたあとも、元のプログラムと同じ結果になることを確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/04-package/original/cafe_app.py` | 最初からある（分ける前のプログラム） |
| `04-prog/04-package/data/orders.csv` | 最初からある（注文のデータ） |
| `04-prog/04-package/cafe/`（4つのファイル） | 自分で作る（`I01-PROG-004-H1`） |
| `04-prog/04-package/main.py` | 自分で作る（`I01-PROG-004-H1`） |

## 案件の場面

!!! case "Issue #27　売り上げ集計のファイルを分けたい"

    **北村さんより：**
    `cafe_app.py`に、メニュー・注文の集計・レポートが全部入っていて、だんだん大きくなってきた。
    来月から、メニューは佐倉さんのチーム、レポートは別の人が担当することになったから、同じファイルを何人もが同時に直すと衝突しそうなんだ。
    役割ごとにファイルを分けて、`cafe`というパッケージにしてほしい。**動きは1つも変えずに**ね。

## まずイメージをつかもう

!!! analogy "例えると"

    1つの大きなファイルは、**持ち場が決まっていないキッチン**です。全員が同じ調理台で、飲み物もケーキもレジも担当します。ぶつかりやすく、どこに何があるか分かりません。
    パッケージに分けるのは、**持ち場を分ける**ことです。ドリンク場（`menu`）、キッチン（`orders`）、レジ（`report`）に分け、ほかの持ち場の道具が要るときは「借りに行く」（`import`する）だけにします。

    **例えが合わないところ：** キッチンでは道具を借りると相手の手元からなくなりますが、`import`しても元のモジュールからは何もなくなりません。同じ関数を、どこからでも何度でも使えます。

```mermaid
flowchart TD
  subgraph BEFORE["分ける前"]
    A["cafe_app.py<br>メニュー・集計・レポート<br>全部入り"]
  end
  subgraph AFTER["分けたあと"]
    M["main.py<br>入口"] --> O["cafe/orders.py<br>注文の読み込み・集計"]
    M --> R["cafe/report.py<br>レポート"]
    O --> MN["cafe/menu.py<br>メニューと価格"]
  end
```

矢印は「`import`して使う」向きです。`menu`はだれも使わず、使われるだけです。

## 仕組みを知ろう

### モジュールとパッケージ

- **モジュール**：1つの`.py`ファイル。`menu.py`は`menu`というモジュール
- **パッケージ**：モジュールをまとめたフォルダ。中に`__init__.py`を置く。`cafe/menu.py`は`cafe.menu`

`__init__.py`は、パッケージを読み込んだとき、最初に実行されるファイルです。空でもかまいませんが、パッケージの説明（docstring）を書いておくと親切です。

```python
from cafe.menu import price_of     # cafe パッケージの menu モジュールから、price_of を借りる
import cafe.report                 # 使うときは cafe.report.format_report(...)
```

### Pythonはモジュールをどこから探すか

`import cafe`と書くと、Pythonは`sys.path`という場所のリストを、前から順に探します。いちばん最初は、**実行したファイルがあるフォルダ**です。

```mermaid
flowchart TD
  A["python main.py を実行"] --> B["sys.path の最初は<br>main.py のあるフォルダ<br>（04-package）"]
  B --> C{"04-package の中に<br>cafe フォルダはある？"}
  C -->|"ある"| D["import できる"]
  E["python cafe/orders.py を実行"] --> F["sys.path の最初は<br>orders.py のあるフォルダ<br>（cafe）"]
  F --> G{"cafe の中に<br>cafe フォルダはある？"}
  G -->|"ない"| H["ModuleNotFoundError"]
```

だから、パッケージの中のファイルを直接実行すると、`ModuleNotFoundError: No module named 'cafe'`になります。入口のファイル（`main.py`）をパッケージの外に置き、そこから実行するのが基本です。

### 分けるときの決まりごと

| 決まりごと | 理由 |
|---|---|
| 同じ関数・データを2か所に書かない | 片方だけ直して、食い違うバグになる |
| `import`の向きを一方通行にする | お互いに`import`し合う（循環import）と、読み込みの途中でエラーになる |
| ファイルの場所は`__file__`から決める | どのフォルダから実行しても、データを見つけられる |
| 分けたら、前と同じ結果になるか確かめる | 動きを変えずに作りを整える作業（リファクタリング）だから |

!!! info "現場では"

    動きを変えずに作りを整えることを、**リファクタリング**と呼びます。現場では「機能の追加」と「リファクタリング」を同じPRに混ぜないのが基本です。混ぜると、レビューする人が「どこが動きの変更か」を見分けられないからです。リファクタリングの前後で同じ結果になることを、テストや出力の比較で確かめます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>モジュール（Module） | 1つの`.py`ファイル。`import`して使う |
| <span class="term-star">★</span>パッケージ（Package） | モジュールをまとめた、`__init__.py`のあるフォルダ |
| <span class="term-star">★</span>リファクタリング（Refactoring） | 動きを変えずに、プログラムの作りを整えること |
| ☆`sys.path` | Pythonがモジュールを探す場所のリスト |
| ☆循環import | 2つのモジュールが、お互いを`import`し合うこと。エラーの原因になる |

!!! question "考えてみよう　`I01-PROG-004-Q1`"

    `original/cafe_app.py`を開いて読んでください（まだ実行しません）。

    - 中の関数を、「メニュー」「注文」「レポート」のどれに入れるか、表にしてください。
    - `order_amount`は`price_of`を使っています。分けたあと、`orders.py`は`menu.py`から何を`import`する必要がありますか。
    - `DATA`（CSVの場所）は、どのモジュールに置くのがよいと思いますか。理由も書いてください。

## 動かしてみよう

まず、分ける前のプログラムを実行して、結果を覚えておきます。分けたあとも、これとまったく同じ結果になるはずです。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/04-prog/04-package
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python original/cafe_app.py
```

```text
テーブル別の売り上げ
  テーブル1: 2,240円
  テーブル2: 1,000円
  テーブル3: 1,420円
  合計: 4,660円
```

## 自分で書いてみよう　`I01-PROG-004-H1`

`cafe_app.py`を、`cafe`パッケージと入口の`main.py`に分けます。関数の中身は、元のファイルからコピーしてかまいません。この演習で考えるのは、「どこに置き、何を`import`するか」です。

```mermaid
flowchart TD
  subgraph PKG["04-package/"]
    MAIN["main.py<br>入口。結果を表示する"]
    subgraph CAFE["cafe/"]
      INIT["__init__.py<br>パッケージの説明"]
      MENU["menu.py<br>MENU, price_of"]
      ORD["orders.py<br>DATA, read_orders<br>order_amount, totals_by_table"]
      REP["report.py<br>format_report"]
    end
    DATA["data/orders.csv<br>（最初からある）"]
  end
  MAIN --> ORD
  MAIN --> REP
  ORD --> MENU
  ORD -.-> DATA
```

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `04-prog/04-package/cafe/__init__.py`
- `04-prog/04-package/cafe/menu.py`
- `04-prog/04-package/cafe/orders.py`
- `04-prog/04-package/cafe/report.py`
- `04-prog/04-package/main.py`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
mkdir -p 04-prog/04-package/cafe
touch 04-prog/04-package/cafe/__init__.py 04-prog/04-package/cafe/menu.py 04-prog/04-package/cafe/orders.py 04-prog/04-package/cafe/report.py 04-prog/04-package/main.py
```

<!-- design:04-prog/04-package -->
**`04-prog/04-package`の設計**

| ファイル | 置くもの | `import`するもの |
|---|---|---|
| `cafe/__init__.py` | パッケージの説明（docstring）だけ | なし |
| `cafe/menu.py` | `MENU`、`price_of` | なし |
| `cafe/orders.py` | `DATA`、`read_orders`、`order_amount`、`totals_by_table` | `csv`、`Path`、`cafe.menu`の`price_of` |
| `cafe/report.py` | `format_report` | なし |
| `main.py` | `if __name__ == "__main__":`の中で、読み込み → 集計 → 表示 | `cafe.orders`と`cafe.report`から、使う関数 |

**書き方のヒント**

- `DATA`の場所は、`orders.py`から見て1つ上のフォルダ（`04-package`）の`data/orders.csv`。`Path(__file__).resolve().parent.parent / "data" / "orders.csv"`
- `price_of`を`orders.py`に書き写さない。`from cafe.menu import price_of`で借りる
- 各ファイルの最初に、何をするファイルかを書く（docstring）
<!-- /design -->

書けたら、分ける前と同じ結果になるか比べます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/04-prog/04-package
python main.py
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-PROG-004-H1
```

```text
✅ 1 パッケージの形になっている
✅ 2 役割ごとにモジュールに分かれている
✅ 3 元のプログラムと同じ結果になる
✅ 4 別のフォルダから実行しても動く

合格：4/4。Claudeと答え合わせをしてみよう。
```

### わざとエラーを出してみよう

パッケージの中のファイルを、直接実行してみます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/04-prog/04-package
python cafe/orders.py
```

```text
  File ".../cafe/orders.py", line 6, in <module>
    from cafe.menu import price_of
ModuleNotFoundError: No module named 'cafe'
```

上の「Pythonはモジュールをどこから探すか」の図で、理由を確かめましょう。パッケージの中のモジュールを単体で動かしたいときは、パッケージの外から`python -m cafe.orders`のように実行します（`-m`は、モジュールの名前で実行する指定です）。

!!! question "考えてみよう　`I01-PROG-004-Q2`"

    北村さんから、次のレビューコメントが届きました。

    > `report.py`で合計金額を出すのに、`orders.py`の`totals_by_table`を`import`したくなったら、どうする？逆に`orders.py`から`report.py`を`import`している場所があると、循環importになるよ。

    - 循環importが起きないように、どんな決まりを作っておくとよいと思いますか。
    - この演習の5つのファイルを、「使う側」から「使われる側」へ、上から下に並べてください。

## Claudeと答え合わせしよう

```text
I01-PROG-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 役割ごとにモジュールに分け、関連するモジュールをパッケージにまとめる
    - 同じ関数・データを2か所に書かず、`import`して借りる。`import`の向きは一方通行にする
    - Pythonは、実行したファイルのフォルダから探す。入口のファイルはパッケージの外に置く
    - 作りを整えたら、前と同じ結果になることを確かめる（リファクタリング）

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ModuleNotFoundError: No module named 'cafe'` | パッケージの中のファイルを直接実行していないか。`main.py`から実行する |
| `ImportError: cannot import name 'price_of' from partially initialized module` | 循環importになっていないか。`import`の向きを確かめる |
| `FileNotFoundError: .../data/orders.csv` | `DATA`の場所を`__file__`から決めているか。`parent`の数は合っているか |
| 「役割ごとにモジュールに分かれている」が不合格 | `orders.py`に`MENU`や`price_of`を書き写していないか |

!!! next "次のレベル"

    上級では、パッケージを`pyproject.toml`で配布できる形にする方法や、層（レイヤー）の分け方を決めて、依存の向きをチームで守る設計を学びます。
