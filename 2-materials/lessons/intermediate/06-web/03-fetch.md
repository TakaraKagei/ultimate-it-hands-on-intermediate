---
id: I01-WEB-003
title: 画面からAPIを呼ぶ
level: 中級
area: Web
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  node: "26.13"
  python: "3.14"
  fastapi: "0.168"
sources:
  - title: "MDN：フェッチ API の使用"
    url: "https://developer.mozilla.org/ja/docs/Web/API/Fetch_API/Using_Fetch"
  - title: "MDN：JavaScript モジュール"
    url: "https://developer.mozilla.org/ja/docs/Web/JavaScript/Guide/Modules"
  - title: "MDN：Node.textContent"
    url: "https://developer.mozilla.org/ja/docs/Web/API/Node/textContent"
---

# 画面からAPIを呼ぶ

## このページでできるようになること

- `fetch`で、画面からAPIを呼び、JSONを受け取れる
- `async`・`await`で、通信が終わるのを待つ書き方ができる
- 受け取ったデータで、ページを再読み込みせずに画面を書きかえられる
- `textContent`と`innerHTML`の違いと、安全な表示のしかたを説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/03-fetch/api_server.py` | 最初からある（予約APIと、画面のファイルを配るサーバー） |
| `06-web/03-fetch/static/index.html` | 自分で作る（`I01-WEB-003-H1`） |
| `06-web/03-fetch/static/view.js` | 自分で作る（`I01-WEB-003-H1`） |
| `06-web/03-fetch/static/app.js` | 自分で作る（`I01-WEB-003-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    06章の最初に描いた自分の構成図（`06-web/01-session/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の予約の画面（fetchでAPIを呼ぶところ）です
    - 図の画面からAPIへの矢印に、POSTとGET、まちがいのとき返る422を書きこもう

## 案件の場面

!!! case "Issue #45　予約の画面を作る"

    **佐倉さんより：**
    予約のAPIができたので、お客さまが使う画面を作ってください。

    - フォームに名前・日付・時刻・人数を入れて予約できる
    - 予約すると、ページを読み込み直さずに、下の一覧に出る
    - 入力が正しくないときは、どこが違うかを表示する

    **北村さん：** APIは`api_server.py`に用意したよ（`I01-WEB-002`で作ったものに、画面を配る部分を足したもの）。画面のJavaScriptをお願い。

!!! info "初級の復習"

    HTMLとJavaScriptの基本は、初級の「[HTML・CSS・JavaScript](https://takarakagei.github.io/ultimate-it-hands-on/beginner/06-web/02-html/)」で学びました。

## まずイメージをつかもう

!!! analogy "例えると"

    画面のJavaScriptは、客席とキッチンをつなぐ**ホールの店員**です。
    お客さま（画面）から注文（フォーム）を受けると、店員はキッチン（API）に伝票を持っていき、料理ができるのを**待って**（`await`）、テーブルに運びます（画面を書きかえる）。お客さまは、店を出て入り直す（ページの再読み込み）必要はありません。

    **例えが合わないところ：** 本物の店員は、待っているあいだほかの仕事ができないこともあります。ブラウザは、通信を待っているあいだも、スクロールやほかのボタンの操作を受け付けます。`await`は、その関数の続きだけを待たせる書き方です。

```mermaid
sequenceDiagram
  participant U as お客さま
  participant JS as app.js
  participant API as 予約API
  U->>JS: 予約するボタン
  JS->>API: fetch POST /api/reservations
  API-->>JS: 201 予約（JSON）
  JS->>API: fetch GET /api/reservations
  API-->>JS: 200 一覧（JSON）
  JS->>U: 一覧を書きかえる<br>（再読み込みなし）
