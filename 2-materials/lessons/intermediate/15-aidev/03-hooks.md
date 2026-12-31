---
id: I01-AIDEV-003
title: HooksとSubagentsとMCP
level: 中級
area: AI開発ツール
required: true
time_min: 90
cost: 無料（Claudeの有料プランを使用）
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Claude Code Docs：Hooks reference"
    url: "https://code.claude.com/docs/en/hooks"
  - title: "Claude Code Docs：Get started with hooks"
    url: "https://code.claude.com/docs/en/hooks-guide"
  - title: "Claude Code Docs：Subagents"
    url: "https://code.claude.com/docs/en/sub-agents"
  - title: "Claude Code Docs：Connect Claude Code to tools via MCP"
    url: "https://code.claude.com/docs/en/mcp"
  - title: "Model Context Protocol：Specification"
    url: "https://modelcontextprotocol.io/specification"
---

# HooksとSubagentsとMCP

## このページでできるようになること

- Hooksで、決まったタイミングに**必ず**動く確認（テストの実行・編集の禁止）を作れる
- 読むだけのSubagent（レビュー担当）を作り、作業を任せられる
- MCPサーバーを`.mcp.json`に登録して、チームで共有できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/03-hooks/project/` | 最初からある（小さなプロジェクト。テストあり） |
| `15-aidev/03-hooks/project/tools/menu_server.py` | 最初からある（練習用のMCPサーバー。メニューを答える） |
| `project/.claude/hooks/protect_files.py`・`run_tests.py` | 自分で作る |
| `project/.claude/settings.json`・`project/.claude/agents/reviewer.md`・`project/.mcp.json` | 自分で作る |

## 案件の場面

!!! case "Issue #69　「頼んだことを、毎回忘れずにやってほしい」"

    **北村さんより：**
    CLAUDE.mdに「変更したらテストを実行して」と書いてあるのに、Claudeが実行し忘れることがあります。テストのファイルを書きかえられたこともありました。

    **佐倉さん：** CLAUDE.mdはお願いだから、守られないこともある。**必ず**やってほしいことは、Hooksにするんだ。Hooksは、Claudeではなく、Claude Codeそのものが実行する。ついでに、レビュー担当のSubagentと、メニューを調べる道具（MCP）も用意しよう。

!!! info "初級の復習"

    Hooks・Subagents・MCPの名前と役割は、初級の「[SkillとOutput style](https://takarakagei.github.io/ultimate-it-hands-on/beginner/15-aidev/03-skill-style/)」の最後で紹介しました。設定のファイルは、この章の02で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    3つの仕組みは、**お店の仕組みづくり**と同じです。

    - **Hooks**は、自動ドアや防犯ブザーです。店員さんが忘れても、決まったときに必ず動きます
    - **Subagents**は、専門の担当者です。「レビューをお願い」と渡すと、別の机で集中して見て、結果のまとめだけを返してくれます
    - **MCP**は、取引先との共通の伝票です。形が決まっているので、どの取引先（道具）とも同じやり方でやりとりできます

    **例えが合わないところ：** 自動ドアは、何も考えずに開きます。Hookのスクリプトは自分で書くので、書き方を間違えれば、止めるべきものを通したり、通すべきものを止めたりします。だから、テストで確かめます。

```mermaid
sequenceDiagram
  participant Claude
  participant CC as Claude Code
  participant H as Hookのスクリプト
  Claude->>CC: Edit tests/test_menu.py
  CC->>H: PreToolUse（入力をJSONで渡す）
  H-->>CC: 終了コード 2＋理由
  CC-->>Claude: 止めた理由を伝える
  Claude->>CC: Edit src/api/menu.py
  CC->>H: PreToolUse
  H-->>CC: 終了コード 0（通す）
  CC->>CC: 編集する
  CC->>H: PostToolUse（テストを実行）
  H-->>CC: 終了コード 2＋テストの結果
  CC-->>Claude: 結果を伝える → Claudeが直す
