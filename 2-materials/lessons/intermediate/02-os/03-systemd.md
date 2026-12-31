---
id: I01-OS-003
title: サービスとログの管理
level: 中級
area: OSとLinux
required: true
time_min: 95
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  systemd: "257（Debian 13 で確認）"
sources:
  - title: "systemd：systemd.service"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html"
  - title: "systemd：systemd.unit"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html"
  - title: "systemd：systemd.exec"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html"
  - title: "systemd：journalctl"
    url: "https://www.freedesktop.org/software/systemd/man/latest/journalctl.html"
  - title: "systemd.io：Running Services After the Network Is Up"
    url: "https://systemd.io/NETWORK_ONLINE/"
---

# サービスとログの管理

## このページでできるようになること

- サーバーのプログラムを、systemdの「サービス」として動かす理由を説明できる
- ユニットファイルを書き、起動・自動起動・止まったときの起動し直しを設定できる
- `systemctl`と`journalctl`の表示から、サービスに何が起きたかを読み取れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `02-os/03-systemd/app.py` | 最初からある（予約APIの、練習用の小さなサーバー） |
| `02-os/03-systemd/draft.service` | 最初からある（山田さんが書いたユニットファイル。問題がある） |
| `02-os/03-systemd/api.env.example` | 最初からある（設定ファイルの見本） |
| `02-os/03-systemd/journal.txt` | 最初からある（本物のsystemdで記録したログ） |
| `02-os/03-systemd/show_journal.py` | 最初からある（ログをまとめて表示する） |
| `02-os/03-systemd/komorebi-api.service`、`journal_report.py` | 自分で作る（`I01-OS-003-H1`） |

## 案件の場面

!!! case "Issue #26　「サーバーを再起動したら、予約APIが止まった」"

    **森店長より：**
    昨日の夜、サーバーの会社のメンテナンスで、サーバーが再起動されたそうです。今朝から、予約の画面が「接続できません」になっています。

    **山田さん：** 前は、サーバーにログインして`nohup python3 app.py &`で動かしていました……。

    **北村さん：** それだと、サーバーが再起動したら、もう誰も動かしてくれないんだ。エラーで落ちたときも、そのまま止まる。Linuxでは、systemdにサービスとして登録しておけば、起動のたびに動かしてくれて、落ちたら起動し直してくれる。ログもまとめて取っておいてくれるよ。

