---
id: I01-CLOUD-001
title: VPCの設計
level: 中級
area: クラウド
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Amazon VPC User Guide：Subnet CIDR blocks"
    url: "https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html"
  - title: "Amazon VPC User Guide：Subnets for your VPC"
    url: "https://docs.aws.amazon.com/vpc/latest/userguide/configure-subnets.html"
  - title: "Amazon VPC User Guide：NAT gateways"
    url: "https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html"
  - title: "Python documentation：ipaddress"
    url: "https://docs.python.org/3/library/ipaddress.html"
---

# VPCの設計

## このページでできるようになること

- 案件の構成を図に描き、AIのレビューを手がかりに直せる
- VPC・サブネット・ルートテーブルの役割を、図で説明できる
- 公開する層・アプリの層・データベースの層を、サブネットに分けて設計できる
- サブネットの大きさと、使えるアドレスの数を計算できる
- 重なり・はみ出し・社内ネットワークとのぶつかりを、設計の段階で見つけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `09-cloud/01-vpc/yamada_plan.json` | 最初からある（山田さんの設計案） |
| `09-cloud/01-vpc/review_plan.py` | 最初からある（設計案を点検する） |
| `09-cloud/01-vpc/vpc_plan.py` | 自分で作る（`I01-CLOUD-001-H1`） |
| `09-cloud/01-vpc/architecture.drawio` | 自分で描く（`I01-CLOUD-001-D1`） |

## 案件の場面

!!! case "Issue #70　予約システムを、クラウド（AWS）に移す"

    **佐倉さんより：**
    予約が増えてきたので、予約システムをAWSに移します。まずネットワークの設計図を作ってください。
    条件は3つです。

    - お客さまが使う入口は、インターネットから使える
    - データベースは、インターネットから**絶対に**直接つなげない
    - お店の事務所のネットワーク（社内LAN）と、あとでつなぐかもしれない

    **北村さん：** ネットワークは、あとから作り直すのがとても大変なんだ。サーバーを1台も作らないうちに、設計図をレビューしよう。山田さんが案を作ってくれたから、点検する道具を作って、一緒に見てみよう。