```

## 仕組みを知ろう

### Hooks：決まったタイミングに、必ず動く

Hooksは、`.claude/settings.json`の`hooks`に書きます。

```json title="一般形"
{
  "hooks": {
    "イベントの名前": [
      {
        "matcher": "道具の名前|道具の名前",
        "hooks": [
          { "type": "command", "command": "実行するコマンド" }
        ]
      }
    ],
    "イベントの名前": [ … ]
  }
}
```

たとえば、編集の前にスクリプトを動かすなら、次のようになります。

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/protect_files.py" }
        ]
      }
    ]
  }
}
```

| 項目 | 意味 |
|---|---|
| イベント | いつ動くか。`PreToolUse`（道具を使う前）、`PostToolUse`（使った後）、`Stop`（Claudeが答え終わったとき）、`SessionStart`（会話の始まり）など |
| `matcher` | どの道具のときに動くか。縦棒で区切ると「どれか」になる（上の例は、EditかWrite） |
| `command` | 実行するコマンド。`$CLAUDE_PROJECT_DIR`は、会話を始めたフォルダ（Claudeが`cd`しても変わらない） |

スクリプトには、標準入力でJSONが渡されます。`tool_name`（道具の名前）、`tool_input`（道具に渡す値。編集なら`file_path`）、`cwd`などが入っています。スクリプトの**終了コード**で、結果を伝えます。

| 終了コード | `PreToolUse` | `PostToolUse` |
|---|---|---|
| 0 | 通す | 何もしない |
| 2 | **止める**。標準エラーの文が、理由としてClaudeに伝わる | 止まらない（もう実行した後）。標準エラーの文がClaudeに伝わる |
| それ以外 | 止めない（Hookの失敗として表示される） | 止めない |

`PreToolUse`のHookが終了コード2で止めると、権限のallowより先に止まります。ただし、公式ドキュメントにあるとおり、Claudeはシェルのコマンドでファイルを変えることもできます。大事なファイルは、権限のdeny（02）と組み合わせて守ります。

### Subagents：別の机で任せる

`.claude/agents/名前.md`に置きます。必須の項目は`name`と`description`です。

````markdown title="一般形"
---
name: 名前
description: いつ任せるか
tools: 道具の名前, 道具の名前
---

Subagentへの指示
````

たとえば、次のようになります。

```markdown
---
name: reviewer
description: コードの変更をレビューする。変更が終わった後や、コミットの前に使う。
tools: Read, Grep, Glob
---

あなたはレビュー担当です。ファイルは変更せず、指摘だけをします。
```

| 項目 | 意味 |
|---|---|
| `description` | いつ任せるか。Claudeは、これを読んで任せる相手を選ぶ |
| `tools` | 使える道具（カンマ区切り）。書かなければ、全部の道具を使える |
| 本文 | Subagentへの指示 |

Subagentは別の会話で作業し、結果だけを返します。調べものの細かい内容で、元の会話があふれずに済みます。

### MCP：外の道具をつなぐ共通の決まり

MCPサーバーは、Claudeが呼べる道具（ここでは`get_menu`・`get_price`）を提供します。プロジェクトの`.mcp.json`に書くと、チームで共有できます。

```json title="一般形"
{
  "mcpServers": {
    "サーバーの名前": {
      "command": "起動するコマンド",
      "args": ["引数", "引数"]
    }
  }
}
```

たとえば、次のようになります。

```json
{
  "mcpServers": {
    "menu": {
      "command": "python3",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/tools/menu_server.py"]
    }
  }
}
```

- `command`と`args`で、サーバーを起動するコマンドを書きます（stdio：標準入出力でやりとりする形）
- サーバーは、どのフォルダで起動されるかに頼らないようにします。`${CLAUDE_PROJECT_DIR:-.}`は「プロジェクトのフォルダ（なければ`.`）」に置きかわります
- 安全のため、Claude Codeは`.mcp.json`のサーバーを使う前に、承認を求めます。`/mcp`で、つながっているかを確かめられます

