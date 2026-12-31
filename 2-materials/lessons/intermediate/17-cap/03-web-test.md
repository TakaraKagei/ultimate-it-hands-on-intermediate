---
id: I01-CAP-003
title: 画面とテスト
level: 中級
area: 総合プロジェクト
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  fastapi: "0.168"
  node: "26"
sources:
  - title: "FastAPI Docs：Testing"
    url: "https://fastapi.tiangolo.com/tutorial/testing/"
  - title: "MDN：Window.sessionStorage"
    url: "https://developer.mozilla.org/en-US/docs/Web/API/Window/sessionStorage"
  - title: "MDN：Node.textContent"
    url: "https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent"
---

# 画面とテスト

## このページでできるようになること

- ログイン・予約・一覧・取り消しの画面を、APIにつなげて作れる
- 受け入れ条件を、APIの自動テストにできる
- 自分のテストが、まちがいを本当に見つけられるかを確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `17-cap/app/main.py`・`db/schema.sql` | 01・02で作った（APIとテーブル） |
| `17-cap/app/web.py` | 最初からある（APIに画面を足して配る） |
| `17-cap/app/static/index.html`・`view.js`・`app.js` | 自分で作る（画面） |
| `17-cap/app/tests/test_api.py` | 自分で作る（APIのテスト） |

!!! mydiagram "今回作るアーキテクチャ"

    17章の最初に描いた自分の構成図（`17-cap/01-design/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の予約の画面と、APIのテストです
    - 図に、テスト（tests/test_api.py）からAPIへの矢印を描き足そう

## 案件の場面

!!! case "Issue #92　「お客さまが使える形にする」"

    **森店長より：**
    APIができたと聞きましたが、私には`curl`は使えません。スマホで予約できる画面がほしいです。それと、来月メニューの値段を変えるときに、予約の仕組みが壊れないか心配です。

    **佐倉さん：** 画面を作って、APIにつなげよう。心配への答えは**自動テスト**だ。01で書いた受け入れ条件を、そのままテストにする。テストがあれば、変更のたびに数秒で「壊れていない」を確かめられる。テストを書いたら、そのテストが本当にまちがいを見つけられるかも確かめるよ。

!!! info "初級の復習"

    画面からAPIを呼ぶ方法は、中級の「[画面からAPIを呼ぶ](../06-web/03-fetch.md)」で、テストを先に書いて確かめる方法は、「[テストを先に書いて頼む](../15-aidev/01-test-first.md)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    画面とテストは、**お店の入口と、開店前の点検表**です。

    - 画面は入口です。お客さまは、厨房（API）の中を知らなくても、入口から注文できます
    - 点検表（テスト）には「冷蔵庫は5℃以下」「レジのお釣りは足りている」のように、確かめることが並んでいます。毎朝、上から順に確かめます
    - 点検表が本当に役に立つかは、わざと冷蔵庫の温度を上げてみると分かります。「異常」と気づけない点検表は、ないのと同じです

    **例えが合わないところ：** お店の点検は人が行いますが、テストはコンピュータが数秒で全部確かめます。だから、変更のたびに何度でも実行できます。

```mermaid
flowchart LR
  B["ブラウザ<br>index.html・app.js"] -->|"fetch<br>Authorization: Bearer"| W["web.py<br>/ と /static"]
  W --> M["main.py<br>API"]
  M --> D[("SQLite")]
  T["tests/test_api.py"] -->|"TestClient"| M
```

## 仕組みを知ろう

### 画面の役割を分ける

| ファイル | 役割 | 確かめ方 |
|---|---|---|
| `index.html` | フォームと一覧の場所 | ブラウザで見る |
| `view.js` | 文やデータを作る関数（時刻の選択肢、予約の文、エラーの文、見出し） | Node.jsで関数を呼んで確かめられる |
| `app.js` | 画面の部品とAPIをつなぐ（ボタンを押したら`fetch`） | ブラウザで操作する |

画面の部品に触らない関数を`view.js`に分けると、ブラウザを開かずに確かめられます。

### トークンの置き場所と、画面に文を出す方法

- トークンは`sessionStorage`に置きます。MDNによると、`sessionStorage`のデータはページのセッション（タブ）ごとで、タブを閉じると消えます
- APIから来た文を画面に出すときは`textContent`を使います。`innerHTML`に入れると、文の中のHTMLが動いてしまいます（11章のXSS）。XSSがあると、`sessionStorage`のトークンも盗まれます

このレッスンで新しく使うJavaScriptの書き方です（`export`・`import`・`fetch`などは06章03で見ました）。

```javascript title="一般形"
sessionStorage.setItem("名前", 値);      // タブの中だけに、値を置く
sessionStorage.getItem("名前")           // 置いた値（なければ null）
sessionStorage.removeItem("名前");       // 値を消す

