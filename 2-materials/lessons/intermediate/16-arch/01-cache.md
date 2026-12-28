---
id: I01-ARCH-001
title: キャッシュで速くする
level: 中級
area: システム設計
required: true
time_min: 70
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  redis: "8.12"
  redis-py: "8.2"
sources:
  - title: "Redis Docs：SET"
    url: "https://redis.io/docs/latest/commands/set/"
  - title: "Redis Docs：TTL"
    url: "https://redis.io/docs/latest/commands/ttl/"
  - title: "Redis Docs：redis-py guide"
    url: "https://redis.io/docs/latest/develop/clients/redis-py/"
  - title: "AWS：Caching Best Practices"
    url: "https://aws.amazon.com/caching/best-practices/"
---

# キャッシュで速くする

## このページでできるようになること

- キャッシュアサイド（必要になったら、キャッシュへ置くやり方）を書ける
- 期限（TTL）と、書きかえたときに消す（無効化）を組み合わせて、古いデータを返さないようにできる
- キャッシュが止まっても、システム全体は止まらないように作れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `16-arch/01-cache/menu_db.py` | 最初からある（時間のかかるデータベースのつもり。1回の読み出しに0.3秒） |
| `16-arch/01-cache/fake_redis.py` | 最初からある（練習用のRedisの代わり。本物と同じ形で呼べる） |
| `16-arch/01-cache/run_peak.py` | 最初からある（ランチのピークを、3つのやり方で比べる） |
| `16-arch/01-cache/cache.py` | 自分で作る |

## 案件の場面

!!! case "Issue #75　「お昼になると、メニューの表示が遅い」"

    **森店長より：**
    11時半を過ぎると、スマホでメニューを開くのに何秒もかかります。お客さまに「固まってる？」と聞かれました。

    **佐倉さん：** メニューは1日に数回しか変わらないのに、見られるたびにデータベースから読んでいるんだ。一度読んだら**キャッシュ**に置いて、しばらくはそこから返そう。ただし、値段を変えたのに古い値段が出たら、もっと大きな問題になる。速さと正しさを、両方守る作り方を考えよう。

!!! info "初級の復習"

    キャッシュの役目と、LRU（いちばん長く使っていないものを捨てる）は、初級の「[IT周辺領域を見渡そう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/16-map/01-landscape/)」で作りました。Redisは、中級の「[Docker Composeで組み立てる](../08-virt/02-compose.md)」で、予約APIのキャッシュとして使いました。

## まずイメージをつかもう

!!! analogy "例えると"

    キャッシュは、**レジの横に貼ったメニュー表のコピー**です。

    - お客さまに聞かれるたびに、奥の事務所の帳簿（データベース）を見に行くと、時間がかかります
    - 一度コピーを作ってレジの横に貼れば、すぐ答えられます（**キャッシュアサイド**）
    - コピーには「30分で捨てる」と書いておきます（**TTL**）。いつか必ず作り直されます
    - 値段を変えたら、帳簿を直してから、コピーを剥がします（**無効化**）。次に聞かれたとき、新しいコピーが作られます

    **例えが合わないところ：** レジは1つですが、本当のシステムでは何台ものサーバーが同時にコピーを作ったり剥がしたりします。そのため、順番を間違えると、剥がした直後に古いコピーが貼り直されることがあります。

```mermaid
flowchart LR
  REQ["メニューを見たい"] --> GET{"キャッシュに<br>ある？"}
  GET -->|"ある（ヒット）"| RET["すぐ返す"]
  GET -->|"ない（ミス）"| DB["データベースから読む<br>0.3秒"]
  DB --> SET["キャッシュに置く<br>期限 30秒"]
  SET --> RET
```

## 仕組みを知ろう

### キャッシュアサイド

アプリが自分で「キャッシュを見る → なければデータベース → キャッシュに置く」を行うやり方です。AWSのキャッシュの解説では、最も広く使われている形として紹介されています。

Redisには文字列（や数）を入れます。辞書はそのまま入らないので、JSONの文字列にします。

```python
import json

cached = store.get("menu:v1")            # なければ None
if cached is not None:
    return json.loads(cached)
menu = db.load_menu()
store.set("menu:v1", json.dumps(menu), ex=30)   # 30秒で消える
```

| Redisの操作 | 意味 |
|---|---|
| `SET key value EX 30` | 値を入れて、30秒の期限を付ける（redis-pyでは`set(key, value, ex=30)`） |
| `GET key` | 値を取り出す。ない・期限切れなら空（redis-pyでは`None`） |
| `DEL key` | 消す |
| `TTL key` | 残りの秒数。期限がなければ-1、キーがなければ-2 |

