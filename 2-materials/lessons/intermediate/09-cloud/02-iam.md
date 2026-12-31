---
id: I01-CLOUD-002
title: IAMと最小権限
level: 中級
area: クラウド
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "AWS IAM User Guide：Policy evaluation logic"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic_policy-eval-denyallow.html"
  - title: "AWS IAM User Guide：IAM JSON policy elements: Action"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_action.html"
  - title: "AWS IAM User Guide：IAM JSON policy elements: Resource"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_resource.html"
  - title: "AWS IAM User Guide：Security best practices in IAM（最小権限）"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html"
---

# IAMと最小権限

## このページでできるようになること

- IAMのポリシー（JSON）を読んで、だれに何が許されているかを説明できる
- 「明示的な拒否」「許可」「暗黙の拒否」の順番で、操作が許されるかを判定できる
- 必要な操作とリソースだけを許す、最小権限のポリシーを書ける
- 権限が広すぎるポリシーの危険を、具体的な操作で示してレビューできる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `09-cloud/02-iam/policies/app_policy.json` | 最初からある（山田さんが書いたポリシー） |
| `09-cloud/02-iam/policies/guardrail.json` | 最初からある（会社の決まりのポリシー） |
| `09-cloud/02-iam/try_policy.py` | 最初からある（ポリシーで操作が許されるかを一覧にする） |
| `09-cloud/02-iam/iam_eval.py` | 自分で作る（`I01-CLOUD-002-H1`） |
| `09-cloud/02-iam/policies/app_policy_least.json` | 自分で作る（`I01-CLOUD-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    09章の最初に描いた自分の構成図（`09-cloud/01-vpc/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の予約APIからS3への矢印の「権限」です
    - 図の矢印に、許す3つの操作（写真を読む・日報を書く・日報の一覧を見る）を書きこもう

## 案件の場面

!!! case "セキュリティ点検の指摘　予約APIのサーバーの権限が広すぎる"

    **佐倉さんより：**
    お客さまの会社の情報システム担当から、点検の結果が届きました。「予約APIのサーバーに付けたIAMロールが、S3のすべてを操作できる。給与の表やお客さまの名簿まで読める」とのことです。
    予約APIがS3でしていることは、次の3つだけのはずです。

    1. メニューの写真を読む（`komorebi-menu`の`images/`の中）
    2. 毎日の売上の日報を書く（`komorebi-reports`の`daily/`の中）
    3. 日報の一覧を見る（`komorebi-reports`）

    **北村さん：** 「動けばいい」で`s3:*`にしたんだね。もし予約APIが乗っ取られたら、その権限が全部、攻撃した人のものになる。必要なことだけを許すポリシーに直そう。まず、ポリシーがどう判定されるかを、自分で書いて確かめよう。