!!! info "初級の復習"

    IPアドレスとCIDR（`/24`などの書き方）は初級の「[IPアドレスとDNS](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/02-ip-dns/)」、VPCは「[クラウドの主なサービス](https://takarakagei.github.io/ultimate-it-hands-on/beginner/09-cloud/02-services/)」で学びました。

## まず想像で構成図を描こう　`I01-CLOUD-001-D1`

仕組みを学ぶ前に、この案件の構成を、頭の中にあるイメージで図にしてみます。まちがえてかまいません。描いた図はClaudeにレビューしてもらって直し、**この章で作るアーキテクチャ**として、章の最後まで使います。

**作るファイル：** `09-cloud/01-vpc/architecture.drawio`

!!! tip "draw.ioの使い方"

    使い方は、03章の「[まず想像で構成図を描こう](../03-net/01-subnet.md)」にまとめてあります。図形には役割の分かる名前を付け、矢印の両端を図形につなぎます。AWSのアイコンを使うときは、左下の「その他の図形」で「AWS」と検索し、「AWS 2026」をオンにします。四角に名前を書くだけでもかまいません。AIに見えている形は、`python diagram.py 09-cloud/01-vpc/architecture.drawio`で確かめられます。

### 描くもの

佐倉さんの3つの条件を満たす、予約システムのAWSの構成図を描きます。

描き方は2つから選べます。何も見ずに描きたい人は、1つめのタブだけを読もう。

=== "流れから描く"

    次の流れが、図から読み取れるようにします。

    - お客さまから、入口（ロードバランサー）を通って、予約APIに届くまで
    - データベースを、インターネットから直接つなげない置き方
    - 予約APIが、S3のメニューの写真と日報を、必要な権限だけで使うところ

=== "文章を図に直す"

    次の文章を、図に直そう。太字が図形、「〜に」「〜から」が矢印です。

    1. AWSの**VPC**（10.20.0.0/16）の中を、公開・アプリ・データベースの3つの層のサブネットに分け、2つのゾーンに置く
    2. **お客さま**は、インターネットから、公開のサブネットの**ロードバランサー**に、HTTPS（443番）でつなぐ
    3. ロードバランサーは、アプリのサブネットの**予約API**に送る。予約APIは、データベースのサブネットの**データベース**（5432番）につなぐ
    4. 予約APIが外に出るときは、**NATゲートウェイ**を通る。**S3**（komorebi-menu・komorebi-reports）は、IAMロール（AWSで、許す操作をまとめたもの。09章02で学ぶ）で、必要な操作だけを許して使う

### 確かめる

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CLOUD-001-D1
```

チェックが見るのは、骨組み（だれが、何を通って、どこにつながるか）だけです。足りない部品や、もっと良い置き方は、Claudeに見てもらいます。

### Claudeにレビューしてもらう

```text
I01-CLOUD-001-D1
architecture.drawio をレビューしてください。「描くもの」の流れに合わないところや、足りない部品を教えてください。答えは言わずに、ヒントからお願いします。
```

言われたことは、すぐに直さないで、どの流れに関係するかを確かめてから直そう。

!!! mydiagram "これが、この章で作るアーキテクチャ"

    レビューで直した図を、この章のあいだ使います。このあとのレッスンでは、最初にこの図を開き、「今回作るのは図のどこか」を確かめてから進めます。

    このレッスンを読み終えたら、もう一度図を見直そう。分かったことを書きこんだり、まちがいに気づいたところを直したりしてかまいません。

## まずイメージをつかもう

!!! analogy "例えると"

    VPCは、クラウドの中に借りる**自分専用のビル**です。
    ビルの中を、**フロア**（サブネット）に分けます。1階はお客さまが入れる**受付**（公開する層）。2階は従業員だけの**事務室**（アプリの層）。地下は、決まった人しか入れない**金庫室**（データベースの層）です。
    各フロアの**案内板**（ルートテーブル）には、「外に出るには、どの出口を使うか」が書いてあります。受付には正面玄関（インターネットゲートウェイ）、事務室には「出ることはできるが、外から入れない」裏口（NATゲートウェイ）、金庫室には出口の案内がありません。

    **例えが合わないところ：** 本物のビルは、フロアの広さをあとから変えられません。VPCも同じですが、もっと厳しく、部屋番号（IPアドレス）の範囲が重なっていると、隣のビル（社内LAN）と通路でつなぐことさえできなくなります。

```mermaid
flowchart TB
  NET(("インターネット")) <--> IGW["インターネットゲートウェイ"]
  subgraph VPC["VPC 10.20.0.0/16（自分専用のビル）"]
    subgraph AZA["ゾーン a"]
      PA["public-a 10.20.0.0/24<br>入口（ロードバランサー）"]
      AA["app-a 10.20.2.0/24<br>予約API"]
      DA["db-a 10.20.4.0/24<br>データベース"]
    end
    subgraph AZC["ゾーン c"]
      PC["public-c 10.20.1.0/24"]
      AC["app-c 10.20.3.0/24"]
      DC["db-c 10.20.5.0/24"]
    end
    NAT["NATゲートウェイ"]
  end
  IGW <--> PA
  IGW <--> PC
  PA --> AA --> DA
  AA -. "外へ出るだけ" .-> NAT --> IGW
```

## 仕組みを知ろう

### 3つの層と、外への道順

| 層 | 置くもの | 0.0.0.0/0（インターネット）への行き先 | 外から入れるか |
|---|---|---|---|
| public | ロードバランサー（入口） | インターネットゲートウェイ（`igw`） | 入れる |
| app | 予約APIのサーバー | NATゲートウェイ（`nat`） | 入れない（外へ出るだけ） |
| db | データベース | なし | 入れない・出られない |

ルートテーブルは、サブネットごとに「この宛先なら、ここへ送る」を決める表です。データベースの層に、インターネットへの道順を書かなければ、仮に設定を間違えても、外とはつながりません。

### ゾーンを2つ使う

**アベイラビリティゾーン**（AZ）は、同じ地域の中の、離れた場所にあるデータセンターのまとまりです。1つのゾーンが停電などで止まっても、もう1つのゾーンで動き続けられるように、各層のサブネットを、2つのゾーンに1つずつ作ります。

### サブネットの大きさ

```mermaid
flowchart LR
  V["VPC /16<br>65,536個"] --> S1["/24<br>256個"]
  S1 --> R["AWSが5つ予約<br>（最初の4つ・最後の1つ）"]
  R --> U["使えるのは 251個"]
```

| 書き方 | アドレスの数 | AWSで使える数 |
|---|---|---|
| `/24` | 256 | 251 |
| `/26` | 64 | 59 |
| `/28` | 16 | 11（AWSのサブネットでいちばん小さい） |

AWSのサブネットは、`/16`から`/28`までの大きさで作ります。

!!! info "現場では"

    VPCのアドレスの範囲は、会社のほかのネットワーク（事務所、別のVPC、取引先）と**重ならないように**、会社全体で管理していることが多いです。`10.0.0.0/16`のような「よくある値」を何も考えずに使うと、あとでつなごうとしたときに重なって、作り直しになります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>VPC（Virtual Private Cloud） | クラウドの中に作る、自分専用のネットワーク |
| <span class="term-star">★</span>サブネット（Subnet） | VPCを、さらに小さく分けたネットワーク。層やゾーンごとに作る |
| <span class="term-star">★</span>ルートテーブル（Route table） | 宛先ごとに、通信をどこへ送るかを決めた表 |
| <span class="term-star">★</span>NATゲートウェイ | 中からインターネットへ出る通信だけを通し、外から中へは入れない出口 |
| ☆アベイラビリティゾーン（AZ） | 同じ地域の中の、離れた場所にあるデータセンターのまとまり |
| ☆インターネットゲートウェイ | VPCとインターネットをつなぐ出入口 |

!!! question "考えてみよう　`I01-CLOUD-001-Q1`"

    佐倉さんの条件の2つ目は、「データベースは、インターネットから絶対に直接つなげない」でした。

    - データベースを、public の層ではなく db の層に置くと、なぜこの条件を守りやすいのでしょうか。ルートテーブルの言葉を使って説明してください。
    - 予約APIのサーバー（app の層）が、外の決済サービスを呼ぶ必要があるとき、どうやって外に出ますか。外から予約APIのサーバーに入られないのは、なぜですか。

## 自分で書いてみよう　`I01-CLOUD-001-H1`

設計図を作り、点検する道具を書きます。Pythonの`ipaddress`を使うと、CIDRの計算を正確にできます。

```mermaid
flowchart TD
  M["make_plan(VPC, ゾーン, 層)<br>小さいアドレスから順に割り当てる"] --> P["find_problems(VPC, サブネット)<br>はみ出し・大きさ・重なり"]
  P --> R["default_route(層)<br>igw / nat / None"]
  R --> C["conflicts_with(VPC, 社内LAN)<br>つなぐ相手と重ならない？"]
  C --> Y["review_plan.py で<br>山田さんの案を点検"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`vpc_plan.py`に、VPCのサブネットの割り当てを計画し、まちがいを見つける関数を書きます。

- `usable_hosts`：サブネットで使えるアドレスの数（AWSは5つを予約するので、全部の数 − 5）
- `make_plan`：VPCを`/24`に分けて、`public-a`・`app-c`のような名前に、小さいアドレスから割り当てる
- `find_problems`：VPCからはみ出す・大きさがおかしい・重なっているサブネットを見つける
- `default_route`・`conflicts_with`：層ごとの出口を返す／ほかのネットワークと重なるものを見つける

03章01では、IPアドレスの計算を、ビットを使って自分で書きました。ここでは、同じことをしてくれる`ipaddress`モジュールを使います。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | `ipaddress`でネットワークを扱う | `usable_hosts`でアドレスの数を、`make_plan`で`/24`のサブネットを小さい順に作る |
| 2 | 入っているか・重なっているか | `find_problems`ではみ出しと重なりを、`conflicts_with`でほかのネットワークとの重なりを調べる |
| 3 | 2重の内包表記と、組を全部調べる | `make_plan`で「層-ゾーン」の名前を作り、`find_problems`でサブネットの組を全部調べる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. `ipaddress`でネットワークを扱う

**目的：** `usable_hosts`は、サブネットのアドレスの数から5を引きます。`make_plan`は、`10.20.0.0/16`のVPCを`/24`のサブネットに分け、小さいアドレスから順に割り当てます。

03章01では、ビットの計算を自分で書きました。Pythonには、同じことをしてくれる`ipaddress`モジュールがあります。`ipaddress.ip_network("10.20.0.0/24")`で、ネットワークを表すものができます。

```python title="一般形"
ネットワーク = ipaddress.ip_network("アドレス/プレフィックス")
ネットワーク.num_addresses             # アドレスの数
ネットワーク.prefixlen                 # プレフィックスの長さ
ネットワーク.subnets(new_prefix=長さ)  # その長さのサブネットを、小さい順に作る
ネットワーク.subnet_of(ネットワーク)   # 中に入っているか
ネットワーク.overlaps(ネットワーク)    # 少しでも重なっているか
```

```pycon
>>> import ipaddress
>>> net = ipaddress.ip_network("10.20.0.0/24")
>>> net.num_addresses
256
>>> net.prefixlen
24
>>> vpc = ipaddress.ip_network("10.20.0.0/16")
>>> blocks = list(vpc.subnets(new_prefix=24))
>>> len(blocks)
256
>>> blocks[:2]
[IPv4Network('10.20.0.0/24'), IPv4Network('10.20.1.0/24')]
>>> str(blocks[0])
'10.20.0.0/24'
```

`subnets(new_prefix=24)`は、`/24`のサブネットを小さい順に作ります。`list()`でリストにすると、番号で取り出せます。`str()`で`"10.20.0.0/24"`の形の文字に戻せます。

| 行 | すること |
|---|---|
| `net.num_addresses` | `/24`のアドレスは256個。`usable_hosts`は、ここから5を引く |
| `list(vpc.subnets(new_prefix=24))` | `/16`のVPCを、`/24`のサブネット256個に分けて、小さい順のリストにする（`make_plan`） |
| `blocks[:2]` | 前から2つ。`make_plan`は、前から順に名前に割り当てる |
| `str(blocks[0])` | `"10.20.0.0/24"`の形の文字に戻す。`make_plan`は、この文字を辞書に入れる |

#### 2. 入っているか・重なっているか

**目的：** `find_problems`は、サブネットがVPCの中に入っているか、ほかのサブネットと重なっていないかを調べます。`conflicts_with`は、会社のネットワークなどとVPCが重なっていないかを調べます。

`a.subnet_of(b)`は「`a`が`b`の中に入っているか」、`a.overlaps(b)`は「少しでも重なっているか」です。

```pycon
>>> ipaddress.ip_network("10.20.1.0/24").subnet_of(vpc)
True
>>> ipaddress.ip_network("10.21.0.0/24").subnet_of(vpc)
False
>>> vpc.overlaps(ipaddress.ip_network("10.0.0.0/8"))
True
>>> vpc.overlaps(ipaddress.ip_network("192.168.1.0/24"))
False
```

#### 3. 2重の内包表記と、組を全部調べる

**目的：** `make_plan`は、層（`public`・`app`・`db`）とゾーン（`a`・`c`）の組み合わせを全部作り、`public-a`のような名前にします。`find_problems`は、サブネットどうしの組を全部調べて、重なりを見つけます。同じ組を2回調べないようにします。

内包表記に`for`を2つ書くと、前の`for`の1つごとに、後ろの`for`を全部回します。`names[i + 1:]`と組み合わせると、同じ組を2回調べずに済みます。

```pycon
>>> [f"{tier}-{zone}" for tier in ["public", "app"] for zone in ["a", "c"]]
['public-a', 'public-c', 'app-a', 'app-c']
>>> names = ["x", "y", "z"]
>>> for i, a in enumerate(names):
...     for b in names[i + 1:]:
...         print(a, b)
...
x y
x z
y z
```

| 行 | すること |
|---|---|
| `[f"{tier}-{zone}" for tier in … for zone in …]` | 層の1つごとに、ゾーンを全部回す。層の順、その中でゾーンの順になる（`make_plan`の名前の順） |
| `for i, a in enumerate(names):` | 1つめを順に取り出す |
| `for b in names[i + 1:]:` | 2つめは、1つめより後ろだけから取り出す。`x y`と`y x`のように、同じ組を2回調べない（`find_problems`） |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `09-cloud/01-vpc/vpc_plan.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 09-cloud/01-vpc/vpc_plan.py
```

<!-- design:09-cloud/01-vpc/vpc_plan.py -->
**`09-cloud/01-vpc/vpc_plan.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import ipaddress`を書きます。
2. 決まった値を書きます。

    ```python
    RESERVED = 5           # AWSは、サブネットごとに5つのアドレスを予約する
    SMALLEST_PREFIX = 28   # サブネットは /16 〜 /28
    LARGEST_PREFIX = 16
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `usable_hosts(cidr)` | サブネットで使えるアドレスの数（全部の数 − 5）を返す |
    | `make_plan(vpc_cidr, zones, tiers, prefix=24)` | VPCを`/prefix`のサブネットに分け、`{"public-a": "10.20.0.0/24", …}`の辞書を返す。名前は「層-ゾーン」。層の順、その中でゾーンの順に、小さいアドレスから割り当てる。足りなければ`ValueError` |
    | `find_problems(vpc_cidr, subnets)` | `subnets`（名前→CIDRの辞書）の問題を、文のリストで返す。VPCの外にはみ出す（文に「はみ出し」を含める）、大きさが`/16`〜`/28`でない（文に「/16〜/28」を含める）、ほかのサブネットと重なる（文に「重な」を含める）。問題がなければ空のリスト |
    | `default_route(tier)` | `"public"`なら`"igw"`、`"app"`なら`"nat"`、`"db"`なら`None`を返す |
    | `conflicts_with(vpc_cidr, other_cidrs)` | `other_cidrs`のうち、VPCと重なるものを、渡された順にリストで返す |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="09-cloud/01-vpc/vpc_plan.py（ファイル全体の形）"
"""こもれび珈琲のクラウドのネットワーク（VPC）を設計し、点検する。"""

import ipaddress

RESERVED = 5           # AWSは、サブネットごとに5つのアドレスを予約する（最初の4つと最後の1つ）
SMALLEST_PREFIX = 28   # サブネットは /16 〜 /28
LARGEST_PREFIX = 16


def usable_hosts(cidr: str) -> int:
    """サブネットで、サーバーなどに使えるアドレスの数を返す（AWSの決まり）。"""
    ...  # 自分で書く


def make_plan(vpc_cidr: str, zones: list[str], tiers: list[str], prefix: int = 24) -> dict[str, str]:
    """VPCを prefix の大きさのサブネットに分け、「層-ゾーン」の名前を付けて返す。"""
    ...  # 自分で書く


def find_problems(vpc_cidr: str, subnets: dict[str, str]) -> list[str]:
    """サブネットの設計の問題を、見つけた順に文で返す。問題がなければ空のリスト。"""
    ...  # 自分で書く


def default_route(tier: str) -> str | None:
    """層ごとの、インターネット向け（0.0.0.0/0）の行き先を返す。"""
    ...  # 自分で書く


def conflicts_with(vpc_cidr: str, other_cidrs: list[str]) -> list[str]:
    """つなぐ予定のほかのネットワーク（お店の社内LANなど）のうち、VPCと重なるものを返す。"""
    ...  # 自分で書く


if __name__ == "__main__":
    plan = make_plan("10.20.0.0/16", ["a", "c"], ["public", "app", "db"])
    for name, cidr in plan.items():
        tier = name.split("-")[0]
        print(f"{name:10} {cidr:16} 使える数 {usable_hosts(cidr):4}  0.0.0.0/0 → {default_route(tier)}")
    print("問題：", find_problems("10.20.0.0/16", plan) or "なし")
    print("社内LANと重なる：", conflicts_with("10.20.0.0/16", ["192.168.1.0/24", "10.0.0.0/8"]))
```

**書き方のヒント**

- `net = ipaddress.ip_network("10.20.0.0/24")`で、ネットワークを表すものができる。`net.num_addresses`がアドレスの数、`net.prefixlen`が`/`のあとの数
- `list(vpc.subnets(new_prefix=24))`で、`/24`のサブネットを小さい順で並べたリストにできる
- `a.subnet_of(b)`で「`a`は`b`の中に入っているか」、`a.overlaps(b)`で「重なっているか」が分かる
- 2つずつの組を全部調べるには、`for i, a in enumerate(names): for b in names[i + 1:]:`
<!-- /design -->

書けたら、自分の設計図を表示してみます（`if __name__ == "__main__":`の中で`make_plan`を呼んで表示すると便利です）。次に、山田さんの案を点検します。

```bash
cd 09-cloud/01-vpc
python review_plan.py
```

```text
VPC：10.0.0.0/16
問題： db-a（10.1.0.0/24）は、VPC（10.0.0.0/16）の外にはみ出しています
問題： db-c（10.0.9.0/29）の大きさは、/16〜/28 にしてください
問題： public-a（10.0.0.0/24）と app-a（10.0.0.0/23）が重なっています
問題： public-c（10.0.1.0/24）と app-a（10.0.0.0/23）が重なっています
問題：お店の社内LAN 10.0.1.0/24 とVPCが重なっています（つなげなくなります）
```

サーバーを1台も作らないうちに、5つの問題が見つかりました。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CLOUD-001-H1
```

```text
✅ 1 使えるアドレスの数
✅ 2 サブネットの割り当て
✅ 3 設計の問題を見つける
✅ 4 層ごとの道順
✅ 5 つなぐネットワークとの重なり

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-CLOUD-001-Q2`"

    山田さんの案の問題を、どう直すか考えてください。

    - VPCのアドレスの範囲を、何にしますか。社内LANが`10.0.1.0/24`で、ほかに会社で使っている範囲が分からないとき、どうやって決めますか。
    - 予約が10倍に増えて、予約APIのサーバーを、1つのゾーンに200台置くことになったら、`/24`のapp の層は足りますか。最初から大きめにしておくことの良い点と悪い点は何ですか。

## Claudeと答え合わせしよう

```text
I01-CLOUD-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - VPCを、公開する層・アプリの層・データベースの層のサブネットに分け、ルートテーブルで外への道順を決める
    - データベースの層には、インターネットへの道順を書かない
    - 各層を2つのゾーンに置き、1つのゾーンが止まっても動き続けられるようにする
    - アドレスの範囲は、重なり・はみ出し・つなぐ相手とのぶつかりを、作る前に点検する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ValueError: 10.20.0.1/16 has host bits set` | VPCの範囲は、ネットワークの最初のアドレスで書く（`10.20.0.0/16`） |
| `ModuleNotFoundError: No module named 'vpc_plan'` | `review_plan.py`を、`09-cloud/01-vpc`フォルダの中で実行しているか |
| 「設計の問題を見つける」で、重なりの数が多すぎる | 同じ組（`a`と`b`、`b`と`a`）を2回数えていないか |
| サブネットが足りないときに、`IndexError`などで止まる | サブネットが足りないときは、`ValueError`にして、分かりやすい文で知らせる |

!!! next "次のレベル"

    上級では、複数のVPCやアカウントをまとめてつなぐ設計（Transit Gateway など）、IPv6、ネットワークの通信を記録して調べる方法（フローログ）を学びます。
