---
id: I01-SEC-002
title: 公開鍵暗号とSSH
level: 中級
area: セキュリティ
required: true
time_min: 100
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  openssh: "10.2p1"
sources:
  - title: "OpenBSD manual：ssh-keygen(1)"
    url: "https://man.openbsd.org/ssh-keygen"
  - title: "OpenBSD manual：ssh_config(5)"
    url: "https://man.openbsd.org/ssh_config"
  - title: "OpenBSD manual：sshd(8)（AUTHORIZED_KEYS FILE FORMAT・SSH_KNOWN_HOSTS FILE FORMAT）"
    url: "https://man.openbsd.org/sshd"
  - title: "GitHub Docs：GitHub's SSH key fingerprints"
    url: "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints"
---

# 公開鍵暗号とSSH

## このページでできるようになること

- 秘密鍵と公開鍵の役割を、署名と検証の流れで説明できる
- SSHが「サーバーが本物か」と「ログインする人が本物か」を、どう確かめるかを説明できる
- 鍵の指紋を計算し、サーバーの鍵が変わったことに気づける
- ログインを許す鍵の一覧を点検し、安全なSSHの設定を書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/02-ssh/keys/` | 最初からある（練習用の**公開鍵**と、known_hosts・authorized_keys） |
| `11-sec/02-ssh/ssh_tools.py` | 自分で作る（`I01-SEC-002-H1`） |
| `11-sec/02-ssh/config` | 自分で作る（`I01-SEC-002-H1`） |

## 案件の場面

!!! case "Issue #88　本番サーバーへのSSHを整理する"

    **北村さんより：**
    予約システムの本番サーバー（`203.0.113.10`の2222番）に、`deploy`ユーザーでSSHしています。点検したら、気になることが2つありました。

    1. サーバーの`authorized_keys`に、先月辞めた佐藤さんの鍵が、まだ残っていた。だれのか分からない鍵もある
    2. 今朝つなごうとしたら、`WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!`と出た。サーバーを作り直した覚えはない

    **山田さん：** 2つ目、とりあえず`known_hosts`の行を消せば、つながりますよね？

    **北村さん：** それは絶対にだめ。だれかがなりすましているかもしれない。まず、鍵がどう使われているかを理解して、確かめる道具を作ろう。

!!! info "初級の復習"

    暗号化・ハッシュ・公開鍵の考え方は、初級の「[暗号化とハッシュ](https://takarakagei.github.io/ultimate-it-hands-on/beginner/11-sec/02-crypto/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    秘密鍵は、自分だけが持つ**はんこ**です。公開鍵は、そのはんこの**印影の見本**で、だれに配ってもかまいません。
    書類にはんこを押す（**署名**）のは、はんこを持つ本人だけができます。受け取った人は、見本と見比べて（**検証**）、本人が押したもので、書類が書きかえられていないことを確かめます。
    SSHでは、これを**両方向**でします。サーバーは自分のはんこで「本物のサーバーです」と示し、こちらは`known_hosts`（見本の帳面）と見比べます。こちらは自分のはんこで「山田です」と示し、サーバーは`authorized_keys`（入館を許す人の見本の帳面）と見比べます。

    **例えが合わないところ：** 本物の印影は、見ればまねできることがありますが、公開鍵から秘密鍵を計算することは、今の計算機では現実的にできません。また、はんこは貸し借りできますが、秘密鍵は**絶対に**人に渡しません。

```mermaid
sequenceDiagram
  participant Y as 山田さんのPC
  participant S as 本番サーバー
  Y->>S: つなぎたい
  S->>Y: サーバーの公開鍵と、サーバーの秘密鍵での署名
  Y->>Y: known_hosts と見比べる（違えば警告して止まる）
  Y->>S: 山田さんの秘密鍵での署名
  S->>S: authorized_keys の公開鍵で検証（なければ拒否）
  S->>Y: ログインできた
