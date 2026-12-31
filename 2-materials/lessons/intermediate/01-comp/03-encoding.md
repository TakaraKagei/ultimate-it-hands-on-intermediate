---
id: I01-COMP-003
title: 改行コードと文字コードの調査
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
  - title: "Python documentation：codecs（Standard Encodings）"
    url: "https://docs.python.org/3/library/codecs.html#standard-encodings"
  - title: "Python documentation：csv"
    url: "https://docs.python.org/3/library/csv.html"
  - title: "Microsoft Support：Opening CSV UTF-8 files correctly in Excel"
    url: "https://support.microsoft.com/en-us/office/opening-csv-utf-8-files-correctly-in-excel-8a935af5-3416-4edd-ba7e-3dfd2bc4a032"
  - title: "Git documentation：gitattributes"
    url: "https://git-scm.com/docs/gitattributes"
---

# 改行コードと文字コードの調査

## このページでできるようになること

- 改行コード（LF・CRLF・CR）の違いと、まざったときの困りごとを説明できる
- ファイルのバイトを見て、文字コードを推測する方法と、その限界を説明できる
- いろいろなCSVを調べてUTF-8にそろえ、相手に合わせた形で渡せる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `01-comp/03-encoding/exports/` | 最初からある（いろいろなところから出したCSVが5つ） |
| `01-comp/03-encoding/merge_naive.py` | 最初からある（全部UTF-8だと思ってまとめる。失敗する） |
| `01-comp/03-encoding/merge_csv.py` | 最初からある（調べてからまとめる） |
| `01-comp/03-encoding/textcheck.py` | 自分で作る（`I01-COMP-003-H1`） |

## 案件の場面

!!! case "Issue #17　「売上のCSVをまとめると、エラーになる・文字化けする」"

    **森店長より：**
    レジ・予約サイト・Excelで作った表など、いろいろなところから売上のCSVを出しています。1つにまとめたいのですが、山田さんのプログラムがエラーで止まりました。前に私がExcelで開いたときは、文字化けしたこともあります。

    **山田さん：** 全部UTF-8で読んだら、`UnicodeDecodeError`が出ました……。

    **北村さん：** CSVは「ただの文字のファイル」に見えるけれど、どの文字コードで書いたか、どの改行を使ったかは、ファイルの中に書いていない。まず、ファイルごとに調べよう。勝手に読み替えると、データを壊してしまうからね。

