---
id: I01-AIDEV-002
title: ルールとチームの設定
level: 中級
area: AI開発ツール
required: true
time_min: 60
cost: 無料（Claudeの有料プランを使用）
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Claude Code Docs：How Claude remembers your project（CLAUDE.md・rules）"
    url: "https://code.claude.com/docs/en/memory"
  - title: "Claude Code Docs：Configure permissions"
    url: "https://code.claude.com/docs/en/permissions"
  - title: "Claude Code Docs：Settings"
    url: "https://code.claude.com/docs/en/settings"
---

# ルールとチームの設定

## このページでできるようになること

- CLAUDE.mdに書くこと・書かないことを分けて、短く保てる
- `.claude/rules/`で、特定のファイルを触るときだけ効くルールを作れる
- 権限（allow・ask・deny）を、チームで共有する設定にできる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/02-team-settings/project/` | 最初からある（チームで開発している小さなプロジェクト） |
| `15-aidev/02-team-settings/project/CLAUDE.md` | 最初からある（ふくらみすぎたメモ）。自分で直す |
| `15-aidev/02-team-settings/project/.gitignore` | 最初からある。自分で直す |
| `15-aidev/02-team-settings/project/.claude/rules/api.md`・`tests.md` | 自分で作る |
| `15-aidev/02-team-settings/project/.claude/settings.json` | 自分で作る |

## 案件の場面

!!! case "Issue #67　「Claudeの動きが、人によって違う」"

    **山田さんより：**
    同じプロジェクトなのに、私のClaudeは金額を小数で計算し、北村さんのClaudeは整数で計算します。CLAUDE.mdは120行以上あって、決済サービスのキーまで書いてありました。

    **佐倉さん：** CLAUDE.mdは、毎回の会話で必ず読まれる。長いほど、大事な決まりが埋もれるんだ。分野ごとのルールは`.claude/rules/`に分けて、関係するファイルを触るときだけ読ませよう。してよいこと・いけないことは、お願いではなく、権限の設定で決める。どちらもGitに入れて、チームで同じものを使うよ。

!!! info "初級の復習"

    CLAUDE.mdとsettings.json、設定スコープ（ユーザー・プロジェクト・ローカル）は、初級の「[CLAUDE.mdとsettings.json](https://takarakagei.github.io/ultimate-it-hands-on/beginner/15-aidev/02-config/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    チームの設定は、**お店の新人さんに渡すもの**と同じです。

    - **CLAUDE.md**は、初日に渡す1枚の「お店の決まり」。短くないと、大事なことが頭に残りません
    - **rules**は、持ち場ごとのマニュアル。レジに立つときにレジのマニュアル、厨房では厨房のマニュアルを開きます
    - **権限の設定**は、鍵です。「金庫は開けないでね」とお願いするより、金庫の鍵を渡さないほうが確実です

    **例えが合わないところ：** 新人さんは、マニュアルを一度読めば覚えます。Claudeは会話ごとに忘れるので、毎回読まれる仕組みにしておきます。

```mermaid
flowchart TD
  ST["会話の始まり"] --> CM["CLAUDE.md<br>（必ず読む）"]
  ST --> RN["paths のない rules<br>（必ず読む）"]
  ED["src/api/menu.py を<br>読む・編集する"] --> RA["rules/api.md<br>（このときだけ読む）"]
  CALL["道具を使う<br>（コマンド・編集）"] --> PM{"権限<br>deny → ask → allow"}
```

## 仕組みを知ろう

### CLAUDE.mdに書くこと・書かないこと

| 書く | 書かない |
|---|---|
| テストの実行のしかた（Claudeが自分で確かめるのに使う） | ファイルの一覧（Claudeが自分で調べれば分かる） |
| 調べても分からない、チームの決まり | 一般的なコードの書き方（言語の決まりどおりなら不要） |
| 分野ごとのルールの置き場所 | 一部のファイルだけのルール（rulesに分ける） |
| | キー・パスワードなどの秘密の値（Gitに入って広まる） |

### rules：触るときだけ効くルール

`.claude/rules/`に置いたMarkdownのファイルは、ルールとして読まれます。先頭のfront matterに`paths`を書くと、そのパターンに合うファイルを、Claudeが読む・書く・編集するときだけ読まれます。

````markdown title="一般形"
---
paths:
  - "ファイルのパターン"
  - "ファイルのパターン"
---

# ルールの見出し

- ルール
````

たとえば、次のようになります。

```markdown
---
paths:
  - "src/api/**/*.py"
