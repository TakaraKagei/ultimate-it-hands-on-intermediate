---
id: I01-DEVOPS-002
title: Secretsと環境の分け方
level: 中級
area: DevOps
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
sources:
  - title: "GitHub Docs：Secrets"
    url: "https://docs.github.com/en/actions/concepts/security/secrets"
  - title: "GitHub Docs：Using secrets in GitHub Actions"
    url: "https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets"
  - title: "GitHub Docs：Removing sensitive data from a repository"
    url: "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository"
  - title: "The Twelve-Factor App：III. Config"
    url: "https://12factor.net/config"
---

# Secretsと環境の分け方

## このページでできるようになること

- 秘密（パスワード・APIキー）を、コードではなく環境変数で渡せる
- 開発・ステージング・本番で、設定の決まりを変えられる
- 起動するときに設定を確かめ、足りなければすぐ止められる
- コードに書かれてしまった秘密を見つけ、見つけたときにすることを説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/02-secrets/project/` | 最初からある（山田さんのPRのファイル） |
| `10-devops/02-secrets/settings.py` | 自分で作る（`I01-DEVOPS-002-H1`） |
| `10-devops/02-secrets/find_secrets.py` | 自分で作る（`I01-DEVOPS-002-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    10章の最初に描いた自分の構成図（`10-devops/01-pipeline/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図のSecrets（環境ごとに違う鍵を、コードの外から渡す仕組み）です
    - 図に、開発・ステージング・本番の3つの環境と、それぞれの鍵の置き場所を描き足そう

## 案件の場面

!!! case "PR #78のレビュー　「APIキーがコードに入っていた」"

    **北村さんのレビューコメント：**
    `app.py`の5行目に、こもれび決済の**本番用の鍵**がそのまま書いてあります。このPRをmainに入れると、リポジトリを読める人全員が、お店の決済を操作できます。
    それと、`compose.yaml`と`README.md`にも、データベースのパスワードが書いてありました。

    **山田さん：** すみません……。でも、鍵を書かないと、どうやってプログラムに渡せばいいんですか？

    **北村さん：** 設定は、環境変数で外から渡すんだ。開発・ステージング・本番で、それぞれ違う値を渡せる。それから、書いてしまった鍵は、もう漏れたものとして扱う。消すだけじゃ足りないよ。

!!! info "初級の復習"

    パスワードやAPIキーを守る基本は、初級の11章（セキュリティ）で学びました。環境変数は、08章の`compose.yaml`と`.env`でも使いました。

## まずイメージをつかもう

!!! analogy "例えると"

    コードは、全店で使う**レシピ本**です。お店の**金庫の暗証番号**（秘密）をレシピ本に書くと、レシピ本を見られる人全員に知られてしまいます。
    暗証番号は、レシピ本とは別に、店長だけが持つ**封筒**（環境変数・Secrets）で、お店ごとに渡します。試作用のキッチン（開発）には練習用の番号、本店（本番）には本物の番号、と封筒を変えれば、レシピ本は1冊のままで済みます。

    **例えが合わないところ：** レシピ本の書き込みは、消しゴムで消せば読めなくなります。Gitでは、消したあとも**履歴**に残っていて、だれでも昔のコミットから読めます。だから、一度書いてしまった番号は、変えるしかありません。

```mermaid
flowchart LR
  CODE["コード（1つ）<br>os.environ から読む"] --> DEV["開発<br>DATABASE_URL=sqlite:///dev.db<br>鍵なしでも動く"]
  CODE --> STG["ステージング<br>テスト用の鍵"]
  CODE --> PROD["本番<br>本物の鍵"]
  S1["手元の .env<br>（Gitに入れない）"] -.-> DEV
  S2["GitHubの環境 stg の Secrets"] -.-> STG
  S3["GitHubの環境 prod の Secrets<br>（承認が必要）"] -.-> PROD
```

## 仕組みを知ろう

### 設定は環境変数で渡す

設定（接続先・鍵・デバッグの有無）を、コードではなく環境変数で渡すと、同じコードを、どの環境でも動かせます。

| 環境 | 決まり（このレッスンの例） |
|---|---|
| dev（開発） | 値がなければ、手元用の値で動く（`sqlite:///dev.db`、鍵は空） |
| stg（ステージング） | `DATABASE_URL`と`PAYMENT_API_KEY`が必須。`DEBUG=true`は禁止 |
| prod（本番） | stgと同じ。足りなければ**起動しない** |

