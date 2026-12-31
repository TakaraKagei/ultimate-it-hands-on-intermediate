---
id: I01-CAP-004
title: コンテナとCIで届ける
level: 中級
area: 総合プロジェクト
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  docker-compose: "5.8"
sources:
  - title: "Docker Docs：Docker build cache"
    url: "https://docs.docker.com/build/cache/"
  - title: "Docker Docs：Building best practices"
    url: "https://docs.docker.com/build/building/best-practices/"
  - title: "Docker Docs：Compose file reference（services）"
    url: "https://docs.docker.com/reference/compose-file/services/"
  - title: "GitHub Docs：Workflow syntax for GitHub Actions"
    url: "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax"
---

# コンテナとCIで届ける

## このページでできるようになること

- 予約のシステムを、小さく安全なコンテナのイメージにできる
- Composeで、データを残しながら、1つのコマンドで起動できる
- CIでテストに合格してからイメージを作り、READMEに手順を残せる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `17-cap/app/`の`main.py`・`web.py`・`static/`・`db/`・`tests/` | 01〜03で作った |
| `17-cap/app/requirements.txt`・`requirements-dev.txt`・`.dockerignore` | 自分で作る |
| `17-cap/app/Dockerfile`・`compose.yaml` | 自分で作る |
| `17-cap/app/.github/workflows/ci.yml`・`README.md` | 自分で作る |

!!! mydiagram "今回作るアーキテクチャ"

    17章の最初に描いた自分の構成図（`17-cap/01-design/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のCI・コンテナのイメージ・ボリュームのところです
    - 図のイメージに、Dockerfileとcompose.yamlを書きこもう

## 案件の場面

!!! case "Issue #93　「納品の準備」"

    **森店長より：**
    来週から、お店のパソコンで動かしてみたいです。私でも起動できますか。

    **佐倉さん：** 納品では、「自分のパソコンでは動く」では足りない。誰が、どのパソコンで起動しても同じように動くよう、**コンテナ**にしよう。変更のたびにテストが自動で走る**CI**も用意する。最後に、起動のしかたを**README**に書く。READMEは、未来の自分とチームへの手紙だよ。

!!! info "初級の復習"

    小さく安全なイメージの作り方は「[小さく安全なイメージ](../08-virt/03-small-image.md)」、CIは「[テストからデプロイまでのパイプライン](../10-devops/01-pipeline.md)」で学びました。初級の「[GitHubで仕上げよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/17-cap/05-release/)」で書いたREADMEも思い出しましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    納品の準備は、**お弁当の宅配**です。

    - コンテナは、おかずとご飯を詰めた**お弁当箱**です。どの家で開けても、同じお弁当が出てきます（どのパソコンでも同じように動く）
    - ボリュームは、お弁当箱とは別の**保冷バッグ**です。お弁当箱を新しくしても、中の大事なもの（予約のデータ）は残ります
    - CIは、出発前の**検品**です。味見（テスト）に合格したお弁当だけを詰めます
    - READMEは、**温め方の説明書**です

    **例えが合わないところ：** お弁当は食べたら終わりですが、システムは何度も作り直します。だから、作り直しても同じものができ（固定したバージョン）、データが消えない仕組みが大事です。

```mermaid
flowchart LR
  PUSH["git push"] --> CI["CI<br>test → build"]
  CI -->|"合格"| IMG["イメージ"]
  IMG --> RUN["docker compose up"]
  RUN --> APP["コンテナ<br>web:app"]
  APP --> VOL[("ボリューム<br>cafe-data<br>/data/cafe.db")]
```

## 仕組みを知ろう

### イメージ：小さく・安全に・速く作る

| 工夫 | 理由 |
|---|---|
| 2段で作る（1段目でライブラリ、2段目は必要なものだけ） | イメージを小さくし、作るための道具を本番に持ち込まない |
| `requirements.txt`を先にコピーして`pip install`し、アプリは後でコピー | Dockerは、変わった層から後を作り直す。アプリだけを変えたとき、ライブラリを入れ直さずに済む |
| `USER`でroot以外にする | Dockerのドキュメントも、権限がいらないならroot以外のユーザーにするよう勧めている |
| `.dockerignore`で`.venv`・`*.db`・`.env`を外す | 手元のデータベースや秘密の値をイメージに入れない |
| ライブラリのバージョンを`==`で固定する | いつ作り直しても、同じものが入る |

`requirements.txt`は動かすのに必要なものだけ、`requirements-dev.txt`はテストの道具も足したものです。イメージには、テストの道具を入れません。

### データの置き場所

コンテナは作り直すと、中のファイルが消えます。SQLiteのファイルを`/data/cafe.db`（環境変数`CAFE_DB`）に置き、`/data`に**名前付きボリューム**をつなぎます。

```mermaid
flowchart TB
  subgraph old["古いコンテナ"]
    A1["web:app"]
  end
  subgraph new["新しいコンテナ"]
    A2["web:app"]
  end
  A1 -.->|"/data"| V[("cafe-data")]
  A2 -->|"/data"| V
