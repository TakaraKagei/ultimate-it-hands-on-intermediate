---
id: I01-GIT-001
title: 取り消しと書き直し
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
  - title: "Git Documentation：git-restore"
    url: "https://git-scm.com/docs/git-restore"
  - title: "Git Documentation：git-revert"
    url: "https://git-scm.com/docs/git-revert"
  - title: "Git Documentation：git-reset"
    url: "https://git-scm.com/docs/git-reset"
  - title: "Pro Git：Undoing Things"
    url: "https://git-scm.com/book/en/v2/Git-Basics-Undoing-Things"
---

# 取り消しと書き直し

## このページでできるようになること

- まだコミットしていない変更を、`git restore`で元に戻せる
- コミットを`git revert`で打ち消す方法と、`git reset`で戻す方法の違いを説明できる
- 「pushしたコミットは、履歴を書きかえずにrevertする」という判断の理由を説明できる
- 取り消し方を選んで実行するプログラムを書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/01-undo/undo.py` | 自分で作る（`I01-GIT-001-H1`） |
| `~/uitho-practice/undo/` | 練習用のリポジトリ。動かしてみようで作り、最後に消す |

## 案件の場面

!!! case "チャット　やってしまいました…"

    **新人の山田さん：**
    メニューの価格を直すつもりが、ブレンドを0円にしてコミットして、pushまでしてしまいました。
    そのあとに営業時間のコミットもしていて、こっちはまだpushしていません。メッセージも「ついか」と打ち間違えてます…。

    **北村さん：** 落ち着いて。pushしたものと、まだのものでは、取り消し方が違うんだ。一緒に整理しよう。

!!! info "初級の復習"

    コミット・ステージ・pushは、初級の「[変更を記録しよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/05-git/01-commit/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    Gitの履歴は、**お店の日誌**です。

    - `git restore`：日誌に書く前の**下書きのメモを捨てる**。日誌には何も残らない
    - `git reset`：**自分しか見ていない日誌のページを破って**、書き直す
    - `git revert`：みんなが読んだページは破らず、**「昨日の記録は誤りでした。正しくはこうです」と新しいページに書く**

    **例えが合わないところ：** 本物の日誌は破ると跡が残りますが、`git reset`で戻したコミットは、ふつうの`git log`には出なくなります。ただし、すぐには消えず、しばらくは`git reflog`で探して取り戻せます。

```mermaid
flowchart TD
  Q1{"コミットした？"} -->|"まだ"| R["git restore<br>作業中の変更を捨てる"]
  Q1 -->|"した"| Q2{"pushした？"}
  Q2 -->|"した"| V["git revert<br>打ち消すコミットを足す"]
  Q2 -->|"まだ"| Q3{"最新のコミット？"}
  Q3 -->|"はい"| S["git reset --soft HEAD~1<br>コミットだけ戻して書き直す"]
  Q3 -->|"いいえ"| V
```

## 仕組みを知ろう

### 3つの取り消しのコマンド

| コマンド | 取り消すもの | 履歴 |
|---|---|---|
| `git restore ファイル` | まだステージしていない変更 | 変わらない |
| `git restore --staged ファイル` | ステージ（`git add`）したこと。変更は残る | 変わらない |
| `git reset --soft HEAD~1` | 最新のコミット。変更はステージに残る | 書きかわる |
| `git reset --hard HEAD~1` | 最新のコミットと、その変更すべて | 書きかわる |
| `git revert コミット` | 指定したコミット。打ち消すコミットを新しく足す | 足されるだけ |

`HEAD`は「今いるところ（最新のコミット）」、`HEAD~1`は「その1つ前」です。

### resetとrevertの違い

```mermaid
flowchart TD
  subgraph RS["reset：ブランチの先を、前に戻す"]
    A1["A メニュー"] --> B1["B 0円"] --> C1["C 営業時間"]
    H1["main"] -. "前は C を指していた" .-> C1
    H1 -- "reset 後は B を指す" --> B1
  end
  subgraph RV["revert：打ち消すコミットを足す"]
    A2["A メニュー"] --> B2["B 0円"] --> C2["C 営業時間"] --> D2["D Bを打ち消す<br>480円に戻す"]
  end
