---
id: I01-CAP-002
title: ログイン付きのAPI
level: 中級
area: 総合プロジェクト
required: true
time_min: 135
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  fastapi: "0.168"
  sqlite: "3.54"
sources:
  - title: "OWASP：Password Storage Cheat Sheet"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html"
  - title: "Python Docs：hashlib（scrypt）"
    url: "https://docs.python.org/3/library/hashlib.html"
  - title: "SQLite：SQLite Foreign Key Support"
    url: "https://www.sqlite.org/foreignkeys.html"
---

# ログイン付きのAPI

## このページでできるようになること

- パスワードをハッシュにして保存し、ログインでトークンを渡せる
- トークンで「誰が呼んだか」を確かめ、自分のデータだけを扱えるようにできる
- 受け入れ条件（01）の決まりを、入力の検査とデータベースで守れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `17-cap/app/db/schema.sql` | 01で作った（テーブルの設計） |
| `17-cap/app/main.py` | 自分で作る（API） |

!!! mydiagram "今回作るアーキテクチャ"

    17章の最初に描いた自分の構成図（`17-cap/01-design/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のAPIとデータベースです
    - 図のAPIに、作るエンドポイントと、401・404を返すところを書きこもう

## 案件の場面

!!! case "Issue #91　「登録・ログイン・予約のAPIを作る」"

    **佐倉さんより：**
    設計が店長に通ったので、APIを作ろう。今回いちばん大事なのは、**ほかのお客さまの予約が見えない・消せない**ことだ。それと、パスワードは絶対にそのまま保存しない。データベースが漏れても、パスワードが分からないようにするんだ。

!!! info "初級の復習"

    FastAPIでAPIを作る方法は、中級の「[FastAPIでAPIを作る](../06-web/02-fastapi.md)」で、パスワードのハッシュと認証の考え方は、中級の「[認証と認可](../11-sec/03-auth.md)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    ログインは、**ホテルのチェックイン**です。

    - フロントで名前と身分証を見せる（メールアドレスとパスワード）と、部屋の**カードキー**（トークン）を渡されます
    - その後は、毎回身分証を見せずに、カードキーで部屋に入れます。カードキーで開くのは、自分の部屋だけです
    - カードキーには期限があり、チェックアウトの日を過ぎると開きません（`expires_at`）
    - ホテルは、身分証のコピーではなく、確かめるための記録だけを持っています（パスワードのハッシュ）

    **例えが合わないところ：** カードキーは手元に残りますが、トークンは文字列なので、写されると誰でも使えます。だから、HTTPSで送り、期限を付けます。

```mermaid
sequenceDiagram
  participant App as アプリ
  participant API
  participant DB as データベース
  App->>API: POST /login（email・password）
  API->>DB: password_hash を読む
  API->>API: scrypt で比べる
  API->>DB: sessions に token を保存（24時間）
  API-->>App: token
  App->>API: GET /reservations（Authorization: Bearer token）
  API->>DB: token から user を探す（期限内？）
  API->>DB: その user の予約だけを読む
  API-->>App: 自分の予約
```

## 仕組みを知ろう

### パスワードは「遅いハッシュ」で保存する

| 保存の仕方 | データベースが漏れたら |
|---|---|
| そのまま | パスワードがそのまま分かる。ほかのサービスで使い回していたら、そちらも危ない |
| 速いハッシュ（SHA-256だけ） | よく使われるパスワードを大量に試して、すぐに見つけられてしまう |
| 遅いハッシュ＋ソルト（scrypt） | 1つ試すのに時間とメモリがかかるので、大量に試せない。ソルトで、同じパスワードでもちがうハッシュになる |

OWASPは、Argon2idを第一に、使えなければscryptを、`N=2^17`・`r=8`・`p=1`以上で使うよう勧めています。Pythonに最初からある`hashlib.scrypt`で使えます。この設定は約128MiBのメモリを使うので、`maxmem`を広げます。

```python
import hashlib, secrets

salt = secrets.token_bytes(16)
digest = hashlib.scrypt(password.encode(), salt=salt, n=2**17, r=8, p=1, maxmem=2**28)
stored = f"scrypt${salt.hex()}${digest.hex()}"
```

比べるときは、保存したソルトで同じ計算をし、`hmac.compare_digest`で比べます（比べる時間から、中身を推測されにくくするため）。

### トークンと、ステータスコード

```mermaid
flowchart TD
  REQ["リクエスト"] --> H{"Authorization:<br>Bearer がある？"}
  H -->|"ない"| U401["401"]
  H --> T{"sessions に token があり<br>期限内？"}
  T -->|"いいえ"| U401
  T -->|"はい"| U["user が決まる"]
  U --> Q{"その予約の user_id が<br>自分？"}
  Q -->|"ちがう・ない"| N404["404"]
  Q -->|"自分"| OK["処理する"]
