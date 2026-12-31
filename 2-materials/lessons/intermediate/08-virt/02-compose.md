---
id: I01-VIRT-002
title: Docker Composeで組み立てる
level: 中級
area: コンテナ
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  docker: "29.10"
  compose: "5.8"
  postgresql: "18.7"
  redis: "8.12"
sources:
  - title: "Docker Docs：Docker Compose"
    url: "https://docs.docker.com/compose/"
  - title: "Docker Docs：Compose file reference — services"
    url: "https://docs.docker.com/reference/compose-file/services/"
  - title: "Docker Docs：Control startup order"
    url: "https://docs.docker.com/compose/how-tos/startup-order/"
  - title: "Docker Docs：Set environment variables（.env）"
    url: "https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/"
---

# Docker Composeで組み立てる

## このページでできるようになること

- いくつものコンテナの組み合わせを、`compose.yaml`の1つのファイルに書ける
- `healthcheck`と`depends_on`で、準備ができた順に起動できる
- パスワードを`compose.yaml`に書かず、`.env`から渡せる
- キャッシュ（Redis）を足すと、何が速くなるかを測って確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/02-compose/api/` | 最初からある（予約API。`REDIS_URL`があればキャッシュを使う） |
| `08-virt/02-compose/.env.example` | 最初からある（`.env`の見本） |
| `08-virt/02-compose/compose.yaml` | 自分で作る（`I01-VIRT-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    08章の最初に描いた自分の構成図（`08-virt/01-volume-network/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の3つのコンテナ（API・データベース・キャッシュ）を、compose.yamlの1つで立ち上げる仕組みです
    - 図の各コンテナに、compose.yamlのサービス名（api・db・cache）を書きこもう

## 案件の場面

!!! case "Issue #63　開発環境をコマンド1つで立ち上げたい"

    **佐倉さんより：**
    来月から、新しいメンバーが2人入ります。今は、北村さんの`up.sh`と、口頭の説明で環境を作っていますが、毎回だれかが半日つきっきりです。
    それと、店長から「メニューの画面が遅い」と言われています。キャッシュを入れて速くしたいです。

    **北村さん：** API・データベース・キャッシュの3つを、`compose.yaml`に書こう。`docker compose up`の1つで、だれでも同じ環境が立ち上がるようにする。

## まずイメージをつかもう

!!! analogy "例えると"

    `compose.yaml`は、お店の**開店準備の指示書**です。
    「冷蔵庫（データベース）の電源を入れ、冷えたのを確かめる」「コーヒーマシン（キャッシュ）を温める」「両方の準備ができたら、レジ（API）を開ける」。順番と、「準備できた」の確かめ方まで書いておけば、新人でも同じように開店できます。
    `up.sh`は手順を1つずつ書いたメモでしたが、`compose.yaml`は**できあがりの形**を書いた指示書です。Composeが、今の状態と見比べて、足りないものだけを用意します。

    **例えが合わないところ：** 開店準備の指示書は、人が読んで解釈できます。`compose.yaml`は字下げ（スペースの数）1つで意味が変わり、間違えると動きません。

```mermaid
flowchart LR
  Y["compose.yaml"] --> UP["docker compose up -d"]
  UP --> NET["ネットワーク（自動）"]
  UP --> VOL[("ボリューム db-data")]
  UP --> DB["db<br>postgres:18"]
  UP --> CA["cache<br>redis:8"]
  DB -- "healthy" --> API["api<br>build: ./api"]
  CA -- "healthy" --> API
  API --> P(("localhost:8000"))
```

## 仕組みを知ろう

### compose.yamlの形

```yaml title="一般形"
services:
  サービスの名前:
    image: イメージ名:タグ          # または build: Dockerfileのあるフォルダ
    ports:
      - "パソコンのポート:コンテナのポート"
    environment:
      環境変数の名前: 値            # ${名前} と書くと、.env の値が入る
    volumes:
      - ボリューム名:コンテナの中のフォルダ
    depends_on:
      サービスの名前:
        condition: service_healthy  # そのサービスの準備ができてから起動する
    healthcheck:
      test: ["CMD", "コマンド", "引数"]   # 準備できたかを確かめるコマンド
      interval: 間隔                # 例：2s（2秒ごと）
      retries: 回数                 # あきらめるまでの回数
volumes:
  ボリューム名:
```

たとえば、データベースだけなら、次のようになります。

```yaml
services:          # 動かすコンテナ（サービス）の一覧
  db:              # サービスの名前。ほかのサービスから、この名前で呼べる
    image: postgres:18
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}   # .env の値が入る
    volumes:
      - db-data:/var/lib/postgresql
volumes:           # 名前付きボリュームの一覧
  db-data:
