---
id: I01-WEB-002
title: FastAPIでAPIを作る
level: 中級
area: Web
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  fastapi: "0.168"
  pydantic: "2.14"
  uvicorn: "0.58"
sources:
  - title: "FastAPI：Tutorial - User Guide"
    url: "https://fastapi.tiangolo.com/tutorial/"
  - title: "FastAPI：Request Body"
    url: "https://fastapi.tiangolo.com/tutorial/body/"
  - title: "FastAPI：Handling Errors"
    url: "https://fastapi.tiangolo.com/tutorial/handling-errors/"
  - title: "MDN：HTTP レスポンスステータスコード"
    url: "https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Status"
---

# FastAPIでAPIを作る

## このページでできるようになること

- FastAPIで、URLとメソッドごとの処理（エンドポイント）を書ける
- Pydanticのモデルで、受け取るデータの形と条件を決め、正しくない入力を自動で断れる
- 状況に合ったステータスコード（201・404・409・422など）を返せる
- 自動で作られるAPIの説明書（OpenAPI）を、画面で確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/02-fastapi/app.py` | 自分で作る（`I01-WEB-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    06章の最初に描いた自分の構成図（`06-web/01-session/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の予約API（FastAPIとPydantic）です
    - 図の予約APIに、作るエンドポイント（GET・POST /reservations など）を書きこもう

## 案件の場面

!!! case "Issue #42　予約のAPIを作る"

    **佐倉さんより：**
    予約の画面を作るチームから、APIの仕様が届きました。サーバー側をお願いします。

    | メソッド | パス | すること |
    |---|---|---|
    | GET | `/reservations` | 予約の一覧 |
    | POST | `/reservations` | 予約を作る（人数は1〜8人） |
    | GET | `/reservations/{id}` | 予約を1件 |
    | DELETE | `/reservations/{id}` | 予約を取り消す |

    **北村さん：** 入力のチェックを手で書くと、漏れが出やすい。FastAPIとPydanticに任せよう。

!!! info "初級の復習"

    APIとJSON、メソッドは、初級の「[APIとJSON](https://takarakagei.github.io/ultimate-it-hands-on/beginner/06-web/03-api/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    APIのサーバーは、カフェの**注文カウンター**です。

    - **エンドポイント**：カウンターの窓口。「注文はこちら（POST）」「受け取りはこちら（GET）」と、目的ごとに分かれている
    - **Pydanticのモデル**：**注文用紙**。書く欄と、書き方（人数は1〜8）が決まっていて、正しく書けていない用紙は、店員が受け取る前に返す
    - **ステータスコード**：店員の**返事**。「承りました（201）」「その番号の注文はありません（404）」「書き方が違います（422）」

    **例えが合わないところ：** 本物の店員は、書き間違いを見て意味をくみ取ってくれることがあります。APIは、決めた形と違えば、くみ取らずに必ず断ります。だから、どこが違うかを、返事の中で詳しく伝えます。

```mermaid
flowchart LR
  C(("画面")) -- "POST /reservations<br>JSON" --> V{"Pydantic が<br>形と条件を確かめる"}
  V -->|"違う"| E["422<br>どこが違うかを返す"]
  V -->|"OK"| F["あなたの関数<br>create_reservation"]
  F -->|"同じ予約がある"| X["409"]
  F -->|"保存した"| OK["201<br>番号付きの予約"]
```

## 仕組みを知ろう

### エンドポイント

FastAPIでは、関数の上に`@app.メソッド("パス")`を付けると、その関数がエンドポイントになります。パスの`{reservation_id}`の部分は、関数の引数で受け取れます。型ヒントに`int`と書けば、数でなければ自動で422になります。

```python title="一般形"
app = FastAPI()

@app.メソッド("パス/{引数名}", status_code=成功したときのコード)   # メソッドは get・post・delete など
def 関数名(引数名: 型, data: モデルのクラス) -> 返す型:            # {引数名} の所と、本文（JSON）を受け取る
    return 返すデータ                                              # JSON にして返される
