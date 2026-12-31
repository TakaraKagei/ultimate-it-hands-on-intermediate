---
id: I01-PROG-001
title: 型と値のしくみ
level: 中級
area: プログラミング
required: true
time_min: 75
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Python documentation：Data model（オブジェクト、値、型）"
    url: "https://docs.python.org/3/reference/datamodel.html#objects-values-and-types"
  - title: "Python documentation：Floating-Point Arithmetic: Issues and Limitations"
    url: "https://docs.python.org/3/tutorial/floatingpoint.html"
  - title: "Python documentation：decimal"
    url: "https://docs.python.org/3/library/decimal.html"
  - title: "Python documentation：copy"
    url: "https://docs.python.org/3/library/copy.html"
---

# 型と値のしくみ

## このページでできるようになること

- 変数が「値そのもの」ではなく「値に付けた名札」であることを、図で説明できる
- 変更できる値（リスト・辞書）と、変更できない値（数・文字列）の違いで起きるバグを見つけて直せる
- `float`で金額を計算すると、なぜずれるのかを説明し、`Decimal`でずれない計算を書ける
- 浅いコピーと深いコピーの違いを説明できる

## このレッスンで使うファイル

作業フォルダ（`1-workspace`）をVS Codeで開いておきましょう。

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/01-types/money.py` | 自分で作る（`I01-PROG-001-H1`） |
| `04-prog/01-types/review/order_log.py` | 最初からある。レビューして直す（`I01-PROG-001-R1`） |

## 案件の場面

!!! case "Issue #12　クーポンを使うと、レシートが1円安い"

    **森店長より：**
    モーニングの「トッピング30%引きクーポン」を使うと、レシートの金額がおかしいです。
    90円のトッピングなら、30%引きで63円のはずなのに、レシートには62円と出ます。毎日のことなので、月末に計算が合わなくて困っています。

    **北村さんより：** 金額の計算で`float`を使っているところが怪しいね。直すついでに、型と値のしくみを整理しておこう。

!!! info "初級の復習"

    変数・リスト・辞書は、初級の「[はじめてのプログラムを読もう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/04-prog/01-first-program/)」と「[リストと辞書](https://takarakagei.github.io/ultimate-it-hands-on/beginner/04-prog/03-list-dict/)」で学びました。2進数は「[2進数とデータの単位](https://takarakagei.github.io/ultimate-it-hands-on/beginner/01-comp/02-binary/)」です。

## まずイメージをつかもう

!!! analogy "例えると"

    Pythonの変数は、**予約表に貼る名札**です。予約表（値）そのものではありません。
    `backup = today`と書くと、予約表をコピーするのではなく、**同じ予約表にもう1枚名札を貼る**だけです。だから、`backup`の名札が貼られた予約表に書き込むと、`today`から見ても書き込まれています。

    **例えが合わないところ：** 本物の名札は貼る場所を選べますが、Pythonでは`=`を書くたびに名札を貼りかえます。また、数や文字列は「書き込めない予約表」なので、書きかえたように見えても、実は新しい予約表に名札を貼りかえています。

```mermaid
flowchart LR
  T["名札 today"] --> L["予約表（リスト）<br>ブレンド、カフェラテ"]
  B["名札 backup"] --> L
```

1つのリストに、名札が2枚貼られています。どちらの名札から書き込んでも、変わるのは同じリストです。

## 仕組みを知ろう

### すべての値はオブジェクト

Pythonでは、数・文字列・リストなど、すべての値が**オブジェクト**です。オブジェクトは、型（`int`、`list`など）と中身を持ち、メモリのどこかに置かれています。変数は、そのオブジェクトを指す名前です。

2つの名前が同じオブジェクトを指しているかは、`is`で確かめられます。`==`は「中身が同じか」、`is`は「同じオブジェクトか」です。

### 変更できる値と、変更できない値

| 種類 | 例 | `=`のあとで中身を変えると |
|---|---|---|
| 変更できない（イミュータブル） | `int`、`float`、`str`、`tuple` | 新しいオブジェクトができ、名札が貼りかわる |
| 変更できる（ミュータブル） | `list`、`dict`、`set` | 同じオブジェクトが書きかわる。ほかの名札から見ても変わる |

```mermaid
flowchart TD
  subgraph IM["数（変更できない）"]
    P1["price = 480"] --> P2["new_price = price"]
    P2 --> P3["new_price = new_price + 20<br>→ 500 という新しい数に貼りかえ<br>price は 480 のまま"]
  end
  subgraph MU["リスト（変更できる）"]
    L1["today = [...]"] --> L2["backup = today"]
    L2 --> L3["backup.append(...)<br>→ 同じリストが書きかわる<br>today からも見える"]
  end
