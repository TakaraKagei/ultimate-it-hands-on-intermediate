---
id: I01-NET-004
title: HTTPの詳細とTLS
level: 中級
area: ネットワーク
required: true
time_min: 100
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  openssl: "OpenSSL 3系以降、またはmacOSのLibreSSL 3.3"
sources:
  - title: "RFC 9110：HTTP Semantics"
    url: "https://www.rfc-editor.org/rfc/rfc9110"
  - title: "RFC 8446：The Transport Layer Security (TLS) Protocol Version 1.3"
    url: "https://www.rfc-editor.org/rfc/rfc8446"
  - title: "RFC 6797：HTTP Strict Transport Security (HSTS)"
    url: "https://www.rfc-editor.org/rfc/rfc6797"
  - title: "MDN：Strict-Transport-Security"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security"
  - title: "Python documentation：ssl"
    url: "https://docs.python.org/3/library/ssl.html"
  - title: "Let's Encrypt：How It Works"
    url: "https://letsencrypt.org/how-it-works/"
---

# HTTPの詳細とTLS

## このページでできるようになること

- HTTPのリクエストとレスポンスを、メソッド・状態コード・ヘッダーまで自分で組み立て・読み解ける
- TLSの証明書が、何を・誰が・どうやって保証しているのかを説明できる
- 証明書のエラー（名前の違い・自己署名・期限）と、HTTPSの設定の抜けを見つけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/04-https/make_certs.sh` | 最初からある（練習用の認証局と証明書を作る） |
| `03-net/04-https/https_server.py` | 最初からある（予約APIの、HTTPSのサーバー） |
| `03-net/04-https/tls_check.py` | 自分で作る（`I01-NET-004-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    03章の最初に描いた自分の構成図（`03-net/01-subnet/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の予約サイトのHTTPS（証明書と、HTTPからの案内）です
    - 図の予約サイトへの道に、HTTP（80番）で来たときの流れも描き足そう

## 案件の場面

!!! case "Issue #39　「予約のページを、HTTPSにしてほしい」"

    **森店長より：**
    お客さまから「予約のページで、ブラウザに『保護されていない通信』と出る」と言われました。名前や電話番号を入れてもらうページなので、HTTPSにしてください。

    **北村さん：** HTTPSは、HTTPのやりとりをTLSで暗号化して、相手が本物のサーバーかを証明書で確かめる仕組みなんだ。証明書を置くだけでなく、HTTPで来た人をHTTPSに案内する・ブラウザに「次からはHTTPSで来て」と伝える、までやって完成だよ。まず、練習用の証明書で、何が起きるかを確かめよう。

!!! info "初級の復習"

    HTTPとHTTPSの基本は、初級の「[HTTPとHTTPS](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/04-http/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    HTTPは、**はがき**です。書いた内容は、届けるまでに通った人に読めてしまいます。HTTPSは、はがきを**鍵のかかる箱**に入れて送ります。

    でも、箱を受け取る相手が本物の「こもれび珈琲」かどうかは、どう分かるでしょう。そこで、相手は**身分証明書**（サーバー証明書）を見せます。身分証明書には「この名前の持ち主は、この鍵を持っています」と書いてあり、信用できる**役所**（認証局）の印が押してあります。ブラウザは、役所の印を前から知っているので、本物だと確かめられます。

    **例えが合わないところ：** 本物の身分証明書は何年も使えますが、サーバー証明書の期限は、ふつう数か月と短く、自動で取り直します。また、自分で印を押しただけの証明書（自己署名）は、誰も信用してくれません。

```mermaid
flowchart LR
  CA["認証局<br>（ブラウザが前から信用している）"] -->|"印を押す（署名）"| CERT["サーバー証明書<br>名前：reserve.komorebi-coffee.example<br>期限：90日"]
  CERT --> S["予約のサーバー"]
  B["ブラウザ"] -->|"1. つなぐ"| S
  S -->|"2. 証明書を見せる"| B
  B -->|"3. 印と名前と期限を確かめる"| CA