```

```python
@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: int) -> Reservation:
    ...
```

### Pydanticのモデル

受け取るJSONの形は、`BaseModel`を継承したクラスで決めます。`I01-PROG-003`のデータクラスと似ていますが、Pydanticは**受け取ったときに、型と条件を実際に確かめます**。

```python title="一般形"
class モデル名(BaseModel):
    欄の名前: 型                         # 受け取ったデータを、この型に変換して確かめる
    欄の名前: 型 = Field(決まり)         # ge=以上、le=以下、min_length=最小の文字数、max_length=最大の文字数
```

```python
class ReservationIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    day: date               # "2027-01-15" を date に変換する
    start: time
    party: int = Field(ge=1, le=8)   # ge は「以上」、le は「以下」
```

関数の引数に`data: ReservationIn`と書くと、FastAPIはリクエストの本文（JSON）をこのモデルに変換して渡します。変換できなければ、関数は呼ばれずに422が返ります。

### ステータスコード

| コード | 意味 | この案件で使う場面 |
|---|---|---|
| 200 OK | 成功 | 一覧・1件を返す |
| 201 Created | 作った | 予約を作った |
| 204 No Content | 成功。返す本文はない | 予約を取り消した |
| 404 Not Found | 見つからない | ない番号を指定された |
| 409 Conflict | 今の状態とぶつかる | 同じ予約がすでにある |
| 422 Unprocessable Content | 内容が正しくない | 人数が9人、名前が空 |

エラーのときは、`raise HTTPException(status_code=404, detail="予約が見つかりません")`のように、例外を起こします。

### APIの説明書

FastAPIは、書いたエンドポイントとモデルから、APIの説明書（**OpenAPI**の形式）を自動で作ります。サーバーを起動して`/docs`を開くと、説明書の画面で、APIを試しに呼ぶこともできます。

```mermaid
flowchart TD
  CODE["app.py<br>エンドポイントとモデル"] --> OA["/openapi.json<br>説明書（機械が読む形）"]
  OA --> DOCS["/docs<br>説明書の画面<br>ここから試せる"]
  OA --> FE["画面を作るチーム<br>仕様として読む"]