```

### CI：テストに合格してから作る

```yaml
jobs:
  test:      # pip install -r requirements-dev.txt → python -m pytest -q
  build:
    needs: test   # test に合格したときだけ動く
```

GitHub Actionsは、リポジトリのいちばん上の`.github/workflows/`にあるファイルを読みます。このレッスンでは`17-cap/app/`の中に作ります。このフォルダだけで1つのリポジトリを作ると、CIが動きます。

!!! info "現場では"

    - READMEには「起動」「テスト」「設定」を必ず書きます。新しく入った人が、READMEだけで動かせるかを確かめてもらうとよいです
    - SQLiteは、1台で動かすお店のシステムには十分です。何台ものサーバーで動かすなら、PostgreSQLに移します（7章・8章）
    - イメージに秘密の値（パスワード・キー）を入れません。`ENV`に書いた値は、イメージに残ります

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>名前付きボリューム（Named volume） | Dockerが管理する、コンテナとは別のデータの置き場所 |
| ☆ヘルスチェック（Health check） | アプリが答えているかを、決まった間隔で確かめる仕組み |
| ☆ビルドキャッシュ（Build cache） | 前に作った層を使い回して、ビルドを速くする仕組み |

!!! question "考えてみよう　`I01-CAP-004-Q1`"

    北村さんが、Dockerfileを次のように書きました。

    ```dockerfile
    FROM python:3.14-slim
    WORKDIR /app
    COPY . .
    RUN pip install -r requirements.txt
    CMD ["uvicorn", "web:app", "--host", "0.0.0.0"]
    ```

    - 動きますが、困ることが3つ以上あります。挙げてください。
    - `.dockerignore`がなく、手元に`cafe.db`と`.env`があったら、何が起きますか。

## 自分で書いてみよう　`I01-CAP-004-H1`

納品に必要な7つのファイルを作ります。

```mermaid
flowchart TD
  R["requirements.txt<br>requirements-dev.txt"] --> D["Dockerfile<br>2段・USER・CAFE_DB"]
  I[".dockerignore"] --> D
  D --> C["compose.yaml<br>ports・volume・healthcheck"]
  R --> CI[".github/workflows/ci.yml<br>test → build"]
  C --> RM["README.md<br>起動・テスト・設定"]
  CI --> RM
```

**作るファイル：** `17-cap/app/`の中の7つ（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/17-cap/app
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
mkdir -p .github/workflows
touch requirements.txt requirements-dev.txt .dockerignore Dockerfile compose.yaml .github/workflows/ci.yml README.md
```

それぞれのファイルの形は、前の章で一般形を見ました。`Dockerfile`と`.dockerignore`は08章03、`compose.yaml`は08章02、ワークフローは10章01です。`requirements.txt`は、次の形です。

```text title="一般形"
パッケージ名==版
-r 別のファイル     # 別のファイルに書いたパッケージも、まとめて入れる
```

<!-- design:17-cap/app/Dockerfile -->
**`17-cap/app/`の7つのファイルの設計**

1. <strong><code>requirements.txt</code></strong>：`fastapi==0.168.4`と`uvicorn==0.58.0`。<strong><code>requirements-dev.txt</code></strong>：1行目に`-r requirements.txt`、続けて`pytest==9.2.0`と`httpx2==2.18.1`（`TestClient`が使う）。
2. <strong><code>.dockerignore</code></strong>：`.venv/`、`__pycache__/`、`.pytest_cache/`、`*.db`、`.env`、`.git/`、`.github/`、`tests/`。
3. <strong><code>Dockerfile</code></strong>：
    - 1段目（`FROM python:3.14-slim AS build`）：`/venv`に仮想環境を作り、`requirements.txt`をコピーして`pip install --no-cache-dir`
    - 2段目（`FROM python:3.14-slim`）：`useradd`で`app`ユーザーを作り、`/data`を作って`app`のものにする。`/venv`を1段目からコピーする
    - `WORKDIR /app`にして、`main.py`・`web.py`・`db/`・`static/`をコピーする
    - `USER app`。`ENV`で`PATH=/venv/bin:$PATH`と`CAFE_DB=/data/cafe.db`
    - `CMD ["uvicorn", "web:app", "--host", "0.0.0.0", "--port", "8000"]`