### 古いデータを返さない工夫

```mermaid
sequenceDiagram
  participant A as 店長（値段を変える）
  participant DB as データベース
  participant C as キャッシュ
  participant B as お客さま
  A->>DB: ラテを580円に
  A->>C: menu:v1 を消す
  B->>C: メニュー？
  C-->>B: ない
  B->>DB: 読む（580円）
  B->>C: 置く（580円）
```

| 工夫 | 守れること | 残る心配 |
|---|---|---|
| 期限（TTL） | 消し忘れても、期限が来れば必ず新しくなる | 期限までは、古いまま |
| 書きかえたら消す（無効化） | 書きかえた直後から、新しい値になる | 書きかえる場所が増えると、消し忘れが出る |
| 両方 | 消し忘れの保険として、TTLが働く | 期限の長さを決める必要がある |

**順番が大事です。** 先にキャッシュを消してから、データベースを書きかえるとします。その間に別のお客さまが読みに来ると、まだ古いデータベースの値を読み、キャッシュに置き直してしまいます。データベースを先に書きかえ、その後でキャッシュを消します。

### キャッシュは「無くても動く」もの

キャッシュは速くするための仕組みで、正しいデータの置き場所はデータベースです。Redisが止まったときにアプリ全体がエラーになるなら、キャッシュが新しい弱点になっています。キャッシュを読めないときは、遅くてもデータベースから答えます。

!!! info "現場では"

    - キーには、`menu:v1`のように、種類と版を入れます。データの形を変えたら`v2`にすると、古い形のキャッシュを読まずに済みます
    - 人気のキーの期限が切れた瞬間に、大勢が同時にデータベースへ行く問題（thundering herd）があります。期限を少しずつずらす、1人だけが作り直す、などで防ぎます
    - キャッシュの効き目は、ヒット率（キャッシュから返せた割合）とデータベースの負荷で測ります

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>キャッシュアサイド（Cache-aside） | 必要になったときに、アプリがデータベースから読んでキャッシュに置くやり方 |
| <span class="term-star">★</span>TTL（Time To Live） | キャッシュの期限。過ぎると自動で消える |
| <span class="term-star">★</span>無効化（Invalidation） | 元のデータが変わったときに、キャッシュを消すこと |
| ☆ヒット率（Hit rate） | 読み出しのうち、キャッシュから返せた割合 |

!!! question "考えてみよう　`I01-ARCH-001-Q1`"

    北村さんは「値段を変えたのに古い値段が出るなら、TTLを1秒にすればいい」と言いました。

    - TTLを1秒にすると、何が良くなり、何が悪くなりますか。
    - メニューと、「いま空いている席の数」では、キャッシュの仕方をどう変えますか。

## 自分で書いてみよう　`I01-ARCH-001-H1`

メニューをキャッシュする`cache.py`を作ります。

```mermaid
flowchart TD
  G["get_menu(store, db)"] --> G1["store.get → あれば json.loads"]
  G --> G2["なければ db.load_menu →<br>store.set（ex=30）"]
  G --> G3["store が止まっていたら<br>db.load_menu"]
  U["update_price(store, db, item, price)"] --> U1["① db.update_price"]
  U1 --> U2["② store.delete"]
```

**作るファイル：** `16-arch/01-cache/cache.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/16-arch/01-cache
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
touch cache.py
```