```

## 仕組みを知ろう

### 2つの帳面

| ファイル | どこにある | 中身 | 確かめること |
|---|---|---|---|
| `known_hosts` | 自分のPC（`~/.ssh/`） | つないだことのあるサーバーの公開鍵 | サーバーが本物か |
| `authorized_keys` | サーバー（ログインするユーザーの`~/.ssh/`） | ログインを許す人の公開鍵 | ログインする人が本物か |

### 指紋（フィンガープリント）

公開鍵は長いので、人が見比べるときは、**指紋**を使います。指紋は、公開鍵のデータをSHA-256でハッシュにして、base64で書いたものです。

```mermaid
flowchart LR
  L["ssh-ed25519 AAAAC3Nza… prod-host"] --> B["base64 を戻す<br>（鍵のバイト列）"]
  B --> H["SHA-256"]
  H --> F["base64（最後の = を取る）<br>SHA256:+f10Uinjh…"]
```

初めてつなぐときは、SSHが指紋を見せて、「つないでよいか」を聞きます。そのとき、サーバーの管理者から別の方法（社内の文書など）で教えてもらった指紋と見比べます。GitHubのように、公式ドキュメントで指紋を公開しているサービスもあります。

### 鍵が変わったと言われたら

`REMOTE HOST IDENTIFICATION HAS CHANGED`は、「前と違う鍵のサーバーが応えた」という意味です。サーバーを作り直したなど理由があることもありますが、**だれかが間に入っている**（中間者攻撃）こともあります。

```mermaid
flowchart TD
  W["鍵が変わったという警告"] --> Q{"管理者に聞く：<br>サーバーの鍵を変えた？"}
  Q -->|"変えた"| C["新しい指紋を、別の方法で教えてもらい、<br>見比べてから known_hosts を直す"]
  Q -->|"変えていない・分からない"| X["つながない<br>ネットワークの担当・セキュリティの担当に報告"]