```

## 仕組みを知ろう

### HTTPのメッセージ

HTTP/1.1のリクエストは、ただの文字です。1行目に「メソッド・パス・バージョン」、次にヘッダー、空の行、本文が続きます。

```text
POST /api/orders HTTP/1.1
Host: localhost
Content-Type: application/json
Content-Length: 29

{"item": "latte", "count": 2}
```

`https_server.py`に`curl`で送ると、こう返ってきました。

```text
HTTP/1.1 201 Created
Server: KomorebiAPI/1.0 Python/3.14.6
Date: Tue, 22 Dec 2026 07:20:42 GMT
Strict-Transport-Security: max-age=31536000
X-Content-Type-Options: nosniff
Location: /api/orders/A-1001
Cache-Control: no-store
Content-Type: application/json; charset=utf-8
Content-Length: 51

{"order_id": "A-1001", "item": "latte", "count": 2}
```

| メソッド | 意味 | 何回送っても同じ結果か |
|---|---|---|
| `GET` | 取り出す | 同じ |
| `HEAD` | `GET`のヘッダーだけ | 同じ |
| `POST` | 新しく作る・処理を頼む | 同じとは限らない（2回で2件できる） |
| `PUT` | 置き換える | 同じ |
| `DELETE` | 消す | 同じ |

| 状態コード | 意味 | このサーバーでの例 |
|---|---|---|
| `200 OK` | うまくいった | メニューの一覧 |
| `201 Created` | 作った（`Location`に場所） | 注文 |
| `301 Moved Permanently` | ずっと別の場所にある（`Location`に場所） | HTTPからHTTPSへの転送 |
| `400 Bad Request` | 頼み方がおかしい | 知らないメニュー |
| `404 Not Found` | ない | 知らないパス |
| `405 Method Not Allowed` | そのメソッドは使えない（`Allow`に使えるもの） | メニューへの`DELETE` |

| ヘッダー | 意味 |
|---|---|
| `Host` | どのサイトあてか（1つのサーバーで、たくさんのサイトを動かせる） |
| `Content-Type`・`Content-Length` | 本文の種類と長さ |
| `Cache-Control` | 覚えておいてよいか（`max-age=60`は60秒、`no-store`は覚えない） |
| `Location` | 作ったものの場所・転送先 |
| `Strict-Transport-Security` | 次からは、HTTPSだけで来てほしい（HSTS） |

### TLSと証明書

`make_certs.sh`で練習用の認証局を作り、それで署名した証明書を`https_server.py`に使いました。

```text
$ openssl s_client -connect localhost:8443 -servername localhost -CAfile certs/ca.crt
 0 s:CN=reserve.komorebi-coffee.example
   i:CN=Komorebi Practice CA
（途中は省略）
Verification: OK
Protocol: TLSv1.3
    Verify return code: 0 (ok)
```

`s:`は証明書の持ち主、`i:`は印を押した認証局です。練習用の認証局を信用するように教えなければ、`curl`は確かめられずに止まりました。

```text
$ curl https://localhost:8443/
curl: (60) SSL certificate problem: unable to get local issuer certificate
```

ブラウザやOSは、世界中で使われている認証局を、前から信用しています。本番では、その認証局（無料のLet's Encryptなど）から証明書をもらいます。

証明書を確かめるときは、3つを見ます。

```mermaid
flowchart TD
  C["サーバーの証明書"] --> A{"信用している認証局の<br>印がある？"}
  A -->|"ない"| E1["self-signed certificate<br>unable to get local issuer certificate"]
  A -->|"ある"| N{"つないだ名前が<br>証明書の名前（SAN）にある？"}
  N -->|"ない"| E2["Hostname mismatch"]
  N -->|"ある"| D{"期限の中？"}
  D -->|"過ぎている"| E3["certificate has expired"]
  D -->|"中"| OK["確かめられた"]
