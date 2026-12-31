---
id: I01-WEB-001
title: Cookieとセッション
level: 中級
area: Web
required: true
time_min: 105
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "MDN：HTTP Cookie の使用"
    url: "https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Cookies"
  - title: "MDN：Set-Cookie"
    url: "https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Set-Cookie"
  - title: "OWASP：Session Management Cheat Sheet"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html"
  - title: "Python documentation：secrets"
    url: "https://docs.python.org/3/library/secrets.html"
---

# Cookieとセッション

## このページでできるようになること

- 案件の構成を図に描き、AIのレビューを手がかりに直せる
- HTTPが「前のリクエストを覚えていない」ことと、Cookieでそれを補う仕組みを説明できる
- Cookieに大事な値を直接入れてはいけない理由と、セッションIDを使う理由を説明できる
- セッションの仕組み（作る・取り出す・期限・消す）を自分で書ける
- `HttpOnly`・`Secure`・`SameSite`の役割を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/01-session/demo_server.py` | 最初からある（Cookieのやり取りを見るサーバー） |
| `06-web/01-session/session.py` | 自分で作る（`I01-WEB-001-H1`） |
| `06-web/01-session/architecture.drawio` | 自分で描く（`I01-WEB-001-D1`） |

## 案件の場面

!!! case "Issue #40　店長の管理画面で、毎回ログインさせられる"

    **森店長より：**
    売上の管理画面で、ページを移るたびにログインを求められます。一度ログインしたら、しばらくはそのままにしてほしいです。
    でも、お店のパソコンはアルバイトの子も使うので、ずっとログインしたままなのは困ります。

    **北村さん：** HTTPは、前のリクエストのことを覚えていないからね。Cookieとセッションで「さっきの人」だと分かるようにしよう。

!!! info "初級の復習"

    HTTPのリクエストとレスポンス、ヘッダーは、初級の「[HTTPとHTTPS](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/04-http/)」で学びました。

## まず想像で構成図を描こう　`I01-WEB-001-D1`

仕組みを学ぶ前に、この案件の構成を、頭の中にあるイメージで図にしてみます。まちがえてかまいません。描いた図はClaudeにレビューしてもらって直し、**この章で作るアーキテクチャ**として、章の最後まで使います。

**作るファイル：** `06-web/01-session/architecture.drawio`

!!! tip "draw.ioの使い方"

    使い方は、03章の「[まず想像で構成図を描こう](../03-net/01-subnet.md)」にまとめてあります。図形には役割の分かる名前を付け、矢印の両端を図形につなぎます。AIに見えている形は、`python diagram.py 06-web/01-session/architecture.drawio`で確かめられます。

### 描くもの

こもれび珈琲の予約システムの、Webの部分を図にします。お客さまはスマホの予約画面から予約し、森店長は管理画面にログインして売上を見ます。

描き方は2つから選べます。何も見ずに描きたい人は、1つめのタブだけを読もう。

=== "流れから描く"

    次の流れが、図から読み取れるようにします。

    - お客さまの予約画面から、予約APIを通って、予約が保存されるまで
    - 店長が管理画面にログインし、ページを移ってもログインが続く仕組み
    - 入力がまちがっているときに、どこで止めるか

=== "文章を図に直す"

    次の文章を、図に直そう。太字が図形、「〜に」「〜から」が矢印です。

    1. **お客さまのブラウザ**は、**予約の画面**（index.html・app.js）を開く
    2. 画面のJavaScriptは、fetchで**予約API**（FastAPI）に、JSONで予約を送る。APIは、Pydanticで入力を確かめ、まちがいなら422を返す
    3. 予約APIは、予約を**予約のデータ**に保存する
    4. **森店長のブラウザ**から、**管理画面**にログインする。サーバーは**セッションの入れ物**に記録し、ブラウザにはCookieでセッションIDだけを渡す

### 確かめる

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-WEB-001-D1
```

チェックが見るのは、骨組み（だれが、何を通って、どこにつながるか）だけです。足りない部品や、もっと良い置き方は、Claudeに見てもらいます。