4. <strong><code>compose.yaml</code></strong>：
    - サービス`app`を`build: .`で作り、`ports`は`"8000:8000"`
    - `volumes`で`cafe-data:/data`をつなぎ、いちばん下の`volumes:`に`cafe-data:`を書く
    - `healthcheck`の`test`は、次の形にする

    ```yaml
    test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/')"]
    ```

5. <strong><code>.github/workflows/ci.yml</code></strong>：`on`は`main`への`push`と`pull_request`。
    - job`test`：`actions/checkout@v7`と`actions/setup-python@v7`（`python-version: "3.14"`）を使う
    - その後、`pip install -r requirements-dev.txt`と`python -m pytest -q`を実行する
    - job`build`：`needs: test`。`actions/checkout@v7`の後、`docker build -t cafe-reserve .`
6. <strong><code>README.md</code></strong>：次の見出しを作ります。
    - `## 必要なもの`
    - `## 起動のしかた`：`docker compose up -d --build`、止め方、データの消し方
    - `## テストのしかた`：仮想環境・`requirements-dev.txt`・`python -m pytest -q`
    - `## 設定`：`CAFE_DB`の表
    - `## 構成`
<!-- /design -->

できたら、コンテナで起動します。

```bash
docker compose up -d --build
docker compose ps
```

```text
 Volume app_cafe-data Created
 Network app_default Created
 Container app-app-1 Created
 Container app-app-1 Started
NAME        IMAGE     COMMAND                  SERVICE   CREATED          STATUS                    PORTS
app-app-1   app-app   "uvicorn web:app --h…"   app       12 seconds ago   Up 12 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
```

`(healthy)`になったら、ブラウザで`http://localhost:8000/`を開き、登録してみます。その後、root以外のユーザーで動き、データが`/data`にあることを確かめます。

```bash
docker compose exec app id
docker compose exec app ls -l /data
```

```text
uid=10001(app) gid=10001(app) groups=10001(app)
total 36
-rw-r--r-- 1 app app 32768 Dec 22 11:13 cafe.db
```

登録してから、コンテナを作り直しても、ログインできることを確かめます。

```bash
docker compose down
docker compose up -d
```

`docker compose down`はコンテナを消しますが、ボリュームは残すので、登録したお客さまでそのままログインできます。データも消すときは`docker compose down -v`です。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CAP-004-H1
```

```text
✅ 1 ライブラリを固定する
✅ 2 小さく安全なイメージを作る
✅ 3 データを残して動かす
✅ 4 CIでテストしてからビルドする
✅ 5 READMEに手順を書く

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックは、DockerやGitHubを動かさずに、ファイルの中身（命令の順番、ボリュームの場所、jobのつながり）を確かめます。実際に動くかは、上の手順で確かめましょう。

!!! question "考えてみよう　`I01-CAP-004-Q2`"

    お店のパソコンで動かし始めて1か月後、パソコンが壊れました。

    - 予約のデータを失わないために、今のうちにしておくことは何ですか。
    - 新しいパソコンで元どおりに動かすまでの手順を、READMEに書くとしたら、どう書きますか。

## Claudeと答え合わせしよう

```text
I01-CAP-004-H1
README.md を読んで、初めての人がこの手順だけで起動とテストができるかを見てください。
```

!!! essential "ここが大事"

    - イメージは2段で小さく、root以外で動かし、秘密の値と手元のデータを入れない
    - 変わりにくいもの（ライブラリ）を先に、変わりやすいもの（アプリ）を後にコピーする
    - データはボリュームに置き、コンテナを作り直しても残す
    - CIでテストに合格してから作る。READMEに、起動・テスト・設定を書く

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `unable to open database file` | `/data`を`app`ユーザーのものにしたか（`chown app /data`）。ボリュームを`/data`につないだか |
| `port is already allocated`（8000番が使われている） | 02・03で起動した`uvicorn`が、別のターミナルで動いたままでないか。Ctrl+Cで止める |
| ブラウザでつながらない | `--host 0.0.0.0`で起動したか。`ports`が`"8000:8000"`か |
| いつまでも`(health: starting)` | `docker compose logs app`でエラーを見る。ヘルスチェックのURLが`http://localhost:8000/`か |
| CIでテストが`ModuleNotFoundError` | `requirements-dev.txt`を入れたか。リポジトリのいちばん上で`pytest`を実行しているか |

!!! next "次のレベル"

    上級では、イメージの脆弱性の検査、イメージへの署名、本番のデプロイの自動化（CD）、データベースの自動バックアップを学びます。