```

!!! info "現場では"

    人が辞めたり、PCをなくしたりしたら、その人の鍵を`authorized_keys`からすぐ消します。だれの鍵か分かるように、コメントに名前を入れる決まりにします。人数が多い現場では、1人ずつの鍵を配る代わりに、SSHの証明書や、クラウドのサービス（AWS Systems Manager Session Managerなど）を使い、鍵の管理を減らすこともあります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>秘密鍵 / 公開鍵 | 自分だけが持つ鍵 / 配ってよい鍵。秘密鍵で署名し、公開鍵で検証する |
| <span class="term-star">★</span>署名と検証 | 秘密鍵で「本人が作り、書きかえられていない」印を付けること / それを公開鍵で確かめること |
| <span class="term-star">★</span>指紋（Fingerprint） | 公開鍵をハッシュにした、短い見分け用の文字 |
| <span class="term-star">★</span>中間者攻撃（Man-in-the-middle attack） | 通信の間に入って、相手になりすましたり、盗み見たりする攻撃 |
| ☆known_hosts | つないだことのあるサーバーの公開鍵を覚えておくファイル |
| ☆authorized_keys | ログインを許す人の公開鍵を並べたファイル |

!!! question "考えてみよう　`I01-SEC-002-Q1`"

    山田さんは「`known_hosts`の行を消せば、つながりますよね？」と言いました。

    - 行を消すと、次につなぐとき、何が起きますか。なぜ危ないのですか。
    - 佐藤さんの鍵が`authorized_keys`に残っていると、どんな危険がありますか。佐藤さんを疑う話ではなく、仕組みとして考えてください。

## 動かしてみよう：鍵を作って、署名する

サーバーがなくても、署名と検証は手元で試せます。作る鍵は練習用で、終わったら消します。

```bash title="一般形"
ssh-keygen -t ed25519 -C "コメント" -f 鍵のファイル -N "パスフレーズ"   # 鍵の組を作る（公開鍵は「鍵のファイル.pub」）
ssh-keygen -lf 公開鍵のファイル                                       # 鍵の指紋を表示する
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/11-sec/02-ssh
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
ssh-keygen -t ed25519 -C "yamada@komorebi" -f ./practice_key -N ""
ssh-keygen -lf practice_key.pub
```

```text
Generating public/private ed25519 key pair.
Your identification has been saved in ./practice_key
Your public key has been saved in ./practice_key.pub
...
256 SHA256:hY+HuxFYwzReFb7livfJiAhwbsodzvQKwvwPGrYZWMI yamada@komorebi (ED25519)
```

（指紋は、鍵を作るたびに変わります。）`ls -l`で見ると、秘密鍵（`practice_key`）は自分だけが読める`-rw-------`、公開鍵は`-rw-r--r--`になっています。本物の鍵を作るときは、`-N ""`を使わず、パスフレーズを付けます。

次に、価格表に署名します。

```bash title="一般形"
ssh-keygen -Y sign -f 秘密鍵 -n file ファイル                               # 署名する（「ファイル.sig」ができる）
ssh-keygen -Y verify -f 一覧 -I 名前 -n file -s 署名のファイル < ファイル   # 署名が正しいか確かめる
cut -d'区切り' -f番号,番号 ファイル                                         # 区切りで分けた、その番号の部分だけを取り出す
$(コマンド)                                                                 # コマンドの出力を、その場所に入れる
```

```bash
printf 'ブレンド 450\nカフェラテ 550\n' > prices.txt
ssh-keygen -Y sign -f practice_key -n file prices.txt
echo "yamada@komorebi $(cut -d' ' -f1,2 practice_key.pub)" > allowed_signers
ssh-keygen -Y verify -f allowed_signers -I yamada@komorebi -n file -s prices.txt.sig < prices.txt
```

4行で、署名して検証するまでを行います。

| 行 | すること |
|---|---|
| `printf … > prices.txt` | 価格表のファイルを作る |
| `ssh-keygen -Y sign -f 秘密鍵 -n file ファイル` | 秘密鍵でファイルに署名し、`prices.txt.sig`を作る。`-n file`は、署名の用途の名前 |
| `echo "名前 $(cut -d' ' -f1,2 公開鍵)" > allowed_signers` | 「この名前の人の公開鍵はこれ」という一覧を作る。`cut -d' ' -f1,2`は、空白で区切った1つめと2つめ（鍵の種類と中身）を取り出す |
| `ssh-keygen -Y verify -f 一覧 -I 名前 -n file -s 署名 < ファイル` | 一覧の公開鍵で、署名が正しいか確かめる |

```text
Signing file prices.txt
Write signature to prices.txt.sig
Good "file" signature for yamada@komorebi with ED25519 key SHA256:hY+HuxFYwzReFb7livfJiAhwbsodzvQKwvwPGrYZWMI
```

価格表を1文字書きかえてから、もう一度検証します。

```bash
printf 'ブレンド 450\nカフェラテ 55\n' > prices.txt
ssh-keygen -Y verify -f allowed_signers -I yamada@komorebi -n file -s prices.txt.sig < prices.txt
```

```text
Signature verification failed: incorrect signature
Could not verify signature.
```

書きかえは、すぐに分かりました。Gitのコミットへの署名も、同じ仕組みで使えます。

### SSHでつなぐと、どうなるか

教材を作るときに、自分のパソコンの中だけ（`127.0.0.1`）でSSHサーバーを動かして確かめた結果です。初めてつなぐときは、こう聞かれます。

```text
The authenticity of host '[127.0.0.1]:22022 ([127.0.0.1]:22022)' can't be established.
ED25519 key fingerprint is: SHA256:B0kmSOoFqvhFLbIcN/MrUcAiAckIOTu5bhR2wd9DWOM
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?
```

サーバーの鍵を別のものに変えてからつなぐと、こう止められました。

```text
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
IT IS POSSIBLE THAT SOMEONE IS DOING SOMETHING NASTY!
Someone could be eavesdropping on you right now (man-in-the-middle attack)!
It is also possible that a host key has just been changed.
...
Host key verification failed.
```

`authorized_keys`にない鍵でログインしようとすると、`Permission denied (publickey).`で拒否されました。

## 自分で書いてみよう　`I01-SEC-002-H1`

北村さんの2つの気になることを確かめる道具と、本番サーバーにつなぐための安全な設定を作ります。

```mermaid
flowchart TD
  P["parse_public_key<br>種類・バイト列・コメント"] --> F["fingerprint<br>SHA256:…"]
  P --> C["check_host<br>known / changed / unknown"]
  F --> A["audit_authorized_keys<br>使わせない鍵・名前なし・重複"]
  CFG["config<br>komorebi-prod の設定"] --> G["ssh -G で確かめる"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`ssh_tools.py`に、SSHの鍵を調べる関数を書きます。

- `parse_public_key`・`fingerprint`：公開鍵の1行を、種類・鍵のバイト列・コメントに分ける／`SHA256:…`の指紋を作る
- `check_host`：known_hostsで、サーバーの鍵が前と同じか（変わっていないか）を調べる
- `audit_authorized_keys`：authorized_keysの中の、読めない鍵・無効にした鍵・コメントのない鍵・重なった鍵を見つける

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | base64 | `parse_public_key`で、公開鍵の真ん中の文字をバイト列に戻す |
| 2 | 例外を言いかえる | `parse_public_key`で、base64が壊れているときに分かりやすい`ValueError`にする |
| 3 | 1つだけのタプルを受け取る・行を分ける | `parse_public_key`で、鍵のバイト列の中の長さを読み、1行を3つに分ける。`check_host`で、飛ばす行を見分ける |
| 4 | 指紋の形 | `fingerprint` |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. base64

**目的：** 公開鍵の1行`ssh-ed25519 AAAAC3Nza… sato@laptop`の真ん中の長い文字は、鍵のバイト列をbase64で文字にしたものです。`parse_public_key`は、これをバイト列に戻します。壊れた文字が入っていたら、エラーにします。

バイトを、英数字と`+`・`/`・`=`だけの文字にする書き方です。公開鍵の真ん中の長い文字が、これです。`base64.b64encode(バイト列)`で、base64の文字（のバイト列）にし、`base64.b64decode(文字, validate=True)`で元に戻します。壊れた文字があると`binascii.Error`を起こします。

```pycon
>>> import base64, binascii
>>> base64.b64encode(b"\x00\x00\x00\x0bssh-ed25519")
b'AAAAC3NzaC1lZDI1NTE5'
>>> base64.b64decode("AAAAC3NzaC1lZDI1NTE5")
b'\x00\x00\x00\x0bssh-ed25519'
>>> try:
...     base64.b64decode("AAA!", validate=True)
... except binascii.Error as e:
...     print("壊れている：", e)
...
壊れている： Only base64 data is allowed
```

| 行 | すること |
|---|---|
| `base64.b64encode(b"\x00\x00\x00\x0bssh-ed25519")` | バイト列を、base64の文字にする。公開鍵の先頭の`AAAAC3NzaC1lZDI1NTE5`と同じ |
| `base64.b64decode("AAAAC3NzaC1lZDI1NTE5")` | 元のバイト列に戻す。先頭4バイトが長さ11、そのあとが`ssh-ed25519` |
| `base64.b64decode("AAA!", validate=True)` | `!`はbase64の文字ではないので、`binascii.Error`になる |

#### 2. 例外を言いかえる

**目的：** base64が壊れているときに出る`binascii.Error`は、何がおかしいのか分かりにくいエラーです。`parse_public_key`は、それを受け止めて、「base64の部分が壊れています」という`ValueError`に言いかえます。

`except`の中で`raise ValueError(...) from None`と書くと、元のエラーの表示を隠して、分かりやすいエラーだけを見せられます。

```pycon
>>> def parse(text):
...     try:
...         return base64.b64decode(text, validate=True)
...     except binascii.Error:
...         raise ValueError("base64 の部分が壊れています") from None
...
>>> parse("AAA!")
Traceback (most recent call last):
  ...
ValueError: base64 の部分が壊れています
```

#### 3. 1つだけのタプルを受け取る・行を分ける

**目的：** 鍵のバイト列の先頭は、「種類の名前の長さ（4バイト）＋種類の名前」です。`parse_public_key`は、その長さを読んで、行の種類と同じかを確かめます。また、1行を3つに分けるとき、コメントの中の空白では切りません。`check_host`は、`#`や縦線で始まる行を飛ばします。

`struct.unpack`は、1つでもタプルで返すので、`(length,) =`と書いて中身を取り出します。`split(maxsplit=2)`は、空白で2回だけ分けるので、3つめのコメントに空白があってもまとまります。`startswith`には、タプルで「どれかで始まるか」を渡せます。

```pycon
>>> import struct
>>> (length,) = struct.unpack(">I", b"\x00\x00\x00\x0b")
>>> length
11
>>> "ssh-ed25519 AAAA sato laptop 2027".split(maxsplit=2)
['ssh-ed25519', 'AAAA', 'sato laptop 2027']
>>> "|1|abc".startswith(("#", "|"))
True
```

| 行 | すること |
|---|---|
| `(length,) = struct.unpack(">I", …)` | 4バイトを数にする。1つだけでもタプルで返るので、`(length,)`で中身を受け取る |
| `….split(maxsplit=2)` | 空白で2回だけ分ける。コメントの`sato laptop 2027`が1つにまとまる |
| `….startswith(("#", "縦線"))` | `#`か縦線のどちらかで始まれば`True`（`check_host`で飛ばす行） |

#### 4. 指紋の形

**目的：** `fingerprint`は、`ssh-keygen -lf`が表示する`SHA256:…`と同じ指紋を作ります。鍵のバイト列のSHA-256をbase64にして、最後の`=`を取ります。

`hashlib.sha256(バイト).digest()`は、32バイトのハッシュです。これをbase64にして、最後の`=`を取ったものが、`ssh-keygen -lf`の`SHA256:…`の部分です。`decode()`でバイトを文字にします。

```pycon
>>> import hashlib
>>> digest = hashlib.sha256(b"key").digest()
>>> len(digest)
32
>>> base64.b64encode(digest).decode().rstrip("=")
'LHDhK3oGRvkiefQnx7OOczTY5Tic/xZ6HcMOc/gmtoM'
```

| 行 | すること |
|---|---|
| `hashlib.sha256(b"key").digest()` | 32バイトのハッシュ（文字ではなくバイト列） |
| `base64.b64encode(digest)` | base64の文字（のバイト列）にする |
| `.decode().rstrip("=")` | 文字にして、最後の`=`を取る。`fingerprint`は、前に`SHA256:`を付ける |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `11-sec/02-ssh/ssh_tools.py`
- `11-sec/02-ssh/config`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 11-sec/02-ssh/ssh_tools.py 11-sec/02-ssh/config
```

<!-- design:11-sec/02-ssh/ssh_tools.py -->
**`11-sec/02-ssh/ssh_tools.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。`base64`・`binascii`・`hashlib`・`struct`・`Path`を使います。
2. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `parse_public_key(line)` | 「種類 base64 コメント」の1行を、`(種類, 鍵のバイト列, コメント)`にする。コメントがなければ空の文字列。形が違う・base64が壊れている・**鍵のバイト列の中の種類**が行の種類と違うときは`ValueError` |
    | `fingerprint(line)` | 鍵のバイト列をSHA-256でハッシュにし、base64にして最後の`=`を取り、前に`SHA256:`を付けて返す |
    | `check_host(known_hosts, host, key_line)` | known_hostsの各行（「ホスト名,ホスト名 種類 base64」）のうち、`host`を含み、種類が同じ行を探す。同じ鍵があれば`"known"`、違う鍵しかなければ`"changed"`、なければ`"unknown"`。`#`の行と、縦線（パイプ）で始まる行（ホスト名をハッシュにして隠した行）は見ない |
    | `audit_authorized_keys(text, revoked)` | 各行を調べ、「N行目：…」の文のリストを返す。読めない行、指紋が`revoked`にある鍵（文にコメントを入れる）、コメントがない鍵、前の行と同じ鍵（「M行目と同じ鍵です」）を見つける。`#`の行と空の行は飛ばす |

3. `if __name__ == "__main__":`の中で、2つのことを表示します。1つ目は、`keys/`の2つのサーバーの鍵を、`[203.0.113.10]:2222`として`check_host`にかけた結果です。2つ目は、`authorized_keys`の点検の結果です（`revoked_sato.pub`の指紋を使わせない）。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="11-sec/02-ssh/ssh_tools.py（ファイル全体の形）"
"""SSHの公開鍵・known_hosts・authorized_keys を調べる道具。"""

import base64
import binascii
import hashlib
import struct
from pathlib import Path


def parse_public_key(line: str) -> tuple[str, bytes, str]:
    """「種類 base64 コメント」の1行を、(種類, 鍵のバイト列, コメント) にする。"""
    ...  # 自分で書く


def fingerprint(line: str) -> str:
    """ssh-keygen -lf と同じ形の指紋（SHA256:…）を返す。"""
    ...  # 自分で書く


def check_host(known_hosts: str, host: str, key_line: str) -> str:
    """サーバーの鍵を known_hosts と比べ、"known"・"changed"・"unknown" のどれかを返す。"""
    ...  # 自分で書く


def audit_authorized_keys(text: str, revoked: list[str]) -> list[str]:
    """authorized_keys の問題を、「N行目：…」の文のリストで返す。"""
    ...  # 自分で書く


if __name__ == "__main__":
    keys = Path("keys")
    known = (keys / "known_hosts").read_text(encoding="utf-8")
    for name in ("host_key_today.pub", "host_key_suspicious.pub"):
        line = (keys / name).read_text(encoding="utf-8")
        print(f"{name}：{fingerprint(line)} → {check_host(known, '[203.0.113.10]:2222', line)}")
    revoked = [fingerprint((keys / "revoked_sato.pub").read_text(encoding="utf-8"))]
    for problem in audit_authorized_keys((keys / "authorized_keys").read_text(encoding="utf-8"), revoked):
        print(problem)
```

**書き方のヒント**

- 鍵のバイト列は、「4バイトの長さ＋種類の名前」から始まる。`struct.unpack(">I", blob[:4])`で長さが取れる
- `base64.b64decode(文字, validate=True)`は、壊れていると`binascii.Error`になる
- 行は`split(maxsplit=2)`で分けると、コメントに空白があっても1つにまとまる
<!-- /design -->

SSHの設定ファイル（`config`）は、次の形です。`Host`の行から次の`Host`の行までが、1つのまとまりです。

```text title="一般形"
# コメント
Host 短い名前
    設定の名前 値
    設定の名前 値
```

<!-- design:11-sec/02-ssh/config -->
**`11-sec/02-ssh/config`の設計**

`ssh komorebi-prod`だけで本番サーバーにつなげる設定を、**自分で考えて**書きます。各設定の上に、理由をコメント（`#`）で書きます。

| 設定 | 値 | 理由 |
|---|---|---|
| `Host` | `komorebi-prod` | 短い名前でつなぐ |
| `HostName`・`User`・`Port` | `203.0.113.10`・`deploy`・`2222` | |
| `IdentityFile` | `~/.ssh/id_komorebi` | この案件用の鍵 |
| `IdentitiesOnly` | `yes` | ほかの鍵を順に試さない |
| `PasswordAuthentication` | `no` | パスワードでのログインを使わない |
| `StrictHostKeyChecking` | `yes` | 知らないサーバーの鍵を、確かめずに受け入れない |
<!-- /design -->

```bash title="一般形"
ssh 短い名前                       # config の設定を使って、サーバーにつなぐ
ssh -G -F 設定のファイル 短い名前  # つながずに、実際に使われる設定を表示する
```

```bash
cd 11-sec/02-ssh
python ssh_tools.py
ssh -G -F config komorebi-prod | grep -E "^(hostname|user|port|identitiesonly) "
```

```text
host_key_today.pub：SHA256:+f10UinjhDjV6GSMeGmrX+HMRN9R/ZW5+YWYOiU4jTo → known
host_key_suspicious.pub：SHA256:evW6D2Ek/2zHCVLijL5niZ60s3HwiuzplUlZk54FqUI → changed
4行目：使わせない鍵が残っています（sato-retired@komorebi）
5行目：コメントがなく、だれの鍵か分かりません（SHA256:8aVmlW1rkWQqqnGMKj22WoGsaYY0Sxy/ql8klmVB6Mw）
7行目：2行目と同じ鍵です
user deploy
hostname 203.0.113.10
port 2222
identitiesonly yes
```

`ssh -G`は、実際にはつながずに、「この名前でつなぐと、どの設定が使われるか」を表示します。`ssh-keygen -lf keys/host_key_today.pub`の指紋とも、見比べてみましょう。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-SEC-002-H1
```

```text
✅ 1 公開鍵を読む
✅ 2 指紋を計算する
✅ 3 サーバーの鍵を確かめる
✅ 4 ログインを許す鍵の点検
✅ 5 SSHの設定ファイル

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-SEC-002-Q2`"

    今朝の警告について、サーバーの管理会社に問い合わせたら、「昨夜、OSを入れ直したので、サーバーの鍵が変わりました。新しい指紋は`SHA256:+f10UinjhDjV6GSMeGmrX+HMRN9R/ZW5+YWYOiU4jTo`です」と、チャットで返事が来ました。

    - この返事を信じて`known_hosts`を直してよいですか。確かめる方法はありますか。
    - 「警告が出たら、どうするか」を、チームの手順として3〜4行で書いてください。

## Claudeと答え合わせしよう

```text
I01-SEC-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 秘密鍵で署名し、公開鍵で検証する。秘密鍵は人に渡さず、パスフレーズを付ける
    - SSHは、サーバー（known_hosts）とログインする人（authorized_keys）の両方を、鍵で確かめる
    - 鍵が変わったという警告は、理由が確かめられるまでつながない。指紋は別の方法で見比べる
    - ログインを許す鍵は、だれのものか分かるようにし、要らなくなったらすぐ消す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 指紋の最後に`=`が付く | base64の最後の`=`を取ったか |
| `check_host`で`komorebi-prod`が見つからない | ホスト名の部分を`,`で分けて探したか |
| `authorized_keys`の点検で、問題が多すぎる | `#`の行と空の行を飛ばしたか |
| `ssh -G`で`Bad configuration option` | 設定の名前のつづり（`IdentitiesOnly`など）を確かめる |

## 片付け

練習で作った`practice_key`・`practice_key.pub`・`prices.txt`・`prices.txt.sig`・`allowed_signers`を消します。練習用の秘密鍵は、ほかの用途に使いません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/11-sec/02-ssh
rm practice_key practice_key.pub prices.txt prices.txt.sig allowed_signers
```

!!! next "次のレベル"

    上級では、SSHの証明書（鍵に有効期限と権限を付ける）、踏み台サーバー（ProxyJump）、ハードウェアの鍵（FIDO2）、TLSの証明書のしくみを学びます。
