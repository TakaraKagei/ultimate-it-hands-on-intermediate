---
id: I01-SEC-004
title: 利用規約とライセンスの組み合わせ
level: 中級
area: セキュリティ
required: true
time_min: 75
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "SPDX License List"
    url: "https://spdx.org/licenses/"
  - title: "SPDX Specification 3.0.1：SPDX License Expressions"
    url: "https://spdx.github.io/spdx-spec/v3.0.1/annexes/spdx-license-expressions/"
  - title: "Python Packaging User Guide：Core metadata（License-Expression）"
    url: "https://packaging.python.org/en/latest/specifications/core-metadata/"
  - title: "GNU Affero General Public License v3.0（SPDXの本文）"
    url: "https://spdx.org/licenses/AGPL-3.0-only.html"
  - title: "Python documentation：importlib.metadata"
    url: "https://docs.python.org/3/library/importlib.metadata.html"
---

# 利用規約とライセンスの組み合わせ

## このページでできるようになること

- 依存ライブラリのライセンスを、一覧にして調べられる
- SPDXの書き方（`MIT`、`Apache-2.0 OR BSD-2-Clause`など）を読める
- 会社の決まりと照らし合わせて、「使える・確かめる・使えない」を分けられる
- 道具で分からないものを、人が確かめて記録できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/04-license/deps.json` | 最初からある（予約APIが使っているライブラリの、ライセンスの情報） |
| `11-sec/04-license/candidates.json` | 最初からある（PDFを作るライブラリの候補） |
| `11-sec/04-license/policy.json` | 最初からある（会社の決まり。例） |
| `11-sec/04-license/license_check.py` | 自分で作る（`I01-SEC-004-H1`） |
| `11-sec/04-license/reviewed.json` | 自分で作る（`I01-SEC-004-H1`） |

## 案件の場面

!!! case "公開前のチェックリスト　「使っているライブラリのライセンスを確認してください」"

    **佐倉さんより：**
    来月、予約システムを公開します。お客さまの会社の決まりで、公開の前に「使っているライブラリのライセンスの一覧」を出す必要があります。
    それと、山田さんが、領収書をPDFで出す機能のために、ライブラリを足したいそうです。候補は3つです。

    **山田さん：** いちばん機能が多いのは pymupdf です。無料でダウンロードできるので、使っていいですよね？

    **北村さん：** 無料で手に入ることと、自由に使ってよいことは別なんだ。ライセンスによっては、うちのコードの公開を求められることもある。一覧を作る道具を書いて、確かめよう。

!!! info "初級の復習"

    著作権とライセンスの基本は、初級の「[ITと法律・ルール](https://takarakagei.github.io/ultimate-it-hands-on/beginner/11-sec/04-law/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    ライブラリは、ほかの人が作った**レシピ**です。レシピには、それぞれ**使うときの約束**（ライセンス）が付いています。

    - 「自由に使ってよい。作者の名前だけは残してね」（MIT・BSD・Apache）
    - 「このレシピを書きかえたら、書きかえた部分は公開してね」（MPL・LGPL など）
    - 「このレシピを使って作った料理を出すなら、お店のレシピも全部公開してね」（GPL・AGPL など、条件はそれぞれ）

    お店のメニュー（自分たちのアプリ）は、何十ものレシピを組み合わせています。だから、全部の約束を一覧にして、お店の方針と合うかを確かめます。

    **例えが合わないところ：** 料理のレシピと違い、ソフトウェアのライセンスの条件は、「配るか」「ネットワーク越しに使わせるか」「書きかえたか」「どう組み合わせたか」で変わり、細かいところは法律の判断になります。最後は、会社の法務やライセンスの担当者に確かめます。

```mermaid
flowchart TD
  APP["予約API"] --> F["fastapi（MIT）"]
  APP --> S["sqlalchemy（MIT）"]
  APP --> J["jinja2（BSD？どれ？）"]
  APP --> C["certifi（MPL-2.0）"]
  APP -.-> NEW["新しく足したい：<br>pymupdf？ fpdf2？ reportlab？"]
  F --> ST["starlette（BSD-3-Clause）"]
  F --> PD["pydantic（MIT）"]
