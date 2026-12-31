---
id: I01-VIRT-001
title: ボリュームとネットワーク
level: 中級
area: コンテナ
required: true
time_min: 110
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  docker: "29.10"
  postgresql: "18.7"
sources:
  - title: "Docker Docs：Volumes"
    url: "https://docs.docker.com/engine/storage/volumes/"
  - title: "Docker Docs：Networking overview"
    url: "https://docs.docker.com/engine/network/"
  - title: "Docker Docs：Bridge network driver"
    url: "https://docs.docker.com/engine/network/drivers/bridge/"
  - title: "Docker Hub：postgres（公式イメージ）"
    url: "https://hub.docker.com/_/postgres"
---

# ボリュームとネットワーク

## このページでできるようになること

- 案件の構成を図に描き、AIのレビューを手がかりに直せる
- コンテナを消すとデータが消える理由を説明し、ボリュームでデータを残せる
- 自分で作ったネットワークを使い、コンテナどうしを名前で通信させられる
- コンテナの中の`localhost`が何を指すかを説明できる
- 起動と停止の手順を、何回実行しても安全なスクリプトにまとめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/01-volume-network/api/` | 最初からある（予約APIと、そのDockerfile） |
| `08-virt/01-volume-network/up.sh` | 自分で作る（`I01-VIRT-001-H1`） |
| `08-virt/01-volume-network/down.sh` | 自分で作る（`I01-VIRT-001-H1`） |
| `08-virt/01-volume-network/architecture.drawio` | 自分で描く（`I01-VIRT-001-D1`） |

## 案件の場面

!!! case "障害の報告　サーバーを入れ直したら、予約が全部消えた"

    **山田さんより：**
    テスト用のサーバーで、データベースのコンテナを`docker rm -f`して作り直したら、入れていた予約が全部消えました…。本番でも同じことをしていたら、と思うとぞっとします。
    それと、予約APIのコンテナから、`localhost`でデータベースにつなごうとすると、`Connection refused`になります。

    **北村さん：** コンテナは「使い捨て」が前提なんだ。消えて困るデータは、コンテナの外の**ボリューム**に置く。そして、コンテナどうしは**ネットワーク**でつなぐ。手順をスクリプトにして、だれがやっても同じになるようにしよう。

!!! info "初級の復習"

    コンテナとイメージ、`docker run`の基本は、初級の「[Dockerでコンテナを動かそう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/08-virt/02-docker/)」と「[Dockerfileを書こう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/08-virt/03-dockerfile/)」で学びました。

## まず想像で構成図を描こう　`I01-VIRT-001-D1`

仕組みを学ぶ前に、この案件の構成を、頭の中にあるイメージで図にしてみます。まちがえてかまいません。描いた図はClaudeにレビューしてもらって直し、**この章で作るアーキテクチャ**として、章の最後まで使います。

**作るファイル：** `08-virt/01-volume-network/architecture.drawio`

!!! tip "draw.ioの使い方"

    使い方は、03章の「[まず想像で構成図を描こう](../03-net/01-subnet.md)」にまとめてあります。図形には役割の分かる名前を付け、矢印の両端を図形につなぎます。AIに見えている形は、`python diagram.py 08-virt/01-volume-network/architecture.drawio`で確かめられます。

### 描くもの

こもれび珈琲の予約システムを、手元のDockerで組み立てます。予約API・データベース・キャッシュを、それぞれコンテナで動かします。

描き方は2つから選べます。何も見ずに描きたい人は、1つめのタブだけを読もう。

=== "流れから描く"

    次の流れが、図から読み取れるようにします。

    - ブラウザから、予約APIのコンテナに届くまで
    - 予約APIのコンテナが、データベースとキャッシュに、名前でつなぐ道
    - コンテナを作り直しても、予約のデータが消えない仕組み

=== "文章を図に直す"

    次の文章を、図に直そう。太字が図形、「〜に」「〜から」が矢印です。

    1. **ブラウザ**は、`localhost:8000`で、**予約API**のコンテナにつなぐ（-p 8000:8000）
    2. 予約APIは、同じ**ネットワーク**（cafe-net）の中で、**データベース**（PostgreSQL）のコンテナに、`cafe-db:5432`と名前でつなぐ
    3. 予約APIは、メニューを**キャッシュ**（Redis）のコンテナに置いて、速く返す
    4. データベースのデータは、**ボリューム**（cafe-data）に置く。データベースのポートは、外に出さない

### 確かめる

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-VIRT-001-D1
```