```

Composeは、サービスのために**ネットワークを自動で作り**、すべてのサービスをそこにつなぎます。だから、前のレッスンの`docker network create`は要らず、`db`というサービスの名前で通信できます。

| `up.sh`（前のレッスン） | `compose.yaml` |
|---|---|
| `docker network create cafe-net` | 自動で作られる |
| `docker run -d --name cafe-db -v … postgres:18` | `services:`の`db:` |
| `until pg_isready …; do sleep 1; done` | `healthcheck:`と`depends_on:`の`condition: service_healthy` |
| `-e POSTGRES_PASSWORD=practice` | `${POSTGRES_PASSWORD}`（値は`.env`に書く） |

### 起動の順番と「準備できた」

`depends_on`だけを書くと、Composeは**起動の順番**しか守りません。データベースのコンテナが「起動した」ことと、「接続を受け付けられる」ことは違います。`healthcheck`で「準備できた」の確かめ方を書き、`condition: service_healthy`で、それを待ってから起動させます。

```mermaid
sequenceDiagram
  participant C as Compose
  participant DB as db
  participant API as api
  C->>DB: 起動
  loop 2秒ごと（healthcheck）
    C->>DB: pg_isready
    DB-->>C: まだ / OK
  end
  Note over DB: healthy
  C->>API: 起動（condition: service_healthy）
```

### キャッシュ

**キャッシュ**は、時間のかかる結果を、すぐ取り出せる場所に一時的に置いておく仕組みです。予約APIの`/menu`は、データベースからの集計に時間がかかる（つもりの）処理です。`REDIS_URL`があると、結果を**Redis**（メモリにデータを置く、とても速いデータベース）に30秒置き、その間は集計せずに返します。

!!! info "現場では"

    `compose.yaml`は、リポジトリに入れて、チームで共有します。パスワードなどは`.env`に書き、`.env`は`.gitignore`に入れてGitに入れません。代わりに`.env.example`（見本）を入れておき、新しい人は`cp .env.example .env`から始めます。キャッシュは速くなる一方で、「古い値が出る」問題も生みます（Q2で考えます）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Docker Compose | いくつものコンテナの組み合わせを、1つのファイルに書いて、まとめて動かす道具 |
| <span class="term-star">★</span>ヘルスチェック（Health check） | サービスが正しく動いていて、使える状態かを定期的に確かめる仕組み |
| <span class="term-star">★</span>キャッシュ（Cache） | 時間のかかる結果を一時的に置いておき、次からすぐ返す仕組み |
| ☆Redis | メモリにデータを置く、とても速いデータベース。キャッシュによく使われる |
| ☆.env | 環境ごとに違う値や、秘密の値を書いておくファイル。Gitに入れない |

!!! question "考えてみよう　`I01-VIRT-002-Q1`"

    前のレッスンの`up.sh`と比べて考えてください。

    - `up.sh`では「なければ作る」を自分で書きましたが、`docker compose up -d`は、何回実行しても大丈夫です。なぜだと思いますか。
    - `compose.yaml`をGitに入れてチームで共有すると、どんな良いことがありますか。

## 自分で書いてみよう　`I01-VIRT-002-H1`

Issue #63のために、`compose.yaml`を書きます。

```mermaid
flowchart TD
  E["cp .env.example .env"] --> Y["compose.yaml を書く"]
  Y --> CFG["docker compose config<br>（書き方の確認）"]
  CFG --> UP["docker compose up -d"]
  UP --> T["curl で /menu を2回<br>キャッシュの効き目を測る"]
  T --> D["docker compose down"]
```

**作るファイル：** `08-virt/02-compose/compose.yaml`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/08-virt/02-compose
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
cp .env.example .env
touch compose.yaml
```

<!-- design:08-virt/02-compose/compose.yaml -->
**`08-virt/02-compose/compose.yaml`の設計**

1. 1行目に、何をするファイルかをコメント（`#`）で書きます。
2. `services:`の下に、3つのサービスを**自分で考えて**書きます。

    | サービス | 決まり |
    |---|---|
    | `api` | `build: ./api`。`ports`は`"8000:8000"`。`environment`に`DATABASE_URL`（`postgresql://postgres:${POSTGRES_PASSWORD}@db:5432/postgres`）と`REDIS_URL`（`redis://cache:6379/0`）。`depends_on`で、`db`と`cache`の両方を`condition: service_healthy`で待つ |
    | `db` | `image: postgres:18`。`environment`の`POSTGRES_PASSWORD`は`${POSTGRES_PASSWORD}`。`volumes`で`db-data`を`/var/lib/postgresql`につなぐ。`healthcheck`の`test`で`pg_isready -h localhost -U postgres`を使う。`ports`は書かない |
    | `cache` | `image: redis:8`。`healthcheck`の`test`で`redis-cli ping`を使う。`ports`は書かない |

3. いちばん下に`volumes:`を書き、その下に`db-data:`を書きます。

**書き方のヒント**

- 字下げは、スペース2つずつ。タブは使えない
- `healthcheck`は、`test: ["CMD", "pg_isready", "-h", "localhost", "-U", "postgres"]`のように、コマンドを1語ずつリストで書く。`interval: 2s`（確かめる間隔）、`retries: 15`（あきらめるまでの回数）も書くとよい
- `depends_on`で条件を付けるときは、`db:`の下に`condition: service_healthy`を字下げして書く
- パスワードの値（`practice`）は、`compose.yaml`には書かない
<!-- /design -->