!!! info "初級の復習"

    クラウドのアカウントと権限の基本は、初級の「[実際のクラウドを安全に触ってみよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/09-cloud/03-try-cloud/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    IAMのポリシーは、スタッフに渡す**鍵束とルールの紙**です。
    山田さんのポリシーは、アルバイトの人に、**ビルの全部の部屋の合鍵**を渡したようなものです。仕事に要るのは、倉庫（メニューの写真）と、日報を入れる棚だけなのに、金庫室（お客さまの名簿）も、社長室（給与の表）も開けられます。鍵束を落としたら、拾った人も全部の部屋に入れます。
    最小権限は、「倉庫の鍵と、日報の棚の鍵だけ」を渡すことです。会社の決まり（ガードレール）として、「金庫室には、だれであっても入れない」と書いた紙は、どんな鍵より強く効きます。

    **例えが合わないところ：** 本物の鍵束は、持っていない鍵の部屋には入れないだけです。IAMでは、何も書いていないことは「許されていない」（暗黙の拒否）と扱われ、さらに「入ってはいけない」と書いた紙（明示的な拒否）は、合鍵を持っていても必ず勝ちます。

```mermaid
flowchart TD
  R["リクエスト<br>s3:GetObject<br>komorebi-customers/list.csv"] --> D{"当てはまる Deny が<br>1つでもある？"}
  D -->|"ある"| ED["ExplicitDeny<br>（明示的な拒否）"]
  D -->|"ない"| A{"当てはまる Allow が<br>1つでもある？"}
  A -->|"ある"| AL["Allow"]
  A -->|"ない"| ID["ImplicitDeny<br>（暗黙の拒否）"]
```

## 仕組みを知ろう

### ポリシーの形

```json title="一般形"
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "文の名前",
      "Effect": "Allow か Deny",
      "Action": "サービス:操作",
      "Resource": "対象のARN"
    },
    {
      "Effect": "Allow か Deny",
      "Action": ["サービス:操作", "サービス:操作"],
      "Resource": ["対象のARN", "対象のARN"]
    }
  ]
}
```

`Statement`は、文（`{ }`）のリストです。`Action`と`Resource`は、1つなら文字、いくつもならリストで書きます。`Sid`は、なくてもかまいません。`Version`は、いつも`"2012-10-17"`（ポリシーの書き方の版）です。たとえば、次のようになります。

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::komorebi-menu/images/*"
    }
  ]
}
```

| 項目 | 意味 |
|---|---|
| `Effect` | `Allow`（許す）か`Deny`（拒否する） |
| `Action` | 操作の名前。`サービス:操作`。大文字・小文字は区別しない |
| `Resource` | 操作の対象を表すARN（AWSのリソースの名前）。大文字・小文字を区別する |

`*`は何文字にでも、`?`は1文字に当てはまります。`s3:Get*`は、`s3:GetObject`と`s3:GetBucketPolicy`の両方に当てはまります。

### バケットとオブジェクトのARN

S3では、操作によって、対象が**バケット**か、バケットの中の**オブジェクト**（ファイル）かが決まっています。

| 操作 | 対象 | Resourceの書き方 |
|---|---|---|
| `s3:ListBucket`（一覧を見る） | バケット | `arn:aws:s3:::komorebi-reports` |
| `s3:GetObject`・`s3:PutObject` | オブジェクト | `arn:aws:s3:::komorebi-reports/daily/*` |

`arn:aws:s3:::komorebi-reports/*`と書いても、バケットそのもの（`/`のないARN）には当てはまりません。「一覧が見られない」のは、よくあるつまずきです。

### 判定の順番

AWSは、リクエストに当てはまるポリシーを全部集めて、上の図の順番で判定します。

1. 当てはまる`Deny`が1つでもあれば、**拒否**（`Allow`があっても負ける）
2. なければ、当てはまる`Allow`が1つでもあれば、**許可**
3. どちらもなければ、**拒否**（何も書いていなければ許されない）

このレッスンでは、ユーザーやロールに付けるポリシーの`Effect`・`Action`・`Resource`だけを扱います。本物のAWSには、条件（`Condition`）やリソースに付けるポリシー、組織全体の決まりなどもあり、判定はもっと複雑です。

!!! info "現場では"

    最初から完璧な最小権限を書くのは難しいので、現場では、IAM Access Analyzerなどの道具で「実際に使われた操作」を調べて、使っていない権限を削ります。また、ポリシーを変えるときは、ここで作るような「許されるべき操作・許されてはいけない操作」の一覧で、変更の前後を確かめます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>IAM（Identity and Access Management） | だれが、どのリソースに、何をしてよいかを管理する仕組み |
| <span class="term-star">★</span>ポリシー（Policy） | 許す操作・拒否する操作を書いたJSONの文書 |
| <span class="term-star">★</span>最小権限（Least privilege） | 仕事に必要な操作とリソースだけを許すこと |
| <span class="term-star">★</span>明示的な拒否 / 暗黙の拒否 | `Deny`と書いたことによる拒否 / 何も許していないことによる拒否 |
| ☆ARN（Amazon Resource Name） | AWSのリソースを1つに決める名前 |
| ☆IAMロール | サーバーやプログラムに、一時的な権限を渡すための仕組み |

!!! question "考えてみよう　`I01-CLOUD-002-Q1`"

    `policies/app_policy.json`と`policies/guardrail.json`を読んでください（まだ実行しません）。

    - 山田さんのポリシーだけを付けたとき、「お客さまの名簿を読む」（`s3:GetObject`、`komorebi-customers/list.csv`）は許されますか。
    - 2つのポリシーを一緒に付けたときは、どうなりますか。
    - どちらの場合も、「新しいユーザーを作る」（`iam:CreateUser`）は許されません。それはなぜですか。

## 自分で書いてみよう　`I01-CLOUD-002-H1`

まず、ポリシーを判定する仕組みを書き、それを使って、山田さんのポリシーを点検し、最小権限のポリシーを作ります。

```mermaid
flowchart TD
  M["matches(パターン, 値)<br>* と ? を当てはめる"] --> S["文（Statement）が<br>操作とリソースに当てはまるか"]
  S --> E["evaluate(ポリシー, 操作, リソース)<br>Deny → Allow → ImplicitDeny"]
  E --> T["try_policy.py で<br>山田さんのポリシーを点検"]
  T --> L["app_policy_least.json を書く"]
  L --> T2["try_policy.py で確かめる"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`iam_eval.py`に、IAMのポリシーを読んで、その操作が許されるかを判定する関数を書きます。

- `matches`：`s3:Get*`のようなワイルドカード（`*`・`?`）が、`s3:GetObject`の全体に当てはまるか
- `as_list`：`Action`や`Resource`を、いつもリストにそろえる
- `statement_applies`：ポリシーの1つの文が、その操作とリソースに当てはまるか
- `evaluate`：全部の文を調べ、明示的な拒否・許可・暗黙の拒否のどれかを返す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | ワイルドカードを正規表現にする | `matches`で、`s3:Get*`を正規表現に直す |
| 2 | 全体に当てはまるか | `matches`で、`value`の全体に当てはまるかを調べる。`ignore_case=True`なら大文字・小文字を区別しない |
| 3 | 1つでもリストでも受け取る | `as_list`。`statement_applies`で、`Action`・`Resource`をリストにそろえてから調べる |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. ワイルドカードを正規表現にする

**目的：** ポリシーの`s3:Get*`の`*`は「何文字でも」という意味です。`matches`は、これを正規表現に直して比べます。ただし、`s3:GetObject`の`:`や、リソースの名前の`.`は、ただの文字として比べる必要があります。

`re.escape(文字)`は、`.`や`*`などの、正規表現で特別な文字の前に`\`を付けて、ただの文字にします。そのあとで`\*`を`.*`（何文字でも）に置きかえると、`*`だけをワイルドカードにできます。

```pycon
>>> import re
>>> re.escape("s3:Get*")
's3:Get\\*'
>>> re.escape("s3:Get*").replace(r"\*", ".*")
's3:Get.*'
```

| 行 | すること |
|---|---|
| `re.escape("s3:Get*")` | `*`の前に`\`を付けて、ただの文字にする（表示では`\\`と2つに見える） |
| `.replace(r"\*", ".*")` | `\*`だけを`.*`（何文字でも）に置きかえる。`?`も同じように`.`（1文字）にする |

#### 2. 全体に当てはまるか

**目的：** `s3:Get`は`s3:GetObject`の先頭には合いますが、全体には合いません。`matches`は、全体に当てはまるときだけ`True`にします。また、`Action`は大文字・小文字を区別しないので、その指定のしかたも試します。

`re.fullmatch(正規表現, 文字)`は、文字の**全体**が合うときだけ、結果を返します（合わなければ`None`）。`re.IGNORECASE`を渡すと、大文字・小文字を区別しません。

```pycon
>>> print(re.fullmatch(r"s3:Get.*", "s3:GetObject"))
<re.Match object; span=(0, 12), match='s3:GetObject'>
>>> print(re.fullmatch(r"s3:Get", "s3:GetObject"))
None
>>> print(re.fullmatch(r"s3:get.*", "s3:GetObject"))
None
>>> re.fullmatch(r"s3:get.*", "s3:GetObject", re.IGNORECASE) is not None
True
```

| 行 | すること |
|---|---|
| `re.fullmatch(r"s3:Get.*", "s3:GetObject")` | 全体が合うので、結果が返る |
| `re.fullmatch(r"s3:Get", "s3:GetObject")` | 先頭しか合わないので`None` |
| `re.fullmatch(r"s3:get.*", "s3:GetObject")` | 大文字・小文字がちがうので`None` |
| `…, re.IGNORECASE) is not None` | 大文字・小文字を区別しなければ合う（`matches`の`ignore_case=True`） |

#### 3. 1つでもリストでも受け取る

**目的：** ポリシーの`Action`は、`"s3:GetObject"`のように文字1つのことも、リストのこともあります。`as_list`でいつもリストにそろえれば、`statement_applies`は`for`で回すだけで済みます。

ポリシーの`Action`は、文字1つのことも、リストのこともあります。`isinstance`（03章04）で調べて、いつもリストにそろえると、あとの処理が1通りで済みます。

```pycon
>>> def as_list(value):
...     if isinstance(value, list):
...         return value
...     return [value]
...
>>> as_list("s3:GetObject")
['s3:GetObject']
>>> as_list(["s3:GetObject", "s3:PutObject"])
['s3:GetObject', 's3:PutObject']
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `09-cloud/02-iam/iam_eval.py`
- `09-cloud/02-iam/policies/app_policy_least.json`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 09-cloud/02-iam/iam_eval.py 09-cloud/02-iam/policies/app_policy_least.json
```

<!-- design:09-cloud/02-iam/iam_eval.py -->
**`09-cloud/02-iam/iam_eval.py`の設計**

1. ファイルの最初に、何をするファイルかと、「`Effect`・`Action`・`Resource`だけを扱う、簡単にしたもの」であることを書きます（docstring）。
2. `import json`、`import re`、`from pathlib import Path`を書きます。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `matches(pattern, value, ignore_case=False)` | `pattern`（`*`は何文字でも、`?`は1文字）が`value`の**全体**に当てはまれば`True`。`ignore_case=True`なら大文字・小文字を区別しない。`*`と`?`以外の文字（`.`など）は、その文字そのものとして比べる |
    | `as_list(value)` | リストならそのまま、文字列なら`[value]`を返す（`Action`や`Resource`は、文字列でもリストでもよいため） |
    | `statement_applies(statement, action, resource)` | 文の`Action`のどれかが`action`に当てはまり（大文字・小文字を区別しない）、かつ`Resource`のどれかが`resource`に当てはまれば`True` |
    | `evaluate(policies, action, resource)` | ポリシーのリストのすべての文を調べ、上の図の順番で`"ExplicitDeny"`・`"Allow"`・`"ImplicitDeny"`のどれかを返す |
    | `load_policy(path)` | JSONのファイルを読んで、辞書を返す |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="09-cloud/02-iam/iam_eval.py（ファイル全体の形）"
"""IAMのポリシーで、操作が許されるかを判定する（AWSの決まりを簡単にしたもの）。"""

import json
import re
from pathlib import Path


def matches(pattern: str, value: str, ignore_case: bool = False) -> bool:
    """pattern（* は何文字でも、? は1文字）が value 全体に当てはまるなら True。"""
    ...  # 自分で書く


def as_list(value) -> list:
    ...  # 自分で書く


def statement_applies(statement: dict, action: str, resource: str) -> bool:
    """文（Statement）が、この操作とリソースに当てはまるなら True。Action は大文字・小文字を区別しない。"""
    ...  # 自分で書く


def evaluate(policies: list[dict], action: str, resource: str) -> str:
    """"ExplicitDeny"・"Allow"・"ImplicitDeny" のどれかを返す。"""
    ...  # 自分で書く


def load_policy(path) -> dict:
    ...  # 自分で書く
```

**書き方のヒント**

- `re.escape(pattern)`で、`.`などの特別な文字をただの文字にしてから、`\*`を`.*`に、`\?`を`.`に置きかえると、正規表現が作れる
- 全体に当てはまるかは`re.fullmatch(正規表現, value, flags)`。大文字・小文字を区別しないなら`flags=re.IGNORECASE`
- ポリシーの`Statement`も、1つの辞書のこともある。`as_list`を使う
<!-- /design -->

書けたら、山田さんのポリシーを点検します。

```bash
cd 09-cloud/02-iam
python try_policy.py policies/app_policy.json
```

```text
Allow         メニューの写真を読む（s3:GetObject）
Allow         日報を書く（s3:PutObject）
Allow         日報の一覧を見る（s3:ListBucket）
Allow         日報を消す（s3:DeleteObject）
Allow         給与の表を読む（s3:GetObject）
Allow         お客さまの名簿を読む（s3:GetObject）
Allow         メニューのバケットごと消す（s3:DeleteBucket）
ImplicitDeny  新しいユーザーを作る（iam:CreateUser）
```

点検の指摘どおり、給与の表も名簿も読めます。会社の決まりを一緒に付けると、どうなるかも見てみましょう。

```bash
python try_policy.py policies/app_policy.json policies/guardrail.json
```

```text
...
Allow         給与の表を読む（s3:GetObject）
ExplicitDeny  お客さまの名簿を読む（s3:GetObject）
ExplicitDeny  メニューのバケットごと消す（s3:DeleteBucket）
...
```

名簿とバケットの削除は、明示的な拒否で止まりました。でも、給与の表はまだ読めます。会社の決まりだけでは足りないので、山田さんのポリシーそのものを直します。

<!-- design:09-cloud/02-iam/policies/app_policy_least.json -->
**`09-cloud/02-iam/policies/app_policy_least.json`の設計**

佐倉さんの3つの操作だけを許すポリシーを、**自分で考えて**書きます。

| 決まり | 例 |
|---|---|
| 操作ごとに文を分け、`Sid`（文の名前）を付ける | `"Sid": "ReadMenuImages"` |
| `Action`に`*`を使わず、操作を1つずつ書く | `s3:GetObject` |
| `Resource`は、バケットやフォルダまで絞る。`"*"`だけを書かない | `arn:aws:s3:::komorebi-menu/images/*` |
| 一覧（`s3:ListBucket`）の対象は、バケットのARN | `arn:aws:s3:::komorebi-reports` |
<!-- /design -->

書けたら、点検します。

```bash
python try_policy.py policies/app_policy_least.json
```

上の3つだけが`Allow`、残りがすべて`ImplicitDeny`になれば成功です。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CLOUD-002-H1
```

```text
✅ 1 ワイルドカードの当てはめ
✅ 2 許可と暗黙の拒否
✅ 3 明示的な拒否がいちばん強い
✅ 4 必要な操作だけを許す
✅ 5 広すぎる書き方をしない

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-CLOUD-002-Q2`"

    最小権限のポリシーにしたあと、山田さんが言いました。

    > 「権限を絞ると、新しい機能を作るたびに『権限が足りない』エラーが出て、開発が遅くなりますよね。開発中は`s3:*`にしておいて、本番に出すときに絞ればいいのでは？」

    - この考えの、危ないところは何ですか。
    - 開発の速さと安全を両立するには、どうすればよいと思いますか。

## Claudeと答え合わせしよう

```text
I01-CLOUD-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 判定は「明示的な拒否 → 許可 → 暗黙の拒否」。何も書いていなければ許されず、`Deny`は必ず勝つ
    - 必要な操作とリソースだけを許す。`Action`や`Resource`に`*`だけを書かない
    - 乗っ取られたときに失うものは、付けた権限の大きさで決まる
    - 「許されるべき操作・許されてはいけない操作」の一覧で、ポリシーを確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 「日報の一覧を見る」が許されない | `s3:ListBucket`のResourceが、`/`のないバケットのARNか |
| `matches("arn:aws:s3:::menu.v1/*", "arn:aws:s3:::menuxv1/a.jpg")`が`True`になる | `re.escape`で、`.`をただの文字にしたか |
| `json.decoder.JSONDecodeError` | JSONの最後の要素のあとに`,`を付けていないか。`'`ではなく`"`を使っているか |
| `TypeError: string indices must be integers` | `Statement`や`Action`が文字列のときに、`as_list`を通しているか |

!!! next "次のレベル"

    上級では、`Condition`（接続元やタグで絞る）、リソースベースのポリシー、組織全体の決まり（SCP）、一時的な権限（ロールの引き受け）を含めた判定と、権限の見直しの進め方を学びます。