```

証明書の名前は、`subjectAltName`（SAN）に書きます。今のブラウザやPythonは、SANの名前で確かめます。

### HTTPからHTTPSへ

```text
$ curl -sS -L --cacert certs/ca.crt -o /dev/null -w '%{http_code} %{url_effective} redirects=%{num_redirects}\n' http://localhost:8080/api/menu
200 https://localhost:8443/api/menu redirects=1
```

HTTP（8080番）に来たリクエストは、`301`でHTTPS（8443番）に転送されました。ただし、最初のHTTPのリクエストは暗号化されていません。HSTSのヘッダーを受け取ったブラウザは、決めた期間（`max-age`）、最初からHTTPSで来るようになります。

!!! info "現場では"

    - 証明書は、期限が来る前に**自動で更新**するのがふつうです。更新が止まって期限が切れると、全員が「安全ではありません」の画面を見ることになります。期限を監視します
    - 秘密鍵は、サーバーだけに置き、Gitには入れません。このレッスンの`certs/`も、`.gitignore`で入らないようにしてあります
    - 古いTLS（1.0・1.1）は使わず、1.2以上にします。`https_server.py`も、1.2より古いものを受け付けません
    - `X-Content-Type-Options: nosniff`のような守りのヘッダーも、HTTPSと一緒に付けます（11章01）

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>TLS | 通信を暗号化し、相手を証明書で確かめる仕組み。HTTPSはHTTP＋TLS |
| <span class="term-star">★</span>サーバー証明書（Server certificate） | 「この名前の持ち主は、この鍵を持っている」と認証局が署名したもの |
| <span class="term-star">★</span>状態コード（Status code） | レスポンスの結果を表す3けたの数 |
| ☆認証局（CA） | 証明書に署名する、信用された組織 |
| ☆SAN（Subject Alternative Name） | 証明書が使える名前の一覧 |
| ☆HSTS | 次からはHTTPSだけで来るように、ブラウザに伝えるヘッダー |

!!! question "考えてみよう　`I01-NET-004-Q1`"

    山田さんが、テストで証明書のエラーが出たので、こう書きました。

    ```python
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ```

    - エラーは出なくなりますが、何を確かめなくなりましたか。
    - これが本番のコードに残っていると、どんな攻撃を受けるおそれがありますか。テストでは、どうするのがよいですか。

## 自分で書いてみよう　`I01-NET-004-H1`

HTTPのやりとりを自分で組み立て、HTTPSの設定を点検する道具を作ります。

```mermaid
flowchart TD
  F["fetch<br>HTTP/1.1 を組み立てて送り、答えを読む"] --> FI["findings<br>直すことを並べる"]
  I["inspect_tls<br>証明書を確かめる"] --> FI
  D["days_left<br>期限まで何日"] --> I
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`tls_check.py`に、HTTPSのサーバーを点検する関数を書きます。

- `fetch`：HTTP/1.1のリクエストを自分で組み立てて送り（TLSも使える）、答えをステータス・ヘッダー・本文に分ける
- `days_left`・`inspect_tls`：証明書を確かめ、期限まであと何日かや、証明書の名前を調べる
- `findings`：証明書・HSTS・HTTPからの転送を見て、直したほうがよいことを並べる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 答えを分ける | `fetch`で、答えをヘッダーと本文に分け、1行目からステータスを取り出す |
| 2 | `*`でまとめて受け取る | `fetch`で、1行目と残りのヘッダーの行を分ける |
| 3 | `or`で「なければこちら」 | `fetch`・`inspect_tls`で、`server_hostname`がなければ`host`を使う。`fetch`で本文が文字かを調べる |
| 4 | `is not None` | `findings`で、`https_resp`・`http_resp`があるときだけ点検する |
| 5 | 証明書の期限 | `days_left` |
| 6 | 証明書の中身から名前を取り出す | `inspect_tls`の`subject_cn` |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 答えを分ける

**目的：** HTTPの答えは、ヘッダーと本文の間に空の行（`\r\n\r\n`）があります。`fetch`は、そこで分けたあと、1行目の`HTTP/1.1 404 Not Found`から、ステータスの`404`と理由の`Not Found`を取り出します。理由の中には、空白が入ることもあります。

