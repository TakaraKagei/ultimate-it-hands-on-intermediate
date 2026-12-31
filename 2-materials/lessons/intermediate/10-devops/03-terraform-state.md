---
id: I01-DEVOPS-003
title: Terraformの状態ファイル
level: 中級
area: DevOps
required: true
time_min: 95
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  terraform: "1.17.1"
  hashicorp/local: "2.9.1"
  hashicorp/random: "3.9.1"
sources:
  - title: "Terraform：State"
    url: "https://developer.hashicorp.com/terraform/language/state"
  - title: "Terraform：State locking"
    url: "https://developer.hashicorp.com/terraform/language/state/locking"
  - title: "Terraform：Manage sensitive data"
    url: "https://developer.hashicorp.com/terraform/language/manage-sensitive-data"
  - title: "Terraform：Dependency lock file"
    url: "https://developer.hashicorp.com/terraform/language/files/dependency-lock"
  - title: "Terraform：JSON output format"
    url: "https://developer.hashicorp.com/terraform/internals/json-format"
  - title: "github/gitignore：Terraform.gitignore"
    url: "https://github.com/github/gitignore/blob/main/Terraform.gitignore"
---

# Terraformの状態ファイル

## このページでできるようになること

- Terraformが、state（状態ファイル）で何を覚えているかを説明できる
- `plan`の結果から、作る・変える・作り直す・消すを読み分けられる
- stateに秘密が平文で入ることを知り、stateをGitに入れない理由を説明できる
- チームでstateを共有するときの決まり（置き場所・ロック）を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/03-terraform-state/infra/main.tf`、`main_v2.tf.txt` | 最初からある（動かしてみよう用） |
| `10-devops/03-terraform-state/samples/plan.json`、`state.json` | 最初からある（実際の`plan`と`state`を、JSONにしたもの） |
| `10-devops/03-terraform-state/tf_review.py` | 自分で作る（`I01-DEVOPS-003-H1`） |
| `10-devops/03-terraform-state/.gitignore` | 自分で作る（`I01-DEVOPS-003-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    10章の最初に描いた自分の構成図（`10-devops/01-pipeline/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のTerraformのstateの置き場所です
    - 図のstateに、鍵（暗号化・権限）とロックを書きこもう

## 案件の場面

!!! case "Issue #81　インフラをTerraformで、チームで管理する"

    **佐倉さんより：**
    09章で設計したネットワークや権限を、Terraformで作ることにしました。北村さんと山田さんの2人で触ります。

    **北村さん：** 前の案件で、こんなことがあったんだ。

    - だれかが`terraform.tfstate`をGitにコミットして、中にデータベースのパスワードが入っていた
    - 2人が同時に`apply`して、stateが壊れた
    - リソースの名前を変えただけなのに、データベースが作り直されそうになった

    **山田さん：** stateって、そもそも何なんですか？

    **北村さん：** まず手元で動かして、中身を見てみよう。それから、plan と state を読んで、危ないところを知らせる道具を作ろう。

!!! info "初級の復習"

    IaCとTerraformの書き方は、初級の「[IaCとTerraformを読もう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/10-devops/03-iac/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    `main.tf`は、お店の**備品の注文書**（こうあってほしい）です。stateは、店長が持っている**備品台帳**（実際に、何を、どの番号で買ったか）です。
    Terraformは、注文書と台帳を見比べて、「注文書にあって台帳にないもの → 買う」「台帳にあって注文書にないもの → 処分する」と決めます。これが`plan`です。
    台帳をなくすと、店にもうある備品を知らないので、**全部もう一度買おう**とします。台帳を2人が同時に書きかえると、ぐちゃぐちゃになります。だから台帳は、決まった場所に1冊だけ置き、書くときは**鍵をかけ**ます（ロック）。

    **例えが合わないところ：** 本物の台帳には、金庫の暗証番号は書きません。stateには、作ったパスワードなどの秘密が、そのまま書かれます。

```mermaid
flowchart LR
  TF["main.tf<br>こうあってほしい"] --> P{"plan<br>見比べる"}
  ST[("state<br>何を作ったか")] --> P
  REAL["本物のリソース<br>（refreshで確かめる）"] --> P
  P --> A["apply<br>作る・変える・消す"]
  A --> ST
