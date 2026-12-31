---
id: I01-SEC-003
title: 認証と認可
level: 中級
area: セキュリティ
required: true
time_min: 100
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "OWASP Cheat Sheet Series：Password Storage"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html"
  - title: "OWASP Top 10:2025 A01 Broken Access Control"
    url: "https://top10.owasp.org/2025/A01_2025-Broken_Access_Control/"
  - title: "Python documentation：hashlib.scrypt"
    url: "https://docs.python.org/3/library/hashlib.html#hashlib.scrypt"
  - title: "Python documentation：hmac.compare_digest"
    url: "https://docs.python.org/3/library/hmac.html#hmac.compare_digest"
  - title: "RFC 7519：JSON Web Token (JWT)"
    url: "https://www.rfc-editor.org/rfc/rfc7519"
---

# 認証と認可

## このページでできるようになること

- 認証（だれか）と認可（何をしてよいか）の違いを説明できる
- パスワードを、塩つきの遅いハッシュで保存し、確かめられる
- 署名つきのトークンを作り、書きかえと期限切れを見抜ける
- 「決めていないことは許さない」の考え方で、操作してよいかを判定できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/03-auth/old_users.csv` | 最初からある（古いシステムの、ユーザーの表） |
| `11-sec/03-auth/common_passwords.txt`、`crack_demo.py` | 最初からある（よく使われるパスワードで試す） |
| `11-sec/03-auth/auth.py` | 自分で作る（`I01-SEC-003-H1`） |

## 案件の場面

!!! case "Issue #89　予約システムに、ログインを付ける"

    **佐倉さんより：**
    お客さまが自分の予約を見たり取り消したりできるように、ログインを付けます。店員さんと店長さんも、同じ仕組みでログインします。

    - お客さま：自分の予約だけを見て、取り消せる
    - 店員さん：自分の店の予約を見られる
    - 店長さん：自分の店の予約を見て、取り消して、直せる

    **北村さん：** 前のシステムのユーザーの表（`old_users.csv`）を見たら、パスワードを塩なしのSHA-256で保存していた。まず、それがどれだけ危ないかを見てから、作り直そう。

!!! info "初級の復習"

    ハッシュと、パスワードを安全に扱う考え方は、初級の「[暗号化とハッシュ](https://takarakagei.github.io/ultimate-it-hands-on/beginner/11-sec/02-crypto/)」で学びました。06章の「セッションとCookie」も、ログインのあとの仕組みにつながります。

## まずイメージをつかもう

!!! analogy "例えると"

    **認証**は、お店の通用口で**社員証の顔写真と本人を見比べる**ことです（あなたはだれ？）。**認可**は、中に入ったあと、**その人の役割で入ってよい部屋を決める**ことです（あなたは何をしてよい？）。アルバイトの人は売り場に入れますが、金庫室には入れません。
    パスワードの保存は、合言葉を**そのまま帳面に書かず**、「合言葉＋その人だけの調味料（**塩**）」を、**わざと時間のかかる料理**（遅いハッシュ）にして、できあがりだけを記録するようなものです。帳面を盗まれても、元の合言葉を当てるには、1つ試すたびに料理を作り直す必要があります。
    トークンは、ログインのあとに渡す**入館証**です。お店の**割り印**（署名）が押してあるので、書きかえるとすぐ分かります。**有効期限**も書いてあります。

    **例えが合わないところ：** 本物の入館証は、期限が切れたら回収できます。署名つきのトークンは、期限までは使えてしまうので、期限を短くするなどの工夫が要ります。

```mermaid
flowchart LR
  L["ログイン<br>ID・パスワード"] --> AU{"認証<br>パスワードを確かめる"}
  AU -->|"正しい"| T["トークンを渡す<br>（だれ・役割・店・期限＋署名）"]
  T --> REQ["予約7番を取り消したい"]
  REQ --> AZ{"認可<br>この人は、この予約に<br>この操作をしてよい？"}
  AZ -->|"よい"| OK["取り消す"]
  AZ -->|"だめ"| NG["403 Forbidden"]
  AU -->|"違う"| NG2["401 Unauthorized"]