```

`reset`は、ブランチが指すコミットを前に戻します。すでにpushした履歴をこれで書きかえると、ほかの人の手元の履歴と食い違い、チームが混乱します。`revert`は履歴を足すだけなので、pushしたあとでも安全です。

!!! warning "`git reset --hard`は慎重に"

    `--hard`は、コミットしていない変更も含めて消します。消した変更は、コミットしていなければ取り戻せません。迷ったら、まず`--soft`を使いましょう。

!!! info "現場では"

    「pushした履歴は書きかえない」は、ほとんどのチームの基本ルールです。特に`main`のように共有するブランチで`git push --force`をすると、ほかの人のコミットを消してしまうことがあります。GitHubのブランチ保護で、強制pushを禁止しているチームも多いです（`I01-GIT-003`）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>revert | 指定したコミットを打ち消す、新しいコミットを作ること |
| <span class="term-star">★</span>reset | ブランチが指すコミットを、前に戻すこと。履歴が書きかわる |
| <span class="term-star">★</span>HEAD | 今いるところ（今のブランチの最新のコミット）を指す名前 |
| ☆restore | 作業中のファイルや、ステージを元に戻すコマンド |
| ☆reflog | HEADが動いた記録。resetで戻したコミットを探すのに使う |

!!! question "考えてみよう　`I01-GIT-001-Q1`"

    案件の場面の山田さんの状態は、次のとおりです。

    ```text
    C feat: 営業時間をついか        ← まだpushしていない
    B fix: ブレンドの価格（0円にした）  ← pushした
    A feat: メニューを追加            ← pushした
    ```

    - Cのメッセージの打ち間違いは、どのコマンドで直すのがよいですか。
    - Bの0円は、どのコマンドで取り消すのがよいですか。`git reset --hard HEAD~2`でまとめて戻してはいけないのは、なぜですか。

## 動かしてみよう

練習用のリポジトリを、作業フォルダの外に作って試します（教材のリポジトリの中に、別のリポジトリを作らないためです）。

```bash
mkdir -p ~/uitho-practice/undo && cd ~/uitho-practice/undo
git init -b main
printf 'ブレンド 480\nカフェラテ 520\n' > menu.txt
git add menu.txt && git commit -m "feat: メニューを追加"
printf 'ブレンド 0\nカフェラテ 520\n' > menu.txt
git commit -am "fix: ブレンドの価格"
printf '8:00-20:00\n' > hours.txt
git add hours.txt && git commit -m "feat: 営業時間をついか"
git log --oneline
```

**1. 作業中の変更を捨てる（restore）**

```bash
echo "まちがい" >> menu.txt
git status --short
git restore menu.txt
git status --short
```

```text
 M menu.txt
