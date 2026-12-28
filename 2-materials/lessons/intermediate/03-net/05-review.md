---
id: I01-NET-005
title: レビュー：通信の障害を調べる
level: 中級
area: ネットワーク
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  bind: "9.20（Debian 13 で確認）"
  curl: "8.14（Debian 13 で確認）"
sources:
  - title: "RFC 1034：Domain Names - Concepts and Facilities（ゾーンの転送とシリアル）"
    url: "https://www.rfc-editor.org/rfc/rfc1034"
  - title: "RFC 1996：DNS NOTIFY"
    url: "https://www.rfc-editor.org/rfc/rfc1996"
  - title: "BIND 9 Administrator Reference Manual：Configuration Reference"
    url: "https://bind9.readthedocs.io/en/stable/reference.html"
  - title: "nftables wiki：Quick reference"
    url: "https://wiki.nftables.org/wiki-nftables/index.php/Quick_reference-nftables_in_10_minutes"
  - title: "libcurl：Error Codes"
    url: "https://curl.se/libcurl/c/libcurl-errors.html"
---

# レビュー：通信の障害を調べる

## このページでできるようになること

- 「つながらない」という声から、DNS・TCP・TLS・ファイアウォールのどこで止まっているかを、順番に切り分けられる
- 本物のコマンドの記録を、証拠として読み、原因を1つずつ確かめられる
- 原因・証拠・直し方・次から防ぐことを、障害の報告にまとめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/05-review/incident.md` | 最初からある（何をしたか・お客さまの声） |
| `03-net/05-review/evidence/` | 最初からある（調べたときのコマンドと結果） |
| `03-net/05-review/config/` | 最初からある。原因を見つけたら直す（`I01-NET-005-R1`） |
| `03-net/05-review/report.md` | 自分で作る（`I01-NET-005-R1`） |

!!! mydiagram "今回作るアーキテクチャ"

    03章の最初に描いた自分の構成図（`03-net/01-subnet/architecture.drawio`）を開いて、横に置こう。

    - この確認問題では、図の道を DNS → TCP → TLS → HTTP の順にたどって、どこで止まっているかを切り分けます
    - お客さまの3つの声が、それぞれ図のどこで止まっていそうかを、先に書きこもう

## 案件の場面

!!! case "Issue #41　「引っ越しのあと、予約サイトにつながらないお客さまがいる」"

    **森店長より：**
    昨日の夜、予約サイトを新しいサーバーに引っ越したと聞きました。今日、お客さまから「開くときと開かないときがある」「安全ではありませんと出る」「ずっと読み込み中」という声が、別々に届いています。

    **北村さん：** 作業のときに何をしたかと、調べた結果を`incident.md`と`evidence/`に残してある。3つの声は、原因が1つとは限らない。1つずつ、どこで止まっているのかを切り分けて、報告にまとめてほしい。直すのは`config/`の設定だよ。

!!! info "初級の復習"

    初級の「[IPアドレスとDNS](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/02-ip-dns/)」「[TCP・UDPとポート](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/03-tcp-port/)」「[HTTPとHTTPS](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/04-http/)」と、この章の01〜04のまとめです。

## まずイメージをつかもう

!!! analogy "例えると"

    通信の障害を調べるのは、**届かない手紙**を追いかけるのと同じです。

    - **住所録**（DNS）が古ければ、前の家に届いてしまいます
    - 前の家に届いても、もう誰も住んでいなければ「あて所に尋ねあたりません」と戻ってきます（refused）
    - 新しい家でも、門が閉まっていれば、手紙は門の前に置かれたまま、返事は来ません（timeout）
    - 家に着いても、表札の名前が違えば、受け取ってもらえません（証明書の名前の違い）

    **例えが合わないところ：** 手紙は1通ずつ追えますが、DNSの答えは、たくさんのところで覚えられて（キャッシュ）、いつ新しくなるかが、場所によって違います。

```mermaid
flowchart LR
  U["お客さま"] -->|"1. 名前を引く"| D["DNS<br>ns1・ns2"]
  D -->|"IPアドレス"| U
  U -->|"2. TCPでつなぐ"| F["ファイアウォール"]
  F --> W["Webサーバー"]
  U -->|"3. TLSで証明書を確かめる"| W
  U -->|"4. HTTPでやりとり"| W
