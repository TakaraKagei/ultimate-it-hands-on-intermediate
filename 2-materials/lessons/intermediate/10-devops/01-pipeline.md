---
id: I01-DEVOPS-001
title: テストからデプロイまでのパイプライン
level: 中級
area: DevOps
required: true
time_min: 110
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  actions/checkout: "v7"
  actions/setup-python: "v7"
  docker/build-push-action: "v7"
sources:
  - title: "GitHub Docs：Publishing Docker images"
    url: "https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images"
  - title: "GitHub Docs：Workflow syntax for GitHub Actions"
    url: "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax"
  - title: "GitHub Docs：Use GITHUB_TOKEN for authentication in workflows"
    url: "https://docs.github.com/en/actions/tutorials/authenticate-with-github_token"
  - title: "docker/metadata-action（README）"
    url: "https://github.com/docker/metadata-action"
---

# テストからデプロイまでのパイプライン

## このページでできるようになること

- 案件の構成を図に描き、AIのレビューを手がかりに直せる
- テスト → イメージのビルド → レジストリへの登録、を1つのワークフローにつなげられる
- `needs`と`if`で、「テストに合格したときだけ」「mainのときだけ」を決められる
- `permissions`で、ジョブに渡す権限を最小にできる
- PRとmainへのpushで、パイプラインの動きを変える理由を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/01-pipeline/pricing.py`、`test_pricing.py` | 最初からある（会計のプログラムとテスト） |
| `10-devops/01-pipeline/requirements.txt`、`Dockerfile` | 最初からある |
| `10-devops/01-pipeline/.github/workflows/ci.yml` | 自分で作る（`I01-DEVOPS-001-H1`） |
| `10-devops/01-pipeline/architecture.drawio` | 自分で描く（`I01-DEVOPS-001-D1`） |

## 案件の場面

!!! case "Issue #74　手作業のデプロイをやめたい"

    **北村さんより：**
    今のデプロイは、ぼくのパソコンで`pytest`を流して、`docker build`して、`docker push`しています。先週、テストを流し忘れて、壊れたイメージを本番に送ってしまいました。それに、ぼくが休むと、だれもデプロイできません。

    **佐倉さん：** 「mainに入ったら、テストして、合格したらイメージを作ってレジストリに置く」を自動にしましょう。PRのときは、テストだけでよいです。

!!! info "初級の復習"

    CI/CDとGitHub Actionsの基本は、初級の「[DevOpsとCI/CD](https://takarakagei.github.io/ultimate-it-hands-on/beginner/10-devops/01-cicd/)」と「[GitHub Actionsでテストを自動化しよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/10-devops/02-actions/)」で学びました。

## まず想像で構成図を描こう　`I01-DEVOPS-001-D1`

仕組みを学ぶ前に、この案件の構成を、頭の中にあるイメージで図にしてみます。まちがえてかまいません。描いた図はClaudeにレビューしてもらって直し、**この章で作るアーキテクチャ**として、章の最後まで使います。

**作るファイル：** `10-devops/01-pipeline/architecture.drawio`

!!! tip "draw.ioの使い方"

    使い方は、03章の「[まず想像で構成図を描こう](../03-net/01-subnet.md)」にまとめてあります。図形には役割の分かる名前を付け、矢印の両端を図形につなぎます。AIに見えている形は、`python diagram.py 10-devops/01-pipeline/architecture.drawio`で確かめられます。

### 描くもの

北村さんの手作業のデプロイを、自動のパイプラインに置きかえます。佐倉さんの決めごと（PRではテストだけ、mainに入ったらテストしてイメージを作る）を、図にします。

描き方は2つから選べます。何も見ずに描きたい人は、1つめのタブだけを読もう。

=== "流れから描く"

    次の流れが、図から読み取れるようにします。

    - PRを出したとき、テストだけが動くまで
    - mainに入ったとき、テストに合格したら、イメージがレジストリに置かれるまで
    - 本番用の鍵やTerraformのstateを、コードの外に置くところ

=== "文章を図に直す"

    次の文章を、図に直そう。太字が図形、「〜に」「〜から」が矢印です。

    1. **開発者**は、PRを出すか、mainにマージする（**GitHub**）
    2. GitHub Actionsの**test のジョブ**が、pytestを流す。PRのときは、ここまで
    3. mainのときだけ、testに合格したら、**build のジョブ**がイメージを作り、**レジストリ**（ghcr.io）に置く。書く権限は、buildのジョブにだけ付ける
    4. 本番用の鍵は、GitHubの環境（prod）の**Secrets**に置き、コードには書かない。Terraformの**state**は、鍵とロックのある共有の置き場所に置く

### 確かめる

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DEVOPS-001-D1
```