!!! info "初級の復習"

    プロセス・環境変数・ログは、初級の「[プロセス・環境変数・ログ](https://takarakagei.github.io/ultimate-it-hands-on/beginner/02-os/04-process/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    systemdは、お店の**店長代理**です。開店のとき（サーバーの起動）に、決められた順番で、コーヒーマシンや照明（サービス）を入れていきます。途中でマシンが止まったら、もう一度入れ直します。何時に何が起きたかは、**業務日誌**（ジャーナル）に書いておきます。

    ユニットファイルは、店長代理に渡す**指示書**です。「何を動かすか」「誰の名前で動かすか」「止まったらどうするか」「開店のときに入れるか」を書きます。

    **例えが合わないところ：** 人の店長代理なら、何度入れ直してもマシンが動かないとき、自分で判断して手を止めます。systemdは、指示書に「何回までにする」と書いておかないと、条件によっては、ずっと入れ直し続けます（このレッスンで実際に起きます）。

```mermaid
flowchart LR
  BOOT["サーバーの起動"] --> SD["systemd<br>（いちばん最初のプロセス）"]
  SD --> NET["ネットワークの準備<br>network-online.target"]
  NET --> API["komorebi-api.service<br>User=app で app.py を動かす"]
  API -->|"異常で止まった"| SD
  API -->|"出力"| J["ジャーナル<br>journalctl で読む"]
```

## 仕組みを知ろう

### `nohup … &`とサービスの違い

| | `nohup python3 app.py &` | systemdのサービス |
|---|---|---|
| サーバーの再起動のあと | 動かない | 自動で動く（`enable`したとき） |
| 異常で止まったとき | 止まったまま | 起動し直す（`Restart=`） |
| 誰の権限で動くか | ログインした人 | 指定したユーザー（`User=`） |
| ログ | `nohup.out`に、たまり続ける | ジャーナルに、時刻つきで残る |
| 状態の確認 | `ps`で探す | `systemctl status`で見られる |

### ユニットファイル

ユニットファイルは、`[セクション]`の見出しの下に、`キー=値`を1行に1つずつ書くファイルです。

```ini title="一般形"
[セクションの名前]
キー=値
キー=値
```

予約APIのユニットファイルは、次のようになります。

```ini
[Unit]
Description=こもれび珈琲 予約API
After=network-online.target
Wants=network-online.target

[Service]
User=app
WorkingDirectory=/opt/komorebi
EnvironmentFile=/etc/komorebi/api.env
ExecStart=/usr/bin/python3 /opt/komorebi/app.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

| セクション | キー | 意味 |
|---|---|---|
| `[Unit]` | `After=`・`Wants=` | ネットワークの準備ができてから動かす |
| `[Service]` | `User=` | このユーザーの権限で動かす（rootにしない） |
| | `WorkingDirectory=` | 動かすときの「今いるフォルダ」。書かないと`/`になる |
| | `EnvironmentFile=` | 環境変数を、別のファイルから読む（秘密の値はこちらに） |
| | `ExecStart=` | 動かすコマンド |
| | `Restart=on-failure` | 異常で止まったら、起動し直す |
| `[Install]` | `WantedBy=multi-user.target` | ふつうの起動のときに動かす（`enable`で使う） |

### よく使うコマンド

| コマンド | すること |
|---|---|
| `sudo systemctl daemon-reload` | ユニットファイルを書き換えたあと、読み直させる |
| `sudo systemctl start／stop／restart 名前` | 今すぐ動かす・止める・動かし直す |
| `sudo systemctl enable --now 名前` | 起動のときに動くようにして、今すぐ動かす |
| `systemctl status 名前` | 状態と、最後の数行のログを見る |
| `journalctl -u 名前` | そのサービスのログを見る（`-f`で流れてくるのを見続ける、`-b`で今回の起動の分だけ） |
| `systemd-analyze verify ファイル` | ユニットファイルの書き間違いを調べる |

### 本物のsystemdで試した

DockerでDebian 13（systemd 257）を動かして、試しました。まず、山田さんの`draft.service`です。

```ini
[Unit]
Description=komorebi api

[Service]
ExecStart=python3 app.py
```

```text
$ sudo systemctl enable komorebi-draft
The unit files have no installation config (WantedBy=, RequiredBy=, UpheldBy=,
Also=, or Alias= settings in the [Install] section, and DefaultInstance= for
template units). This means they are not meant to be enabled or disabled using systemctl.
（後ろは省略）

$ systemctl status komorebi-draft
× komorebi-draft.service - komorebi api
     Loaded: loaded (/etc/systemd/system/komorebi-draft.service; static)
     Active: failed (Result: exit-code) since Tue 2026-12-22 06:51:08 UTC; 2s ago
（途中は省略）
Dec 22 06:51:08 9992caa031ac python3[127]: python3: can't open file '//app.py': [Errno 2] No such file or directory
```

`[Install]`がないので`enable`できず（`static`）、サーバーを再起動しても動きません。`WorkingDirectory=`がないので、`/`で`app.py`を探して失敗しました。`python3`は絶対パスでなくても、systemdが決まった場所（`/usr/bin`など）から探してくれますが、`app.py`は探してくれません。

直したユニットファイルを`enable --now`すると、こうなりました。

```text
$ sudo systemctl enable --now komorebi-api
Created symlink '/etc/systemd/system/multi-user.target.wants/komorebi-api.service' → '/etc/systemd/system/komorebi-api.service'.

$ systemctl status komorebi-api
● komorebi-api.service - こもれび珈琲 予約API
     Loaded: loaded (/etc/systemd/system/komorebi-api.service; enabled; preset: enabled)
     Active: active (running) since Tue 2026-12-22 06:51:17 UTC; 2s ago
（後ろは省略）
```

`enable`は、`multi-user.target`の「起動のときに動かすもの」の一覧に、リンクを作ることでした。わざと落とす`/crash`にアクセスすると、2秒後に起動し直しました。

```text
06:51:20 python3[206]: ERROR 予期しないエラーで止まります（練習用）
06:51:20 systemd[1]: komorebi-api.service: Main process exited, code=exited, status=1/FAILURE
06:51:22 systemd[1]: komorebi-api.service: Scheduled restart job, restart counter is at 1.
06:51:22 systemd[1]: Started komorebi-api.service - こもれび珈琲 予約API.
```

コンテナを再起動（サーバーの再起動のかわり）しても、予約APIは自分で動き出しました。

### 起動し直しが止まらない

設定ファイルから`APP_SECRET`を消すと、アプリは起動してすぐ止まります。`Restart=on-failure`なので、systemdは2秒ごとに起動し直し続け、数えたら12回目まで続きました。

systemdには、「決めた時間の中で、何回までしか起動しない」という決まり（`StartLimitIntervalSec=`と`StartLimitBurst=`）があります。決めていないときの値は、ふつう「10秒で5回」です。今回は2秒ずつ待ってから起動していたので、10秒の中に5回入らず、止まりませんでした。`[Unit]`に「60秒で3回」と書いて試すと、3回で止まりました。

```text
06:52:11 systemd[1]: komorebi-api.service: Start request repeated too quickly.
06:52:11 systemd[1]: komorebi-api.service: Failed with result 'exit-code'.
06:52:11 systemd[1]: Failed to start komorebi-api.service - こもれび珈琲 予約API.
```

設定が壊れているときに、何度起動し直しても直りません。止めて、人が気づけるようにするほうがよいのです。

!!! info "現場では"

    - アプリは、標準出力・標準エラーにログを書けば、systemdがジャーナルに集めてくれます。ファイルに書く仕組みを作らなくて済みます
    - 試したところ、アプリが`ERROR`と書いても、`journalctl -p err`（エラーの重さだけを出す）には出てきませんでした。標準出力の行は、ふつうの重さ（info）として記録されるからです。アプリのエラーは、`journalctl -u 名前 | grep ERROR`のように探すか、12章のようにJSONのログにします
    - 秘密の値は、ユニットファイル（誰でも読めることが多い）ではなく、`EnvironmentFile=`のファイルに書き、`root:app 640`のように権限を絞ります（02章02）

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>systemd | 多くのLinuxで、起動とサービスを管理するしくみ |
| <span class="term-star">★</span>ユニットファイル（Unit file） | サービスの動かし方を書いた、systemdへの指示書 |
| <span class="term-star">★</span>ジャーナル（Journal） | systemdが集めたログ。`journalctl`で読む |
| ☆`systemctl enable` | 起動のときに、サービスが動くようにする |
| ☆`Restart=` | サービスが止まったとき、起動し直すかを決める |
| ☆`StartLimitBurst=` | 決めた時間の中で、起動してよい回数 |

!!! question "考えてみよう　`I01-OS-003-Q1`"

    北村さんは、`Restart=always`ではなく`Restart=on-failure`を選びました。

    - 2つは、何が違いますか。`systemctl stop`で止めたときは、どうなりますか。
    - 予約APIが、メモリの使いすぎで落ちるようになりました。`Restart=on-failure`があれば、安心と言えますか。

## 自分で書いてみよう　`I01-OS-003-H1`

ユニットファイルと、ジャーナルを読む道具を作ります。

```mermaid
flowchart TD
  U["komorebi-api.service<br>指示書を書く"] --> V["systemd-analyze verify<br>（Linuxで）"]
  J["journal.txt<br>本物のログ"] --> P["journal_report.py<br>parse_line・summarize"]
  P --> S["show_journal.py<br>何回落ちて、何回起動し直したか"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`journal_report.py`に、systemdのログ（journal）を読んで、サービスの様子をまとめる関数を書きます。

- `parse_line(line)`：`Mar 01 10:00:00 cafe systemd[1]: Started api.`のような1行を、時刻・ホスト・出した人・番号・本文に分ける。形が違う行は`None`
- `summarize(lines)`：起動の回数、異常終了の回数と理由、再起動の回数、最後の状態などをまとめる

ログの行を分けたり、`status=1/FAILURE`のような部分を取り出したりするのに、**正規表現**を使います。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 正規表現で、形の合う行を分ける | `parse_line`で、1行を部分ごとに取り出す |
| 2 | 名前つきのグループ | `parse_line`で、取り出した部分を`{"time", "host", …}`の辞書にする |
| 3 | `search`で、途中から探す | `summarize`で、本文の途中の`status=…`や`restart counter is at N`を取り出す |
| 4 | 型ヒントで「`None`かもしれない」を表す | `parse_line`の戻り値の型ヒント |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 正規表現で、形の合う行を分ける

**目的：** `parse_line`は、ログの1行が決まった形（時刻・ホスト・出した人・本文）になっているかを調べ、合えば部分ごとに取り出します。`split`だけでは、本文の中の空白と区切りの空白を見分けられません。そこで「こういう形の文字」を表す正規表現を使います。

「こういう形の文字」を表す書き方です。使い方の一般形は、次のとおりです。

```python title="一般形"
パターン = re.compile(r"正規表現")   # 何度も使えるように準備する
結果 = パターン.match(文字列)         # 先頭から合うかを調べる（合わなければ None）
結果 = パターン.search(文字列)        # 途中も含めて探す（見つからなければ None）
結果.group(番号)                      # 番号のグループ（かっこの中）を取り出す
結果.groupdict()                      # 名前つきのグループを、辞書にする
```

`re.compile(パターン)`で、何度も使えるように準備します。`\S+`は「空白でない文字が1つ以上」、`\d+`は「数字が1つ以上」、`.*`は「何でも0文字以上」、`^`と`$`は行の始まりと終わりです。文字列の前の`r`は、`\`をそのまま書くための印です。

```pycon
>>> import re
>>> P = re.compile(r"^(\S+) (\d+)$")
>>> m = P.match("cafe 42")
>>> m
<re.Match object; span=(0, 7), match='cafe 42'>
>>> m.group(1)
'cafe'
>>> m.group(2)
'42'
>>> print(P.match("cafe abc"))
None
```

| 行 | すること |
|---|---|
| `P = re.compile(r"^(\S+) (\d+)$")` | 「空白でない文字の並び、空白1つ、数字の並び」で1行全部、という形を準備する |
| `m = P.match("cafe 42")` | 形が合うので、結果が返る |
| `m.group(1)`・`m.group(2)` | 1つめ・2つめのかっこの中身 |
| `P.match("cafe abc")` | `abc`は数字でないので、合わずに`None` |

`パターン.match(文字列)`は、形が合えば結果（合った場所や中身を持つ値）を、合わなければ`None`を返します。`(...)`で囲んだところを**グループ**と呼び、`結果.group(番号)`で取り出せます。

#### 2. 名前つきのグループ

**目的：** `parse_line`は、取り出した部分を`{"time": …, "host": …, "source": …}`の辞書にして返します。グループに名前を付けると、番号ではなく名前で取り出せて、そのまま辞書にもできます。

`(?P<名前>...)`と書くと、グループに名前を付けられます。`groupdict()`で、名前 → 中身の辞書になります。`m["名前"]`でも取り出せます。

```pycon
>>> P = re.compile(r"^(?P<who>\S+)(?:\[(?P<pid>\d+)\])?: (?P<msg>.*)$")
>>> P.match("systemd[1]: Started api.").groupdict()
{'who': 'systemd[1]', 'pid': None, 'msg': 'Started api.'}
>>> P.match("python3: ERROR db").groupdict()
{'who': 'python3', 'pid': None, 'msg': 'ERROR db'}
>>> m = P.match("systemd[1]: Started api.")
>>> m["msg"]
'Started api.'
```

`(?:...)`は、名前を付けないでまとめるだけのかっこです。後ろの`?`は「なくてもよい」という意味なので、`[1]`がない行も合います。`\[`は、`[`という文字そのものです。

ところが、1つめの結果は`who`が`systemd[1]`になり、`pid`が`None`です。`\S+`は「空白でない文字」をできるだけ長く取るので、`[1]`まで食べてしまいました。`[^\[\s:]+`（`[`・空白・`:`のどれでもない文字が1つ以上）に変えると、`[`の手前で止まります。`[^...]`は「この中のどれでもない文字」という意味です。

```pycon
>>> P = re.compile(r"^(?P<who>[^\[\s:]+)(?:\[(?P<pid>\d+)\])?: (?P<msg>.*)$")
>>> P.match("systemd[1]: Started api.").groupdict()
{'who': 'systemd', 'pid': '1', 'msg': 'Started api.'}
>>> P.match("python3: ERROR db").groupdict()
{'who': 'python3', 'pid': None, 'msg': 'ERROR db'}
```

このように、正規表現は、本物の行で試して、思ったとおりに分かれるかを確かめながら作ります。

`parse_line`の正規表現も、このように本物のログの行で試しながら作ります。

#### 3. `search`で、途中から探す

**目的：** `summarize`は、`Main process exited, code=exited, status=1/FAILURE`の`status=`の後ろを数えます。`status=`は本文の途中にあるので、先頭から合うかを見る`match`ではなく、途中も探す`search`を使います。

`match`は先頭から合うかを見ますが、`search`は文字の途中でも探します。

```pycon
>>> EXITED = re.compile(r"status=(?P<status>\S+)$")
>>> print(EXITED.match("Main process exited, code=exited, status=1/FAILURE"))
None
>>> EXITED.search("Main process exited, code=exited, status=1/FAILURE")["status"]
'1/FAILURE'
```

`match`は先頭が`status=`でないので`None`、`search`は途中の`status=1/FAILURE`を見つけました。

#### 4. 型ヒントの`| None`

**目的：** `parse_line`は、形が合えば辞書を、合わなければ`None`を返します。「どちらかを返す」ことを、型ヒントでどう書くかを確かめます。

設計の`parse_line`は、辞書か`None`を返します。型ヒントでは、`-> dict | None`と`|`でつないで「どちらか」を表します。

```pycon
>>> def first_word(line: str) -> str | None:
...     if not line:
...         return None
...     return line.split()[0]
...
>>> first_word("Started api")
'Started'
>>> print(first_word(""))
None
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `02-os/03-systemd/komorebi-api.service`と`journal_report.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
cp 02-os/03-systemd/draft.service 02-os/03-systemd/komorebi-api.service
touch 02-os/03-systemd/journal_report.py
```

<!-- design:02-os/03-systemd/komorebi-api.service -->
**`02-os/03-systemd/komorebi-api.service`の設計**

`draft.service`を、次の条件を満たすように書き直します。

| セクション | 書くこと |
|---|---|
| `[Unit]` | `Description=`（何のサービスか）、`After=`と`Wants=`に`network-online.target`、`StartLimitIntervalSec=`と`StartLimitBurst=`（10回以下） |
| `[Service]` | `User=app`、`WorkingDirectory=/opt/komorebi`、`EnvironmentFile=/etc/komorebi/api.env`、`ExecStart=/usr/bin/python3 /opt/komorebi/app.py`、`Restart=on-failure`、`RestartSec=` |
| `[Install]` | `WantedBy=multi-user.target` |

秘密の値（`APP_SECRET`）を、`Environment=`でユニットファイルに書いてはいけません。
<!-- /design -->

<!-- design:02-os/03-systemd/journal_report.py -->
**`02-os/03-systemd/journal_report.py`の設計**

`journal.txt`は、`journalctl -u komorebi-api -o short-iso`の出力です。1行は「時刻 ホスト名 出したもの[プロセス番号]: メッセージ」の形です。

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import re`を書きます。
2. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `parse_line(line)` | `{"time", "host", "source", "pid"（数。なければ None）, "message"}`を返す。形が違う行（空の行、`-- Boot … --`など）は`None` |
    | `summarize(lines)` | 次の表の辞書を返す |

    | キー | 数え方 |
    |---|---|
    | `starts` | `systemd`の、`Started`と空白で始まる行の数 |
    | `failures` | `systemd`の`Main process exited, code=…, status=…`の行の数 |
    | `exit_codes` | 上の行の`status=`の後ろ（`1/FAILURE`など）ごとの数 |
    | `max_restart_counter` | `restart counter is at N.`の`N`のいちばん大きい数 |
    | `gave_up` | `Start request repeated too quickly.`があれば`True` |
    | `last_state` | 最後に起きたことで決める。起動で`"running"`、異常終了かあきらめで`"failed"`、`Stopped`と空白で始まる行で`"stopped"`、何もなければ`"unknown"` |
    | `app_errors` | `systemd`以外が出した、`ERROR`と空白で始まる行の、その後ろの文ごとの数（多い順） |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="02-os/03-systemd/journal_report.py（ファイル全体の形）"
"""journalctl -o short-iso の出力を読んで、サービスの様子をまとめる。"""

import re

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def parse_line(line: str) -> dict | None:
    """1行を {time, host, source, pid, message} にする。形が違う行は None。"""
    ...  # 自分で書く


def summarize(lines: list[str]) -> dict:
    """起動・異常終了・自動の起動し直し・アプリのエラーを数える。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 1行は、正規表現`^(\S+) (\S+) ([^\[\s:]+)(?:\[(\d+)\])?: (.*)$`で分けられる（名前つきのグループにすると読みやすい）
- `status=`の後ろや`restart counter is at`の数も、正規表現で取り出す
- 多い順の辞書は、`dict(sorted(d.items(), key=lambda kv: -kv[1]))`
<!-- /design -->

```bash
cd 02-os/03-systemd
python show_journal.py journal.txt
```

```text
起動した回数　　：19
異常で止まった回数：17（終了コード：{'1/FAILURE': 17}）
自動で起動し直した回数の最大：12
起動し直しをあきらめた：はい
最後の状態　　　：failed
アプリのエラー：
   16 APP_SECRET がありません。EnvironmentFile を確かめてください
    1 予期しないエラーで止まります（練習用）
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-OS-003-H1
```

```text
✅ 1 ユニットの形
✅ 2 どこで誰が動かすか
✅ 3 設定と秘密の値
✅ 4 止まったら起動し直す
✅ 5 ログを読む

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! tip "Linuxで試すには"

    systemdが動いているLinux（WSL2でsystemdを有効にしたものを含む）なら、本物でも試せます。必要な準備は3つです。`app.py`を`/opt/komorebi`に置く、ユーザー`app`と`/etc/komorebi/api.env`を作る、ユニットファイルを`/etc/systemd/system/`に置く、です。macOSにはsystemdがないので、08章でDockerを学んだあとに試すのがおすすめです（Docker Desktop・colimaでは、systemdを動かすのに追加の設定が要ります）。

!!! question "考えてみよう　`I01-OS-003-Q2`"

    `journal.txt`を読んでください。

    - 06:51:36から、何が起きていましたか。原因は何で、どう直しますか。
    - `StartLimitBurst=`を決めていない間、起動し直しが続いていました。それで困ることを2つ挙げてください。また、あきらめて止まったとき、人が気づくにはどうしますか。

## Claudeと答え合わせしよう

```text
I01-OS-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - サーバーのプログラムは、`nohup`ではなく、systemdのサービスとして動かす
    - ユニットファイルには、絶対パス・専用のユーザー・作業フォルダ・設定ファイル・起動し直しの決まり・`[Install]`を書く
    - `enable`しないと、再起動のあとで動かない
    - 起動し直しには回数の上限を決める。状態は`systemctl status`、何が起きたかは`journalctl -u`で読む

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ユニットファイルを直したのに、前の設定のまま | `sudo systemctl daemon-reload`をしたか |
| 再起動のあとで動かない（`static`や`disabled`） | `[Install]`があるか。`enable`したか |
| `can't open file '//app.py'` | `WorkingDirectory=`か、ファイルの絶対パスを書いたか |
| `Permission denied`で起動しない | `User=`のユーザーが、ファイルや設定ファイルを読めるか（02章02） |
| ずっと起動と停止を繰り返す | `StartLimitIntervalSec=`と`StartLimitBurst=`を決めたか。原因（設定・依存するもの）を直したか |

!!! next "次のレベル"

    上級では、決まった時刻に動かすタイマー（`.timer`）、リソース（メモリ・CPU）の上限、サービスの守りを固める設定（`ProtectSystem=`など）、ログの保存期間の決め方を学びます。
