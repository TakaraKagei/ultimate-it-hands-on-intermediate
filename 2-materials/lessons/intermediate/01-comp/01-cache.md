---
id: I01-COMP-001
title: キャッシュとメモリの階層
level: 中級
area: コンピュータ
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Python documentation：collections.OrderedDict"
    url: "https://docs.python.org/3/library/collections.html#collections.OrderedDict"
  - title: "Python documentation：functools.lru_cache"
    url: "https://docs.python.org/3/library/functools.html#functools.lru_cache"
  - title: "Python documentation：time.monotonic"
    url: "https://docs.python.org/3/library/time.html#time.monotonic"
  - title: "MDN：HTTP caching"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching"
---

# キャッシュとメモリの階層

## このページでできるようになること

- データを置く場所（メモリ・ディスク・ネットワーク）による速さの違いを、測って説明できる
- キャッシュがなぜ速くなるのか、どんなときに困るのかを説明できる
- 期限と上限のあるキャッシュを書き、ヒット率で効果を確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `01-comp/01-cache/measure.py` | 最初からある（置き場所ごとの速さを測る） |
| `01-comp/01-cache/slow_store.py`、`bench_cache.py` | 最初からある（遅いデータベースと、キャッシュの効果を比べる道具） |
| `01-comp/01-cache/ttl_cache.py` | 自分で作る（`I01-COMP-001-H1`） |

## 案件の場面

!!! case "Issue #11　「予約の画面のメニューの一覧が遅い」"

    **森店長より：**
    予約の画面で、メニューの一覧が出るまで、少し待たされます。お昼の混む時間は、もっと遅いです。

    **北村さん：** メニューは1日に1回しか変わらないのに、表示のたびに、遠くのデータベースに読みに行っているんだ。一度読んだものを手元に置いておけば（キャッシュ）、速くなる。ただ、キャッシュは便利なぶん、古いデータを見せてしまうこともある。仕組みを理解して作ろう。

