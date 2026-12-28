---
id: I01-DB-003
title: トランザクションと同時実行
level: 中級
area: データベース
required: true
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlite: "3.54"
  postgresql: "18.7"
  docker: "29.10"
sources:
  - title: "PostgreSQL Documentation：Transaction Isolation"
    url: "https://www.postgresql.org/docs/current/transaction-iso.html"
  - title: "PostgreSQL Documentation：Transactions（チュートリアル）"
    url: "https://www.postgresql.org/docs/current/tutorial-transactions.html"
  - title: "Python documentation：sqlite3 — Transaction control"
    url: "https://docs.python.org/3/library/sqlite3.html#sqlite3-controlling-transactions"
  - title: "Docker Hub：postgres（公式イメージ）"
    url: "https://hub.docker.com/_/postgres"
---

# トランザクションと同時実行

## このページでできるようになること

- トランザクションで、「全部成功するか、何もしなかったことにするか」をまとめられる
- 同時に実行されると起きる問題（更新の消失・売りすぎ）を、実際に起こして説明できる
- 「読んでから書く」をやめ、条件付きの`UPDATE`で同時実行に強い処理を書ける
- PostgreSQLの分離レベルの違いを、2つの画面で確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/03-transaction/schema.sql` | 最初からある（席と予約の表） |
| `07-db/03-transaction/booking_naive.py` | 最初からある（山田さんの予約の処理） |
| `07-db/03-transaction/rush.py` | 最初からある（30人が同時に予約したらを試す） |
| `07-db/03-transaction/booking_db.py` | 自分で作る（`I01-DB-003-H1`） |

## 案件の場面

!!! case "障害の報告　バレンタインの夜、5席に30人の予約"

    **森店長より：**
    2月14日18時半の枠は5席だけなのに、予約の画面から30人が予約できてしまいました！お断りの電話が大変でした…。
    管理画面では「残り4席」と出ていて、もう何が正しいのか分かりません。

    **北村さん：** 1人ずつ試したときは、ちゃんと満席で断っていたんだよね。**同時に**予約されたときの問題だ。山田さんの`booking_naive.py`を、まず手元で同じことを起こして確かめよう。

## まずイメージをつかもう

!!! analogy "例えると"

    残り1つのケーキを、2人の店員が同時に売る場面です。
    店員Aがショーケースを見て「1つある」と思い、レジに向かいます。そのあいだに店員Bも「1つある」と見て、レジに向かいます。2人とも売ってしまい、ケーキは1つなのに、注文は2つ入ります。
    **見てから売る**あいだに、ほかの人が割り込めることが問題です。防ぐには、「ケーキを**取りながら**数を確かめる」（取れた人だけが売る）ようにします。

    **例えが合わないところ：** 店員なら、売ったあとで気づいて謝れます。プログラムは、同時に何百件も処理するので、気づかないまま間違ったデータが残ります。しかも、1人ずつ試すテストでは起きないので、本番で初めて見つかります。

```mermaid
sequenceDiagram
  participant A as 予約A
  participant DB as データベース
  participant B as 予約B
  A->>DB: 残りは？
  DB-->>A: 1席
  B->>DB: 残りは？
  DB-->>B: 1席
  A->>DB: 残りを 0 にする・予約を記録
  B->>DB: 残りを 0 にする・予約を記録
  Note over DB: 1席に2人の予約<br>（Bの書き込みが、Aの分を上書き）
