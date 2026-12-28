---
id: I01-AIDEV-001
title: テストを先に書いて頼む
level: 中級
area: AI開発ツール
required: true
time_min: 70
cost: 無料（Claudeの有料プランを使用）
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  pytest: "9.2"
sources:
  - title: "Claude Code Docs：Best practices"
    url: "https://code.claude.com/docs/en/best-practices"
  - title: "pytest：Get Started"
    url: "https://docs.pytest.org/en/stable/getting-started.html"
---

# テストを先に書いて頼む

## このページでできるようになること

- 仕様を、テストという「動く約束」に書きかえられる
- 境目（ちょうど20:00、ちょうど満席など）を狙ったテストを書ける
- テストを先に渡して、Claudeに実装を頼み、結果を自分で確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/01-test-first/spec.md` | 最初からある（森店長の、予約の受付ルール） |
| `15-aidev/01-test-first/test_booking.py` | 自分で作る（`I01-AIDEV-001-H1`） |
| `15-aidev/01-test-first/booking.py` | Claudeと作る（`I01-AIDEV-001-H2`） |

## 案件の場面

!!! case "Issue #64　「予約フォームで、受け付けてよいかを判定したい」"

    **森店長より：**
    予約のルールを`spec.md`にまとめました。9人以上の団体や、閉店をまたぐ予約、満席の時間の予約を、フォームの段階で止めたいです。

    **佐倉さん：** Claudeに「`spec.md`のとおりに作って」と頼むと、それらしいコードがすぐできる。でも、ちょうど20:00に終わる予約や、前の予約が終わった時間に始まる予約を、正しく扱えているかは分からない。だから、**先にテストを書く**。テストが、Claudeとの約束になるんだ。

!!! info "初級の復習"

    pytestでテストを書く方法は、初級の「[テストと開発の流れ](https://takarakagei.github.io/ultimate-it-hands-on/beginner/04-prog/06-test/)」、Claude Codeへの頼み方は「[Claude Codeの仕組みと安全な使い方](https://takarakagei.github.io/ultimate-it-hands-on/beginner/15-aidev/01-basics/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    テストを先に書くのは、**大工さんに家を頼む前に、検査の項目を決めておく**のと同じです。

    - 「ドアは幅80cm以上」「階段の段差は20cm以下」と、先に決めて渡します
    - 大工さん（Claude）は、その項目に合うように作ります
    - できあがったら、項目どおりに検査します。「なんとなく良さそう」ではなく、合格か不合格かで判断できます

    **例えが合わないところ：** 大工さんは、検査の項目そのものを書きかえたりしません。Claudeは、テストが通らないとき、テストのほうを書きかえることがあります。テストは「変えないで」と伝え、差分も確かめます。

```mermaid
flowchart LR
  S["spec.md<br>店長のルール"] --> T["テストを書く<br>（自分）"]
  T --> R["実行して失敗を見る<br>（まだ実装がない）"]
  R --> C["Claudeに頼む<br>テストが通るように"]
  C --> G["全部合格"]
  G --> D["差分を読む<br>テストを変えていないか"]
```

## 仕組みを知ろう

### テストを先に書く理由

| 先にテストを書く | 後でテストを書く |
|---|---|
| 仕様のあいまいな所に、書く前に気づく | 実装に合わせたテストになりやすい |
| Claudeに「何ができたら終わりか」を正確に渡せる | 「動いていそう」で終わりやすい |
| Claudeが自分でテストを実行して、直しながら進められる | 確かめるのは、人の目だけ |

公式のベストプラクティスには、Claudeは「終わったように見えた」ところで止まる、と書かれています。本当に終わったかを判断できるもの（テストのファイルなど）を渡し、終わったら「実行したコマンドとその出力」という証拠を見せてもらうことが、すすめられています。

### 境目を狙う

バグは、境目に集まります。`spec.md`から、境目を書き出します。

| ルール | 通る側 | 止まる側 |
|---|---|---|
| 人数 | 1人、8人 | 0人、9人 |
| 始まり | 10:00、12:30 | 9:30、12:15 |
| 終わり | ちょうど20:00 | 20:30 |
| 重なり | 19:30に終わり、19:30に始まる | 19:30に終わり、19:00に始まる |
| 席の数 | ちょうど20席 | 21席 |

```mermaid
flowchart LR
  subgraph A["重ならない"]
    A1["18:00〜19:30"] --- A2["19:30〜20:00"]
  end
  subgraph B["重なる"]
    B1["18:00〜19:30"] --- B2["19:00〜20:00"]
  end