チェックが見るのは、骨組み（だれが、何を通って、どこにつながるか）だけです。足りない部品や、もっと良い置き方は、Claudeに見てもらいます。

### Claudeにレビューしてもらう

```text
I01-DEVOPS-001-D1
architecture.drawio をレビューしてください。「描くもの」の流れに合わないところや、足りない部品を教えてください。答えは言わずに、ヒントからお願いします。
```

言われたことは、すぐに直さないで、どの流れに関係するかを確かめてから直そう。

!!! mydiagram "これが、この章で作るアーキテクチャ"

    レビューで直した図を、この章のあいだ使います。このあとのレッスンでは、最初にこの図を開き、「今回作るのは図のどこか」を確かめてから進めます。

    このレッスンを読み終えたら、もう一度図を見直そう。分かったことを書きこんだり、まちがいに気づいたところを直したりしてかまいません。

## まずイメージをつかもう

!!! analogy "例えると"

    パイプラインは、セントラルキッチンの**ベルトコンベア**です。
    材料（コード）が届くと、まず**検品**（テスト）。検品に通ったものだけが、次の**調理と箱詰め**（イメージのビルド）に進み、最後に**倉庫**（レジストリ）に並びます。検品で落ちたら、ベルトはそこで止まります。
    試作品（PR）は検品だけして、倉庫には入れません。正式なメニュー（main）だけが倉庫に入ります。

    **例えが合わないところ：** 本物の工場の機械は、いつも同じ場所にあります。GitHub Actionsは、ジョブのたびに**新しいまっさらな機械**を借りるので、コードの取り出し（checkout）やPythonの準備を、ジョブごとに毎回書きます。

```mermaid
flowchart LR
  PR["PR"] --> T1["test<br>pytest"]
  T1 --> STOP(["ここまで"])
  MAIN["main に push"] --> T2["test<br>pytest"]
  T2 -->|"合格"| B["build<br>docker build"]
  B --> REG[("ghcr.io<br>レジストリ")]
  T2 -->|"不合格"| X(["止まる"])
```

## 仕組みを知ろう

### ジョブのつなぎ方

| 書き方 | 意味 |
|---|---|
| `on: push: branches: [main]` | mainへのpushで動く |
| `on: pull_request:` | PRを作ったり更新したりすると動く |
| `needs: test` | `test`のジョブが合格してから動く |
| `if: github.event_name == 'push' && github.ref == 'refs/heads/main'` | mainへのpushのときだけ動く（PRでは飛ばす） |

ジョブは、何も書かなければ**同時に**動きます。`needs`で順番と「合格したら」を決めます。

ジョブが2つあるワークフローは、次の形です（ワークフローの基本の形は、初級10章02で学びました）。

```yaml title="一般形"
on:
  push:
    branches: [ブランチ名]       # そのブランチへの push で動く
  pull_request:
permissions:
  権限の名前: read か write      # 全部のジョブの基本の権限
jobs:
  仕事A:
    runs-on: ubuntu-latest
    steps:
      - uses: アクション@版
  仕事B:
    needs: 仕事A                 # 仕事Aが合格してから動く
    if: 条件                     # 条件が成り立つときだけ動く
    runs-on: ubuntu-latest
    permissions:
      権限の名前: write          # このジョブにだけ足す権限
    steps:
      - id: ステップの名前       # 名前を付けると、出力をあとで使える
        uses: アクション@版
        with:
          設定の名前: 値
      - uses: アクション@版
        with:
          設定の名前: ${{ steps.ステップの名前.outputs.出力の名前 }}   # 前のステップの出力を使う
```

`${{ 式 }}`の中には、`github.actor`（動かした人）・`github.repository`（リポジトリの名前）・`secrets.名前`（登録した秘密）なども書けます。

### 権限を最小にする