### Claudeにレビューしてもらう

```text
I01-WEB-001-D1
architecture.drawio をレビューしてください。「描くもの」の流れに合わないところや、足りない部品を教えてください。答えは言わずに、ヒントからお願いします。
```

言われたことは、すぐに直さないで、どの流れに関係するかを確かめてから直そう。

!!! mydiagram "これが、この章で作るアーキテクチャ"

    レビューで直した図を、この章のあいだ使います。このあとのレッスンでは、最初にこの図を開き、「今回作るのは図のどこか」を確かめてから進めます。

    このレッスンを読み終えたら、もう一度図を見直そう。分かったことを書きこんだり、まちがいに気づいたところを直したりしてかまいません。

## まずイメージをつかもう

!!! analogy "例えると"

    コートを預かる**クローク**です。
    お客さまがコートを預けると、店は**番号札**を渡します。コートそのもの（大事な情報）は店の奥にしまい、お客さまは番号札だけを持ち歩きます。帰るときに番号札を見せれば、店は「この人のコートはこれ」と分かります。

    - 番号札 ＝ **セッションID**（Cookieに入れて、ブラウザが持ち歩く）
    - 店の奥のコート掛け ＝ **セッションの入れ物**（サーバーが持つ）

    **例えが合わないところ：** クロークの番号札は「15番」のような連番ですが、セッションIDは**推測できない長い文字列**にします。連番だと、他人の番号を当てて、その人になりすませてしまうからです。

```mermaid
sequenceDiagram
  participant B as ブラウザ
  participant S as サーバー
  B->>S: POST /login（名前とパスワード）
  S->>S: セッションを作る<br>abc123 → 店長
  S-->>B: Set-Cookie: session_id=abc123
  B->>S: GET /sales<br>Cookie: session_id=abc123
  S->>S: abc123 はだれ？ → 店長
  S-->>B: 売上のページ
```

## 仕組みを知ろう

### Cookie

**Cookie**は、サーバーがブラウザに預ける小さなデータです。

1. サーバーは、レスポンスの`Set-Cookie`ヘッダーで、ブラウザに値を預ける
2. ブラウザは、次から同じサイトへのリクエストに、`Cookie`ヘッダーでその値を付けて送る

HTTPは、リクエストごとに独立していて、前のリクエストを覚えていません（**ステートレス**）。Cookieを使うと、「さっきと同じブラウザだ」と分かるようになります。

### Cookieに大事な値を入れない

Cookieは、ブラウザの中にあるので、使う人が**自由に書きかえられます**。`role=admin`や`visits=1`のような値をそのまま信じると、書きかえるだけで管理者になれてしまいます。

だから、Cookieには推測できない**セッションID**だけを入れ、だれがログインしているかなどの大事な情報は、**サーバーの中**に置きます。

```mermaid
flowchart TD
  subgraph BAD["危ない：Cookieに大事な値"]
    B1["Cookie: user=店長"] --> B2["書きかえて<br>user=オーナー"] --> B3["サーバーが信じてしまう"]
  end
  subgraph GOOD["安全：Cookieにはセッションだけ"]
    G1["Cookie: session_id=長い乱数"] --> G2["サーバーの入れ物で<br>だれかを調べる"]
    G2 --> G3["知らないIDなら<br>ログインしていない扱い"]
  end
```

### Cookieの属性

`Set-Cookie`には、値のあとに**属性**を付けて、Cookieの扱い方を決めます。

| 属性 | 意味 | 防げること |
|---|---|---|
| `HttpOnly` | JavaScriptから読めなくする | 悪いスクリプトに、セッションIDを盗まれる（ページに悪いスクリプトを埋め込む攻撃。11章のXSS） |
| `Secure` | HTTPSのときだけ送る | 通信の途中で、セッションIDをのぞかれる |
| `SameSite=Lax` | ほかのサイトから送られるリクエストには、原則付けない | ほかのサイトから勝手に操作される（CSRF） |
| `Max-Age` / `Expires` | Cookieの期限 | 付けなければ、ブラウザを閉じると消える |
| `Path=/` | どのパスに送るか | — |