```

| ステータス | いつ |
|---|---|
| 401 Unauthorized | ログインしていない・トークンが正しくない・期限切れ |
| 404 Not Found | 予約がない。**ほかの人の予約**も、あることを知らせないため404にする |
| 409 Conflict | 登録済みのメールアドレス・満席 |
| 422 Unprocessable Content | 入力の形が正しくない（FastAPIが自動で返す） |

トークンは`secrets.token_urlsafe(32)`で作ります。推測できない乱数です。

### 自分のデータだけ：SQLに必ずuser_idを入れる

```sql
SELECT * FROM reservations WHERE user_id = ?;               -- 一覧
DELETE FROM reservations WHERE id = ? AND user_id = ?;      -- 取り消し
```

idだけで探すと、番号を変えるだけで、ほかの人の予約にたどり着けます（11章の「アクセス制御の不備」）。

### 席の数は、数えてから入れるまでを守る

満席の確かめは「この時刻の人数を合計する → 20席を超えなければ入れる」です。2人が同時に予約すると、両方が「まだ空いている」と数えてしまうことがあります。SQLiteでは`BEGIN IMMEDIATE`で書き込みの鍵を先に取り、数えてから入れるまでの間、ほかの書き込みを待たせます。

!!! info "現場では"

    - ログインの失敗が続くときは、回数を制限します（同じメールアドレス・同じIPから）
    - 本番では、トークンを通すのはHTTPSだけにします。ログに、トークンやパスワードを出しません
    - 自分で認証を作るのは、学ぶためには良い練習です。本番では、実績のあるライブラリや、認証のサービスを使うことも多いです

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>認証（Authentication） | 呼んだのが誰かを確かめること |
| <span class="term-star">★</span>認可（Authorization） | その人が、その操作をしてよいかを確かめること |
| <span class="term-star">★</span>ソルト（Salt） | ハッシュの前に足す、人ごとにちがう乱数 |
| ☆Bearerトークン（Bearer token） | 持っている人を、その本人として扱うトークン |

!!! question "考えてみよう　`I01-CAP-002-Q1`"

    ログインで、メールアドレスが登録されていないときは「登録されていません」、パスワードがちがうときは「パスワードがちがいます」と、分けて返す案が出ました。

    - お客さまには親切ですが、どんな危険がありますか。
    - 登録（`/signup`）の「登録済みです」（409）にも、同じ危険はありますか。どう考えますか。

## 自分で書いてみよう　`I01-CAP-002-H1`

登録・ログイン・予約のAPIを`main.py`に作ります。

```mermaid
flowchart LR
  subgraph main.py
    DB["get_db<br>CAFE_DB を開く<br>なければ schema.sql"]
    PW["hash_password<br>verify_password"]
    CU["current_user<br>token → user"]
    EP["6つのAPI"]
  end
  EP --> DB
  EP --> PW
  EP --> CU
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`main.py`に、カフェの予約のAPIを、FastAPIで作ります。

- `get_db`：リクエストのたびにデータベースを開いて渡し、答えを返したら閉じる
- `hash_password`・`verify_password`：パスワードをscryptでハッシュにする／確かめる
- 入力の形（Pydanticのモデル）：メールアドレス・パスワードの長さ・予約の時刻や人数が正しいかを確かめる
- `current_user`：`Authorization`の見出しのトークンから、ログインしている人を探す
- `POST /signup`・`POST /login`・`GET /me`：登録する／ログインする／自分の情報を返す
- `GET /reservations`・`POST /reservations`・`DELETE /reservations/{id}`：予約の一覧を返す／予約する／取り消す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | FastAPIの依存（`Depends`） | `get_db`と`current_user`を、エンドポイントの引数に渡す |
| 2 | 入力の形を、自分の決まりで確かめる | 予約のモデルで、`time`が営業時間の中かを確かめる |
| 3 | 列の名前で読める行・入れた行の番号 | `get_db`で列の名前で読めるようにし、`POST /signup`などで入れた行の`id`を返す |
| 4 | 今の時刻（UTC）と期限 | `POST /login`で24時間の期限を作り、`current_user`で期限内かを確かめる。`hash_password`の設定 |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