書けたら、まず書き方を確かめます。`docker compose config`は、`.env`の値を入れたあとの設定を表示します。エラーが出たら、字下げを見直しましょう。

```bash title="一般形"
docker compose config        # .env の値を入れたあとの設定を表示する（書き方の確認）
docker compose up -d         # すべてのサービスを、裏で起動する（何回実行してもよい）
docker compose ps            # サービスの状態の一覧
docker compose down [-v]     # すべて止めて消す（-v を付けると、ボリュームも消す）
```

```bash
docker compose config
```

起動します。

```bash
docker compose up -d
docker compose ps
```

```text
NAME                 SERVICE   STATUS                   PORTS
02-compose-api-1     api       Up Less than a second    0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
02-compose-cache-1   cache     Up 2 seconds (healthy)   6379/tcp
02-compose-db-1      db        Up 2 seconds (healthy)   5432/tcp
```

`db`と`cache`が`healthy`になってから、`api`が起動しました。コンテナの名前は「フォルダ名-サービス名-番号」です。数秒待ってから、メニューを2回取り出して、かかった時間を比べます。

```bash
curl -s -o /dev/null -D - -w "time=%{time_total}\n" http://localhost:8000/menu | grep -iE "x-cache|time="
curl -s -o /dev/null -D - -w "time=%{time_total}\n" http://localhost:8000/menu | grep -iE "x-cache|time="
```

長いコマンドなので、部分ごとに見ます。

| 部分 | すること |
|---|---|
| `-s` | 進み具合を表示しない |
| `-o /dev/null` | 本文は捨てる |
| `-D -` | 見出し（ヘッダー）を画面に出す |
| `-w "time=%{time_total}\n"` | 最後に、かかった秒数を表示する |
| `grep -iE "x-cache\|time="` | 大文字・小文字を区別せず（`-i`）、`x-cache`か`time=`を含む行だけを残す（`-E`は正規表現の`\|`を使う指定） |

```text
x-cache: MISS
time=0.560545
x-cache: HIT
time=0.004945
```

1回目はキャッシュになく（MISS）、集計に0.5秒かかりました。2回目はキャッシュから返した（HIT）ので、100倍以上速くなりました（時間は、パソコンによって違います）。ログは`docker compose logs api`で見られます。

止め方は2つあります。

| コマンド | コンテナ・ネットワーク | ボリューム（データ） |
|---|---|---|
| `docker compose down` | 消す | **残る** |
| `docker compose down -v` | 消す | **消える** |

```bash
docker compose down
```

動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-VIRT-002-H1
```

```text
✅ 1 3つのサービス
✅ 2 データベースのデータを残す
✅ 3 パスワードはenvファイルから
✅ 4 準備ができてから起動する
✅ 5 APIだけを外に出す

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-VIRT-002-Q2`"

    キャッシュを入れて、メニューは速くなりました。ところが、店長がカフェラテを550円から580円に値上げして、データベースを書きかえたのに、お客さまの画面には、しばらく550円と表示されていました。

    - なぜでしょうか。`api/app.py`の`/menu`を読んで説明してください。
    - どうすれば、値上げがすぐ画面に出るようになるでしょうか。2つ考えてください。

## Claudeと答え合わせしよう

```text
I01-VIRT-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - いくつものコンテナの組み合わせは、`compose.yaml`に「できあがりの形」として書き、チームで共有する
    - `depends_on`は順番だけ。`healthcheck`と`condition: service_healthy`で「準備できた」を待つ
    - パスワードは`.env`に書き、Gitに入れない。見本の`.env.example`を共有する
    - キャッシュは速くなるが、古い値が出ることがある。いつ消すかを決めておく

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `The "POSTGRES_PASSWORD" variable is not set. Defaulting to a blank string.`と出て、`db`が止まる | `cp .env.example .env`で`.env`を作ったか。`compose.yaml`と同じフォルダにあるか |
| `docker: unknown command: docker compose` | Composeが入っていない。00章「中級の道具をそろえよう」を見る |
| `yaml: line 5: mapping values are not allowed in this context` | 字下げや`:`のあとのスペースを確かめる。タブを使っていないか |
| `Bind for :::8000 failed: port is already allocated` | 前のレッスンの`cafe-api`が動いている。`08-virt/01-volume-network`で`./down.sh` |
| `dependency failed to start: container 02-compose-db-1 exited (1)` | `docker compose logs db`で理由を見る。ボリュームの場所が`/var/lib/postgresql`か、`.env`があるか |

!!! next "次のレベル"

    上級では、開発用と本番用でComposeの設定を分ける方法、コンテナを何台かに増やして負荷を分ける方法、キャッシュの消し方の設計（16章）を学びます。