```

## 仕組みを知ろう

### fetchとawait

`fetch`は、JavaScriptからHTTPのリクエストを送る関数です。通信には時間がかかるので、`fetch`はすぐに結果を返さず、「あとで結果が届く約束」（**Promise**）を返します。`await`を付けると、結果が届くまで、その関数の続きを待ちます。`await`を使う関数には、`async`を付けます。

```javascript
async function loadReservations() {
  const response = await fetch("/api/reservations");   // レスポンスが届くまで待つ
  const reservations = await response.json();          // 本文をJSONとして読み終わるまで待つ
  ...
}
```

データを送るときは、メソッド・ヘッダー・本文を指定します。

```javascript
await fetch("/api/reservations", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),     // JavaScriptの値を、JSONの文字列にする
});
```

`fetch`は、404や422のようなエラーのステータスでも、例外を起こしません。`response.ok`（2xxなら`true`）や`response.status`で、成功したかを自分で確かめます。

### 画面を書きかえる：textContentとinnerHTML

| 書き方 | 入れた文字の扱い | 危険 |
|---|---|---|
| `要素.textContent = 文字` | ただの文字として表示する | なし |
| `要素.innerHTML = 文字` | HTMLとして読み込む | 文字にタグやスクリプトが入っていると、そのまま動く |

お客さまが名前の欄に`<img src=x onerror=…>`のような文字を入れると、`innerHTML`では、それがHTMLとして動いてしまいます（**XSS**、11章で詳しく学びます）。人が入力した文字を表示するときは、`textContent`を使います。

### 画面に触らない関数を分ける

「予約を表示用の文にする」「フォームの値を送るデータにする」のような処理は、画面の部品に触らない関数として、別のファイル（`view.js`）に分けます。`I01-PROG-006`と同じ考え方で、こうすると、ブラウザを開かなくてもテストできます。ファイルどうしは、**JavaScriptのモジュール**（`export`と`import`）でつなぎます。

```mermaid
flowchart TD
  HTML["index.html<br>&lt;script type=module src=app.js&gt;"] --> APP["app.js<br>画面の部品を探す・fetch・表示"]
  APP -- "import" --> VIEW["view.js<br>文を作る・データを作る<br>画面に触らない → テストしやすい"]
  APP -- "fetch" --> API["/api/reservations"]
