---
id: I01-DB-005
title: バックアップと復元
level: 中級
area: データベース
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlite: "3.54"
  postgresql: "18.7"
sources:
  - title: "SQLite：Write-Ahead Logging"
    url: "https://www.sqlite.org/wal.html"
  - title: "Python documentation：sqlite3.Connection.backup"
    url: "https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup"
  - title: "PostgreSQL Documentation：SQL Dump"
    url: "https://www.postgresql.org/docs/current/backup-dump.html"
  - title: "PostgreSQL Documentation：pg_dump"
    url: "https://www.postgresql.org/docs/current/app-pgdump.html"
---

# バックアップと復元

## このページでできるようになること

- 動いているデータベースを、ファイルのコピーでバックアップしてはいけない理由を説明できる
- 「どこまで戻れればよいか」「どれくらいで戻せればよいか」から、バックアップの決まりを考えられる
- バックアップを取る・確かめる・古いものを消す・戻す、の処理を書ける
- PostgreSQLの`pg_dump`で、バックアップを取って別のデータベースに戻せる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/05-backup/copy_demo.py` | 最初からある（コピーでバックアップすると？を試す） |
| `07-db/05-backup/backup.py` | 自分で作る（`I01-DB-005-H1`） |

## 案件の場面

!!! case "Issue #58　バックアップの仕組みを作る"

    **佐倉さんより：**
    先週、山田さんが管理画面のテスト中に、本番の予約を消しかけました（直前で気づきました）。
    今、本番のデータベースのバックアップは、だれかが思い出したときに、ファイルをコピーしているだけです。毎日自動で取り、いざというときに確実に戻せる仕組みを作ってください。

    **北村さん：** 「バックアップを取っている」と「戻せる」は、別のことだよ。戻すところまで、作って試そう。

## まずイメージをつかもう

!!! analogy "例えると"

    バックアップは、お店の**合鍵**です。
    合鍵を作っても、一度も鍵穴に差したことがなければ、本当に開くかは分かりません。いざ閉め出されたときに「形が違って開かない」と分かっても、もう遅いのです。だから、作ったら差してみる（**復元を試す**）。そして、合鍵を店の中だけに置かない（店ごと入れなくなったら意味がない）。

    **例えが合わないところ：** 合鍵は一度作れば、ずっと使えます。データは毎日増えるので、バックアップは**取った時点まで**しか戻れません。昨日のバックアップから戻すと、今日入った予約は消えます。

```mermaid
flowchart LR
  T["毎日 3:00<br>バックアップを取る"] --> V["確かめる<br>壊れていない？読める？"]
  V --> K["置く<br>別の場所にも"]
  K --> R["古いものを消す<br>7日分を残す"]
  R --> T
  K -. "事故のとき" .-> RS["戻す<br>（ふだんから練習しておく）"]
```

## 仕組みを知ろう

### 動いているデータベースを、コピーしてはいけない

データベースは、書き込みを速く安全にするため、データを**1つのファイルへすぐには書かない**ことがあります。SQLiteのWALモードでは、確定した変更をまず`cafe.db-wal`という別のファイルに書き、あとでまとめて`cafe.db`に移します。だから、`cafe.db`だけをコピーすると、最新の変更が抜け落ちます。書き込みの途中でコピーすると、壊れたファイルになることもあります。

データベースのバックアップは、データベース自身の**バックアップの機能**を使います。

| データベース | バックアップの機能 |
|---|---|
| SQLite | `sqlite3`の`backup()`、`sqlite3`コマンドの`.backup` |
| PostgreSQL | `pg_dump`（データベースを、作り直すためのSQLやファイルに書き出す）、`pg_restore`で戻す |

### どこまで戻れればよいか

| 考えること | 意味 | こもれび珈琲の例 |
|---|---|---|
| **RPO**（目標復旧時点） | 事故のとき、どの時点のデータまで戻れればよいか。失ってよいデータの量 | 1日分の予約なら、電話で確かめ直せる → 1日1回 |
| **RTO**（目標復旧時間） | 事故から、どれくらいの時間で戻せればよいか | 開店前の1時間以内 |

RPOを短くするほど、バックアップを何度も取る必要があり、手間と費用が増えます。お店にとって、どれくらいなら困らないかを、店長と相談して決めます。

### 3-2-1の決まり

バックアップを、**3つ**持ち、**2種類**の記録場所に置き、**1つ**は別の場所（クラウドなど）に置く、という目安です。同じパソコンにだけ置いていると、パソコンが壊れたとき、データとバックアップが一緒に消えます。

```mermaid
flowchart TD
  DB[("本番のデータベース")] --> B1["1 同じサーバーの<br>別のフォルダ"]
  DB --> B2["2 別のディスク・<br>別のサーバー"]
  DB --> B3["3 別の場所<br>（クラウドのストレージなど）"]
  B3 -. "サーバーごと壊れても" .-> OK["ここから戻せる"]