```

## 仕組みを知ろう

### トランザクション

**トランザクション**は、いくつかの操作を「1つのまとまり」として扱う仕組みです。

- 最後まで成功したら**確定**（コミット、`COMMIT`）
- 途中で失敗したら、まとまりの最初の状態に**取り消す**（ロールバック、`ROLLBACK`）

「席を1つ減らす」と「予約を記録する」は、片方だけ成功すると困ります。席だけ減って予約が記録されなければ、席が消えてしまいます。2つを1つのトランザクションにまとめます。

Pythonの`sqlite3`では、`with con:`の中で行った変更は、`with`を抜けるときにコミットされ、例外が起きたらロールバックされます。

### 読んでから書く、をやめる

| 書き方 | SQL | 同時に来ると |
|---|---|---|
| 読んでから書く | `SELECT left_count …`のあと、`UPDATE … SET left_count = 0` | 2人とも「1席」と読み、2人とも売る |
| 条件付きで書く | `UPDATE … SET left_count = left_count - 1 WHERE … AND left_count >= 1` | 先に書いた人だけが成功。後の人は「0行更新」になる |

条件付きの`UPDATE`は、データベースが**1つの操作として**「確かめて減らす」を行います。あいだに割り込まれません。何行を書きかえたか（`rowcount`）を見れば、席を取れたかが分かります。

```mermaid
flowchart TD
  U["UPDATE seats SET left_count = left_count - 1<br>WHERE slot = ? AND left_count >= 1"] --> Q{"書きかえた行の数<br>rowcount"}
  Q -->|"1"| OK["席を取れた<br>→ 予約を記録 → COMMIT"]
  Q -->|"0"| NG["満席<br>→ False（何も変えない）"]
  OK -. "記録に失敗したら" .-> RB["ROLLBACK<br>席の数も元に戻る"]
```

### 分離レベル

同時に動くトランザクションどうしが、お互いの変更をどこまで見るかを、**分離レベル**といいます。PostgreSQLの初期設定は`READ COMMITTED`です。

| 分離レベル | 読み取り | 同じ行を同時に書きかえると |
|---|---|---|
| `READ COMMITTED`（初期設定） | 文を実行するたびに、その時点でコミットされた値を見る | 後の人は待ち、前の人のコミット後に書く（読んだ値が古くても気づかない） |
| `REPEATABLE READ` | トランザクションの最初に見た値を、ずっと見る | 後の人は`could not serialize access`のエラーになる。やり直しが必要 |

分離レベルを上げると安全になりますが、エラーになったトランザクションを**やり直す処理**が必要です。この案件のように1つの`UPDATE`で書ける処理は、条件付きの`UPDATE`がいちばん簡単で確実です。

!!! info "現場では"

    同時実行のバグは、テストで見つけにくく、本番で人が増えたとき（セール・予約開始の瞬間）に起きます。在庫・残高・席・ポイントのように「数を減らす」処理は、レビューで必ず「同時に2人が来たら？」と確かめます。`SELECT … FOR UPDATE`で、読んだ行に鍵をかける方法もよく使われます。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>トランザクション（Transaction） | 複数の操作を、全部成功か全部取り消しかの1つのまとまりにする仕組み |
| <span class="term-star">★</span>コミット / ロールバック | トランザクションの変更を確定する / 取り消す |
| <span class="term-star">★</span>更新の消失（Lost update） | 同時に書きかえたとき、片方の変更が上書きされて消えること |
| <span class="term-star">★</span>分離レベル（Isolation level） | 同時に動くトランザクションが、お互いの変更をどこまで見るかの決まり |
| ☆ACID | トランザクションが守る4つの性質（原子性・一貫性・独立性・永続性）の頭文字 |
| ☆競合状態（Race condition） | 処理の順番やタイミングによって、結果が変わってしまう状態 |

!!! question "考えてみよう　`I01-DB-003-Q1`"

    `booking_naive.py`を読んでください（まだ実行しません）。

    - 1人ずつ予約すると、満席で正しく断れます。それなのに、30人が同時に予約すると、なぜ30人とも予約できてしまうのでしょうか。上の図を使って説明してください。
    - 管理画面の「残り4席」は、なぜ「残り0席」にならなかったのでしょうか。

## 動かしてみよう

### 1. 障害を手元で起こす

`rush.py`は、残り5席に30人が一斉に予約する場面を、30個のスレッド（同時に動く処理）で作ります。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/07-db/03-transaction
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python rush.py booking_naive
```

