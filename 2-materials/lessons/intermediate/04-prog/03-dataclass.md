---
id: I01-PROG-003
title: 型ヒントとデータクラス
level: 中級
area: プログラミング
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  mypy: "2.5"
sources:
  - title: "Python documentation：dataclasses"
    url: "https://docs.python.org/3/library/dataclasses.html"
  - title: "Python documentation：typing"
    url: "https://docs.python.org/3/library/typing.html"
  - title: "mypy documentation"
    url: "https://mypy.readthedocs.io/en/stable/"
---

# 型ヒントとデータクラス

## このページでできるようになること

- 辞書でデータを持つと起きやすいバグと、データクラスで防げる理由を説明できる
- 型ヒントを書き、mypyで型の誤りを実行前に見つけられる
- `__post_init__`で、正しくない値を作った時点で断れる
- 変更できないデータクラス（`frozen=True`）の利点を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/03-dataclass/try_mypy.py` | 自分で作る（動かしてみよう） |
| `04-prog/03-dataclass/models.py` | 自分で作る（`I01-PROG-003-H1`） |

## 案件の場面

!!! case "Issue #23　予約の終了時刻が、ときどき空になる"

    **北村さんより：**
    予約は今、`{"name": "佐藤", "day": "2027-01-15", ...}`みたいな辞書で持っているよね。
    調べたら、ある画面だけ`reservation.get("strat")`と書いていて、`start`の打ち間違いだった。エラーにならずに`None`が返るから、だれも気づかなかったんだ。
    予約の「形」をきちんと決めて、打ち間違いや変な値を、すぐに見つけられるようにしたい。

## まずイメージをつかもう

!!! analogy "例えると"

    辞書でデータを持つのは、**白紙のメモに予約を書く**ようなものです。人によって「名前」と書いたり「氏名」と書いたり、人数を書き忘れたりします。
    データクラスは、**決まった欄がある予約票**です。「名前」「日付」「開始時刻」「人数」の欄があり、空欄や「人数：たくさん」のような変な書き方は、受付で断れます。

    **例えが合わないところ：** 紙の予約票は、受付の人が目で確かめます。Pythonの型ヒントは、それだけでは実行中に何も確かめません。確かめるのは、mypyのような道具と、自分で書くチェック（`__post_init__`）です。

```mermaid
flowchart LR
  subgraph DI["辞書（白紙のメモ）"]
    D1["キーの打ち間違い<br>strat"] --> D2["get で None<br>エラーにならない"] --> D3["あとで別の画面が<br>おかしくなる"]
  end
  subgraph DC["データクラス（予約票）"]
    C1["r.strat と書く"] --> C2["mypy が<br>実行前に見つける"]
  end
```

## 仕組みを知ろう

### データクラス

`@dataclass`は、`from dataclasses import dataclass`で読み込むデコレーターです。クラスの上に付けると、欄（フィールド）と型を書くだけで、作るための`__init__`、表示用の`__repr__`、比べる`__eq__`を、Pythonが自動で作ってくれます。

```python
from dataclasses import dataclass
from datetime import date, time


@dataclass(frozen=True)
class Reservation:
    name: str
    day: date
    start: time
    party: int
```

`frozen=True`にすると、作ったあとで欄を変更できなくなります（変えようとすると`FrozenInstanceError`）。予約の内容を変えたいときは、新しい予約を作ります。

### 型ヒント

`name: str`や`def end(self) -> time:`の`: str`や`-> time`を、**型ヒント**と呼びます。「この変数・引数・戻り値には、この型の値が入る」という説明です。

型ヒントを書いても、Pythonは実行中に型を確かめません。`Reservation(name="佐藤", party="4")`も、そのまま作れてしまいます。型ヒントを読んで誤りを探すのは、**mypy**などの**型チェッカー**です。

```mermaid
flowchart TD
  W["コードを書く<br>型ヒント付き"] --> M["mypy で確かめる<br>（実行しない）"]
  M -->|"誤りあり"| F["直す"]
  F --> M
  M -->|"誤りなし"| R["実行する"]
  R --> P["__post_init__ が<br>値の中身を確かめる"]