```

!!! info "現場では"

    クラウドのデータベース（Amazon RDSなど）には、自動バックアップの機能があります。それでも、「何日分残るか」「どの時点に戻せるか」「戻すのに何分かかるか」は、設定と練習で自分たちが確かめます。年に何回か、実際にバックアップから別の環境に戻す**復元の訓練**をするチームも多くあります。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>バックアップ（Backup） | 事故に備えて、データの複製を別に取っておくこと |
| <span class="term-star">★</span>復元（Restore） | バックアップから、データを元の状態に戻すこと |
| <span class="term-star">★</span>RPO / RTO | どの時点まで戻れればよいか / どれくらいの時間で戻せればよいか |
| ☆WAL（Write-Ahead Logging） | 変更を先に別のファイル（ログ）に書いてから、本体に移す仕組み |
| ☆3-2-1の決まり | 3つのコピーを、2種類の記録場所に、1つは別の場所に置く、という目安 |

!!! question "考えてみよう　`I01-DB-005-Q1`"

    `copy_demo.py`を読んでください（まだ実行しません）。アプリが予約を100件書き込んで確定したあとで、`cafe.db`をコピーしています。

    - コピーした`copy.db`には、予約が何件入っていると思いますか。
    - 実行したあとで、結果がそうなった理由を、「フォルダの中」に表示されたファイルの名前を使って説明してください。

## 動かしてみよう

### 1. コピーでバックアップすると？

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/07-db/05-backup
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python copy_demo.py
```

```text
アプリが書き込んだ予約：100件（確定済み）
フォルダの中： ['cafe.db', 'cafe.db-shm', 'cafe.db-wal']
copy.db：読めません（no such table: reservations）
backup.db：予約 100 件
```

コピーしたファイルには、予約どころか、表さえありませんでした。バックアップの機能を使った`backup.db`には、100件そろっています。

### 2. PostgreSQLのバックアップと復元

Dockerで練習用のPostgreSQLを起動し、表を作ってから、`pg_dump`で書き出します。

```bash
docker run -d --name uitho-pg -e POSTGRES_PASSWORD=practice postgres:18
docker exec uitho-pg psql -U postgres -c "CREATE TABLE seats (slot text PRIMARY KEY, left_count int NOT NULL CHECK (left_count >= 0)); INSERT INTO seats VALUES ('2/14 18:30', 5);"
docker exec uitho-pg pg_dump -U postgres -t seats postgres
```

起動した直後は、`psql`が「接続できません」となることがあります。数秒待ってから、もう一度実行しましょう。`pg_dump`の出力のうち、主なところは次のとおりです（`--`で始まる説明の行や、設定の行は省いています）。

```text
CREATE TABLE public.seats (
    slot text NOT NULL,
    left_count integer NOT NULL,
    CONSTRAINT seats_left_count_check CHECK ((left_count >= 0))
);
COPY public.seats (slot, left_count) FROM stdin;
2/14 18:30    5
\.
ALTER TABLE ONLY public.seats
    ADD CONSTRAINT seats_pkey PRIMARY KEY (slot);
```

