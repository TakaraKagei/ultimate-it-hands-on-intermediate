---
id: I01-OS-001
title: 探す・つなぐ・自動化する
level: 中級
area: OSとLinux
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  bash: "3.2（macOS）／5系（Linux）"
  shellcheck: "任意"
sources:
  - title: "man7.org：bash(1)（set の pipefail）"
    url: "https://man7.org/linux/man-pages/man1/bash.1.html"
  - title: "man7.org：grep(1)"
    url: "https://man7.org/linux/man-pages/man1/grep.1.html"
  - title: "man7.org：find(1)"
    url: "https://man7.org/linux/man-pages/man1/find.1.html"
  - title: "ShellCheck wiki：SC2086"
    url: "https://www.shellcheck.net/wiki/SC2086"
---

# 探す・つなぐ・自動化する

## このページでできるようになること

- `find`と`grep`で、たくさんのファイルから、必要な行を探せる
- パイプで小さなコマンドをつなぎ、「数える・並べる」を1行でできる
- 調べる手順をシェルスクリプトにまとめ、安全に何度でも動かせる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `02-os/01-shell/logs/` | 最初からある（Webサーバーのアクセスログと、APIのログ） |
| `02-os/01-shell/report.sh` | 自分で作る（`I01-OS-001-H1`） |

## 案件の場面

!!! case "Issue #21　「3月12日のお昼、注文できなかったと言われた」"

    **森店長より：**
    3月12日のお昼すぎに、何人かのお客さまから「注文ボタンを押してもエラーになった」と言われました。何が起きていたのか、調べてもらえますか。

    **北村さん：** サーバーのログは、フォルダの中に日付ごとのファイルで入っている。1つずつ開いて目で探すのは大変だから、コマンドで探して、数えよう。うまくいったら、スクリプトにしておけば、次から誰でも同じ調べ方ができる。

