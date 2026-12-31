---
id: I01-PROG-006
title: テストしやすい設計
level: 中級
area: プログラミング
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  pytest: "9.2"
sources:
  - title: "pytest documentation：How to parametrize fixtures and test functions"
    url: "https://docs.pytest.org/en/stable/how-to/parametrize.html"
  - title: "pytest documentation：About fixtures"
    url: "https://docs.pytest.org/en/stable/explanation/fixtures.html"
  - title: "Python documentation：datetime"
    url: "https://docs.python.org/3/library/datetime.html"
---

# テストしやすい設計

## このページでできるようになること

- 「今の時刻」のように、外から入ってくるものに頼った関数が、テストしにくい理由を説明できる
- 外から入ってくるものを引数で受け取る形（依存の注入）に、関数を作りかえられる
- `pytest.mark.parametrize`で、たくさんの場合を短く書ける
- fixtureで、テストの下準備をまとめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/06-testable/legacy/hours_legacy.py` | 最初からある（今のプログラム） |
| `04-prog/06-testable/hours.py` | 自分で作る（`I01-PROG-006-H1`） |
| `04-prog/06-testable/test_hours.py` | 自分で作る（`I01-PROG-006-H1`） |

## 案件の場面

!!! case "Issue #35　「準備中」の案内に、次の開店時刻を出してほしい／テストが書けない"

    **森店長より：**
    お店のサイトの「準備中です」の表示に、次にいつ開くかも出してほしいです。火曜日は定休日なので、月曜の夜に見た人には「水曜の8時」と出るとうれしいです。

    **北村さんより：**
    今の`hours_legacy.py`は、関数の中で`datetime.now()`を呼んでいるから、テストを書こうとすると「火曜日になるまで待つ」しかないんだ。
    機能を足す前に、テストしやすい形に作りかえよう。

!!! info "初級の復習"

    pytestの基本と境目のテストは、初級の「[テストと開発の流れ](https://takarakagei.github.io/ultimate-it-hands-on/beginner/04-prog/06-test/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    新しいケーキの**味見**をしたいとき、本物のお客さまが来て注文するのを待っていたら、いつ確かめられるか分かりません。
    そこで店長は、**味見の係を自分で指名します**。「今日はあなたがお客さま役ね」と、外から決めて渡すのです。

    プログラムも同じです。関数の中で「今の時刻」を自分で取りに行く（本物のお客さまを待つ）のではなく、**外から受け取る**ようにすれば、テストでは「月曜の21時」という役を渡して、いつでも確かめられます。

    **例えが合わないところ：** 味見の係は人なので、本物と少し反応が違うかもしれません。テストで渡す時刻は、本物の`datetime`とまったく同じ種類の値なので、関数から見て区別はつきません。

```mermaid
flowchart LR
  subgraph BEFORE["今：中で取りに行く"]
    F1["status_message()"] --> N["datetime.now()<br>本物の今"]
  end
  subgraph AFTER["作りかえ後：外から受け取る"]
    T["テスト"] -- "月曜21時の時計" --> F2["status_message(clock)"]
    P["本番"] -- "datetime.now" --> F2
  end
```

## 仕組みを知ろう

### テストしにくい関数

次のようなものに頼る関数は、テストしにくくなります。

| 頼っているもの | 困ること |
|---|---|
| 今の時刻・日付 | 実行する時間によって、結果が変わる |
| 乱数 | 毎回、結果が変わる |
| ファイル・データベース・ネットワーク | 準備が大変。遅い。ほかのテストと影響し合う |

`hours_legacy.py`の`status_message`は、中で`datetime.now()`を呼んでいます。この関数の「火曜日は準備中」を確かめるには、火曜日に実行するしかありません。

### 依存の注入

関数が頼っているもの（**依存**）を、中で作ったり取りに行ったりせず、**引数で外から渡す**形にすることを、**依存の注入**（DI）と呼びます。

```python
def status_message(clock=datetime.now):
    now = clock()       # 渡された時計で、今の時刻を知る
    ...