```

2回目の`git status --short`では、何も表示されません。変更が捨てられたからです。

**2. 最新のコミットを書き直す（reset --soft）**

```bash title="一般形"
git reset --soft HEAD~数   # 最新から数えて、その数だけコミットを取り消す（変更はステージに残る）
```

```bash
git reset --soft HEAD~1
git status --short
git commit -m "feat: 営業時間を追加"
```

```text
A  hours.txt
```

コミットだけが戻り、`hours.txt`の追加はステージに残っています。正しいメッセージでコミットし直しました。

**3. 前のコミットを打ち消す（revert）**

```bash title="一般形"
git revert --no-edit コミット   # そのコミットを打ち消すコミットを、新しく足す（HEAD~1 は、最新の1つ前）
```

```bash
git revert --no-edit HEAD~1
git log --oneline
cat menu.txt
```

```text
xxxxxxx Revert "fix: ブレンドの価格"
xxxxxxx feat: 営業時間を追加
xxxxxxx fix: ブレンドの価格
xxxxxxx feat: メニューを追加
ブレンド 480
カフェラテ 520
```

`xxxxxxx`の部分は、人によって違うコミットの番号です。0円にしたコミットは履歴に残ったまま、それを打ち消すコミットが足されました。

## 自分で書いてみよう　`I01-GIT-001-H1`

北村さんから「新人さんが迷わないように、取り消し方を選んでくれる道具を作ろう」と頼まれました。上の「まずイメージをつかもう」の判断の図を、プログラムにします。

```mermaid
flowchart TD
  U["undo(repo, commit)"] --> C["choose_undo(repo, commit)"]
  C --> P["is_pushed：<br>git branch -r --contains"]
  C --> H["is_head：<br>git rev-parse で比べる"]
  C -->|"reset"| RS["git reset --soft HEAD~1"]
  C -->|"revert"| RV["git revert --no-edit commit"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`undo.py`に、コミットを安全に取り消す方法を選んで実行する関数を書きます。

- `is_pushed`・`is_head`：そのコミットをもうpushしたか／今の最新のコミットかを、gitのコマンドで調べる
- `choose_undo`：まだpushしていない最新のコミットなら`reset`、それ以外は`revert`を選ぶ
- `undo`：選んだ方法で取り消す

gitのコマンドは、完成済みの下準備の関数`git(repo, *args)`で実行します。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | `*args`（いくつでも受け取る） | 下準備の`git(repo, *args)`。`is_pushed`などから`git(repo, "branch", "-r", …)`と呼ぶ |
| 2 | 空の文字で「なかった」を見分ける | `is_pushed`で、`git branch -r --contains`が何も表示しなければ、pushしていないと分かる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. `*args`（いくつでも受け取る）

**目的：** gitのコマンドは、`branch -r --contains 番号`のように、後ろに付けるものの数がいろいろです。下準備の`git(repo, *args)`は、それをいくつでも受け取って、1つのコマンドにします。自分で書く関数は、この`git`を呼んで使います。

下準備の関数`git(repo, *args)`の`*args`は、「残りの引数を、いくつでも、タプルにまとめて受け取る」という書き方です。リストの中で`*args`と書くと、そのタプルを広げて並べます。

```python title="一般形"
def 関数名(引数, *args):   # 残りの引数を、いくつでも、タプルにまとめて受け取る
    処理
[値, *タプル]              # リストの中で、タプルを広げて並べる
```

```pycon
>>> def show(repo, *args):
...     print(args)
...     print(["git", "-C", repo, *args])
...
>>> show("shop", "log", "--oneline")
('log', '--oneline')
['git', '-C', 'shop', 'log', '--oneline']
>>> show("shop", "status")
('status',)
['git', '-C', 'shop', 'status']
```

`is_pushed`から`git(repo, "branch", "-r")`と呼ぶと、`["git", "-C", "shop", "branch", "-r"]`というコマンドになります。`-C フォルダ`は、「そのフォルダで実行する」というgitの指定です。`subprocess.run`の`check=True`は、初級05章03で試しました（コマンドが失敗したら`CalledProcessError`を起こす）。

#### 2. 空の文字で「なかった」を見分ける

**目的：** `is_pushed`は、`git branch -r --contains コミット`の表示を見ます。リモートのブランチ名が表示されればpush済み、何も表示されなければ（空白や改行だけなら）pushしていません。

コマンドが何も表示しなければ、`stdout.strip()`は空の文字`""`です。

```pycon
>>> "  \n".strip()
''
>>> "  \n".strip() != ""
False
>>> "  origin/main\n".strip() != ""
True
```

| 行 | すること |
|---|---|
| `"  \n".strip()` | 空白と改行を取り除くと、空の文字になる |
| `"  \n".strip() != ""` | 空なので`False`。何も表示されなかった → pushしていない |
| `"  origin/main\n".strip() != ""` | ブランチ名が残るので`True` → push済み（`is_pushed`） |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `05-git/01-undo/undo.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 05-git/01-undo
touch 05-git/01-undo/undo.py
```

<!-- design:05-git/01-undo/undo.py -->
**`05-git/01-undo/undo.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。例：`"""間違えたコミットを、安全なやり方で取り消す。"""`
2. 次の下準備の関数は、このまま打ち込みます。

    ```python
    import subprocess


    def git(repo, *args):
        """repo で git コマンドを実行し、出力の文字列を返す。失敗したら CalledProcessError を起こす。"""
        result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)
        return result.stdout.strip()
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `is_pushed(repo, commit)` | `commit`が、リモートのどれかのブランチに含まれていれば`True` |
    | `is_head(repo, commit)` | `commit`が、今の最新のコミット（`HEAD`）なら`True` |
    | `choose_undo(repo, commit)` | まだpushしていない最新のコミットなら`"reset"`、それ以外は`"revert"`を返す |
    | `undo(repo, commit)` | `choose_undo`で選んだ方法で取り消し、選んだ方法を返す。resetは`git reset --soft HEAD~1`、revertは`git revert --no-edit コミット` |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="05-git/01-undo/undo.py（ファイル全体の形）"
