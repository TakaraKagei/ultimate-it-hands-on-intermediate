---
id: I01-NET-002
title: DNSのレコード
level: 中級
area: ネットワーク
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  bind: "9.20（Debian 13 で確認）"
sources:
  - title: "RFC 1034：Domain Names - Concepts and Facilities"
    url: "https://www.rfc-editor.org/rfc/rfc1034"
  - title: "RFC 1035：Domain Names - Implementation and Specification"
    url: "https://www.rfc-editor.org/rfc/rfc1035"
  - title: "RFC 2606：Reserved Top Level DNS Names"
    url: "https://www.rfc-editor.org/rfc/rfc2606"
  - title: "RFC 7208：Sender Policy Framework (SPF)"
    url: "https://www.rfc-editor.org/rfc/rfc7208"
  - title: "RFC 8659：DNS Certification Authority Authorization (CAA)"
    url: "https://www.rfc-editor.org/rfc/rfc8659"
---

# DNSのレコード

## このページでできるようになること

- A・AAAA・CNAME・MX・TXT・NSなどのレコードが、それぞれ何を決めるのかを説明できる
- ゾーンファイルを読み、独自ドメインで公開するための設定を考えられる
- DNSの問い合わせと答えを、バイトから組み立て・読み解ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/02-dns/komorebi-coffee.zone` | 最初からある（お店のドメインのゾーンファイル） |
| `03-net/02-dns/bad.zone` | 最初からある（受け付けられなかったゾーンファイル） |
| `03-net/02-dns/responses/` | 最初からある（本物のDNSサーバーが返した答え。バイトのまま） |
| `03-net/02-dns/ask.py` | 最初からある（DNSサーバーに問い合わせる） |
| `03-net/02-dns/mini_dns.py` | 自分で作る（`I01-NET-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    03章の最初に描いた自分の構成図（`03-net/01-subnet/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のDNS（どの名前を、どこに向けるか）です
    - 図のDNSに、使うレコード（wwwのCNAME、メールのMXなど）を書きこもう

## 案件の場面

!!! case "Issue #33　「独自ドメインで、お店のサイトとメールを使いたい」"

    **森店長より：**
    お店のドメイン`komorebi-coffee.example`を買いました。お店のサイトは`www.komorebi-coffee.example`、予約は`reserve.komorebi-coffee.example`、メールは`info@komorebi-coffee.example`にしたいです。サイトは、ホームページの会社（`hosting.example`）のサービスを使います。

    **北村さん：** どの名前を、どこに向けるかを、DNSのレコードで決めるんだ。設定を間違えると、サイトが見えない・メールが届かない・なりすましメールが送られる、ということが起きる。ゾーンファイルを読んで、実際のDNSの答えも中身まで見てみよう。

!!! info "初級の復習"

    DNSが名前をIPアドレスに変える仕組みは、初級の「[IPアドレスとDNS](https://takarakagei.github.io/ultimate-it-hands-on/beginner/03-net/02-ip-dns/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    DNSは、**お店の案内所**です。ドメインの持ち主は、案内所に**案内カード**（レコード）を置いておきます。

    - 「お店はどこ？」→ 住所のカード（A・AAAA）
    - 「www はどこ？」→「ホームページの会社の`komorebi`のことです」という**転送のカード**（CNAME）
    - 「手紙（メール）はどこに届ける？」→ 郵便受けのカード（MX）。番号の小さい郵便受けから先に使う
    - 「このお店の人だと証明できる？」→ メモのカード（TXT）

    カードには**有効期限**（TTL）が書いてあり、聞いた人は期限まで覚えておきます。

    **例えが合わないところ：** 案内所は1か所ではなく、世界中に分かれていて、たくさんの「聞きに行く係」（リゾルバ）が覚えた答えを使い回します。だから、カードを書き換えても、全員に伝わるまでに、期限の分だけ時間がかかります。

```mermaid
flowchart LR
  B["ブラウザ"] -->|"www.komorebi-coffee.example の A は？"| R["リゾルバ<br>（聞きに行く係）"]
  R -->|"1回目"| K["komorebi-coffee.example の<br>権威サーバー"]
  K -->|"CNAME komorebi.hosting.example."| R
  R -->|"2回目"| H["hosting.example の<br>権威サーバー"]
  H -->|"A 198.51.100.80"| R
  R -->|"198.51.100.80"| B
