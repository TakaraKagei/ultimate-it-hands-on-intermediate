---
id: I01-DEVOPS-004
title: レビュー：壊れたパイプライン
level: 中級
area: DevOps
required: true
time_min: 60
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  actionlint: "1.7.12"
sources:
  - title: "GitHub Docs：Workflow syntax for GitHub Actions"
    url: "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax"
  - title: "GitHub Docs：Contexts reference（github.ref）"
    url: "https://docs.github.com/en/actions/reference/workflows-and-actions/contexts"
  - title: "actions/setup-python（キャッシュのエラー文）"
    url: "https://github.com/actions/setup-python/blob/main/src/cache-distributions/cache-distributor.ts"
  - title: "pytest：Exit codes"
    url: "https://docs.pytest.org/en/stable/reference/exit-codes.html"
  - title: "actionlint"
    url: "https://github.com/rhysd/actionlint"
---

# レビュー：壊れたパイプライン

## このページでできるようになること

- ワークフローの不具合を、症状から原因までたどれる
- 「落ちるべきなのに合格する」不具合の怖さを説明できる
- ワークフローを、手元で検査してからpushできる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/04-review/ci.yml` | 最初からある（山田さんのワークフロー。これを直す） |
| `10-devops/04-review/pricing.py`ほか | 最初からある（01と同じ） |

!!! mydiagram "今回作るアーキテクチャ"

    10章の最初に描いた自分の構成図（`10-devops/01-pipeline/architecture.drawio`）を開いて、横に置こう。

    - この確認問題では、図のパイプラインのどこが壊れているかを探します
    - 4つの症状が、図のどこで起きていそうかを、先に書きこんでから始めよう

## 案件の場面

!!! case "Slackの #dev チャンネル　「CIが変です」"

    **山田さん：** 01で作ったパイプラインを、別のリポジトリ用に書き直しました。でも、おかしいんです。

    - 最初は、ワークフローがまったく動かず、エラーが出ていた
    - それを直したら、testのジョブが、requirements.txt が見つからないと言って落ちた
    - それも直したら、全部緑（合格）になった。でも、わざとテストを壊しても、緑のまま
    - mainにマージしても、イメージがレジストリに増えない

    **北村さん：** 1つずつ見ていこう。いちばん危ないのは、3つ目だね。壊れているのに緑になるCIは、CIがないより悪い。みんなが安心してしまうから。

## まずイメージをつかもう

!!! analogy "例えると"

    壊れたパイプラインは、**故障した火災報知器**です。
    鳴りっぱなしの報知器（いつも落ちるCI）は、うるさいけれど、壊れていることにすぐ気づきます。怖いのは、**電池が抜けていて、火事でも鳴らない**報知器（`|| true`でいつも合格するCI）です。毎日「異常なし」に見えるので、だれも疑いません。
    レビューでは、「鳴るべきときに、本当に鳴るか」を、わざと煙を出して確かめます。

    **例えが合わないところ：** 報知器は1つの部品ですが、ワークフローの不具合は、文法・順番・条件・権限など、いろいろな場所に隠れます。症状が出る順番も、上から1つずつです（1つ直すと、次の不具合が見えてきます）。

```mermaid
flowchart TD
  S1["症状1：ワークフローが動かない"] --> C1["文法・つながりの誤り<br>（needs の名前など）"]
  S2["症状2：requirements.txt がない"] --> C2["コードを取り出していない<br>（checkout）"]
  S3["症状3：壊しても緑"] --> C3["失敗を握りつぶしている<br>（|| true）"]
  S4["症状4：イメージが増えない"] --> C4["条件と権限<br>（if・permissions）"]
```

## 仕組みを知ろう

### 症状と、本物のエラー

| 症状 | 出るもの（実際の文） | 原因の場所 |
|---|---|---|
| ワークフローが動かない | `job "build" needs job "tests" which does not exist in this workflow`（actionlintの指摘） | `needs` |
| requirements.txt がない | `ERROR: Could not open requirements file: [Errno 2] No such file or directory: 'requirements.txt'` | `steps`の順番 |
| 同上（キャッシュを使うとき） | `No file in … matched to [**/requirements.txt or **/pyproject.toml] for pip. Make sure you have checked out the target repository, …`（setup-pythonのソースにある文） | `steps`の順番 |
| 壊しても緑 | 何も出ない（それが問題） | `run` |
| イメージが増えない | buildのジョブが「skipped」になる。直すと、今度は送るところで権限のエラー | `if`・`permissions` |

### 終了コードと`|| true`

ステップは、コマンドの**終了コード**が0なら成功、0以外なら失敗です。`pytest`は、テストが1つでも落ちると0以外を返します。

```mermaid
flowchart LR
  P["pytest<br>（テストが落ちる）"] -->|"終了コード 1"| OR{"|| true"}
  OR -->|"左が失敗したら<br>true を実行"| T["true<br>終了コード 0"]
  T --> G["ステップは成功<br>（緑）"]