```

- 本番では、何も渡さなければ`datetime.now`（本物の時計）が使われる
- テストでは、決まった日時を返す関数を渡す

もう1つの方法は、計算の部分を「時刻を受け取って答えを返すだけの関数」（`is_open(now)`）に分けることです。同じ入力なら必ず同じ答えを返すので、テストがとても書きやすくなります。

```mermaid
flowchart TD
  C["status_message(clock)<br>時計から今を知り、文を作る"] --> I["is_open(now)<br>今は営業中？"]
  C --> NO["next_open(now)<br>次の開店はいつ？"]
  NO --> I
  I --> R["同じ now なら<br>いつも同じ答え<br>→ テストしやすい"]
```

!!! info "現場では"

    テストしにくいコードは、たいてい「1つの関数が、計算と、外とのやり取り（時刻・ファイル・DB）を両方している」コードです。現場では、計算の部分を外とのやり取りから切り離し、計算の部分を中心にテストします。テストが書きにくいと感じたら、それは設計を見直す合図です。

### parametrizeとfixture

`@pytest.mark.parametrize`を使うと、同じテストを、いろいろな入力と答えの組で何回も実行できます。

```python
@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2027, 1, 18, 8, 0), True),    # 月曜・開店ちょうど
        (datetime(2027, 1, 18, 20, 0), False),  # 月曜・閉店ちょうど
    ],
)
def test_is_open(now, expected):
    assert is_open(now) is expected
```

**fixture**は、テストの下準備を返す関数です。`@pytest.fixture`を付けて作り、テスト関数の引数に同じ名前を書くと、pytestが呼び出して渡してくれます。

```python
@pytest.fixture
def monday_night():
    return datetime(2027, 1, 18, 21, 0)


def test_準備中(monday_night):
    ...
```

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>依存（Dependency） | 関数やプログラムが、動くために頼っているもの |
| <span class="term-star">★</span>依存の注入（Dependency injection） | 依存を中で作らず、引数などで外から渡すこと |
| <span class="term-star">★</span>fixture | テストの下準備を返す、pytestの仕組み |
| ☆parametrize | 同じテストを、いろいろな入力で何回も実行する、pytestの仕組み |
| ☆テストダブル（Test double） | テストのために、本物のかわりに使う値や関数。決まった日時を返す時計など |

!!! question "考えてみよう　`I01-PROG-006-Q1`"

    `legacy/hours_legacy.py`を開いて読んでください。

    - この`status_message`をテストするとき、困ることを2つ挙げてください。
    - 「月曜21時に見ると、次の開店は水曜8時」のような機能を足すと、テストはさらにどう難しくなりますか。

## 自分で書いてみよう　`I01-PROG-006-H1`

`hours.py`を、テストしやすい形で一から作ります。そのあと、`test_hours.py`でテストを書きます。

```mermaid
flowchart TD
  N["now（受け取った日時）"] --> Q1{"is_open(now)?"}
  Q1 -->|"はい"| R1["now を返す"]
  Q1 -->|"いいえ"| Q2{"今日の開店時刻を<br>過ぎている？"}
  Q2 -->|"はい"| D1["探す日 = 明日"]
  Q2 -->|"いいえ"| D2["探す日 = 今日"]
  D1 --> Q3{"探す日は定休日？"}
  D2 --> Q3
  Q3 -->|"はい"| D3["探す日 = 次の日"] --> Q3
  Q3 -->|"いいえ"| R2["探す日の 8:00 を返す"]
