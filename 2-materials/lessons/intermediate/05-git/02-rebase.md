---
id: I01-GIT-002
title: rebaseと履歴の整理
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
  - title: "Git Documentation：git-rebase"
    url: "https://git-scm.com/docs/git-rebase"
  - title: "Pro Git：Rebasing"
    url: "https://git-scm.com/book/en/v2/Git-Branching-Rebasing"
  - title: "Git Documentation：git-rev-list"
    url: "https://git-scm.com/docs/git-rev-list"
---

# rebaseと履歴の整理

## このページでできるようになること

- `merge`と`rebase`の違いを、履歴の形の図で説明できる
- 自分のブランチを`main`の最新にrebaseし、コンフリクトを解消できる
- 「pushして共有したブランチはrebaseしない」理由を説明できる
- ブランチがPRを出せる状態かを調べるプログラムを書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/02-rebase/branch_status.py` | 自分で作る（`I01-GIT-002-H1`） |
| `~/uitho-practice/rebase/` | 練習用のリポジトリ。動かしてみようで作り、最後に消す |

## 案件の場面

!!! case "PRへのコメント　mainが先に進んでいます"

    **北村さん（PR #61へのコメント）：**
    このPRを作っているあいだに、`main`でブレンドの値上げがマージされたよ。
    このままだと`menu.txt`がぶつかるから、`main`の最新に**rebase**して、コンフリクトを解消してからもう一度pushしてね。
    あと、PRに「mainをmerge」のコミットが混ざっていると読みにくいから、履歴は一直線にしておいてほしい。

## まずイメージをつかもう

!!! analogy "例えると"

    あなたが、新メニューの企画書を書いていたとします。書いているあいだに、店のメニュー表（`main`）が新しくなりました。

    - **merge**：古いメニュー表の上に書いた企画書と、新しいメニュー表を、**ホッチキスで留めて1つにする**。どちらの紙も、そのまま残る
    - **rebase**：新しいメニュー表を下敷きにして、**企画書を清書し直す**。最初から新しいメニュー表の上で書いたように見える

    **例えが合わないところ：** 清書し直した企画書は、元の企画書とは別の紙です。rebaseしたコミットも、中身が同じでも**新しいコミット**（番号が違う）になります。だから、すでに人に渡した（pushした）ものを清書し直すと、混乱が起きます。

```mermaid
flowchart TD
  subgraph BF["rebase の前"]
    A1["A メニュー"] --> B1["B 値上げ（main）"]
    A1 --> C1["C カフェラテ（feature）"]
  end
  subgraph AF["rebase の後"]
    A2["A メニュー"] --> B2["B 値上げ（main）"] --> C2["C' カフェラテ（feature）<br>新しいコミット"]
  end
```

## 仕組みを知ろう

### mergeとrebase

| | merge | rebase |
|---|---|---|
| すること | 2つの履歴を、マージコミットでつなぐ | 自分のコミットを、相手の先に付け直す |
| 履歴の形 | 枝分かれが残る | 一直線になる |
| 元のコミット | そのまま残る | 新しいコミットに作り直される |
| pushしたブランチで | 使ってよい | 使わない（ほかの人の履歴と食い違う） |

### コンフリクトの解消

rebaseの途中で、同じ行を両方が変えていると、**コンフリクト**で止まります。直し方は、初級で学んだmergeのときと同じです。

```mermaid
flowchart LR
  A["git rebase main"] --> B{"コンフリクト？"}
  B -->|"なし"| E["完了"]
  B -->|"あり"| C["ファイルの<br>&lt;&lt;&lt;&lt;&lt;&lt;&lt; を直す"] --> D["git add ファイル"] --> F["git rebase --continue"] --> B
  C -.-> X["やめたいときは<br>git rebase --abort"]