```

## 仕組みを知ろう

### planの記号

| 記号 | JSONの`actions` | 意味 |
|---|---|---|
| `+` | `["create"]` | 作る |
| `~` | `["update"]` | その場で変える |
| `-/+`または`+/-` | `["delete", "create"]`または`["create", "delete"]` | **作り直す**（消してから作る、または作ってから消す） |
| `-` | `["delete"]` | 消す |

「作り直す」は、見落としやすいのに、いちばん危ないものです。データベースが作り直されると、中のデータは消えます。

### 名前を変えると、作り直しになる

stateは、リソースを**アドレス**（`local_file.menu`のような名前）で覚えています。`main.tf`で名前だけを変えると、Terraformは「`menu`は要らなくなり、`honten_menu`が新しく要る」と考えます。

```mermaid
flowchart TD
  R["resource の名前を<br>menu → honten_menu に変える"] --> N{"moved ブロックは？"}
  N -->|"ない"| D["menu を消して<br>honten_menu を作る"]
  N -->|"ある"| M["同じものとして引き継ぐ<br>（中身の変更がなければ何もしない）"]
```

`moved`ブロックを書くと、「名前が変わっただけ」と伝えられます。

```hcl title="一般形"
moved {
  from = 種類.前の名前
  to   = 種類.新しい名前
}
```

### stateに秘密が入る

Terraformで作ったパスワードは、画面には`(sensitive value)`と表示されますが、stateのファイルには**そのまま**書かれます。公式ドキュメントにも、手元のstateは平文のファイルで、秘密の値も入ると書かれています。

### チームでstateを使う

```mermaid
flowchart LR
  K["北村さん"] --> B[("共有の置き場所<br>（S3など）<br>暗号化・権限")]
  Y["山田さん"] --> B
  B --- L["ロック<br>書く人は1人だけ"]
```

| 決まり | 理由 |
|---|---|
| stateはGitに入れず、共有の置き場所（リモートのバックエンド）に置く | 秘密が入る。だれのstateが新しいか分からなくなる |
| 置き場所は、暗号化し、読める人を絞る | 秘密が入る（09章のIAM） |
| ロックを使う | 同時に書いて壊すのを防ぐ。stateを書く操作では、自動でロックがかかる |
| `.terraform.lock.hcl`はGitに入れる | プロバイダーの版を、チームでそろえる |

!!! info "現場では"

    `apply`は、手元ではなく、CI（10章の01）から動かすことが多いです。PRで`plan`の結果を表示してレビューし、mainに入ったら`apply`します。このレッスンで作る道具のように、「消えるリソースがあるplanは、明示しない限り止める」チェックを入れることもあります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>state（状態ファイル） | Terraformが、作ったリソースと、その属性を覚えておくファイル |
| <span class="term-star">★</span>plan | 設定とstate・本物を見比べて、何をするかを示したもの |
| <span class="term-star">★</span>ロック（State locking） | stateを書くあいだ、ほかの人が書けないようにすること |
| ☆リモートバックエンド | stateを、手元ではなく共有の場所（S3など）に置く仕組み |
| ☆ドリフト（Drift） | Terraformの外で、本物のリソースが変わってしまうこと |
| ☆moved ブロック | リソースの名前が変わったことを、Terraformに伝える書き方 |

!!! question "考えてみよう　`I01-DEVOPS-003-Q1`"

    北村さんの前の案件で起きた3つのこと（stateのコミット、同時の`apply`、名前の変更で作り直し）について、それぞれ、何が原因で、どうすれば防げたかを説明してください。

## 動かしてみよう（Terraformがある人）

ここは、Terraformを入れた人だけが試します（入れていなくても、このあとの演習はできます）。手元にファイルを作るだけで、クラウドには何も作らず、費用もかかりません。プロバイダーのダウンロードのため、`init`ではインターネットにつなぎます。

```bash title="一般形"
terraform state list                 # state が覚えているリソースのアドレスを一覧表示する
terraform state show アドレス        # そのリソースの属性を表示する（秘密の値は伏せられる）
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/10-devops/03-terraform-state/infra
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
terraform init
terraform apply
terraform state list
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
...
Outputs:

menu_path = "./out/honten-menu.txt"
```

```text
local_file.menu
```

`terraform.tfstate`ができました。中身を見ると、作ったファイルの属性が全部記録されています。次に、作ったファイルを**手で書きかえて**から、`plan`します。

```bash
echo "改ざん" > out/honten-menu.txt
terraform plan
```

```text
local_file.menu: Refreshing state... [id=ce2312b75fe1d70fad247d5c87cb0285f9782b2e]
...
  # local_file.menu will be created