### セッションの期限

ログインしたままの時間が長いほど、パソコンを離れたすきに使われる危険が増えます。そこで「最後に使ってから30分たったらログアウト」のような**期限**を、サーバー側で決めます。使うたびに時刻を更新すれば、作業中の人は追い出されません。

!!! info "現場では"

    現場では、セッションの仕組みを一から作ることは少なく、フレームワークの機能を使います。それでも、「セッションIDは推測できない乱数にする」「Cookieには`HttpOnly`と`Secure`を付ける」「ログアウトでサーバー側のセッションも消す」は、どのフレームワークを使っても、自分で確かめるべき点です。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Cookie | サーバーがブラウザに預け、ブラウザが次のリクエストで送り返す小さなデータ |
| <span class="term-star">★</span>セッション（Session） | サーバーが、ログインなどの状態を、複数のリクエストにまたがって覚えておく仕組み |
| <span class="term-star">★</span>ステートレス（Stateless） | 前のリクエストの状態を覚えていないこと。HTTPの性質 |
| <span class="term-star">★</span>セッションID | セッションを見分けるための、推測できない文字列 |
| ☆HttpOnly / Secure / SameSite | Cookieの属性。JavaScriptから読めない／HTTPSだけ／ほかのサイトから送らない |

!!! question "考えてみよう　`I01-WEB-001-Q1`"

    `demo_server.py`を開いて読んでください（まだ実行しません）。このサーバーは、来店の回数を`visits`というCookieに入れています。

    - 1回目と2回目のリクエストで、サーバーとブラウザのあいだを、どんなヘッダーが行き来すると思いますか。
    - 「10回来店したら、コーヒー1杯無料」という特典を、この仕組みのまま作ったら、何が起きると思いますか。

## 動かしてみよう

`demo_server.py`を起動します。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/06-web/01-session
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python demo_server.py
```

別のターミナルを開き、`curl -i`でヘッダーも表示して、リクエストを送ります。

```bash
curl -i http://localhost:8001/
```

```text
HTTP/1.0 200 OK
Server: BaseHTTP/0.6 Python/3.14.6
Date: Tue, 22 Dec 2026 04:21:48 GMT
Content-Type: text/plain; charset=utf-8
Set-Cookie: visits=1; Path=/; HttpOnly

