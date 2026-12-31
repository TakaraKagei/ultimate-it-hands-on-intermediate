---
id: I01-START-002
title: 中級の道具をそろえよう
level: 中級
area: 学習の始め方
required: true
time_min: 30
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  git: "2.54"
  docker: "29.10"
sources:
  - title: "Docker Docs：Install Docker Compose"
    url: "https://docs.docker.com/compose/install/"
  - title: "Python documentation：venv"
    url: "https://docs.python.org/3/library/venv.html"
---

# 中級の道具をそろえよう

## このページでできるようになること

- 中級編を自分のパソコンに取ってきて、作業フォルダを開ける
- Docker Composeが使えるか確かめられる
- レッスンごとにブランチを作って作業できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `check.py` | 最初からある（演習の動作確認の入口） |
| `progress/` | 最初からある（自分だけのノート） |

## 案件の場面

!!! case "Issue #1　開発環境の準備"

    **北村さんより：**
    まず、手元で開発できるようにしましょう。リポジトリをForkしてcloneし、Pythonの仮想環境とDockerを準備してください。
    作業は、いつもどおりブランチを切ってからお願いします。`main`には直接コミットしないでね。

## まずイメージをつかもう

!!! analogy "例えると"

    開発環境は、**お店の厨房**です。
    包丁（Python）、レシピの記録帳（Git）、冷蔵庫や鍋のセット（Docker）が、決まった場所にそろっていないと、料理（開発）を始められません。

    **例えが合わないところ：** 厨房の道具は一度そろえれば終わりですが、開発の道具はバージョンが上がり続けます。どのバージョンで動かしたかを、記録しておくことが大事です。

```mermaid
flowchart TD
  F["GitHubの中級編<br>（公開元）"] -- "Fork" --> M["あなたのFork"]
  M -- "clone" --> L["あなたのパソコン"]
  L --> V[".venv<br>Pythonの仮想環境"]
  L --> W["1-workspace<br>作業フォルダ"]
  L --> DK["Docker<br>DBやキャッシュを動かす"]
```

## 仕組みを知ろう

### 中級で使う道具

| 道具 | 何に使うか | 初級との違い |
|---|---|---|
| Python 3.14 | プログラムを書く | 同じ |
| Git・GitHub | 変更を記録し、チームで共有する | 取り消し・rebase・PRレビューを深く使う |
| VS Code | ファイルを書く | 同じ |
| Claude Code | 答え合わせ・AIと開発する | Hooks・MCPまで使う（15章） |
| Docker | コンテナを動かす | **必須**。Composeで、いくつものコンテナを一度に動かす |
| Node.js | 画面のJavaScriptを、ブラウザの外で動かして確かめる（06章） | 新しく使う |

中級では、データベース（PostgreSQL）やキャッシュ（Redis）などを、自分のパソコンで本物に近い形で動かします。それぞれをパソコンに直接入れると、片付けが大変です。Dockerのコンテナなら、使い終わったら消すだけです。

!!! info "現場では"

    現場でも、開発者のパソコンでは、データベースなどをDocker Composeで動かすことがよくあります。全員が同じバージョンで動かせるので、「私のパソコンでは動くのに」が減ります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>開発環境 | プログラムを書いて動かすための、道具と設定のまとまり |
| <span class="term-star">★</span>Docker Compose | いくつものコンテナを、1つの設定ファイルでまとめて動かす道具 |
| ☆upstream | Forkの元になった、公開元のリポジトリ |

## 動かしてみよう

### 1. Forkしてcloneする

初級編と同じ手順です（初級の`B01-START-003`）。まず、ブラウザで<https://github.com/TakaraKagei/ultimate-it-hands-on-intermediate>を開き、右上の「Fork」→「Create fork」を押します。

続けて、ターミナルで自分のForkをcloneします。`<あなたのユーザー名>`は、自分のGitHubのユーザー名に置きかえます。

```bash
cd ~
git clone https://github.com/<あなたのユーザー名>/ultimate-it-hands-on-intermediate.git
cd ultimate-it-hands-on-intermediate
git remote add upstream https://github.com/TakaraKagei/ultimate-it-hands-on-intermediate.git
```

### 2. 仮想環境を作る

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**確認：** 次のコマンドで、使い方が表示されれば成功です。

```bash
cd 1-workspace
python check.py
```

!!! info "作業を始めるたびに"

    仮想環境は、ターミナルを開くたびに有効にし直します。各レッスンの最初のコマンドにも、有効にする行（`source …/.venv/bin/activate`）を入れています。

    ```bash
    cd ~/ultimate-it-hands-on-intermediate/1-workspace
    source ../.venv/bin/activate
    ```

### 3. Docker Composeを確かめる

```bash title="一般形"
docker compose サブコマンド   # Docker Compose で、複数のコンテナをまとめて操作する（version はバージョンの表示）
```

```bash
docker --version
docker compose version
```

**確認：** どちらもバージョンが表示されれば成功です。`docker compose version`で`unknown command`と出る場合は、Composeが入っていません。下の「よくあるつまずき」を見てください。

!!! warning "Dockerが動いていないとき"

    `Cannot connect to the Docker daemon`と出たら、Dockerが起動していません。Docker Desktopを起動するか、Colimaを使っている人は`colima start`を実行してから、もう一度試します。

### 4. Node.jsを確かめる

06章では、画面のJavaScriptの動作確認に、Node.jsを使います。

```bash title="一般形"
node --version         # Node.js のバージョンを表示する
node ファイル名.js     # JavaScript のファイルを、ブラウザの外で実行する
```

```bash
node --version
```

**確認：** `v22`以上のバージョンが表示されれば成功です。`command not found`と出たら、公式サイト（nodejs.org）から、LTSと書かれた版を入れます。Homebrewを使っている人は`brew install node`でも入れられます。

### 5. レッスンごとにブランチを作る

初級と同じく、`main`は公開元との同期だけに使い、作業はレッスンごとのブランチで行います。

```mermaid
flowchart LR
  U["upstream/main<br>公開元"] -- "同期" --> M["あなたの main"]
  M -- "ブランチを作る" --> B1["lesson/i01-prog-001"]
  M -- "ブランチを作る" --> B2["lesson/i01-prog-002"]
```

```bash
git switch -c lesson/i01-prog-001
```

**確認：** `git branch`で、`* lesson/i01-prog-001`のように、今いるブランチに`*`が付いていれば成功です。

!!! question "考えてみよう　`I01-START-002-Q1`"

    北村さんは「`main`には直接コミットしないでね」と言いました。

    - 自分のForkの`main`で直接作業すると、公開元の新しいレッスンを取り込むときに、どんなことが起きそうですか。
    - チームの開発で`main`に直接コミットしないのは、ほかにどんな理由があると思いますか。

## Claudeと答え合わせしよう

```text
I01-START-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 中級ではDocker（Composeを含む）を必須の道具として使う
    - `main`は公開元との同期だけに使い、作業はレッスンごとのブランチで行う
    - どのバージョンで動かしたかを記録しておく

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `docker: unknown command: docker compose` | Composeのプラグインが入っていない。Docker Desktopなら同梱されている。それ以外は公式資料「Install Docker Compose」の手順で入れる |
| `Cannot connect to the Docker daemon` | Docker Desktopか`colima start`で、Dockerを起動したか |
| `python check.py`で`No module named 'yaml'` | 仮想環境を有効にしたか（`source .venv/bin/activate`）、`pip install -r requirements.txt`をしたか |

!!! next "次のレベル"

    上級では、開発環境そのものをコードで定義する方法（Dev Containersなど）や、チーム全員の環境をそろえる工夫を学びます。