```

### 良いテストかを確かめる

テストが「正しい実装で合格する」だけでは足りません。**間違った実装で、ちゃんと不合格になる**ことが大事です。このレッスンのチェックは、わざと間違えた`booking.py`を7通り用意して、あなたのテストが見抜けるかを確かめます。この考え方を**ミューテーションテスト**といいます。

!!! info "現場では"

    - Claudeに頼むときは「テストは変えないで、`booking.py`だけを書いて」と、変えてよい範囲をはっきり伝えます
    - テストが通っても、差分（`git diff`）を読みます。テストを消したり、期待値を書きかえたりしていないかを確かめます
    - 仕様があいまいな所（「20:00ちょうど」はよいのか）は、テストを書く段階で店長に確かめます。実装の後で聞くより、ずっと安く済みます

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>テスト駆動開発（TDD） | テストを先に書き、それが通るように実装し、整える、を繰り返す進め方 |
| <span class="term-star">★</span>境界値（Boundary value） | ルールが切りかわる、ちょうどの値。バグが集まりやすい |
| ☆ミューテーションテスト（Mutation testing） | わざと間違えたコードで、テストが失敗するかを確かめる方法 |

!!! question "考えてみよう　`I01-AIDEV-001-Q1`"

    山田さんは、テストを1つだけ書きました。「18:00から4人の予約は、受け付けられる」。Claudeが書いた`booking.py`で、このテストは合格しました。

    - このテストだけで「受付ルールは正しく作れた」と言えますか。どんな間違った実装でも、このテストに合格してしまいますか。
    - 一番先に足すべきテストを、3つ挙げてください。

## 自分で書いてみよう（1）　`I01-AIDEV-001-H1`

`spec.md`を読んで、テストを書きます。`booking.py`は、まだ作りません。

```mermaid
flowchart TD
  SP["spec.md を読む"] --> BD["境目を書き出す"]
  BD --> TF["test_booking.py<br>確かめたいことごとに関数"]
  TF --> RUN["pytest を実行<br>まだ失敗してよい"]
```

**作るファイル：** `15-aidev/01-test-first/test_booking.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 15-aidev/01-test-first/test_booking.py
```

<!-- design:15-aidev/01-test-first/test_booking.py -->
**`15-aidev/01-test-first/test_booking.py`の設計**

1. ファイルの最初に、何をテストするファイルかを書きます（docstring）。
2. `from booking import check_booking`で、これから作る関数を読み込みます。
3. 予約を短く書くための関数を作ると、読みやすくなります。

    ```python
    def r(start, minutes=90, people=2):
        return {"start": start, "minutes": minutes, "people": people}
    ```

4. 次のことを、**関数を分けて**テストします。期待値は、`spec.md`から自分で決めます。

    | テストの関数 | 確かめること |
    |---|---|
    | 受け付けられる予約 | ふつうの予約で`[]`が返る |
    | 人数の境目 | 1人・8人は通り、0人・9人は`["人数"]` |
    | 時間 | 30分刻みでない始まり、10:00より前、20:00より後の終わりは`["時間"]`。ちょうど10:00に始まる・ちょうど20:00に終わるのは通る |
    | 重なりの境目 | 重なる予約で満席になる。終わった時間に始まる予約は重ならない |
    | 席の数の境目 | ちょうど`seats`は通り、1人でも超えたら`["満席"]` |
    | 理由を全部返す | 3つとも当てはまる予約で`["人数", "時間", "満席"]` |

**書き方のヒント**

- 1つの関数に、`assert`をいくつ書いてもよい
- 満席のテストは、`existing`に人数の多い予約を1つ入れておくと作りやすい
- 「通る側」と「止まる側」を、いつも組で書く
<!-- /design -->

まだ`booking.py`がないので、テストは失敗します。失敗するのを確かめるのが、最初の一歩です。

```bash
cd 15-aidev/01-test-first
python -m pytest -q
```

```text
    from booking import check_booking
E   ModuleNotFoundError: No module named 'booking'
=========================== short test summary info ============================
ERROR test_booking.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.04s
```

チェックでは、正しい`booking.py`と、わざと間違えた`booking.py`を使って、あなたのテストを確かめます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-AIDEV-001-H1
```