```

## 仕組みを知ろう

### よく使うレコード

| 種類 | 決めること | 例 |
|---|---|---|
| A | 名前 → IPv4アドレス | `@ IN A 203.0.113.10` |
| AAAA | 名前 → IPv6アドレス | `@ IN AAAA 2001:db8:10::10` |
| CNAME | 名前 → 別の名前（別名） | `www IN CNAME komorebi.hosting.example.` |
| MX | メールの届け先と、優先度（小さいほど先） | `@ IN MX 10 mail1.komorebi-coffee.example.` |
| TXT | 文字のメモ。なりすまし対策（SPF）や、持ち主の確認に使う | `@ IN TXT "v=spf1 … -all"` |
| NS | このドメインを答える権威サーバー | `@ IN NS ns1.komorebi-coffee.example.` |
| CAA | このドメインの証明書を発行してよい認証局（証明書を発行する組織。03章04で学ぶ） | `@ IN CAA 0 issue "letsencrypt.org"` |
| SOA | ゾーンの基本の情報（番号・期限など） | ゾーンファイルの先頭 |

ゾーンファイルの`@`は、ドメインそのもの（ここでは`komorebi-coffee.example`）です。最後に`.`が付いた名前は「そこで終わり」、付かない名前は「後ろにドメインを足す」という意味です。

### 本物のDNSサーバーで確かめた

Dockerで、DNSサーバーのBIND 9.20を動かし、`komorebi-coffee.zone`を読み込ませて、`dig`で聞きました。

```text
$ dig @127.0.0.1 www.komorebi-coffee.example A
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 61123
;; flags: qr aa rd; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1
（途中は省略）
;; ANSWER SECTION:
www.komorebi-coffee.example. 3600 IN  CNAME  komorebi.hosting.example.
```

`A`を聞いたのに、返ってきたのは`CNAME`でした。権威サーバーは「別名です」と答えるだけで、その先は、聞いた側（リゾルバ）がもう一度聞きに行きます。`aa`は、このサーバーが、この名前の持ち主から任された「権威のある答え」だという印です。

ない名前を聞くと、`NXDOMAIN`（その名前はない）と、SOAのレコードが返りました。

```text
$ dig @127.0.0.1 nothing.komorebi-coffee.example A
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 28834
komorebi-coffee.example. 300  IN  SOA  ns1.komorebi-coffee.example. admin.komorebi-coffee.example. 2027030101 3600 900 1209600 300
```

SOAの最後の`300`は、「ない」という答えを覚えておいてよい時間（秒）です。

同じ問い合わせを3回くり返すと、MXの2つのレコードの順番が入れ替わりました。

```text
20 mail2.komorebi-coffee.example. 10 mail1.komorebi-coffee.example.
10 mail1.komorebi-coffee.example. 20 mail2.komorebi-coffee.example.
10 mail1.komorebi-coffee.example. 20 mail2.komorebi-coffee.example.
```

**DNSの答えの順番は、決まっていません。** MXは、順番ではなく、優先度の数で選びます。

### ドメインのいちばん上には、CNAMEを置けない

`bad.zone`は、`@`（ドメインそのもの）に`CNAME`を書いたものです。BINDの検査では、こうなりました。

```text
$ named-checkzone komorebi-coffee.example bad.zone
dns_master_load: bad.zone:5: komorebi-coffee.example: CNAME and other data
dns_master_load: bad.zone:5: komorebi-coffee.example: CNAME and other data
zone komorebi-coffee.example/IN: loading from master file bad.zone failed: CNAME and other data
zone komorebi-coffee.example/IN: not loaded due to errors.
```

CNAMEは「この名前は別名です。ほかの情報はありません」という意味なので、同じ名前に、ほかのレコードを置けません（RFC 1034）。ドメインのいちばん上には、必ずSOAとNSがあるので、CNAMEを置けないのです。

### メッセージの中身

DNSの問い合わせと答えは、ふつうUDPの53番ポートで、決まった形のバイトでやりとりします（RFC 1035）。

```mermaid
flowchart LR
  H["ヘッダー 12バイト<br>ID・フラグ・各部分の数"] --> Q["質問<br>名前・種類・クラス"]
  Q --> A["答え<br>名前・種類・クラス・TTL・長さ・データ"]
  A --> NS["権威<br>（NXDOMAIN のときの SOA など）"]
  NS --> AD["追加"]
