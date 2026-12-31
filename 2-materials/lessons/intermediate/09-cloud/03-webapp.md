---
id: I01-CLOUD-003
title: クラウドでWebアプリを組み立てる
level: 中級
area: クラウド
required: false
time_min: 85
cost: 無料（本物のクラウドで作るときだけ有料）
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "AWS：Control traffic to your AWS resources using security groups"
    url: "https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html"
  - title: "AWS：Security group rules"
    url: "https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html"
  - title: "AWS：Amazon VPC and Amazon RDS（Hiding a DB instance in a VPC from the internet）"
    url: "https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html"
  - title: "AWS：What is an Application Load Balancer?"
    url: "https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html"
  - title: "AWS：AWS Fargate for Amazon ECS"
    url: "https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html"
  - title: "AWS：What is AWS Secrets Manager?"
    url: "https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html"
  - title: "AWS：AWS Systems Manager Session Manager"
    url: "https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html"
---

# クラウドでWebアプリを組み立てる

## このページでできるようになること

- 入口・アプリ・データベースを、AWSのどのサービスで動かすかを説明できる
- セキュリティグループで、「だれから、何番を通すか」を設計できる
- 構成のファイルから、届く・届かないを判定し、危ないところを見つけられる

## このレッスンで使うファイル

このレッスンでは、本物のクラウドは使いません。構成を手元のファイルで設計し、点検します。

| ファイル・フォルダ | 使い方 |
|---|---|
| `09-cloud/03-webapp/yamada_arch.json` | 最初からある（山田さんの構成案） |
| `09-cloud/03-webapp/review_arch.py` | 最初からある（届き方と危ないところを表示する） |
| `09-cloud/03-webapp/sg_check.py` | 自分で作る（`I01-CLOUD-003-H1`） |
| `09-cloud/03-webapp/arch.json` | 自分で作る（直した構成。`I01-CLOUD-003-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    09章の最初に描いた自分の構成図（`09-cloud/01-vpc/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の層のあいだの「入館証」（セキュリティグループ）です
    - 図の矢印に、通すポート（443・8000・5432）と、だれから通すかを書きこもう

## 案件の場面

!!! case "PR #72　予約システムのAWSの構成案"

    **山田さん：** 01のVPCと、02の権限をもとに、予約システムの構成を考えました！入口のロードバランサー、アプリ、データベースの3つです。全部ちゃんとつながります。

    **北村さん：** つながるのはいいね。でも、「つながりすぎ」ていないかな？データベースに、インターネットから直接つなげてしまわない？アプリのSSHを、世界中に開けていない？
    セキュリティグループは、クラウドの**入館証のリスト**なんだ。作る前に、だれがだれに届くかを点検する道具を作って、レビューしよう。

!!! info "初級の復習"

    この章の「[VPCの設計](01-vpc.md)」で、公開の層・アプリの層・データベースの層にサブネットを分けました。インターネットから届くのは、インターネットへの道がある公開の層だけです。「[IAMと最小権限](02-iam.md)」の「必要なことだけを許す」考え方も使います。

## まずイメージをつかもう

!!! analogy "例えると"

    構成は、**ビルの中のお店**です。

    - サブネットの層は、**階**です。1階（公開の層）だけが道路に面していて、お客さまが入れます。地下（データベースの層）には、道路からの入口がありません
    - セキュリティグループは、各部屋の**入館証のリスト**です。「受付の人だけ通す」「厨房の人だけ通す」のように、通してよい人だけを書きます。リストにない人は通れません
    - 「だれでも（0.0.0.0/0）」と書くと、だれでも通れます。今は地下に道がなくても、だれかが階段を作ったら、そのまま入れてしまいます

    **例えが合わないところ：** ビルの入館証は人に付きますが、セキュリティグループは**部屋**（リソース）に付きます。そして、相手を「どのグループの人か」で指定できます。人（サーバー）が入れ替わっても、グループが同じなら通れます。

```mermaid
flowchart LR
  I["インターネット"] -->|"443"| ALB["alb<br>公開の層<br>sg-alb"]
  ALB -->|"8000<br>sg-alb から"| APP["app<br>アプリの層<br>sg-app"]
  APP -->|"5432<br>sg-app から"| DB[("db<br>データベースの層<br>sg-db")]
  I -.->|"✗ 道がない"| APP
  I -.->|"✗ 道がない"| DB
```

## 仕組みを知ろう

### AWSで組み立てるなら

| 役目 | AWSのサービスの例 | 置く層 |
|---|---|---|
| 入口（HTTPS・振り分け） | Application Load Balancer（ALB） | 公開の層 |
| アプリ（コンテナ） | Amazon ECS on AWS Fargate | アプリの層 |
| データベース | Amazon RDS for PostgreSQL | データベースの層 |
| パスワードなどの秘密の値 | AWS Secrets Manager | （サービスとして使う） |