```

## 仕組みを知ろう

### SPDXの書き方

ライセンスの名前は、書き方がばらばらだと機械で調べられないので、**SPDX**という決まった識別子を使います。

| 書き方 | 意味 |
|---|---|
| `MIT` | MITライセンス |
| `BSD-3-Clause` | 3つの条項があるBSDライセンス（BSDには何種類もある） |
| `Apache-2.0 OR BSD-2-Clause` | どちらかを**選べる** |
| `MIT AND LGPL-3.0-only` | **両方**を守る |

`AND`は`OR`より先にまとまります。`A OR B AND C`は、「Aか、または（BとCの両方）」です。

### メタデータは、そろっていない

Pythonのパッケージには、`License-Expression`（SPDXの式）という項目があります。ただし、古いパッケージは、自由な文（`License`）や、分類（`Classifier`）だけを書いていることがあります。`deps.json`は、教材のPythonの環境から実際に読み出したものです。

| パッケージ | 書かれていた情報 | 分かること |
|---|---|---|
| fastapi | `License-Expression: MIT` | MIT |
| h11 | `License: MIT` | MIT |
| certifi | `License: MPL-2.0` | MPL-2.0 |
| Jinja2 | 分類の`BSD License`だけ | BSDのどれかは**分からない** |
| pymupdf | `Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License` | 自由な文なので、道具では読めない |

分からないものは、**人が確かめます**。たとえば、Jinja2のパッケージに入っているLICENSEのファイルは、次のように読めます。

```bash
python -c "from importlib.metadata import distribution; print(distribution('jinja2').read_text('licenses/LICENSE.txt'))"
```

### 会社の決まり（例）

`policy.json`は、このレッスンのための例です。Webで提供するサービス（アプリを配らない）を前提にしています。

| 判定 | ライセンス（例） | すること |
|---|---|---|
| allowed | MIT、BSD、Apache-2.0、ISC、PSF-2.0 | 使ってよい。著作権の表示などの条件は守る |
| review | MPL-2.0、LGPL | 使い方を担当者に確かめる |
| forbidden | GPL、AGPL | 原則として使わない |
| unknown | 分からない・決まりにない | 人が確かめるまで使わない |

AGPL-3.0の第13条は、プログラムを**書きかえて**、ネットワーク越しに使わせる場合の決まりです。そのときは、利用者がソースコードを受け取れる機会を提供する必要があります。Webのサービスでは、このような条件が問題になりやすいため、決まりで原則禁止にしている会社が多いです。

!!! info "現場では"

    ライブラリ以外にも、確かめるものがあります。画像・アイコン・フォント（それぞれのライセンス）、外部のAPIや地図・決済などのサービス（利用規約。使ってよい用途、表示の決まり、データの扱い）、生成AIで作ったもの（使ったサービスの規約）です。公開の前のチェックリストに入れておきます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ライセンス（License） | ソフトウェアなどを使うときの条件 |
| <span class="term-star">★</span>SPDX | ライセンスの名前と組み合わせを、決まった書き方で表す仕組み |
| <span class="term-star">★</span>利用規約（Terms of Service） | サービスを使うときの決まり |
| ☆パーミッシブ（Permissive）ライセンス | MIT・BSDなど、条件が少なく、自由に使えるライセンス |
| ☆コピーレフト（Copyleft） | 書きかえたものや組み合わせたものにも、同じ条件を求める考え方（GPL・AGPLなど） |
| ☆デュアルライセンス（Dual license） | 2つのライセンスから選べるようにしたもの（例：AGPLか、有料の商用ライセンス） |

!!! question "考えてみよう　`I01-SEC-004-Q1`"

    山田さんは「無料でダウンロードできるので、使っていいですよね？」と言いました。

    - 「無料で手に入る」と「自由に使ってよい」は、どう違いますか。
    - `packaging`は`Apache-2.0 OR BSD-2-Clause`です。会社の決まりでは、どう判定しますか。`MIT AND LGPL-3.0-only`ならどうですか。

## 自分で書いてみよう　`I01-SEC-004-H1`

ライセンスの一覧を作る道具と、人が確かめた結果の記録を作ります。

```mermaid
flowchart TD
  D["deps.json・candidates.json"] --> L["license_of<br>reviewed → expression → license → classifier"]
  RV["reviewed.json<br>人が確かめた結果"] --> L
  L --> V["verdict<br>OR はよいほう・AND は厳しいほう"]
  P["policy.json"] --> V
  V --> R["report<br>厳しい順の一覧"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`license_check.py`に、使っているパッケージのライセンスを調べ、使ってよいかを判定する関数を書きます。

- `license_of`：パッケージの情報から、ライセンスを`MIT`のようなSPDXの書き方で取り出す
- `verdict`：会社の決まりと比べて、`allowed`・`review`・`forbidden`・`unknown`のどれかにする。`MIT OR Apache-2.0`のような書き方も判定する
- `report`：全部のパッケージを判定し、厳しい順に並べる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 集合をまとめて、1つだけ取り出す | `license_of`で、`classifiers`を置きかえた結果がちょうど1つかを調べ、それを取り出す |
| 2 | いちばん厳しいものを選ぶ・並べる | `verdict`で`AND`のいちばん厳しいものを選び、`report`で厳しい順に並べる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 集合をまとめて、1つだけ取り出す

**目的：** 古いパッケージは、ライセンスを`License :: OSI Approved :: MIT License`のような`classifiers`で書いています。`license_of`は、これを`classifier_map`で`MIT`のような書き方に置きかえます。置きかえた結果がちょうど1つのときだけ、それを使います。

`set(リスト) | set(リスト)`は、両方を合わせた集合です（初級10章03）。集合の内包表記で置きかえた結果が1つだけなら、`pop()`でその1つを取り出せます。

```pycon
>>> cmap = {"License :: OSI Approved :: MIT License": "MIT"}
>>> classifiers = ["License :: OSI Approved :: MIT License", "Programming Language :: Python"]
>>> mapped = {cmap[c] for c in classifiers if c in cmap}
>>> mapped
{'MIT'}
>>> len(mapped)
1
>>> mapped.pop()
'MIT'
```

| 行 | すること |
|---|---|
| `{cmap[c] for c in classifiers if c in cmap}` | `classifier_map`にある`classifiers`だけを置きかえて、集合にする |
| `len(mapped)` | 1つだけ。ちがうライセンスが2つ以上あれば、どれか決められない |
| `mapped.pop()` | 集合の、ただ1つの中身を取り出す（`license_of`） |

#### 2. いちばん厳しいものを選ぶ・並べる

**目的：** `verdict`は、`A AND B`なら両方の条件を守る必要があるので、厳しいほうの判定にします。`A OR B`ならどちらかを選べるので、よいほうにします。`report`は、判定の厳しい順、同じなら名前の順に並べます。

`max(リスト, key=関数)`は、関数の結果がいちばん大きい要素を返します。`RANK.get`は、「判定 → 数」を返す関数として渡せます。並べかえの`key`でタプルを返すと、1つめで並べ、同じなら2つめで並べます。`-`を付けると、大きい順になります。

```pycon
>>> RANK = {"allowed": 0, "review": 1, "unknown": 2, "forbidden": 3}
>>> max(["allowed", "forbidden", "review"], key=RANK.get)
'forbidden'
>>> rows = [{"name": "b", "verdict": "allowed"}, {"name": "A", "verdict": "review"}, {"name": "a", "verdict": "allowed"}]
>>> [r["name"] for r in sorted(rows, key=lambda r: (-RANK[r["verdict"]], r["name"].lower()))]
['A', 'a', 'b']
>>> "MIT OR Apache-2.0 AND GPL-3.0".split(" OR ")
['MIT', 'Apache-2.0 AND GPL-3.0']
```

| 行 | すること |
|---|---|
| `max([...], key=RANK.get)` | 判定を数にして、いちばん大きい（厳しい）ものを選ぶ（`verdict`の`AND`）。`OR`のときは`min`でよいほうを選ぶ |
| `sorted(rows, key=lambda r: (-RANK[…], r["name"].lower()))` | 厳しい順（マイナスで大きい順）、同じなら名前の小文字の順（`report`） |
| `….split(" OR ")` | まず`OR`で選択肢に分ける。各選択肢は、さらに`AND`で分ける |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `11-sec/04-license/license_check.py`
- `11-sec/04-license/reviewed.json`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 11-sec/04-license/license_check.py 11-sec/04-license/reviewed.json
```

<!-- design:11-sec/04-license/license_check.py -->
**`11-sec/04-license/license_check.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。`json`・`sys`・`Path`を使います。
2. `RANK = {"allowed": 0, "review": 1, "unknown": 2, "forbidden": 3}`を書きます。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `license_of(dep, policy, reviewed=None)` | SPDXの書き方で返す。順に、(0) `reviewed`に名前があればその`license`、(1) `license_expression`、(2) `license`が決まりにある識別子そのものならそれ、(3) `classifiers`を`classifier_map`で置きかえた結果がちょうど1つならそれ。どれでもなければ`"UNKNOWN"` |
    | `verdict(expression, policy)` | 識別子1つなら、決まりの`allowed`・`review`・`forbidden`のどれにあるかで判定し、どこにもなければ`"unknown"`。`" OR "`で分けた選択肢のうち、いちばんよいもの。各選択肢は`" AND "`で分けて、いちばん厳しいもの。かっこがあれば`"unknown"` |
    | `report(deps, policy, reviewed=None)` | `name`・`version`・`license`・`verdict`の辞書のリストを、厳しい順（同じなら、名前の大文字・小文字を区別しない順）に返す |

4. `if __name__ == "__main__":`の中で、`policy.json`と（あれば）`reviewed.json`を読み、引数のファイルを全部まとめて一覧を表示します。`allowed`でないものが1つでもあれば`sys.exit(1)`で終わります。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="11-sec/04-license/license_check.py（ファイル全体の形）"
"""依存ライブラリのライセンスを、会社の決まり（policy.json）と照らし合わせる。"""

import json
import sys
from pathlib import Path

RANK = {"allowed": 0, "review": 1, "unknown": 2, "forbidden": 3}


def known_ids(policy: dict) -> set[str]:
    ...  # 自分で書く


def license_of(dep: dict, policy: dict, reviewed: dict | None = None) -> str:
    """ライセンスを SPDX の書き方で返す。分からなければ "UNKNOWN"。"""
    ...  # 自分で書く


def verdict_of_id(license_id: str, policy: dict) -> str:
    ...  # 自分で書く


def verdict(expression: str, policy: dict) -> str:
    """SPDX の式（OR・AND。かっこは使わない）を判定する。"""
    ...  # 自分で書く


def report(deps: list[dict], policy: dict, reviewed: dict | None = None) -> list[dict]:
    """名前・版・ライセンス・判定の一覧を、厳しい順（同じなら名前の順）に返す。"""
    ...  # 自分で書く


if __name__ == "__main__":
    policy = json.loads(Path("policy.json").read_text(encoding="utf-8"))
    deps = [d for path in sys.argv[1:] for d in json.loads(Path(path).read_text(encoding="utf-8"))]
    reviewed_path = Path("reviewed.json")
    reviewed = json.loads(reviewed_path.read_text(encoding="utf-8")) if reviewed_path.exists() else {}
    rows = report(deps, policy, reviewed)
    for r in rows:
        print(f"{r['verdict']:9} {r['name']:18} {r['version']:8} {r['license']}")
    sys.exit(1 if any(r["verdict"] != "allowed" for r in rows) else 0)
```

**書き方のヒント**

- いちばん厳しいものは`max(判定のリスト, key=RANK.get)`で選べる
- 並べかえは`sorted(rows, key=lambda r: (-RANK[r["verdict"]], r["name"].lower()))`
<!-- /design -->

<!-- design:11-sec/04-license/reviewed.json -->
**`11-sec/04-license/reviewed.json`の設計**

Jinja2のLICENSEのファイルを、上の「メタデータは、そろっていない」のコマンドで読み、どのBSDかを確かめて、記録します。

```json
{
  "Jinja2": {
    "license": "（SPDXの識別子）",
    "checked_by": "（自分の名前）",
    "how": "（どのファイルを読み、何を見て判断したか）"
  }
}
```

**書き方のヒント**

- BSDライセンスは、条項（1.・2.・3.…）の数で種類が分かれる
- SPDXの一覧（`spdx.org/licenses`）で、識別子のつづりを確かめる
<!-- /design -->

```bash
cd 11-sec/04-license
python license_check.py deps.json candidates.json
```

```text
unknown   pymupdf            2.3      UNKNOWN
unknown   reportlab          5.1.3    UNKNOWN
review    certifi            2026.11.20 MPL-2.0
review    fpdf2              2.9.0    LGPL-3.0-only
allowed   alembic            1.20.1   MIT
allowed   annotated-types    0.8.0    MIT
...
allowed   uvicorn            0.58.0   BSD-3-Clause
```

Jinja2は、確かめた結果を使って`allowed`になりました。PDFの候補は、3つとも、そのままでは使えません。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-SEC-004-H1
```

```text
✅ 1 ライセンスを読み取る
✅ 2 式を判定する
✅ 3 人が確かめた結果を使う
✅ 4 一覧を厳しい順に並べる
✅ 5 確かめた記録

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-SEC-004-Q2`"

    北村さんが、pymupdfを調べたところ、次のように書かれていました。

    - PyPIのページ：`Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License`
    - GitHubのリポジトリの`COPYING`：GNU AFFERO GENERAL PUBLIC LICENSE Version 3
    - ソースファイルの先頭：`SPDX-License-Identifier: GPL-3.0-only`

    - 情報が食い違っているとき、どうしますか。だれに、何を確かめますか。
    - PDFの3つの候補（pymupdf・fpdf2・reportlab）について、それぞれ次に何をするかを決めてください。

## Claudeと答え合わせしよう

```text
I01-SEC-004-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 無料で手に入ることと、自由に使ってよいことは別。ライセンスを確かめてから使う
    - SPDXの書き方で一覧にし、会社の決まりと照らし合わせる。ORは選べる、ANDは両方
    - 道具で分からないものは、人が本文を読んで確かめ、だれがどう確かめたかを記録する
    - 迷ったら、会社の法務・ライセンスの担当者に確かめる。ライブラリ以外（画像・フォント・外部サービスの規約）も確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| Jinja2が`allowed`にならない | `reviewed.json`の名前が、`deps.json`と同じ`Jinja2`（大文字の`J`）か |
| `Apache-2.0 OR BSD-2-Clause`が`unknown`になる | `" OR "`で分けてから、1つずつ判定したか |
| `json.decoder.JSONDecodeError` | `reviewed.json`の最後の項目のあとに`,`がないか |
| 「一覧を厳しい順に並べる」で、名前の順が違う | `lower()`で、大文字・小文字を区別せずに並べたか |

!!! next "次のレベル"

    上級では、SBOM（ソフトウェア部品表）の作り方、間接的に使っているライブラリまで含めた調べ方、ライセンスの調査をCIに組み込む方法、オープンソースとして自分たちのコードを公開するときの決まりを学びます。
