---
id: I01-NET-003
title: TCPの接続と切断
level: 中級
area: ネットワーク
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  tcpdump: "4.99（Debian 13 で確認）"
sources:
  - title: "RFC 9293：Transmission Control Protocol (TCP)"
    url: "https://www.rfc-editor.org/rfc/rfc9293"
  - title: "tcpdump(1) man page"
    url: "https://www.tcpdump.org/manpages/tcpdump.1.html"
  - title: "Python documentation：socket"
    url: "https://docs.python.org/3/library/socket.html"
  - title: "AWS：Application Load Balancers（idle_timeout）"
    url: "https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html"
---

# TCPの接続と切断

## このページでできるようになること

- 3ウェイハンドシェイク・FIN・RSTを、パケットの記録から読み取れる
- 「つながらない」を、断られた（refused）・返事がない（timeout）・途中で切られた（reset）に分けて調べられる
- 何も流れない接続が、途中の機械に切られる仕組みと、その対策を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/03-tcp/captures/` | 最初からある（tcpdumpで記録したパケット。4つの場面） |
| `03-net/03-tcp/show_captures.py` | 最初からある（記録を接続ごとにまとめる） |
| `03-net/03-tcp/server.py`、`idle_lb.py`、`client_idle.py` | 最初からある（「切れる」を手元で起こす） |
| `03-net/03-tcp/tcp_tools.py` | 自分で作る（`I01-NET-003-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    03章の最初に描いた自分の構成図（`03-net/01-subnet/architecture.drawio`）を開いて、横に置こう。

    - 今回調べるのは、注文を送るときのTCPの接続です。図の矢印1本の中で起きていることを見ます
    - 図に、接続を切っていそうな途中の機械を書きこんで考えよう

## 案件の場面

!!! case "Issue #36　「ときどき、注文の送信でエラーになる」"

    **森店長より：**
    お昼の混んでいる時間は大丈夫なのに、お客さまが少ない時間に、ときどき注文の送信でエラーになるそうです。もう一度押すと、送れます。

    **北村さん：** アプリのログには`ConnectionResetError`が出ている。「接続を相手に切られた」というエラーだ。混んでいない時間だけ、というのがヒントだね。TCPの接続が、いつ・どちらから・どうやって切られたのかを、パケットを記録して調べよう。