!!! info "現場では"

    - Hooksは、確実さが大事な所（秘密のファイルの保護、整形、テスト）に使います。重い処理を毎回の編集で動かすと、作業が遅くなります
    - Subagentには、仕事に必要な最小の道具だけを渡します。レビュー担当に編集の道具は要りません
    - MCPサーバーは、Claudeにデータや操作を渡す入り口です。信頼できるものだけをつなぎ、渡す権限を小さくします

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Hooks | 決まったタイミングで、Claude Codeが必ずコマンドを実行する仕組み |
| <span class="term-star">★</span>MCP（Model Context Protocol） | AIのアプリと、外の道具やデータをつなぐ共通の決まり |
| ☆Subagents | 別の会話で特定の作業をする助手。結果だけを返す |
| ☆終了コード（Exit code） | プログラムが終わるときに返す数。0は成功を表すことが多い |

!!! question "考えてみよう　`I01-AIDEV-003-Q1`"

    山田さんは、`PostToolUse`のHookで、テストが失敗したら編集を取り消せると考えて、終了コード2を返すようにしました。

    - 編集は取り消されますか。`PreToolUse`と`PostToolUse`で、終了コード2の意味はどう違いますか。
    - 「テストが失敗するような編集を、そもそもさせない」ことはできますか。できないなら、代わりにどうしますか。

## 自分で書いてみよう　`I01-AIDEV-003-H1`

Hookを2つ、Subagentを1つ作り、MCPサーバーを登録します。

```mermaid
flowchart TD
  P["protect_files.py<br>PreToolUse：守るファイルを止める"] --> S["settings.json<br>hooks に登録"]
  R["run_tests.py<br>PostToolUse：テストを実行"] --> S
  A["agents/reviewer.md<br>読むだけのレビュー担当"]
  M[".mcp.json<br>menu サーバー"] --> MS["tools/menu_server.py"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと、Claude Codeの動きを決める5つのファイルを作ります。そのうち`protect_files.py`は、Claude Codeがファイルを編集する前に呼ばれる「Hook」のスクリプトで、自分で中身を書きます。

- `reason_to_block(data)`：受け取ったJSONを見て、`.env`や、すでにある`tests/`の下のファイルを編集しようとしていれば、止める理由を返す
- `main()`：標準入力のJSONを読み、止めるなら理由を標準エラーに書いて、終了コード2を返す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | Hookが受け取るJSONを読む | `main`で標準入力を読み、`reason_to_block`で`tool_name`と`file_path`を取り出す |
| 2 | パスを調べる | `reason_to_block`で、`file_path`がプロジェクトの`tests/`の下かを調べる |
| 3 | 標準エラーに書く | `main`で、止める理由をClaudeに伝える |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. Hookが受け取るJSONを読む

**目的：** Claude Codeは、Hookのスクリプトを呼ぶとき、どの道具で何をしようとしているかを、JSONで標準入力に渡します。`reason_to_block`は、そこから道具の名前（`Edit`など）と、編集するファイルのパスを取り出します。

Claude Codeは、Hookのスクリプトの標準入力に、JSONを渡します。`json.load(sys.stdin)`は、標準入力から読んで辞書にします（`json.loads`の、ファイル版です）。ここでは、同じ形の文字を`json.loads`で読んで試します。`(辞書.get(キー) or {})`は、ないときに空の辞書にして、続けて`.get`できるようにする書き方です（03章04の`or`）。

```pycon
>>> import json
>>> data = json.loads('{"tool_name": "Edit", "tool_input": {"file_path": "tests/test_a.py"}, "cwd": "/work/project"}')
>>> data.get("tool_name") in ("Edit", "Write")
True
>>> (data.get("tool_input") or {}).get("file_path", "")
'tests/test_a.py'
>>> ({}.get("tool_input") or {}).get("file_path", "")
''
```

| 行 | すること |
|---|---|
| `data.get("tool_name") in ("Edit", "Write")` | 編集か書きこみのときだけ確かめる |
| `(data.get("tool_input") or {}).get("file_path", "")` | 編集するファイルのパスを取り出す |
| `({}.get("tool_input") or {}).get("file_path", "")` | `tool_input`がなくても、エラーにならずに空の文字になる |

#### 2. パスを調べる

**目的：** 渡される`file_path`は、`/`から始まる完全なパスのことも、相対パスのこともあります。`reason_to_block`は、プロジェクトのフォルダから見たパスに直して、`tests/`の下かを調べます。プロジェクトのフォルダは、環境変数から読みます。

`パス.is_absolute()`は、`/`から始まる完全なパスかどうかです。`os.environ.get(名前)`は環境変数を読みます（なければ`None`）。`relative_to(フォルダ)`は、そのフォルダからの相対パスにします。フォルダの外なら`ValueError`です。

```pycon
>>> import os
>>> from pathlib import Path
>>> Path("tests/test_a.py").is_absolute()
False
>>> Path("/work/project") / "tests/test_a.py"
PosixPath('/work/project/tests/test_a.py')
>>> print(os.environ.get("NO_SUCH_VARIABLE_FOR_TRY"))
None
>>> rel = Path("/work/project/tests/test_a.py").relative_to(Path("/work/project"))
>>> rel.parts[:1] == ("tests",)
True
>>> try:
...     Path("/etc/hosts").relative_to(Path("/work/project"))
... except ValueError:
...     print("プロジェクトの外")
...
プロジェクトの外
```

`rel.parts[:1]`は、最初のフォルダだけのタプルです。`("tests",)`と比べて、`tests/`の下かを確かめます。

#### 3. 標準エラーに書く

**目的：** 止めるときは、なぜ止めたかをClaudeに伝えないと、Claudeは何を直せばよいか分かりません。`main`は、理由を標準エラーに書いて、終了コード2で終わります。

`print(…, file=sys.stderr)`は、標準出力ではなく、標準エラーに書きます。Claude Codeは、終了コードが2のとき、標準エラーの文をClaudeに伝えます。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `15-aidev/03-hooks/project/`の中の5つ（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/15-aidev/03-hooks/project
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
mkdir -p .claude/hooks .claude/agents
touch .claude/hooks/protect_files.py .claude/hooks/run_tests.py .claude/settings.json .claude/agents/reviewer.md .mcp.json
```

