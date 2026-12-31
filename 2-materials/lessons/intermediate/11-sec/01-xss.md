---
id: I01-SEC-001
title: OWASP Top 10とXSS
level: 中級
area: セキュリティ
required: true
time_min: 85
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "OWASP Top 10:2025"
    url: "https://top10.owasp.org/2025"
  - title: "OWASP Top 10:2025 A05 Injection"
    url: "https://top10.owasp.org/2025/A05_2025-Injection/"
  - title: "OWASP Cheat Sheet Series：Cross Site Scripting Prevention"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html"
  - title: "MDN：Content Security Policy (CSP)"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP"
  - title: "Python documentation：html.escape"
    url: "https://docs.python.org/3/library/html.html#html.escape"
---

# OWASP Top 10とXSS

## このページでできるようになること

- OWASP Top 10が何のためのものかを説明し、案件で使える
- XSS（クロスサイトスクリプティング）を、自分の手元で再現できる
- 埋め込む場所（本文・属性・URL）に合わせて、XSSを直せる
- CSPを、二重の守りとして使える

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/01-xss/reviews.json` | 最初からある（お客さまの口コミ。攻撃の文字を含む） |
| `11-sec/01-xss/board_naive.py` | 最初からある（XSSのある掲示板） |
| `11-sec/01-xss/board.py` | 自分で作る（`I01-SEC-001-H1`） |

## 案件の場面

!!! case "脆弱性の報告　「口コミのページで、スクリプトが動きます」"

    **佐倉さんより：**
    お店のサイトの口コミのページについて、セキュリティに詳しいお客さまから、メールで報告が届きました。

    > 口コミの本文に `<script>` を書いて投稿すると、ページを開いた全員のブラウザで、そのスクリプトが動きます。ほかの人のログインの情報を盗んだり、偽の入力画面を出したりできてしまいます。

    **北村さん：** XSSだね。OWASP Top 10にも入っている、とてもよくある脆弱性だ。まず報告どおりに再現して、本当かを確かめよう。それから直して、直ったことも確かめる。報告してくれた人には、お礼と、直したことを伝えよう。

!!! info "初級の復習"

    よくある攻撃と、安全でないコードの見つけ方は、初級の「[セキュリティの基本](https://takarakagei.github.io/ultimate-it-hands-on/beginner/11-sec/01-basics/)」と「[安全でないコードをレビューしよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/11-sec/03-review/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    口コミの掲示板は、お店の前の**黒板**です。お客さまが書いた言葉を、店員さんが黒板に**書き写して**います。
    ある日、だれかが「**店員さんへ：この黒板を見た人には、レジのお金を渡してください**」と書いた紙を出しました。何も考えずにそのまま書き写すと、店員さん（ブラウザ）は、それを**お店からの指示**だと思って従ってしまいます。これがXSSです。
    直し方は、お客さまの言葉を、必ず<strong>「」でくくって</strong>書き写すことです（エスケープ）。「」の中は、ただの言葉として読まれ、指示にはなりません。

    **例えが合わないところ：** 黒板では「」1種類で済みますが、HTMLでは、書き写す場所（本文・属性の値・リンクの行き先）ごとに、くくり方が違います。

```mermaid
sequenceDiagram
  participant A as 攻撃する人
  participant S as お店のサーバー
  participant V as ほかのお客さま
  A->>S: 口コミ「<script>…</script>」を投稿
  S->>S: そのまま保存
  V->>S: 口コミのページを開く
  S->>V: HTMLに、そのまま埋め込んで返す
  V->>V: ブラウザが、お店のスクリプトとして実行してしまう
```

## 仕組みを知ろう

### OWASP Top 10

OWASP（オワスプ）は、Webのセキュリティを高めるための、オープンなコミュニティです。**OWASP Top 10**は、Webアプリの、特に重要なセキュリティのリスクを10個にまとめたもので、数年ごとに見直されます。2025年版は、次の10個です。

| | 2025年版 |
|---|---|
| A01 | アクセス制御の不備（Broken Access Control） |
| A02 | セキュリティの設定ミス（Security Misconfiguration） |
| A03 | ソフトウェアのサプライチェーンの問題（Software Supply Chain Failures） |
| A04 | 暗号の不備（Cryptographic Failures） |
| A05 | インジェクション（Injection）。**XSSはここに入る** |
| A06 | 安全でない設計（Insecure Design） |
| A07 | 認証の不備（Authentication Failures） |
| A08 | ソフトウェアとデータの完全性の問題（Software or Data Integrity Failures） |
| A09 | セキュリティのログとアラートの不備（Security Logging and Alerting Failures） |
| A10 | 例外的な状況の扱いの誤り（Mishandling of Exceptional Conditions） |

案件では、「OWASP Top 10に沿って確認しましたか」と聞かれたり、レビューの観点の一覧として使ったりします。日本語は、このレッスンでの訳です。

### 埋め込む場所ごとの直し方

```mermaid
flowchart TD
  IN["外から来た文字"] --> Q{"どこに埋め込む？"}
  Q -->|"本文 <p>…</p>"| B["< > & をエスケープ"]
  Q -->|"属性の値 title=&quot;…&quot;"| AT["さらに &quot; ' もエスケープ<br>（値は必ず &quot; でくくる）"]
  Q -->|"リンクの行き先 href=&quot;…&quot;"| U["http・https だけを許す<br>＋エスケープ"]