!!! info "初級の復習"

    TCPとUDP、ポート番号は、初級の「[TCP・UDPとポート](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/03-tcp-port/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    TCPの接続は、**電話**です。

    - かける側が「もしもし（SYN）」、受ける側が「はい、聞こえます。そちらは？（SYN＋ACK）」、かける側が「聞こえます（ACK）」。この3回のやりとり（**3ウェイハンドシェイク**）で、話し始めます
    - 話が終わったら、それぞれが「では、失礼します（FIN）」と言って切ります
    - 番号が使われていなければ「この番号は使われておりません（RST）」とすぐ言われます。相手が出なければ、呼び出し音が鳴り続けるだけです（timeout）
    - 長く黙っていると、途中の**交換手**（ロードバランサーやNAT）が「もう使っていない」と思って、回線を切ってしまうことがあります

    **例えが合わないところ：** 電話なら、切られたらすぐ「ツー、ツー」と分かります。TCPでは、切られたことに、次に話そうとするまで気づかないことがあります。

```mermaid
sequenceDiagram
  participant C as クライアント
  participant S as サーバー
  C->>S: SYN（つないでいい？）
  S->>C: SYN＋ACK（いいよ。そっちは？）
  C->>S: ACK（OK）
  C->>S: データ（GET /menu）
  S->>C: データ（OK）
  C->>S: FIN（終わります）
  S->>C: FIN＋ACK（こちらも終わります）
  C->>S: ACK
```

## 仕組みを知ろう

### tcpdumpの読み方

DockerのLinuxで、小さなサーバーにつなぎ、`tcpdump -i lo -nn -ttttt`で記録しました（`captures/normal.txt`）。

```text
 00:00:00.000000 IP 127.0.0.1.33718 > 127.0.0.1.8080: Flags [S], seq 2445042700, win 65495, ...
 00:00:00.000013 IP 127.0.0.1.8080 > 127.0.0.1.33718: Flags [S.], seq 4229462516, ack 2445042701, ...
 00:00:00.000021 IP 127.0.0.1.33718 > 127.0.0.1.8080: Flags [.], ack 1, ...
 00:00:00.000061 IP 127.0.0.1.33718 > 127.0.0.1.8080: Flags [P.], seq 1:11, ack 1, ..., length 10: HTTP: GET /menu
（途中は省略）
 00:00:00.000170 IP 127.0.0.1.33718 > 127.0.0.1.8080: Flags [F.], seq 11, ack 4, ...
 00:00:00.000195 IP 127.0.0.1.8080 > 127.0.0.1.33718: Flags [F.], seq 4, ack 12, ...
 00:00:00.000209 IP 127.0.0.1.33718 > 127.0.0.1.8080: Flags [.], ack 5, ...
```

| 部分 | 意味 |
|---|---|
| `00:00:00.000061` | 最初のパケットからの時間（`-ttttt`） |
| `127.0.0.1.33718 > 127.0.0.1.8080` | 送った側（IPアドレス.ポート）と、受ける側 |
| `Flags [S]` | `S`=SYN、`F`=FIN、`R`=RST、`P`=PSH、`.`=ACK（tcpdumpの説明書のとおり） |
| `length 10` | データの長さ（バイト） |

クライアントのポート`33718`は、OSが空いている番号を選んだものです（一時的なポート）。

### 「つながらない」の3つの形

```mermaid
flowchart TD
  T["つながらない"] --> R{"SYN に何が返った？"}
  R -->|"すぐ RST"| RF["refused<br>そのポートで誰も待っていない"]
  R -->|"何も返らない<br>SYN を送り直す"| TO["timeout<br>途中で止められている・相手が止まっている"]
  R -->|"つながった後に RST"| RS["reset<br>相手か途中の機械が切った"]
```

待ち受けていないポートにつなぐと、すぐにRSTが返りました（`captures/refused.txt`）。

```text
 00:00:00.000000 IP 127.0.0.1.48386 > 127.0.0.1.8081: Flags [S], ...
 00:00:00.000009 IP 127.0.0.1.8081 > 127.0.0.1.48386: Flags [R.], seq 0, ack 2221458776, win 0, length 0
```

ファイアウォールで黙って捨てるようにしたポートでは、何も返らず、同じSYNを何度も送り直し、10秒で`TimeoutError`になりました（`captures/timeout.txt`）。

```text
 00:00:00.000000 IP 127.0.0.1.39604 > 127.0.0.1.8082: Flags [S], seq 3950254798, ...
 00:00:01.016259 IP 127.0.0.1.39604 > 127.0.0.1.8082: Flags [S], seq 3950254798, ...
 00:00:02.033195 IP 127.0.0.1.39604 > 127.0.0.1.8082: Flags [S], seq 3950254798, ...
（後ろは省略）
```

### 何も流れない接続は、切られる

ロードバランサーやNATは、たくさんの接続を覚えておくために、**しばらく何も流れない接続を忘れて**しまいます（アイドルタイムアウト）。たとえばAWSのApplication Load Balancerは、決めていなければ60秒です。

`idle_lb.py`は、3秒なにも流れない接続を、RSTで切るロードバランサーのつもりのプログラムです。注文を1回送って5秒待ち、もう1回送ると、こうなりました（`captures/idle_reset.txt`の一部）。

```text
 00:00:00.002062 IP 127.0.0.1.9000 > 127.0.0.1.35470: Flags [P.], seq 1:4, ... length 3
 00:00:00.002067 IP 127.0.0.1.35470 > 127.0.0.1.9000: Flags [.], ack 4, ...
 00:00:03.015431 IP 127.0.0.1.9000 > 127.0.0.1.35470: Flags [R.], seq 4, ack 14, ...
```

1回目の答えのあと、3秒黙っていたところで、ロードバランサー（`9000`）からRSTが来ています。アプリは、それを知らないまま、5秒後に2回目を送ろうとして、エラーになりました。

```text
2回目： ConnectionResetError [Errno 104] Connection reset by peer
```

同じことを手元のmacOSで試すと、エラーは`BrokenPipeError [Errno 32] Broken pipe`でした。OSによって、出てくるエラーの名前は違います。

!!! info "現場では"

    - 「混んでいない時間だけエラー」は、アイドルタイムアウトを疑う手がかりです。混んでいる時間は、接続にいつも何かが流れているので、切られません
    - 対策は、使い回す接続（コネクションプール）を、途中の機械のタイムアウトより**先に**、自分から閉じる・確かめることです。TCPのキープアライブ（無言のとき、ときどき小さなパケットを送る）を使うこともあります
    - 切られたときに1回だけやり直す（リトライ）のも有効です。ただし、注文のように「2回届くと困る」ものは、同じ注文を2回処理しない工夫（注文番号で、同じ注文かを確かめるなど）と組み合わせます

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>3ウェイハンドシェイク（3-way handshake） | SYN・SYN＋ACK・ACKの3回のやりとりで、接続を始めること |
| <span class="term-star">★</span>RST（Reset） | 接続を、すぐに打ち切る印。断るときや、強制的に切るときに使う |
| <span class="term-star">★</span>アイドルタイムアウト（Idle timeout） | 何も流れない接続を、一定の時間で切る決まり |
| ☆FIN | 「もう送るものはない」と伝え、接続を閉じ始める印 |
| ☆tcpdump | パケットを記録して表示するコマンド |
| ☆一時的なポート（Ephemeral port） | クライアント側で、OSが空いている番号を選んで使うポート |

!!! question "考えてみよう　`I01-NET-003-Q1`"

    北村さんが、本番のサーバーで、次のような記録を取りました。

    ```text
    00:00:00.000 IP 10.0.1.25.51234 > 10.0.2.40.5432: Flags [S], ...
    00:00:01.010 IP 10.0.1.25.51234 > 10.0.2.40.5432: Flags [S], ...
    00:00:03.050 IP 10.0.1.25.51234 > 10.0.2.40.5432: Flags [S], ...
    ```

    - アプリ（`10.0.1.25`）から、データベース（`10.0.2.40`の5432番）への接続で、何が起きていますか。
    - 原因として考えられるものを、2つ以上挙げてください。`refused`のときと、調べる場所はどう違いますか。

## 自分で書いてみよう　`I01-NET-003-H1`

tcpdumpの記録を読み、接続ごとに「何が起きたか」をまとめる道具を作ります。

```mermaid
flowchart LR
  L["tcpdump の1行"] --> P["parse_line<br>時刻・送った側・受ける側・印・長さ"]
  P --> C["connections<br>接続ごとに分ける"]
  C --> D["describe<br>ハンドシェイク・結果・閉じた側・無言の長さ"]
  X["probe<br>つながるか試す"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`tcp_tools.py`に、tcpdumpで取ったパケットの記録を読んで、TCPの接続の様子をまとめる関数を書きます。

- `parse_line`：1行から、時刻・送った側・受ける側・フラグ・長さを取り出す
- `connections`：パケットを、接続（2つの端の組）ごとに分ける
- `describe`：1つの接続について、ハンドシェイクできたか・どう終わったか・何バイト送ったかをまとめる
- `probe`：実際にTCPでつないで、`open`・`refused`・`timeout`のどれかを返す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 正規表現の`[\d.]+`と`.*?` | `parse_line`で、`127.0.0.1.33718`をアドレスとポートに分け、`[S.]`からフラグを取り出す |
| 2 | `frozenset` | `connections`で、行きと帰りのパケットを同じ接続にまとめる |
| 3 | つながるか試す・小数を丸める | `probe`でつないでみる。`describe`の`longest_idle`を小数3けたに丸める |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 正規表現の`[\d.]+`と`.*?`

**目的：** tcpdumpの行では、`127.0.0.1.33718`のように、アドレスとポートが`.`でつながっています。`parse_line`は、最後の`.`で分けて取り出します。フラグは`Flags [S.]`の`[`と`]`の間なので、いちばん近い`]`までを取り出します。

02章03で、正規表現を試しました。`[\d.]+`は「数字か`.`が1つ以上」です。`.*`はできるだけ長く取りますが、`.*?`は**できるだけ短く**取ります。`\s*`は「空白が0個以上」です。`結果.groups()`は、すべてのグループを、タプルにして返します。

```pycon
>>> import re
>>> re.match(r"([\d.]+)\.(\d+)", "127.0.0.1.33718").groups()
('127.0.0.1', '33718')
>>> re.search(r"\[(.*)\]", "[S] x [.]").group(1)
'S] x [.'
>>> re.search(r"\[(.*?)\]", "[S] x [.]").group(1)
'S'
```

`[\d.]+`は、できるだけ長く取ろうとします。でも、そのあとに`\.(\d+)`も合わせる必要があるので、最後の`.`の手前で止まります。`groups()`は、全部のグループをタプルで返します。

| 行 | すること |
|---|---|
| `re.match(r"([\d.]+)\.(\d+)", "127.0.0.1.33718").groups()` | アドレスとポートに分ける（`parse_line`の`src`・`dst`） |
| `re.search(r"\[(.*)\]", "[S] x [.]")` | `.*`は最後の`]`まで取ってしまう |
| `re.search(r"\[(.*?)\]", "[S] x [.]")` | `.*?`は最初の`]`で止まる。フラグの`S`だけが取れる（`parse_line`の`flags`） |

#### 2. `frozenset`

**目的：** 同じ接続でも、行きのパケットは「A → B」、帰りは「B → A」です。`connections`は、2つの端を「順番を気にしない組」にして、同じ接続のパケットを1つのリストにまとめます。

`frozenset(…)`は、中身を変えられない集合です。集合なので順番を気にせず、同じ中身なら等しくなります。変えられないので、辞書のキーにも使えます。

```pycon
>>> a = frozenset(("127.0.0.1:33718", "127.0.0.1:8080"))
>>> b = frozenset(("127.0.0.1:8080", "127.0.0.1:33718"))
>>> a == b
True
>>> groups = {}
>>> groups.setdefault(a, []).append("SYN")
>>> groups.setdefault(b, []).append("SYN-ACK")
>>> len(groups)
1
```

行きのパケットと帰りのパケットが、同じキーの同じリストに入りました。

| 行 | すること |
|---|---|
| `a`・`b` | 行きと帰りで、2つの端の順番が逆 |
| `a == b` | 集合なので、順番が逆でも等しい |
| `groups.setdefault(a, []).append("SYN")` | `a`をキーにして、パケットを足す |
| `len(groups)` | `b`も同じキーなので、組は1つだけ（`connections`の1つの接続） |

`setdefault(キー, [])`は、キーがなければ空のリストを入れてから、そのリストを返します（初級14章03）。

#### 3. つながるか試す・小数を丸める

**目的：** `probe`は、実際にTCPでつないでみて、つながったか・断られたか・時間切れかを返します。断られたときに出るエラーを確かめます。

`socket.create_connection((ホスト, ポート), timeout=秒)`は、TCPでつなぎます。だれも待っていないポートにつなぐと、`ConnectionRefusedError`が出ます。

```pycon
>>> import socket
>>> try:
...     socket.create_connection(("127.0.0.1", 9), timeout=1)
... except ConnectionRefusedError:
...     print("refused")
...
refused
>>> round(0.123456, 3)
0.123
```

`round(数, けた)`は、小数をそのけたに丸めます。

`probe`では、このほかに`TimeoutError`（時間切れ）も受け止めて`"timeout"`を返します。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `03-net/03-tcp/tcp_tools.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 03-net/03-tcp/tcp_tools.py
```

<!-- design:03-net/03-tcp/tcp_tools.py -->
**`03-net/03-tcp/tcp_tools.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import re`と`import socket`を書きます。
2. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `parse_line(line)` | `{"time"（秒の小数）, "src"（"127.0.0.1:33718"）, "dst", "flags"（"S."など）, "length"（数）}`を返す。形が違う行は`None` |
    | `connections(lines)` | パケットを、2つの端の組ごとに分けたリストのリストを返す。最初に出てきた順 |
    | `describe(packets)` | 1つの接続を、下の表の辞書にまとめる |
    | `probe(host, port, timeout=1.0)` | つながれば`"open"`、`ConnectionRefusedError`なら`"refused"`、`TimeoutError`なら`"timeout"` |

    `describe`が返すもの（最初にSYNを送った側を`client`とする）：

    | キー | 決め方 |
    |---|---|
    | `client`・`server` | 最初のパケットの送った側・受ける側 |
    | `handshake` | 最初の3つが、client`S`・server`S.`・client`.`なら`True` |
    | `result`・`closed_by` | 前から見て、最初に`R`を含むパケットがあれば、ハンドシェイク前なら`"refused"`、後なら`"reset_by_client"`か`"reset_by_server"`。先に`F`を含むパケットがあれば`"closed"`。どちらもなく、clientの`S`だけなら`"timeout"`。そのほかは`"open"`。`closed_by`は、`R`か`F`を送った側（なければ`None`） |
    | `syn_retries` | clientの`S`の数 − 1 |
    | `bytes` | `{"client": …, "server": …}`。それぞれが送った`length`の合計 |
    | `longest_idle` | となり合うパケットの時刻の差のうち、いちばん大きいもの（小数3けたに丸める） |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="03-net/03-tcp/tcp_tools.py（ファイル全体の形）"
"""TCPの接続を調べる道具：tcpdump の記録を読み、接続ごとに何が起きたかをまとめる。"""

import re
import socket

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def parse_line(line: str) -> dict | None:
    """tcpdump -nn -ttttt の1行を {time, src, dst, flags, length} にする。形が違えば None。"""
    ...  # 自分で書く


def connections(lines: list[str]) -> list[list[dict]]:
    """パケットを、接続（2つの端の組）ごとに分ける。最初に出てきた順。"""
    ...  # 自分で書く


def describe(packets: list[dict]) -> dict:
    """1つの接続で起きたことをまとめる。最初に SYN を送った側を client とする。"""
    ...  # 自分で書く


def probe(host: str, port: int, timeout: float = 1.0) -> str:
    """つながるか試す。"open"・"refused"・"timeout" のどれか。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 1行は、次の正規表現で読める。IPアドレスとポートの間も`.`なので、最後の`.`で分ける

    ```text
    ^\s*(\d+):(\d+):(\d+\.\d+) IP ([\d.]+)\.(\d+) > ([\d.]+)\.(\d+): Flags \[([^\]]*)\].*?length (\d+)
    ```

- 2つの端の組は、`frozenset((src, dst))`にすると、行きと帰りが同じ組になる
<!-- /design -->

```bash
cd 03-net/03-tcp
python show_captures.py
```

```text
== idle_reset.txt
  127.0.0.1:35470 → 127.0.0.1:9000
    ハンドシェイク：できた　結果：reset_by_server　閉じた側：server
    送ったバイト数：{'client': 13, 'server': 3}　SYNの送り直し：0回　いちばん長い無言：3.013秒
  127.0.0.1:38784 → 127.0.0.1:8080
    ハンドシェイク：できた　結果：closed　閉じた側：client
    送ったバイト数：{'client': 13, 'server': 3}　SYNの送り直し：0回　いちばん長い無言：3.013秒
