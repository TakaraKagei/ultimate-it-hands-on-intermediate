---
id: I01-CAP-001
title: 要件定義と設計
level: 中級
area: 総合プロジェクト
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlite: "3.54"
sources:
  - title: "SQLite：SQLite Foreign Key Support"
    url: "https://www.sqlite.org/foreignkeys.html"
  - title: "SQLite：CREATE TABLE"
    url: "https://www.sqlite.org/lang_createtable.html"
---

# 要件定義と設計

## このページでできるようになること

- 打ち合わせのメモから、作るもの・作らないもの・決めていないことを分けられる
- 受け入れ条件を「前提・操作・結果」の表で書ける
- APIの表と、決まりを守るテーブルを設計できる

## このレッスンで使うファイル

17章では、`17-cap/app/`の中で、1つのシステムを通して作ります。

| ファイル・フォルダ | 使い方 |
|---|---|
| `17-cap/app/kickoff.md` | 最初からある（キックオフの打ち合わせのメモ） |
| `17-cap/app/docs/requirements.md` | 自分で作る（要件） |
| `17-cap/app/docs/api.md` | 自分で作る（APIの設計） |
| `17-cap/app/db/schema.sql` | 自分で作る（テーブルの設計） |

## 案件の場面

!!! case "Issue #90　「席の予約をネットで」キックオフ"

    **森店長より：**
    ランチの時間は電話が鳴りっぱなしで、お客さまの対応ができません。ネットで席を予約できるようにしてください。

    **佐倉さん：** いよいよ、最初から最後まで1つのシステムを作るよ。いきなりコードを書かずに、まず**何を作るか**を決めよう。打ち合わせのメモには、「必ずほしい」「できれば」「今回はいい」が混ざっている。それを分けて、店長に「これで合っていますか」と確かめられる形にするんだ。

!!! info "初級の復習"

    画面・API・テーブルを決める流れは、初級の「[設計しよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/17-cap/01-design/)」で学びました。中級では、作らないことと、受け入れ条件まで決めます。

## まずイメージをつかもう

!!! analogy "例えると"

    要件定義は、**家を建てる前の打ち合わせ**です。

    - 「広いリビングがほしい」「できれば庭も」「車庫は今回はいい」と聞いて、間取り図（設計）に落とします
    - 「どのくらい広い？」が決まっていないまま工事を始めると、壁を壊して作り直すことになります
    - 引き渡しのときに確かめる項目（受け入れ条件）を、先に決めておきます

    **例えが合わないところ：** 家は、建てた後に間取りを変えるのが大変です。システムは家より変えやすいですが、テーブルの形とAPIの約束は、使う人が増えるほど変えにくくなります。

```mermaid
flowchart LR
  K["kickoff.md<br>打ち合わせのメモ"] --> R["requirements.md<br>作る・作らない・決まり<br>受け入れ条件"]
  R --> A["api.md<br>APIの表"]
  R --> S["schema.sql<br>テーブル"]
  A --> C["次のレッスン<br>APIを作る"]
  S --> C
```

## 仕組みを知ろう

### メモを4つに分ける

| 分け方 | メモの例 | どこに書くか |
|---|---|---|
| 今回つくる | 「自分の予約の一覧を見て、取り消せる」 | 機能 |
| 今回はつくらない | 「ポイントカードは今回はいい」「ネットで払う仕組みはいらない」 | やらないこと |
| 守るべき決まり | 「人数は1〜8人」「1つの時間帯は20席まで」 | 決まり |
| まだ決まっていない | 「いつまで取り消せるかは相談します」 | 決めていないこと・質問 |

「やらないこと」を書くのは、作る範囲（スコープ）を守るためです。書いておかないと、「これもできると思っていた」が後から出てきます。

### 受け入れ条件

「できた」と言える条件を、**前提・操作・結果**の表で書きます。うまくいく場合だけでなく、**断る場合**も書きます。

| 前提 | 操作 | 結果 |
|---|---|---|
| 12:00 に18席の予約がある | 12:00 に4人で予約する | 「満席」と断られる |

この表は、そのままテストの元になります（15章01の「テストを先に」）。

### APIの表とテーブル

```mermaid
erDiagram
  users ||--o{ sessions : "ログイン中"
  users ||--o{ reservations : "予約する"
  users {
    INTEGER id PK
    TEXT email "UNIQUE"
    TEXT password_hash
  }
  sessions {
    TEXT token PK
    INTEGER user_id FK
    TEXT expires_at
  }
  reservations {
    INTEGER id PK
    INTEGER user_id FK
    TEXT date
    TEXT time
    INTEGER people "1〜8"
  }
```

- 決まりの一部は、テーブルの制約（`UNIQUE`・`NOT NULL`・`CHECK`・外部キー）で守ります。アプリにまちがいがあっても、データベースが最後の砦になります
- パスワードは保存せず、ハッシュ（元に戻せない形）だけを保存します（11章）
- SQLiteは、既定では外部キーを確かめません。接続のたびに`PRAGMA foreign_keys = ON;`を実行します