チェックが見るのは、骨組み（だれが、何を通って、どこにつながるか）だけです。足りない部品や、もっと良い置き方は、Claudeに見てもらいます。

### Claudeにレビューしてもらう

```text
I01-VIRT-001-D1
architecture.drawio をレビューしてください。「描くもの」の流れに合わないところや、足りない部品を教えてください。答えは言わずに、ヒントからお願いします。
```

言われたことは、すぐに直さないで、どの流れに関係するかを確かめてから直そう。

!!! mydiagram "これが、この章で作るアーキテクチャ"

    レビューで直した図を、この章のあいだ使います。このあとのレッスンでは、最初にこの図を開き、「今回作るのは図のどこか」を確かめてから進めます。

    このレッスンを読み終えたら、もう一度図を見直そう。分かったことを書きこんだり、まちがいに気づいたところを直したりしてかまいません。

## まずイメージをつかもう

!!! analogy "例えると"

    コンテナは、**レンタルのキッチンカー**です。必要なときに借りて、返すときは中をきれいにして返します。次に借りるキッチンカーは、まっさらな別の車です。
    だから、大事な食材（データ）をキッチンカーの冷蔵庫に入れっぱなしにすると、返したときに一緒になくなります。食材は、自分の**倉庫**（ボリューム）に置いておき、借りたキッチンカーにつないで使います。
    そして、何台かのキッチンカーで仕事をするときは、同じ**駐車場**（ネットワーク）に停め、「カレー号」「ドリンク号」と名前で呼び合います。

    **例えが合わないところ：** 本物の倉庫は、だれのものか分かりますが、名前を付けずに作ったボリューム（名前のないボリューム）は、長い番号しか付かず、何のデータか分からないまま溜まっていきます。

```mermaid
flowchart LR
  subgraph NET["ネットワーク cafe-net（駐車場）"]
    API["cafe-api<br>予約API"] -- "cafe-db:5432<br>名前で呼ぶ" --> DB["cafe-db<br>PostgreSQL"]
  end
  DB --- VOL[("ボリューム cafe-data<br>（倉庫）")]
  YOU(("ブラウザ")) -- "localhost:8000<br>-p 8000:8000" --> API
```

## 仕組みを知ろう

### コンテナの中のデータは、コンテナと一緒に消える

コンテナの中で書いたファイルは、そのコンテナの中にだけあります。`docker rm`でコンテナを消すと、一緒に消えます。新しく`docker run`したコンテナは、イメージから作られた、まっさらな状態です。

**ボリューム**は、Dockerが管理する、コンテナの外の保存場所です。`-v ボリューム名:コンテナの中の場所`でつなぐと、その場所に書いたデータはボリュームに残り、コンテナを作り直しても、同じボリュームをつなげば読めます。

```mermaid
flowchart TD
  subgraph NO["ボリュームなし"]
    A1["cafe-db（1台目）<br>予約を書く"] -->|"docker rm"| A2["消える"]
    A3["cafe-db（2台目）"] --> A4["まっさら<br>予約がない"]
  end
  subgraph YES["名前付きボリューム cafe-data"]
    B1["cafe-db（1台目）"] --> V[("cafe-data")]
    B2["cafe-db（2台目）"] --> V
    V --> B3["予約が残っている"]
  end
```

!!! warning "postgres:18のデータの場所"

    PostgreSQL 18の公式イメージでは、ボリュームをつなぐ場所が`/var/lib/postgresql`に変わりました。古い記事にある`/var/lib/postgresql/data`につなぐと、起動してすぐにエラーで止まります。

### コンテナどうしの通信

| 書き方 | 意味 |
|---|---|
| `localhost`（コンテナの中で） | **そのコンテナ自身**。ほかのコンテナではない |
| `-p 8000:8000` | パソコンの8000番に来た通信を、コンテナの8000番に転送する（外から使えるようにする） |
| 自分で作ったネットワーク | 同じネットワークのコンテナは、**コンテナの名前**で相手を見つけられる |