!!! info "初級の復習"

    CPU・メモリ・ストレージの役割は、初級の「[コンピュータの部品と役割](https://takarakagei.github.io/ultimate-it-hands-on/beginner/01-comp/01-parts/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    厨房で、材料をどこに置くかを考えてみます。

    - **手元のまな板**（CPUのキャッシュ）：すぐ取れるが、少ししか置けない
    - **冷蔵庫**（メモリ）：少し歩くが、たくさん入る
    - **裏の倉庫**（SSD・ディスク）：もっとたくさん入るが、取りに行くのに時間がかかる
    - **市場**（ネットワークの向こうのサーバー）：何でもあるが、行って帰るのにとても時間がかかる

    よく使う材料は、市場から買ってきたら**冷蔵庫に入れておきます**。これがキャッシュです。ただし、冷蔵庫は広くないので、**使っていないものから片付け**ます。また、牛乳のように**期限**があるものは、期限が過ぎたら捨てて、買い直します。

    **例えが合わないところ：** 冷蔵庫の牛乳は見れば古いと分かりますが、キャッシュの中のデータは、元のデータが変わっても、見た目では分かりません。だから期限を決めたり、変わったときに消したりする仕組みが要ります。

```mermaid
flowchart LR
  CPU["CPUのキャッシュ<br>とても速い・とても小さい"] --> MEM["メモリ<br>速い・小さめ"]
  MEM --> DISK["SSD・ディスク<br>遅め・大きい"]
  DISK --> NET["ネットワークの先<br>とても遅い・何でもある"]
```

## 仕組みを知ろう

### 測ってみる

`measure.py`は、メニューの1件を、4つの場所から読む時間を測ります。手元のmacOSで測った結果は、次のとおりでした（数字は、パソコンや、そのときの状態で変わります）。

| 読む場所 | 1回にかかった時間 | メモリと比べると |
|---|---|---|
| メモリ（辞書から1件） | 0.02マイクロ秒 | 1 |
| SQLite（1件を検索） | 約3.3マイクロ秒 | 約160倍 |
| ファイル（読んでJSONにする） | 約25〜30マイクロ秒 | 約1,500倍 |
| HTTP（同じPCのサーバー） | 約310〜330マイクロ秒 | 約16,000倍 |

同じパソコンの中のサーバーでも、HTTPはメモリの1万倍以上かかりました。本物のデータベースやAPIは別のサーバーにあるので、さらにネットワークの往復の時間が足されます。

ファイルを読むより、SQLiteで検索するほうが速かったのは、ファイルは毎回全部を読んでJSONに直しているのに対し、SQLiteは必要な1件だけを、索引を使って取り出しているからです。**どこが遅いかは、測ってみないと分からない**ことがよくあります。

### キャッシュの決まり

```mermaid
flowchart TD
  REQ["メニューの item7 がほしい"] --> HIT{"キャッシュにある？<br>期限内？"}
  HIT -->|"ある（ヒット）"| FAST["すぐ返す"]
  HIT -->|"ない・期限切れ（ミス）"| LOAD["データベースから読む"]
  LOAD --> PUT["キャッシュに入れる<br>（いっぱいなら、いちばん使われていないものを追い出す）"]
  PUT --> RET["返す"]
```

| 言葉 | 意味 |
|---|---|
| ヒット / ミス | キャッシュにあった / なかった |
| ヒット率 | ヒットの回数 ÷ 全部の回数。高いほど効いている |
| TTL（Time To Live） | 入れてから使える時間。過ぎたら読み直す |
| LRU（Least Recently Used） | いちばん長く使われていないものから追い出す決まり |

### スワップ

メモリが足りなくなると、OSは、メモリの中身の一部をディスクに逃がします（**スワップ**）。ディスクはメモリよりずっと遅いので、スワップがたくさん起きると、パソコンやサーバー全体が急に遅くなります。キャッシュに何でも入れてメモリを使い切ると、かえって遅くなることがあるので、**上限を決める**ことが大事です。スワップの使用量は、macOSなら`sysctl vm.swapusage`、Linuxなら`free -h`で見られます。

!!! info "現場では"

    キャッシュは、いろいろな場所で使われます。ブラウザ（HTTPのキャッシュ）、CDN、アプリの中、Redisなどのキャッシュ専用のサーバー（08章・16章で使います）。どこにキャッシュがあるかを知らないと、「直したのに、画面が変わらない」という問い合わせの原因が分かりません。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>キャッシュ（Cache） | 一度読んだデータを、速く取り出せる場所に置いておく仕組み |
| <span class="term-star">★</span>メモリの階層（Memory hierarchy） | 速くて小さい場所から、遅くて大きい場所までの並び |
| <span class="term-star">★</span>ヒット率（Hit rate） | キャッシュから取り出せた割合 |
| ☆TTL（Time To Live） | キャッシュに入れたものを使える時間 |
| ☆LRU | いちばん長く使われていないものから追い出す決まり |
| ☆スワップ（Swap） | メモリが足りないとき、中身の一部をディスクに逃がすこと |

!!! question "考えてみよう　`I01-COMP-001-Q1`"

    メニューの一覧に、TTLが30分のキャッシュを入れました。

    - 森店長が、カフェラテの値段を550円から580円に変えました。お客さまの画面に580円が出るのは、いつですか。困ることはありますか。
    - お客さまの「予約の一覧」にも、同じキャッシュを入れてよいでしょうか。メニューとの違いを考えてください。

## 自分で書いてみよう　`I01-COMP-001-H1`

期限（TTL）と上限（LRU）があるキャッシュを作ります。

```mermaid
flowchart TD
  G["get(key)<br>ない・期限切れなら None（ミス）<br>あれば値（ヒット）＋最後に動かす"]
  S["set(key, value)<br>期限＝今＋TTL<br>多すぎたら先頭を追い出す"]
  GL["get_or_load(key, loader)<br>なければ読んで入れる"]
  I["invalidate(key)<br>消す"]
  ST["stats()<br>ヒット・ミス・ヒット率"]
  GL --> G
  GL --> S
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`ttl_cache.py`に、期限（TTL）と上限のあるキャッシュ`TTLCache`を作ります。読み込んだ値を覚えておき、期限が切れたものや、いちばん長く使われていないものは捨てます。

- `__init__`：上限・TTL・時計を覚え、中身の`OrderedDict`を用意する
- `get`・`set`：期限を確かめて取り出す／期限を付けて入れ、上限を超えたら先頭から追い出す
- `get_or_load`・`invalidate`・`stats`：なければ読み込む／消す／当たりの割合を返す

設計には、`max_items: int`のような型ヒントと、`clock=time.monotonic`のように関数を渡す書き方が出てきます。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 型ヒント（`: int`・`-> int`） | `__init__`・`set`・`stats`・`__len__`などの1行目 |
| 2 | 関数を引数にする | `__init__`の`clock`。`get`・`set`で`clock()`を呼んで今の時刻を知る。テストでは偽の時計を渡す |
| 3 | `OrderedDict`の3つの動き | `get`で最後に動かし、`set`で先頭から追い出し、`invalidate`で消す |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 型ヒント

**目的：** 設計の関数には、`def __len__(self) -> int:`のように、引数と戻り値の型が書いてあります。この書き方が何を意味するのかを確かめます。書くか書かないかで、動きは変わりません。

設計の`max_items: int`や`-> int`のように、引数の後ろの`: 型`や、`)`の後ろの`-> 型`を**型ヒント**と呼びます。「ここには、この型の値を入れる・返す」という、読む人への説明です。Pythonは、実行するときには確かめません（違う型を入れても動きます）。くわしくは04章03で学び、型の誤りを見つける道具（mypy）も使います。

```pycon
>>> def twice(n: int) -> int:
...     return n * 2
...
>>> twice(3)
6
>>> twice("ab")
'abab'
```

| 行 | すること |
|---|---|
| `def twice(n: int) -> int:` | 「`n`には整数を入れ、整数を返す」と書いた関数 |
| `twice(3)` | 書いたとおり整数を入れると、`6`が返る |
| `twice("ab")` | 文字を入れても、エラーにならずに`'abab'`が返る。型ヒントは説明で、実行するときには確かめない |

#### 2. 関数を引数にする

**目的：** キャッシュは「期限が来たか」を時計で調べます。本物の時計だと、テストで期限切れを確かめるには本当に待たなければなりません。そこで`__init__`は、時計を関数として受け取ります。ふだんは`time.monotonic`を、テストでは決まった時刻を返す偽の時計を渡します。

`clock=time.monotonic`のように、`()`を付けずに関数の名前を書くと、関数そのものを渡せます。受け取った側は、`clock()`と`()`を付けて呼びます。`time.monotonic()`は、ある時点からの経過秒を返す時計です。テストでは、決まった数を返す自分の関数を渡せば、「時間がたった」ことにできます。

```pycon
>>> import time
>>> clock = time.monotonic
>>> clock() > 0
True
>>> now = 100.0
>>> def fake_clock():
...     return now
...
>>> fake_clock()
100.0
>>> now = 110.0
>>> fake_clock()
110.0
```

| 行 | すること |
|---|---|
| `clock = time.monotonic` | `()`を付けないので、関数そのものを`clock`に入れる |
| `clock() > 0` | `clock()`と呼ぶと、`time.monotonic()`を呼んだのと同じ |
| `def fake_clock(): return now` | 外の変数`now`を返す、偽の時計 |
| `now = 110.0`のあとの`fake_clock()` | `now`を変えると、返す時刻も変わる。テストでは、こうして「10秒たった」ことにする |

`fake_clock`は、外の変数`now`を、呼ばれたときに読みます。だから`now`を変えると、返す時刻も変わります。

#### 3. `OrderedDict`の3つの動き

**目的：** キャッシュの中身は、使った順に並べた`OrderedDict`です。`get`で使ったものを最後に動かし、`set`で上限を超えたら先頭（いちばん長く使われていないもの）を追い出し、`invalidate`でキーを消します。

初級の16章01で試した、入れた順番を覚える辞書です。もう一度だけ、設計で使う3つの動きを確かめます。

```pycon
>>> from collections import OrderedDict
>>> d = OrderedDict()
>>> d["a"] = 1
>>> d["b"] = 2
>>> d["c"] = 3
>>> d.move_to_end("a")
>>> list(d)
['b', 'c', 'a']
>>> d.popitem(last=False)
('b', 2)
>>> d.pop("zzz", None)
```

`d.pop(キー, None)`は、キーがあれば消して値を返し、なければ`None`を返します（エラーになりません）。

| 行 | すること | 設計では |
|---|---|---|
| `d.move_to_end("a")` | `a`をいちばん後ろに動かす | `get`で、使ったものに「最近使った」印を付ける |
| `d.popitem(last=False)` | いちばん前の組を取り出して消す | `set`で、上限を超えたら追い出す |
| `d.pop("zzz", None)` | ないキーでもエラーにならない | `invalidate`で、なくてもエラーにしない |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `01-comp/01-cache/ttl_cache.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 01-comp/01-cache/ttl_cache.py
```

<!-- design:01-comp/01-cache/ttl_cache.py -->
**`01-comp/01-cache/ttl_cache.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import time`と`from collections import OrderedDict`を書きます。
2. `TTLCache`クラスを、**中身を自分で考えて**書きます。

    | メソッド | すること |
    |---|---|
    | `__init__(self, max_items, ttl_seconds, clock=time.monotonic)` | 上限・TTL・時計を覚える。`max_items`が1より小さい、`ttl_seconds`が0以下なら`ValueError`。中身は`OrderedDict`（key → `(値, 期限の時刻)`）。`hits`と`misses`を0にする |
    | `get(self, key)` | ない、または`clock()`が期限以上なら（期限切れは消して）ミスを数えて`None`。あれば、ヒットを数え、`move_to_end`で「最近使った」印を付けて、値を返す |
    | `set(self, key, value)` | 期限を`clock() + ttl_seconds`にして入れ、最後に動かす。上限を超えたら、先頭（いちばん長く使われていないもの）から追い出す |
    | `get_or_load(self, key, loader)` | `get`で`None`なら、`loader(key)`で読んで`set`してから返す |
    | `invalidate(self, key)` | その`key`を消す。なくてもエラーにしない |
    | `stats(self)` | `{"hits": …, "misses": …, "hit_rate": …}`を返す。まだ1回も使っていなければ`hit_rate`は`0.0` |
    | `__len__(self)` | 入っている数を返す |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="01-comp/01-cache/ttl_cache.py（ファイル全体の形）"
"""期限（TTL）と、入れられる数の上限があるキャッシュ。"""

import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, max_items: int, ttl_seconds: float, clock=time.monotonic):
        ...  # 自分で書く

    def get(self, key):
        """あって期限内なら値を返し、使った印として最後に動かす。なければ None。"""
        ...  # 自分で書く

    def set(self, key, value) -> None:
        """値を入れる。多すぎたら、いちばん長く使われていないものを追い出す。"""
        ...  # 自分で書く

    def get_or_load(self, key, loader):
        """キャッシュになければ loader(key) で読み、入れてから返す。"""
        ...  # 自分で書く

    def invalidate(self, key) -> None:
        """その key を消す（元のデータが変わったとき）。なくてもエラーにしない。"""
        ...  # 自分で書く

    def stats(self) -> dict:
        ...  # 自分で書く

    def __len__(self) -> int:
        ...  # 自分で書く
```