!!! info "現場では"

    - 要件は、お客さま（店長）に読んでもらい、「これで合っています」をもらってから作り始めます
    - 「決めていないこと」は、隠さずに書いて、誰がいつまでに決めるかを相談します
    - 席の数（20席）のように、複数の予約を足し合わせて決まる決まりは、`CHECK`では守れません。APIで確かめます

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>要件定義（Requirements definition） | 何を作るか・作らないか・守る決まりを決めること |
| <span class="term-star">★</span>受け入れ条件（Acceptance criteria） | 「できた」と言える条件。前提・操作・結果で書く |
| ☆スコープ（Scope） | 今回作る範囲 |

!!! question "考えてみよう　`I01-CAP-001-Q1`"

    店長のメモに「来店の前の日に、メールでお知らせが届くとうれしいかも（できれば）」とあります。

    - これを今回の機能に入れるか、入れないかを、どう決めますか。決めるために、店長に何を聞きますか。
    - 入れない場合でも、今のうちに設計で気をつけておくことはありますか。

## 自分で書いてみよう　`I01-CAP-001-H1`

キックオフのメモから、要件・APIの表・テーブルを作ります。

```mermaid
flowchart TD
  K["kickoff.md を読む"] --> R1["機能・やらないこと・決まり<br>を分ける"]
  R1 --> R2["受け入れ条件<br>前提・操作・結果"]
  R2 --> A["api.md<br>6つのAPI"]
  R2 --> S["schema.sql<br>3つのテーブル"]
```

**作るファイル：** `17-cap/app/`の中の3つ（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/17-cap/app
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
mkdir -p docs db
touch docs/requirements.md docs/api.md db/schema.sql
```

<!-- design:17-cap/app/docs/requirements.md -->
**`17-cap/app/`の3つのファイルの設計**

1. <strong><code>docs/requirements.md</code></strong>：次の見出し（行の先頭に`##`と空白）を作り、kickoff.mdを読んで中身を書きます。
    - `## 目的`：なぜ作るか（1〜2文）
    - `## 利用者`：誰が使うか
    - `## 機能（今回つくる）`：番号付きの箇条書き
    - `## やらないこと（今回はつくらない）`：決済、ポイントカードなど
    - `## 決まり`：営業時間と30分きざみ、人数（1〜8人）、1つの時刻の席（20席）、パスワード、ほかの人の予約
    - `## 受け入れ条件`：「前提 | 操作 | 結果」の表。6行以上。満席・ログインしていない・ほかのお客さまの予約を取り消す、の場合を必ず入れる
    - `## 決めていないこと・質問`
2. <strong><code>docs/api.md</code></strong>：「メソッド | パス | ログイン | 説明 | 成功 | 主な失敗」の表に、次の6つを書きます。ログインの列は「必要」か「不要」です。

    | メソッドとパス | ログイン |
    |---|---|
    | `POST /signup`・`POST /login` | 不要 |
    | `GET /me`・`GET /reservations`・`POST /reservations`・`DELETE /reservations/{id}` | 必要 |

3. <strong><code>db/schema.sql</code></strong>：SQLiteのテーブルを3つ作ります。
    - `users`：`id`（主キー）、`email`（必須・重複なし）、`password_hash`（必須）、`created_at`
    - `sessions`：`token`（主キー）、`user_id`（`users`への外部キー）、`expires_at`
    - `reservations`：`id`、`user_id`（外部キー）、`date`、`time`、`people`（1〜8の`CHECK`）、`created_at`
<!-- /design -->

テーブルは、Pythonの`sqlite3`で試せます。

```bash
python -c "import sqlite3; db = sqlite3.connect(':memory:'); db.executescript(open('db/schema.sql').read()); print('OK')"
```

```text
OK
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CAP-001-H1
```

```text
✅ 1 要件の見出しがそろっている
✅ 2 やらないことを書く
✅ 3 受け入れ条件を表にする
✅ 4 APIを表で決める
✅ 5 テーブルで決まりを守る

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックは、`schema.sql`を実際にSQLiteで実行し、9人の予約や同じメールアドレスの登録を、データベースが断るかを確かめます。文章の中身の良し悪しは、Claudeとの答え合わせで見てもらいましょう。

!!! question "考えてみよう　`I01-CAP-001-Q2`"

    北村さんから「予約の取り消しは、前の日の20時までにしたい」と連絡がありました。

    - 要件・API・テーブルの、どこを変えますか。
    - 受け入れ条件に、どんな行を足しますか。境目（ちょうど20時）の扱いも決めてください。

## Claudeと答え合わせしよう

```text
I01-CAP-001-H1
docs/requirements.md を読んで、店長が読んで分かるか、抜けている決まりや受け入れ条件がないかを見てください。
```

!!! essential "ここが大事"

    - メモを「作る・作らない・決まり・決めていないこと」に分ける
    - 受け入れ条件は、前提・操作・結果で、断る場合も書く。これがテストの元になる
    - 決まりの一部はテーブルの制約で守り、足し合わせる決まり（席の数）はAPIで守る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 見出しが見つからないと言われる | 行の先頭が`##`と空白で始まっているか |
| 受け入れ条件の表が数えられない | 1行目に「前提」「操作」「結果」の見出しがあるか。2行目に、ハイフンの区切りの行を入れたか |
| 外部キーで断られない | `REFERENCES users(id)`を書いたか（チェックは`PRAGMA foreign_keys = ON`で試す） |

!!! next "次のレベル"

    上級では、画面の流れ（ワイヤーフレーム）、性能や可用性の要件（非機能要件）、OpenAPIでのAPIの仕様書、設計のレビューの進め方を学びます。