1回目の来店です
```

`Set-Cookie`で、`visits=1`を預けられました。ブラウザのかわりに、`Cookie`ヘッダーを自分で付けて送ります。

```bash
curl -i -H "Cookie: visits=1" http://localhost:8001/
curl -i -H "Cookie: visits=99" http://localhost:8001/
```

1つ目は「2回目の来店です」になります。2つ目は、1回も来ていないのに「100回目の来店です」になります。Cookieの値は、送る側が自由に変えられるのです。確かめたら、サーバーのターミナルで`Ctrl+C`を押して止めます。

## 自分で書いてみよう　`I01-WEB-001-H1`

Issue #40のために、セッションの仕組みを作ります。

```mermaid
flowchart TD
  G["get(session_id, now)"] --> Q1{"入れ物にある？"}
  Q1 -->|"ない"| N1["None"]
  Q1 -->|"ある"| Q2{"最後に使ってから<br>30分を過ぎた？"}
  Q2 -->|"過ぎた"| D["入れ物から消して<br>None"]
  Q2 -->|"まだ"| U["最後に使った時刻を<br>now に更新"]
  U --> R["ユーザー名を返す"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`session.py`に、ログインの状態を覚えておく「セッション」の仕組みを書きます。

- `create`・`get`・`destroy`：セッションを作って推測できないIDを返す／IDからユーザーを探す（30分使わなければ期限切れ）／消す
- `parse_cookie`：`Cookie`ヘッダーの`"a=1; session_id=abc"`を辞書にする
- `set_cookie_header`：ログインしたときに返す`Set-Cookie`の値を作る

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 推測できない文字列を作る | `create`で、セッションIDを作る |
| 2 | 時刻の差と比べる | `get`で、最後に使ってから`IDLE_LIMIT`（30分）を過ぎたかを調べる |
| 3 | 最初の`=`だけで分ける・ないキーを消す | `parse_cookie`で`名前=値`に分ける。`destroy`で、ないIDでもエラーにしない |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 推測できない文字列を作る

**目的：** セッションIDを知られると、他人になりすませます。`create`は、毎回ちがう、推測できない文字列をIDにします。

`secrets.token_urlsafe(バイト数)`は、毎回ちがう、推測できない文字列を作ります。URLやCookieにそのまま入れられる文字だけでできています。

```pycon
>>> import secrets
>>> len(secrets.token_urlsafe(32)) > 40
True
>>> secrets.token_urlsafe(32) == secrets.token_urlsafe(32)
False
```

毎回ちがう値なので、ここでは長さと、2回作ったものが同じでないことだけを確かめています。

#### 2. 時刻の差と比べる

**目的：** `get`は、そのセッションを最後に使った時刻と`now`の差が、`IDLE_LIMIT`（30分）を過ぎていれば期限切れとして`None`を返します。

`datetime`どうしを引くと、`timedelta`（時間の長さ）になります。`timedelta`どうしは`>`で比べられます。

```pycon
>>> from datetime import datetime, timedelta
>>> last = datetime(2027, 1, 18, 10, 0)
>>> now = datetime(2027, 1, 18, 10, 31)
>>> now - last
datetime.timedelta(seconds=1860)
>>> now - last > timedelta(minutes=30)
True
```

| 行 | すること |
|---|---|
| `now - last` | 日時どうしを引くと、時間の長さ（1860秒＝31分）になる |
| `now - last > timedelta(minutes=30)` | 30分より長いので`True`。`get`では、これで期限切れと判断する |

#### 3. 最初の`=`だけで分ける・ないキーを消す

**目的：** `parse_cookie`は、`"a=1; session_id=abc"`を`;`で分け、それぞれを`名前=値`に分けます。値の中に`=`が入っていることもあるので、最初の`=`だけで分けます。`destroy`は、ないIDを渡されてもエラーにしません。

`split("=", 1)`は、最初の`=`で1回だけ分けます。`pop(キー, None)`は、キーがなくてもエラーになりません。

```pycon
>>> "session_id=ab=c".split("=", 1)
['session_id', 'ab=c']
>>> " a=1".strip()
'a=1'
>>> d = {"x": 1}
>>> d.pop("y", None)
>>> d.pop("x", None)
1
>>> d
{}
```

| 行 | すること |
|---|---|
| `"session_id=ab=c".split("=", 1)` | 最初の`=`で1回だけ分ける。値の`ab=c`が切れない（`parse_cookie`） |
| `" a=1".strip()` | `;`で分けたあとに残る、前の空白を取る |
| `d.pop("y", None)` | ないキーでもエラーにならない（`destroy`） |
| `d.pop("x", None)` | あるキーなら消して、値を返す |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `06-web/01-session/session.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 06-web/01-session/session.py
```

<!-- design:06-web/01-session/session.py -->
**`06-web/01-session/session.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""ログインしたままにするための、セッションの仕組み。"""`
2. 使うモジュールと、決まった値を書きます。

    ```python
    import secrets
    from datetime import datetime, timedelta

    IDLE_LIMIT = timedelta(minutes=30)  # 30分なにもしなければ、ログアウトする
    COOKIE_NAME = "session_id"
    ```

3. クラス`SessionStore`を作ります。`__init__`で、セッションID → `(ユーザー名, 最後に使った時刻)`の辞書を用意します。次のメソッドを、**中身を自分で考えて**書きます。

    | メソッド | すること |
    |---|---|
    | `create(self, user, now)` | 新しいセッションを作り、推測できないセッションIDを返す |
    | `get(self, session_id, now)` | セッションIDのユーザー名を返す。ない・期限切れ（最後に使ってから`IDLE_LIMIT`を過ぎた）なら`None`。使えたら、最後に使った時刻を`now`にする |
    | `destroy(self, session_id)` | セッションを消す（ログアウト）。ないIDでもエラーにしない |

4. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `parse_cookie(header)` | `Cookie`ヘッダー（`"a=1; session_id=abc"`）を、辞書`{"a": "1", "session_id": "abc"}`にして返す。空なら`{}` |
    | `set_cookie_header(session_id)` | ログインしたときに返す`Set-Cookie`の値を返す。`session_id=…`のあとに`HttpOnly`・`Secure`・`SameSite=Lax`・`Path=/`を付ける |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="06-web/01-session/session.py（ファイル全体の形）"
"""ログインしたままにするための、セッションの仕組み。"""

import secrets
from datetime import datetime, timedelta

IDLE_LIMIT = timedelta(minutes=30)  # 30分なにもしなければ、ログアウトする
COOKIE_NAME = "session_id"


class SessionStore:
    """サーバーの中に、セッションID → (ユーザー名, 最後に使った時刻) を覚えておく入れ物。"""

    def __init__(self):
        ...  # 自分で書く

    def create(self, user, now):
        """新しいセッションを作り、推測できないセッションIDを返す。"""
        ...  # 自分で書く

    def get(self, session_id, now):
        """セッションIDのユーザー名を返す。ない・期限切れなら None。使ったら、最後に使った時刻を now にする。"""
        ...  # 自分で書く

    def destroy(self, session_id):
        """セッションを消す（ログアウト）。ないIDでもエラーにしない。"""
        ...  # 自分で書く


def parse_cookie(header):
    """Cookie ヘッダー（"a=1; session_id=abc"）を、辞書 {"a": "1", "session_id": "abc"} にして返す。"""
    ...  # 自分で書く


def set_cookie_header(session_id):
    """ログインしたときに返す Set-Cookie ヘッダーの値を返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 推測できない文字列は`secrets.token_urlsafe(32)`で作る。`random`は使わない
- 今の時刻は、引数の`now`で受け取る（`I01-PROG-006`の依存の注入。テストで時刻を自由に決められる）
- Cookieの値の中に、`=`を含むこともある。`"a=b=c".split("=", 1)`のように、最初の`=`だけで分ける
- 辞書から消すとき、ないキーでもエラーにしないなら`dict.pop(キー, None)`
<!-- /design -->

```bash
python check.py I01-WEB-001-H1
```

```text
✅ 1 セッションを作って取り出せる
✅ 2 セッションIDは推測できない
✅ 3 30分なにもしないとログアウトする
✅ 4 Cookieを読み書きできる

合格：4/4。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-WEB-001-Q2`"

    店長のお店のパソコンで、店長がログアウトせずに席を離れ、アルバイトの人がそのまま使い始めたとします。

    - この演習のセッションの仕組みで、守れること・守れないことは何ですか。
    - ログアウトのボタンを押したとき、Cookieを消すだけで、サーバーのセッションを消さないと、何が困りますか。

## Claudeと答え合わせしよう

```text
I01-WEB-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - HTTPは前のリクエストを覚えていない。Cookieで、ブラウザに値を預けて送り返してもらう
    - Cookieは書きかえられる。大事な情報はサーバーに置き、Cookieには推測できないセッションIDだけを入れる
    - セッションには期限を付け、ログアウトではサーバー側のセッションも消す
    - Cookieには`HttpOnly`・`Secure`・`SameSite`を付ける

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `curl: (7) Failed to connect` | `demo_server.py`を起動したままにしているか。別のターミナルで`curl`しているか |
| `OSError: [Errno 48] Address already in use` | 前に起動したサーバーが残っている。そのターミナルで`Ctrl+C` |
| 「30分なにもしないとログアウトする」が不合格 | `get`で使えたとき、最後に使った時刻を`now`に更新しているか |
| 「Cookieを読み書きできる」が不合格 | `split("=", 1)`で、最初の`=`だけで分けているか |

!!! next "次のレベル"

    上級では、トークン（JWTなど）を使う認証との比べ方や、複数のサーバーでセッションを共有する方法（Redisなど）を学びます。