Dockerが最初から用意しているネットワーク（`bridge`）では、名前で相手を見つけられません。`docker network create`で、自分のネットワークを作ります。

```mermaid
flowchart TD
  subgraph C1["cafe-api コンテナ"]
    L["localhost:5432<br>→ 自分の中を探す<br>→ Connection refused"]
  end
  subgraph C2["cafe-db コンテナ"]
    P["PostgreSQL :5432"]
  end
  C1 -- "cafe-db:5432<br>（同じネットワークなら名前で届く）" --> C2
```

!!! info "現場では"

    データベースのポートを`-p 5432:5432`で外に出すと、パソコンやサーバーの外からも、データベースに直接つなげるようになります。APIからしか使わないなら、ポートは出さず、ネットワークの中だけで使います。クラウドでも同じ考え方で、データベースは外から見えない場所に置きます（09章）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ボリューム（Volume） | Dockerが管理する、コンテナの外の保存場所。コンテナを消してもデータが残る |
| <span class="term-star">★</span>Dockerネットワーク | コンテナどうしをつなぐ仮想のネットワーク。自分で作ると、名前で通信できる |
| <span class="term-star">★</span>ポートの公開（-p） | パソコンのポートに来た通信を、コンテナのポートに転送すること |
| ☆冪等（べきとう） | 何回実行しても、同じ結果になること |
| ☆名前のないボリューム | 名前を付けずに作られたボリューム。長い番号だけが付く |

!!! question "考えてみよう　`I01-VIRT-001-Q1`"

    山田さんの2つの困りごとについて、考えてください（まだ実行しません）。

    - データベースのコンテナを作り直したら、予約が消えたのはなぜでしょうか。
    - 予約APIのコンテナから`localhost:5432`につなぐと、`Connection refused`になるのはなぜでしょうか。データベースのコンテナは、ちゃんと動いています。

## 動かしてみよう

Dockerが動いていることを、`docker ps`で確かめてから始めます。

### 1. ボリュームなしでは、データが消える

```bash
docker run -d --name cafe-db -e POSTGRES_PASSWORD=practice postgres:18
docker exec cafe-db psql -U postgres -c "CREATE TABLE memo (t text); INSERT INTO memo VALUES ('2/14 18:30 佐藤さま 4名');"
```

起動した直後は、`psql`が「接続できません」となることがあります。数秒待ってから、もう一度実行しましょう。予約のメモを入れたら、コンテナを消して、作り直します。

```bash
docker rm -fv cafe-db
docker run -d --name cafe-db -e POSTGRES_PASSWORD=practice postgres:18
docker exec cafe-db psql -U postgres -c "SELECT * FROM memo;"
```

`docker rm -fv`は、動いているコンテナでも止めてから消し（`-f`）、コンテナが自動で作った名前のないボリュームも一緒に消します（`-v`）。

```text
ERROR:  relation "memo" does not exist
LINE 1: SELECT * FROM memo;
                      ^
```

山田さんと同じことが起きました。`docker volume ls`を実行すると、長い番号のボリュームが見えます。postgresのイメージは、データの場所に名前のないボリュームを自動で作りますが、作り直したコンテナは、**別の**新しいボリュームを使うので、前のデータは見えません。`docker rm`の`-v`は、コンテナが自動で作った名前のないボリュームも一緒に消す指定です（名前付きボリュームは消えません）。練習で溜まらないように付けています。

### 2. 名前付きボリュームなら、データが残る

```bash title="一般形"
docker volume create ボリューム名                                  # 名前付きボリュームを作る
docker volume ls                                                   # ボリュームの一覧
docker run -v ボリューム名:コンテナの中のフォルダ … イメージ       # ボリュームを、コンテナの中のフォルダにつないで起動する
docker exec コンテナ psql -U ユーザー名 -c "SQL"                   # コンテナの中の psql で、SQLを1つ実行する
```

```bash
docker rm -fv cafe-db
docker volume create cafe-data
docker run -d --name cafe-db -e POSTGRES_PASSWORD=practice -v cafe-data:/var/lib/postgresql postgres:18
docker exec cafe-db psql -U postgres -c "CREATE TABLE memo (t text); INSERT INTO memo VALUES ('2/14 18:30 佐藤さま 4名');"
docker rm -f cafe-db
docker run -d --name cafe-db -e POSTGRES_PASSWORD=practice -v cafe-data:/var/lib/postgresql postgres:18
docker exec cafe-db psql -U postgres -c "SELECT * FROM memo;"
```