---

# 金額の計算（src/api/）

- 金額は整数（円）で扱う
```

| 書き方 | 読まれるとき |
|---|---|
| `paths`あり | パターンに合うファイルを、読む・書く・編集するとき |
| `paths`なし | 会話の始まりに必ず（CLAUDE.mdと同じ扱い） |

- パターンは、プロジェクトのフォルダからの相対です。`**`は「何階層でも」、`*`は「名前の一部」を表します
- front matterで読まれる項目は`paths`だけです。ほかの項目は、エラーなしに無視されます
- front matterのYAMLが壊れていると、`paths`がないものとして、いつも読まれます。エラーは表示されないので、気づきにくいです

### 権限：お願いではなく、設定で決める

```json title="一般形"
{
  "permissions": {
    "allow": ["道具の名前(対象)", "道具の名前(対象)"],
    "ask": ["道具の名前(対象)"],
    "deny": ["道具の名前(対象)"]
  }
}
```

`allow`は確かめずに許す、`ask`は毎回たずねる、`deny`は禁止です。道具の名前は`Bash`・`Read`・`Edit`など、対象はコマンドやファイルのパターンです。たとえば、次のようになります。

```json
{
  "permissions": {
    "allow": ["Bash(python -m pytest *)"],
    "ask": ["Edit(./tests/**)"],
    "deny": ["Read(./.env)"]
  }
}
```

ルールは**deny → ask → allowの順で**調べられ、最初に当てはまったもので決まります。広いdenyは、狭いallowより強いので、allowで例外を作ることはできません。

| ルールの例 | 意味 |
|---|---|
| `Bash(python -m pytest *)` | `python -m pytest`で始まるコマンド。`*`の前の空白も、ルールの一部 |
| `Edit(./tests/**)` | `tests`の下のファイルの編集。Editのルールは、ファイルを変える道具すべてに効く |
| `Read(./.env)` | `.env`を読むこと。Readのdenyは、同じファイルの編集も止める |

!!! info "現場では"

    - 共有する`.claude/settings.json`と`.claude/rules/`はGitに入れ、レビューを通して変えます。自分だけの`.claude/settings.local.json`と`CLAUDE.local.md`は、Gitに入れません
    - `Read(./.env.*)`をdenyにすると、`.env.example`も読めなくなります。困るなら、例のファイルの名前を変えるか、そのルールを外して`.env`だけを止めます
    - 権限は「事故を防ぐ柵」です。人の確認（差分を読む・レビュー）の代わりにはなりません

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Rules（`.claude/rules/`） | 分野やファイルごとのルール。`paths`で、効く範囲を決められる |
| <span class="term-star">★</span>権限のルール（Permission rules） | 道具の使用を、allow（許可）・ask（確認）・deny（禁止）で決める設定 |
| ☆globパターン（Glob pattern） | `**`や`*`で、ファイルの場所をまとめて表す書き方 |

!!! question "考えてみよう　`I01-AIDEV-002-Q1`"

    北村さんは、CLAUDE.mdに「`.env`は絶対に読まないでください」と、大きく書きました。

    - これだけで十分ですか。Claudeが`.env`を読んでしまうのは、どんなときですか。
    - 確実に止めるには、どうしますか。それでも残る危険はありますか。

## 自分で書いてみよう　`I01-AIDEV-002-H1`

ふくらみすぎたCLAUDE.mdを整理し、ルールと権限の設定に分けます。

```mermaid
flowchart LR
  OLD["CLAUDE.md<br>126行・キー入り"] --> NEW["CLAUDE.md<br>40行以内"]
  OLD --> API["rules/api.md<br>金額のルール"]
  OLD --> TST["rules/tests.md<br>テストのルール"]
  OLD -.->|"消す"| KEY["キー → .env へ"]
  NEW --> SET["settings.json<br>allow・ask・deny"]
```

**作る・直すファイル：** `15-aidev/02-team-settings/project/`の中の5つ（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/15-aidev/02-team-settings/project
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
mkdir -p .claude/rules
touch .claude/rules/api.md .claude/rules/tests.md .claude/settings.json
```

<!-- design:15-aidev/02-team-settings/project/.claude/settings.json -->
**`15-aidev/02-team-settings/project/`の5つのファイルの設計**

1. <strong><code>CLAUDE.md</code></strong>：今のCLAUDE.mdを読み、次のように直します。
    - 決済サービスのキーを消す（キーは`.env`に書くもので、例は`.env.example`にある）
    - ファイルの一覧、一般的なコードの書き方、昔のメモを消す
    - テストの実行のしかた（`python -m pytest -q`）と、チームの決まりを残す
    - 「金額の計算」と「テストについて」は、rulesに移す（ここには残さない）
    - 全部で40行以内にする
2. <strong><code>.claude/rules/api.md</code></strong>：front matterの`paths`を`src/api/`の下の`.py`だけに合うように書き、本文に金額の計算のルールを移します。
3. <strong><code>.claude/rules/tests.md</code></strong>：`paths`を`tests/`の下の`.py`に合うように書き、本文に「テストの期待値を勝手に変えない」ことを書きます。
4. <strong><code>.claude/settings.json</code></strong>：`permissions`に、次を書きます。

    | 種類 | 入れるもの |
    |---|---|
    | `allow` | テストの実行（`python -m pytest`）、`git status`、`git diff` |
    | `ask` | `tests`の下のファイルの編集 |
    | `deny` | `.env`と`.env.`で始まるファイルを読むこと |

5. <strong><code>.gitignore</code></strong>：`.env`、`.claude/settings.local.json`、`CLAUDE.local.md`を足します。`.claude/`の全体は外しません（共有するので）。
<!-- /design -->

できたら、このフォルダで`claude`を起動して、効いているかを確かめます。`/context all`を実行すると、「Memory files」の下に、読まれているCLAUDE.mdやルールが表示されます（`/memory`は、それらを開いて編集するためのコマンドです）。`src/api/menu.py`を読ませてから「金額のルールを教えて」と聞くと、rules/api.mdの内容に沿って答えるはずです。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-AIDEV-002-H1
```

```text
✅ 1 CLAUDEのメモを短くした
✅ 2 金額のルールをAPIのコードだけに効かせる
✅ 3 テストのルールをテストだけに効かせる
✅ 4 権限をチームで共有する
✅ 5 自分だけの設定はGitに入れない

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックは、Claude Codeを起動せずに、ファイルの中身だけを確かめます。`paths`は、`src/api/payment/card.py`には合い、`src/web/server.py`には合わないかも試します。

!!! question "考えてみよう　`I01-AIDEV-002-Q2`"

    山田さんが`rules/api.md`を作ったのに、`src/api/menu.py`を直すとき、金額のルールが守られませんでした。調べると、front matterが次のようになっていました。

    ```markdown
    ---
    path: src/api/**/*.py
    ---
    ```

    - 何が起きていると考えられますか。このルールは、いつ読まれていますか。
    - こうした「静かに効かない設定」に、早く気づくには、どうしますか。

## Claudeと答え合わせしよう

```text
I01-AIDEV-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - CLAUDE.mdは毎回読まれる。短く、調べても分からない決まりだけを書く
    - 一部のファイルだけのルールは、`paths`付きのrulesに分ける
    - してはいけないことは、お願いではなく、権限（deny・ask）で決める。順番はdeny → ask → allow
    - 共有する設定はGitに入れ、自分だけの設定と秘密の値は入れない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ルールが読まれない | 項目名が`paths`（複数形）か。パターンが、プロジェクトのフォルダからの相対になっているか |
| ルールがいつも読まれる | front matterのYAMLが壊れていないか（`---`で閉じたか、`[`を閉じたか） |
| settings.jsonが効かない | JSONとして正しいか（最後のカンマ、コメント） |
| `python -m pytest -q`で確認を求められる | allowのルールが`Bash(python -m pytest *)`の形か |

!!! next "次のレベル"

    上級では、会社全体で強制する設定（managed settings）、Pluginsでチームの設定を配布する方法、権限モードの使い分け、サンドボックスを学びます。