```

!!! info "現場では"

    現場の画面づくりでは、ReactやVueなどのフレームワークを使うことが多いです。フレームワークも、中では`fetch`でAPIを呼び、データから画面を作り直しています。「通信を待つ」「エラーのステータスを自分で確かめる」「人が入力した文字はHTMLとして扱わない」は、どのフレームワークでも同じです。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>fetch | JavaScriptから、HTTPのリクエストを送る関数 |
| <span class="term-star">★</span>非同期処理（Asynchronous） | 時間のかかる処理の終わりを待つあいだ、ほかの処理を止めない進め方 |
| <span class="term-star">★</span>async / await | 非同期処理の結果を、順番に書いたように待てる書き方 |
| ☆Promise | 「あとで結果が届く」ことを表すJavaScriptの値 |
| ☆JavaScriptのモジュール | `export`と`import`で、ファイルどうしをつなぐ仕組み |

!!! question "考えてみよう　`I01-WEB-003-Q1`"

    次のコードは、予約を送ったあとに一覧を読み込み直すつもりで書かれています。

    ```javascript
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      fetch("/api/reservations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
      loadReservations();
    });
    ```

    - 予約したのに、一覧に出ないことがあります。なぜでしょうか。
    - 人数を12人にして送っても、画面には何も表示されません。なぜでしょうか。

## 自分で書いてみよう　`I01-WEB-003-H1`

Issue #45の画面を作ります。

```mermaid
flowchart TD
  S["フォームの submit"] --> P["preventDefault<br>再読み込みを止める"]
  P --> V["toPayload<br>フォームの値 → 送るデータ"]
  V --> F["fetch POST"]
  F --> Q{"response.ok？"}
  Q -->|"はい"| OK["「予約しました」<br>フォームを空に<br>loadReservations()"]
  Q -->|"いいえ"| NG["errorText(status, 本文)<br>を表示"]
  OK --> L["fetch GET → 1件ずつ li を作り<br>textContent に reservationText"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと、予約のAPIを使う画面を作ります。`view.js`には、画面に見せる文やAPIに送るデータを作る関数を、`app.js`には、APIを呼んで画面を書きかえる処理を書きます。

- `reservationText(r)`（`view.js`）：予約1件を、`佐藤さん 1月5日 18:30 4名`の形の文字にする
- `toPayload(values)`（`view.js`）：フォームの値（全部文字）から、APIに送るデータを作る（名前の空白を取り、人数を数にする）
- `errorText(status, body)`（`view.js`）：APIのエラーの答えから、見せる文を作る
- `loadReservations()`（`app.js`）：一覧を受け取り、1件ずつ`<li>`にして表示する

`view.js`の関数は、`app.js`から`import`して使います。`fetch`・`async`・`for … of`・テンプレート文字列などは、初級17章04で学びました。

| 試すこと | 設計のどこで使うか |
|---|---|
| `export`・`import` | `view.js`の関数を`export`し、`app.js`で`import`する |
| 文字を分ける・切り出す・数にする（`split`・`slice`・`map(Number)`） | `reservationText`で`2027-01-05`を`1月5日`に、`18:30:00`を`18:30`にする |
| 前後の空白を取る（`trim`）・数にする（`Number`） | `toPayload` |
| 配列の最後・つなぐ（`at(-1)`・`join`） | `errorText`で、`loc`の最後の要素を`、`でつなぐ |
| フォームの値を集める・中身を入れかえる | `app.js`で、フォームの値を`toPayload`に渡し、一覧を空にしてから`<li>`を足す |

次が、使う書き方の一般形です。

```javascript title="一般形"
export function 関数名(引数) {          // ほかのファイルから import できる関数を作る
  return 値;
}
import { 関数名, 関数名 } from "./ファイル名.js";   // ほかのファイルの関数を読み込む

文字列.split("区切り")                  // 区切りで分けた配列
文字列.slice(始め, 終わり)              // 始めから、終わりの手前までの文字
文字列.trim()                           // 前後の空白を取る
Number(文字)                            // 文字を数にする
配列.map((要素) => 式)                  // 要素ごとに式を計算した、新しい配列（=> は、小さな関数を作る書き方）
配列.at(番号)                           // その番号の要素（-1 は最後）
配列.join("つなぐ文字")                 // 要素をつないだ文字
Object.fromEntries(new FormData(フォーム))   // フォームの値を、{名前: 値} のオブジェクトにする（ブラウザだけ）
要素.replaceChildren()                  // 要素の中身を空にする
要素.append(子の要素)                   // 要素の最後に、子の要素を足す
```

`(要素) => 式`は、`function (要素) { return 式; }`を短く書いたものです（**アロー関数**）。

**目的：** `reservationText`・`toPayload`・`errorText`は、APIから届いた文字や配列を、画面で見せる形や、APIへ送る形に直す関数です。そのための文字と配列の書き方を、先に動かして確かめます。

文字と配列の書き方は、Node.jsの対話モードで試せます。ターミナルで`node`と打つと、`>`が出ます（終わるときは`.exit`）。

```js
> "2027-01-05".split("-")
[ '2027', '01', '05' ]
> "2027-01-05".split("-").map(Number)
[ 2027, 1, 5 ]
> "18:30:00".slice(0, 5)
'18:30'
> const r = { name: "佐藤", party: 4 }
undefined
> `${r.name}さん ${r.party}名`
'佐藤さん 4名'
> ["body", "party"].at(-1)
'party'
> ["party", "name"].join("、")
'party、name'
> " 佐藤 ".trim()
'佐藤'
> [{ loc: ["body", "party"] }, { loc: ["body", "name"] }].map((d) => d.loc.at(-1))
[ 'party', 'name' ]
```

| 行 | すること | 設計では |
|---|---|---|
| `"2027-01-05".split("-")` | `-`で分けて、3つの文字の配列にする | `reservationText` |
| `.map(Number)` | 要素ごとに`Number(要素)`を呼ぶ。先頭の0が消えて、数になる（`1月5日`を作れる） | `reservationText` |
| `"18:30:00".slice(0, 5)` | 0文字目から5文字目の手前まで | `reservationText`で`18:30`にする |
| `` `${r.name}さん ${r.party}名` `` | 文字の中に値を入れる | `reservationText` |
| `["body", "party"].at(-1)` | 最後の要素 | `errorText`で、`loc`から欄の名前を取り出す |
| `["party", "name"].join("、")` | `、`でつなぐ | `errorText` |
| `" 佐藤 ".trim()` | 前後の空白を取る | `toPayload` |
| `[…].map((d) => d.loc.at(-1))` | 各エラーの`loc`の最後を集める | `errorText`で、422のときに欄の名前を並べる |

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `06-web/03-fetch/static/index.html`
- `06-web/03-fetch/static/view.js`
- `06-web/03-fetch/static/app.js`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
mkdir -p 06-web/03-fetch/static
touch 06-web/03-fetch/static/index.html 06-web/03-fetch/static/view.js 06-web/03-fetch/static/app.js
```

<strong><code>static/index.html</code></strong>は、次のものを置きます。

- `id="reserve-form"`のフォーム。中に`name`（文字）・`day`（`type="date"`）・`start`（`type="time"`）・`party`（`type="number"`、1〜8）の入力欄と、送るボタン
- 結果を表示する`<p id="message">`
- 一覧の`<ul id="reservation-list">`
- いちばん下に`<script type="module" src="/static/app.js"></script>`。`type="module"`で、`import`を使えるJSとして読む

入力欄の`min`と`max`は、`<input id="名前" type="number" min="最小" max="最大">`のように書きます。

<!-- design:06-web/03-fetch/static/view.js -->
**`06-web/03-fetch/static/view.js`の設計**

次の関数を、`export function 名前(…)`の形で、**中身を自分で考えて**書きます。

| 関数 | すること |
|---|---|
| `reservationText(r)` | 予約1件（APIの形：`{name, day: "2027-01-05", start: "18:30:00", party}`）を、`佐藤さん 1月5日 18:30 4名`の形の文字にして返す |
| `toPayload(values)` | フォームの値（すべて文字列）を、APIに送るデータにして返す。名前の前後の空白を取り、人数は数にする |
| `errorText(status, body)` | APIのエラーの返事から、見せる文を返す。422なら`入力を確かめてください（party、name）`のように、`body.detail`の各`loc`の最後の要素を`、`でつなぐ。409なら`body.detail`をそのまま。それ以外は`予約できませんでした。時間をおいて、もう一度お試しください` |

**書き方のヒント**

- `"2027-01-05".split("-").map(Number)`で`[2027, 1, 5]`になる（先頭の0が消える）
- `"18:30:00".slice(0, 5)`で`"18:30"`。文字列の中に値を入れるのは`` `${r.name}さん` ``
- 配列の最後の要素は`配列.at(-1)`。つなぐのは`配列.join("、")`
<!-- /design -->

<!-- design:06-web/03-fetch/static/app.js -->
**`06-web/03-fetch/static/app.js`の設計**

1. 最初に、`view.js`の3つの関数を`import { errorText, reservationText, toPayload } from "./view.js";`で読み込みます。
2. `document.querySelector`で、フォーム・一覧・メッセージの要素を取り出しておきます。
3. 次の処理を、**中身を自分で考えて**書きます。

    | 処理 | すること |
    |---|---|
    | `async function loadReservations()` | `GET /api/reservations`で一覧を受け取り、一覧の中身を空にしてから、1件ずつ`<li>`を作って`textContent`に`reservationText`の結果を入れ、一覧に足す |
    | フォームの`submit`のイベント | ページの再読み込みを止め、`toPayload`で作ったデータを`POST /api/reservations`に送る。成功なら「予約しました」と表示し、フォームを空にして一覧を読み込み直す。失敗なら`errorText`の文を表示する |

4. 最後に`loadReservations();`を呼び、開いたときに一覧を出します。

**書き方のヒント**

- フォームの値は`Object.fromEntries(new FormData(form))`で、`{name: "…", day: "…", …}`の形で取り出せる
- 一覧を空にするのは`list.replaceChildren()`、要素を作るのは`document.createElement("li")`、足すのは`list.append(li)`
- `innerHTML`は使わない
<!-- /design -->

書けたら、サーバーを起動して、ブラウザで<http://localhost:8000/>を開きます。

```bash
cd 06-web/03-fetch
uvicorn api_server:app --reload
```

予約を入れて、一覧に出ることを確かめましょう。名前の欄へ`佐藤<b>`と入れても、太字にならず`<b>`のまま表示されれば、安全に表示できています。人数を12人にして送ろうとすると、入力欄の`max="8"`によってブラウザが止めます。APIのエラーの表示を確かめたいときは、同じ予約を2回送ってみましょう。

確かめたら、サーバーを止めて動作確認をします。`view.js`の関数は、Node.jsで実際に動かして確かめます。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-WEB-003-H1
```

```text
✅ 1 画面とファイルが配られる
✅ 2 予約を表示用の文にする
✅ 3 送るデータを作る
✅ 4 エラーの文を作る
✅ 5 APIを呼んで安全に表示する

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-WEB-003-Q2`"

    ブラウザの入力欄に`max="8"`を付けたので、画面から12人では送れなくなりました。

    - それなら、APIの側の人数のチェック（`le=8`）は、もう要らないでしょうか。`curl`を使うことを考えて答えてください。
    - 入力のチェックを、画面とAPIの両方でする理由を、それぞれの役割で説明してください。

## Claudeと答え合わせしよう

```text
I01-WEB-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - `fetch`はPromiseを返す。`await`で結果を待ってから、次の処理に進む
    - `fetch`はエラーのステータスでも例外を起こさない。`response.ok`で確かめる
    - 人が入力した文字は、`innerHTML`ではなく`textContent`で表示する
    - 画面に触らない処理を分けると、テストしやすくなる。入力のチェックは、画面とAPIの両方でする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 画面に何も出ず、ブラウザの開発者ツールに`Cannot use import statement outside a module` | `<script>`に`type="module"`を付けたか |
| 開発者ツールに`404 /static/view.js` | `app.js`の`import`が`"./view.js"`になっているか。ファイルが`static`の中にあるか |
| 予約すると、ページが読み込み直される | `event.preventDefault()`を呼んでいるか |
| 「Node.js が見つかりません」と出る | 00章「中級の道具をそろえよう」の手順で、Node.jsを入れたか |

ブラウザの開発者ツールは、ページを右クリックして「検証」で開けます。「Console」にエラーが、「Network」に送ったリクエストが表示されます。

!!! next "次のレベル"

    上級では、Reactなどのフレームワークで画面を部品に分ける方法、TypeScriptでAPIの形を型として共有する方法、画面の自動テスト（E2Eテスト）を学びます。