本番で設定が足りないまま動き出すと、最初のお客さまの決済のときに、はじめてエラーになります。起動するときに確かめて止めれば、デプロイの段階で気づけます。

### GitHub ActionsのSecrets

GitHubでは、リポジトリや環境（environment）ごとに、秘密を登録できます。ワークフローでは、`secrets`から取り出して、環境変数で渡します。

```yaml title="一般形"
jobs:
  仕事の名前:
    environment: 環境の名前                  # その環境の Secrets を使う
    steps:
      - run: コマンド
        env:
          環境変数の名前: ${{ secrets.秘密の名前 }}   # 登録した秘密を、環境変数で渡す
```

```yaml
jobs:
  deploy:
    environment: prod        # 環境 prod の Secrets を使う
    runs-on: ubuntu-latest
    steps:
      - run: python deploy.py
        env:
          PAYMENT_API_KEY: ${{ secrets.PAYMENT_API_KEY }}
```

| 決まり | 意味 |
|---|---|
| ログで伏せられる | ログに出た秘密は、自動で伏せられる。ただし、値を変換すると伏せられないことがあり、確実ではない |
| Forkからは渡されない | Forkから動いたワークフローには、`GITHUB_TOKEN`以外の秘密は渡されない |
| 環境の承認 | 環境の秘密には、承認する人を決められる。承認されるまで、ジョブは秘密を使えない |
| コマンドの引数で渡さない | ほかの人に、`ps`などで見えることがある。環境変数で渡す |

### 書いてしまったら

```mermaid
flowchart TD
  F["秘密をコミットしてしまった"] --> R["1. まず鍵を無効にして、新しい鍵に変える<br>（いちばん大事）"]
  R --> C["2. コードを環境変数から読む形に直す"]
  C --> L["3. 使われた記録がないかを調べる"]
  L --> P["4. 同じことが起きない仕組み<br>（秘密を探すチェックをCIに入れる）"]
```

GitHubの公式ドキュメントも、秘密を書いてしまったら「まず無効にするか、変える」としています。無効にすれば、履歴に残った値はもう使えません。

!!! info "現場では"

    コミットの前やCIで、秘密を探す道具（GitHubのsecret scanning、gitleaksなど）を動かします。このレッスンでは、その考え方を小さな道具で作ります。また、本番の鍵は、開発者の手元に置かず、本番の仕組みだけが読めるようにします（クラウドの秘密の保管サービスと、09章のIAM）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Secrets | パスワードやAPIキーなど、知られてはいけない設定の値。GitHubではリポジトリや環境ごとに登録できる |
| <span class="term-star">★</span>環境変数（Environment variable） | プログラムの外から渡す設定の値 |
| <span class="term-star">★</span>ローテーション（Rotation） | 鍵やパスワードを、新しいものに変えること |
| ☆ステージング（Staging） | 本番に近い形で、本番に出す前に確かめる環境 |
| ☆フェイルファスト（Fail fast） | 問題があれば、早い段階ですぐに止まること |

!!! question "考えてみよう　`I01-DEVOPS-002-Q1`"

    山田さんは、北村さんに言われてすぐ、`app.py`から鍵を消すコミットを追加して、PRを更新しました。

    - これで、鍵が漏れた問題は解決したと言えますか。理由も説明してください。
    - 山田さんが次にするべきことを、順番に挙げてください。

## 自分で書いてみよう　`I01-DEVOPS-002-H1`

2つの道具を作ります。設定を安全に読み込む`settings.py`と、書かれてしまった秘密を探す`find_secrets.py`です。