```text
            t
-------------------------
 2/14 18:30 佐藤さま 4名
(1 row)
```

コンテナを作り直しても、`cafe-data`をつなげば、予約が残っています。

### 3. ネットワークで、名前で呼ぶ

`psql`だけを動かす使い捨てのコンテナ（`--rm`）から、`cafe-db`という名前でつないでみます。

```bash
docker run --rm -e PGPASSWORD=practice postgres:18 psql -h cafe-db -U postgres -c "SELECT * FROM memo;"
```

```text
psql: error: could not translate host name "cafe-db" to address: Name or service not known
```

最初からあるネットワークでは、名前で相手を見つけられません。ネットワークを作り、`cafe-db`をつないでから、同じネットワークで試します。

```bash title="一般形"
docker network create ネットワーク名               # ネットワークを作る
docker network connect ネットワーク名 コンテナ     # 動いているコンテナを、ネットワークにつなぐ
docker run --network ネットワーク名 … イメージ     # 最初から、そのネットワークにつないで起動する
```

```bash
docker network create cafe-net
docker network connect cafe-net cafe-db
docker run --rm --network cafe-net -e PGPASSWORD=practice postgres:18 psql -h cafe-db -U postgres -c "SELECT * FROM memo;"
```

`--network cafe-net`は、そのネットワークにつないでコンテナを動かす指定、`--rm`は、終わったらコンテナを消す指定です。`psql -h cafe-db`の`-h`は、つなぐ相手（ホスト）の名前です。

今度は、予約のメモが表示されます。確かめたら、片付けます。

```bash
docker rm -f cafe-db
docker network rm cafe-net
docker volume rm cafe-data
```

## 自分で書いてみよう　`I01-VIRT-001-H1`

予約APIとデータベースを、だれが何回実行しても同じ手順で起動・停止できるように、スクリプトにまとめます。

```mermaid
flowchart TD
  N["1 ネットワーク cafe-net<br>（なければ作る）"] --> V["2 ボリューム cafe-data"]
  V --> D["3 cafe-db を起動<br>ボリュームとネットワークをつなぐ<br>ポートは出さない"]
  D --> W["4 pg_isready で<br>準備ができるまで待つ"]
  W --> B["5 docker build -t cafe-api api"]
  B --> A["6 cafe-api を起動<br>DATABASE_URL は cafe-db を指す<br>-p 8000:8000"]
```

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `08-virt/01-volume-network/up.sh`
- `08-virt/01-volume-network/down.sh`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 08-virt/01-volume-network/up.sh 08-virt/01-volume-network/down.sh
chmod +x 08-virt/01-volume-network/up.sh 08-virt/01-volume-network/down.sh
```

<!-- design:08-virt/01-volume-network/up.sh -->
**`08-virt/01-volume-network/up.sh`の設計**

1. 1行目に`#!/bin/bash`、次に何をするスクリプトかをコメントで書きます。
2. `set -euo pipefail`（途中でエラーになったら止める）と、`cd "$(dirname "$0")"`（スクリプトのあるフォルダに移る）を書きます。
3. 上の図の1〜6を、**コマンドを自分で考えて**書きます。

    | 手順 | 決まり |
    |---|---|
    | 1 ネットワーク | 名前は`cafe-net`。すでにあるときにエラーで止まらないように、`docker network inspect cafe-net`で調べて、なければ作る |
    | 2 ボリューム | 名前は`cafe-data`（`docker volume create`は、すでにあってもエラーにならない） |
    | 3 データベース | 名前は`cafe-db`、イメージは`postgres:18`。`cafe-net`につなぎ、`cafe-data`を`/var/lib/postgresql`につなぐ。パスワードは`POSTGRES_PASSWORD`で渡す。`-p`は付けない |
    | 4 待つ | `docker exec cafe-db pg_isready -h localhost -U postgres`が成功するまで、1秒ずつ待つ |
    | 5 イメージ | `api`フォルダから、`cafe-api`という名前のイメージを作る |
    | 6 API | 名前は`cafe-api`、イメージは`cafe-api`。`cafe-net`につなぎ、`-p 8000:8000`。`DATABASE_URL`に`postgresql://postgres:パスワード@cafe-db:5432/postgres`を渡す |