表を作り直すSQLと、データが書き出されています。次は、専用の形式（`-Fc`）で書き出し、**別のデータベース**に戻して確かめます。

```bash
docker exec uitho-pg pg_dump -U postgres -Fc -f /tmp/cafe.dump postgres
docker exec uitho-pg createdb -U postgres restore_test
docker exec uitho-pg pg_restore -U postgres -d restore_test /tmp/cafe.dump
docker exec uitho-pg psql -U postgres -d restore_test -c "SELECT * FROM seats;"
```

```text
    slot    | left_count
------------+------------
 2/14 18:30 |          5
(1 row)
```

本番に上書きせず、別の場所に戻して確かめるのが、安全な復元の練習です。確かめたら、練習用のPostgreSQLを消します。

```bash
docker rm -f uitho-pg
```

## 自分で書いてみよう　`I01-DB-005-H1`

Issue #58のために、SQLiteのバックアップの仕組みを作ります。

```mermaid
flowchart TD
  M["make_backup(db, dir, now)<br>cafe-20270214-0300.db"] --> V{"verify(path)<br>読める？壊れていない？"}
  V -->|"True"| R["rotate(dir, keep=7)<br>新しい7個を残す"]
  V -->|"False"| A["知らせる（このレッスンでは扱わない）"]
  X["事故"] --> RS{"restore(backup, db)<br>まず verify"}
  RS -->|"壊れている"| E["ValueError<br>今のデータは変えない"]
  RS -->|"大丈夫"| OK["backup の機能で戻す"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`backup.py`に、データベースのバックアップを作り、確かめ、古いものを消し、戻す関数を書きます。

- `backup_name`・`make_backup`：日時の入った名前で、バックアップを作る
- `verify`：バックアップが壊れていないかを確かめる
- `rotate`：新しい7つを残して、古いバックアップを消す
- `restore`：確かめてから、バックアップを元に戻す

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 日時をファイル名にする・名前の形を確かめる | `backup_name`で名前を作り、`rotate`で、その形の名前のファイルだけを選ぶ |
| 2 | SQLiteのバックアップと、壊れていないかの確認 | `make_backup`・`restore`で写し、`verify`で確かめる |
| 3 | 新しいものを残す | `rotate`で、古いほうだけを選んで消す |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 日時をファイル名にする・名前の形を確かめる

**目的：** `backup_name`は、`cafe-20270214-0300.db`のように日時の入った名前を作ります。`rotate`は、フォルダの中のファイルのうち、この形の名前のものだけを扱い、ほかのファイルには触りません。

`f"{日時:%Y%m%d-%H%M}"`は、年・月・日・時・分を、0をうめた数字で並べます。正規表現の`\d{8}`は「数字がちょうど8つ」です。

```pycon
>>> from datetime import datetime
>>> import re
>>> now = datetime(2027, 2, 14, 3, 0)
>>> f"cafe-{now:%Y%m%d-%H%M}.db"
'cafe-20270214-0300.db'
>>> NAME = re.compile(r"^cafe-\d{8}-\d{4}\.db$")
>>> bool(NAME.match("cafe-20270214-0300.db"))
True
>>> bool(NAME.match("notes.txt"))
False
```

| 行 | すること |
|---|---|
| `f"cafe-{now:%Y%m%d-%H%M}.db"` | 年・月・日・時・分を、0をうめた数字で並べる（`backup_name`） |
| `re.compile(r"^cafe-\d{8}-\d{4}\.db$")` | 「`cafe-`、数字8つ、`-`、数字4つ、`.db`」の形 |
| `NAME.match("cafe-…db")`・`NAME.match("notes.txt")` | バックアップの名前なら合う。ほかのファイルは合わない（`rotate`で触らない） |

#### 2. SQLiteのバックアップと、壊れていないかの確認

**目的：** 使っている最中のデータベースのファイルをそのままコピーすると、書きかけの中身を写してしまうことがあります。`make_backup`と`restore`は、SQLiteの安全な写し方を使います。`verify`は、写したものが壊れていないかを調べます。

`元.backup(先)`は、動いているデータベースからでも、安全に中身を写します。`PRAGMA integrity_check`は、データベースが壊れていないかを調べ、問題がなければ`"ok"`を返します。

```pycon
>>> import sqlite3
>>> src = sqlite3.connect(":memory:")
>>> src.executescript("CREATE TABLE reservations (id INTEGER); INSERT INTO reservations VALUES (1), (2);")
<sqlite3.Cursor object at 0x10a12aec0>
>>> dest = sqlite3.connect(":memory:")
>>> src.backup(dest)
>>> dest.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
2
>>> dest.execute("PRAGMA integrity_check").fetchone()[0]
'ok'
```

| 行 | すること |
|---|---|
| `src`・`dest` | 写す元と写す先のデータベース（ここでは両方メモリの中） |
| `src.backup(dest)` | 元の中身を、先にまるごと写す（`make_backup`・`restore`） |
| `SELECT COUNT(*) FROM reservations` | 写した先にも、2行ある |
| `PRAGMA integrity_check` | 壊れていなければ`'ok'`（`verify`） |

ファイルを読むだけで開くには、`sqlite3.connect(f"file:{パス}?mode=ro", uri=True)`と書きます（`ro`は読むだけ）。読めないときは`sqlite3.Error`（とその仲間）のエラーが出ます。

#### 3. 新しいものを残す

**目的：** `rotate`は、新しい7つを残して、それより古いバックアップを消します。名前に日時が入っているので、名前の順に並べれば古い順になります。

名前に日時が入っているので、`sorted`で並べると、古い順になります。`リスト[:-3]`は「後ろの3つ以外」、つまり古いほうです。

```pycon
>>> backups = sorted(["cafe-20270212-0300.db", "cafe-20270210-0300.db", "cafe-20270211-0300.db", "cafe-20270213-0300.db"])
>>> backups
['cafe-20270210-0300.db', 'cafe-20270211-0300.db', 'cafe-20270212-0300.db', 'cafe-20270213-0300.db']
>>> backups[:-3]
['cafe-20270210-0300.db']
>>> backups[-3:]
['cafe-20270211-0300.db', 'cafe-20270212-0300.db', 'cafe-20270213-0300.db']
```

| 行 | すること |
|---|---|
| `sorted([...])` | 名前の順に並べると、日時の古い順になる |
| `backups[:-3]` | 後ろの3つ以外。消すほう（`rotate`の`keep=3`のとき） |
| `backups[-3:]` | 後ろの3つ。残すほう |

消すときは、`パス.unlink()`でファイルを消します（元に戻せないので、消す前に、名前の形で確かめます）。

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `07-db/05-backup/backup.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 07-db/05-backup/backup.py
```

<!-- design:07-db/05-backup/backup.py -->
**`07-db/05-backup/backup.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。
2. `re`・`sqlite3`・`datetime`・`Path`を読み込み、バックアップの名前の形を決めます。

    ```python
    NAME = re.compile(r"^cafe-\d{8}-\d{4}\.db$")
    ```

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `backup_name(now)` | `cafe-20270214-0300.db`の形の名前を返す |
    | `make_backup(db_path, backup_dir, now)` | `backup_dir`がなければ作り、その中に`db_path`のバックアップを作って、パスを返す。ファイルのコピーではなく、`sqlite3`の`backup()`を使う |
    | `verify(path)` | データベースとして読めて、`PRAGMA integrity_check`が`ok`で、`reservations`の表が読めれば`True`。ないファイル・壊れたファイル・データベースでないファイルは`False`。ないファイルを作ってはいけない |
    | `rotate(backup_dir, keep=7)` | 名前が`NAME`の形のファイルのうち、新しい`keep`個を残して消し、消したファイルのリストを返す。形の違うファイルには触らない |
    | `restore(backup_path, db_path)` | `verify`で確かめ、だめなら`ValueError`にして何も変えない。大丈夫なら、`backup()`で`db_path`に戻す |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="07-db/05-backup/backup.py（ファイル全体の形）"