```

## 仕組みを知ろう

### 下から順番に切り分ける

「つながらない」は、どこかの段で止まっています。**名前 → 接続 → 証明書 → HTTP**の順に、1段ずつ確かめます。

| 段 | 確かめるコマンド | 止まっているときの様子 |
|---|---|---|
| 名前（DNS） | `dig @ネームサーバー 名前` | 答えが古い・ネームサーバーごとに違う・`NXDOMAIN` |
| 接続（TCP） | `curl`・`nc -vz`・`tcpdump` | すぐ断られる（RST）・返事がない（SYNの送り直し） |
| 証明書（TLS） | `curl -v`・`openssl s_client` | 名前が違う・期限切れ・信用できない認証局 |
| HTTP | `curl -i` | `4xx`・`5xx`・思っていない転送 |

curlのエラーの番号は、どの段で止まったかの手がかりになります（libcurlの説明書のとおり）。

| curlのエラー | 意味 | 段 |
|---|---|---|
| `curl: (6)` | 名前を引けなかった | DNS |
| `curl: (7)` | つなげなかった（断られたなど） | TCP |
| `curl: (28)` | 時間切れ | TCP（返事がない）など |
| `curl: (60)` | 証明書を確かめられない | TLS |

### セカンダリのネームサーバーと、シリアル

ネームサーバーは、ふつう2台以上あります。**プライマリ**（ns1）でゾーンを書き、**セカンダリ**（ns2）はプライマリから写します（ゾーン転送）。

```mermaid
sequenceDiagram
  participant P as ns1（プライマリ）
  participant S as ns2（セカンダリ）
  Note over P: ゾーンを書き換えて reload
  P->>S: NOTIFY（変わったかも）
  S->>P: SOA を聞く
  P->>S: シリアル 2027031001
  Note over S: 自分と同じ番号なので<br>写し直さない