これまでのレッスンで試した書き方（Pydantic・scrypt・トークン・`with db:`など）に加えて、新しく3つを試します。

#### 1. FastAPIの依存（`Depends`）

**目的：** どのエンドポイントも、データベースの接続と、ログインしている人を使います。毎回それぞれの関数に同じ処理を書かずに、FastAPIに「この引数には、この関数の結果を渡して」と頼む書き方を試します。

エンドポイントの引数の型ヒントを`Annotated[型, Depends(関数)]`にします。すると、FastAPIは、リクエストのたびにその関数を呼び、結果を引数に渡します。`Annotated[型, 印]`は、型ヒントに「印」を付け足す書き方です（`from typing import Annotated`）。関数が`yield`を使っていれば、`yield`の値を渡し、答えを返したあとで`finally`を実行します（12章01の`@contextmanager`と同じ形）。`Annotated[str | None, Header()]`は、「リクエストの見出し（この例では`Authorization`）の値を渡す」という印です。

`TestClient(app)`は、サーバーを起動せずに、アプリにリクエストを送れる道具です（17章03のテストでも使います）。

```pycon
>>> from typing import Annotated
>>> from fastapi import Depends, FastAPI, Header
>>> from fastapi.testclient import TestClient
>>> app = FastAPI()
>>> def get_db():
...     print("開く")
...     try:
...         yield "db-connection"
...     finally:
...         print("閉じる")
...
>>> DB = Annotated[str, Depends(get_db)]
>>> @app.get("/hello")
... def hello(db: DB, authorization: Annotated[str | None, Header()] = None):
...     print("答えを作る")
...     return {"db": db, "auth": authorization}
...
>>> client = TestClient(app)
>>> client.get("/hello", headers={"Authorization": "Bearer abc"}).json()
開く
答えを作る
閉じる
{'db': 'db-connection', 'auth': 'Bearer abc'}
```

「開く → 答えを作る → 閉じる」の順に動いています。

| 行 | すること |
|---|---|
| `def get_db(): … yield … finally: …` | 開いて渡し、答えを返したら閉じる関数（設計の`get_db`と同じ形） |
| `DB = Annotated[str, Depends(get_db)]` | 「この引数には`get_db`の結果を渡す」という型ヒントに、名前を付ける |
| `def hello(db: DB, authorization: …)` | FastAPIが、`db`に`get_db`の結果、`authorization`に見出しの値を入れて呼ぶ |
| `TestClient(app)` | サーバーを起動せずに、リクエストを送る |

「開く → 答えを作る → 閉じる」の順に動いています。
`DB = Annotated[…]`のように名前を付けておくと、何度も同じ長い型ヒントを書かずに済みます。

#### 2. 入力の形を、自分の決まりで確かめる

**目的：** 予約の時刻は、`18:30`のような形であるうえに、`10:00`〜`19:30`の中でなければいけません。形は正規表現を使い、営業時間は自分の書いた決まりを使って確かめます。合わなければ、FastAPIが自動で422を返します。

Pydanticの`Field(pattern=正規表現)`は、文字がその形かを確かめます。もっと細かい決まりは、`@field_validator("欄の名前")`と`@classmethod`を付けたメソッドで書きます。`ValueError`を起こすと、入力の誤りになります。値を返すと、それが欄の値になります。

```python title="一般形"
class モデル名(BaseModel):
    欄の名前: 型 = Field(pattern=r"正規表現")   # 文字がその形かを確かめる

    @field_validator("欄の名前")
    @classmethod
    def メソッド名(cls, value: 型) -> 型:
        if 合わない条件:
            raise ValueError("説明の文")         # 入力の誤りにする
        return value                             # 返した値が、欄の値になる
```

誤りのくわしい中身は、`エラー.errors()`で、誤りごとの辞書のリストとして取り出せます（`"msg"`がメッセージです）。

```pycon
>>> from pydantic import BaseModel, Field, ValidationError, field_validator
>>> class Slot(BaseModel):
...     time: str = Field(pattern=r"^\d{2}:(00|30)$")
...     @field_validator("time")
...     @classmethod
...     def within_hours(cls, value: str) -> str:
...         if not "10:00" <= value <= "19:30":
...             raise ValueError("予約できる時刻は 10:00〜19:30 です")
...         return value
...
>>> Slot(time="18:30")
Slot(time='18:30')
>>> for t in ["18:15", "20:00"]:
...     try:
...         Slot(time=t)
...     except ValidationError as e:
...         print(t, e.errors()[0]["msg"])
...
18:15 String should match pattern '^\d{2}:(00|30)$'
20:00 Value error, 予約できる時刻は 10:00〜19:30 です
```