await fetch(パス, { method: "メソッド", headers: { "見出しの名前": 値 }, body: 送る文字 });   // GET 以外は method を書く

for (let 変数 = 始め; 条件; 変数 += 増やす数) {   // 条件が成り立つあいだ、くり返す
  配列.push(値);                         // 配列の最後に足す
}
String(数).padStart(けた数, "0")         // 足りないけたを、前に 0 を付けてそろえる
Math.floor(数)                           // 小数を切り捨てる
new Option(見える文字, 値)               // select の選択肢を作る（要素.append で足す）
```

HTMLの`select`（選ぶ欄）は、`<select id="名前" name="名前"></select>`と書き、中の`<option>`をJavaScriptで足します。`for`と`padStart`は、Node.jsの対話モード（`node`）で試せます。

```js
> String(9).padStart(2, "0")
'09'
> Math.floor(570 / 60)
9
> const slots = []
undefined
> for (let m = 600; m <= 660; m += 30) { slots.push(m) }
3
> slots
[ 600, 630, 660 ]
```

`for`の行のあとの`3`は、最後の`push`が返した配列の長さです。気にしなくてかまいません。

```mermaid
sequenceDiagram
  participant U as お客さま
  participant JS as app.js
  participant API
  U->>JS: ログイン
  JS->>API: POST /login
  API-->>JS: token
  JS->>JS: sessionStorage に保存
  U->>JS: 予約する
  JS->>API: POST /reservations（Bearer token）
  API-->>JS: 409 満席です（残り 2 席）
  JS->>U: textContent で知らせる
```

### 受け入れ条件をテストにする

01の表の1行が、テストの1つになります。

| 受け入れ条件（前提・操作・結果） | テスト |
|---|---|
| 12:00 に18席・4人で予約・満席と断られる | 8人・8人・2人を入れてから4人 → 409、2人 → 201 |
| 別のお客さまの予約・取り消す・見つからない | Aが作った予約をBが消す → 404 |

FastAPIの`TestClient`で、サーバーを起動せずにAPIを呼べます。テストごとに新しいデータベースを使うため、pytestの`tmp_path`と`monkeypatch.setenv`で`CAFE_DB`を変えます。

### テストを試す：わざと壊したAPIで

テストが通っても、まちがいを見つけられるとは限りません。わざとまちがいを入れたAPI（たとえば「20席ちょうどでも満席にする」）でテストを実行し、**失敗すること**を確かめます。この考え方を**ミューテーションテスト**と言います。

!!! info "現場では"

    - テストは、CI（次のレッスン）で、変更のたびに自動で実行します
    - 境目（8人・ちょうど20席）は、まちがいが多い所です。境目の両側を必ずテストします
    - 画面の操作を自動で確かめるテスト（PlaywrightなどのE2Eテスト）もあります。時間がかかるので、大事な流れに絞ります

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>自動テスト（Automated test） | コンピュータが実行して、結果が正しいかを確かめるプログラム |
| ☆ミューテーションテスト（Mutation testing） | わざとまちがいを入れて、テストが見つけられるかを確かめること |
| ☆E2Eテスト（End-to-end test） | 画面の操作から、データベースまでを通して確かめるテスト |

!!! question "考えてみよう　`I01-CAP-003-Q1`"

    画面の人数の入力には`max="8"`を付けたので、9人は送れません。北村さんは「だから、APIで人数を確かめるのはいらないのでは」と言いました。

    - APIでも確かめる必要はありますか。画面の確かめを、通らずにAPIを呼ぶ方法を挙げてください。
    - 画面とAPIの両方で確かめるとき、それぞれの役目は何ですか。

## 自分で書いてみよう　`I01-CAP-003-H1`

画面の3つのファイルと、APIのテストを作ります。

```mermaid
flowchart TD
  H["index.html<br>login-form・reserve-form<br>reservation-list・message"] --> A["app.js<br>fetch・sessionStorage・textContent"]
  V["view.js<br>slotOptions・reservationText<br>authHeaders・errorText"] --> A
  T["tests/test_api.py<br>受け入れ条件を6つ以上"]
```

**作るファイル：** `17-cap/app/`の中の4つ（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/17-cap/app
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
mkdir -p static tests
touch static/index.html static/view.js static/app.js tests/test_api.py
```

<!-- design:17-cap/app/static/view.js -->
**`17-cap/app/`の4つのファイルの設計**