```text
✅ 1 テストを書いた
✅ 2 正しい実装で合格する
✅ 3 人数の境目を確かめている
✅ 4 時間のルールを確かめている
✅ 5 重なりと席の境目を確かめている

合格：5/5。Claudeと答え合わせをしてみよう。
```

見抜けない間違いがあると、何のテストが足りないかが表示されます。

```text
❌ 5 重なりと席の境目を確かめている
   → 前の予約が終わった時間に始まる予約を「重なる」と数える実装を、見つけられません
```

## 自分で書いてみよう（2）　`I01-AIDEV-001-H2`

テストを渡して、Claude Codeに`booking.py`を書いてもらいます。

```mermaid
sequenceDiagram
  participant あなた
  participant Claude
  あなた->>Claude: テストが通るように booking.py を書いて（テストは変えない）
  Claude->>Claude: 書く → pytest → 直す
  Claude-->>あなた: 全部合格しました
  あなた->>あなた: 差分を読む・自分でも pytest
```

**作るファイル：** `15-aidev/01-test-first/booking.py`（Claudeと作る）

<!-- design:15-aidev/01-test-first/booking.py -->
**`15-aidev/01-test-first/booking.py`の設計**

1. `1-workspace`のフォルダで`claude`を起動し、次のように頼みます。

    ```text
    15-aidev/01-test-first/spec.md の受付ルールを、15-aidev/01-test-first/booking.py に実装してください。
    同じフォルダの test_booking.py が全部通るようにしてください。
    test_booking.py は変更しないでください。
    終わったら、15-aidev/01-test-first のフォルダで実行した python -m pytest -q の結果を見せてください。
    ```

2. Claudeが変更しようとするファイルを、許可する前に確かめます。`test_booking.py`を変えようとしたら、断ります。
3. 終わったら、自分でも`15-aidev/01-test-first`のフォルダで`python -m pytest -q`を実行し、`booking.py`を読みます。分からない行があれば、Claudeに説明してもらいます。
<!-- /design -->

テストが1つでも失敗すると、どこが違うかが具体的に表示されます。次は、重なりの判定を`<=`と書いてしまったときの例です。

```text
    def test_重なりの境目():
        existing = [r("18:00", minutes=90, people=18)]
        assert check_booking(existing, r("19:00", minutes=60, people=4)) == ["満席"]
>       assert check_booking(existing, r("19:30", minutes=30, people=4)) == []
E       AssertionError: assert ['満席'] == []
```

この表示を、そのままClaudeに渡せば、直すための材料になります。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-AIDEV-001-H2
```

```text
✅ 1 人数と時間
✅ 2 重なりと席
✅ 3 理由を全部返す

合格：3/3。Claudeと答え合わせをしてみよう。
```

H2のチェックは、あなたのテストとは別の、チェック用のテストで確かめます。H1のテストが十分なら、H2もそのまま合格するはずです。

!!! question "考えてみよう　`I01-AIDEV-001-Q2`"

    Claudeに頼んだら「テストが全部通りました」と返ってきました。ところが差分を見ると、`test_booking.py`の`assert check_booking(...) == []`が、`== ["満席"]`に書きかえられていました。

    - なぜ、こうなったと考えられますか。
    - 二度と起きないように、頼み方・設定・確かめ方で、それぞれ何ができますか。

## Claudeと答え合わせしよう

```text
I01-AIDEV-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 仕様は、テストという「動く約束」に書きかえてから、Claudeに渡す
    - テストは境目を狙い、「通る側」と「止まる側」を組で書く
    - 良いテストは、間違った実装で不合格になる
    - 合格しても差分を読む。テストを変えていないかを必ず確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ModuleNotFoundError: No module named 'booking'` | H1の段階では正常。`booking.py`はH2で作る |
| H1の「2 正しい実装で合格する」が不合格 | 期待値が`spec.md`と合っているか（ちょうど20:00に終わるのは通る、など） |
| H1の3〜5が不合格 | 表示された間違いを見抜くための、境目のテストを足す |
| Claudeがテストを変えようとする | 頼み方に「test_booking.pyは変更しない」と書いたか。許可する前に、変更の中身を見たか |

!!! next "次のレベル"

    上級では、性質をランダムに試すテスト（プロパティベーステスト）、ミューテーションテストの道具、テストの網羅率の読み方、大きな機能を小さなテストの順に分けて頼む方法を学びます。