```

名前は、`.`で区切った部分（ラベル）ごとに、「長さ＋文字」で並べ、最後に`0`を置きます。`www.example`なら`03 www 07 example 00`です。答えの中で同じ名前が何度も出るときは、2バイトの**ポインター**（`0xC0`で始まり、前に出た場所を指す）で省略します。本物の答えのバイトを見ると、こうなっていました。

```text
10 03 85 00 00 01 00 02 00 00 00 02 0f 6b 6f 6d 6f 72 65 62 69 2d 63 6f 66 66 65 65 07 65 78 61 6d 70 6c 65 00 00 0f 00 01 c0 0c ...
```

先頭の`10 03`がID、`85 00`がフラグ（答え・権威あり・再帰を頼んだ。再帰は「最後まで調べて、答えだけ返して」という頼み方）、`00 01`が質問の数、`00 02`が答えの数です。答えの最初の`c0 0c`は、「12バイト目（質問の名前）と同じ」というポインターです。

!!! info "現場では"

    - サーバーを引っ越す前に、そのレコードのTTLを短く（例：300秒）しておくと、切り替えのあと、早く新しい住所が伝わります。落ち着いたら長く戻します
    - メールを送るなら、SPF（TXT）などを設定しないと、なりすましに使われたり、自分のメールが迷惑メールにされたりします
    - 「DNSを変えたのに反映されない」ときは、どのリゾルバが、いつまで覚えているか（TTL）を考えます。`dig @権威サーバー`で、元の答えを直接確かめます
    - 教材の`komorebi-coffee.example`のように、`.example`で終わる名前は、説明のために取っておかれた名前で、本物のインターネットでは使われません（RFC 2606）

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>DNSレコード（Resource record） | 名前について、DNSに登録しておく情報。種類ごとに意味が違う |
| <span class="term-star">★</span>TTL（Time To Live） | 答えを覚えておいてよい時間（秒） |
| <span class="term-star">★</span>権威サーバー（Authoritative server） | そのドメインの答えを、持ち主から任されているサーバー |
| ☆リゾルバ（Resolver） | 利用者のかわりに、権威サーバーへ聞きに行き、答えを覚えておく係 |
| ☆ゾーンファイル（Zone file） | 1つのドメインのレコードを、まとめて書いたファイル |
| ☆NXDOMAIN | 「その名前はない」という答え |

!!! question "考えてみよう　`I01-NET-002-Q1`"

    森店長は、お店のサイトを`www`ではなく、`komorebi-coffee.example`（ドメインそのもの）でも見られるようにしたい、と言っています。サイトはホームページの会社のサービスで、会社からは「`komorebi.hosting.example`に向けてください」と言われています。

    - `bad.zone`のように`@ IN CNAME komorebi.hosting.example.`と書けないのは、なぜですか。
    - どうすれば、ドメインそのものでもサイトを見せられますか。考えられる方法と、気をつけることを挙げてください。

## 自分で書いてみよう　`I01-NET-002-H1`

DNSの問い合わせを作り、答えのバイトを読み、CNAMEをたどる、小さなリゾルバを作ります。

```mermaid
flowchart TD
  E["encode_name<br>名前 → ラベルの並び"] --> B["build_query<br>問い合わせのバイト"]
  D["decode_name<br>ポインターにも対応"] --> P["parse_response<br>答えを辞書に"]
  P --> R["resolve<br>CNAME をたどる"]
  B --> R
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`mini_dns.py`に、DNSの問い合わせのバイトを作り、答えのバイトを読み解く関数を書きます。