ワークフローには、`GITHUB_TOKEN`という、そのリポジトリを操作できる一時的な鍵が自動で渡されます。`permissions`で、その鍵でできることを決めます。

```mermaid
flowchart TD
  TOP["いちばん上：permissions: contents: read<br>（全部のジョブの基本は、読むだけ）"] --> T["test<br>読むだけでよい"]
  TOP --> B["build<br>permissions: packages: write<br>（レジストリに書く権限を、このジョブにだけ足す）"]
```

PRのコードには、まだレビューしていない変更が入っています。PRで動くジョブに、レジストリに書く権限を渡さないのは、09章の最小権限と同じ考え方です。

### レジストリに送る

GitHub Container Registry（`ghcr.io`）には、`GITHUB_TOKEN`でログインできます。イメージの名前（リポジトリの部分）は、**小文字**でなければいけません。

```text
Error parsing reference: "ghcr.io/TakaraKagei/cafe-api:test" is not a valid repository/tag: invalid reference format: repository name (TakaraKagei/cafe-api) must be lowercase
```

`${{ github.repository }}`は、GitHubのユーザー名の大文字をそのまま含みます。`docker/metadata-action`を使うと、イメージ名を自動で小文字にし、タグ（例：コミットの番号）も作ってくれます。

!!! info "現場では"

    イメージのタグに`latest`だけを使うと、「本番で動いているのはどのコミットか」が分からなくなります。コミットの番号（`sha-1a2b3c4`）のタグを付けておくと、問題が起きたときに、どのコードかすぐ分かり、1つ前に戻すのも簡単です。また、使うアクションは、`@v7`のように版を決めて書きます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>パイプライン（Pipeline） | テスト・ビルド・デプロイなどの手順を、順番につないで自動で動かす仕組み |
| <span class="term-star">★</span>コンテナレジストリ（Container registry） | コンテナのイメージを置いておき、取り出せる場所 |
| <span class="term-star">★</span>GITHUB_TOKEN | ワークフローに自動で渡される、そのリポジトリを操作するための一時的な鍵 |
| ☆ジョブ / ステップ | ワークフローの中の、別々の機械で動く単位 / ジョブの中の1つ1つの手順 |
| ☆タグ（イメージの） | イメージに付ける名札。版やコミットの番号を付ける |

!!! question "考えてみよう　`I01-DEVOPS-001-Q1`"

    北村さんは、手作業で「テストを流し忘れて、壊れたイメージを本番に送って」しまいました。

    - パイプラインでは、`needs: test`があることで、なぜ同じ失敗が起きないのでしょうか。
    - PRのときに、イメージを作ってレジストリに送らないのはなぜでしょうか。2つ理由を考えてください。

## 自分で書いてみよう　`I01-DEVOPS-001-H1`

Issue #74のパイプラインを書きます。まず、ワークフローがすることを、手元で同じように実行してみましょう。

```bash title="一般形"
pytest [フォルダかファイル]   # テストを実行する（python -m pytest と同じ。省くと、今いるフォルダの下を全部）
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/10-devops/01-pipeline
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
pip install -r requirements.txt
pytest
docker build -t pricing-test .
docker run --rm pricing-test
```

```text
3 passed
1023
```

確かめたら、練習で作ったイメージは`docker image rm pricing-test`で消しておきます。これを、GitHub Actionsが自動でするように書きます。

```mermaid
flowchart TD
  subgraph TEST["job: test"]
    T1["actions/checkout@v7"] --> T2["actions/setup-python@v7<br>python-version: &quot;3.14&quot;"]
    T2 --> T3["pip install -r requirements.txt"] --> T4["pytest"]
  end
  subgraph BUILD["job: build（needs: test / main のときだけ）"]
    B1["actions/checkout@v7"] --> B2["docker/login-action@v4<br>ghcr.io"]
    B2 --> B3["docker/metadata-action@v6<br>（id: meta）"]
    B3 --> B4["docker/build-push-action@v7<br>push: true"]
  end
  TEST --> BUILD
```