```

## 仕組みを知ろう

### 塩なしのハッシュは、なぜ危ないか

ふつうのハッシュ（SHA-256）は、**速く計算できる**ように作られています。また、塩がないと、**同じパスワードは同じハッシュ**になります。

| 問題 | 起きること |
|---|---|
| 同じパスワードは同じハッシュ | 1人分が分かると、同じハッシュの人も全員分かる |
| 先に計算しておける | よく使われるパスワードのハッシュの表を作っておけば、照らし合わせるだけ |
| 速い | 1秒に、とてもたくさんの候補を試せる |

### 塩つきの遅いハッシュ

```mermaid
flowchart LR
  PW["パスワード"] --> S["scrypt<br>（わざと遅く、メモリも使う）"]
  SALT["塩<br>ユーザーごとに<br>ランダムな16バイト"] --> S
  S --> OUT["scrypt$131072$8$1$塩$ハッシュ<br>（設定と塩も一緒に保存）"]
```

OWASPのチートシートは、Argon2id・scrypt・bcrypt・PBKDF2などを挙げ、それぞれの最小の設定を示しています。このレッスンでは、Python標準の`hashlib.scrypt`を使い、示された最小の設定（`N=2**17, r=8, p=1`）にします。手元では、1回の計算に約0.18秒かかりました。ログインのときの0.18秒は気になりませんが、パスワードを当てようとする人には、1つ試すたびに0.18秒かかります。

設定と塩を一緒に保存しておくと、あとで設定を強くしたときに、古い形の人を見分けて、次のログインのときに作り直せます。

### 署名つきのトークン

```text
eyJleHAiOiAxODAwMDAwMDAwLCAicm9sZSI6ICJjdXN0b21lciIsICJzaG9wIjogImhvbnRlbiIsICJzdWIiOiAidGFuYWthIn0.p_tEB7UlP-C9Jk2eth7nXSt9nwUIBKEYDRk11EoxsG8
```

`.`の前は、中身（JSON）をbase64にしただけなので、**だれでも読めます**（秘密を入れない）。`.`のあとは、サーバーだけが知っている鍵で作った**署名**（HMAC）です。中身の`"role": "customer"`を`"manager"`に書きかえると、署名が合わなくなり、見抜けます。

署名を比べるときは、`==`ではなく`hmac.compare_digest`を使います。`==`は、違う文字が見つかった時点で比べるのをやめるため、かかる時間の差から、正しい署名を少しずつ推測されるおそれがあるからです。

このレッスンのトークンは、仕組みを学ぶための簡単なものです。広く使われている形は、JWT（RFC 7519）です。本物のシステムでは、自分で作らず、よく使われているライブラリを使います。

### 認可は「決めていないことは許さない」

OWASP Top 10:2025のA01（アクセス制御の不備）には、「他人のIDを指定すると、その人のデータを見たり変えたりできる」ことが挙げられています。たとえば、`/reservations/7`の`7`を`8`に変えるだけで、他人の予約が見えてしまう場合です。予防として、「公開するもの以外は、初めから拒否する」とも書かれています。

| 役割 | view | cancel | edit |
|---|---|---|---|
| customer | 自分の予約 | 自分の予約 | × |
| staff | 自分の店 | × | × |
| manager | 自分の店 | 自分の店 | 自分の店 |
| それ以外の役割・操作 | × | × | × |

!!! info "現場では"

    認可の判定は、画面のボタンを隠すだけでは足りません。APIのサーバー側で、**リクエストのたびに**判定します。また、パスワードの代わりに、ログイン用の外部サービス（OpenID Connect）を使ったり、2つ目の確認（多要素認証）を付けたりすることも多いです。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>認証（Authentication） | 相手がだれかを確かめること |
| <span class="term-star">★</span>認可（Authorization） | 確かめた相手が、何をしてよいかを決めること |
| <span class="term-star">★</span>塩（ソルト、Salt） | パスワードごとに足す、ランダムな値。同じパスワードでも、違うハッシュになる |
| <span class="term-star">★</span>トークン（Token） | ログインのあとに渡す、本人であることを示す文字列 |
| ☆HMAC | 鍵を使って作る、書きかえを見抜くための署名 |
| ☆JWT（JSON Web Token） | 署名つきのトークンの、広く使われている形 |

!!! question "考えてみよう　`I01-SEC-003-Q1`"

    `old_users.csv`を見てください（まだ`crack_demo.py`は動かしません）。

    - `tanaka`さんと`mori`さんのハッシュが同じです。ここから何が分かりますか。
    - この表が漏れたとき、`kitamura`さんのパスワードは、ほかの人より守られやすいと思いますか。それはなぜですか。

## 動かしてみよう：古い保存方法を破る

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/11-sec/03-auth
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python crack_demo.py
```