...
Plan: 1 to add, 0 to change, 0 to destroy.
```

Terraformは、本物を確かめて（refresh）、注文書と違うことに気づき、元に戻そうとします（このプロバイダーは、中身が違うファイルを「なくなった」とみなして作り直します）。`terraform apply`で元に戻しておきます。

次に、`main.tf`を`main_v2.tf.txt`の内容に置きかえます。名前の変更（`moved`つき）、値段の変更、パスワードの追加をしています。

```bash
cp main_v2.tf.txt main.tf
terraform init
terraform plan
```

```text
  # local_file.honten_menu must be replaced
  # (moved from local_file.menu)
  # local_file.staff_note will be created
  # random_password.db will be created
Plan: 3 to add, 0 to change, 1 to destroy.
```

`moved`で名前は引き継がれましたが、中身（値段）が変わったので、作り直しになりました。`apply`したあと、パスワードを見てみます。

```bash
terraform apply
terraform state show random_password.db
grep '"result"' terraform.tfstate
```

`state show`では`(sensitive value)`と伏せられますが、`grep`すると、stateのファイルにはパスワードがそのまま入っているのが分かります。最後に、stateがなくなったらどうなるかを試します。

```bash title="一般形"
mv 移動元 移動先   # ファイルを移動する（初級02章02）
```

```bash
mv terraform.tfstate /tmp/away.tfstate
terraform plan
mv /tmp/away.tfstate terraform.tfstate
```

```text
Plan: 3 to add, 0 to change, 0 to destroy.
```

もう作ってあるのに、全部をもう一度作ろうとしました。クラウドなら、同じものが2つできたり、名前がぶつかってエラーになったりします。

ロックも試せます。1つ目のターミナルで`terraform apply -replace=local_file.staff_note`を実行し、「yes」と答える前に止めておきます。そのあいだに、2つ目のターミナルで`terraform plan`を実行します。

```text
Error: Error acquiring the state lock

Error message: resource temporarily unavailable
Lock Info:
  ID:        16514af8-0c89-0266-55b6-35b78827b887
  Path:      terraform.tfstate
  Operation: OperationTypeApply
```

1つ目が書いているあいだは、2つ目は書けません（1つ目は「no」と答えて終わらせます）。試し終わったら、`terraform destroy`で片付けます。

## 自分で書いてみよう　`I01-DEVOPS-003-H1`

`plan`と`state`は、`terraform show -json`でJSONにできます。`samples/`には、上の「動かしてみよう」の2回目の`plan`と、そのあとの`state`が入っています（パスワードは見本の値に置きかえています）。これを読んで、レビューで止めるべきことを知らせる道具を作ります。

```mermaid
flowchart TD
  PJ["samples/plan.json<br>resource_changes"] --> SU["summarize<br>種類ごとの数"]
  PJ --> DE["destructive<br>消える・作り直す"]
  PJ --> MO["moves<br>名前の変更"]
  SJ["samples/state.json<br>resources"] --> SS["state_secrets<br>平文の秘密"]
  DE --> RV["review<br>止めるべきことの一覧"]
  SS --> RV
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`tf_review.py`に、`terraform plan`の結果（JSON）とstateのファイルを読んで、適用する前に止めるべきことを見つける関数を書きます。

- `kind_of`・`summarize`：リソースの変わり方を、作る・変える・作り直す・消すに分けて数える
- `destructive`・`moves`：消える・作り直されるリソースと、名前が変わったリソースを並べる
- `state_secrets`：stateのファイルに、秘密の値がそのまま入っていないかを調べる
- `review`：止めるべきことの文を並べる

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 同じ値で始まる辞書 | `summarize`で、4つの変わり方の数を0から数える |
| 2 | 入れ子のJSONから取り出す | `summarize`・`state_secrets`などで、planやstateの中を取り出す |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 同じ値で始まる辞書

**目的：** `summarize`は、作る・変える・作り直す・消すの4つを数えた辞書を返します。0のものも入れるので、先に4つとも0の辞書を作ってから数えます。

`dict.fromkeys(キーの並び, 値)`は、どのキーも同じ値で始まる辞書を作ります。数を数える前の準備に使えます。

```pycon
>>> KINDS = ("create", "update", "replace", "delete")
>>> counts = dict.fromkeys(KINDS, 0)
>>> counts
{'create': 0, 'update': 0, 'replace': 0, 'delete': 0}
>>> counts["delete"] += 1
>>> counts
{'create': 0, 'update': 0, 'replace': 0, 'delete': 1}
```

#### 2. 入れ子のJSONから取り出す

**目的：** planやstateのJSONは、辞書とリストが何重にも入っています。`state_secrets`は、各リソースの`sensitive_attributes`（秘密の属性の名前）を読み、その属性に値が入っているかを調べます。ないこともある欄は、空のリストにしてから回します。