<!-- design:16-arch/01-cache/cache.py -->
**`16-arch/01-cache/cache.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`json`と`logging`を読み込みます。
2. 定数`MENU_KEY = "menu:v1"`と`TTL_SECONDS = 30`を作ります。
3. 関数`get_menu(store, db)`：
    - `store.get(MENU_KEY)`で取り出し、あれば`json.loads`して返す
    - なければ`db.load_menu()`で読み、`store.set(MENU_KEY, json.dumps(menu), ex=TTL_SECONDS)`で置いて、返す
    - `store`の操作でエラーが起きたら、警告のログを出して、`db.load_menu()`の結果を返す
4. 関数`update_price(store, db, item, price)`：まず`db.update_price(item, price)`でデータベースを変えます。その後で、`store.delete(MENU_KEY)`でキャッシュを消します。

**書き方のヒント**

- 本物のRedisが止まったときのエラー（`redis.exceptions.ConnectionError`）は、Pythonに最初からある`ConnectionError`の仲間ではありません。練習用の`fake_redis.py`も同じにしてあります。キャッシュのエラーは`except Exception as e:`でまとめて受けます
- ログは`log = logging.getLogger(__name__)`を作り、`log.warning("キャッシュを読めません（%s）", e)`のように出します
<!-- /design -->

できたら、ピークの60秒（0.2秒ごとに1回、合計300回）を比べます。20秒の時点で、ラテの値段を550円から580円に変えます。

```bash
python run_peak.py
```

```text
キャッシュなし：DB読み出し 300回、待ち時間の合計 90.0秒、古い値段を返した回数 0回
キャッシュ（TTLだけ）：DB読み出し 2回、待ち時間の合計 0.6秒、古い値段を返した回数 52回
キャッシュ＋無効化：DB読み出し 3回、待ち時間の合計 0.9秒、古い値段を返した回数 0回
```

- キャッシュで、データベースの読み出しが300回から2〜3回に減りました
- TTLだけだと、値段を変えてから期限が切れるまでの約10秒間、古い値段を返しています
- 無効化を足すと、読み出しは1回増えますが、古い値段は0回です

### 本物のRedisで試す（任意）

同じ`cache.py`が、本物のRedisでもそのまま動きます。Dockerで起動します。

```bash
docker run -d --rm --name cafe-redis -p 127.0.0.1:6379:6379 redis:8
python -m pip install redis
python run_peak.py --redis
docker exec cafe-redis redis-cli TTL menu:v1
docker stop cafe-redis
```

```text
本物の Redis を使います（TTL は本物の時計で数えるので、偽物の時計の60秒の間には切れません）
キャッシュなし：DB読み出し 300回、待ち時間の合計 90.0秒、古い値段を返した回数 0回
キャッシュ（TTLだけ）：DB読み出し 1回、待ち時間の合計 0.3秒、古い値段を返した回数 200回
キャッシュ＋無効化：DB読み出し 2回、待ち時間の合計 0.6秒、古い値段を返した回数 0回
30
```

本物のRedisは本当の時計で期限を数えます。そのため、TTLだけのやり方では、値段を変えた後の200回すべてが古い値段になりました。無効化がないと、期限が切れるまで古いままです。最後の`30`は、残りの期限（秒）です。`--rm`を付けたので、止めるとコンテナは消えます。`-p 127.0.0.1:6379:6379`は、自分のパソコンの中からだけつなげる指定です。練習のRedisにはパスワードがないので、同じネットワークのほかの機械からは見えないようにしています。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-ARCH-001-H1
```

```text
✅ 1 二回目はキャッシュから返す
✅ 2 期限を付ける
✅ 3 値段を変えたらすぐ新しい値段を返す
✅ 4 データベースを先に変えてからキャッシュを消す
✅ 5 キャッシュが止まってもメニューを返す

合格：5/5。Claudeと答え合わせをしてみよう。
```

チェックは、練習用のRedisとデータベースの操作の順番を記録して、データベースを先に変えたかも確かめます。

!!! question "考えてみよう　`I01-ARCH-001-Q2`"

    予約APIのサーバーを3台に増やしました。山田さんは、Redisをやめて、各サーバーのメモリ（Pythonの辞書）にメニューをキャッシュしようと提案しました。

    - 速さの点では、どちらが有利ですか。
    - 値段を変えたとき、何が起きますか。`update_price`は、どのサーバーのキャッシュを消せますか。

## Claudeと答え合わせしよう

```text
I01-ARCH-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - キャッシュアサイド：見る → なければデータベース → 期限付きで置く
    - 書きかえたら、データベースを先に変えて、キャッシュを消す。TTLは消し忘れの保険
    - 正しいデータはデータベースにある。キャッシュは無くても動くように作る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `TypeError`（入れられるのは文字列や数だけ） | 辞書を`json.dumps`で文字列にしたか |
| 2回目も値段が文字列になる・辞書にならない | 取り出した後に`json.loads`したか |
| 値段を変えても古いまま | `update_price`でキャッシュを消したか。キーの名前が同じか |
| `--redis`で`ConnectionError` | `docker ps`でRedisが動いているか。ポート6379が他で使われていないか |

!!! next "次のレベル"

    上級では、書き込みもキャッシュに通すやり方（write-through）、thundering herdの防ぎ方、CDNでのキャッシュ、Redisの冗長化（レプリカ・クラスタ）を学びます。