```text
tanaka    8d969eef6ecad3c2…  → 123456
hanako    75a14cace6401737…  → coffee2027
mori      8d969eef6ecad3c2…  → 123456
kitamura  4e631c2ab11e2d95…  → （見つからない）
yamada    1d74af23dc983987…  → komorebi
かかった時間：0.0000秒
```

10個の候補だけで、5人中4人のパスワードが、一瞬で分かりました。本物の攻撃では、何億個もの候補を使います。

## 自分で書いてみよう　`I01-SEC-003-H1`

ログイン（認証）と、操作してよいかの判定（認可）を作ります。

```mermaid
flowchart TD
  H["hash_password<br>scrypt$n$r$p$塩$ハッシュ"] --> V["verify_password<br>保存した設定で計算し直す"]
  V --> RH["needs_rehash<br>古い形なら作り直す"]
  V --> MT["make_token<br>本文.署名"]
  MT --> RT["read_token<br>署名・期限を確かめる"]
  RT --> AZ["authorize<br>役割・本人・店"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`auth.py`に、ログインと権限の確認をする関数を書きます。

- `hash_password`・`verify_password`・`needs_rehash`：パスワードを塩付きのハッシュにして保存する／確かめる／作り直しが要るか調べる
- `make_token`・`read_token`：ログインした人に、署名と期限の付いたトークンを渡す／受け取ったトークンを確かめる
- `authorize`：その人が、その予約を見たり取り消したりしてよいかを決める

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 塩とscrypt | `hash_password`で塩を作ってハッシュにし、`verify_password`で同じ塩で計算し直す |
| 2 | URLで使えるbase64と、`=`の戻し方 | `make_token`で本文と署名を文字にし、`read_token`でバイト列に戻す |
| 3 | 辞書を広げて足す | `make_token`で、`claims`に期限`exp`を足す |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 塩とscrypt

**目的：** パスワードは、そのまま保存してはいけません。`hash_password`は、人ごとにちがう塩（推測できないバイト列）を作り、パスワード用のハッシュにして保存します。`verify_password`は、保存した塩で計算し直して、同じハッシュになるかを比べます。

`secrets.token_bytes(16)`は、推測できない16バイトです（塩に使います）。`hashlib.scrypt`は、わざと時間とメモリを使う、パスワード用のハッシュです。ここでは、試すために`n`を小さくしています（本物は、設計の`N`を使います）。

```python title="一般形"
secrets.token_bytes(バイト数)                                                   # 推測できないバイト列
hashlib.scrypt(パスワードのバイト列, salt=塩, n=数, r=数, p=数, dklen=長さ)     # パスワード用のハッシュ
```

```pycon
>>> import hashlib, secrets
>>> salt = secrets.token_bytes(16)
>>> len(salt)
16
>>> d1 = hashlib.scrypt(b"pass", salt=salt, n=2**10, r=8, p=1, dklen=32)
>>> d2 = hashlib.scrypt(b"pass", salt=salt, n=2**10, r=8, p=1, dklen=32)
>>> d1 == d2
True
>>> d1 == hashlib.scrypt(b"pass", salt=secrets.token_bytes(16), n=2**10, r=8, p=1, dklen=32)
False
```

同じパスワードと塩なら同じハッシュ、塩が違えば違うハッシュになります。

| 行 | すること |
|---|---|
| `salt = secrets.token_bytes(16)` | 推測できない16バイトの塩を作る（`hash_password`） |
| `d1`・`d2` | 同じパスワードと同じ塩で、2回ハッシュにする |
| `d1 == d2` | 同じになる。`verify_password`は、これで確かめる |
| 最後の行 | 塩がちがうと、同じパスワードでもちがうハッシュになる。同じパスワードの人がいても見分けられない |

#### 2. URLで使えるbase64と、`=`の戻し方

**目的：** トークンは、URLやヘッダーに入れて送ります。`make_token`は、本文と署名を、URLで使える文字だけのbase64にし、最後の`=`を取って短くします。`read_token`は、取った`=`を足し戻してから、バイト列に戻します。

`urlsafe_b64encode`は、`+`と`/`の代わりに`-`と`_`を使うbase64です。最後の`=`を取って短くしたものは、戻すときに、長さが4の倍数になるまで`=`を足します。`-len(text) % 4`が、足りない数です。

```python title="一般形"
base64.urlsafe_b64encode(バイト列)   # URLで使えるbase64にする
base64.urlsafe_b64decode(文字)       # 元のバイト列に戻す（長さは4の倍数にしておく）
```

```pycon
>>> import base64
>>> text = base64.urlsafe_b64encode(b"hello").decode().rstrip("=")
>>> text
'aGVsbG8'
>>> -len(text) % 4
1
>>> base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
b'hello'
```

| 行 | すること |
|---|---|
| `base64.urlsafe_b64encode(b"hello").decode().rstrip("=")` | URLで使えるbase64にして、最後の`=`を取る（`make_token`） |
| `-len(text) % 4` | 長さ7を4の倍数にするのに足りない数。1つ |
| `urlsafe_b64decode(text + "=" * …)` | 足りない`=`を足してから戻す（`read_token`） |

#### 3. 辞書を広げて足す

**目的：** `make_token`は、受け取った`claims`（だれか・役目など）に、期限`exp`を足してトークンにします。呼んだ側の辞書を変えないように、新しい辞書を作ります。

`{**辞書, "exp": 値}`は、辞書の中身を全部広げたうえで、`exp`を足した、新しい辞書を作ります。

```pycon
>>> claims = {"sub": "u1", "role": "staff"}
>>> {**claims, "exp": 1800000000}
{'sub': 'u1', 'role': 'staff', 'exp': 1800000000}
>>> claims
{'sub': 'u1', 'role': 'staff'}
```

| 行 | すること |
|---|---|
| `{**claims, "exp": 1800000000}` | `claims`の中身を広げ、`exp`を足した新しい辞書（`make_token`） |
| `claims` | 元の辞書は変わっていない |

`hmac.new`と`hmac.compare_digest`は、初級11章02で試しました。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `11-sec/03-auth/auth.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 11-sec/03-auth/auth.py
```

<!-- design:11-sec/03-auth/auth.py -->
**`11-sec/03-auth/auth.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`base64`・`hashlib`・`hmac`・`json`・`secrets`を使います。
2. 決まった値と、base64の小さな関数を書きます。

    ```python
    N, R, P = 2**17, 8, 1  # OWASP の Password Storage Cheat Sheet の scrypt の最小の設定
    MAXMEM = 2**28


    def _b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).decode().rstrip("=")


    def _unb64(text: str) -> bytes:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `hash_password(password, *, n=N)` | 16バイトの塩を`secrets`で作り、`hashlib.scrypt`（`r=R, p=P, maxmem=MAXMEM, dklen=32`）で計算して、`"scrypt$n$r$p$塩$ハッシュ"`（塩とハッシュは`_b64`）を返す |
    | `verify_password(password, stored)` | `stored`を`$`で6つに分け、その`n・r・p`と塩で計算し直して、`hmac.compare_digest`で比べる。形が違えば`False` |
    | `needs_rehash(stored)` | scryptの形でない、または`(n, r, p)`が今の`(N, R, P)`と違えば`True` |
    | `make_token(claims, secret, expires_at)` | `claims`に`"exp": expires_at`を足してJSON（`sort_keys=True`）にし、`_b64`したものを本文にする。本文をHMAC-SHA256で署名し、`"本文.署名"`を返す |
    | `read_token(token, secret, now)` | 形・署名（`compare_digest`）・期限（`now`が`exp`以上なら切れている）を確かめ、`claims`の辞書を返す。おかしければ`ValueError` |
    | `authorize(claims, action, reservation)` | 上の表のとおりに`True`・`False`を返す。本人は`claims["sub"]`と`reservation["user_id"]`、店は`claims["shop"]`と`reservation["shop"]`で比べる。表にないものは、すべて`False` |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="11-sec/03-auth/auth.py（ファイル全体の形）"
"""予約システムのログイン（認証）と、操作してよいかの判定（認可）。"""

import base64
import hashlib
import hmac
import json
import secrets

N, R, P = 2**17, 8, 1  # OWASP の Password Storage Cheat Sheet の scrypt の最小の設定
MAXMEM = 2**28


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str, *, n: int = N) -> str:
    """パスワードを "scrypt$n$r$p$塩$ハッシュ" の形にする。塩は毎回ちがう16バイト。"""
    ...  # 自分で書く


def verify_password(password: str, stored: str) -> bool:
    """保存した形から設定と塩を取り出して計算し直し、同じなら True。"""
    ...  # 自分で書く


def needs_rehash(stored: str) -> bool:
    """今の設定より弱い形で保存されていれば True（次のログインのときに作り直す）。"""
    ...  # 自分で書く


def make_token(claims: dict, secret: bytes, expires_at: int) -> str:
    """claims に期限（exp）を足して JSON にし、HMAC-SHA256 で署名した "本文.署名" を返す。"""
    ...  # 自分で書く


def read_token(token: str, secret: bytes, now: int) -> dict:
    """署名と期限を確かめて claims を返す。おかしければ ValueError。"""
    ...  # 自分で書く


def authorize(claims: dict, action: str, reservation: dict) -> bool:
    """操作してよいかを返す。決まりにないものは、すべて False（決めていないことは許さない）。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `hashlib.scrypt`で`MemoryError`や`memory limit exceeded`になるときは、`maxmem`を渡したか確かめる
- 署名は`hmac.new(secret, 本文.encode(), hashlib.sha256).digest()`
- `authorize`は、最後に`return False`と書いておくと、決めていないことを許さずに済む
<!-- /design -->

```bash
cd 11-sec/03-auth
python -c "
import auth
s = auth.hash_password('latte-2027')
print(s[:40] + '…')
print(auth.verify_password('latte-2027', s), auth.verify_password('latte-2028', s))
"
```

```text
scrypt$131072$8$1$1iv8zm21eE6SAdDDIKuhCQ…
True False
```

（塩は毎回違うので、表示される値は変わります。）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-SEC-003-H1
```