Terraformのplanやstateは、辞書とリストが何重にも入っています。`get(キー, [])`で、ないときは空のリストにすると、`for`でそのまま回せます。

```pycon
>>> instance = {"attributes": {"result": "s3cr3t", "id": "x"}, "sensitive_attributes": [[{"type": "get_attr", "value": "result"}]]}
>>> for path in instance.get("sensitive_attributes", []):
...     name = path[0]["value"]
...     print(name, instance["attributes"].get(name) not in (None, ""))
...
result True
>>> {}.get("resources", [])
[]
```

`not in (None, "")`は、「`None`でも空の文字でもない」、つまり値が入っているかを確かめています。

| 行 | すること |
|---|---|
| `instance.get("sensitive_attributes", [])` | 秘密の属性の一覧。なければ空のリストにするので、`for`がそのまま回る |
| `name = path[0]["value"]` | 属性の名前（`result`）を取り出す |
| `instance["attributes"].get(name) not in (None, "")` | その属性に値が入っているか。`None`でも空でもないので`True`（`state_secrets`で数える） |
| `{}.get("resources", [])` | `resources`がないstateでも、空のリストになる |

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `10-devops/03-terraform-state/tf_review.py`
- `10-devops/03-terraform-state/.gitignore`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 10-devops/03-terraform-state/tf_review.py 10-devops/03-terraform-state/.gitignore
```

<!-- design:10-devops/03-terraform-state/tf_review.py -->
**`10-devops/03-terraform-state/tf_review.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。`json`・`sys`・`Path`を使います。
2. `KINDS = ("create", "update", "replace", "delete")`を書きます。
3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `load_json(path)` | JSONのファイルを読んで返す |
    | `kind_of(actions)` | `actions`のリストを、`"create"`・`"update"`・`"replace"`・`"delete"`・`"no-op"`のどれかにする。`delete`と`create`の両方があれば（順番はどちらでも）`"replace"`。それ以外（`no-op`・`read`）は`"no-op"` |
    | `summarize(plan)` | `plan["resource_changes"]`を調べ、`KINDS`の4つの数の辞書を返す（0のものも入れる） |
    | `destructive(plan)` | 作り直し・削除になるリソースの`address`を、名前の順に返す |
    | `moves(plan)` | `previous_address`があるものを、`(previous_address, address)`のリストで返す |
    | `state_secrets(state)` | `state["resources"]`の各`instances`で、`sensitive_attributes`に書かれた属性のうち、値が`None`でも空でもないものを、`型.名前.属性`の形で、名前の順に返す。`module`があれば、前に`module名.`を付ける |
    | `review(plan, state, allow_destroy=False)` | 止めるべきことの文のリストを返す。消えるリソースがあれば（`allow_destroy`が`False`のとき）その文を1つ、次に秘密1つにつき文を1つ |

4. `if __name__ == "__main__":`の中で、引数の2つのファイルを読み、数・名前の変更・要確認を表示します。要確認があれば`sys.exit(1)`で終わります。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="10-devops/03-terraform-state/tf_review.py（ファイル全体の形）"
"""Terraformの plan と state（JSON）を読んで、レビューに要ることをまとめる。"""

import json
import sys
from pathlib import Path

KINDS = ("create", "update", "replace", "delete")


def load_json(path) -> dict:
    ...  # 自分で書く


def kind_of(actions: list[str]) -> str:
    """plan の actions を、create・update・replace・delete・no-op のどれかにする。"""
    ...  # 自分で書く


def summarize(plan: dict) -> dict:
    """変更の種類ごとの数を返す（no-op と read は数えない）。"""
    ...  # 自分で書く


def destructive(plan: dict) -> list[str]:
    """消える（作り直しを含む）リソースのアドレスを、名前の順に返す。"""
    ...  # 自分で書く


def moves(plan: dict) -> list[tuple[str, str]]:
    """名前が変わったリソースを (前のアドレス, 新しいアドレス) のリストで返す。"""
    ...  # 自分で書く


def state_secrets(state: dict) -> list[str]:
    """state に、値が入ったまま保存されている sensitive な属性を「アドレス.属性」で返す。"""
    ...  # 自分で書く


def review(plan: dict, state: dict, allow_destroy: bool = False) -> list[str]:
    """レビューで止めるべきことを、文のリストで返す。なければ空。"""
    ...  # 自分で書く


if __name__ == "__main__":
    plan, state = load_json(sys.argv[1]), load_json(sys.argv[2])
    counts = summarize(plan)
    print("変更：" + "、".join(f"{k} {v}" for k, v in counts.items()))
    for before, after in moves(plan):
        print(f"名前の変更：{before} → {after}")
    problems = review(plan, state)
    for p in problems:
        print("要確認：" + p)
    sys.exit(1 if problems else 0)