```

### floatはなぜずれるのか

`float`（浮動小数点数）は、数を**2進数**で表します。10進数の0.1や0.7は、2進数では割り切れず、ほんの少しだけずれた値で覚えられています。10進数で1/3が0.333…と終わらないのと同じです。

```mermaid
flowchart LR
  A["0.7 と書く"] --> B["2進数にすると<br>終わらない"] --> C["近い値で覚える<br>0.69999999999999995…"]
  C --> D["90 × 0.7<br>= 62.99999999999999"] --> E["int() で切り捨て<br>→ 62円"]
```

このずれは、`int()`で切り捨てたとき、表に出ます。1円の違いでも、お金の計算では許されません。

### Decimalでずれずに計算する

`decimal`モジュールの`Decimal`は、10進数のまま計算します。**文字列から作る**のがポイントです。`Decimal(0.7)`のように`float`から作ると、ずれた値をそのまま受け取ってしまいます。

!!! info "現場では"

    金額は、`Decimal`で計算するか、「円」や「銭」の整数（`int`）で持つのが基本です。データベースでも、金額の列には`float`ではなく、決まった桁の数の型（PostgreSQLの`numeric`など）を使います。端数の処理（切り捨て・四捨五入）は、お客さまと決めて仕様書に書きます。

### 浅いコピーと深いコピー

| | 書き方 | コピーされるもの |
|---|---|---|
| 浅いコピー | `d.copy()`、`list(x)`、`x[:]` | いちばん外側の入れ物だけ。中のリストは共有したまま |
| 深いコピー | `copy.deepcopy(d)` | 中のリストまで、すべて新しく作る |

```mermaid
flowchart TD
  T["template（辞書）"] --> D1["ドリンクのリスト"]
  S["浅いコピー（別の辞書）"] --> D1
  DP["深いコピー（別の辞書）"] --> D2["新しいドリンクのリスト"]