```

型チェッカーは「型」の誤りを、`__post_init__`は「値」の誤り（人数が0など）を見つけます。2つは役割が違います。

### `__post_init__`で値を確かめる

データクラスが自動で作る`__init__`は、最後に`__post_init__`を呼びます。ここで値を確かめ、正しくなければ`ValueError`を起こせば、変な予約は**作った時点で**断れます。

!!! info "現場では"

    外から届くデータ（フォームの入力、APIのリクエスト、CSV）は、文字列だらけで、間違いも混ざっています。受け取った入り口ですぐにデータクラスに変換し、そこで確かめるのが基本です。中のプログラムは「正しい形のデータしか来ない」と信じて書けるので、チェックがあちこちに散らばりません。06章で使うFastAPIのPydanticも、同じ考え方です。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>型ヒント（Type hint） | 変数・引数・戻り値に入る値の型を書いた説明。実行中には確かめない |
| <span class="term-star">★</span>データクラス（Data class） | `@dataclass`で、欄と型を書くだけで作れるクラス |
| <span class="term-star">★</span>型チェッカー（Type checker） | 型ヒントを読み、実行せずに型の誤りを探す道具。mypyなど |
| ☆`__post_init__` | データクラスを作った直後に呼ばれる関数。値の確かめに使う |
| ☆frozen | データクラスを、作ったあとで変更できないようにする設定 |

!!! question "考えてみよう　`I01-PROG-003-Q1`"

    次の`try_mypy.py`には、誤りが2つあります。

    ```python
    from dataclasses import dataclass


    @dataclass
    class Reservation:
        name: str
        party: int


    r = Reservation(name="佐藤", party="4")
    print(r.party + 1)
    print(r.patry)
    ```

    - `python try_mypy.py`で実行すると、どの行で、どんなエラーになると思いますか。
    - `mypy try_mypy.py`で確かめると、どの行の誤りが見つかると思いますか。
    - 2つの結果の違いから、型チェッカーを使う利点を説明してください。

## 動かしてみよう

Q1のコードを、`04-prog/03-dataclass/try_mypy.py`として自分で打ち込みます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 04-prog/03-dataclass
touch 04-prog/03-dataclass/try_mypy.py
cd 04-prog/03-dataclass
```

まず、実行します。

```bash
python try_mypy.py
```

```text
Traceback (most recent call last):
  File ".../try_mypy.py", line 11, in <module>
    print(r.party + 1)
          ~~~~~~~~^~~
TypeError: can only concatenate str (not "int") to str
```

10行目の`party="4"`はエラーにならず、11行目で初めて止まりました。12行目の打ち間違いには、たどり着いてもいません。次に、mypyで確かめます（`mypy`は`requirements.txt`で入っています）。

```bash title="一般形"
mypy ファイル名   # 型ヒントを手がかりに、実行せずに型の誤りを探す
```

```bash
mypy try_mypy.py
```

```text
try_mypy.py:10: error: Argument "party" to "Reservation" has incompatible type "str"; expected "int"  [arg-type]
try_mypy.py:12: error: "Reservation" has no attribute "patry"; maybe "party"?  [attr-defined]
Found 2 errors in 1 file (checked 1 source file)
```

mypyは実行せずに、2つの誤りを両方見つけました。「`maybe "party"?`」と、直し方まで教えてくれています。

## 自分で書いてみよう　`I01-PROG-003-H1`

Issue #23を直すために、予約の形を決める`models.py`を作ります。フォームから届いた文字列の辞書は、`from_dict`で予約票（`Reservation`）に変換します。

```mermaid
flowchart TD
  F["フォームの辞書<br>name: '佐藤', day: '2027-01-15'<br>start: '18:30', party: '4'"] --> FD["from_dict<br>文字列を date・time・int に"]
  FD --> R["Reservation を作る"]
  R --> PI{"__post_init__<br>名前は空でない？<br>人数は1〜8？"}
  PI -->|"いいえ"| E["ValueError"]
  PI -->|"はい"| OK["予約票ができる<br>end() で終わる時刻<br>overlaps() で重なりを判定"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`models.py`に、予約を表すデータクラス`Reservation`と、予約どうしを比べる関数を書きます。

- `__post_init__`：名前が空、人数が範囲の外なら、作るのを断る
- `end`：席を使い終わる時刻（始まりの90分後など）を返す
- `from_dict`：フォームから届いた文字だけの辞書を、`Reservation`にする
- `overlaps`：2つの予約の時間が重なっているかを調べる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | データクラス | `Reservation`の形と、`__post_init__`で作るのを断るところ |
| 2 | 日付と時刻 | `from_dict`で文字から日付と時刻を作り、`end`で90分後を求め、`overlaps`で時刻を比べる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. データクラス

**目的：** `Reservation`は、名前・日・始まり・人数を持つデータクラスです。作った直後に中身を確かめ、おかしければ`ValueError`で作るのを断ります。上の「仕組みを知ろう」で読んだ書き方を、短く動かします。

上の「仕組みを知ろう」で読んだデータクラスを、短く動かします。`frozen=True`のものは、作ったあとで欄を変えられません。

```pycon
>>> from dataclasses import dataclass
>>> @dataclass(frozen=True)
... class Item:
...     name: str
...     price: int
...     def __post_init__(self) -> None:
...         if self.price < 0:
...             raise ValueError("値段がマイナスです")
...
>>> a = Item("ブレンド", 480)
>>> a
Item(name='ブレンド', price=480)
>>> a == Item("ブレンド", 480)
True
>>> a.price = 500
Traceback (most recent call last):
  ...