```

これは`next_open`の流れです。月曜21時なら、探す日は火曜 → 定休日なので水曜 → 水曜8:00になります。

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`hours.py`に、お店の営業時間を扱う関数を書き、`test_hours.py`でテストします。

- `is_open(now)`・`next_open(now)`：その日時が営業中か／次に開店する日時はいつか
- `status_message(clock=datetime.now)`：今の日時を時計から受け取り、`営業中です（20:00まで）`のような案内文を返す

今の日時を関数の中で直接読まずに、時計（`clock`）として受け取るので、テストでは決まった日時を渡せます。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 曜日と時刻を取り出す | `is_open`で定休日と営業時間を調べ、`status_message`で`08:00`や`1月20日`の形にする |
| 2 | 次の日の、決まった時刻 | `next_open`で、次の日の開店の日時を作る |
| 3 | 決まった日時を返す時計 | `test_hours.py`で、`status_message`に渡す時計 |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 曜日と時刻を取り出す

**目的：** `is_open`は、日時の曜日が定休日でないか、時刻が開店から閉店の間かを調べます。`status_message`は、時刻を`08:00`、日付を`1月20日`の形の文字にします。

`datetime`の`weekday()`は曜日の番号（月曜日が0、日曜日が6）、`time()`は時刻だけを返します。`f"{日時:%H:%M}"`と書くと、`08:00`の形の文字になります。

```pycon
>>> from datetime import datetime, time, timedelta
>>> now = datetime(2027, 1, 18, 10, 0)
>>> now.weekday()
0
>>> now.time()
datetime.time(10, 0)
>>> now.time() < time(20, 0)
True
>>> f"{now:%H:%M}"
'10:00'
>>> now.month, now.day
(1, 18)
```

| 行 | すること |
|---|---|
| `now.weekday()` | 曜日の番号。2027年1月18日は月曜日なので`0`（`is_open`で定休日かを見る） |
| `now.time() < time(20, 0)` | 時刻だけを取り出して、閉店の20:00と比べる |
| `f"{now:%H:%M}"` | `10:00`の形の文字にする（`status_message`） |
| `now.month, now.day` | 月と日。`1月18日`の形を作るのに使う |

#### 2. 次の日の、決まった時刻

**目的：** `next_open`は、営業していないとき、次に開店する日時を返します。そのために「次の日の8:00」のような日時を作ります。

`date()`で日付だけにして`timedelta(days=1)`を足し、`datetime.combine`で時刻と合わせます。

```pycon
>>> day = now.date() + timedelta(days=1)
>>> datetime.combine(day, time(8, 0))
datetime.datetime(2027, 1, 19, 8, 0)
```

| 行 | すること |
|---|---|
| `now.date() + timedelta(days=1)` | 日付だけにして、1日足す |
| `datetime.combine(day, time(8, 0))` | 次の日の8:00の日時を作る（`next_open`） |

#### 3. 決まった日時を返す時計

**目的：** `status_message`は、時計`clock`を呼んで今の日時を受け取ります。テストでは、いつも同じ日時を返す時計を渡せば、何時に動かしても同じ結果になります。

`lambda: datetime(…)`は、引数なしで呼ぶと、いつも同じ日時を返す関数です。テストでは、これを`clock`として渡します。

```pycon
>>> clock = lambda: datetime(2027, 1, 18, 10, 0)
>>> clock()
datetime.datetime(2027, 1, 18, 10, 0)
>>> clock().weekday()
0
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `04-prog/06-testable/hours.py`
- `04-prog/06-testable/test_hours.py`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 04-prog/06-testable/hours.py 04-prog/06-testable/test_hours.py
```

<!-- design:04-prog/06-testable/hours.py -->
**`04-prog/06-testable/hours.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""営業時間の判定。今の時刻を外から受け取るので、どんな日時でもテストできる。"""`
2. 使うモジュールと、決まった値を書きます。

    ```python
    from datetime import datetime, time, timedelta

    OPEN = time(8, 0)
    CLOSE = time(20, 0)
    CLOSED_WEEKDAYS = {1}  # 火曜日（月曜日が0）
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `is_open(now: datetime) -> bool` | `now`が営業中なら`True`。定休日と、`OPEN`より前・`CLOSE`以降は営業していない（20:00ちょうどは閉店） |
    | `next_open(now: datetime) -> datetime` | `now`が営業中なら`now`を、そうでなければ次に開店する日時を返す |
    | `status_message(clock=datetime.now) -> str` | `clock()`で今の日時を受け取り、案内文を返す。営業中は`営業中です（20:00まで）`、準備中は`準備中です（次の開店：1月20日 08:00）`の形 |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="04-prog/06-testable/hours.py（ファイル全体の形）"
"""営業時間の判定。今の時刻を外から受け取るので、どんな日時でもテストできる。"""

from datetime import datetime, time, timedelta

OPEN = time(8, 0)
CLOSE = time(20, 0)
CLOSED_WEEKDAYS = {1}  # 火曜日（月曜日が0）


def is_open(now: datetime) -> bool:
    """now が営業中なら True を返す。定休日と、OPEN より前・CLOSE 以降は営業していない。"""
    ...  # 自分で書く


def next_open(now: datetime) -> datetime:
    """now が営業中なら now を、そうでなければ次に開店する日時を返す。"""
    ...  # 自分で書く


def status_message(clock=datetime.now) -> str:
    """clock() で今の日時を受け取り、案内文を返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 曜日は`now.weekday()`（月曜日が0）、時刻は`now.time()`