```

セカンダリは、SOAの**シリアル**（版の番号）が大きくなったときだけ、写し直します。中身を書き換えても、シリアルを上げ忘れると、セカンダリは古いままです。

!!! info "現場では"

    - DNSのレコードを変えたら、**全部のネームサーバー**に`dig @ns1`・`dig @ns2`のように聞いて、答えがそろったかを確かめます。ふつうの`dig`では、どちらに聞いたかが分かりません
    - クラウドのDNS（Route 53など）では、ネームサーバーをまとめて運用してくれるので、シリアルの上げ忘れは起きにくくなります。それでも、TTLの間は、古い答えが残ります
    - 障害の報告は、**誰かを責めるため**ではなく、同じことが二度と起きないようにするために書きます（12章03）

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>切り分け（Troubleshooting） | 原因の場所を、1段ずつ確かめて絞り込むこと |
| <span class="term-star">★</span>シリアル（SOA serial） | ゾーンの版の番号。上がったときだけセカンダリが写し直す |
| ☆プライマリ・セカンダリ | ゾーンを書くネームサーバーと、それを写すネームサーバー |
| ☆ゾーン転送（Zone transfer） | セカンダリが、プライマリからゾーンを写すこと |
| ☆障害の報告（Postmortem） | 原因・影響・直し方・再発を防ぐことをまとめた文書 |

!!! question "考えてみよう　`I01-NET-005-Q1`"

    `evidence/04_curl_reserve.txt`では、6回中2回、接続に失敗しています。

    - 失敗したときと、成功したときで、何が違うと考えられますか。`01`・`02`・`03`の記録を使って説明してください。
    - 失敗は`curl: (7)`で、`after 0 ms`とすぐに返っています。`07_tcpdump.txt`と合わせると、相手のサーバーで何が起きていますか。

## レビューしよう　`I01-NET-005-R1`

`incident.md`と`evidence/`を読み、3つの声それぞれの原因を見つけ、`config/`を直して、`report.md`にまとめます。

```mermaid
flowchart TD
  V1["開くときと開かないときがある"] --> E1["01・02・03・04・07"]
  V2["www から入ると安全ではありません"] --> E2["05"]
  V3["http:// だとずっと読み込み中"] --> E3["06・07"]
  E1 --> C1["config/komorebi-coffee.zone"]
  E2 --> C2["config/cert.cnf"]
  E3 --> C3["config/firewall.nft"]
  C1 --> R["report.md"]
  C2 --> R
  C3 --> R
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/03-net/05-review
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
cat incident.md
ls evidence config
touch report.md
```

`evidence/`の記録は、DockerのLinuxで、2台のネームサーバー（BIND 9.20）と新旧の予約サーバーを本当に動かして取ったものです。たとえば、2台のネームサーバーは、同じ名前に違う答えを返しています。

```text
$ dig @203.0.113.53 reserve.komorebi-coffee.example A +norec
（途中は省略）
;; ANSWER SECTION:
reserve.komorebi-coffee.example. 3600 IN A    203.0.113.40
```

```text
$ dig @203.0.113.54 reserve.komorebi-coffee.example A +norec
（途中は省略）
;; ANSWER SECTION:
reserve.komorebi-coffee.example. 3600 IN A    203.0.113.20
```

**直すこと**

| ファイル | 直すときの約束 |
|---|---|
| `config/komorebi-coffee.zone` | 新しいサーバーを指したまま、セカンダリが写し直すようにする |
| `config/firewall.nft` | 使うポートだけを許す形（`policy drop`）は残す。管理用のSSHの行は変えない |
| `config/cert.cnf` | お客さまが使う名前で、証明書を確かめられるようにする |

**`report.md`に書くこと**

- 声ごとの、原因・証拠（`evidence/`のどのファイルの、どこか）・直し方
- どの順番で、どう切り分けたか
- 直したあとに、何で確かめるか
- 次から防ぐこと（手順・チェックリスト）

手元のラボでは、3つを直すと、次のようにすべてつながりました（DockerのLinuxで確認）。

```text
200 203.0.113.40
200 203.0.113.40
200 203.0.113.40
200 203.0.113.40
www 200
http 200 https://www.komorebi-coffee.example/
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-NET-005-R1
```

```text
✅ 1 報告を書いた
✅ 2 ゾーンを直した
✅ 3 ファイアウォールを直した
✅ 4 証明書の名前を直した

合格：4/4。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-NET-005-Q2`"

    ゾーンのシリアルを上げて、ns2の答えも`203.0.113.40`になりました。それでも、次の日まで「開かない」という声が少し届きました。

    - なぜでしょう（ヒント：`01_dig_ns1.txt`の答えにある`3600`）。
    - 次の引っ越しでは、作業の何日か前から、何をしておけばよいですか。古いサーバーは、いつ止めればよいですか。

## Claudeと答え合わせしよう

```text
I01-NET-005-R1
report.md に書いた原因：
（ここに書く）
```

!!! essential "ここが大事"

    - 「つながらない」は、名前 → 接続 → 証明書 → HTTPの順に、1段ずつ切り分ける
    - curlのエラーの番号・tcpdumpのRSTとSYNの送り直しは、どの段で止まったかの証拠になる
    - ゾーンを書き換えたらシリアルを上げ、全部のネームサーバーで答えを確かめる
    - 障害の報告には、原因・証拠・直し方・次から防ぐことを書く

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ゾーンを直したのに「シリアルが上がっていない」と出る | `; serial`の行の数を、前より大きくしたか（日付＋2けたの番号がよく使われる） |
| ファイアウォールで「policy drop は残そう」と出る | 全部を許す（`policy accept`）にしていないか |
| 「SSH は店舗の VPN からだけのまま」と出る | 22番を、`tcp dport { 22, 80, 443 }`のように誰からでも許していないか |
| 証明書の名前が足りないと出る | `subjectAltName`の行に、`DNS:`を付けて、名前を`,`で並べたか |

!!! next "次のレベル"

    上級では、DNSのヘルスチェックと切り替え（フェイルオーバー）、Wiresharkでの詳しい解析、複数の拠点・クラウドにまたがるネットワークの障害の調べ方、障害の対応の進め方（インシデント対応）を学びます。