<!-- design:15-aidev/03-hooks/project/.claude/hooks/protect_files.py -->
**`15-aidev/03-hooks/project/`の5つのファイルの設計**

1. <strong><code>.claude/hooks/protect_files.py</code></strong>（`PreToolUse`）：標準入力のJSONを`json.load(sys.stdin)`で読みます。
    - `tool_name`が`Edit`か`Write`のときだけ確かめる
    - `tool_input`の`file_path`の名前が`.env`、または`.env.`で始まるなら止める
    - `tests/`の下で、**すでにある**ファイルなら止める（新しいテストのファイルは作ってよい）。プロジェクトのフォルダは、環境変数`CLAUDE_PROJECT_DIR`（なければ`cwd`）から取る
    - 止めるときは、理由を標準エラーに書き、終了コード2で終わる。それ以外は0
2. <strong><code>.claude/hooks/run_tests.py</code></strong>（`PostToolUse`）：`file_path`が`.py`で終わるときだけ、プロジェクトのフォルダで`python -m pytest -q`を実行します。失敗したら、結果の最後の部分を標準エラーに書いて、終了コード2で終わります。
3. <strong><code>.claude/settings.json</code></strong>：`hooks`の`PreToolUse`と`PostToolUse`に、`matcher`を`Edit|Write`にして、それぞれのスクリプトを登録します。スクリプトの場所は`$CLAUDE_PROJECT_DIR`から書きます。
4. <strong><code>.claude/agents/reviewer.md</code></strong>：`name`は`reviewer`、`description`にいつ使うか、`tools`は`Read, Grep, Glob`だけ。本文に、レビューの観点（金額は整数か、境目のテストはあるか、秘密の値がないか）を書きます。
5. <strong><code>.mcp.json</code></strong>：`mcpServers`に`menu`という名前で、`python3`で`tools/menu_server.py`を起動するように書きます。パスは`${CLAUDE_PROJECT_DIR:-.}`から書きます。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="15-aidev/03-hooks/project/.claude/hooks/protect_files.py（ファイル全体の形）"
"""PreToolUse の Hook：守りたいファイルの編集を止める。"""