dataclasses.FrozenInstanceError: cannot assign to field 'price'
>>> Item("ラテ", -1)
Traceback (most recent call last):
  ...
ValueError: 値段がマイナスです
```

`__repr__`（表示）と`__eq__`（`==`）が自動で作られています。`__post_init__`は、作った直後に呼ばれ、ここで`ValueError`を起こすと、作るのを断れます。

| 行 | すること |
|---|---|
| `@dataclass(frozen=True)` | 欄を書いておくだけで、作る・表示する・比べる仕組みを自動で作る。`frozen=True`で、あとから変えられなくする |
| `def __post_init__(self)` | 作った直後に呼ばれる。値段がマイナスなら`ValueError`で断る |
| `a == Item("ブレンド", 480)` | 中身が同じなら等しい |
| `a.price = 500` | `frozen=True`なので変えられない |
| `Item("ラテ", -1)` | `__post_init__`が断った |

#### 2. 日付と時刻

**目的：** `from_dict`は`"2027-01-15"`や`"18:30"`の文字から日付と時刻を作ります。`end`は始まりの90分後の時刻を求め、`overlaps`は「`a`が終わる前に`b`が始まるか」を時刻で比べます。

`datetime`モジュールの`date`は日付、`time`は時刻、`datetime`は日時、`timedelta`は時間の長さです。`fromisoformat`は、`"2027-01-15"`や`"18:30"`の形の文字から作ります。

```python title="一般形"
date.fromisoformat("年-月-日")            # 日付を作る
time.fromisoformat("時:分")               # 時刻を作る
timedelta(minutes=分)                     # 時間の長さ（hours=時間、days=日 も使える）
datetime.combine(日付, 時刻)              # 日付と時刻から、日時を作る
日時.time()                               # 日時から、時刻だけを取り出す
```

```pycon
>>> from datetime import date, datetime, time, timedelta
>>> day = date.fromisoformat("2027-01-15")
>>> start = time.fromisoformat("18:30")
>>> start + timedelta(minutes=90)
Traceback (most recent call last):
  ...
TypeError: unsupported operand type(s) for +: 'datetime.time' and 'datetime.timedelta'
>>> datetime.combine(day, start)
datetime.datetime(2027, 1, 15, 18, 30)
>>> (datetime.combine(day, start) + timedelta(minutes=90)).time()
datetime.time(20, 0)
>>> time(18, 30) < time(20, 0)
True
```

`time`には`timedelta`を足せないので、`datetime.combine(日付, 時刻)`で日時にしてから足し、`.time()`で時刻に戻します。時刻どうしは`<`で比べられます。

| 行 | すること |
|---|---|
| `date.fromisoformat("2027-01-15")`・`time.fromisoformat("18:30")` | 文字から日付と時刻を作る（`from_dict`） |
| `start + timedelta(minutes=90)` | 時刻には、時間の長さを足せない |
| `datetime.combine(day, start)` | 日付と時刻から日時を作る |
| `(… + timedelta(minutes=90)).time()` | 日時に90分を足して、時刻に戻す（`end`） |
| `time(18, 30) < time(20, 0)` | 時刻どうしは比べられる（`overlaps`） |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `04-prog/03-dataclass/models.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 04-prog/03-dataclass/models.py
```

<!-- design:04-prog/03-dataclass/models.py -->
**`04-prog/03-dataclass/models.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""予約のデータの形を、データクラスと型ヒントで決める。"""`
2. 使うモジュールを読み込みます。

    ```python
    from dataclasses import dataclass
    from datetime import date, datetime, time, timedelta
    ```

3. 決まった値を書きます。

    ```python
    MAX_PARTY = 8
    STAY_MINUTES = 90
    ```

4. クラス`Reservation`を、`@dataclass(frozen=True)`で作ります。欄は`name: str`、`day: date`、`start: time`、`party: int`の順です。次のメソッドを、**中身を自分で考えて**書きます。

    | メソッド | すること |
    |---|---|
    | `__post_init__(self) -> None` | 名前が空（空白だけも含む）か、人数が1〜`MAX_PARTY`の外なら`ValueError`を起こす |
    | `end(self, minutes: int = STAY_MINUTES) -> time` | 席を使い終わる時刻（`start`の`minutes`分後）を返す |

5. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `from_dict(data: dict[str, str]) -> Reservation` | フォームから届いた、値がすべて文字列の辞書（例：`{"name": "佐藤", "day": "2027-01-15", "start": "18:30", "party": "4"}`）を`Reservation`にして返す |
    | `overlaps(a: Reservation, b: Reservation, minutes: int = STAY_MINUTES) -> bool` | 2つの予約が、同じ日に、席を使う時間が重なっていれば`True`。`a`が終わる時刻ちょうどに`b`が始まるときは重ならない |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="04-prog/03-dataclass/models.py（ファイル全体の形）"
"""予約のデータの形を、データクラスと型ヒントで決める。"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