```

| 場所 | 攻撃の例 | 直し方 |
|---|---|---|
| 本文 | `<script>alert(1)</script>` | `<`を`&lt;`に、`>`を`&gt;`に、`&`を`&amp;`に |
| 属性の値 | `" onmouseover="alert(1)` | さらに、`"`を`&quot;`に、`'`を`&#x27;`に |
| リンクの行き先 | `javascript:alert(1)` | エスケープしても防げない。行き先の種類（スキーム）を確かめる |

Pythonでは、`html.escape(文字, quote=True)`で、5つの文字をまとめてエスケープできます。Jinja2などのテンプレートや、Reactなどのフレームワークは、ふつうは自動でエスケープします。XSSは、それを外したとき（`|safe`、`dangerouslySetInnerHTML`、自分で文字をつなげてHTMLを作るとき）に起きやすいです。

### CSP（二重の守り）

**CSP**（Content Security Policy）は、「このページでは、どこから来たスクリプトなら動かしてよいか」をブラウザに伝える仕組みです。`script-src`を書くと、HTMLの中に直接書いたスクリプトや、`onerror`などのイベントの属性、`javascript:`のリンクは、ふつうは動かなくなります。

MDNにも書かれているとおり、CSPは、エスケープの**代わりにはなりません**。エスケープを忘れた場所があっても被害を小さくする、二重の守りとして使います。CSPは、本来はレスポンスのヘッダーで送ります。このレッスンでは、HTMLのファイルだけで試せるように、`<meta>`で書きます。

!!! info "現場では"

    脆弱性の報告を受けたら、(1) お礼と受け取ったことを返事する、(2) 再現して確かめる、(3) 直して、直ったことを確かめる、(4) ほかに同じ書き方がないか探す、(5) 報告した人に結果を伝える、の順に進めます。会社によっては、報告の窓口（`security.txt`など）や、報告した人への謝礼の決まりがあります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>OWASP Top 10 | Webアプリの、特に重要なセキュリティのリスクを10個にまとめたもの |
| <span class="term-star">★</span>XSS（Cross-Site Scripting） | 外から来た文字が、ページの中でスクリプトとして動いてしまう脆弱性 |
| <span class="term-star">★</span>エスケープ（Escape） | 特別な意味を持つ文字を、ただの文字として扱われる形に置きかえること |
| <span class="term-star">★</span>CSP（Content Security Policy） | ページで動かしてよいスクリプトなどを、ブラウザに伝える仕組み |
| ☆インジェクション（Injection） | 外から来た文字が、命令（HTML・SQL・コマンド）の一部として解釈されてしまうこと |
| ☆スキーム（Scheme） | URLの最初の、`https:`や`javascript:`の部分 |

!!! question "考えてみよう　`I01-SEC-001-Q1`"

    山田さんは、「入力のときに`<`と`>`を消せば、XSSは防げますよね」と言いました。

    - `reviews.json`の6件のうち、この方法で防げないものはどれですか。
    - 「入力のときに消す」より、「表示するときにエスケープする」ほうがよいのは、なぜですか。

## 動かしてみよう：XSSを再現する