`@classmethod`は、インスタンスではなくクラスから呼ばれるメソッドの印で、最初の引数は`self`ではなく`cls`（クラス）になります。

#### 3. 列の名前で読める行・入れた行の番号

**目的：** `row[1]`のような番号ではなく、`row["email"]`と列の名前で読めると、まちがえにくくなります。登録や予約では、データベースが振った`id`を答えに入れて返します。

`接続.row_factory = sqlite3.Row`にすると、`fetchone()`の行を、`row["列名"]`で読めます。`INSERT`のあとのカーソルの`lastrowid`には、入れた行の番号が入ります。

```pycon
>>> import sqlite3
>>> db = sqlite3.connect(":memory:")
>>> db.row_factory = sqlite3.Row
>>> db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT)")
<sqlite3.Cursor object at 0x1079e8bc0>
>>> cur = db.execute("INSERT INTO users (email) VALUES (?)", ("a@example.com",))
>>> cur.lastrowid
1
>>> row = db.execute("SELECT * FROM users").fetchone()
>>> row["email"]
'a@example.com'
>>> dict(row)
{'id': 1, 'email': 'a@example.com'}
```

#### 4. 今の時刻（UTC）と期限

**目的：** `POST /login`は、今から24時間後を期限にしてトークンを保存します。`current_user`は、期限が今より後のトークンだけを受け付けます。

`datetime.now(timezone.utc)`は、今のUTCの日時です。`isoformat()`の文字どうしは、そのまま比べても時刻の順になるので、SQLの`expires_at > ?`で期限を確かめられます。

```pycon
>>> from datetime import datetime, timedelta, timezone
>>> now = datetime.now(timezone.utc)
>>> expires = now + timedelta(hours=24)
>>> expires.isoformat() > now.isoformat()
True
>>> SCRYPT = {"n": 2**14, "r": 8, "p": 1}
>>> import hashlib
>>> len(hashlib.scrypt(b"pw", salt=b"0123456789abcdef", **SCRYPT).hex())
128
```

最後の2行は、決まった値の辞書`SCRYPT`を`**`で広げて渡しています（ここでは、試すために`n`を小さくしています）。

| 行 | すること |
|---|---|
| `datetime.now(timezone.utc)` | 今のUTCの日時 |
| `now + timedelta(hours=24)` | 24時間後。`POST /login`の期限 |
| `expires.isoformat() > now.isoformat()` | 文字のまま比べても時刻の順になる。`current_user`は、SQLの`expires_at > ?`で比べる |
| `hashlib.scrypt(b"pw", salt=…, **SCRYPT)` | 決まった設定の辞書を広げて渡す（`hash_password`） |

最後の2行は、決まった値の辞書`SCRYPT`を`**`で広げて渡しています（ここでは、試すために`n`を小さくしています）。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `17-cap/app/main.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/17-cap/app
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
touch main.py
```

<!-- design:17-cap/app/main.py -->
**`17-cap/app/main.py`の設計**

1. **データベース**：関数`get_db()`をFastAPIの依存（`Depends`）にします。
    - 環境変数`CAFE_DB`（なければ`cafe.db`）のファイルを`sqlite3.connect`で開き、`row_factory = sqlite3.Row`にする
    - `PRAGMA foreign_keys = ON`を実行する
    - `users`のテーブルがなければ、`db/schema.sql`を`executescript`で実行する
    - `yield`で渡し、最後に閉じる
2. **パスワード**：`hash_password(password)`は、16バイトのソルトを作ります。`hashlib.scrypt`（`n=2**17, r=8, p=1, maxmem=2**28`）で計算し、`scrypt$ソルト$ハッシュ`の文字列を返します。`verify_password(password, stored)`は、同じソルトで計算して`hmac.compare_digest`で比べます。
3. **入力の形**（Pydantic）：
    - 登録・ログイン：`email`（`@`を含む形）、`password`（8〜128文字）
    - 予約：`date`（`datetime.date`）、`time`（`HH:00`か`HH:30`の形で、`10:00`〜`19:30`）、`people`（1〜8）
