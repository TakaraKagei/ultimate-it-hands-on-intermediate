---
id: I01-OS-002
title: ユーザーと権限の設計
level: 中級
area: OSとLinux
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "man7.org：chmod(1)"
    url: "https://man7.org/linux/man-pages/man1/chmod.1.html"
  - title: "man7.org：inode(7)（ファイルの種類と権限のビット）"
    url: "https://man7.org/linux/man-pages/man7/inode.7.html"
  - title: "man7.org：path_resolution(7)（権限の確かめ方）"
    url: "https://man7.org/linux/man-pages/man7/path_resolution.7.html"
  - title: "man7.org：useradd(8)"
    url: "https://man7.org/linux/man-pages/man8/useradd.8.html"
---

# ユーザーと権限の設計

## このページでできるようになること

- 所有者・グループ・その他のうち、どれが当てはまるかを判断できる
- フォルダの`r`・`w`・`x`が、それぞれ何を許すのかを説明できる
- 「誰が、何をできるべきか」から、ユーザー・グループ・数字の権限を設計し、確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `02-os/02-permissions/users.json` | 最初からある（ユーザーと、入っているグループ） |
| `02-os/02-permissions/shared.json` | 最初からある（いまの共有フォルダの権限。問題がある） |
| `02-os/02-permissions/requirements.json` | 最初からある（誰が何をできるべきか） |
| `02-os/02-permissions/try_check.py` | 最初からある（設計が決めたとおりかを表にする） |
| `02-os/02-permissions/perm.py`、`shared_fixed.json` | 自分で作る（`I01-OS-002-H1`） |

## 案件の場面

!!! case "Issue #24　「共有フォルダの売上を、スタッフ全員が見られる」"

    **森店長より：**
    お店のサーバーの共有フォルダ`/srv/komorebi`に、売上・メニュー・ログ・設定を置いています。昨日、アルバイトの子が「売上のファイルが開けました」と言っていました。経理の鈴木さんと私だけが見られるようにしたいです。

    **北村さん：** とりあえず`chmod 777`で何でも開くようにしてあったんだ。ほかにも、設定ファイルの秘密の値が誰でも読めたり、アプリがログを書けなかったりする。まず「誰が、何をできるべきか」を表にしよう。それを満たす、いちばん狭い権限を設計して、本番で`chmod`する前に、確かめよう。