```text
✅ 1 パスワードを保存する形
✅ 2 パスワードを確かめる
✅ 3 古い形を作り直す
✅ 4 トークンの署名と期限
✅ 5 操作してよいかの判定

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-SEC-003-Q2`"

    古いシステムから、新しいシステムに移ります。`old_users.csv`のユーザーは、塩なしのSHA-256のハッシュしかなく、元のパスワードは分かりません。

    - 新しい保存方法に移すには、どうすればよいですか。お客さまに、どんなお願いをする必要がありますか。
    - 期限が1時間のトークンを渡したあとで、店員さんが辞めることになりました。すぐ使えなくするには、どんな工夫が考えられますか。

## Claudeと答え合わせしよう

```text
I01-SEC-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 認証は「だれか」、認可は「何をしてよいか」。両方をサーバー側で確かめる
    - パスワードは、塩つきの遅いハッシュで保存する。設定と塩も一緒に保存して、あとで強くできるようにする
    - トークンの中身はだれでも読める。署名で書きかえを見抜き、期限を付ける
    - 認可は、決めていないことは許さない。他人のIDを指定されても、本人かを確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ValueError: [digital envelope routines] memory limit exceeded` | `hashlib.scrypt`に`maxmem=MAXMEM`を渡したか |
| `verify_password`が、いつも`False` | 保存した塩を`_unb64`で戻してから使ったか。`n`を`int`にしたか |
| 書きかえたトークンが通ってしまう | 本文から署名を計算し直して、送られた署名と比べたか |
| 「操作してよいかの判定」で、店長が他の店を操作できる | 役割だけでなく、店（`shop`）も比べたか |

!!! next "次のレベル"

    上級では、OpenID ConnectとOAuth 2.0、多要素認証、パスキー、トークンの取り消しと更新（リフレッシュトークン）、細かい権限の設計（属性に基づくアクセス制御）を学びます。