**作るファイル：** `10-devops/01-pipeline/.github/workflows/ci.yml`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
mkdir -p 10-devops/01-pipeline/.github/workflows
touch 10-devops/01-pipeline/.github/workflows/ci.yml
```

<!-- design:10-devops/01-pipeline/.github/workflows/ci.yml -->
**`10-devops/01-pipeline/.github/workflows/ci.yml`の設計**

1. 1行目に、何をするワークフローかをコメントで書き、`name: ci`を書きます。
2. 上の図と、次の決まりで、**自分で考えて**書きます。

    | 場所 | 決まり |
    |---|---|
    | `on` | mainへの`push`と、`pull_request` |
    | いちばん上の`permissions` | `contents: read`だけ |
    | `jobs.test` | `runs-on: ubuntu-latest`。checkout → setup-python（`python-version: "3.14"`、`cache: pip`）→ `pip install -r requirements.txt` → `pytest` |
    | `jobs.build` | `needs: test`。`if`で、mainへのpushのときだけ。`permissions`に`contents: read`と`packages: write` |
    | build のステップ | checkout → `docker/login-action@v4`（`registry: ghcr.io`、`username: ${{ github.actor }}`、`password: ${{ secrets.GITHUB_TOKEN }}`）→ `docker/metadata-action@v6`（`id: meta`、`images: ghcr.io/${{ github.repository }}`、`tags: type=sha`）→ `docker/build-push-action@v7`（`context: .`、`push: true`、`tags`と`labels`は`meta`の出力） |

**書き方のヒント**

- 字下げはスペース2つずつ。`steps:`の下は`- uses: …`や`- run: …`のリスト
- アクションに値を渡すのは、そのステップの`with:`の下
- 前のステップの出力は、`${{ steps.meta.outputs.tags }}`のように、`id`の名前で取り出す
- `python-version`は、`"3.14"`と`"`で囲む（囲まないと数として読まれる）
<!-- /design -->

```bash
python check.py I01-DEVOPS-001-H1
```

```text
✅ 1 動くきっかけ
✅ 2 最小の権限
✅ 3 テストのジョブ
✅ 4 合格してmainのときだけ作る
✅ 5 レジストリに送る

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! tip "GitHubで本当に動かすには"

    GitHub Actionsは、リポジトリの**いちばん上**の`.github/workflows/`にあるファイルだけを動かします。作業フォルダの中の`ci.yml`は動きません（教材のリポジトリで、練習のワークフローが勝手に動かないようにするためです）。
    本当に動かしたいときは、自分のGitHubに新しいリポジトリを作り、`01-pipeline`の中身を、そのリポジトリのいちばん上に置いてpushします。PRを作るとtestだけが、mainにpushするとtestとbuildが動き、リポジトリの「Packages」にイメージが並びます。公開リポジトリなら、GitHub Actionsは無料で使えます。

!!! question "考えてみよう　`I01-DEVOPS-001-Q2`"

    パイプラインができて、mainに入るとイメージがレジストリに置かれるようになりました。でも、本番のサーバーには、まだ北村さんが手作業で新しいイメージを入れています。

    - 「レジストリに置く」の次に、本番に入れるところまで自動にするとしたら、どんなことに気をつける必要がありますか。
    - 本番に入れたイメージに問題があったとき、すぐ1つ前に戻せるようにするには、何が必要ですか。

## Claudeと答え合わせしよう

```text
I01-DEVOPS-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - テスト → ビルド → 登録を1つのパイプラインにつなぎ、`needs`で「合格したときだけ」次に進む
    - PRではテストだけ、mainではイメージまで。`if`で動きを分ける
    - `permissions`は、いちばん上で最小にし、必要なジョブにだけ足す
    - イメージにはコミットの番号のタグを付け、どのコードか分かるようにする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `repository name must be lowercase` | イメージ名に`${{ github.repository }}`をそのまま使っていないか。`metadata-action`を使う |
| イメージを送るところで、権限がない（`denied`など）というエラーになる | buildのジョブに`permissions: packages: write`を付けたか |
| PRでもbuildが動いてしまう | buildの`if`に、`github.event_name == 'push'`を入れたか |
| 「テストのジョブ」が不合格で、`python-version`の話が出る | `"3.14"`と`"`で囲んだか |

!!! next "次のレベル"

    上級では、本番への自動デプロイ（ステージングで確かめてから本番へ）、承認が必要な環境（environments）、イメージへの署名と、だれがどのコードから作ったかの記録（アテステーション）を学びます。