"""予約のデータベースのバックアップを取り、確かめ、古いものを消し、戻す。"""

import re
import sqlite3
from datetime import datetime
from pathlib import Path

NAME = re.compile(r"^cafe-\d{8}-\d{4}\.db$")


def backup_name(now: datetime) -> str:
    """バックアップのファイル名を返す。例：2027年2月14日3時0分 → cafe-20270214-0300.db"""
    ...  # 自分で書く


def make_backup(db_path: Path, backup_dir: Path, now: datetime) -> Path:
    """db_path のバックアップを backup_dir に作り、そのパスを返す。"""
    ...  # 自分で書く


def verify(path: Path) -> bool:
    """バックアップが、データベースとして読めて壊れていないなら True。"""
    ...  # 自分で書く


def rotate(backup_dir: Path, keep: int = 7) -> list[Path]:
    """新しい keep 個のバックアップを残して、古いものを消す。消したファイルのリストを返す。"""
    ...  # 自分で書く


def restore(backup_path: Path, db_path: Path) -> None:
    """バックアップから db_path に戻す。壊れたバックアップなら ValueError にして、何も変えない。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 日時を決まった形の文字にするのは`f"{now:%Y%m%d-%H%M}"`
- `src.backup(dest)`で、接続`src`のデータベースを、接続`dest`にまるごと写す
- `sqlite3.connect(path)`は、ないファイルを作ってしまう。先に`path.is_file()`で確かめる
- 壊れたファイルを開くと、`sqlite3.DatabaseError`などの例外になる。`except sqlite3.Error:`でまとめて受け取れる
- 名前に日時が入っているので、名前で並べると古い順になる
<!-- /design -->

```bash
python check.py I01-DB-005-H1
```

```text
✅ 1 バックアップの名前
✅ 2 動いているデータベースのバックアップ
✅ 3 壊れたバックアップを見分ける
✅ 4 古いバックアップを消す
✅ 5 戻せるが壊れていたら戻さない

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DB-005-Q2`"

    佐倉さんが、作った仕組みを見て、こう聞きました。

    > 「毎日3時にバックアップを取って、同じサーバーの`backups`フォルダに7日分残すんですよね。これで、どんな事故にも備えられますか？」

    - この仕組みで**戻せない**事故を、2つ挙げてください。
    - それぞれ、どうすれば備えられますか。

## Claudeと答え合わせしよう

```text
I01-DB-005-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 動いているデータベースは、ファイルのコピーではなく、データベースのバックアップの機能で取る
    - どこまで戻れればよいか（RPO）、どれくらいで戻せればよいか（RTO）から、決まりを考える
    - バックアップは、確かめて、別の場所にも置き、戻す練習をして、初めて役に立つ
    - 戻すときは、まず確かめる。本番に上書きする前に、別の場所に戻して試す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 「動いているデータベースのバックアップ」が不合格で、`no such table` | `shutil.copy`ではなく、`src.backup(dest)`を使っているか |
| 「壊れたバックアップを見分ける」で、ないファイルができてしまう | `sqlite3.connect`の前に、`path.is_file()`で確かめているか |
| `rotate`で`memo.txt`まで消える | `NAME.match(p.name)`で、名前の形が合うものだけを選んでいるか |
| `psql: error: connection to server … failed` | PostgreSQLの起動を待つ。数秒たってから、もう一度実行する |

!!! next "次のレベル"

    上級では、ある時点の直前まで戻す方法（PostgreSQLのWALアーカイブとPITR）、レプリカ（複製）のデータベースとの使い分け、復元の訓練の進め方を学びます。