"""間違えたコミットを、安全なやり方で取り消す。"""

import subprocess


def git(repo, *args):
    """repo で git コマンドを実行し、出力の文字列を返す。失敗したら CalledProcessError を起こす。"""
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def is_pushed(repo, commit):
    """commit が、リモートのどれかのブランチに含まれていれば True を返す。"""
    ...  # 自分で書く


def is_head(repo, commit):
    """commit が、今いるブランチの最新のコミット（HEAD）なら True を返す。"""
    ...  # 自分で書く


def choose_undo(repo, commit):
    """取り消し方を "reset" か "revert" で返す。"""
    ...  # 自分で書く


def undo(repo, commit):
    """choose_undo で選んだ方法で commit を取り消し、選んだ方法を返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `git branch -r --contains コミット`は、そのコミットを含むリモートのブランチ名を表示する。何も表示されなければ、pushしていない
- `git rev-parse HEAD~1`は、`HEAD~1`をコミットの番号（ハッシュ）に変える。両方を番号にしてから比べる
<!-- /design -->

```bash
python check.py I01-GIT-001-H1
```

```text
✅ 1 pushしたかどうかを判定できる
✅ 2 取り消し方を選べる
✅ 3 pushしたコミットはrevertで取り消す
✅ 4 まだpushしていない最新のコミットはresetで戻す

合格：4/4。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-GIT-001-Q2`"

    `choose_undo`は、pushしていない**途中の**コミット（最新ではないもの）にも`"revert"`を選びます。

    - pushしていないなら履歴を書きかえても困る人はいないのに、なぜこの道具は`reset`を選ばないのだと思いますか。`git reset --soft HEAD~2`を実行すると、何が起きるかを考えてみましょう。
    - pushしていない途中のコミットを、きれいに消したり直したりしたいときは、どうすればよいと思いますか（次のレッスンにつながります）。

## Claudeと答え合わせしよう

```text
I01-GIT-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - コミット前の変更は`restore`、コミットは`reset`か`revert`で取り消す
    - pushしたコミットは、履歴を書きかえずに`revert`で打ち消す
    - `reset --soft`はコミットだけを戻し、変更は残す。`--hard`は変更まで消すので慎重に
    - 間違えて`reset`しても、しばらくは`git reflog`で取り戻せる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `git revert`でエディタが開いて止まる | `--no-edit`を付けたか。開いた場合は、保存して閉じれば続く |
| revertでコンフリクトが起きた | あとのコミットが同じ行を変えている。ファイルを直して`git add`し、`git revert --continue` |
| `is_pushed`がいつも`False` | テストのリポジトリには`origin`がある。`git branch -r`（`-r`はリモート）を使っているか |
| 消したつもりのコミットを取り戻したい | `git reflog`で番号を探し、`git reset --hard 番号`（変更を消すので注意） |

## 片付け

練習用のリポジトリを消します。

```bash
rm -rf ~/uitho-practice/undo
```

!!! next "次のレベル"

    上級では、Gitの内部（オブジェクトと参照）から取り消しの仕組みを理解し、大きな事故（機密情報をpushした、など）の対応手順を学びます。