!!! info "初級の復習"

    文字コードと文字化けの仕組み、UTF-8の規則は、初級の「[文字コードと文字化け](https://takarakagei.github.io/ultimate-it-hands-on/beginner/01-comp/03-encoding/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    文字コードは、**暗号の対応表**のようなものです。ファイルの中には、数字（バイト）の並びしか入っていません。同じ数字の並びでも、どの対応表で読むかで、出てくる文字が変わります。間違った対応表で読むと、意味の分からない文字（文字化け）になったり、「この数字は表にない」と止まったり（`UnicodeDecodeError`）します。

    改行コードは、<strong>原稿用紙の「改行の印」</strong>です。お店によって、印が「↵」1つだったり、「←↓」の2つだったりします。印がまざった原稿を、1種類の印だと思って読むと、行の数がずれたり、行の最後に余計な印が残ったりします。

    **例えが合わないところ：** 本物の暗号には「どの表を使ったか」を書いておけますが、CSVには書く場所がありません（BOMという目印を先頭に付ける方法はあります）。だから、「この表で読めるかどうか」で推測するしかなく、推測は外れることがあります。

```mermaid
flowchart LR
  B["バイトの並び<br>93 FA 95 74"] --> C1["cp932の表で読む<br>日付"]
  B --> C2["UTF-8の表で読む<br>UnicodeDecodeError"]
  B --> C3["何も考えずに表示<br>文字化け"]
```

## 仕組みを知ろう

### 改行コード

| 名前 | バイト | 書き方 | おもに使うところ |
|---|---|---|---|
| LF | `0A` | `\n` | Linux・macOS・Gitのリポジトリの中 |
| CRLF | `0D 0A` | `\r\n` | Windows・メールやHTTPの決まり |
| CR | `0D` | `\r` | 昔のMac（いまはほとんど見ない） |

CRLFのファイルを、LFだけで行に分けると、行の最後に`\r`が残ります。手元で試すと、`int("1650\r")`は1650になりましたが、`"1650\r" == "1650"`は`False`でした。最後の列が商品名なら、`"ブレンド\r"`で探しても見つからない、という気づきにくい不具合になります。Pythonで`open()`するときは、ふつうは改行を`\n`にそろえて読んでくれます。ただし`csv`モジュールで読み書きするときは、`newline=""`を付けるようにと、公式ドキュメントに書かれています。

### 日本語でよく出会う文字コード

| 文字コード | 特徴 | 出会う場面 |
|---|---|---|
| UTF-8 | 世界中の文字を表せる。いまの標準 | Webのデータ・Linux・ほとんどのアプリ |
| UTF-8（BOMつき） | 先頭に`EF BB BF`の3バイト（BOM）が付く | WindowsのExcelで保存したCSV |
| cp932（Shift_JISの仲間） | Windowsの日本語。`①`や`～`のような文字も入っている | 古いレジ・業務システムが出すCSV |

Pythonには`shift_jis`と`cp932`の2つがあります。手元のPython 3.14で試すと、`①`・`髙`・`～`（全角のチルダ）は、`cp932`では書けて、`shift_jis`では書けませんでした。Windowsで作られたファイルは、`cp932`で読むのが安全です。

### 文字コードの推測

```mermaid
flowchart TD
  S["ファイルのバイト"] --> BOM{"先頭が<br>EF BB BF？"}
  BOM -->|"はい"| U8S["UTF-8（BOMつき）"]
  BOM -->|"いいえ"| U8{"UTF-8として<br>全部読める？"}
  U8 -->|"はい"| U["UTF-8"]
  U8 -->|"いいえ"| SJ{"cp932として<br>全部読める？"}
  SJ -->|"はい"| CP["cp932"]
  SJ -->|"いいえ"| UN["分からない<br>（まざっている・壊れている）"]
```

UTF-8には「この並びでなければならない」という厳しい規則があるので、日本語の入ったcp932のファイルは、たいていUTF-8としては読めません。だから「まずUTF-8で試す」のが、よく使われる順番です。ただし、これは**推測**です。英数字しかないファイルは、どの文字コードでも同じに見えますし、短いファイルでは外れることもあります。

### コマンドで調べる

```bash title="一般形"
file --mime-encoding ファイル   # ファイルの中身から、文字コードを推測して表示する
```

```bash
cd 01-comp/03-encoding
file --mime-encoding exports/*.csv
```

`file --mime-encoding ファイル`は、ファイルの中身から、文字コードを推測して表示するコマンドです。`exports/*.csv`は、`exports`の中の`.csv`で終わるファイル全部です。

```text
exports/broken.csv:         unknown-8bit
exports/excel_saved.csv:    utf-8
exports/mixed_newlines.csv: utf-8
exports/pos_export.csv:     unknown-8bit
exports/reserve_export.csv: utf-8
```

`file`コマンドは、cp932を「unknown-8bit（よく分からない8ビットの文字）」としか教えてくれませんでした。バイトをそのまま見るには`od -c`や`xxd`を使います。

```bash title="一般形"
head -c バイト数 ファイル   # ファイルの最初の何バイトかだけを出す
コマンド | od -c            # 受け取ったバイトを、1バイトずつ文字（読めないものは8進数）で表示する
```

```bash
head -c 32 exports/pos_export.csv | od -c
```

```text
0000000  223 372 225   t   , 217 244 225   i   , 220 224 227 312   , 213
0000020  340 212   z  \r  \n   2   0   2   7   -   0   3   -   0   1   ,
0000040
```

行の終わりに`\r  \n`（CRLF）が見えます。cp932だと分かれば、`iconv`で文字コードを変えられます。

```bash title="一般形"
iconv -f 元の文字コード -t 変えたい文字コード ファイル   # 文字コードを変えて出す
```

```bash
iconv -f CP932 -t UTF-8 exports/pos_export.csv | head -2
```

```text
日付,商品,数量,金額
2027-03-01,カフェラテ,3,1650
```

!!! info "現場では"

    - **受け取るとき**：相手のシステムの仕様書で、文字コードと改行コードを確かめる。分からなければ、サンプルのファイルをもらって調べる
    - **渡すとき**：相手がどう開くかに合わせる。Microsoftのサポートページには、BOMつきで保存したUTF-8のCSVなら、Excelでふつうに開ける、と書かれています
    - **Gitでは**：`.gitattributes`に`* text=auto eol=lf`のように書くと、リポジトリの中の改行をそろえられます。`git ls-files --eol`で、ファイルごとの改行を確かめられます

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>改行コード（Newline） | 行の終わりを表すバイト。LF・CRLF・CRがある |
| <span class="term-star">★</span>BOM（Byte Order Mark） | ファイルの先頭に付ける目印。UTF-8では`EF BB BF` |
| <span class="term-star">★</span>文字コードの推測（Encoding detection） | 読めるかどうかで、文字コードを推し量ること。外れることがある |
| ☆cp932 | Windowsの日本語の文字コード。Shift_JISに文字を足したもの |
| ☆`UnicodeDecodeError` | 選んだ文字コードの規則に合わないバイトがあったときのエラー |

!!! question "考えてみよう　`I01-COMP-003-Q1`"

    山田さんが、エラーを止めるために、こう書き換えようとしています。

    ```python
    open(path, encoding="utf-8", errors="ignore")
    ```

    - エラーは出なくなりますが、`pos_export.csv`は、どうなってしまいますか。
    - 「エラーを消す」のではなく、どうするのがよいですか。

## 自分で書いてみよう　`I01-COMP-003-H1`

まず、何も考えずにまとめると、どうなるかを見てみましょう。

```bash
python merge_naive.py
```

```text
（途中は省略）
UnicodeDecodeError: 'utf-8' codec can't decode byte 0x8b in position 73: invalid start byte
```

ファイルを調べる道具を作ります。

```mermaid
flowchart TD
  F["ファイルのバイト"] --> NL["newline_kind<br>CRLF・LF・CR・mixed・none"]
  F --> GE["guess_encoding<br>utf-8-sig・utf-8・cp932・unknown"]
  F --> BL["bad_lines<br>読めない行の番号"]
  GE --> TT["to_text<br>UTF-8の文字・LFにそろえる"]
  NL --> IN["inspect<br>1ファイル分の結果"]
  GE --> IN
  BL --> IN
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`textcheck.py`に、テキストファイルの文字コードと改行を調べる関数を書きます。

- `count_newlines`・`newline_kind`：改行（CRLF・LF・CR）を数え、どれが使われているかを返す
- `guess_encoding`・`bad_lines`：文字コードを推測し、読めない行を探す
- `to_text`：BOMを除き、改行を`\n`にそろえて、文字にする

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | バイトを数える・文字にする | `count_newlines`で改行を数える。`guess_encoding`・`bad_lines`で、その文字コードで読めるかを試す |
| 2 | `try`で、読めるかを確かめる | `guess_encoding`・`bad_lines`で、読めなかったときに次の候補へ進む |
| 3 | BOMと改行をそろえる | `guess_encoding`でBOMを見つけ、`to_text`でBOMを除いて改行をそろえる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. バイトを数える・文字にする

**目的：** ファイルの中身は、文字になる前のバイトの並びです。`count_newlines`は、その中の改行のバイト（`\r\n`・`\n`・`\r`）を数えます。`guess_encoding`・`bad_lines`は、バイトを文字コードで文字にしてみて、読めるかを調べます。

`b"..."`はバイトの並びです。`count(探すもの)`は、いくつあるかを数えます。文字列にも、バイトにも使えます。`decode(文字コード)`は、バイトを文字にします。読めないバイトがあると`UnicodeDecodeError`が出ます。

```pycon
>>> data = b"a\r\nb\nc\r"
>>> data.count(b"\r\n")
1
>>> data.count(b"\n")
2
>>> data.count(b"\r")
2
>>> "あいう".encode("utf-8")
b'\xe3\x81\x82\xe3\x81\x84\xe3\x81\x86'
>>> "あいう".encode("utf-8").decode("utf-8")
'あいう'
>>> "あいう".encode("cp932").decode("utf-8")
Traceback (most recent call last):
  ...
UnicodeDecodeError: 'utf-8' codec can't decode byte 0x82 in position 0: invalid start byte
```

`b"\r\n"`の中にも`b"\n"`と`b"\r"`が1つずつ入っているので、`\n`だけの数は「`\n`の数 − `\r\n`の数」です。

| 行 | すること | 設計では |
|---|---|---|
| `data.count(b"\r\n")`など | 改行のバイトを数える | `count_newlines` |
| `"あいう".encode("utf-8")` | 文字を、UTF-8のバイトにする | 試すためのデータを作る |
| `….decode("utf-8")` | バイトを、UTF-8として文字にする | `guess_encoding`・`bad_lines`で、読めるかを試す |
| `"あいう".encode("cp932").decode("utf-8")` | cp932のバイトをUTF-8で読むと、`UnicodeDecodeError`になる | 読めなければ、別の文字コードと分かる |

#### 2. `try`で、読めるかを確かめる

**目的：** 読めないバイトがあるとエラーで止まります。`guess_encoding`は「UTF-8で読めなければ、次にcp932を試す」ように、エラーを受け止めて次の候補へ進みます。`bad_lines`も、行ごとに読めるかを試します。

エラーが出たら`except`の中へ進みます。

```pycon
>>> try:
...     "あ".encode("cp932").decode("utf-8")
...     print("読めた")
... except UnicodeDecodeError:
...     print("読めなかった")
...
読めなかった
```

`guess_encoding`では、`except`の中で次の候補（cp932）を試します。

#### 3. BOMと改行をそろえる

**目的：** UTF-8のファイルには、先頭にBOMという印が付いていることがあります。`guess_encoding`は、BOMがあれば`utf-8-sig`と答えます。`to_text`は、BOMを除き、3種類の改行を`\n`にそろえます。

`"utf-8-sig"`で読むと、先頭のBOM（`b"\xef\xbb\xbf"`）を取り除きます。`startswith`は、バイトにも使えます。`splitlines()`は、どの改行でも行に分けます。

```pycon
>>> bom = b"\xef\xbb\xbf"
>>> with_bom = bom + "あ".encode("utf-8")
>>> with_bom.startswith(bom)
True
>>> with_bom.decode("utf-8")
'\ufeffあ'
>>> with_bom.decode("utf-8-sig")
'あ'
>>> "a\r\nb\rc".replace("\r\n", "\n").replace("\r", "\n")
'a\nb\nc'
>>> "a\r\nb\rc".replace("\r", "\n").replace("\r\n", "\n")
'a\n\nb\nc'
>>> b"a\r\nb\nc".splitlines()
[b'a', b'b', b'c']
```

改行をそろえる順番を逆にすると、`\r\n`が`\n\n`になり、空の行が1つ増えてしまいます。

| 行 | すること | 設計では |
|---|---|---|
| `with_bom.startswith(bom)` | 先頭がBOMかを調べる | `guess_encoding`で`utf-8-sig`と答える |
| `with_bom.decode("utf-8-sig")` | BOMを除いて読む（`utf-8`で読むと`\ufeff`が残る） | `to_text` |
| `.replace("\r\n", "\n").replace("\r", "\n")` | 先に`\r\n`、次に`\r`を`\n`にする | `to_text`で改行をそろえる |
| `b"a\r\nb\nc".splitlines()` | どの改行でも、行に分ける | 行数を数える |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `01-comp/03-encoding/textcheck.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 01-comp/03-encoding/textcheck.py
```

<!-- design:01-comp/03-encoding/textcheck.py -->
**`01-comp/03-encoding/textcheck.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`from pathlib import Path`を書き、`BOM = b"\xef\xbb\xbf"`を決めます。
2. 次の関数を、**中身を自分で考えて**書きます。引数の`data`は、ファイルを`read_bytes()`で読んだ**バイト**です。

    | 関数 | すること |
    |---|---|
    | `count_newlines(data)` | `{"CRLF": …, "LF": …, "CR": …}`を返す。CRLFの中のLF・CRは、LF・CRとして数えない |
    | `newline_kind(data)` | 使われている改行が1種類ならその名前、2種類以上なら`"mixed"`、なければ`"none"` |
    | `guess_encoding(data)` | 上の図の順で、`"utf-8-sig"`・`"utf-8"`・`"cp932"`・`"unknown"`のどれかを返す |
    | `bad_lines(data, encoding)` | `b"\n"`で行に分け、その文字コードで読めない行の番号（1から）のリストを返す |
    | `to_text(data)` | 推測した文字コードで読み、BOMを除き、改行を`\n`にそろえた文字を返す。`"unknown"`なら`ValueError` |
    | `inspect(path)` | `{"file": ファイル名, "encoding", "newline", "lines": 行数, "bad_utf8_lines": UTF-8で読めない行}`を返す |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="01-comp/03-encoding/textcheck.py（ファイル全体の形）"
"""ファイルの文字コードと改行コードを調べる道具。"""

from pathlib import Path

BOM = b"\xef\xbb\xbf"


def count_newlines(data: bytes) -> dict:
    """CRLF・LF だけ・CR だけ、の数を数える。"""
    ...  # 自分で書く


def newline_kind(data: bytes) -> str:
    """"CRLF"・"LF"・"CR"・"mixed"（まざっている）・"none"（改行がない）のどれか。"""
    ...  # 自分で書く


def guess_encoding(data: bytes) -> str:
    """"utf-8-sig"（BOMつき）・"utf-8"・"cp932"・"unknown" のどれか。"""
    ...  # 自分で書く


def bad_lines(data: bytes, encoding: str) -> list[int]:
    """その文字コードで読めない行の番号（1から）を返す。"""
    ...  # 自分で書く


def to_text(data: bytes) -> str:
    """推測した文字コードで読み、BOMを除き、改行を LF にそろえる。分からなければ ValueError。"""
    ...  # 自分で書く


def inspect(path) -> dict:
    """1つのファイルを調べた結果をまとめる。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 「読めるか」は、`data.decode(encoding)`を`try`で囲み、`UnicodeDecodeError`が出るかで確かめる
- `"utf-8-sig"`で読むと、先頭のBOMを取り除いてくれる
- 改行は、先に`"\r\n"`を`"\n"`にしてから、残った`"\r"`を`"\n"`にする（順番が逆だと、行が増える）
- 行数は、読めたら文字にしてから`splitlines()`で数える。読めなければ、バイトのまま`splitlines()`で数える
<!-- /design -->

```bash
cd 01-comp/03-encoding
python merge_csv.py
```

```text
ファイル                   文字コード      改行       行数  UTF-8で読めない行
broken.csv             unknown    LF        4  [3]
excel_saved.csv        utf-8-sig  CRLF      3
mixed_newlines.csv     utf-8      mixed     3
pos_export.csv         cp932      CRLF      5  [1, 2, 3, 4, 5]
reserve_export.csv     utf-8      LF        3

merged.csv に 10 行を書きました（BOMつきUTF-8・CRLF）
```

`broken.csv`は、UTF-8のファイルの3行目だけが、cp932で書かれていました（ほかのファイルからコピーして貼ったため）。どちらの文字コードでも全部は読めないので、まとめずに残しました。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-COMP-003-H1
```

```text
✅ 1 改行を数える
✅ 2 文字コードを推測する
✅ 3 読めない行を見つける
✅ 4 UTF8とLFにそろえる
✅ 5 exportsフォルダを調べる

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-COMP-003-Q2`"

    - `broken.csv`は、どう直すのがよいですか。プログラムで自動で直してよいでしょうか。
    - これからは、毎日このまとめを動かします。同じ困りごとが起きないように、レジ・予約サイト・森店長と、何を決めておきますか。

## Claudeと答え合わせしよう

```text
I01-COMP-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ファイルの中はバイトだけ。文字コードも改行コードも、ファイルには書いていない
    - 推測は「BOM → UTF-8 → cp932」の順で、読めるかどうかで行う。推測は外れることがある
    - 読めないときは、エラーを消さずに、どの行がおかしいかを調べる
    - 受け取る形・渡す形は、相手と決めておく

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 1行目の最初の列名が`'\ufeff日付'`になる | BOMつきのファイルを`utf-8`で読んでいないか。`utf-8-sig`で読む |
| 最後の列の値が、見た目は同じなのに一致しない | CRLFのファイルを、LFだけで分けて、`\r`が残っていないか（`repr()`で表示すると見える） |
| `to_text`で、空の行が増える | `"\r"`を先に置き換えていないか |
| `①`や`～`のところで`UnicodeDecodeError` | `shift_jis`ではなく`cp932`で読んでいるか |

## 片付け

`merge_csv.py`が作った`merged.csv`は、消してかまいません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
rm 01-comp/03-encoding/merged.csv
```

!!! next "次のレベル"

    上級では、Unicodeの正規化（見た目が同じでも、違う文字になっている問題）、データの取り込みのときの検証の仕組み、文字コードの決まりを仕様書に書く方法を学びます。