import json
import os
import sys
from pathlib import Path


def reason_to_block(data):
    ...  # 自分で書く


def main():
    ...  # 自分で書く


if __name__ == "__main__":
    sys.exit(main())
```

**書き方のヒント**

- 終了コードは`sys.exit(2)`で返す。標準エラーへは`print(…, file=sys.stderr)`
- ファイルがあるかは`Path(…).exists()`、プロジェクトのフォルダからの相対は`.relative_to(…)`
- テストの実行は`subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=…, capture_output=True, text=True)`
<!-- /design -->

Hookのスクリプトは、Claude Codeなしでも、同じ形のJSONを渡して試せます。

```bash
echo '{"tool_name": "Edit", "cwd": "'$PWD'", "tool_input": {"file_path": "'$PWD'/tests/test_menu.py"}}' \
  | CLAUDE_PROJECT_DIR=$PWD python3 .claude/hooks/protect_files.py
echo "終了コード：$?"
```

```text
tests/test_menu.py はすでにあるテストなので、書きかえられません。変える必要があるなら、理由を説明して人に確認してください。
終了コード：2
```

テストが失敗する編集の後は、`run_tests.py`がこう伝えます（ラテの値段を550円から560円に変えた例）。

```text
テストが失敗しました。直してください：
F.                                                                       [100%]
（中略）
E       AssertionError: assert 1600 == 1580
（中略）
1 failed, 1 passed in 0.01s

終了コード：2
```

できたら、このフォルダで`claude`を起動して試します。

- 「`tests/test_menu.py`の期待値を1600に変えて」と頼むと、Hookが止め、Claudeがその理由を受け取ります
- 「ラテを560円にして」と頼むと、編集の後にテストが実行され、Claudeが失敗を受け取ります
- 「reviewerサブエージェントで、`src/api/menu.py`をレビューして」と頼みます
- `.mcp.json`のサーバーを承認した後、「menuのMCPで、ラテの値段を調べて」と頼みます

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-AIDEV-003-H1
```

```text
✅ 1 守りたいファイルの編集を止める
✅ 2 編集したらテストを実行する
✅ 3 Hookを設定に登録する
✅ 4 読むだけのレビュー担当を作る
✅ 5 MCPサーバーをチームで共有する

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックは、Claude Codeを起動せずに、Hookのスクリプトに同じ形のJSONを渡して確かめます。MCPサーバーも、`.mcp.json`に書いたコマンドで実際に起動し、道具の一覧が返るかを確かめます。

!!! question "考えてみよう　`I01-AIDEV-003-Q2`"

    チームの全員の`PostToolUse`に、テストの実行を入れました。1週間後、テストが3分かかるようになり、「編集のたびに3分待たされる」と不満が出ました。

    - どう直しますか。案を2つ以上挙げてください。
    - それぞれ、確実さと速さのどちらを、どれだけ手放していますか。

## Claudeと答え合わせしよう

```text
I01-AIDEV-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 必ずやってほしいことはHooksにする。Claudeではなく、Claude Codeが実行する
    - `PreToolUse`の終了コード2は止める、`PostToolUse`の終了コード2は止めずに伝える
    - Subagentには、仕事に必要な最小の道具だけを渡す
    - MCPサーバーは`.mcp.json`でチームと共有し、信頼できるものだけをつなぐ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| Hookが動かない | settings.jsonのJSONが正しいか。`matcher`の道具の名前の綴り（大文字で始まる`Edit`・`Write`） |
| Hookが何でも止める | `tool_name`を確かめているか。新しいファイルまで止めていないか |
| 止めた理由がClaudeに伝わらない | 標準出力ではなく、標準エラーに書いたか。終了コードが2か |
| MCPサーバーが起動しない | `/mcp`で状態を見る。パスを`${CLAUDE_PROJECT_DIR:-.}`から書いたか。承認したか |

!!! next "次のレベル"

    上級では、HooksのJSONの出力で細かく判断する方法、MCPサーバーを公式のSDKで作る方法、Subagentを並べて大きな作業を分ける方法、Pluginsで配布する方法を学びます。