### セキュリティグループの決まり

AWSのドキュメントには、次のことが書かれています。

- ルールには、**通してよいもの（allow）だけ**を書く。通さないもの（deny）は書けない
- 作ったばかりのグループには受け入れのルールがなく、何も入ってこられない。外へ出るのは、すべて通す
- **ステートフル**：通した通信の返事は、ルールに関係なく戻れる。だから受け入れ（inbound）のルールだけを考えればよい
- 相手は、アドレスの範囲（`0.0.0.0/0`など）だけでなく、**別のセキュリティグループ**でも指定できる

ドキュメントの例も、ロードバランサーはインターネット（`0.0.0.0/0`）から、Webサーバーはロードバランサーのグループから、データベースはWebサーバーのグループから、という3段の形です。

### 届くための2つの条件

```mermaid
flowchart TD
  Q["src から dst の port に届く？"] --> A{"src はインターネット？"}
  A -->|"はい"| B{"dst は公開の層？"}
  B -->|"いいえ"| N["届かない<br>（道がない）"]
  B -->|"はい"| C{"0.0.0.0/0 で<br>port を通すルールがある？"}
  A -->|"いいえ"| D{"src のグループか 0.0.0.0/0 で<br>port を通すルールがある？"}
  C -->|"はい"| Y["届く"]
  C -->|"いいえ"| N2["届かない"]
  D -->|"はい"| Y
  D -->|"いいえ"| N2
```

道（どの層に置くか）と、入館証（セキュリティグループ）の**両方**がそろって、はじめて届きます。逆に言うと、片方だけで守っていると、もう片方を間違えたときに、すぐ届いてしまいます。だから両方で守ります。

### RDSの「公開する」設定

RDSには、データベースに公開のIPアドレスを付けるかどうかの設定（Public access）があります。AWSのドキュメントにも、データベースをインターネットから隠す、よくある形が紹介されています。データベースは公開の設定にせず、インターネットへの道がない層に置きます。

!!! info "現場では"

    - SSH（22番）やリモートデスクトップ（3389番）を`0.0.0.0/0`に開けると、すぐに世界中から、パスワードを試す通信が来ます。管理のための接続は、AWS Systems Manager Session Managerのような、受け入れのポートを開けずに入れる仕組みを使います
    - 構成はTerraformなどのコードにして、セキュリティグループの変更もレビューします（10章）
    - アプリがデータベースのパスワードを読むときは、Secrets Managerから読み、IAMで「そのアプリだけが読める」ようにします（02章の最小権限）

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>セキュリティグループ（Security group） | リソースに付ける、通してよい通信のリスト。allowだけを書く |
| ☆ステートフル（Stateful） | 通した通信の返事は、自動で通すこと |
| ☆多層防御（Defense in depth） | 1つの守りが破れても大丈夫なように、守りを重ねること |

!!! question "考えてみよう　`I01-CLOUD-003-Q1`"

    山田さんは、データベースをデータベースの層に移しました。でも、`sg-db`のルールは`0.0.0.0/0`の5432番のままです。「層に道がないから、インターネットからは届かない。だからこのままでいい」と言っています。

    - 山田さんの言うことは、どこまで正しいですか。
    - このままにしておくと、どんなときに困りますか。

## 動かしてみよう

`review_arch.py`は、`sg_check.py`の2つの関数（`can_reach`と`find_risks`）を使って、構成を点検します。最初は`sg_check.py`がないので動きません。H1で作ったあと、山田さんの構成を点検すると、次のように表示されます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/09-cloud/03-webapp
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python review_arch.py yamada_arch.json
```

```text
yamada_arch.json の届き方
  internet → alb :443   届く
  internet → app :8000  届く
  internet → db  :5432  届く
       alb → app :8000  届く
       alb → db  :5432  届く
       app → db  :5432  届く
危ないところ：6件
  - app: インターネットから直接届く
  - app: 管理用のポートを全員に開けている
  - app: 入口ではないのに全員に開けている
  - db: インターネットから直接届く
  - db: 入口ではないのに全員に開けている
  - db: データベースが公開の設定
