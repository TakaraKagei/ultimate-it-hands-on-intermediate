---
id: I01-GIT-003
title: チームのブランチ運用
level: 中級
area: Git・GitHub
required: true
time_min: 75
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  git: "2.54"
  python: "3.14"
sources:
  - title: "GitHub Docs：About protected branches"
    url: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches"
  - title: "GitHub Docs：About code owners"
    url: "https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners"
  - title: "Git Documentation：githooks"
    url: "https://git-scm.com/docs/githooks"
  - title: "Conventional Commits 1.0.0"
    url: "https://www.conventionalcommits.org/ja/v1.0.0/"
---

# チームのブランチ運用

## このページでできるようになること

- ブランチ保護で、`main`を守るために何を設定するかを説明できる
- `CODEOWNERS`で、ファイルごとにレビューする人を決められる
- ブランチ名とコミットメッセージの決まりを作り、Gitのフックで自動的に確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/03-team/commit_msg.py` | 自分で作る（`I01-GIT-003-H1`） |
| `05-git/03-team/CODEOWNERS` | 自分で作る（`I01-GIT-003-H1`） |
| `~/uitho-practice/hook/` | 練習用のリポジトリ。動かしてみようで作り、最後に消す |

## 案件の場面

!!! case "定例ミーティングのメモ　開発の進め方を決めよう"

    **佐倉さんより：**
    メンバーが5人に増えたので、開発の決まりを作りましょう。先週、次のことが起きました。

    - だれかが`main`に直接pushして、テストが落ちたまま本番に出かけた
    - メニューの価格を変えるPRが、メニュー担当の私に回ってこなかった
    - コミットメッセージが「修正」「いろいろ」ばかりで、何を変えたか分からない

    **北村さん：** 人の注意だけに頼らず、GitHubとGitの仕組みで守れるようにしよう。

## まずイメージをつかもう

!!! analogy "例えると"

    お店の**厨房のルール**です。

    - **ブランチ保護**：「完成した料理は、店長の味見（レビュー）と温度チェック（テスト）を通らないと、お客さまに出せない」。出口に係の人が立っている
    - **CODEOWNERS**：「ケーキは、パティシエが必ず見る」。料理の種類ごとに、確認する人が決まっている
    - **コミットのフック**：「伝票は決まった書き方でないと、レジが受け付けない」。書いたその場で止まる

    **例えが合わないところ：** 厨房のルールは、忙しいと守られないことがあります。仕組みで守るルールは、設定した管理者が外さないかぎり、だれに対しても毎回同じように働きます。

```mermaid
flowchart LR
  C["コミット"] --> H{"commit-msg フック<br>（自分のパソコン）"}
  H -->|"決まりに合わない"| X1["コミットできない"]
  H -->|"OK"| P["push → PR"]
  P --> CO["CODEOWNERS<br>担当者にレビュー依頼"]
  CO --> BP{"ブランチ保護<br>レビュー承認・テスト合格？"}
  BP -->|"いいえ"| X2["マージできない"]
  BP -->|"はい"| M["main にマージ"]
```

## 仕組みを知ろう

### ブランチ保護

GitHubのリポジトリで、`main`に**ブランチ保護**のルールを付けます。画面は、「Settings」→ 左の「Branches」→「Add classic branch protection rule」です。「Branch name pattern」に`main`と書き、守りたい項目に印を付けて「Create」を押します。よく使う設定は次のとおりです。

| 設定 | 画面の項目の名前 | 守れること |
|---|---|---|
| PRを必須にする（直接pushを禁止） | Require a pull request before merging | `main`に、レビューを通らない変更が入らない |
| 承認の数（例：1人以上） | Require approvals | 少なくとも1人が確かめる |
| ステータスチェック（CI）の合格を必須にする | Require status checks to pass before merging | テストが落ちた変更が入らない |
| コードオーナーのレビューを必須にする | Require review from Code Owners | 担当者が必ず見る |
| 強制push・ブランチの削除を禁止 | Allow force pushes・Allow deletions（印を付けない） | `main`の履歴が書きかわらない |

同じことは、新しい仕組みの**ルールセット**（「Settings」→「Rules」→「Rulesets」→「New ruleset」→「New branch ruleset」）でもできます。GitHubの公式資料は、こちらを勧めています。

!!! warning "画面の確かめ方"

    上の画面の名前は、2026年12月に公式資料「Managing a branch protection rule」「Creating rulesets for a repository」で確かめたものです。実際のリポジトリでの設定は、制作時には試していません。画面の名前や場所はGitHubの更新で変わるので、公式資料で最新の画面を確かめてください。

### CODEOWNERS

`CODEOWNERS`は、「このファイルは、この人（チーム）がレビューする」を書くファイルです。リポジトリの`.github/`・ルート・`docs/`のどれかに置くと、PRで該当のファイルが変わったとき、自動でレビューを依頼します。

```text
# パターン          担当（@ユーザー名 か @組織/チーム）
*                   @komorebi-dev/leads
/docs/              @komorebi-dev/pm
```

大事な決まりが1つあります。**下にある行ほど優先されます**（最後に当てはまった行が使われる）。だから、すべてに当てはまる`*`は、いちばん上に書きます。

```mermaid
flowchart TD
  F["docs/guide.md が変わった"] --> L1["1行目 * に当てはまる<br>→ leads"]
  L1 --> L2["…"]
  L2 --> L3["/docs/ に当てはまる<br>→ pm に上書き"]
  L3 --> R["担当は pm<br>（最後に当てはまった行）"]