1. <strong><code>static/index.html</code></strong>：次の部品を置きます。最後に`<script type="module" src="/static/app.js"></script>`で読み込みます。
    - `id="message"`：知らせを出す場所
    - `id="login-form"`：メールアドレスとパスワードの入力、「ログイン」ボタン、「この内容で登録する」ボタン
    - `id="reserve-form"`：日付（`type="date"`）、時刻（`select`）、人数（`type="number"`、1〜8）、「予約する」ボタン
    - `id="reservation-list"`：自分の予約の一覧（`ul`）
2. <strong><code>static/view.js</code></strong>：次の関数を`export`します。
    - `slotOptions()`：`"10:00"`から`"19:30"`までの30分きざみの配列（20個）
    - `reservationText(r)`：`{date: "2027-01-05", time: "12:00", people: 4}`から`"1月5日 12:00 4名"`
    - `authHeaders(token)`：`Content-Type: application/json`と`Authorization: Bearer トークン`の見出し
    - `errorText(status, body)`：401は「ログインしてください」、409は`body.detail`の文、422は「入力を確かめてください」、そのほかも分かる文
3. <strong><code>static/app.js</code></strong>：`view.js`の関数を`import`し、次を行います。
    - 時刻の`select`に`slotOptions()`を入れる
    - ログイン・登録で`/login`・`/signup`を呼び、トークンを`sessionStorage`に置く
    - 予約で`/reservations`に`POST`し、一覧を読み直す。一覧の各行に「取り消す」ボタンを付け、`DELETE`で呼ぶ
    - `fetch`には`authHeaders(token)`を付ける。うまくいかないときは`errorText`の文を、`textContent`で`message`に出す（`innerHTML`は使わない）
4. <strong><code>tests/test_api.py</code></strong>：pytestのフィクスチャで、テストごとに`CAFE_DB`を`tmp_path`のファイルにし、`TestClient(main.app)`を返します。受け入れ条件から、次を確かめるテストを書きます。
    - 登録するとログインできる・同じメールアドレスは409
    - 予約すると一覧に出る・ログインしていないと401
    - 人数：0人と9人は422、8人は201
    - 満席：18席の時刻に4人は409、2人は201
    - ほかの人の予約は見えない・取り消せない（404）
<!-- /design -->

できたら、テストを実行します。

```bash
python -m pytest -q
```

```text
..........                                                               [100%]
10 passed in 4.04s
```

画面は、ブラウザで確かめます。

```bash
uvicorn web:app --reload
```

ブラウザで`http://localhost:8000/`を開き、登録 → 予約 → 一覧 → 取り消し、の順に試します。スマホの幅でも使えるか、ブラウザの開発者ツールで画面の幅を変えて確かめましょう。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-CAP-003-H1
```

```text
✅ 1 画面が配られる
✅ 2 時刻の選択肢と表示用の文を作る
✅ 3 トークンとエラーを扱う
✅ 4 画面でAPIを使う
✅ 5 テストで決まりのまちがいを見つける

合格：5/5。Claudeと答え合わせをしてみよう。
```

5番目のチェックは、あなたのテストを、正しいAPIと、わざとまちがえた6つのAPIで実行します。まちがいの例は「ほかの人の予約が見える」「ちょうど20席でも満席」「9人でも予約できる」などです。まちがいを見逃すと、どのまちがいを見逃したかが表示されます。30秒ほどかかります。

!!! question "考えてみよう　`I01-CAP-003-Q2`"

    テストが10個になりました。山田さんは「テストが全部通ったから、もうバグはない」と言いました。

    - 本当ですか。テストが通っても残るバグの例を挙げてください。
    - テストでは見つけにくいことを、どうやって確かめますか。

## Claudeと答え合わせしよう

```text
I01-CAP-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 画面の部品に触らない関数を分けると、ブラウザなしで確かめられる
    - APIから来た文は`textContent`で出す。トークンは`sessionStorage`に置き、XSSを作らない
    - 受け入れ条件の1行を、テストの1つにする。境目の両側をテストする
    - テストが通るだけでなく、まちがいを見つけられるかも確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 画面が真っ白・ボタンが動かない | ブラウザの開発者ツールのコンソールのエラー。`type="module"`か。`import`のパスが`./view.js`か |
| いつも「ログインしてください」 | `authHeaders(token)`を`fetch`の`headers`に渡したか。トークンを保存したか |
| テストで、前のテストの予約が残っている | フィクスチャで、テストごとに`CAFE_DB`を新しいファイルにしたか |
| 「次のまちがいがある API でも、テストが通ってしまいます」 | 表示されたまちがいを見つけるテスト（境目の両側など）を足したか |

!!! next "次のレベル"

    上級では、画面の自動テスト（Playwright）、画面のフレームワーク（React・Vue）、アクセシビリティの確かめ方、テストの網羅率（カバレッジ）の読み方を学びます。