- `encode_name`・`build_query`：`www.example.`を「長さ＋文字」の並びにし、ヘッダーを付けて問い合わせを作る
- `decode_name`・`parse_response`：答えのバイトから、名前・種類・TTL・値を読み出す
- `resolve`：CNAMEをたどって、最後の答えまで問い合わせる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | バイトを作る・読む | `encode_name`で名前をバイトにし、`decode_name`で読み出す |
| 2 | `struct`でヘッダーを作る・分ける | `build_query`でヘッダーを作り、`parse_response`でヘッダーとレコードを分ける |
| 3 | ビットで印を見る | `decode_name`でポインターを見分け、`parse_response`でフラグ（`rcode`・`aa`）を読む |
| 4 | IPv6とhex | `parse_response`で、AAAAレコードの値を文字にする |
| 5 | `is not None`と`LookupError` | `decode_name`で最初のポインターの位置を覚え、`resolve`で見つからないときにエラーを起こす |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. バイトを作る・読む

**目的：** DNSでは、名前`www.example.`を`\x03www\x07example\x00`のように「長さ1バイト＋文字」の並びで送ります。`encode_name`はこの並びを作り、`decode_name`は先頭の長さを読んで、その長さだけ文字を取り出します。

`bytes([数, …])`は、数を並べたバイトを作ります。バイトの`[番号]`は、1バイトを数で返します。`文字列.rstrip(取り除く文字)`は、右はしのその文字を取り除きます（`strip`の右だけの版）。

```pycon
>>> "www.example.".rstrip(".")
'www.example'
>>> "www.example".rstrip(".")
'www.example'
>>> raw = "www".encode("ascii")
>>> bytes([len(raw)]) + raw
b'\x03www'
>>> data = b"\x03www\x00"
>>> data[0]
3
>>> data[1:1 + data[0]]
b'www'
```

| 行 | すること |
|---|---|
| `"www.example.".rstrip(".")` | 最後の`.`を取り除く（なくても同じ）。`encode_name`で、最後の`.`のあるなしをそろえる |
| `bytes([len(raw)]) + raw` | 長さ3の1バイトと`www`をつなぐ（`encode_name`） |
| `data[0]` | 先頭の1バイトを数で読む。長さの3 |
| `data[1:1 + data[0]]` | その長さだけ取り出す（`decode_name`） |

#### 2. `struct`でヘッダーを作る・分ける

**目的：** 問い合わせの先頭には、12バイトのヘッダー（ID・フラグ・数が4つ）が付きます。`build_query`はこれを作り、`parse_response`は答えのヘッダーや、レコードの種類・TTL・長さを数に戻します。

`H`は2バイト、`I`は4バイトの符号なしの数です。`">HHHHHH"`は「2バイトの数を6つ」なので、12バイトになります。

```pycon
>>> import struct
>>> header = struct.pack(">HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)
>>> header
b'\x124\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00'
>>> len(header)
12
>>> struct.unpack(">HHHHHH", header)
(4660, 256, 1, 0, 0, 0)
>>> struct.unpack(">HHIH", b"\x00\x01\x00\x01\x00\x00\x0e\x10\x00\x04")
(1, 1, 3600, 4)
```

| 行 | すること |
|---|---|
| `struct.pack(">HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)` | ID・フラグ・質問の数1・ほか0を、2バイトずつ12バイトにする（`build_query`のヘッダー） |
| `struct.unpack(">HHHHHH", header)` | 12バイトを、6つの数に戻す（`parse_response`のヘッダー） |
| `struct.unpack(">HHIH", …)` | レコードの種類・クラス・TTL（4バイト）・値の長さを読む。TTLは3600秒 |

#### 3. ビットで印を見る

**目的：** 答えの中の名前は、前に出てきた名前を指す「ポインター」で短くされていることがあります。`decode_name`は、長さの上の2ビットが`11`ならポインターと見分けます。`parse_response`は、フラグの中の決まったビットから`rcode`（結果）や`aa`（正式な答えか）を読みます。

`0xC0`は2進数で`11000000`です。`length & 0xC0 == 0xC0`なら、上の2ビットが両方1、つまりポインターです。`bool(数)`は、0なら`False`、それ以外は`True`です。

```pycon
>>> 0xC0 & 0xC0 == 0xC0
True
>>> 0x03 & 0xC0 == 0xC0
False
>>> flags = 0x8580
>>> flags & 0xF
0
>>> bool(flags & 0x0400)
True
```

