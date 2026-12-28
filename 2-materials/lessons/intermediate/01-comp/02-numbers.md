---
id: I01-COMP-002
title: 16進数と数の表し方
level: 中級
area: コンピュータ
required: true
time_min: 70
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "Python documentation：Floating-Point Arithmetic: Issues and Limitations"
    url: "https://docs.python.org/3/tutorial/floatingpoint.html"
  - title: "Python documentation：decimal"
    url: "https://docs.python.org/3/library/decimal.html"
  - title: "Python documentation：struct"
    url: "https://docs.python.org/3/library/struct.html"
  - title: "Python documentation：int.from_bytes"
    url: "https://docs.python.org/3/library/stdtypes.html#int.from_bytes"
---

# 16進数と数の表し方

## このページでできるようになること

- 16進数を読み書きし、ビットの印（フラグ）を読み解ける
- 2の補数で、負の数がどう表されているかを説明できる
- 浮動小数点数の誤差がなぜ起きるかを説明し、お金の計算で避けられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `01-comp/02-numbers/machine.log` | 最初からある（コーヒーマシンのログ） |
| `01-comp/02-numbers/decode_log.py` | 最初からある（ログを読める形にする） |
| `01-comp/02-numbers/numbers_tool.py` | 自分で作る（`I01-COMP-002-H1`） |

## 案件の場面

!!! case "Issue #15　「コーヒーマシンのログが読めない」"

    **森店長より：**
    コーヒーマシンを、ネットワークにつないで記録を取り始めました。でも、ログがこんな感じで、意味が分かりません。

    ```text
    2027-02-14T08:00:00 machine=2 status=0x1F temp=0x0000
    2027-02-14T08:00:05 machine=3 status=0x10 temp=0xFFF6
    ```

    マシン3の温度が`0xFFF6`って、65,526度ですか？

    **北村さん：** 機械が送ってくる数は、16進数や「ビットの印」で書かれていることが多いんだ。メーカーの説明書には、`status`は1ビットずつが状態の印、`temp`は0.1℃単位の16ビットの符号つきの数、と書いてある。読み解く道具を作ろう。