`partition`はバイトにも使えます。`split(" ", 2)`は、前から2回だけ分けるので、3つめに残りの全部（空白を含む）が入ります。

```pycon
>>> data = b"HTTP/1.1 201 Created\r\nContent-Length: 2\r\n\r\nok"
>>> head, _, rest = data.partition(b"\r\n\r\n")
>>> head
b'HTTP/1.1 201 Created\r\nContent-Length: 2'
>>> rest
b'ok'
>>> "HTTP/1.1 404 Not Found".split(" ", 2)
['HTTP/1.1', '404', 'Not Found']
```

| 行 | すること |
|---|---|
| `data.partition(b"\r\n\r\n")` | 空の行で、ヘッダーと本文に分ける。`_`は使わない区切りの部分 |
| `"HTTP/1.1 404 Not Found".split(" ", 2)` | 前から2回だけ分けるので、理由の`Not Found`が空白で切れない |

#### 2. `*`でまとめて受け取る

**目的：** ヘッダーの部分を行に分けると、1行目がステータスの行、残りがヘッダーの行です。`fetch`は、この2つを1行で分けて受け取ります。

`=`の左で名前の前に`*`を付けると、「残り全部」をリストで受け取れます。

```pycon
>>> status_line, *header_lines = ["HTTP/1.1 200 OK", "Host: a", "Server: b"]
>>> status_line
'HTTP/1.1 200 OK'
>>> header_lines
['Host: a', 'Server: b']
>>> first, *rest = ["only"]
>>> rest
[]
```

#### 3. `or`で「なければこちら」

**目的：** `fetch`と`inspect_tls`は、証明書の名前を確かめるとき、`server_hostname`を渡されていればそれを、なければ`host`を使います。`fetch`は、渡された本文`body`が文字ならバイトにしてから送るので、文字かどうかを調べます。

`A or B`は、`A`が空や`None`なら`B`を、そうでなければ`A`を返します。`isinstance(値, 型)`は、値がその型かを確かめます。

```pycon
>>> server_hostname = None
>>> server_hostname or "127.0.0.1"
'127.0.0.1'
>>> server_hostname = "shop.komorebi.test"
>>> server_hostname or "127.0.0.1"
'shop.komorebi.test'
>>> isinstance("{}", str)
True
>>> isinstance(b"{}", str)
False
```

#### 4. `is not None`

**目的：** `findings`は、`https_resp`（HTTPSの答え）があればHSTSを、`http_resp`（HTTPの答え）があれば転送を点検します。`None`なら、その点検はしません。

`x is not None`は「`x`が`None`ではない」です。`None`かどうかは`is`で比べます。

```pycon
>>> https_resp = None
>>> https_resp is not None
False
```

#### 5. 証明書の期限

**目的：** `days_left`は、`"Mar 22 07:16:46 2027 GMT"`の形の期限まで、あと何日かを返します。期限の文字を秒にすれば、引き算で求められます。

`ssl.cert_time_to_seconds(文字)`は、証明書の期限の文字を、1970年からの秒にします。1日は86400秒なので、`// 86400`で日数（切り捨て）になります。

```pycon
>>> import ssl
>>> ssl.cert_time_to_seconds("Mar 22 07:16:46 2027 GMT")
1805699806
>>> now = ssl.cert_time_to_seconds("Mar 1 07:16:46 2027 GMT")
>>> int((ssl.cert_time_to_seconds("Mar 22 07:16:46 2027 GMT") - now) // 86400)
21
```

| 行 | すること |
|---|---|
| `ssl.cert_time_to_seconds("Mar 22 07:16:46 2027 GMT")` | 期限の文字を、1970年からの秒にする |
| `now = …("Mar 1 …")` | 今の時刻の例（`days_left`の`now`） |
| `int((期限 - now) // 86400)` | 秒の差を1日の秒数で割って、切り捨てた日数。21日 |

#### 6. 証明書の中身から名前を取り出す