!!! info "初級の復習"

    ファイルとパスの操作は「[ファイルとパスを操作しよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/02-os/02-files/)」、実行権限は「[権限とユーザー](https://takarakagei.github.io/ultimate-it-hands-on/beginner/02-os/03-permissions/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    パイプ（`|`）は、**工場のベルトコンベア**です。1つの機械は、1つのことしかしません。「探す機械（`grep`）」「切り出す機械（`awk`）」「並べる機械（`sort`）」「数える機械（`uniq -c`）」をベルトでつなぐと、大きな仕事になります。前の機械が出したものが、そのまま次の機械に流れます。

    シェルスクリプトは、その**ラインの手順書**です。手順書にしておけば、別の人が、別の日に、同じラインを動かせます。

    **例えが合わないところ：** 工場のラインは、途中の機械が止まれば誰でも気づきます。シェルのパイプは、途中のコマンドが失敗しても、何もなかったように最後まで流れてしまいます。だから、失敗に気づく設定（`set -euo pipefail`）が要ります。

```mermaid
flowchart LR
  F["find<br>ファイルを探す"] --> G["grep<br>行を探す"]
  G --> A["awk<br>列を切り出す"]
  A --> S["sort<br>並べる"]
  S --> U["uniq -c<br>数える"]
  U --> R["sort -rn<br>多い順"]
```

## 仕組みを知ろう

### 探す：`find`と`grep`

| コマンド | すること | 例 |
|---|---|---|
| `find フォルダ -type f -name '*.log'` | 下のフォルダまで、名前が合うファイルを探す | `.log`で終わるファイル |
| `grep '文字' ファイル` | その文字を含む行を出す | `grep ' 500 ' access.log` |
| `grep -r` | フォルダの中を、下まで探す | `grep -r ERROR logs` |
| `grep -c` | 行ではなく、件数を出す | ファイルごとの件数 |
| `grep -h` | 行の前にファイル名を付けない | パイプで流すとき |

```bash title="一般形"
コマンド | sort   # 受け取った行を、並べかえて出す
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/02-os/01-shell
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
find logs -type f -name '*.log' | sort
```

```text
logs/app/api-2027-02-28.log
logs/app/api-2027-03-10.log
logs/app/api-2027-03-11.log
logs/app/api-2027-03-12.log
logs/web/access-2027-03-10.log
logs/web/access-2027-03-11.log
logs/web/access-2027-03-12.log
logs/web/archive/access-2027-02-28.log
```

`'*.log'`は、`'`で囲みます。囲まないと、シェルが先に、今いるフォルダのファイル名へ置き換えてから`find`を動かすことがあります。

### つなぐ：パイプ

アクセスログの1行は、空白で区切ると、次のように並んでいます。

```text
203.0.113.142 - - [12/Mar/2027:12:30:12 +0900] "POST /api/orders HTTP/1.1" 500 87 3.983
     $1       $2 $3        $4           $5       $6       $7         $8     $9 $10  $11
```

`awk '{print $7}'`で7番目（パス）を、`awk '$9 == 500'`で9番目（ステータス）が500の行を取り出せます。

```bash title="一般形"
awk '{print $番号}'          # 行を空白で区切り、その番号の列だけを出す
awk '$番号 == 値'            # その番号の列が値と同じ行だけを出す
コマンド | uniq -c           # 続けて同じ行をまとめ、何行あったかを前に付ける（先に sort しておく）
コマンド | sort -rn          # 数として（-n）、大きい順に（-r）並べる
```

```bash
grep ' 500 ' logs/web/access-2027-03-12.log | awk '{print $7}' | sort | uniq -c | sort -rn
```

```text
  17 /api/orders
```

時刻ごとにも数えられます。

```bash
grep ' 500 ' logs/web/access-2027-03-12.log | awk '{print substr($4, 14, 5)}' | sort | uniq -c | head -3
```

```text
   1 12:30
   2 12:31
   1 12:32
```

12時30分から、注文（`/api/orders`）だけが500エラーになっていました。`uniq -c`は「**となり合った**同じ行」しか数えないので、必ず先に`sort`します。

!!! info "現場では"

    `grep ' 500 '`は、データの大きさや時間が、たまたま500のときにも当たります。正確に数えるときは`awk '$9 == 500'`のように、列を決めて比べます。手元のログでは結果が同じでしたが、本番のログでは違うことがあります。

### 自動化する：シェルスクリプト

```mermaid
flowchart TD
  S["#!/usr/bin/env bash<br>set -euo pipefail"] --> C{"引数は正しい？<br>フォルダはある？"}
  C -->|"いいえ"| E["使い方を標準エラーに出す<br>exit 2"]
  C -->|"はい"| W["find・grep・awk・sort で調べる"]
  W --> O["まとめを表示<br>exit 0"]
```

| 書き方 | 意味 |
|---|---|
| `#!/usr/bin/env bash` | 1行目。このファイルをbashで動かす、という印 |
| `set -e` | コマンドが失敗したら、そこで止める |
| `set -u` | 決めていない変数を使ったら、エラーにする（打ち間違いに気づける） |
| `set -o pipefail` | パイプの途中のコマンドが失敗したら、パイプ全体を失敗にする |
| `$1`・`$#`・`${2:-}` | 1番目の引数・引数の数・2番目の引数（なければ空） |
| `"$dir"` | 変数は`"`で囲む。スペースの入ったフォルダ名でも、1つのまま渡せる |
| `>&2` | 標準エラーに出す（エラーのメッセージ用） |
| `exit 2` | 終了コード。0は成功、0以外は失敗 |

**終了コードの落とし穴：** `grep`は、1件も見つからないとき、終了コード1を返します（エラーではなく「なかった」という意味です）。

```bash
grep -c ERROR logs/app/api-2027-03-10.log; echo "終了コード: $?"
```

```text
0
終了コード: 1
```

`set -euo pipefail`のスクリプトでは、これが「失敗」と見なされ、スクリプトが黙って止まります。「なくてもよい」ところは`|| true`を付けます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>パイプ（Pipe） | 縦棒の記号で、前のコマンドの出力を、次のコマンドの入力にすること |
| <span class="term-star">★</span>シェルスクリプト（Shell script） | コマンドの手順を、ファイルにまとめたもの |
| <span class="term-star">★</span>終了コード（Exit status） | コマンドが終わったときに返す数。0が成功 |
| ☆標準エラー（Standard error） | エラーのメッセージを出す、出力とは別の出口 |
| ☆`set -euo pipefail` | 失敗や打ち間違いで止まるようにする、スクリプトの安全の設定 |
| ☆ShellCheck | シェルスクリプトの間違いやすいところを教えてくれる道具 |

!!! question "考えてみよう　`I01-OS-001-Q1`"

    山田さんが、古いログを消すスクリプトを書きました。

    ```bash
    #!/usr/bin/env bash
    dir=$1
    rm -rf $dir/archive
    ```

    - 引数を付け忘れて`./clean.sh`と動かすと、何が消えますか。
    - フォルダ名が`my logs`だったら、どうなりますか。
    - どう直せば安全になりますか。

## 自分で書いてみよう　`I01-OS-001-H1`

ログのフォルダを調べて、まとめを出すスクリプトを作ります。

```mermaid
flowchart LR
  IN["./report.sh logs 2027-03-12"] --> N[".log のファイル：2個"]
  IN --> ST["ステータス別の件数"]
  IN --> P["500エラーが多いパス（上位3件）"]
  IN --> M["ERRORが多いメッセージ（上位3件）"]
```

**作るファイル：** `02-os/01-shell/report.sh`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 02-os/01-shell/report.sh
chmod +x 02-os/01-shell/report.sh
```

<!-- design:02-os/01-shell/report.sh -->
**`02-os/01-shell/report.sh`の設計**

1. 1行目に`#!/usr/bin/env bash`、その下に、何をするスクリプトかと使い方をコメント（`#`）で書きます。次に`set -euo pipefail`を書きます。
2. 引数を確かめます。

    | 場合 | すること |
    |---|---|
    | 引数が0個、または3個以上 | `使い方: $0 ログのフォルダ [日付]`を標準エラーに出して、`exit 2` |
    | 1番目がフォルダでない（`[ ! -d "$dir" ]`） | `フォルダがありません: …`を標準エラーに出して、`exit 2` |

    1番目を`dir`、2番目を`day`（なければ空）に入れます。
3. 次の順に表示します。`day`が空なら全部、あれば名前にその日付を含むファイルだけを調べます（`-name "*${day}*.log"`）。

    | 表示 | 調べ方 |
    |---|---|
    | `ログのフォルダ：…` | `dir`をそのまま |
    | `.log のファイル：N個` | `find`で`.log`で終わるファイルを探し、`wc -l`で数える |
    | `--- ステータス別の件数 ---` | `access-`で始まるファイルの9番目の列を、多い順に数える |
    | `--- 500エラーが多いパス（上位3件） ---` | ステータスが500の行の7番目の列を、多い順に3件 |
    | `--- ERRORが多いメッセージ（上位3件） ---` | `.log`の` ERROR `を含む行の3番目から後ろを、`order=`・`key=`から後ろを消して、多い順に3件 |

**書き方のヒント**

- ファイルの中身をまとめて流すには`find … -exec cat {} +`、まとめて`grep`するには`find … -exec grep -h ' ERROR ' {} +`
- 「多い順に数える」は何回も使うので、`top() { sort | uniq -c | sort -rn; }`のような関数にすると読みやすい
- `wc -l`の数の前の空白は、`tr -d ' '`で消せる（macOSでは空白が付く）
- 3番目から後ろは`cut -d' ' -f3-`、後ろを消すのは`sed -e 's/ order=.*//'`
- `ERROR`が1件もない日も、最後まで動くようにする（`{ …; } || true`や`{ … || true; }`）
- macOSのbashは3.2と古いので、`mapfile`や連想配列は使わない
<!-- /design -->

```bash
cd 02-os/01-shell
./report.sh logs 2027-03-12
```

```text
ログのフォルダ：logs
.log のファイル：2個
--- ステータス別の件数 ---
 319 200
  17 500
  16 201
   8 404
--- 500エラーが多いパス（上位3件） ---
  17 /api/orders
--- ERRORが多いメッセージ（上位3件） ---
  17 order failed: payment timeout
```

3月12日の500エラーは、全部が注文で、原因は決済のタイムアウト（`payment timeout`）でした。日付を付けずに動かすと、2月28日にも同じエラーが1件あったことも分かります。

```bash
./report.sh; echo "終了コード: $?"
```

```text
使い方: ./report.sh ログのフォルダ [日付]
終了コード: 2
```

ShellCheckが入っていれば、間違いやすいところを調べてもらえます（何も表示されなければ合格です）。

```bash title="一般形"
shellcheck スクリプトのファイル   # シェルスクリプトの、間違いやすいところを調べる
```

```bash
shellcheck report.sh
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-OS-001-H1
```

```text
✅ 1 使い方とエラー
✅ 2 全部のログをまとめる
✅ 3 日付で絞る
✅ 4 見つからなくても最後まで動く
✅ 5 スペースの入ったフォルダ
✅ 6 安全の設定

合格：6/6。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-OS-001-Q2`"

    `report.sh`の、`ERROR`を探すところの`|| true`を消して、`./report.sh logs 2027-03-10`を動かしてみてください。

    - 何が表示され、終了コードはいくつでしたか。なぜですか。
    - このスクリプトを、毎朝自動で動かして、結果をチャットに送ることにしました。`|| true`を「どこにでも付けておけば安全」と言えますか。

## Claudeと答え合わせしよう

```text
I01-OS-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - `find`でファイルを、`grep`で行を探す。`awk`で列を切り出し、`sort | uniq -c | sort -rn`で数える
    - スクリプトには`set -euo pipefail`を書き、変数は`"`で囲む
    - 引数を確かめ、エラーは標準エラーに、終了コードで成功・失敗を伝える
    - 「見つからない」と「失敗した」を区別する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `permission denied: ./report.sh` | `chmod +x report.sh`をしたか（`bash report.sh`でも動かせる） |
| 同じパスが何行にも分かれて数えられる | `uniq -c`の前に`sort`したか |
| `[: …: binary operator expected` | `[ ! -d "$dir" ]`のように、変数を`"`で囲んだか |
| 途中まで表示して、何も言わずに終わる | `grep`が1件も見つけられず、終了コード1で止まっていないか |
| `.log.bak`まで数えてしまう | `-name '*.log'`のように、最後が`.log`のものだけにしたか |

!!! next "次のレベル"

    上級では、`jq`でJSONのログを調べる方法、`xargs`や`parallel`で並べて動かす方法、もっと大きな自動化をPythonに移す判断の仕方を学びます。