```

!!! info "現場では"

    コードから説明書が作られるので、「説明書と実際の動きが食い違う」ことが起きにくくなります。画面を作るチームとは、`/docs`の画面やOpenAPIのファイルを見ながら、APIの形を相談します。エラーの`detail`に何を入れるかも、画面で表示する文に関わるので、一緒に決めておきます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>エンドポイント（Endpoint） | APIの、パスとメソッドの組み合わせごとの窓口 |
| <span class="term-star">★</span>ステータスコード（Status code） | レスポンスの結果を表す3けたの数。2xxは成功、4xxは送る側の問題 |
| <span class="term-star">★</span>バリデーション（Validation） | 受け取ったデータが、決めた形と条件に合っているか確かめること |
| ☆Pydantic | Pythonで、データの形を決めて確かめるライブラリ。FastAPIが使う |
| ☆OpenAPI | APIの仕様を書くための、決まった形式 |

!!! question "考えてみよう　`I01-WEB-002-Q1`"

    次のリクエストを送ったとき、どのステータスコードが返るのがよいと思いますか。理由も書いてください。

    1. `POST /reservations`に`{"name": "佐藤", "day": "2027-01-15", "start": "18:30", "party": "4人"}`
    2. 予約が1件もないときに、`GET /reservations`
    3. 予約が1件もないときに、`GET /reservations/1`
    4. `DELETE /reservations/abc`

## 自分で書いてみよう　`I01-WEB-002-H1`

Issue #42の仕様どおりに、予約のAPIを作ります。予約は、データベースのかわりに、プログラムの中の辞書に保存します（データベースは07章で使います）。

```mermaid
flowchart TD
  P["POST /reservations"] --> M["data: ReservationIn<br>（Pydantic が確かめ済み）"]
  M --> Q{"同じ name・day・start の<br>予約がある？"}
  Q -->|"ある"| E["HTTPException 409"]
  Q -->|"ない"| N["Reservation(id=next_id, …)<br>辞書に保存"]
  N --> I["next_id を1増やす"]
  I --> R["201 で予約を返す"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`app.py`に、FastAPIで予約のAPIを作ります。

- `ReservationIn`・`Reservation`：受け取る予約のデータの形と決まり（名前は1〜50文字、人数は1〜8など）／それに番号を足した形
- `list_reservations`・`create_reservation`・`get_reservation`・`delete_reservation`：一覧・作る・1件取り出す・消すの4つのAPI

予約は、プログラムの中のリストに覚えておき、番号は`next_id`で1つずつ増やします。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | Pydanticのモデル | `ReservationIn`で、受け取るデータの型と決まりを書く |
| 2 | クラスを受けつぐ | `Reservation(ReservationIn)`。`create_reservation`で`Reservation(id=next_id, **data.model_dump())`と作る |
| 3 | `global` | `create_reservation`で、関数の外の`next_id`を1増やす |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. Pydanticのモデル

**目的：** `ReservationIn`は、APIが受け取る予約の形です。届くデータは文字のことがあるので、`day`を日付に、`party`を数に変換し、人数が1〜8か、名前が1〜50文字かを確かめます。合わなければ、FastAPIが自動で422の答えを返します。

`BaseModel`を受けつぐクラスに、欄と型を書くと、受け取ったデータを、その型に変換して確かめてくれます。`Field(ge=1, le=8)`は「1以上8以下」、`Field(min_length=1, max_length=50)`は「1〜50文字」という決まりです。`モデル.model_dump()`は、中身を辞書にします。

```pycon
>>> from datetime import date
>>> from pydantic import BaseModel, Field
>>> class Order(BaseModel):
...     name: str = Field(min_length=1, max_length=50)
...     day: date
...     party: int = Field(ge=1, le=8)
...
>>> o = Order(name="佐藤", day="2027-01-15", party="4")
>>> o
Order(name='佐藤', day=datetime.date(2027, 1, 15), party=4)
>>> o.day
datetime.date(2027, 1, 15)
>>> o.model_dump()
{'name': '佐藤', 'day': datetime.date(2027, 1, 15), 'party': 4}
```

文字の`"2027-01-15"`と`"4"`が、`date`と`int`に変換されました。決まりに合わないと、`ValidationError`が出ます（FastAPIは、これを422の答えにします）。`エラー.error_count()`は、合わなかった決まりの数です。

```pycon
>>> try:
...     Order(name="", day="2027-01-15", party=9)
... except Exception as e:
...     print(type(e).__name__, e.error_count(), "件")
...
ValidationError 2 件
```

#### 2. クラスを受けつぐ

**目的：** `Reservation`は、`ReservationIn`の欄に番号`id`を足した形です。同じ欄を書き直さずに、受けつぎます。`create_reservation`は、受け取ったデータに番号を付けて、`Reservation`を作ります。

`class 子(親):`と書くと、親のクラスの欄やメソッドを、そのまま受けつぎます（**継承**。初級04章08）。設計の`Reservation(ReservationIn)`は、`ReservationIn`の欄に`id`を足したものです。`**辞書`は、辞書を「キー=値」の引数に広げます（初級06章03）。

```pycon
>>> class Saved(Order):
...     id: int
...
>>> Saved(id=1, **o.model_dump())
Saved(name='佐藤', day=datetime.date(2027, 1, 15), party=4, id=1)
```

| 行 | すること |
|---|---|
| `class Saved(Order): id: int` | `Order`の欄を受けつぎ、`id`を足す |
| `o.model_dump()` | 予約の中身を辞書にする |
| `Saved(id=1, **o.model_dump())` | 辞書を`name=…, day=…, party=…`に広げ、`id=1`と一緒に渡す（`create_reservation`） |

#### 3. `global`

**目的：** `create_reservation`は、予約に番号を付けるたびに、関数の外の`next_id`を1増やします。関数の中から外の変数に入れ直す書き方を確かめます。

関数の中で、関数の外の変数に`=`で入れ直すには、先に`global 名前`と書きます。書かないと、関数の中だけの変数として扱われ、エラーになります。

```python title="一般形"
def 関数名():
    global 変数名   # 関数の外の変数に、= で入れ直せるようにする
    変数名 = 値
```

```pycon
>>> next_id = 1
>>> def take():
...     global next_id
...     n = next_id
...     next_id += 1
...     return n
...
>>> take()
1
>>> take()
2
>>> next_id
3
```

| 行 | すること |
|---|---|
| `global next_id` | 関数の外の`next_id`を使うと宣言する |
| `n = next_id` → `next_id += 1` | 今の番号を取っておき、外の`next_id`を1増やす |
| `take()`を2回 | 1、2と番号が増える。外の`next_id`は3になった |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `06-web/02-fastapi/app.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 06-web/02-fastapi
touch 06-web/02-fastapi/app.py
```

<!-- design:06-web/02-fastapi/app.py -->
**`06-web/02-fastapi/app.py`の設計**

1. ファイルの最初に、何をするファイルかと、起動のしかた（`uvicorn app:app --reload`）を書きます（docstring）。
2. 使うモジュールを読み込み、アプリを作ります。

    ```python
    from datetime import date, time

    from fastapi import FastAPI, HTTPException, status
    from pydantic import BaseModel, Field

    app = FastAPI(title="こもれび珈琲 予約API")
    ```

3. 2つのモデルを書きます。

    | クラス | 欄 |
    |---|---|
    | `ReservationIn(BaseModel)` | `name`（1〜50文字）、`day: date`、`start: time`、`party`（1〜8） |
    | `Reservation(ReservationIn)` | `ReservationIn`の欄に、`id: int`を足したもの |

4. 保存する場所を用意します。

    ```python
    reservations: dict[int, Reservation] = {}
    next_id = 1
    ```

5. 次のエンドポイントを、**中身を自分で考えて**書きます。

    | 関数 | メソッドとパス | すること |
    |---|---|---|
    | `list_reservations()` | GET `/reservations` | 予約の一覧を、番号の順にリストで返す |
    | `create_reservation(data)` | POST `/reservations`（201） | 同じ名前・日・時刻の予約があれば409。なければ番号を付けて保存し、返す |
    | `get_reservation(reservation_id)` | GET `/reservations/{reservation_id}` | 番号の予約を返す。なければ404 |
    | `delete_reservation(reservation_id)` | DELETE `/reservations/{reservation_id}`（204） | 番号の予約を消す。なければ404 |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="06-web/02-fastapi/app.py（ファイル全体の形）"
"""こもれび珈琲の予約API（FastAPI）。"""

from datetime import date, time

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="こもれび珈琲 予約API")