```mermaid
flowchart TD
  ENV["環境変数<br>APP_ENV / DEBUG / DATABASE_URL / PAYMENT_API_KEY"] --> L["load_settings(env)"]
  L -->|"足りない・禁止"| E["ConfigError<br>（起動しない）"]
  L -->|"OK"| S["Settings"]
  S --> LOG["print(settings)<br>秘密は kpay**** に伏せる"]
  FILES["project/ のファイル"] --> FS["find_secrets.py<br>scan_dir(folder)"]
  FS --> OUT["ファイル:行  種類"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと、秘密の値（APIキーやパスワード）を安全に扱う2つのプログラムを書きます。

- `settings.py`の`load_settings`・`Settings`：環境変数から設定を読み、本番で`DEBUG=true`のような危ない設定なら止める。表示やログに秘密が出ないようにする
- `find_secrets.py`の`scan_text`・`scan_dir`：ファイルの中に、パスワードやAPIキーが書かれていないかを探す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 自分の例外を作る | `settings.py`の`ConfigError`。`load_settings`で、設定がおかしいときに起こす |
| 2 | インスタンスの欄を辞書で見る・表示を変える | `Settings.safe_dict`で全部の項目の辞書を作り、`__repr__`で秘密を隠して表示する |
| 3 | 環境変数の辞書から読む | `load_settings`で、`DEBUG`を読み、足りない項目を集めて1つの文にする |
| 4 | 正規表現の`(?i)`・`{20,}`・`lastindex` | `find_secrets.py`の`PATTERNS`と`scan_text`で、取り出した値を調べる |
| 5 | 飛ばすフォルダを調べる | `scan_dir`で、`.git`や`.venv`の中を調べない |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 自分の例外を作る

**目的：** `load_settings`は、`APP_ENV`の値がおかしい、本番なのに`DEBUG=true`、必要な項目がない、などのときに止めます。ほかのエラーと区別できるように、「設定の誤り」という自分の例外を作って起こします。

`class 名前(Exception):`と書くと、自分の例外（エラーの種類）を作れます。中身はdocstringだけでかまいません。`raise`で起こし、`except 名前`で受け止めます。

```pycon
>>> class ConfigError(Exception):
...     """設定が正しくないときの例外。"""
...
>>> try:
...     raise ConfigError("prod では DEBUG=true にできません")
... except ConfigError as e:
...     print("設定の誤り：", e)
...
設定の誤り： prod では DEBUG=true にできません
```

#### 2. インスタンスの欄を辞書で見る・表示を変える

**目的：** `Settings.safe_dict`は、全部の項目を辞書にして、秘密の項目だけ先頭4文字＋`****`にします。`__repr__`は、その辞書を使って表示するので、`print(settings)`としても秘密が出ません。

`インスタンス.__dict__`には、欄の名前 → 値の辞書が入っています。データクラスでも使えます。`__repr__`を自分で書くと、データクラスは自動で作らず、自分で書いたほうを使います。

```pycon
>>> from dataclasses import dataclass
>>> @dataclass(frozen=True)
... class Conf:
...     env: str
...     key: str
...     def __repr__(self) -> str:
...         return f"Conf(env={self.env}, key={self.key[:4]}****)"
...
>>> c = Conf("prod", "kpay_live_abcdefg")
>>> c.__dict__
{'env': 'prod', 'key': 'kpay_live_abcdefg'}
>>> c
Conf(env=prod, key=kpay****)
>>> print(c)
Conf(env=prod, key=kpay****)
```

`print`や、対話モードでの表示には`__repr__`が使われるので、ログに秘密がそのまま出なくなります。

| 行 | すること |
|---|---|
| `def __repr__(self)` | 表示の形を自分で書く。キーは先頭4文字だけ見せる |
| `c.__dict__` | 欄の名前と値の辞書。中には本物の値が入っている（`safe_dict`は、これをもとに作る） |
| `c`・`print(c)` | どちらも`__repr__`が使われ、キーが隠れる |

#### 3. 環境変数の辞書から読む

**目的：** `load_settings`は、環境変数の辞書から値を読みます。`DEBUG`は`True`・`TRUE`・`true`のどれでも同じに扱います。足りない項目は、全部まとめて1つのエラーの文にして知らせます。

`env.get("DEBUG", "false").lower()`は、なければ`"false"`にしてから小文字にします。`"True"`も`"TRUE"`も`"true"`になります。

```pycon
>>> env = {"APP_ENV": "prod", "DEBUG": "True"}
>>> env.get("DEBUG", "false").lower() == "true"
True
>>> [name for name in ("DATABASE_URL", "PAYMENT_API_KEY") if not env.get(name)]
['DATABASE_URL', 'PAYMENT_API_KEY']
>>> ", ".join(["DATABASE_URL", "PAYMENT_API_KEY"])
'DATABASE_URL, PAYMENT_API_KEY'
```

| 行 | すること |
|---|---|
| `env.get("DEBUG", "false").lower() == "true"` | なければ`"false"`にして小文字にし、`"true"`と比べる。`"True"`でも`True`になる |
| `[name for name in (…) if not env.get(name)]` | 値がない（なかったり空だったりする）項目の名前を集める |
| `", ".join([...])` | 足りない項目を、1つの文にまとめる |

#### 4. 正規表現の`(?i)`・`{20,}`・`lastindex`

**目的：** `scan_text`は、`PASSWORD = hunter2`や`token: abc`のような行を、大文字・小文字を区別せずに見つけます。そのうえで、取り出した値が`${…}`のような置きかえの印でないかを調べます。値がどのグループに入ったかは、最後に合ったグループの番号で分かります。

パターンの先頭の`(?i)`は「大文字・小文字を区別しない」、`{20,}`は「20回以上」です。結果の`lastindex`には、最後に合ったグループの番号が入ります。

```pycon
>>> import re
>>> P = re.compile(r"(?i)(password|token)\s*[:=]\s*(\S+)")
>>> m = P.search("PASSWORD = hunter2")
>>> m.lastindex
2
>>> m.group(m.lastindex)
'hunter2'
>>> bool(re.search(r"kpay_live_[A-Za-z0-9]{20,}", "kpay_live_abc"))
False
```

| 行 | すること |
|---|---|
| `(?i)` | パターン全体で、大文字・小文字を区別しない。`PASSWORD`にも合う |
| `P.search("PASSWORD = hunter2")` | 合った。グループ1が`PASSWORD`、グループ2が値の`hunter2` |
| `m.group(m.lastindex)` | 最後に合ったグループ（値）を取り出す。`scan_text`は、これが置きかえの印かを調べる |
| `[A-Za-z0-9]{20,}` | 英数字が20文字以上。`abc`は3文字なので合わない |

#### 5. 飛ばすフォルダを調べる

**目的：** `scan_dir`は、フォルダの中のファイルを全部調べますが、`.git`や`.venv`のようなフォルダの中は飛ばします。パスの途中に、そのフォルダが入っているかを調べます。

`パス.parts`は、パスをフォルダごとに分けたタプルです。`any`で、その中に飛ばしたいフォルダがあるかを調べます。

```pycon
>>> from pathlib import Path
>>> Path("app/.venv/lib/x.py").parts
('app', '.venv', 'lib', 'x.py')
>>> any(part in {".git", ".venv"} for part in Path("app/.venv/lib/x.py").parts)
True
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `10-devops/02-secrets/settings.py`
- `10-devops/02-secrets/find_secrets.py`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 10-devops/02-secrets/settings.py 10-devops/02-secrets/find_secrets.py
```

<!-- design:10-devops/02-secrets/settings.py -->
**`10-devops/02-secrets/settings.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`from dataclasses import dataclass`を書きます。
2. 決まった値と例外を書きます。

    ```python
    ENVIRONMENTS = ("dev", "stg", "prod")
    SECRET_FIELDS = ("database_url", "payment_api_key")


    class ConfigError(Exception):
        """設定が足りない、または正しくないときの例外。"""
    ```