**書き方のヒント**

- 「なければ作る」は、`コマンドA >/dev/null 2>&1 || コマンドB`（Aが失敗したときだけBを実行する）
- 「成功するまで待つ」は、`until コマンド; do sleep 1; done`
- 長いコマンドは、行の最後に`\`を付けると、次の行に続けて書ける
<!-- /design -->

<!-- design:08-virt/01-volume-network/down.sh -->
**`08-virt/01-volume-network/down.sh`の設計**

1. 1行目に`#!/bin/bash`、次にコメントと`set -euo pipefail`を書きます。
2. `cafe-api`と`cafe-db`のコンテナを止めて消します。**ボリュームは消しません**（データを残すため）。
<!-- /design -->

書けたら、動かして確かめます。

```bash
cd 08-virt/01-volume-network
./up.sh
```

数秒待ってから、2回アクセスします。

```bash
curl http://localhost:8000/
curl http://localhost:8000/
```

```text
{"message":"こもれび珈琲 予約API","visits":1,"host":"5ca832e9863a"}
{"message":"こもれび珈琲 予約API","visits":2,"host":"5ca832e9863a"}
```

`host`はコンテナのIDで、人によって違います。止めて、もう一度起動します。

```bash
./down.sh
./up.sh
curl http://localhost:8000/
```

`host`（コンテナ）は新しくなったのに、`visits`は`3`に続いています。データがボリュームに残っているからです。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-VIRT-001-H1
```

```text
✅ 1 ネットワークを作る
✅ 2 データベースのデータをボリュームに残す
✅ 3 APIはデータベースを名前で指す
✅ 4 順番と待ち合わせ
✅ 5 止めてもデータは残す

合格：5/5。Claudeと答え合わせをしてみよう。
```

このチェックは、Dockerがなくても動くように、スクリプトの書き方を読み取って確かめています。実際に動くかは、上の手順で確かめましょう。

!!! question "考えてみよう　`I01-VIRT-001-Q2`"

    `up.sh`では、データベースを起動したあと、`pg_isready`で準備ができるまで待ってから、APIを起動しています。

    - 待たずにすぐAPIを起動すると、何が起きることがありますか。予約APIの`api/app.py`の`lifespan`を読んで考えてください。
    - 「待つ」をスクリプトに書く以外に、API側でできる工夫はありますか。

## Claudeと答え合わせしよう

```text
I01-VIRT-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - コンテナは使い捨て。消えて困るデータは、名前付きボリュームに置く
    - コンテナの中の`localhost`は、そのコンテナ自身。ほかのコンテナは、同じネットワークに入れて名前で呼ぶ
    - 外から使うものだけ`-p`でポートを出す。データベースは出さない
    - 起動の手順はスクリプトにし、何回実行しても安全にする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `Error: in 18+, these Docker images are configured to store database data in a format…`でdbが止まる | ボリュームを`/var/lib/postgresql/data`につないでいないか。`/var/lib/postgresql`にする |
| `Conflict. The container name "/cafe-db" is already in use` | 前のコンテナが残っている。`./down.sh`を実行してから`./up.sh` |
| `curl: (52) Empty reply from server`、`Connection reset` | APIの起動に数秒かかる。少し待ってから、もう一度アクセスする |
| APIのコンテナがすぐ止まる | `docker logs cafe-api`で理由を見る。`DATABASE_URL`のホスト名とパスワードを確かめる |
| `permission denied: ./up.sh` | `chmod +x up.sh down.sh`をしたか |

最後に、片付けます。データも消してよいときは、ボリュームとネットワークも消します。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/08-virt/01-volume-network
./down.sh
docker volume rm cafe-data
docker network rm cafe-net
```

!!! next "次のレベル"

    上級では、ボリュームのバックアップ、ホストのフォルダをつなぐ方法（バインドマウント）との使い分け、複数のサーバーにまたがるネットワーク（オーバーレイ）を学びます。