4. **ログインしている人**：`current_user`は、`Authorization`の見出しが`Bearer トークン`の形か確かめます。`sessions`と`users`をつないで、期限内（`expires_at`がいまより後）の人を返します。なければ401です。
5. **API**（api.mdのとおり）：
    - `POST /signup`：201で`{"id", "email"}`。登録済みは409
    - `POST /login`：パスワードが合えば、`secrets.token_urlsafe(32)`でトークンを作る。24時間の期限で`sessions`に入れ、`{"token", "token_type": "bearer"}`を返す。合わなければ401
    - `GET /me`：`{"id", "email"}`
    - `GET /reservations`：自分の予約を、日付・時刻の順に
    - `POST /reservations`：`BEGIN IMMEDIATE`の後、その日・時刻の人数の合計に足して20席を超えるなら409。超えなければ入れて、201で予約を返す
    - `DELETE /reservations/{id}`：自分の予約なら消して204。消せなければ404
<!-- /design -->

できたら、サーバーを起動して、別のターミナルから呼んでみます。

```bash
uvicorn main:app --reload
```

```bash
curl -s -X POST localhost:8000/signup -H 'Content-Type: application/json' \
  -d '{"email": "mori@example.com", "password": "komorebi-2027"}'
curl -s -X POST localhost:8000/login -H 'Content-Type: application/json' \
  -d '{"email": "mori@example.com", "password": "komorebi-2027"}'
```

```text
{"id":1,"email":"mori@example.com"}
{"token":"aYA7TYb7w0ZOKDrxQg9xY-pCVsPQe6FrKM549hNmUS8","token_type":"bearer"}
```

受け取ったトークンを`TOKEN`に入れて、予約を作り、一覧を見ます。

```bash
TOKEN=（受け取ったトークン）
curl -s -X POST localhost:8000/reservations -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"date": "2027-01-15", "time": "12:00", "people": 4}'
curl -s localhost:8000/reservations -H "Authorization: Bearer $TOKEN"
curl -s localhost:8000/reservations
```

```text
{"id":1,"date":"2027-01-15","time":"12:00","people":4}
[{"id":1,"date":"2027-01-15","time":"12:00","people":4}]
{"detail":"ログインしてください"}
```

データベースには、パスワードではなくハッシュが入っています。

```bash
python -c "import sqlite3; print(sqlite3.connect('cafe.db').execute('SELECT email, substr(password_hash, 1, 30) FROM users').fetchall())"
```

```text
[('mori@example.com', 'scrypt$783a6d6bd4495dc5deef565')]
```

ソルトは毎回ちがう乱数なので、ハッシュの中身は人によってちがいます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CAP-002-H1
```

```text
✅ 1 登録してログインできる
✅ 2 ログインしないと使えない
✅ 3 自分の予約だけが見える
✅ 4 決まりを守る
✅ 5 ほかの人の予約は取り消せない

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックは、毎回新しいデータベースのファイルを`CAFE_DB`で渡して、2人のお客さまで試します。

!!! question "考えてみよう　`I01-CAP-002-Q2`"

    お客さまから「スマホをなくした。ログインしたままなので、ほかの人に予約を消されないか心配」と連絡がありました。

    - 今のAPIでは、なくしたスマホのトークンは、いつまで使えますか。
    - お客さまが自分で止められるようにするには、どんなAPIを足しますか。テーブルはどう使いますか。

## Claudeと答え合わせしよう

```text
I01-CAP-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - パスワードは、遅いハッシュ（scrypt）とソルトで保存する。そのまま・速いハッシュは使わない
    - トークンで誰かを確かめ（認証）、SQLに必ず`user_id`を入れて自分のデータだけを扱う（認可）
    - ほかの人の予約は404にして、あることも知らせない
    - 足し合わせる決まり（席の数）は、数えてから入れるまでを、トランザクションで守る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ValueError: memory limit exceeded` | `hashlib.scrypt`に`maxmem=2**28`を渡したか |
| いつも401になる | 見出しが`Authorization: Bearer トークン`の形か。`expires_at`をいまの時刻と同じ形（ISO 8601・UTC）で保存・比較しているか |
| `no such table: users` | `schema.sql`を実行したか。`CAFE_DB`のファイルの場所 |
| ほかの人の予約が見える・消せる | SQLの`WHERE`に`user_id = ?`を入れたか |

!!! next "次のレベル"

    上級では、OAuth 2.0とOpenID Connect（ほかのサービスでのログイン）、パスキー、トークンの取り消しと更新（リフレッシュトークン）、ログインの回数制限を学びます。