```

全部「届く」は、全部「だれでも入れる」と同じです。

## 自分で書いてみよう　`I01-CLOUD-003-H1`

届くかを判定する`sg_check.py`と、山田さんの構成を直した`arch.json`を作ります。

```mermaid
flowchart TD
  S["sg_check.py"] --> R["rule_allows<br>ポートと相手が合うか"]
  S --> C["can_reach<br>道（層）と入館証（ルール）"]
  S --> F["find_risks<br>4種類の危ないところ"]
  A["arch.json"] --> OK["必要な3本だけ届く<br>危ないところ 0件"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`sg_check.py`に、セキュリティグループのルールと置き場所から、だれがだれに届くかを判定し、危ないところを見つける関数を書きます。

- `rule_allows(rule, port, source_group)`：1つのルールが、その相手からのそのポートを通すか
- `can_reach(arch, src, dst, port)`：インターネットやリソースから、相手のポートに届くか
- `find_risks(arch)`：インターネットから直接届く・管理用のポートを全員に開けている、などの危ないところを並べる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | ルールを確かめる書き方 | `rule_allows`で、全員（`0.0.0.0/0`）からか、決まったグループからかを調べる。`find_risks`で、管理用のポートか、入口の印があるかを調べ、名前の順に並べる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. ルールを確かめる書き方

**目的：** `rule_allows`は、ルールの相手が「全員（`0.0.0.0/0`）」か、「相手のグループと同じ」なら通すと判断します。インターネットからのときは相手のグループが`None`なので、グループで比べないようにします。`find_risks`は、入口の印がないリソースや、管理用のポート（22・3389）を調べます。

`A or (B and C)`は、Aが成り立つか、BとCの両方が成り立つときに`True`です。`辞書.get(キー, なかったときの値)`は、キーがなくてもエラーになりません。`sorted(辞書)`は、キーを並べたリストです。

```pycon
>>> rule = {"port": 8000, "from": "sg-alb"}
>>> source_group = None
>>> rule["from"] == "0.0.0.0/0" or (source_group is not None and rule["from"] == source_group)
False
>>> source_group = "sg-alb"
>>> rule["from"] == "0.0.0.0/0" or (source_group is not None and rule["from"] == source_group)
True
>>> res = {"tier": "db", "port": 5432}
>>> res.get("entry", False)
False
>>> sorted({"web": 1, "app": 2, "db": 3})
['app', 'db', 'web']
>>> 22 in {22, 3389}
True
```

| 行 | すること |
|---|---|
| `rule["from"] == "0.0.0.0/0" or (source_group is not None and rule["from"] == source_group)` | 全員を通すルールか、相手のグループと同じなら`True`（`rule_allows`）。インターネット（`None`）からは、グループでは通らない |
| `res.get("entry", False)` | 入口の印がなければ`False`（`find_risks`で「入口ではないのに…」を見つける） |
| `sorted({…})` | リソースの名前の順に並べる（`find_risks`の順番） |
| `22 in {22, 3389}` | 管理用のポートか（`ADMIN_PORTS`） |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `09-cloud/03-webapp/`の中の2つ（作業フォルダ`1-workspace`の中）

```bash
touch sg_check.py arch.json
```

<!-- design:09-cloud/03-webapp/sg_check.py -->
**`sg_check.py`と`arch.json`の設計**

1. <strong><code>sg_check.py</code></strong>：構成の形は、`yamada_arch.json`と同じです。
    - `ANYONE = "0.0.0.0/0"`、`ADMIN_PORTS = {22, 3389}`
    - `rule_allows(rule, port, source_group)`：ルールのポートが`port`と同じで、相手が`0.0.0.0/0`か`source_group`なら`True`。インターネットからのときは、`source_group`を`None`にする
    - `can_reach(arch, src, dst, port)`：`src`は`"internet"`かリソースの名前。`dst`のグループのルールのどれかが通せば`True`
        - `src`が`"internet"`のときは、`dst`が公開の層（`"public"`）でなければ`False`
        - それ以外は、`src`のリソースのグループを相手として調べる
    - `find_risks(arch)`：`(リソースの名前, 種類)`のリストを返す。リソースは名前の順に調べ、1つのリソースでは次の順に調べる
        1. 入口（`"entry": true`）ではないのに、インターネットから自分のポートに届く → `"インターネットから直接届く"`
        2. `0.0.0.0/0`で、22番か3389番を通すルールがある（入口でも） → `"管理用のポートを全員に開けている"`
        3. 入口ではないのに、`0.0.0.0/0`を通すルールがある（届くかどうかに関係なく） → `"入口ではないのに全員に開けている"`
        4. `publicly_accessible`が`true` → `"データベースが公開の設定"`
2. <strong><code>arch.json</code></strong>：`yamada_arch.json`を写して、次のように直します。
    - `app`をアプリの層（`"app"`）、`db`をデータベースの層（`"db"`）に置く。`db`の`publicly_accessible`は`false`
    - `sg-alb`は、`0.0.0.0/0`の443番だけ
    - `sg-app`は、`sg-alb`からの8000番だけ（22番は消す）
    - `sg-db`は、`sg-app`からの5432番だけ
ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="09-cloud/03-webapp/sg_check.py（ファイル全体の形）"
"""セキュリティグループと置き場所（サブネットの層）から、だれがだれに届くかを判定し、危ないところを見つける。"""

ANYONE = "0.0.0.0/0"
ADMIN_PORTS = {22, 3389}  # SSH と リモートデスクトップ


def rule_allows(rule, port, source_group):
    """1つの受け入れのルールが、source_group（インターネットなら None）からの port を通すか。"""
    ...  # 自分で書く


def can_reach(arch, src, dst, port):
    """src（"internet" か リソースの名前）から、dst の port に届くかを返す。"""
    ...  # 自分で書く


def find_risks(arch):
    """危ないところを (リソースの名前, 種類) のリストで返す。名前の順、その中で見つけた順。"""
    ...  # 自分で書く
```

<!-- /design -->

できたら、点検します。

```bash
python review_arch.py arch.json
```

```text
arch.json の届き方
  internet → alb :443   届く
  internet → app :8000  届かない
  internet → db  :5432  届かない
       alb → app :8000  届く
       alb → db  :5432  届かない
       app → db  :5432  届く
危ないところ：0件
```

お店に必要な3本（インターネット→alb、alb→app、app→db）だけが届きます。albからdbにも届かないので、入口が乗っ取られても、データベースまでは一歩遠くなります。

途中の段階も見てみましょう。データベースだけを、データベースの層に移して公開の設定をやめ、ルールは`0.0.0.0/0`のままにすると、次のようになります。

```text
  internet → db  :5432  届かない
危ないところ：4件
  - app: インターネットから直接届く
  - app: 管理用のポートを全員に開けている
  - app: 入口ではないのに全員に開けている
  - db: 入口ではないのに全員に開けている
```

インターネットからは届かなくなりましたが、`db`の開けすぎは残ります。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CLOUD-003-H1
```

```text
✅ 1 グループを指定したルールで届くかを決める
✅ 2 インターネットからは公開の層にだけ道がある
✅ 3 山田さんの構成の危ないところを全部見つける
✅ 4 届かなくても開けすぎは見つける
✅ 5 直した構成を書く

合格：5/5。Claudeと答え合わせをしてみよう。
```

### 本物のAWSで作りたい人へ（任意・費用あり）

ALB・ECS on Fargate・RDSは、どれも動かしている間ずっと費用がかかります。作る前に、次を守ります。

- 予算と予算の知らせを、**先に**作る（17章の「[クラウドに公開する準備](../17-cap/05-cloud.md)」で、見積もりと知らせの決め方を学べます）
- このレッスンの`arch.json`と同じ形で、セキュリティグループを作る。`0.0.0.0/0`は、ALBの443番だけ
- 作ったものを書き出しておき、練習が終わったら、その日のうちに削除する。次の日に、請求の画面で確かめる

作り方は、各サービスの公式のドキュメントにあります（このページの参考資料）。

!!! question "考えてみよう　`I01-CLOUD-003-Q2`"

    北村さんが、夜中に障害の調査をするため、「`sg-db`に、自宅のアドレスから5432番を通すルールを、一時的に足したい」と言っています。

    - このルールを足すとき、気をつけることは何ですか。
    - そもそも、ルールを足さずに調べる方法はありますか。

## Claudeと答え合わせしよう

```text
I01-CLOUD-003-H1
sg_check.py と arch.json を見て、本番のAWSで作るときに、ほかに点検したほうがよいことを教えてください。
```

!!! essential "ここが大事"

    - 届くには、道（どの層に置くか）と入館証（セキュリティグループ）の両方が必要。守るときは両方で守る
    - セキュリティグループにはallowだけを書く。相手はグループで名指しする
    - `0.0.0.0/0`は入口の443番だけ。管理用のポートは、だれにも開けない
    - データベースは、公開の設定にせず、道のない層に置き、アプリのグループからだけ通す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `internet → db`が「届く」のまま | `db`の`tier`を`"db"`にしたか。`publicly_accessible`を`false`にしたか |
| `alb → app`が「届かない」になった | `sg-app`のルールの`from`が、albのグループ名（`sg-alb`）と同じ文字か |
| 入口のalbまで「全員に開けている」と出る | 3つ目の調べ方で、`entry`が`true`のリソースを除いているか |
| `KeyError` | 構成のファイルで、`resources`の`security_group`に書いた名前が、`security_groups`にあるか |

!!! next "次のレベル"

    上級では、セキュリティグループに加えてネットワークACL・WAFで守りを重ねる、VPC Flow Logsで実際の通信を調べる、構成をTerraformで作ってレビューする、を学びます。