3. 次のものを、**中身を自分で考えて**書きます。

    | 名前 | すること |
    |---|---|
    | `Settings`（`@dataclass(frozen=True)`） | 項目は`app_env: str`、`debug: bool`、`database_url: str`、`payment_api_key: str` |
    | `Settings.safe_dict(self)` | 全部の項目の辞書を返す。`SECRET_FIELDS`の項目で値が空でなければ、先頭4文字＋`****`にする |
    | `Settings.__repr__(self)` | `Settings({safe_dictの中身})`を返す（`print`しても秘密が出ないように） |
    | `load_settings(env)` | `env`（環境変数の辞書）から`Settings`を作る。決まりは下の表 |

    | `load_settings`の決まり | 例 |
    |---|---|
    | `APP_ENV`がなければ`dev`。`ENVIRONMENTS`以外なら`ConfigError` | `APP_ENV=production`はエラー |
    | `DEBUG`は、大文字・小文字を区別せず`true`なら`True`。dev以外で`True`なら`ConfigError` | `prod では DEBUG=true にできません` |
    | devでは、`DATABASE_URL`がなければ`sqlite:///dev.db`、`PAYMENT_API_KEY`がなければ空の文字列 | |
    | stg・prodでは、`DATABASE_URL`と`PAYMENT_API_KEY`が必須（空も不可）。足りないものを**全部**エラーの文に入れる | `prod では次の環境変数が必要です：DATABASE_URL, PAYMENT_API_KEY` |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="10-devops/02-secrets/settings.py（ファイル全体の形）"