**書き方のヒント**

- 時計を`clock`として外から渡すと、テストで「10秒たった」ことにでき、本当に待たずに確かめられる（04章の06と同じ考え方）
- `OrderedDict`は、`move_to_end(key)`で最後に動かし、`popitem(last=False)`で先頭を取り出せる
- `time.monotonic`は、パソコンの時刻を直しても戻らない時計。経過時間を測るのに使う
<!-- /design -->

```bash
cd 01-comp/01-cache
python measure.py
python bench_cache.py
```

```text
キャッシュなし：11.52秒（データベースを 200 回読んだ）
キャッシュあり：4.42秒（データベースを 77 回読んだ）
ヒット 123 回・ミス 77 回・ヒット率 62%
```

人気のメニューほどよく読まれるので、10件だけのキャッシュでも、6割以上がキャッシュから返りました。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-COMP-001-H1
```

```text
✅ 1 入れて取り出す
✅ 2 期限が過ぎたら消える
✅ 3 いっぱいになったら使われていないものから追い出す
✅ 4 なければ読んで入れる
✅ 5 ヒット率

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-COMP-001-Q2`"

    `bench_cache.py`の`max_items=10`を、`3`や`30`に変えて、動かしてみてください。

    - ヒット率と時間は、どう変わりましたか。
    - 上限を大きくすればするほどよい、と言えますか。サーバーで動かすときに、何に気をつけますか。

## Claudeと答え合わせしよう

```text
I01-COMP-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 置き場所で速さは何桁も違う。どこが遅いかは、測って確かめる
    - キャッシュは、よく使うものを速い場所に置く。効果はヒット率で見る
    - 期限（TTL）と上限（LRU）を決める。元のデータが変わったら消す
    - 古いデータを見せて困るものは、キャッシュしないか、期限を短くする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 期限が過ぎても取り出せる | `clock()`と期限を比べたか。`>=`で比べたか |
| 「追い出す」で、違うものが消える | `get`のときにも`move_to_end`したか |
| `bench_cache.py`で`ModuleNotFoundError: No module named 'ttl_cache'` | `01-comp/01-cache`フォルダの中で実行しているか |
| ヒット率で`ZeroDivisionError` | まだ1回も使っていないとき、0で割っていないか |

## 片付け

`measure.py`が作った`menu.json`と`cafe.db`は、消してかまいません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
rm 01-comp/01-cache/menu.json 01-comp/01-cache/cafe.db
```

!!! next "次のレベル"

    上級では、CDNとHTTPのキャッシュの決まり（`Cache-Control`）、キャッシュとデータベースの食い違いを防ぐ方法、たくさんのリクエストが同時にミスしたときの対策を学びます。