MAX_PARTY = 8
STAY_MINUTES = 90


@dataclass(frozen=True)
class Reservation:
    """1件の予約。作ったあとは変更できない（frozen=True）。"""

    name: str
    day: date
    start: time
    party: int

    def __post_init__(self) -> None:
        """作った直後に、値が正しいか確かめる。正しくなければ ValueError を起こす。"""
        ...  # 自分で書く

    def end(self, minutes: int = STAY_MINUTES) -> time:
        """席を使い終わる時刻を返す（start の minutes 分後）。"""
        ...  # 自分で書く


def from_dict(data: dict[str, str]) -> Reservation:
    """フォームから届いた文字列だけの辞書を、Reservation にして返す。"""
    ...  # 自分で書く


def overlaps(a: Reservation, b: Reservation, minutes: int = STAY_MINUTES) -> bool:
    """2つの予約が、同じ日に、席を使う時間が重なっていれば True を返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `time`どうしは足し算できない。`datetime.combine(self.day, self.start)`で日時にしてから`timedelta(minutes=...)`を足し、`.time()`で時刻に戻す
- 文字列の変換は`date.fromisoformat`、`time.fromisoformat`、`int`
- 時間の重なりは「aの開始 < bの終了」かつ「bの開始 < aの終了」
- すべての関数・メソッドに型ヒントを書く（`mypy --strict`で確かめるため）
<!-- /design -->

書けたら、まずmypyで確かめます。`--strict`は、型ヒントの書き忘れも誤りとして扱う、厳しいモードです。

```bash
cd 04-prog/03-dataclass
mypy --strict models.py
cd ../..
python check.py I01-PROG-003-H1
```

```text
✅ 1 データクラスで予約を作れる
✅ 2 正しくない値はエラーになる
✅ 3 終わる時刻とフォームからの変換
✅ 4 時間の重なりを判定する
✅ 5 mypyの型チェックに合格する

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-PROG-003-Q2`"

    `Reservation`は`frozen=True`にしました。お客さまから「人数を4人から5人に変えたい」と連絡があったとき、プログラムでは新しい予約を作り直すことになります。

    - 変更できるようにする（`frozen`にしない）よりも、作り直すほうがよいのは、どんな理由からだと思いますか。
    - 逆に、作り直す方式の困るところはありますか。

## Claudeと答え合わせしよう

```text
I01-PROG-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 決まった形のデータは、辞書ではなくデータクラスで表す。打ち間違いを、型チェッカーが見つけてくれる
    - 型ヒントは実行中には確かめない。型の誤りはmypyで、値の誤りは`__post_init__`で見つける
    - 外から届いたデータは、入り口ですぐにデータクラスに変換して確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `TypeError: unsupported operand type(s) for +: 'datetime.time' and 'datetime.timedelta'` | `time`に直接足していないか。`datetime.combine`で日時にしてから足す |
| mypyで`Function is missing a return type annotation` | `--strict`では、`-> None`も含めて戻り値の型ヒントが必要 |
| mypyで`Missing type arguments for generic type "dict"` | `dict`ではなく`dict[str, str]`と書く |
| `mypy: command not found` | 仮想環境を有効にしたか。`pip install -r requirements.txt`をしたか |

!!! next "次のレベル"

    上級では、型ヒントをさらに使いこなす方法（ジェネリクス、Protocol）や、大きなプログラム全体に少しずつ型を入れていく進め方を学びます。