"""予約APIの設定を、環境変数から読む。環境（dev・stg・prod）ごとの決まりを確かめる。"""

from dataclasses import dataclass

ENVIRONMENTS = ("dev", "stg", "prod")
SECRET_FIELDS = ("database_url", "payment_api_key")


class ConfigError(Exception):
    """設定が足りない、または正しくないときの例外。"""


@dataclass(frozen=True)
class Settings:
    app_env: str
    debug: bool
    database_url: str
    payment_api_key: str

    def safe_dict(self) -> dict:
        """ログに出してよい形の辞書を返す。秘密は先頭4文字だけを残して伏せる。"""
        ...  # 自分で書く

    def __repr__(self) -> str:
        ...  # 自分で書く


def load_settings(env: dict) -> Settings:
    """環境変数（の辞書）から設定を作る。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 本物のアプリでは`load_settings(os.environ)`と呼ぶ。テストでは辞書を渡せるので、環境変数を書きかえずに確かめられる
- `__repr__`をクラスの中に自分で書くと、`dataclass`はそれを上書きしない
- 足りないものは、`[name for name in (...) if not env.get(name)]`で集めると、全部まとめて知らせられる
<!-- /design -->

<!-- design:10-devops/02-secrets/find_secrets.py -->
**`10-devops/02-secrets/find_secrets.py`の設計**

1. ファイルの最初に、何をするファイルかと使い方を書きます（docstring）。`re`・`sys`・`Path`を使います。
2. 探す形を書きます。

    ```python
    PATTERNS = [
        ("決済の鍵", re.compile(r"kpay_(live|test)_[A-Za-z0-9]{20,}")),
        ("URLの中のパスワード", re.compile(r"://[^/\s:@]+:([^/\s@]+)@")),
        ("パスワードや鍵の値", re.compile(
            r"(?i)(password|passwd|secret|api_key|token)[\"']?\s*[:=]\s*[\"']?([^\s\"'#]+)")),
    ]
    PLACEHOLDERS = {"change-me", "changeme", "xxx", "dummy", "example"}
    SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `looks_like_placeholder(value)` | 値（前後の`"`・`'`を除く）が、空・`${`で始まる・`os.environ`か`os.getenv`で始まる・`PLACEHOLDERS`のどれか、なら`True` |
    | `scan_text(text)` | 1行ずつ`PATTERNS`を順に調べ、当てはまったら`(行番号, 種類)`を記録する（1行に1つまで。行番号は1から）。「決済の鍵」以外は、取り出した値が`looks_like_placeholder`なら数えない |
    | `scan_dir(folder)` | フォルダの中のファイルを全部調べ、`(相対パス, 行番号, 種類)`のリストを、パスの順に返す。パスは`/`区切り。`SKIP_DIRS`の中は調べない。テキストとして読めないファイルは飛ばす |

4. `if __name__ == "__main__":`の中で、引数のフォルダを調べて`ファイル:行  種類`の形で表示し、最後に`見つかった数：N`を表示します。1つでも見つかったら`sys.exit(1)`で終わります（CIで止められるように）。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="10-devops/02-secrets/find_secrets.py（ファイル全体の形）"
"""コードや設定ファイルに書かれてしまった秘密を探す。"""

import re
import sys
from pathlib import Path

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def looks_like_placeholder(value: str) -> bool:
    """値が、本物の秘密ではなさそう（環境変数の参照・空・見本の値）なら True。"""
    ...  # 自分で書く


def scan_text(text: str) -> list[tuple[int, str]]:
    """文字列の中の秘密らしいものを、(行番号, 種類) のリストで返す。1行に1つまで。"""
    ...  # 自分で書く


def scan_dir(folder: Path) -> list[tuple[str, int, str]]:
    """フォルダの中のテキストファイルを調べ、(相対パス, 行番号, 種類) のリストを、パスの順に返す。"""
    ...  # 自分で書く


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    results = scan_dir(folder)
    for rel, n, kind in results:
        print(f"{rel}:{n}  {kind}")
    print(f"見つかった数：{len(results)}")
    sys.exit(1 if results else 0)
```

**書き方のヒント**

- 値の部分は、正規表現の最後のグループ。`m.group(m.lastindex)`で取り出せる
- `sorted(folder.rglob("*"))`で、中のファイルをパスの順に全部取り出せる。`path.relative_to(folder).as_posix()`で`/`区切りの相対パスになる
- 画像などは`read_text`で`UnicodeDecodeError`になる。`try`/`except`で飛ばす
<!-- /design -->

書けたら、山田さんのPRのファイルを調べます。

```bash
cd 10-devops/02-secrets
python find_secrets.py project
```

```text
README.md:5  URLの中のパスワード
app.py:5  決済の鍵
compose.yaml:5  パスワードや鍵の値
見つかった数：3
```

北村さんの指摘した3か所が見つかり、環境変数から読んでいる`settings_ok.py`は数えられていません。設定の読み込みも試します。

```bash
python -c "
from settings import load_settings
print(load_settings({'APP_ENV': 'prod', 'DATABASE_URL': 'postgresql://app:s3cretpass@db/cafe', 'PAYMENT_API_KEY': 'kpay_live_abcdefghijklmnopqrstu'}))
load_settings({'APP_ENV': 'prod'})
"
```

```text
Settings({'app_env': 'prod', 'debug': False, 'database_url': 'post****', 'payment_api_key': 'kpay****'})
Traceback (most recent call last):
  ...
settings.ConfigError: prod では次の環境変数が必要です：DATABASE_URL, PAYMENT_API_KEY
```

表示しても秘密は伏せられ、足りなければ起動の時点で止まります。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DEVOPS-002-H1
```

```text
✅ 1 開発環境の決まり
✅ 2 本番では足りないものを全部知らせる
✅ 3 本番でデバッグと間違った環境名を止める
✅ 4 ログに秘密を出さない
✅ 5 書かれてしまった秘密を見つける

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DEVOPS-002-Q2`"

    `find_secrets.py`をCIに入れることになりました。

    - この道具で、見つけられない秘密の書き方を1つ考えてください。完璧に見つけられないのに、CIに入れる意味はありますか。
    - 逆に、秘密ではないのに見つかってしまう（誤検知）と、チームにどんな困りごとが起きますか。どうやって減らしますか。

## Claudeと答え合わせしよう

```text
I01-DEVOPS-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 秘密はコードに書かず、環境変数やSecretsで、環境ごとに渡す
    - 起動するときに設定を確かめ、足りなければすぐ止める
    - ログや画面に、秘密をそのまま出さない
    - 書いてしまった秘密は、漏れたものとして、まず無効にして新しいものに変える

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `print(settings)`で秘密がそのまま出る | `__repr__`を`Settings`のクラスの中に書いたか |
| `FrozenInstanceError` | `frozen=True`のデータクラスの値は、あとから変えられない。作るときに決める |
| `settings_ok.py`まで見つかる | `looks_like_placeholder`で、`os.environ`や`change-me`を除いているか |
| `compose.yaml`のパスが`conf\compose.yaml`になる | `as_posix()`で`/`区切りにしたか |

!!! next "次のレベル"

    上級では、クラウドの秘密の保管サービス（AWS Secrets Manager など）と、鍵を持たずにクラウドにつなぐ方法（OIDC）、鍵の自動ローテーションを学びます。