- 日付だけを1日進めるには`day + timedelta(days=1)`、日付と時刻を合わせるには`datetime.combine(day, OPEN)`
- 時刻を「08:00」の形にするには`f"{n:%H:%M}"`、月と日は`n.month`と`n.day`
<!-- /design -->

<!-- design:04-prog/06-testable/test_hours.py -->
**`04-prog/06-testable/test_hours.py`の設計**

1. 使うモジュールを読み込みます。

    ```python
    from datetime import datetime

    import pytest

    from hours import is_open, next_open, status_message
    ```

    `from hours import …`は、同じフォルダの`hours.py`（H1で作ったファイル）から、関数を読み込む行です（04章04）。

2. 次のテストを、**中身を自分で考えて**書きます。日付は、2027年1月18日（月）・19日（火）・20日（水）を使うと考えやすくなります。

    | テスト | 確かめること |
    |---|---|
    | `test_is_open` | `parametrize`で、開店の1分前・開店ちょうど・閉店の1分前・閉店ちょうど・定休日を確かめる |
    | `test_next_open` | `parametrize`で、営業中・開店前・月曜の夜（→水曜）・火曜の朝（→水曜）を確かめる |
    | `test_status_message_営業中` | 決まった日時を返す時計を渡して、営業中の案内文を確かめる |
    | `test_status_message_準備中` | fixtureで月曜21時を用意し、準備中の案内文を確かめる |

**書き方のヒント**

- 決まった日時を返す時計は`lambda: datetime(2027, 1, 18, 10, 0)`のように作れる
- テストは`hours.py`の3つの関数だけを使って書く（`check.py`は、あなたのテストを、わざと壊した`hours.py`で動かして、間違いを見つけられるか確かめます）
<!-- /design -->

書けたら、まずpytestで実行し、次に動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/04-prog/06-testable
python -m pytest test_hours.py -v
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-PROG-006-H1
```

`-v`を付けると、テストが1つずつ表示されます。`parametrize`のテストは、入力の組ごとに1行ずつ出ます。

```text
test_hours.py::test_is_open[now0-False] PASSED                           [  9%]
test_hours.py::test_is_open[now1-True] PASSED                            [ 18%]
…
test_hours.py::test_status_message_準備中 PASSED                         [100%]

============================== 11 passed in 0.01s ==============================
```

```text
✅ 1 営業中かを判定できる
✅ 2 次の開店日時を求められる
✅ 3 時計を外から渡せる
✅ 4 正しいhoursでテストが合格する
✅ 5 閉店時刻の間違いを見つけられる
✅ 6 定休日の間違いを見つけられる
✅ 7 次の開店日の間違いを見つけられる
✅ 8 時計を使わない間違いを見つけられる

合格：8/8。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-PROG-006-Q2`"

    `check.py`の8番は、`status_message`の中を`now = datetime.now()`に書きかえた`hours.py`で、あなたのテストが失敗するかを確かめています。

    - あなたのテストが「営業中」の場合しか確かめていなかったら、8番はどうなると思いますか。時間帯によって結果が変わる理由も説明してください。
    - 「実行する時間によって、合格したり失敗したりするテスト」は、チームにとって何が困りますか。

## Claudeと答え合わせしよう

```text
I01-PROG-006-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 時刻・乱数・ファイル・ネットワークに頼る関数は、テストしにくい
    - 頼っているもの（依存）は、中で取りに行かず、引数で外から渡す（依存の注入）
    - 計算の部分を「受け取って返すだけの関数」に分けると、テストが書きやすくなる
    - テストが書きにくいと感じたら、設計を見直す合図

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `TypeError: 'datetime.datetime' object is not callable` | `status_message`に、時計（関数）ではなく日時を渡していないか。`lambda: datetime(...)`で渡す |
| `fixture 'monday_night' not found` | fixtureの関数に`@pytest.fixture`を付けたか。名前は引数と同じか |
| 「次の開店日の間違いを見つけられる」が不合格 | 月曜の夜から、定休日をまたぐ場合をテストしているか |
| 「時計を使わない間違いを見つけられる」が、時間によって合格・不合格になる | 営業中と準備中の、両方の案内文をテストしているか |

!!! next "次のレベル"

    上級では、ファイルやデータベースを使う部分のテスト（モック、テスト用のコンテナ）や、テストの種類（単体・結合・E2E）の組み立て方を学びます。