```

### 名前とメッセージの決まり

| 決まり | 例 | 理由 |
|---|---|---|
| ブランチ名：`種類/Issue番号-短い説明` | `feature/12-coupon`、`fix/7-price-bug` | どのIssueの作業か、すぐ分かる |
| コミット：`種類: 要約`（Conventional Commits） | `feat: クーポンを追加`、`fix(menu): 価格の誤りを直す` | 何をしたかが、履歴の一覧で分かる |

コミットの種類には、`feat`（機能の追加）、`fix`（バグの修正）、`docs`（文書）、`refactor`（動きを変えない整理）、`test`、`chore`（そのほか）などを使います。

### Gitのフック

**フック**は、Gitが特定のタイミングで自動的に実行するプログラムです。リポジトリの`.git/hooks/`に、決まった名前で置きます。`commit-msg`フックは、コミットメッセージを書いた直後に呼ばれ、メッセージのファイルの場所を受け取ります。フックが0以外の数を返すと、コミットは中止されます。

!!! info "現場では"

    `.git/hooks/`の中身はGitで共有されないので、チームではpre-commitなどの道具で、フックを配る仕組みを使うことが多いです。また、フックは各自のパソコンで外すこともできます。本当に守りたい決まりは、フック（手元で早く気づく）とCI・ブランチ保護（最後に必ず止める）の両方で守ります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ブランチ保護（Branch protection） | 特定のブランチへの直接pushや、条件を満たさないマージを禁止するGitHubの機能 |
| <span class="term-star">★</span>CODEOWNERS | ファイルごとに、レビューする人を決めるファイル |
| <span class="term-star">★</span>フック（Hook） | Gitが、コミットなどのタイミングで自動的に実行するプログラム |
| ☆Conventional Commits | `種類: 要約`の形でコミットメッセージを書く決まり |
| ☆ステータスチェック | PRで自動的に動くテストなどの結果。合格をマージの条件にできる |

!!! question "考えてみよう　`I01-GIT-003-Q1`"

    佐倉さんのメモにある、先週起きた3つのことを防ぐには、それぞれ何を設定・用意すればよいですか。上の表から選んで、理由も書いてください。

## 自分で書いてみよう　`I01-GIT-003-H1`

チームの決まりを、ファイルとプログラムにします。

```mermaid
flowchart TD
  M["check_message(message)"] --> S1["# で始まる行を除く"]
  S1 --> S2{"空？"}
  S2 -->|"はい"| E["['メッセージが空です']"]
  S2 -->|"いいえ"| S3["1行目の形・長さ<br>2行目が空行かを調べる"]
  S3 --> R["問題のリスト<br>（なければ []）"]
  MAIN["main(argv)<br>フックの入口"] --> M
  R --> MAIN
  MAIN --> X["問題があれば表示して 1<br>なければ 0"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`commit_msg.py`に、コミットメッセージとブランチ名がチームの決まりに合っているかを調べるプログラムを書きます。Gitのフック（`commit-msg`）から呼ばれ、決まりに合わなければコミットを止めます。

- `check_message`：1行目が`feat: 要約`や`fix(menu): 要約`の形か、長すぎないか、2行目が空か、を調べる
- `check_branch`：ブランチ名が`feature/12-short-name`の形か
- `main(argv)`：フックから渡されたファイルを読んで調べ、問題があれば終了コード1を返す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 正規表現の「どれか」 | `check_message`で1行目の形を、`check_branch`でブランチ名の形を調べる |
| 2 | `sys.exit`と`sys.argv` | 最後の部分で、フックから渡されたファイル名を受け取り、`main`の結果を終了コードにする |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 正規表現の`|`

**目的：** `check_message`は、1行目が「`feat`・`fix`・`docs`のどれか、なくてもよい`(範囲)`、コロンと空白、要約」の形かを調べます。「どれか」を表す正規表現の書き方を試します。`check_branch`も、同じ書き方を使います。

正規表現の中の`|`は、「どれか」という意味です。`"|".join(TYPES)`で、種類を`|`でつないだ文字を作れます。丸かっこそのものは、`\(`と`\)`と書きます。

```pycon
>>> import re
>>> TYPES = ("feat", "fix", "docs")
>>> "|".join(TYPES)
'feat|fix|docs'
>>> P = re.compile(r"^(" + "|".join(TYPES) + r")(\([a-z0-9-]+\))?: \S")
>>> bool(P.match("feat: メニューを足す"))
True
>>> bool(P.match("fix(menu): 値段を直す"))
True
>>> bool(P.match("update: いろいろ"))
False
```

`[a-z0-9-]`は「英小文字・数字・`-`のどれか」です。`bool(結果)`で、合えば`True`、合わなければ`False`になります。

| 行 | すること |
|---|---|
| `.join(TYPES)`の行 | 種類を縦棒でつないで、「`feat`か`fix`か`docs`」を表す |
| `r"^(" + … + r")(\([a-z0-9-]+\))?: \S"` | 先頭が種類、なくてもよい`(範囲)`、コロンと空白、空白でない文字、という形 |
| `P.match("feat: …")`・`P.match("fix(menu): …")` | 形が合う |
| `P.match("update: いろいろ")` | `update`は決まった種類にないので、合わない |

#### 2. `sys.exit`と`sys.argv`

**目的：** Gitは、フックを動かすとき、コミットメッセージを書いたファイルの名前を渡します。最後の部分は、それを`sys.argv`から受け取って`main`に渡し、`main`が返した数を終了コードにして終わります。

`sys.argv`は、コマンドで渡したもののリストです（`[0]`はファイル名）。`sys.exit(数)`で、その数を終了コードにして終わります（初級10章04）。Gitのフックは、終了コードが0でなければ、コミットを止めます。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `05-git/03-team/commit_msg.py`
- `05-git/03-team/CODEOWNERS`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 05-git/03-team
touch 05-git/03-team/commit_msg.py 05-git/03-team/CODEOWNERS
```

<!-- design:05-git/03-team/commit_msg.py -->
**`05-git/03-team/commit_msg.py`の設計**

1. ファイルの最初に、何をするファイルかと、フックとしての使い方を書きます（docstring）。
2. 使うモジュールと、決まった値を書きます。

    ```python
    import re
    import sys

    TYPES = ("feat", "fix", "docs", "refactor", "test", "chore")
    MAX_SUBJECT = 50
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `check_message(message)` | コミットメッセージの問題を、日本語の文のリストで返す。問題がなければ空のリスト。`#`で始まる行は無視する。1行目は「種類: 要約」か「種類(範囲): 要約」で、`MAX_SUBJECT`文字以内。本文があるなら、2行目は空行。空のメッセージも問題 |
    | `check_branch(name)` | ブランチ名が「`feature/12-short-name`」の形なら`True`（種類は`feature`・`fix`・`docs`、番号のあとは英小文字・数字・`-`） |
    | `main(argv)` | `argv[1]`のファイルからメッセージを読み、問題を1つずつ表示する。問題があれば`1`、なければ`0`を返す |

4. 最後に、フックとして実行されたときの入口を書きます。

    ```python
    if __name__ == "__main__":
        sys.exit(main(sys.argv))
    ```

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="05-git/03-team/commit_msg.py（ファイル全体の形）"
"""チームのコミットメッセージとブランチ名の決まりを確かめる。"""

import re
import sys

TYPES = ("feat", "fix", "docs", "refactor", "test", "chore")
# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


MAX_SUBJECT = 50


def check_message(message):
    """コミットメッセージの問題を、日本語の文のリストで返す。問題がなければ空のリスト。"""
    ...  # 自分で書く


def check_branch(name):
    """ブランチ名が「feature/12-short-name」の形なら True を返す（種類は feature・fix・docs）。"""
    ...  # 自分で書く


def main(argv):
    """commit-msg フックの入口。問題があれば表示して 1 を返す（コミットが止まる）。"""
    ...  # 自分で書く


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

**書き方のヒント**

- 1行目の形は、正規表現`^(feat|fix|...)(\([a-z0-9-]+\))?: \S`で確かめられる。`"|".join(TYPES)`で、種類の部分を作れる
- 範囲の`(menu)`の丸かっこは、正規表現では`\(`と`\)`と書く
<!-- /design -->

`CODEOWNERS`には、次の決まりを書きます。担当の名前は架空の組織`komorebi-dev`のチームです。

| ファイル | 担当 |
|---|---|
| すべて（ほかに当てはまらないもの） | `@komorebi-dev/leads` |
| Pythonのファイル（`*.py`） | `@komorebi-dev/backend` |
| `docs/`フォルダの中 | `@komorebi-dev/pm` |
| `cafe/menu.py`（メニュー） | `@komorebi-dev/pm`と`@komorebi-dev/backend`の両方 |

書けたら、動作確認をします。

```bash
python check.py I01-GIT-003-H1
```

```text
✅ 1 コミットメッセージの決まりを確かめる
✅ 2 ブランチ名の決まりを確かめる
✅ 3 フックとしてコミットを止められる
✅ 4 CODEOWNERSで担当が決まる

合格：4/4。Claudeと答え合わせをしてみよう。
```

## 動かしてみよう

作った`commit_msg.py`を、練習用のリポジトリの`commit-msg`フックにして、本当にコミットが止まるか試します。

```bash
mkdir -p ~/uitho-practice/hook && cd ~/uitho-practice/hook
git init -b main
printf '#!/bin/sh\nexec python3 ~/ultimate-it-hands-on-intermediate/1-workspace/05-git/03-team/commit_msg.py "$1"\n' > .git/hooks/commit-msg
chmod +x .git/hooks/commit-msg
echo x > a.txt && git add a.txt
git commit -m "いろいろ直した"
```

```text
コミットメッセージ：1行目は「種類: 要約」の形にしてください（種類：feat, fix, docs, refactor, test, chore）
```

コミットが止まりました。決まりどおりのメッセージなら、コミットできます。

```bash
git commit -m "feat: a を追加"
git log --oneline
```

`chmod +x`は、ファイルを「実行できる」ようにするコマンドです（初級の「[権限](https://takarakagei.github.io/ultimate-it-hands-on/beginner/02-os/03-permissions/)」）。

!!! question "考えてみよう　`I01-GIT-003-Q2`"

    北村さんが、こう言いました。「フックがあるから、CIでコミットメッセージを確かめる必要はないよね？」

    - あなたは賛成しますか、反対しますか。フックの性質（どこで動くか、だれが外せるか）をもとに説明してください。

## Claudeと答え合わせしよう

```text
I01-GIT-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - `main`はブランチ保護で守る。PR必須・承認・CIの合格・強制pushの禁止
    - `CODEOWNERS`は、下にある行ほど優先される。`*`はいちばん上に書く
    - 名前とメッセージの決まりは、フックで手元で早く気づき、CIで最後に止める
    - 人の注意だけに頼らず、仕組みで守る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| フックが動かない | ファイル名が`commit-msg`（拡張子なし）か。`chmod +x`したか |
| `Permission denied`でフックが失敗する | `chmod +x .git/hooks/commit-msg`を実行したか |
| 「CODEOWNERSで担当が決まる」が不合格 | `*`の行を、いちばん上に書いたか。下の行ほど優先される |
| `# コメント`の行があると問題ありになる | `#`で始まる行を、先に取り除いているか |

## 片付け

```bash
rm -rf ~/uitho-practice/hook
```

!!! next "次のレベル"

    上級では、リポジトリ全体のルール（Rulesets）や、署名付きコミット、リリースの運用（タグ・リリースノートの自動作成）を学びます。