| 行 | すること |
|---|---|
| `0xC0 & 0xC0 == 0xC0`・`0x03 & 0xC0 == 0xC0` | 上の2ビットが両方1ならポインター（`decode_name`）。`0x03`はふつうの長さ |
| `flags & 0xF` | フラグの下の4ビットが`rcode`。0は`NOERROR` |
| `bool(flags & 0x0400)` | `0x0400`のビットが`aa`。立っていれば`True` |

#### 4. IPv6とhex

**目的：** `parse_response`は、AAAAレコードの16バイトを`2001:db8::1`のような文字にします。分からない種類のレコードは、値を16進数の文字で表します。

`ipaddress.IPv6Address(16バイト)`は、IPv6のアドレスを短い書き方の文字にします。`バイト.hex()`は、バイトを16進数の文字にします。

```pycon
>>> import ipaddress
>>> raw = bytes([0x20, 0x01, 0x0d, 0xb8] + [0] * 11 + [1])
>>> str(ipaddress.IPv6Address(raw))
'2001:db8::1'
>>> b"\x00\x05".hex()
'0005'
```

#### 5. `is not None`と`LookupError`

**目的：** `decode_name`は、最初にポインターを見つけた位置を覚えておき（まだなければ`None`）、それで「名前の次の位置」を決めます。`resolve`は、答えが`NOERROR`でなければ、見つからなかったことを`LookupError`で伝えます。

`値 is not None`は「値が`None`ではない」です。`None`かどうかは、`==`ではなく`is`で比べるのが決まりです。`LookupError`は、「探したものが見つからない」ときのエラーです。`raise LookupError("説明の文")`のように起こします。

```pycon
>>> end = None
>>> end is not None
False
>>> end = 14
>>> end is not None
True
>>> try:
...     raise LookupError("www.example. A：NXDOMAIN")
... except LookupError as e:
...     print("見つからない：", e)
...
見つからない： www.example. A：NXDOMAIN
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `03-net/02-dns/mini_dns.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 03-net/02-dns/mini_dns.py
```

<!-- design:03-net/02-dns/mini_dns.py -->
**`03-net/02-dns/mini_dns.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import ipaddress`と`import struct`を書きます。
2. 種類の番号と、答えの状態の番号を決めます。

    ```python
    TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}
    RCODES = {0: "NOERROR", 2: "SERVFAIL", 3: "NXDOMAIN", 5: "REFUSED"}
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `encode_name(name)` | 名前を「長さ＋文字」の並びにし、最後に`0`を付ける。最後の`.`はあってもなくてもよい。ラベルが0文字や64文字以上なら`ValueError` |
    | `build_query(name, qtype, qid)` | ヘッダー（ID・フラグ`0x0100`・質問1・ほか0）＋名前＋種類＋クラス（1）のバイトを返す |
    | `decode_name(data, offset)` | `offset`から名前を読み、`(名前（最後に.）, 名前の次の位置)`を返す。`0xC0`で始まる2バイトはポインター。次の位置は、最初のポインターの2バイトの後ろ |
    | `parse_response(data)` | `{"id", "rcode", "aa", "answers", "authority"}`を返す。レコードは`{"name", "type", "ttl", "value"}`。値は下の表のとおり |
    | `resolve(name, qtype, ask)` | `ask(名前, 種類)`で答えのバイトをもらい、CNAMEなら、その先の名前でもう一度聞く。たどった記録を全部、順にリストで返す。`NOERROR`でなければ`LookupError` |

    | 種類 | `value`の形 |
    |---|---|
    | A | `"203.0.113.10"` |
    | AAAA | `"2001:db8:10::10"`（`ipaddress.IPv6Address`で短く書く） |
    | CNAME・NS | 名前（ポインターがあるので、`decode_name`で読む） |
    | MX | `"10 mail1.komorebi-coffee.example."`（優先度2バイト＋名前） |
    | TXT | 「長さ1バイト＋文字」の並びを、つなげた文字 |
    | そのほか | データを`hex()`した文字 |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="03-net/02-dns/mini_dns.py（ファイル全体の形）"
"""DNSの問い合わせを作り、返ってきた答えを読む、小さなリゾルバ（RFC 1035 の形）。"""

import ipaddress
import struct

TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}
# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く
RCODES = {0: "NOERROR", 2: "SERVFAIL", 3: "NXDOMAIN", 5: "REFUSED"}


def encode_name(name: str) -> bytes:
    """"www.example" を、長さつきのラベルの並び（b"\x03www\x07example\x00"）にする。"""
    ...  # 自分で書く


def build_query(name: str, qtype: str, qid: int) -> bytes:
    """問い合わせのメッセージを作る（再帰を頼む RD を立てる）。"""
    ...  # 自分で書く


def decode_name(data: bytes, offset: int) -> tuple[str, int]:
    """offset から名前を読み、(名前, 名前の次の位置) を返す。圧縮（ポインター）にも対応する。"""
    ...  # 自分で書く


def parse_response(data: bytes) -> dict:
    """答えのメッセージを {id, rcode, aa, answers, authority} にする。"""
    ...  # 自分で書く


def resolve(name: str, qtype: str, ask, max_cname: int = 8) -> list[dict]:
    """ask(name, qtype) で問い合わせ、CNAME をたどって、最後までの記録を全部返す。"""
    ...  # 自分で書く
```

**書き方のヒント**

- ヘッダーは`struct.unpack(">HHHHHH", data[:12])`で6つの数に分けられる。フラグの下4ビットが状態、`0x0400`が`aa`
- 質問の部分は、名前のあとに4バイト（種類・クラス）を飛ばす
- 1つのレコードは、名前のあとに`struct.unpack(">HHIH", …)`（種類・クラス・TTL・データの長さ）、そのあとにデータ
- `responses/`のファイルで試すときは、`Path("responses/apex_MX.bin").read_bytes()`で読める
<!-- /design -->

インターネットにつながっていれば、`ask.py`で、本物のリゾルバに聞けます。手元で`www.github.com`を聞いたときは、こうなりました（答えは、時期によって変わります）。

```bash
cd 03-net/02-dns
python ask.py 1.1.1.1 www.github.com A
```

```text
状態：NOERROR　権威のある答え：いいえ
www.github.com.                    3333 CNAME github.com.
github.com.                          60 A     20.27.177.113
```

リゾルバは、CNAMEの先まで聞いてから、まとめて答えてくれました。覚えている答えなので「権威のある答え」ではありません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-NET-002-H1
```

```text
✅ 1 名前を並べる
✅ 2 問い合わせを作る
✅ 3 名前の圧縮を読む
✅ 4 答えを読む
✅ 5 CNAMEをたどる

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-NET-002-Q2`"

    来月、予約のサーバーを`203.0.113.20`から`203.0.113.40`に引っ越します。`reserve`のTTLは300秒、ほかのレコードは3600秒です。

    - 引っ越しの手順を、DNSの変更を中心に、順番に書いてください。
    - もし`reserve`のTTLが86400秒（1日）だったら、何が困りますか。

## Claudeと答え合わせしよう

```text
I01-NET-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - レコードの種類ごとに、決めることが違う。サイトはA・AAAA・CNAME、メールはMXとTXT
    - CNAMEは、同じ名前にほかのレコードを置けない。ドメインのいちばん上には置けない
    - 答えはTTLの間、覚えられる。変える前にTTLを短くしておく
    - DNSの答えの順番は決まっていない。MXは優先度で選ぶ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ゾーンファイルの名前が`www.komorebi-coffee.example.komorebi-coffee.example`になる | 別の名前を書くとき、最後に`.`を付けたか |
| `decode_name`が止まらない・おかしな位置を返す | ポインターのとき、次の位置を「最初のポインターの後ろ」にしたか |
| TXTの値が、1文字欠ける | 先頭の長さの1バイトを、文字から外したか |
| 「DNSを変えたのに、まだ古いサイトが出る」 | 古い答えのTTLが切れるまで待ったか。`dig @権威サーバー`で、元の答えを確かめたか |

## 片付け

このレッスンのファイルは、消さなくてかまいません。

!!! next "次のレベル"

    上級では、DNSSEC（答えの改ざんを防ぐ署名）、DNSを使った負荷分散やフェイルオーバー、メールの認証（DKIM・DMARC）、Route 53のようなクラウドのDNSの設計を学びます。