```

浅いコピーは、辞書は別でも、中のリストは同じものを指しています。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>オブジェクト（Object） | 型と中身を持つ、メモリ上の値。Pythonでは、すべての値がオブジェクト |
| <span class="term-star">★</span>ミュータブル（Mutable） | 作ったあとで中身を変更できること。リスト・辞書・集合 |
| <span class="term-star">★</span>イミュータブル（Immutable） | 作ったあとで中身を変更できないこと。数・文字列・タプル |
| <span class="term-star">★</span>浮動小数点数（Floating point） | 数を2進数の「桁と小数点の位置」で表す方式。`float`。0.1などは正確に表せない |
| <span class="term-star">★</span>Decimal | 10進数のまま計算する、Pythonの数の型。金額の計算に使う |
| ☆浅いコピー / 深いコピー | 外側だけをコピーするか、中身までコピーするか |
| ☆参照（Reference） | 変数がオブジェクトを指していること |

!!! question "考えてみよう　`I01-PROG-001-Q1`"

    次のコードを実行すると、何が表示されるでしょうか。まだ実行せずに予想してください。

    ```python
    today = ["ブレンド", "カフェラテ"]
    backup = today
    backup.append("トースト")
    print(today)

    price = 480
    new_price = price
    new_price = new_price + 20
    print(price, new_price)
    ```

    リストと数で、結果の違いが出る理由を、「名札」という言葉を使って説明してください。

## 動かしてみよう

予想を書いたら、Q1のコードを実行して確かめます。VS Codeのターミナルで`python`と入力すると、対話モードで1行ずつ試せます（終わるときは`exit()`）。

```text
['ブレンド', 'カフェラテ', 'トースト']
480 500
```

次に、Issue #12の計算を再現します。

```python
>>> 0.1 + 0.2
0.30000000000000004
>>> 90 * 0.7
62.99999999999999
>>> int(90 * 0.7)
62
>>> from decimal import Decimal
>>> Decimal("90") * Decimal("0.7")
Decimal('63.0')
>>> Decimal(0.7)
Decimal('0.6999999999999999555910790149937383830547332763671875')
```

レシートの62円は、`float`のずれを`int()`で切り捨てたものでした。最後の行から、`float`の0.7が、実際には0.7より少しだけ小さい値だと分かります。

## 自分で書いてみよう　`I01-PROG-001-H1`

Issue #12を直すために、お会計の計算をまとめた`money.py`を作ります。お店のシステムは、どこで金額を計算するときも、この関数を使うことにします。

```mermaid
flowchart TD
  I["注文<br>[('480', 2), ('450', 1)]"] --> S["subtotal<br>Decimal で小計<br>→ 1410"]
  C["クーポン 90円・'0.3'"] --> D["apply_discount<br>Decimal で計算し<br>1円未満を切り捨て → 63"]
  T["合計 1000円・3人"] --> B["split_bill<br>→ [334, 333, 333]<br>合計は必ず1000"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`money.py`に、お店のお金の計算をする3つの関数を書きます。

- `subtotal(items)`：`[("480", 2), …]`のような注文から、小計を`Decimal`で求める
- `apply_discount(amount, rate)`：割り引いて、1円未満を切り捨てる
- `split_bill(total, people)`：割り勘にする。割り切れない分は、前の人から1円ずつ多く払う

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | `Decimal`の計算と切り捨て | `subtotal`で`Decimal`に足していき、`apply_discount`で1円未満を切り捨てる |
| 2 | `divmod` | `split_bill`で、1人分と、割り切れない余りを一度に求める |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. `Decimal`の計算と切り捨て

**目的：** `subtotal`は、価格の文字`"480"`を`Decimal`にして、個数を掛けて足していきます。`apply_discount`は、`90`円を3割引きした`63.0`のような値を、1円未満を切り捨てた整数にします。

01章02で試した`Decimal`は、`int`と掛け算・引き算ができます。`値.quantize(Decimal("1"), rounding=ROUND_DOWN)`は、「1の位まで、切り捨てで」そろえます。

```pycon
>>> from decimal import ROUND_DOWN, Decimal
>>> total = Decimal("0")
>>> total += Decimal("480") * 2
>>> total
Decimal('960')
>>> Decimal(90) * (1 - Decimal("0.3"))
Decimal('63.0')
>>> (Decimal(90) * (1 - Decimal("0.3"))).quantize(Decimal("1"), rounding=ROUND_DOWN)
Decimal('63')
>>> int(Decimal("62.9").quantize(Decimal("1"), rounding=ROUND_DOWN))
62
```

| 行 | すること |
|---|---|
| `total += Decimal("480") * 2` | `Decimal`と`int`は、そのまま掛けられる（`subtotal`） |
| `Decimal(90) * (1 - Decimal("0.3"))` | 3割引き。`63.0`になる |
| `.quantize(Decimal("1"), rounding=ROUND_DOWN)` | 1の位まで、切り捨てでそろえる |
| `int(Decimal("62.9").quantize(…))` | `62.9`は`62`になる。`int`で整数にして返す（`apply_discount`） |

#### 2. `divmod`

**目的：** `split_bill`は、1000円を3人で割るとき、1人333円で1円余ります。その1円を前の人の分に足して、合計をちょうど1000円にします。そのために、商と余りを一度に求めます。

`divmod(割られる数, 割る数)`は、商（`//`）と余り（`%`）を、タプルでまとめて返します。

```pycon
>>> divmod(1000, 3)
(333, 1)
>>> base, rest = divmod(1000, 3)
>>> [base + 1 if i < rest else base for i in range(3)]
[334, 333, 333]
```

`base + 1 if i < rest else base`は、初級で試した条件式です。前の`rest`人だけ、1円多くなります。

| 行 | すること |
|---|---|
| `divmod(1000, 3)` | 商の333と余りの1 |
| `base, rest = divmod(1000, 3)` | 2つに分けて受け取る |
| `[base + 1 if i < rest else base for i in range(3)]` | 前の`rest`人（1人）だけ1円多くする。`base + 1 if i < rest else base`は、初級で試した条件式。合計は1000円になる（`split_bill`） |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `04-prog/01-types/money.py`（作業フォルダ`1-workspace`の中）

まず、フォルダと空のファイルを作ります。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 04-prog/01-types
touch 04-prog/01-types/money.py
```

VS Codeで作ったファイルを開き、次の設計を見ながら、コードを一から自分で書きます。

<!-- design:04-prog/01-types/money.py -->
**`04-prog/01-types/money.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""お会計の金額を、1円もずれずに計算する関数。"""`
2. 使うモジュールを読み込みます。

    ```python
    from decimal import ROUND_DOWN, Decimal
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `subtotal(items)` | `items`（`[(価格の文字列, 個数), ...]`）の小計を`Decimal`で返す。注文がなければ0 |
    | `apply_discount(amount, rate)` | `amount`円を`rate`（`"0.3"`のような文字列）だけ割り引き、1円未満を切り捨てた`int`を返す |
    | `split_bill(total, people)` | `total`円を`people`人で割り勘した金額のリストを返す。合計は必ず`total`と同じにする。割り切れない分は、前の人から1円ずつ多く払う。`people`が1未満なら`ValueError`を起こす |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="04-prog/01-types/money.py（ファイル全体の形）"
"""お会計の金額を、1円もずれずに計算する関数。"""

from decimal import ROUND_DOWN, Decimal


def subtotal(items):
    """items（[(価格の文字列, 個数), ...]）の小計を Decimal で返す。"""
    ...  # 自分で書く


def apply_discount(amount, rate):
    """amount 円を rate（"0.3" のような文字列）だけ割り引き、1円未満を切り捨てた int を返す。"""
    ...  # 自分で書く


def split_bill(total, people):
    """total 円を people 人で割り勘した金額のリストを返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `Decimal("480")`のように、文字列から`Decimal`を作る。`Decimal`と`int`の掛け算はそのままできる
- 切り捨ては`値.quantize(Decimal("1"), rounding=ROUND_DOWN)`。最後に`int()`で整数にする
- `divmod(total, people)`で、商と余りを一度に求められる
<!-- /design -->

書けたら、動作確認をします。

```bash
python check.py I01-PROG-001-H1
```

```text
✅ 1 小計をDecimalで計算する
✅ 2 割引で1円もずれない
✅ 3 割り勘の合計が元の金額と同じ
✅ 4 人数が0ならエラー

合格：4/4。Claudeと答え合わせをしてみよう。
```

## レビューしよう　`I01-PROG-001-R1`

!!! case "北村さんより：レビューをお願い"

    テーブルごとの注文を記録する`order_log.py`を書いたんだけど、テストしたら変な結果になるんだ。
    バグが2つあると思う。見つけて直してもらえる？

作業フォルダに置いてある`04-prog/01-types/review/order_log.py`を開き、まず実行してみます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/04-prog/01-types/review
python order_log.py
```

```text
テーブル1: ['ブレンド', 'カフェラテ']
テーブル2: ['ブレンド', 'カフェラテ']
火曜日の記録: {'ドリンク': ['ブレンド'], 'フード': []}
```

テーブル1にはブレンドだけ、テーブル2にはカフェラテだけのはずです。火曜日の記録も、まだ空のはずです。

不具合調査の5ステップで進めます。

```mermaid
flowchart LR
  A["結果を読む<br>何がおかしい？"] --> B["仮説を立てる<br>どこが原因？"] --> C["確かめる<br>is や print で"] --> D["直す"] --> E["もう一度<br>実行する"]
```

- **ヒント1：** `add_order`のデフォルト引数`orders=[]`の`[]`は、いつ作られるのでしょうか。関数を呼ぶたび？それとも、関数を定義したときに1回だけ？
- **ヒント2：** `TEMPLATE.copy()`は、浅いコピーと深いコピーのどちらでしょうか。

直せたら、作業フォルダに戻って動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-PROG-001-R1
```

!!! question "考えてみよう　`I01-PROG-001-Q2`"

    `order_log.py`の2つのバグは、どちらも「同じオブジェクトに、名札が2枚以上貼られていた」ことが原因でした。

    - それぞれのバグで、どの名札とどの名札が、同じオブジェクトを指していましたか。
    - 北村さんに返すレビューコメントを、2〜3文で書いてください。「何が起きるか」「なぜ起きるか」「どう直すか」を入れましょう。

## Claudeと答え合わせしよう

```text
I01-PROG-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 変数は値に付けた名札。`=`はコピーではなく、名札を貼ること
    - リスト・辞書は変更できるので、同じものを指す名札が2枚あると、片方の変更がもう片方にも見える
    - デフォルト引数に`[]`や`{}`を書かない。`None`にして、関数の中で作る
    - 金額は`float`で計算しない。文字列から作った`Decimal`か、整数で計算する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `apply_discount(90, "0.3")`が62になる | `Decimal(rate)`の前に、`float`にしていないか。`Decimal`は文字列から作っているか |
| `TypeError: unsupported operand type(s) for *: 'decimal.Decimal' and 'float'` | `Decimal`と`float`は混ぜて計算できない。両方を`Decimal`にする |
| `split_bill`の合計が元の金額と合わない | 余りを、前の人から1円ずつ足しているか |

!!! next "次のレベル"

    上級では、メモリの使われ方（参照の数え方、ガベージコレクション）や、大量のデータを扱うときのメモリの節約を学びます。