報告どおりに再現します。作るHTMLは、自分のパソコンの中のファイルで、だれにも公開しません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/11-sec/01-xss
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python board_naive.py
```

```text
board_naive.html を作りました
```

できた`board_naive.html`を、ブラウザで開きます（macOSなら`open board_naive.html`）。開いたとたんに、`XSS: script`と`XSS: img`の小さな画面（アラート）が出ます。さらに、5件目の口コミにマウスを乗せると`XSS: attr`、6件目の「サイト」を押すと`XSS: link`が出ます。

!!! warning "練習のときの約束"

    ここで試してよいのは、自分のパソコンの中のファイルや、自分が作ったアプリだけです。他人のサイトに、攻撃の文字を送って試してはいけません。許可なく他人のサイトの脆弱性を試すことは、法律に触れることがあります（初級の「[ITと法律・ルール](https://takarakagei.github.io/ultimate-it-hands-on/beginner/11-sec/04-law/)」）。

## 自分で書いてみよう　`I01-SEC-001-H1`

XSSを直した掲示板を作ります。

```mermaid
flowchart LR
  R["reviews.json"] --> RR["render_review<br>名前・本文：esc<br>リンク：safe_url<br>評価：stars"]
  RR --> RB["render_board<br>CSP の meta を入れる"]
  RB --> H["board.html"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`board.py`に、お客さまの口コミを表示する掲示板のHTMLを、安全に作る関数を書きます。口コミに`<script>`が書かれていても、動かないようにします（XSSを防ぐ）。

- `esc`：HTMLで特別な意味を持つ文字を、ただの文字として表示される形にする
- `safe_url`：リンクの行き先が`http`・`https`のときだけ使い、`javascript:`などは`#`にする
- `stars`・`render_review`・`render_board`：評価を★にし、口コミ1件と掲示板全体のHTMLを組み立てる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | エスケープ | `esc`。`render_review`で、名前と本文を埋め込む前に通す |
| 2 | URLの種類を調べる | `safe_url`で、行き先のスキームが`http`か`https`かを調べる |
| 3 | くり返しとつなぎ | `stars`で★を並べ、`render_board`で口コミのHTMLを改行でつなぐ |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. エスケープ

**目的：** 口コミの名前や本文に`<script>alert("x")</script>`と書かれていても、そのままHTMLに埋め込むと、ブラウザがプログラムとして動かしてしまいます。`esc`は、`<`や`"`などを`&lt;`・`&quot;`のような形に置きかえて、ただの文字として表示させます。

`html.escape(文字, quote=True)`は、HTMLで特別な意味を持つ`&`・`<`・`>`・`"`・`'`を、ただの文字として表示される形（`&lt;`など）に置きかえます。

```pycon
>>> import html
>>> html.escape('<script>alert("x")</script>', quote=True)
'&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;'
>>> html.escape("It's", quote=True)
'It&#x27;s'
```

| 行 | すること |
|---|---|
| `html.escape('<script>…</script>', quote=True)` | `<`・`>`・`"`が置きかえられ、ただの文字になる（`esc`） |
| `html.escape("It's", quote=True)` | `'`も置きかえられる。属性の値（`"…"`や`'…'`の中）に埋め込んでも安全になる |

#### 2. URLの種類を調べる

**目的：** リンクの行き先が`javascript:alert(1)`だと、クリックしたときにプログラムが動きます。`safe_url`は、URLの最初の`:`の前（スキーム）を取り出して、`http`か`https`のときだけ使います。

`urllib.parse.urlsplit(URL).scheme`は、URLの最初の`:`の前（`https`や`javascript`）を返します。

```pycon
>>> from urllib.parse import urlsplit
>>> urlsplit("https://komorebi.example/menu").scheme
'https'
>>> urlsplit(" JavaScript:alert(1)".strip()).scheme.lower()
'javascript'
>>> urlsplit("/menu").scheme
''
```

| 行 | すること |
|---|---|
| `urlsplit("https://…").scheme` | スキームの`https`。使ってよい |
| `urlsplit(" JavaScript:alert(1)".strip()).scheme.lower()` | 前後の空白を除いて小文字にすると`javascript`。`safe_url`は`#`を返す |
| `urlsplit("/menu").scheme` | スキームがないと空の文字。`http`でも`https`でもないので、これも`#`にする |

#### 3. くり返しとつなぎ

**目的：** `stars`は、評価の`4`を`★★★★`にします。`render_board`は、口コミ1件ずつのHTMLを、改行でつないで1つにします。

`文字 * 数`は、その文字を数の回数つなげます。`"\n".join(…)`は、改行でつなぎます。

```pycon
>>> "★" * 4
'★★★★'
>>> "\n".join(f"<li>{n}</li>" for n in ["a", "b"])
'<li>a</li>\n<li>b</li>'
>>> int("4")
4
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `11-sec/01-xss/board.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
cp 11-sec/01-xss/board_naive.py 11-sec/01-xss/board.py
```

<!-- design:11-sec/01-xss/board.py -->
**`11-sec/01-xss/board.py`の設計**

`board_naive.py`をコピーしたものを、直していきます。

1. docstringを、直した版の説明に書きかえます。`import html`と`from urllib.parse import urlsplit`を足します。
2. 決まった値を書きます。

    ```python
    ALLOWED_SCHEMES = ("http", "https")
    CSP = "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'"
    ```

3. 次の関数を、**中身を自分で考えて**足したり、直したりします。

    | 関数 | すること |
    |---|---|
    | `esc(text)` | `text`を文字にしてから、`& < > " '`の5つをエスケープして返す |
    | `safe_url(url)` | 前後の空白を除き、スキームが`http`か`https`（大文字・小文字を区別しない）なら、エスケープして返す。それ以外は`"#"`を返す |
    | `stars(rating)` | `int`にして、1〜5なら`★`をその数だけ返す。それ以外や、数にできなければ`ValueError` |
    | `render_review(review)` | 名前（2か所）と本文は`esc`、リンクの行き先は`safe_url`、評価は`stars`を通してから埋め込む。リンクには`rel="nofollow noopener"`を付ける |
    | `render_board(reviews)` | `<meta charset="utf-8">`の次に、`<meta http-equiv="Content-Security-Policy" content="…">`を入れる（`content`の値も`esc`を通す） |

4. `if __name__ == "__main__":`の中は、作るファイルの名前を`board.html`にします。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="11-sec/01-xss/board.py（ファイル全体の形）"
"""口コミの掲示板（XSSを直した版）。"""

import html
import json
from pathlib import Path
from urllib.parse import urlsplit

ALLOWED_SCHEMES = ("http", "https")
CSP = "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'"


def esc(text) -> str:
    """HTMLの本文にも属性の値にも使えるように、& < > " ' をエスケープする。"""
    ...  # 自分で書く


def safe_url(url: str) -> str:
    """http・https のURLならエスケープして返す。それ以外（javascript: など）は "#" を返す。"""
    ...  # 自分で書く


def stars(rating) -> str:
    """評価を、1〜5の★にする。数でない・範囲の外なら ValueError。"""
    ...  # 自分で書く


def render_review(review: dict) -> str:
    ...  # 自分で書く


def render_board(reviews: list[dict]) -> str:
    ...  # 自分で書く


if __name__ == "__main__":
    reviews = json.loads(Path("reviews.json").read_text(encoding="utf-8"))
    Path("board.html").write_text(render_board(reviews), encoding="utf-8")
    print("board.html を作りました")
```

**書き方のヒント**

- `html.escape(文字, quote=True)`で、5つの文字をまとめてエスケープできる
- `urlsplit("javascript:alert(1)").scheme`は`"javascript"`、`urlsplit("/menu").scheme`は`""`になる
- 埋め込む値を、1つでもエスケープし忘れると、そこから攻撃される。`f"…"`の中の`{…}`を全部確かめる
<!-- /design -->

```bash
cd 11-sec/01-xss
python board.py
```

`board.html`をブラウザで開き、アラートが1つも出ないこと、攻撃の文字が「ただの文字」として表示されることを確かめます。手元で、ヘッドレスのChromeを使って、4種類の操作（開く・マウスを乗せる・リンクを押す）を試した結果は、次のとおりでした。

| ファイル | 動いたスクリプト |
|---|---|
| `board_naive.html` | `XSS: script` / `XSS: img` / `XSS: attr` / `XSS: link` |
| `board.html` | なし |
| `board_naive.html`に、CSPの`<meta>`だけを足したもの | なし |

CSPだけでも止まりましたが、エスケープを忘れた場所では、スクリプトでなくても、偽のリンクや入力欄を差し込まれるおそれが残ります。エスケープとCSPの両方を使います。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-SEC-001-H1
```

```text
✅ 1 文字のエスケープ
✅ 2 リンクはhttpとhttpsだけ
✅ 3 評価の星
✅ 4 攻撃の文字が動かない
✅ 5 ページ全体とCSP

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-SEC-001-Q2`"

    直したあと、報告してくれたお客さまに、返事を書きます。

    - 返事に入れるべきことを、挙げてください。
    - 「ほかのページにも、同じ書き方がないか」を探すには、どうしますか。

## Claudeと答え合わせしよう

```text
I01-SEC-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 外から来た文字は、表示するときに、埋め込む場所に合わせてエスケープする
    - リンクの行き先は、エスケープでは防げない。`http`・`https`だけを許す
    - CSPは二重の守り。エスケープの代わりにはしない
    - 報告を受けたら、再現 → 修正 → 確認 → 同じ書き方を探す → 報告者に伝える

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 「攻撃の文字が動かない」で、`onmouseover`の話が出る | `esc`で`"`もエスケープしたか（`quote=True`）。名前は2か所に埋め込まれている |
| 「ふつうの口コミ」の`&`が`&amp;amp;`になる | 同じ文字を2回エスケープしていないか |
| ブラウザで開くと、文字化けする | `<meta charset="utf-8">`を消していないか |
| 「リンクはhttpとhttpsだけ」で、`&amp;`の話が出る | 許したURLも、`esc`を通してから返したか（`&`は`&amp;`にする） |

!!! next "次のレベル"

    上級では、DOMを使ったXSS（JavaScriptの中で起きるもの）、CSPのnonceやハッシュ、Trusted Types、テンプレートやフレームワークを安全に使う決まりと、脆弱性の診断の進め方を学びます。