== normal.txt
  127.0.0.1:33718 → 127.0.0.1:8080
    ハンドシェイク：できた　結果：closed　閉じた側：client
（後ろは省略）
```

ロードバランサーとサーバーの間の接続は、ロードバランサー（client側）がFINで、ていねいに閉じていました。お客さまのアプリとの間だけが、RSTで切られています。

手元でも「切れる」を起こせます。ターミナルを3つ開き、どれも`cd ~/ultimate-it-hands-on-intermediate/1-workspace/03-net/03-tcp`で移ってから、上から順に1つずつ動かします。

```bash
python server.py
```

```bash
python idle_lb.py
```

```bash
python client_idle.py
```

```text
1回目： b'OK\n'
2回目： BrokenPipeError [Errno 32] Broken pipe
```

（macOSで動かした結果です。Linuxでは`ConnectionResetError`になりました。終わったら、`server.py`と`idle_lb.py`は`Ctrl+C`で止めます。）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-NET-003-H1
```

```text
✅ 1 1行を読む
✅ 2 接続ごとに分ける
✅ 3 いつもの接続と断られた接続
✅ 4 黙っている相手と切られた接続
✅ 5 つながるか試す

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-NET-003-Q2`"

    予約アプリは、決済のサービスへの接続を使い回しています（コネクションプール）。途中のロードバランサーのアイドルタイムアウトは60秒です。

    - お客さまが少ない時間だけ、注文の送信が失敗する理由を、`idle_reset.txt`を使って説明してください。
    - 直し方を2つ考えてください。「失敗したら、もう一度送る」だけで直すと、何が心配ですか。