**目的：** `inspect_tls`は、証明書の`subject`から`commonName`（証明書の名前）を取り出して、`subject_cn`に入れます。`subject`は入れ子のタプルなので、辞書にしてから取り出します。

`getpeercert()`の`subject`は、`((("commonName", "名前"),), …)`のような、タプルの中のタプルです。`dict(x[0] for x in …)`で、辞書にできます。

```pycon
>>> subject = ((("countryName", "JP"),), (("commonName", "shop.komorebi.test"),))
>>> dict(x[0] for x in subject)
{'countryName': 'JP', 'commonName': 'shop.komorebi.test'}
>>> dict(x[0] for x in subject).get("commonName")
'shop.komorebi.test'
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `03-net/04-https/tls_check.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/03-net/04-https
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
./make_certs.sh
touch tls_check.py
```

`make_certs.sh`が、`certs/`フォルダに練習用の認証局・証明書・鍵を作ります。

<!-- design:03-net/04-https/tls_check.py -->
**`03-net/04-https/tls_check.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import socket`・`import ssl`・`import time`を書きます。
2. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `fetch(host, port, path="/", method="GET", body=None, cafile=None, server_hostname=None, use_tls=True, timeout=3)` | HTTP/1.1のリクエストを文字で組み立てて送り、`{"status", "reason", "headers"（キーは小文字）, "body", "tls"}`を返す。`tls`は`{"version", "cipher"}`、TLSを使わなければ`None` |
    | `days_left(not_after, now)` | `"Mar 22 07:16:46 2027 GMT"`の形の期限まで、あと何日か（切り捨て。過ぎていればマイナス） |
    | `inspect_tls(host, port, cafile=None, server_hostname=None, now=None, timeout=3)` | 証明書を確かめ、`{"verified", "error", "version", "subject_cn", "san", "not_after", "days_left"}`を返す。確かめられなければ`verified`は`False`、`error`にその理由 |
    | `findings(tls_info, https_resp, http_resp, warn_days=30)` | 直したほうがよいことの文のリスト。確かめられない（理由を入れる）・期限が`warn_days`日より近い（「期限」という言葉を入れる）・HSTSがない（「HSTS」）・HTTPからHTTPSへ転送していない（「転送」）。`https_resp`・`http_resp`が`None`なら、その点検はしない |

    `fetch`で送るリクエスト：

    | 部分 | 書くこと |
    |---|---|
    | 1行目 | `メソッド パス HTTP/1.1` |
    | ヘッダー | `Host`（`server_hostname`か`host`）、`Connection: close`。本文があれば`Content-Type: application/json`と`Content-Length` |
    | 区切り | 行の終わりは`\r\n`。ヘッダーの後に、空の行（`\r\n`） |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="03-net/04-https/tls_check.py（ファイル全体の形）"
"""HTTPS のサーバーを調べる道具：HTTP のやりとりを自分で組み立て、証明書と転送を確かめる。"""

import socket
import ssl
import time


def _context(cafile):
    ...  # 自分で書く


def fetch(host, port, path="/", method="GET", body=None, cafile=None, server_hostname=None, use_tls=True, timeout=3):
    """HTTP/1.1 のリクエストを送り、{status, reason, headers（小文字のキー）, body, tls} を返す。"""
    ...  # 自分で書く


def days_left(not_after: str, now: float) -> int:
    """証明書の notAfter（"Mar 22 07:16:46 2027 GMT"）まで、あと何日か（切り捨て）。"""
    ...  # 自分で書く


def inspect_tls(host, port, cafile=None, server_hostname=None, now=None, timeout=3):
    """証明書を確かめ、{verified, error, version, subject_cn, san, not_after, days_left} を返す。"""
    ...  # 自分で書く


def findings(tls_info: dict, https_resp: dict | None, http_resp: dict | None, warn_days: int = 30) -> list[str]:
    """HTTPS の設定で、直したほうがよいことを並べる。"""
    ...  # 自分で書く
```

**書き方のヒント**