```

`git rebase --abort`で、rebaseを始める前の状態に戻れます。迷ったら、一度やめてやり直しましょう。

### 履歴を整える：`git rebase -i`

`git rebase -i main`（対話的rebase）を使うと、自分のブランチのコミットを並べた一覧がエディタで開きます。行の先頭の言葉を変えて、コミットをまとめたり（`squash`）、消したり（`drop`）、メッセージを直したり（`reword`）できます。PRを出す前に、「typoを直す」のような小さなコミットをまとめるのに使います。

!!! info "現場では"

    「rebaseしてからPRを出す」か「mergeでよい」かは、チームで決めます。履歴を一直線に保ちたいチームはrebaseを使い、PRをマージするときにGitHubの「Squash and merge」でコミットを1つにまとめるチームもあります。どの方法でも、**みんなで使うブランチ（`main`）の履歴は書きかえない**ことは共通です。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>rebase | 自分のコミットを、別のコミットの先に付け直すこと |
| <span class="term-star">★</span>マージコミット（Merge commit） | 2つの履歴をつなぐために作られるコミット |
| <span class="term-star">★</span>コンフリクト（Conflict） | 同じ場所を両方が変えていて、自動でまとめられない状態 |
| ☆対話的rebase | `git rebase -i`。コミットをまとめる・消す・直すことができる |
| ☆強制push | `git push --force`。リモートの履歴を、自分の履歴で上書きすること |

!!! question "考えてみよう　`I01-GIT-002-Q1`"

    `feature/12-latte`ブランチを、すでにGitHubにpushしてPRを作っていました。北村さんの言うとおり、`main`にrebaseしました。

    - rebaseのあと、いつもどおり`git push`すると、どうなると思いますか。
    - そのとき`git push --force-with-lease`を使います。`--force`との違いを、公式資料（git-pushの説明）で調べて、自分の言葉で書いてください。
    - このPRのブランチを、ほかの人も手元に持っていたら、何が困りますか。

## 動かしてみよう

案件の場面を、練習用のリポジトリで再現します。

```bash
mkdir -p ~/uitho-practice/rebase && cd ~/uitho-practice/rebase
git init -b main
printf 'ブレンド 480\n' > menu.txt
git add . && git commit -m "feat: メニューを追加"
git switch -c feature/12-latte
printf 'ブレンド 480\nカフェラテ 520\n' > menu.txt
git commit -am "feat: カフェラテを追加"
git switch main
printf 'ブレンド 500\n' > menu.txt
git commit -am "fix: ブレンドを値上げ"
git switch feature/12-latte
git log --oneline --graph --all
```

```text
* xxxxxxx feat: カフェラテを追加
| * xxxxxxx fix: ブレンドを値上げ
|/
* xxxxxxx feat: メニューを追加
```

枝分かれしています。`main`の最新にrebaseします。

```bash title="一般形"
git rebase ブランチ名   # 今のブランチのコミットを、そのブランチの最新の上に付け直す
```

```bash
git rebase main
```

```text
CONFLICT (content): Merge conflict in menu.txt
error: could not apply xxxxxxx... feat: カフェラテを追加
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
```

`menu.txt`を開くと、次のようになっています。`HEAD`の側が`main`（値上げ）、下が自分のコミット（カフェラテ）です。

```text
<<<<<<< HEAD
ブレンド 500
=======
ブレンド 480
カフェラテ 520
>>>>>>> xxxxxxx (feat: カフェラテを追加)
```

両方を生かして、`ブレンド 500`と`カフェラテ 520`の2行だけにして保存します。記号の行（`<<<<<<<`、`=======`、`>>>>>>>`）は消します。

```bash
git add menu.txt
git rebase --continue
git log --oneline --graph --all
```

`git rebase --continue`でエディタが開いたら、そのまま保存して閉じます。

```text
* xxxxxxx feat: カフェラテを追加
* xxxxxxx fix: ブレンドを値上げ
* xxxxxxx feat: メニューを追加
```

履歴が一直線になりました。

## 自分で書いてみよう　`I01-GIT-002-H1`

PRを出す前に、ブランチの状態を確かめる道具を作ります。この演習では、チームの決まりを「`main`より進んでいて、遅れがなく、マージコミットがない」ときにPRを出せる、とします。

```mermaid
flowchart TD
  R["ready_for_pr(repo, branch, base)"] --> AB["ahead_behind<br>進み・遅れを数える"]
  R --> MC["has_merge_commits<br>マージコミットがある？"]
  AB --> J{"進み > 0<br>遅れ = 0<br>マージコミットなし"}
  MC --> J
  J -->|"すべてはい"| T["True"]
  J -->|"どれかいいえ"| F["False"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`branch_status.py`に、ブランチがプルリクエストを出せる状態かを調べる関数を書きます。

- `ahead_behind`：`main`より何コミット進んで、何コミット遅れているか
- `has_merge_commits`：あいだにマージコミットがあるか
- `changed_files`：そのブランチで変えたファイルの一覧
- `ready_for_pr`：進みは1以上、遅れは0、マージコミットはなし、のときだけ`True`

どれも、gitのコマンドの表示（文字）を受け取って、数やリストに直します。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 表示された2つの数を受け取る | `ahead_behind`で、`2\t3`のような表示を2つの数にする。コマンドに渡す`main...feature/12-menu`を作る |
| 2 | 何もないときは空のリスト | `changed_files`でファイル名のリストを作る。`has_merge_commits`で、何も表示されなければ空のリストになる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 表示された2つの数を受け取る

**目的：** `ahead_behind`は、`git rev-list --left-right --count main...feature/12-menu`を実行します。表示は`2\t3`（遅れ2・進み3）のような文字なので、2つに分けて数にします。コマンドに渡す`main...feature/12-menu`の部分も、`f"…"`の書き方で作ります。

`git rev-list --left-right --count`は、`"2\t3"`のように、2つの数を表示します。`split()`で分け、`=`の左に2つの名前を並べて受け取ります。

```pycon
>>> behind, ahead = "2\t3".split()
>>> behind
'2'
>>> int(ahead)
3
>>> base, branch = "main", "feature/12-menu"
>>> f"{base}...{branch}"
'main...feature/12-menu'
```

| 行 | すること |
|---|---|
| `behind, ahead = "2\t3".split()` | タブで分けて、遅れと進みを受け取る（順番に注意） |
| `int(ahead)` | 文字の`'3'`を数にする |
| `f"{base}...{branch}"` | コマンドに渡す`main...feature/12-menu`を作る（点は3つ） |

#### 2. 何もないときは空のリスト

**目的：** `changed_files`は、ファイル名が1行ずつ表示されたものを、並べたリストにします。`has_merge_commits`は、マージコミットが1行も表示されなければ「なし」と判断します。何も表示されなかったときに、空のリストになることを確かめます。

`"".splitlines()`は空のリストです。並べたリストは`sorted()`で作れます。

```pycon
>>> "menu.py\napp.py".splitlines()
['menu.py', 'app.py']
>>> sorted("menu.py\napp.py".splitlines())
['app.py', 'menu.py']
>>> "".splitlines()
[]
```

| 行 | すること |
|---|---|
| `"menu.py\napp.py".splitlines()` | 1行ずつのリストにする |
| `sorted(…)` | 名前の順に並べる（`changed_files`） |
| `"".splitlines()` | 何も表示されなければ、空のリスト。`has_merge_commits`では、空なら`False` |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `05-git/02-rebase/branch_status.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 05-git/02-rebase
touch 05-git/02-rebase/branch_status.py
```

<!-- design:05-git/02-rebase/branch_status.py -->
**`05-git/02-rebase/branch_status.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""ブランチが、PRを出せる状態かを調べる。"""`
2. `I01-GIT-001`と同じ下準備の関数`git(repo, *args)`を、打ち込みます（`import subprocess`も）。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `ahead_behind(repo, branch, base)` | `branch`が`base`より何コミット進んでいて、何コミット遅れているかを`(進み, 遅れ)`のタプルで返す |
    | `has_merge_commits(repo, branch, base)` | `base`から`branch`までのあいだに、マージコミットがあれば`True` |
    | `changed_files(repo, branch, base)` | `branch`で変更したファイルの名前を、並べたリストで返す（`base`側の変更は入れない） |
    | `ready_for_pr(repo, branch, base)` | 進みが1以上、遅れが0、マージコミットなし、のときだけ`True` |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="05-git/02-rebase/branch_status.py（ファイル全体の形）"
"""ブランチが、PRを出せる状態かを調べる。"""

import subprocess


def git(repo, *args):
    """repo で git コマンドを実行し、出力の文字列を返す。"""
    ...  # 自分で書く


def ahead_behind(repo, branch, base):
    """branch が base より何コミット進んでいて、何コミット遅れているかを (ahead, behind) で返す。"""
    ...  # 自分で書く


def has_merge_commits(repo, branch, base):
    """base から branch までのあいだに、マージコミットがあれば True を返す。"""
    ...  # 自分で書く


def changed_files(repo, branch, base):
    """branch で変更したファイルの名前を、並べたリストで返す。"""
    ...  # 自分で書く


def ready_for_pr(repo, branch, base):
    """PRを出せる状態なら True。base より進んでいて、遅れがなく、マージコミットがないこと。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `git rev-list --left-right --count base...branch`は、「遅れ 進み」の順に2つの数を表示する（点は3つ）
- `git rev-list --merges base..branch`は、マージコミットだけを表示する（点は2つ）
- `git diff --name-only base...branch`（点3つ）は、枝分かれしたところからの、`branch`側の変更だけを表示する
<!-- /design -->

```bash
python check.py I01-GIT-002-H1
```

```text
✅ 1 進みと遅れを数える
✅ 2 変更したファイルの一覧
✅ 3 rebaseするとPRを出せる状態になる
✅ 4 マージコミットを見つける

合格：4/4。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-GIT-002-Q2`"

    `git diff main..feature`（点2つ）と`git diff main...feature`（点3つ）は、結果が違います。

    - 動かしてみようのリポジトリで、rebaseする**前**の状態だったとします。点2つと点3つで、それぞれ`menu.txt`のどんな違いが表示されると思いますか。
    - PRの画面（GitHubの「Files changed」）に近いのは、どちらだと思いますか。

## Claudeと答え合わせしよう

```text
I01-GIT-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - mergeは履歴をつなぎ、rebaseはコミットを付け直す。rebaseしたコミットは新しいコミットになる
    - pushして共有したブランチ、特に`main`はrebaseしない
    - rebaseのコンフリクトは「直す → `git add` → `git rebase --continue`」。迷ったら`--abort`
    - PRを出す前に、`main`の最新に追いついているかを確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| rebaseのあと`git push`が`rejected`になる | 履歴が書きかわったため。自分だけのブランチなら`git push --force-with-lease` |
| `<<<<<<<`の行が残ったままコミットした | コンフリクトの記号を全部消したか。`git diff --check`でも見つけられる |
| rebaseの途中で、何をしているか分からなくなった | `git status`で今の状態を見る。`git rebase --abort`で始める前に戻れる |
| `ahead_behind`の数が逆になる | `--left-right --count base...branch`は「遅れ 進み」の順に表示される |

## 片付け

```bash
rm -rf ~/uitho-practice/rebase
```

!!! next "次のレベル"

    上級では、大きなチームでのブランチ戦略（トランクベース開発など）の比べ方や、`git bisect`でバグが入ったコミットを探す方法を学びます。