```

**書き方のヒント**

- `sensitive_attributes`は、`[[{"type": "get_attr", "value": "result"}], ...]`という形。属性の名前は`path[0]["value"]`
- `dict.fromkeys(KINDS, 0)`で、4つとも0の辞書が作れる
- `plan`の形は、公式の「JSON output format」に書いてある
<!-- /design -->

<!-- design:10-devops/03-terraform-state/.gitignore -->
**`10-devops/03-terraform-state/.gitignore`の設計**

Terraformのフォルダで、Gitに入れないものを、**自分で考えて**書きます。各行の上に、理由をコメント（`#`）で書きます。

| 入れない | 入れる（書かない） |
|---|---|
| `.terraform/`（`init`で作り直せる） | `*.tf`（設定そのもの） |
| `terraform.tfstate`と、そのバックアップ（`terraform.tfstate.backup`など） | `.terraform.lock.hcl`（プロバイダーの版をそろえる） |
| 変数の値のファイル（`*.tfvars`）。秘密を含むことがある | |
| 保存した plan（`tfplan`）。秘密を含む | |

**書き方のヒント**

- `*.tfstate.*`と書くと、`terraform.tfstate.backup`にも当てはまる
- GitHubの公式のテンプレート（`Terraform.gitignore`）も参考になる
<!-- /design -->

```bash
cd 10-devops/03-terraform-state
python tf_review.py samples/plan.json samples/state.json
```

```text
変更：create 2、update 0、replace 1、delete 0
名前の変更：local_file.menu → local_file.honten_menu
要確認：消えるリソースがあります：local_file.honten_menu（よければ allow_destroy で明示する）
要確認：state に秘密が平文で入っています：random_password.db.bcrypt_hash（state を Git に入れない・置き場所を守る）
要確認：state に秘密が平文で入っています：random_password.db.result（state を Git に入れない・置き場所を守る）
```

`plan`の`Plan: 3 to add, 0 to change, 1 to destroy.`は、作り直しを「1つ消して1つ作る」と数えています。種類ごとに分けると、「作り直しが1つある」とはっきり分かります。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DEVOPS-003-H1
```

```text
✅ 1 変更の種類を数える
✅ 2 消えるリソースを見つける
✅ 3 名前の変更を見つける
✅ 4 stateの中の秘密を見つける
✅ 5 GitIgnoreでstateを守る

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DEVOPS-003-Q2`"

    山田さんが「データベースのストレージを暗号化する」PRを出し、CIの`plan`に、次の行がありました。

    ```text
      # aws_db_instance.main must be replaced
    -/+ resource "aws_db_instance" "main" {
          ~ storage_encrypted = false -> true # forces replacement
    ```

    - このまま`apply`すると、何が起きるおそれがありますか。
    - mainに入れる前に、だれが・何を確かめるべきですか。作り直しを避ける方法はありますか。

## Claudeと答え合わせしよう

```text
I01-DEVOPS-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - stateは、Terraformが「何を作ったか」を覚える台帳。なくすと、全部を作り直そうとする
    - `plan`の「作り直し」を見落とさない。名前を変えるときは`moved`を書く
    - stateには秘密が平文で入る。Gitに入れず、暗号化した共有の置き場所に置き、読める人を絞る
    - チームでは、共有の置き場所とロックを使い、`apply`はCIから動かす

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `Error acquiring the state lock` | ほかのだれかが`apply`していないか。終わっていない自分の操作がないか。`force-unlock`は、自分のロックが残ったときだけ使う |
| `summarize`で`replace`が0になる | `["create", "delete"]`の順番のときも`replace`にしたか |
| `state_secrets`に`local_file.menu.sensitive_content`が出る | 値が`None`のものを除いたか |
| `.gitignore`のチェックで`.terraform.lock.hcl`が無視される | `.terraform*`のような広い書き方をしていないか |

## 片付け

「動かしてみよう」を試した人は、`infra`フォルダで`terraform destroy`を実行します。そのあと、`out/`・`.terraform/`・`terraform.tfstate*`・`.terraform.lock.hcl`を消します。`main.tf`を元に戻したいときは、`git restore main.tf`を実行します。

!!! next "次のレベル"

    上級では、モジュールで設定を部品にする方法、環境（dev・stg・prod）ごとにstateを分ける方法、既存のリソースを取り込む`import`、CIからの`plan`・`apply`の自動化を学びます。