- TLSは`ssl.create_default_context(cafile=cafile)`で作り、`wrap_socket(sock, server_hostname=名前)`で包む。名前と認証局を、勝手に確かめないようにしない
- `Connection: close`を送ると、サーバーは答えたあと接続を閉じるので、`recv`が空になるまで読めばよい
- 答えは`\r\n\r\n`でヘッダーと本文に分ける。1行目は`HTTP/1.1 201 Created`のように、空白で3つに分ける
- 証明書の中身は`getpeercert()`、期限の文字は`ssl.cert_time_to_seconds()`で秒にできる
- 確かめられないときは`ssl.SSLCertVerificationError`が起き、`verify_message`に理由が入っている
<!-- /design -->

サーバーを動かします（`Ctrl+C`で止めます）。

```bash
python https_server.py certs/server.crt certs/server.key
```

別のターミナルで、自分の道具を試します。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/03-net/04-https
python -c "from tls_check import inspect_tls; print(inspect_tls('127.0.0.1', 8443, cafile='certs/ca.crt', server_hostname='localhost'))"
```

```text
{'verified': True, 'error': None, 'version': 'TLSv1.3', 'subject_cn': 'reserve.komorebi-coffee.example', 'san': ['DNS:reserve.komorebi-coffee.example', 'DNS:localhost', 'IP Address:127.0.0.1'], 'not_after': 'Mar 22 07:20:41 2027 GMT', 'days_left': 89}
```

ほかの証明書（`short`・`wronghost`・`selfsigned`）でもサーバーを動かし、`findings`の結果を並べると、手元では次のとおりでした。

```text
short      ['証明書の期限まで 9 日']
wronghost  ["証明書を確かめられない：Hostname mismatch, certificate is not valid for 'localhost'."]
selfsigned ['証明書を確かめられない：self-signed certificate']
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-NET-004-H1
```

```text
✅ 1 HTTPを組み立てる
✅ 2 メソッドと状態コード
✅ 3 証明書を確かめる
✅ 4 期限の計算
✅ 5 直すことを並べる

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-NET-004-Q2`"

    予約のページをHTTPSにしました。

    - HTTPで来たリクエストを、`301`でHTTPSへ転送しています。注文の`POST`がHTTPで来たら、どうなるおそれがありますか（ヒント：RFC 9110では、`301`のとき、ブラウザが`POST`を`GET`に変えてもよいことになっています）。どうすればよいですか。
    - 証明書の期限切れを防ぐために、仕組みとして何を用意しますか。

## Claudeと答え合わせしよう

```text
I01-NET-004-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - HTTPのメッセージは、1行目・ヘッダー・空の行・本文。メソッド・状態コード・ヘッダーに意味がある
    - 証明書は、信用している認証局の署名・名前（SAN）・期限の3つで確かめる。確かめるのをやめない
    - HTTPSにしたら、HTTPからの転送とHSTSまで設定する
    - 証明書は自動で更新し、期限を監視する。秘密鍵はGitに入れない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `curl: (60) SSL certificate problem` | 練習用の認証局を`--cacert certs/ca.crt`で教えたか |
| `Hostname mismatch` | つなぐ名前（`server_hostname`）が、証明書のSANにあるか |
| `fetch`が返ってこない | `Connection: close`を送ったか。ヘッダーの後に空の行（`\r\n\r\n`）を送ったか |
| `POST`で`400`が返る | 本文と`Content-Length`を送ったか。長さは、文字数ではなくバイト数か |
| `make_certs.sh`で`openssl: command not found` | `openssl`が入っているか（macOS・多くのLinuxには最初から入っている） |

## 片付け

`https_server.py`を`Ctrl+C`で止めます。`certs/`は、練習が終わったら消してかまいません（Gitには入りません）。

```bash
rm -rf certs
```

!!! next "次のレベル"

    上級では、証明書の自動更新（ACME）の仕組み、TLSの握手（ハンドシェイク）の中身、HTTP/2・HTTP/3、クライアント証明書で相手を確かめる仕組み（mTLS）を学びます。