```text
席の数：5　予約できたと返事した人：30人
予約の表の行：30行　残りの席：4
NG：席の数と予約の数が合いません
```

店長の報告と同じことが起きました。残りの席の数は、実行するたびに変わります（2や3になることもあります）。**タイミングによって結果が変わる**ことは、同時実行のバグの特徴です。

### 2. PostgreSQLで、2つの画面から同時に操作する

本番でよく使うPostgreSQLを使い、同じことを2つのターミナルから起こしてみます。Dockerで、練習用のPostgreSQLを起動します。

```bash
docker run -d --name uitho-pg -e POSTGRES_PASSWORD=practice postgres:18
docker exec -it uitho-pg psql -U postgres
```

`postgres=#`と出たら、表を作ります。

```sql
CREATE TABLE seats (slot text PRIMARY KEY, left_count int NOT NULL CHECK (left_count >= 0));
INSERT INTO seats VALUES ('2/14 18:30', 1);
```

もう1つターミナルを開き、同じく`docker exec -it uitho-pg psql -U postgres`で入ります。2つの画面を**A**・**B**として、上から順番に1行ずつ実行します。

| 順番 | 画面A | 画面B |
|---|---|---|
| 1 | `BEGIN;` | |
| 2 | `SELECT left_count FROM seats WHERE slot='2/14 18:30';` → `1` | |
| 3 | | `BEGIN;` |
| 4 | | `SELECT left_count FROM seats WHERE slot='2/14 18:30';` → `1` |
| 5 | `UPDATE seats SET left_count = 0 WHERE slot='2/14 18:30';` | |
| 6 | `COMMIT;` | |
| 7 | | `UPDATE seats SET left_count = 0 WHERE slot='2/14 18:30';` → `UPDATE 1` |
| 8 | | `COMMIT;` |

AもBも「1席ある」と読み、どちらも`UPDATE 1`（成功）になりました。1席に2人です。

次に、`UPDATE seats SET left_count = 1;`で席を戻し、**条件付きのUPDATE**で同じことをします。

| 順番 | 画面A | 画面B |
|---|---|---|
| 1 | `BEGIN;` | |
| 2 | `UPDATE seats SET left_count = left_count - 1 WHERE slot='2/14 18:30' AND left_count >= 1;` → `UPDATE 1` | |
| 3 | | `BEGIN;` |
| 4 | | 同じUPDATEを実行 → **止まって待つ** |
| 5 | `COMMIT;` | |
| 6 | | 待っていたUPDATEが終わる → `UPDATE 0` |
| 7 | | `COMMIT;` |

Bは、Aのコミットを待ってから、「残りが1以上」の条件をもう一度確かめ、`UPDATE 0`（取れなかった）になりました。

最後に、席を戻して、1つ目の表の`BEGIN;`を`BEGIN ISOLATION LEVEL REPEATABLE READ;`に変えて試してみましょう。7番で、Bは次のエラーになります。

```text
ERROR:  could not serialize access due to concurrent update
```

試し終わったら、両方の画面で`\q`を入力して抜け、練習用のPostgreSQLを消します。

```bash
docker rm -f uitho-pg
```

## 自分で書いてみよう　`I01-DB-003-H1`

障害を直した、予約と取り消しの処理を書きます。

```mermaid
flowchart TD
  C["cancel(path, reservation_id)"] --> D["DELETE FROM reservations<br>WHERE id = ? RETURNING slot"]
  D --> Q{"消せた？"}
  Q -->|"消せなかった<br>（もうない）"| F["False"]
  Q -->|"消せた"| U["その slot の left_count を 1 増やす"]
  U --> T["COMMIT → True"]
```

**作るファイル：** `07-db/03-transaction/booking_db.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 07-db/03-transaction/booking_db.py
```