```

`A || B`は、「Aが失敗したらBを実行する」です。`true`は必ず成功するコマンドなので、`pytest || true`は、いつも成功になります。

### `github.ref`の形

`github.ref`は、`main`ではなく、`refs/heads/main`という形です（タグなら`refs/tags/v1.0`）。`github.ref == 'main'`は、いつも false です。

!!! info "現場では"

    ワークフローは、pushしてみないと動きが分からないので、手元の検査ツールが役に立ちます。actionlintは、文法・ジョブのつながり・式の型などを、pushする前に調べてくれます。また、「わざとテストを壊したPRを作って、CIが落ちることを確かめる」のは、CIを作ったときや大きく変えたときの、よい習慣です。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>終了コード（Exit code） | コマンドが終わったときに返す数。0が成功、それ以外が失敗 |
| <span class="term-star">★</span>偽りの合格（False green） | 本当は問題があるのに、CIが合格になってしまうこと |
| ☆actionlint | GitHub Actionsのワークフローを検査するツール |
| ☆github.ref | ワークフローを動かしたブランチやタグの、完全な名前（`refs/heads/main`など） |

!!! question "考えてみよう　`I01-DEVOPS-004-Q1`"

    山田さんの4つの症状のうち、北村さんは「3つ目（壊しても緑）がいちばん危ない」と言いました。

    - なぜ、ほかの3つより危ないのでしょうか。
    - 山田さんは、なぜ`|| true`を書いたのだと思いますか。本当はどうすべきでしたか。

## 自分で書いてみよう　`I01-DEVOPS-004-H1`

`ci.yml`には、不具合が**5か所**あります。上の表と、01で書いたワークフローを手がかりに、見つけて直します。

```mermaid
flowchart TD
  R["ci.yml を読む"] --> F1["test：コードの取り出し"]
  R --> F2["test：テストの失敗"]
  R --> F3["build：ジョブのつながり"]
  R --> F4["build：動く条件"]
  R --> F5["build：権限"]
  F1 & F2 & F3 & F4 & F5 --> C["check.py で確かめる"]
```

<!-- design:10-devops/04-review/ci.yml -->
**`10-devops/04-review/ci.yml`の直し方**

1. いちばん上のコメントを、直したことが分かる文に変えます。
2. 不具合を5か所見つけて直します。直した行の右に、何をなぜ直したかを、コメント（`#`）で書きます。

| 決まり | 理由 |
|---|---|
| ジョブの名前（`test`・`build`）は変えない | ほかの場所（ブランチの保護の設定など）から、名前で参照されていることがある |
| いちばん上の`permissions`は`contents: read`のまま | 全部のジョブに、書く権限を渡さない |
| 直すのは5か所だけ。ほかの行は変えない | レビューの差分を小さく、読みやすくする |

**書き方のヒント**

- 01の「仕組みを知ろう」の表と、自分の`01-pipeline/.github/workflows/ci.yml`を見比べる
- 「どの症状が、どの行から出るか」を、上の表で結び付ける
- actionlintを入れている人は、`actionlint ci.yml`で確かめられる（入れなくてもよい）
<!-- /design -->

actionlintを入れている人は、直す前と後で試してみます。

```bash title="一般形"
actionlint ワークフローのファイル   # GitHub Actions のワークフローの、書き間違いを調べる
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/10-devops/04-review
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
actionlint ci.yml
```

```text
ci.yml:23:3: job "build" needs job "tests" which does not exist in this workflow [job-needs]
   |
23 |   build:
   |   ^~~~~~
```

actionlintが見つけるのは、5か所のうち1か所だけです。残りは、文法としては正しいので、ツールでは見つかりません。人のレビューと、「わざと壊して確かめる」が必要です。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DEVOPS-004-H1
```

```text
✅ 1 テストのジョブがコードを使える
✅ 2 テストの失敗で止まる
✅ 3 ジョブのつながり
✅ 4 mainのときにbuildが動く
✅ 5 レジストリに書ける

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DEVOPS-004-Q2`"

    同じような不具合を、次からは早く見つけたいです。

    - 5か所の不具合のそれぞれについて、「どの段階で見つけられたか」（書いているとき・pushの前・PRのレビュー・CIを動かしたあと）を考えてください。
    - チームの決まりとして、何を1つ足すなら、いちばん効果がありそうですか。

## Claudeと答え合わせしよう

```text
I01-DEVOPS-004-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 不具合は、症状から1つずつたどる。1つ直すと、次が見えてくる
    - 失敗を握りつぶす書き方（`|| true`など）は、CIがないより危ない
    - 「落ちるべきときに落ちるか」を、わざと壊して確かめる
    - 検査ツールで見つかるのは一部。人のレビューと組み合わせる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 「テストのジョブがコードを使える」で、順番の話が出る | checkoutを、setup-pythonより前に置いたか |
| 「mainのときにbuildが動く」が不合格 | `refs/heads/main`と、`refs/heads/`まで書いたか |
| 「レジストリに書ける」で、いちばん上の権限の話が出る | いちばん上を`packages: write`に変えていないか。buildのジョブの中に足す |
| `yaml.scanner.ScannerError` | 字下げがずれていないか。タブを使っていないか |

!!! next "次のレベル"

    上級では、ワークフローを部品にして使い回す方法（再利用できるワークフロー）、ブランチの保護とCIの必須化、CIの速さと費用の見直しを学びます。