## Claudeと答え合わせしよう

```text
I01-NET-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 接続は、SYN・SYN＋ACK・ACKで始まり、FINで閉じる。RSTは、すぐに打ち切る
    - 「つながらない」は、refused（すぐRST）・timeout（返事なし）・reset（途中で切られた）に分けて調べる
    - 何も流れない接続は、途中の機械に切られる。タイムアウトより先に、自分で閉じる・確かめる
    - やり直すなら、2回処理されても困らないようにする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `parse_line`で、IPアドレスとポートがうまく分かれない | 最後の`.`で分けたか（IPアドレスの中にも`.`がある） |
| 行きと帰りが、別の接続になる | 2つの端の組を、向きを気にしない形（`frozenset`）にしたか |
| `refused`のはずが`reset_by_server`になる | ハンドシェイクができたかどうかで、分けたか |
| `server.py`が`Address already in use`で動かない | 前に動かしたものが残っていないか。ほかのプログラムが8080番を使っていないか |

## 片付け

`server.py`と`idle_lb.py`を動かしたターミナルで、`Ctrl+C`を押して止めます。

!!! next "次のレベル"

    上級では、TCPの流量の調整（ウィンドウ・輻輳制御）、TIME_WAITの意味と多すぎるときの問題、Wiresharkでの詳しい解析、HTTP/2・HTTP/3（QUIC）での接続の使い回しを学びます。