<!-- design:07-db/03-transaction/booking_db.py -->
**`07-db/03-transaction/booking_db.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import sqlite3`を書きます。
2. 次の関数を、**中身を自分で考えて**書きます。どちらも、関数の中で`sqlite3.connect(path, timeout=10)`を使って接続し、最後に必ず閉じます。

    | 関数 | すること |
    |---|---|
    | `reserve(path, slot, name)` | 席を1つ減らし、予約を記録する。2つを1つのトランザクションで行う。予約できたら`True`、満席なら`False`。記録に失敗したら（名前が空など）、席の数も元に戻す |
    | `cancel(path, reservation_id)` | 予約を消し、その枠の席を1つ戻す。2つを1つのトランザクションで行う。取り消せたら`True`、その予約がなければ`False`。同じ予約を同時に何回取り消しても、席は1つだけ戻る |

**書き方のヒント**

- `with con:`の中で変更すると、成功ならコミット、例外ならロールバックされる（接続は閉じないので、`try`・`finally`で`con.close()`する）
- `cur = con.execute("UPDATE …")`のあと、`cur.rowcount`で書きかえた行の数が分かる
- `DELETE … RETURNING slot`は、消した行の`slot`を返す。消せなかったら`fetchone()`が`None`
- `cancel`も「読んでから消す」ではなく、「消せたかどうか」で決める
<!-- /design -->

書けたら、同じ場面で試します。

```bash
cd 07-db/03-transaction
python rush.py booking_db
```

```text
席の数：5　予約できたと返事した人：5人
予約の表の行：5行　残りの席：0
OK：席の数だけ予約できました
```

何回実行しても、5人だけになることを確かめましょう。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DB-003-H1
```

```text
✅ 1 予約できて満席なら断る
✅ 2 途中で失敗したら席の数も元に戻る
✅ 3 30人が同時に予約しても5席を超えない
✅ 4 取り消すと席が戻る
✅ 5 同時に取り消しても席は1つだけ戻る

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DB-003-Q2`"

    山田さんが、次のように言いました。

    > 「`SELECT`と`UPDATE`のあいだに割り込まれるなら、Pythonの`threading.Lock`で、`reserve`の中を1人ずつしか通れないようにすれば直りますよね？」

    - 今の`rush.py`のテストなら、それで直ります。でも、本番では直らないことがあります。どんなときでしょうか。
    - データベースの側で守ることの良さを説明してください。

## Claudeと答え合わせしよう

```text
I01-DB-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 一緒に成功しなければ困る操作は、1つのトランザクションにまとめる。失敗したらロールバックで元に戻る
    - 「読んでから書く」のあいだには、ほかの処理が割り込める。条件付きの`UPDATE`で「確かめて書く」を1つの操作にする
    - 分離レベルを上げると安全になるが、エラーになったときのやり直しが必要
    - 同時実行のバグは、1人ずつのテストでは見つからない。同時に動かして確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `sqlite3.OperationalError: database is locked` | `sqlite3.connect(path, timeout=10)`のように、待つ時間を指定したか。接続を閉じ忘れていないか |
| 「途中で失敗したら席の数も元に戻る」が不合格 | 席を減らしたあと、予約を記録する前に`commit`していないか |
| `rush.py`で、たまに6人になる | まだ「読んでから書く」になっていないか。`rowcount`で判断しているか |
| `docker: Error response from daemon: Conflict. The container name "/uitho-pg" is already in use` | 前の練習のコンテナが残っている。`docker rm -f uitho-pg` |
| `Cannot connect to the Docker daemon` | Docker Desktopか`colima start`で、Dockerを起動したか |
| `psql: error: connection to server … failed` | PostgreSQLが起動するまで、数秒かかる。少し待ってから、もう一度実行する |

!!! next "次のレベル"

    上級では、`SELECT … FOR UPDATE`などのロックの種類、デッドロックの見つけ方、`SERIALIZABLE`の分離レベルとやり直しの書き方、複数のデータベースにまたがる処理を学びます。