!!! info "初級の復習"

    2進数と、ビット・バイトは、初級の「[0と1でデータを表す](https://takarakagei.github.io/ultimate-it-hands-on/beginner/01-comp/02-binary/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    16進数は、2進数を**4けたずつまとめて**、1文字で書く方法です。`1111`を`F`と書けば、長い0と1の並びを、短く読みやすくできます。
    ビットの印は、厨房の**ランプの並んだ表示板**です。「電源・ヒーター・水・豆・エラー」の5つのランプがあり、点いているランプを2進数の1で表します。全部点いていれば`11111`、16進数で`0x1F`です。
    2の補数は、**車の走行距離計**のようなものです。`0000`から1つ戻すと`9999`になります。16ビットの数では、`0x0000`から1つ戻すと`0xFFFF`で、これを「-1」と決めて読みます。

    **例えが合わないところ：** 走行距離計は10進数ですが、コンピュータは2進数です。また、どこからを負の数と読むかは、数の側には書いていないので、説明書（仕様）で確かめる必要があります。

```mermaid
flowchart LR
  H["0x1F"] --> B["2進数<br>0001 1111"]
  B --> L["ランプ<br>エラー・豆・水・ヒーター・電源<br>  1  ・ 1 ・1 ・  1  ・ 1"]
  T["0xFFF6"] --> U["符号なしなら<br>65,526"]
  T --> S["16ビットの2の補数なら<br>-10 → -1.0℃"]
```

## 仕組みを知ろう

### 16進数

| 10進数 | 2進数 | 16進数 |
|---|---|---|
| 9 | `1001` | `9` |
| 10 | `1010` | `A` |
| 15 | `1111` | `F` |
| 31 | `0001 1111` | `1F` |
| 255 | `1111 1111` | `FF` |

先頭の`0x`は「16進数ですよ」という印です。Pythonでは`int("1f", 16)`で数に、`hex(31)`で16進数の文字にできます。1バイト（8ビット）は、16進数でちょうど2けたです。

### ビットの印

1つの数の、1ビットずつに意味を持たせると、たくさんの「オン・オフ」を1つの数で送れます。

| ビット | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|
| 意味 | エラー | 豆が少ない | 水が少ない | ヒーター | 電源オン |
| `0x03`（`00011`） | 0 | 0 | 0 | 1 | 1 |
| `0x10`（`10000`） | 1 | 0 | 0 | 0 | 0 |

ビット`i`が立っているかは、`status >> i & 1`（右に`i`けたずらして、いちばん右を見る）で分かります。

### 2の補数

16ビットで表せるのは、65,536通りです。符号つきの数では、その後ろ半分（`0x8000`〜`0xFFFF`）を負の数として読みます。

```mermaid
flowchart LR
  A["0x0000<br>0"] --> B["0x7FFF<br>32767（いちばん大きい）"]
  C["0x8000<br>-32768（いちばん小さい）"] --> D["0xFFFF<br>-1"]
  D -.->|"1足すと戻る"| A
```

読み方は、「`0x8000`以上なら、65,536を引く」です。`0xFFF6`は65,526なので、65,526 − 65,536 = −10。0.1℃単位なので、−1.0℃です。マシン3は冷蔵庫の中のミルクの温度計でした。

### 浮動小数点数の誤差

```text
>>> 0.1 + 0.2
0.30000000000000004
>>> round(2.675, 2)
2.67
```

`0.1`は、2進数ではきっちり表せません（10進数で`1/3`が`0.333…`と続くのと同じ）。コンピュータは、64ビットの中に「符号・指数・仮数」という形で、いちばん近い値をしまいます。だから、小さな誤差が出ます。

| 部分 | `0.1`の場合 | 意味 |
|---|---|---|
| 符号（1ビット） | `0` | 正の数 |
| 指数（11ビット） | `-4` | 2の何乗をかけるか |
| 仮数（52ビット） | `0x999999999999a` | 1.の後ろの、2進数の並び（`9`の並びが続き、最後が丸められて`a`） |

お金の計算では、この誤差が困ります。円なら整数で計算し、小数が要るときは`decimal.Decimal`を使います。

!!! info "現場では"

    機械やネットワークの決まり（プロトコル）では、数がバイトの並びで送られてきます。何ビットか、符号つきか、どちらのバイトが先か（エンディアン）を、仕様で確かめて読みます。Pythonでは`int.from_bytes(データ, "big", signed=True)`や`struct`で読めます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>16進数（Hexadecimal） | 0〜9とA〜Fの16種類で数を表す方法。2進数の4けたが1文字になる |
| <span class="term-star">★</span>2の補数（Two's complement） | 負の数を表す決まり。後ろ半分を負の数として読む |
| <span class="term-star">★</span>浮動小数点数（Floating-point number） | 符号・指数・仮数で小数を表す方法。誤差が出ることがある |
| ☆ビットフラグ（Bit flag） | 1ビットずつに、オン・オフの意味を持たせたもの |
| ☆エンディアン（Endianness） | 数をバイトに分けたとき、どちらのバイトを先に並べるか |

!!! question "考えてみよう　`I01-COMP-002-Q1`"

    - `status=0x1F`のマシン2は、どんな状態ですか。森店長に、何を伝えればよいですか。
    - もし温度を「8ビットの符号つき」と間違えて読むと、`0x0384`（マシン1の7:00）はどうなりますか。仕様を確かめずに読むと、どんな困りごとが起きますか。

## 自分で書いてみよう　`I01-COMP-002-H1`

ログを読み解くための、数の道具を作ります。

```mermaid
flowchart TD
  P["parse_hex<br>&quot;0x1F&quot; → 31"] --> F["flags<br>31 → 5つの名前"]
  P --> S["to_signed<br>0xFFF6, 16 → -10"]
  U["to_unsigned<br>-10, 16 → 0xFFF6"]
  FP["float_parts<br>0.1 → 符号・指数・仮数"]
  M["money_sum<br>[&quot;0.1&quot;]×10 → 1.0"]
```

**作るファイル：** `01-comp/02-numbers/numbers_tool.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 01-comp/02-numbers/numbers_tool.py
```

<!-- design:01-comp/02-numbers/numbers_tool.py -->
**`01-comp/02-numbers/numbers_tool.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import struct`と`from decimal import Decimal`を書きます。
2. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `parse_hex(text)` | 前後の空白を除き、`0x`・`0X`があれば取って、16進数として数にする。空・16進数でない文字があれば`ValueError` |
    | `to_signed(value, bits)` | `bits`ビットの符号なしの値を、2の補数として読む。`value`が`0`〜`2**bits - 1`の外なら`ValueError` |
    | `to_unsigned(n, bits)` | 符号つきの数を、`bits`ビットの2の補数の形にする。`n`が`-2**(bits-1)`〜`2**(bits-1) - 1`の外なら`ValueError` |
    | `flags(status, names)` | ビットが立っているものの名前を、`names`の順に返す（いちばん右のビットが`names[0]`） |
    | `float_parts(x)` | 64ビットの浮動小数点数を、`{"sign", "exponent"（1023を引いた値）, "mantissa_hex", "hex"（16けたの16進数）}`に分ける |
    | `money_sum(amounts)` | お金の文字のリストを、`Decimal`で足して返す。空なら`Decimal("0")` |

**書き方のヒント**

- `1 << bits`は`2 ** bits`と同じ。`n & ((1 << bits) - 1)`で、下の`bits`ビットだけを取り出せる
- `struct.pack(">d", x)`で浮動小数点数を8バイトに、`struct.unpack(">Q", …)[0]`でその8バイトを整数にできる
- 64ビットの中は、上から符号1ビット・指数11ビット・仮数52ビット
- `Decimal(0.1)`ではなく`Decimal("0.1")`と、文字から作る（`0.1`はもう誤差を含んでいるため）
<!-- /design -->

```bash
cd 01-comp/02-numbers
python decode_log.py machine.log
```

```text
07:00 マシン1    90.0℃  電源オン
07:30 マシン1    90.5℃  電源オン・ヒーター
08:00 マシン2     0.0℃  電源オン・ヒーター・水が少ない・豆が少ない・エラー
08:00 マシン3    -1.0℃  エラー
```

`0xFFF6`は、65,526度ではなく、−1.0℃でした。浮動小数点数の中身も見てみましょう。

```bash
python -c "from numbers_tool import float_parts; print(float_parts(0.1))"
```

```text
{'sign': 0, 'exponent': -4, 'mantissa_hex': '0x999999999999a', 'hex': '3fb999999999999a'}
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-COMP-002-H1
```

```text
✅ 1 16進数を読む
✅ 2 2の補数
✅ 3 ビットの印
✅ 4 浮動小数点の中身
✅ 5 お金は誤差なく

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-COMP-002-Q2`"

    山田さんが、ポイントの計算（1円につき0.1ポイント）を、`float`で書いていました。

    ```python
    points = 0.0
    for _ in range(10):
        points += 0.1
    print(points)          # 0.9999999999999999
    print(int(points))     # 0
    ```

    - 10円分の買い物で、ポイントが0になってしまいました。なぜですか。
    - お金やポイントを扱うときの決まりを、チームで2つ決めてください。

## Claudeと答え合わせしよう

```text
I01-COMP-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 16進数は、2進数を4けたずつまとめたもの。機械やログの数を読むときに使う
    - ビットの印は、`>>`と`& 1`で1つずつ読める
    - 負の数は2の補数。何ビットか・符号つきかは、仕様で確かめる
    - 浮動小数点数には誤差がある。お金は整数か`Decimal`で計算する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ValueError: invalid literal for int() with base 16` | `parse_hex`で、`0x`を取ったあとが空や、16進数でない文字になっていないか |
| `to_signed(0x8000, 16)`が32768になる | 「半分以上なら`1 << bits`を引く」の比べ方が`>=`か |
| `flags`の順番が逆になる | いちばん右のビット（`i = 0`）が`names[0]`か |
| `money_sum`が`1.0000000000000000555…`になる | `Decimal(0.1)`ではなく`Decimal("0.1")`と、文字から作ったか |

!!! next "次のレベル"

    上級では、バイナリのファイルや通信の形式を読み書きする方法（エンディアン・`struct`・ビット演算）、数値計算の誤差の扱い、`Decimal`の丸めの決まりを学びます。