class ReservationIn(BaseModel):
    """予約を作るときに受け取るデータ。"""

    ...  # 自分で書く


class Reservation(ReservationIn):
    """保存した予約（番号付き）。"""

    ...  # 自分で書く


reservations: dict[int, Reservation] = {}
next_id = 1


@app.get("/reservations")
def list_reservations() -> list[Reservation]:
    """予約の一覧を、番号の順に返す。"""
    ...  # 自分で書く


@app.post("/reservations", status_code=status.HTTP_201_CREATED)
def create_reservation(data: ReservationIn) -> Reservation:
    """予約を作り、番号を付けて返す。同じ日・同じ時刻・同じ名前の予約があれば 409。"""
    ...  # 自分で書く


@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: int) -> Reservation:
    """番号の予約を返す。なければ 404。"""
    ...  # 自分で書く


@app.delete("/reservations/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reservation(reservation_id: int) -> None:
    """番号の予約を取り消す。なければ 404。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 成功したときのコードは`@app.post("/reservations", status_code=status.HTTP_201_CREATED)`のように指定する
- `Reservation(id=next_id, **data.model_dump())`で、受け取ったデータに番号を付けた予約を作れる
- 関数の中で`next_id`を書きかえるには、最初に`global next_id`と書く
- 戻り値の型ヒント（`-> list[Reservation]`など）を書くと、説明書にも返す形が載る
<!-- /design -->

書けたら、サーバーを起動します。

```bash title="一般形"
uvicorn ファイル名:変数名 --reload   # ファイルの中の FastAPI の変数（app）を、サーバーとして動かす（--reload は、保存したら自動で読み直す）
```

```bash
cd 06-web/02-fastapi
uvicorn app:app --reload
```

`--reload`を付けると、ファイルを保存するたびに、サーバーが自動で読み込み直します。別のターミナルから、予約を作ってみます。

```bash
curl -X POST http://localhost:8000/reservations -H "Content-Type: application/json" -d '{"name": "佐藤", "day": "2027-01-15", "start": "18:30", "party": 4}'
curl -X POST http://localhost:8000/reservations -H "Content-Type: application/json" -d '{"name": "鈴木", "day": "2027-01-15", "start": "18:30", "party": 12}'
```

```text
{"name":"佐藤","day":"2027-01-15","start":"18:30:00","party":4,"id":1}
{"detail":[{"type":"less_than_equal","loc":["body","party"],"msg":"Input should be less than or equal to 8","input":12,"ctx":{"le":8}}]}
```

12人の予約は、あなたの関数が呼ばれる前に、Pydanticが断りました。`loc`で、どの欄が違うかが分かります。ブラウザで<http://localhost:8000/docs>を開き、説明書の画面も見てみましょう。

確かめたら、サーバーを`Ctrl+C`で止めて、動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-WEB-002-H1
```

```text
✅ 1 予約を作って一覧に出る
✅ 2 正しくない入力は422
✅ 3 同じ予約は409
✅ 4 1件の取得と取り消し
✅ 5 APIの説明書が作られる

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-WEB-002-Q2`"

    このAPIは、予約をプログラムの中の辞書に保存しています。

    - サーバーを再起動すると、予約はどうなりますか。
    - サーバーを2台に増やして、リクエストを交互に振り分けると、どんなおかしなことが起きますか。
    - これを解決するには、何を使えばよいと思いますか。

## Claudeと答え合わせしよう

```text
I01-WEB-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - エンドポイントは、パスとメソッドの組み合わせ。FastAPIでは関数にデコレーターを付けて書く
    - 受け取るデータの形と条件はPydanticのモデルで決め、正しくない入力は自動で422にする
    - 結果に合ったステータスコードを返す。成功は2xx、送る側の問題は4xx
    - 説明書（OpenAPI）はコードから作られ、`/docs`で確かめられる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `Error loading ASGI app. Could not import module "app"` | `06-web/02-fastapi`フォルダで`uvicorn`を実行しているか |
| `UnboundLocalError: cannot access local variable 'next_id'` | 関数の最初に`global next_id`を書いたか |
| POSTが422になり、`"loc":["body"]`と出る | `-H "Content-Type: application/json"`を付けたか。JSONの`"`と`'`が正しいか |
| 「1件の取得と取り消し」が不合格 | 取り消しの成功は`status_code=status.HTTP_204_NO_CONTENT`。ない番号は404 |

!!! next "次のレベル"

    上級では、APIのバージョンの付け方、ページ分け（たくさんのデータを少しずつ返す）、認証付きのAPIの設計、性能の測り方を学びます。