!!! info "初級の復習"

    `r`・`w`・`x`と、所有者・グループ・その他、`chmod`と`sudo`は、初級の「[権限とユーザー](https://takarakagei.github.io/ultimate-it-hands-on/beginner/02-os/03-permissions/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    共有フォルダは、**お店のバックヤード**です。

    - **所有者**は、その棚の担当者。**グループ**は、同じ係（経理係・開発係）の人たち。**その他**は、それ以外の全員です
    - 入り口のドアは、まず「担当者か？」を見て、担当者なら担当者のルールだけで決めます。担当者でなければ「係の人か？」を見て、それも違えば「その他」のルールを使います。**当てはまるのは、いつも1つだけ**です
    - フォルダの`x`は「部屋に入れる鍵」、`r`は「部屋の中の棚の一覧表を見られる」、`w`は「棚に物を置いたり、捨てたりできる」です

    **例えが合わないところ：** 本物の部屋なら、担当者は係のルールも使えそうです。でもLinuxでは、所有者は、グループの権限がどんなに広くても、所有者の権限しか使えません。

```mermaid
flowchart TD
  U["yamada が<br>sales/2027-03.csv を読みたい"] --> P{"途中のフォルダ全部に<br>x（入る鍵）がある？"}
  P -->|"ない"| NO["できない"]
  P -->|"ある"| O{"ファイルの所有者？"}
  O -->|"はい"| OB["所有者の3ビットだけを見る"]
  O -->|"いいえ"| G{"ファイルのグループに<br>入っている？"}
  G -->|"はい"| GB["グループの3ビットだけを見る"]
  G -->|"いいえ"| OT["その他の3ビットを見る"]
  OB --> R{"r がある？"}
  GB --> R
  OT --> R
  R -->|"ある"| YES["できる"]
  R -->|"ない"| NO
```

## 仕組みを知ろう

### 数字の権限

`r`=4、`w`=2、`x`=1を足した数を、所有者・グループ・その他の順に3つ並べます。

| 数字 | 記号 | よく使う場面 |
|---|---|---|
| `755` | `rwxr-xr-x` | みんなが入れるフォルダ・プログラム |
| `750` | `rwxr-x---` | 係の人だけが入れるフォルダ |
| `770` | `rwxrwx---` | 係の人みんなで、ファイルを置けるフォルダ |
| `644` | `rw-r--r--` | みんなが読めるファイル |
| `640` | `rw-r-----` | 係の人だけが読めるファイル |
| `600` | `rw-------` | 本人だけが読めるファイル（秘密鍵など） |

### ファイルとフォルダで、意味が違う

| 権限 | ファイル | フォルダ |
|---|---|---|
| `r` | 中身を読む | 中のファイルの一覧を見る（`x`も要る） |
| `w` | 中身を書き換える | 中にファイルを作る・消す・名前を変える（`x`も要る） |
| `x` | プログラムとして動かす | 中に入る・中のファイルを使う |

手元のmacOSで、実際に試してみました。

```bash
mkdir box && echo secret > box/known.txt && chmod 311 box
ls box
cat box/known.txt
```

```text
ls: box: Permission denied
secret
```

`x`だけのフォルダは、一覧は見られないのに、名前を知っているファイルは読めました。

```bash
mkdir keep && echo z > keep/ro.txt && chmod 444 keep/ro.txt
rm -f keep/ro.txt && echo "消せた"
```

```text
消せた
```

ファイルが読み取り専用（`444`）でも、フォルダに`w`があれば消せました。**ファイルを消せるかは、フォルダの権限で決まります。**

### 所有者は、所有者の権限だけ

```bash title="一般形"
chgrp グループ名 ファイル    # ファイルのグループを変える
コマンド | tee -a ファイル   # 受け取ったものを、画面に出しながら、ファイルの最後にも書き足す
```

```bash
echo hi > owner.txt && chgrp staff owner.txt && chmod 470 owner.txt
echo x | tee -a owner.txt
```

```text
tee: owner.txt: Permission denied
x
```

自分は`staff`グループに入っていて、グループには`rwx`があります。それでも、所有者の自分には`r--`しか当てはまらないので、書けませんでした（最後の`x`は、`tee`が画面に出した分です）。Linuxの説明書（path_resolution(7)）にも、所有者のときは1つ目の3ビットを使う、と書かれています。

!!! tip "自分でも試すとき"

    上の3つは、作業用のフォルダを作ってから試します。`staff`は、macOSでふつうのユーザーが入っているグループです。Linuxでは、`id -gn`で表示される自分のグループ名に置きかえます。終わったら、権限を戻してから消します。

    ```bash
    mkdir -p ~/permtest && cd ~/permtest
    # （ここで上のコマンドを試す）
    cd ~ && chmod -R u+rwx ~/permtest && rm -r ~/permtest
    ```

!!! info "現場では"

    - 人ごとに権限を付けるのではなく、**役割ごとにグループを作り**、人をグループに入れます。人が入れ替わっても、グループの出入りだけで済みます
    - アプリは、人とは別の**専用のユーザー**（ここでは`app`）で動かします。アプリが乗っ取られても、触れる範囲を狭くできます
    - `chmod 777`は「とりあえず動く」けれど、誰でも書き換え・削除ができます。本番では使いません
    - 本番の権限を変えるコマンドは、いきなり動かさず、一覧にしてレビューしてから動かします

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>所有者・グループ・その他（Owner / Group / Others） | 権限を決める3つの相手。当てはまるのは1つだけ |
| <span class="term-star">★</span>数字の権限（Octal mode） | `r`=4・`w`=2・`x`=1を足して、3けたで表したもの |
| <span class="term-star">★</span>最小権限（Least privilege） | 必要なことだけをできるようにする考え方 |
| ☆グループ（Group） | 役割ごとに、ユーザーをまとめたもの |
| ☆サービス用のユーザー（Service account） | 人ではなく、アプリを動かすためのユーザー |
| ☆`chown` | ファイルの所有者とグループを変えるコマンド |

!!! question "考えてみよう　`I01-OS-002-Q1`"

    `shared.json`の、いまの設定を見てください。

    - `sales`フォルダが`777`、`2027-03.csv`が`666`です。誰が何をできてしまいますか。
    - `menu`フォルダが`744`です。スタッフの山田さんは、`menu.json`を読めますか。なぜですか。

## 自分で書いてみよう　`I01-OS-002-H1`

権限を確かめる道具と、直した設計を作ります。

```mermaid
flowchart LR
  REQ["requirements.json<br>誰が何をできるべきか"] --> CHK["perm.py<br>allowed で確かめる"]
  FIX["shared_fixed.json<br>直した設計"] --> CHK
  CHK -->|"全部そのとおり"| CMD["to_commands<br>chown・chmod の一覧"]
  CMD --> REV["レビューしてから<br>本番で動かす"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`perm.py`に、Linuxのファイルの権限を読み解き、その人が操作できるかを判断する関数を書きます。

- `parse_mode`・`to_symbolic`：`"750"`や`"rwxr-x---"`を数にする／数を`rwxr-x---`の形にする
- `bits_for`：その人に当てはまる3ビット（所有者・グループ・その他のどれか）を返す
- `allowed`：途中のフォルダも含めて、操作に必要な権限がそろっているかを調べる
- `to_commands`：`chown`・`chmod`のコマンドを作る

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 8進数 | `parse_mode`で`"750"`を数にし、`to_commands`で`chmod 750`の数字に戻す |
| 2 | 3ビットずつ取り出す | `to_symbolic`と`bits_for`で、所有者・グループ・その他の3ビットを取り出す |
| 3 | ビットを立てる・確かめる | `parse_mode`で`rwx`からビットを作り、`allowed`で必要な権限がそろっているかを見る |
| 4 | `all` | `parse_mode`で、全部が`0`〜`7`の数字かを調べる |
| 5 | 途中のフォルダを作る | `allowed`で、途中のフォルダ全部に`x`があるかを調べる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 8進数

**目的：** 権限の`750`は、8進数の数です。`parse_mode`は`"750"`を数にし、`to_commands`は数を`chmod 750`の数字に戻します。

権限の`750`は、8進数の数です。`int(文字, 8)`で数にでき、Pythonの中では`0o750`と書けます。`oct(数)`で、8進数の文字に戻せます。

```pycon
>>> int("750", 8)
488
>>> 0o750
488
>>> oct(488)
'0o750'
```

#### 2. 3ビットずつ取り出す

**目的：** `750`の`7`・`5`・`0`は、所有者・グループ・その他の、それぞれ3ビットです。`to_symbolic`は3ビットずつ`rwx`に直し、`bits_for`はその人に当てはまる3ビットを取り出します。

`>>`で右にずらし、`& 7`（2進数の`111`）で下の3ビットだけを残します。`&`は`>>`より後に計算されます。

```pycon
>>> mode = 0o750
>>> mode >> 6 & 7
7
>>> mode >> 3 & 7
5
>>> mode & 7
0
```

| 行 | すること |
|---|---|
| `mode >> 6 & 7` | 右に6ビットずらして、下の3ビットを残す。所有者の`7`（`rwx`） |
| `mode >> 3 & 7` | 右に3ビットずらして、下の3ビットを残す。グループの`5`（`r-x`） |
| `mode & 7` | そのまま下の3ビットを残す。その他の`0`（`---`） |

#### 3. ビットを立てる・確かめる

**目的：** `parse_mode`は、`rwxr-x---`の`r`・`w`・`x`を見て、ビットを1つずつ立てます。`allowed`は、たとえば`list`なら`r`と`x`の両方があるかを確かめます。

`|`は「どちらかが1なら1」です。`mode |= 1 << 2`は、`mode = mode | (1 << 2)`と同じで、右から3番目のビットを1にします。必要なビットが全部あるかは、`&`で重ねて、元と同じになるかで確かめます。`==`は`&`より後に計算されるので、`bits & need == need`は`(bits & need) == need`と同じです。

```pycon
>>> mode = 0
>>> mode |= 1 << 2
>>> mode |= 1 << 0
>>> mode
5
>>> R, W, X = 4, 2, 1
>>> bits = R | X
>>> need = R | X
>>> bits & need == need
True
>>> need = W | X
>>> bits & need == need
False
```

`R, W, X = 4, 2, 1`のように、`=`の左に名前を並べると、右の値を順に入れられます。

| 行 | すること | 設計では |
|---|---|---|
| `mode`に`1 << 2`と`1 << 0`を重ねる2行 | 右から3番目と1番目のビットを立てる（`r`と`x`で5） | `parse_mode`で、`r`・`w`・`x`があるところのビットを立てる |
| `bits = …`の行 | 持っている権限。`R`と`X`を重ねた`r-x` | `bits_for`の結果 |
| 1つめの`bits & need == need` | 必要なのが`R`と`X`なら、両方ある → `True` | `allowed`の`list` |
| 2つめの`bits & need == need` | 必要なのが`W`と`X`なら、`w`がない → `False` | `allowed`の`create` |

#### 4. `all`

**目的：** `parse_mode`は、`"750"`のように全部が`0`〜`7`の数字なら8進数として読み、そうでなければ`rwx`の形として読みます。「全部が当てはまるか」を1行で調べます。

`all(くり返せるもの)`は、全部が`True`のときだけ`True`を返します（初級の`any`の反対）。

```pycon
>>> all(c in "01234567" for c in "750")
True
>>> all(c in "01234567" for c in "759")
False
```

#### 5. 途中のフォルダを作る

**目的：** `/srv/komorebi/sales/a.csv`を読むには、途中のフォルダ`/srv/komorebi`・`/srv/komorebi/sales`にも`x`が要ります。`allowed`は、パスから途中のフォルダを順に作って調べます。

`strip("/")`で両はしの`/`を除き、`split("/")`で分けます。`parts[:i]`で前からi個を取り出し、`"/".join(...)`でつなぎます。

```pycon
>>> parts = "/srv/komorebi/sales/a.csv".strip("/").split("/")
>>> parts
['srv', 'komorebi', 'sales', 'a.csv']
>>> "/" + "/".join(parts[:2])
'/srv/komorebi'
```

| 行 | すること |
|---|---|
| `.strip("/").split("/")` | 両はしの`/`を除いて、`/`で分ける |
| `"/" + "/".join(parts[:2])` | 前から2つをつなぐと、途中のフォルダ`/srv/komorebi`になる |

`allowed`では、`parts[:2]`・`parts[:3]`…と1つずつ増やして、途中のフォルダを順に作ります。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `02-os/02-permissions/perm.py`と`shared_fixed.json`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 02-os/02-permissions/perm.py
cp 02-os/02-permissions/shared.json 02-os/02-permissions/shared_fixed.json
```

<!-- design:02-os/02-permissions/perm.py -->
**`02-os/02-permissions/perm.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`R, W, X = 4, 2, 1`を決めます。
2. 次の関数を、**中身を自分で考えて**書きます。`users`は`users.json`の中身（ユーザー名 → 入っているグループのリスト）、`tree`は`shared.json`の中身です。

    | 関数 | すること |
    |---|---|
    | `parse_mode(text)` | `"750"`も`"rwxr-x---"`も、数（`0o750`）にする。どちらでもなければ`ValueError` |
    | `to_symbolic(mode)` | `0o750`を`"rwxr-x---"`にする |
    | `bits_for(user, entry, users)` | その人に当てはまる3ビット（0〜7）を返す。`root`なら7。所有者なら所有者の分、グループに入っていればグループの分、どちらでもなければその他の分 |
    | `allowed(user, action, path, tree, users)` | `action`は`read`・`write`（ファイル）、`list`・`create`（フォルダ）。途中のフォルダ全部に`x`が要る。`read`は`r`、`write`は`w`、`list`は`r`と`x`、`create`は`w`と`x`が要る。知らない操作・知らないパス・ファイルとフォルダの取り違えは`ValueError` |
    | `to_commands(tree)` | `tree`の順に、1件ごとに`sudo chown 所有者:グループ パス`と`sudo chmod 数字 パス`の2行を作り、リストで返す |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="02-os/02-permissions/perm.py（ファイル全体の形）"
"""Linuxのファイルの権限（所有者・グループ・その他 × 読む・書く・実行）を確かめる道具。"""

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く
R, W, X = 4, 2, 1


def parse_mode(text: str) -> int:
    """"750" や "rwxr-x---" を、数（0o750）にする。"""
    ...  # 自分で書く


def to_symbolic(mode: int) -> str:
    """0o750 を "rwxr-x---" にする。"""
    ...  # 自分で書く


def bits_for(user: str, entry: dict, users: dict) -> int:
    """その人に当てはまる3ビット（0〜7）を返す。所有者なら所有者の分だけを見る。"""
    ...  # 自分で書く


def allowed(user: str, action: str, path: str, tree: list[dict], users: dict) -> bool:
    """user が path に action（read・write・list・create）をできるか。"""
    ...  # 自分で書く


def to_commands(tree: list[dict]) -> list[str]:
    """サーバーで同じ権限にするための chown・chmod のコマンドを返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `mode >> 6 & 7`で所有者、`mode >> 3 & 7`でグループ、`mode & 7`でその他の3ビットが取り出せる
- 「必要なビットが全部ある」は、`bits & need == need`で確かめられる
- `/srv/komorebi/sales/2027-03.csv`の途中のフォルダは、`/srv`・`/srv/komorebi`・`/srv/komorebi/sales`。`tree`にないもの（`/srv`）は確かめなくてよい
<!-- /design -->

<!-- design:02-os/02-permissions/shared_fixed.json -->
**`02-os/02-permissions/shared_fixed.json`の設計**

`shared.json`と同じパスを同じ順に並べたまま、`owner`・`group`・`mode`だけを直します。

- `requirements.json`に書いたことを、全部満たす
- その他の人が書ける権限（`777`・`666`など）を残さない
- `/srv/komorebi`の中のものは、その他の人に何の権限も付けない（`/srv/komorebi`そのものは`755`のまま）
- グループは`users.json`にあるもの（`staff`・`accounting`・`dev`・`app`など）を使う
<!-- /design -->

```bash
cd 02-os/02-permissions
python try_check.py shared.json
```

```text
✅ yamada    list                          できる   みんな共有フォルダの中を見られる
（途中は省略）
❌ yamada    read   /sales/2027-03.csv     できる   売上はスタッフには見せない
❌ yamada    read   /menu/menu.json        できない  スタッフはメニューを見る
❌ app       create /logs                  できない  アプリは新しいログを作る
❌ kitamura  read   /config/app.env        できる   秘密の値は、人には見せない
（途中は省略）

11/19 件が、決めたとおり
```

`shared_fixed.json`を直して、もう一度確かめます。

```bash
python try_check.py shared_fixed.json
```

```text
（途中は省略）
19/19 件が、決めたとおり

# サーバーで動かすコマンド（レビューしてから）
sudo chown root:root /srv/komorebi
sudo chmod 755 /srv/komorebi
sudo chown mori:accounting /srv/komorebi/sales
sudo chmod 770 /srv/komorebi/sales
（後ろは省略）
```

この道具の判定が本物のLinuxと同じかを、Dockerの中のLinux（Debian）で確かめました。ユーザーとグループを作り、`chown`・`chmod`してから、それぞれのユーザーで読み書きを試しました。`shared.json`でも手本の`shared_fixed.json`でも、19件の結果が全部一致しました。山田さんで売上を読もうとすると、こうなります。

```text
cat: /srv/komorebi/sales/2027-03.csv: Permission denied
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-OS-002-H1
```

```text
✅ 1 権限の書き方
✅ 2 当てはまるのは1つだけ
✅ 3 フォルダの権限
✅ 4 決めたとおりの設計
✅ 5 広すぎる権限がない

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-OS-002-Q2`"

    来月、アルバイトの田中さんが入り、経理の鈴木さんが辞めて、佐藤さんが経理になります。

    - 権限のために、どんな操作が必要ですか。ファイルの`chmod`は要りますか。
    - 経理の人が`sales`フォルダに新しいファイルを作ると、そのファイルのグループは何になりますか。困ることはありますか（ヒント：Linuxでは、新しいファイルのグループは、ふつう、作った人のプロセスのグループ（最初のグループ）になります）。

## Claudeと答え合わせしよう

```text
I01-OS-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 所有者・グループ・その他のうち、当てはまるのは1つだけ
    - フォルダの`x`は入る鍵、`r`は一覧、`w`は作る・消す。消せるかはフォルダで決まる
    - 人ではなく役割（グループ）に権限を付け、アプリは専用のユーザーで動かす
    - 「誰が何をできるべきか」を先に決め、満たすいちばん狭い権限にする。本番の前に確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| グループに`rwx`があるのに、所有者の自分が書けない | 所有者には、所有者の3ビットしか当てはまらない |
| ファイルは`644`なのに読めない | 途中のフォルダに`x`があるか |
| 読み取り専用のファイルが消されてしまう | フォルダに`w`がないか（消せるかはフォルダで決まる） |
| macOSの`ls -l`で、権限の後ろに`@`が付く | 拡張属性がある印。権限の判断には関係しない |
| グループに入れたのに、権限が変わらない | 入り直す（ログインし直す）まで、新しいグループは使われない |

!!! next "次のレベル"

    上級では、もっと細かく決められるACL（`setfacl`）、新しいファイルのグループをそろえるsetgid、`sudo`の権限を役割ごとに分ける設定（`sudoers`）を学びます。
