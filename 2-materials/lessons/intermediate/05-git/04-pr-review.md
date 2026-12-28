---
id: I01-GIT-004
title: PRレビューの実践
level: 中級
area: Git・GitHub
required: true
time_min: 60
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  pytest: "9.2"
sources:
  - title: "GitHub Docs：About pull request reviews"
    url: "https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews"
  - title: "Google Engineering Practices：How to do a code review"
    url: "https://google.github.io/eng-practices/review/reviewer/"
  - title: "GitHub Docs：About secret scanning"
    url: "https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning"
---

# PRレビューの実践

## このページでできるようになること

- PRを、要件・正しさ・テスト・安全の観点で、順番に読める
- 「何が・なぜ・どう直すか」が分かるレビューコメントを書ける
- 秘密情報がコードに入ったときの危険と、対処を説明できる
- レビューで見つけた問題を直し、テストで再発を防げる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/04-pr-review/README.md` | 最初からある（PRの説明と要件） |
| `05-git/04-pr-review/pr/discount.py` | 最初からある。レビューして直す（`I01-GIT-004-R1`） |
| `05-git/04-pr-review/pr/test_discount.py` | 最初からある。テストを足す（`I01-GIT-004-R1`） |
| `05-git/04-pr-review/review.md` | 自分で作る（`I01-GIT-004-R1`） |

## 案件の場面

!!! case "レビュー依頼　PR #57 クーポン機能を追加"

    **新人の山田さん：**
    クーポン機能のPRを出しました。テストも通っています！レビューをお願いします。

    **北村さん：**
    今回のレビューはあなたにお願いするね。「テストが通っている」は、「正しい」とは限らないよ。
    要件と見比べながら読んで、コメントを書いてみて。そのあと、山田さんと一緒に直してあげてほしい。

## まずイメージをつかもう

!!! analogy "例えると"

    PRのレビューは、新しいメニューの**試食会**です。
    ただ「おいしい」「まずい」と言うのではなく、「レシピどおりか（要件）」「火は通っているか（正しさ）」「毎回同じ味で作れるか（テスト）」「アレルギーの表示は正しいか（安全）」を、順番に確かめます。そして、作った人が次に何をすればよいか分かるように伝えます。

    **例えが合わないところ：** 試食会は作った料理を見ますが、PRレビューでは、料理（動くプログラム）だけでなく、レシピ（コード）そのものを読みます。動いて見えても、レシピに危ないところがあれば指摘します。

```mermaid
flowchart TD
  A["1 PRの説明と要件を読む<br>何をするための変更？"] --> B["2 正しさ<br>要件どおりに動く？境目は？"]
  B --> C["3 テスト<br>大事な場合を確かめている？"]
  C --> D["4 安全<br>秘密情報・入力の扱い"]
  D --> E["5 読みやすさ<br>名前・重複"]
  E --> F["コメントを書く<br>必須と提案を分ける"]
```

## 仕組みを知ろう

### よいレビューコメント

| よくないコメント | よいコメント |
|---|---|
| 「ここ違います」 | 「10行目：`<`だと有効期限の当日に使えません。要件は『当日まで』なので、`<=`にしてください」 |
| 「テストが足りない」 | 「当日と翌日のテストがあると、境目の間違いに気づけます」 |
| 「なんでこう書いたの？」 | 「ここを関数に分けた理由を教えてください。分けないほうが読みやすい気がしました」 |

よいコメントには、**場所・何が問題か・なぜ・どう直すか**があります。また、「必須（直さないとマージできない）」と「提案（直すかは任せる）」を分けて書くと、相手が優先順位を付けやすくなります。よいところも1つ伝えましょう。

### 秘密情報をコードに書いてしまったら

APIキーやパスワードなどの**秘密情報**をコードに書いてpushすると、GitHubの履歴に残ります。あとでファイルから消しても、過去のコミットを見れば読めてしまいます。

```mermaid
flowchart LR
  A["キーをコードに書いて push"] --> B["履歴に残る<br>（消しても過去のコミットにある）"]
  B --> C["1 サービス側で<br>キーを無効にする"]
  C --> D["2 新しいキーを作り<br>環境変数などで渡す"]
  D --> E["3 コードからは<br>環境変数で読む"]
```

いちばん大事なのは、**キーを無効にして作り直す**ことです。履歴からの削除は、そのあとで考えます。

!!! info "現場では"

    GitHubには、pushされたコードの中からキーの形をした文字列を見つけて知らせる機能（secret scanning）があります。ただし、すべてのキーを見つけられるわけではありません。レビューで「設定値や鍵が、コードに直接書かれていないか」を見るのは、レビューの大事な観点です。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>コードレビュー（Code review） | ほかの人が書いたコードを読み、問題を見つけて伝えること |
| <span class="term-star">★</span>秘密情報（Secret） | APIキー・パスワード・秘密鍵など、他人に知られてはいけない値 |
| <span class="term-star">★</span>環境変数（Environment variable） | プログラムの外から渡す設定の値。秘密情報をコードに書かずに渡すのに使う |
| ☆Approve / Request changes | GitHubのレビューの結果。承認／修正の依頼 |

!!! question "考えてみよう　`I01-GIT-004-Q1`"

    山田さんは「テストも通っています！」と言っていました。`pr/test_discount.py`を読んでください。

    - このテストが通っているのに、なぜバグが残っていたのでしょうか。
    - 「テストが通っている」ことを確かめたうえで、レビューする人が見るべきことは何でしょうか。

## レビューしよう　`I01-GIT-004-R1`

作業フォルダの`05-git/04-pr-review/`を開きます。まず`README.md`でPRの説明と要件を読み、次に`pr/`のファイルを読みます。

```mermaid
flowchart TD
  R["README.md<br>要件を読む"] --> D["pr/discount.py を読む<br>要件と1行ずつ見比べる"]
  D --> T["pr/test_discount.py を読む<br>何を確かめていない？"]
  T --> W["review.md に<br>コメントを書く"]
  W --> F["pr/ のファイルを直す<br>テストを足す"]
  F --> C["python check.py で確かめる"]
```

**1. 動かしてみる**

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/05-git/04-pr-review/pr
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python -m pytest
```

テストは1つで、合格します。

**2. `review.md`にレビューコメントを書く**

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 05-git/04-pr-review/review.md
```

見つけた問題ごとに、場所・何が問題か・なぜ・どう直すかを書きます。「必須」と「提案」を分け、よいところも1つ書きましょう。

- **ヒント1：** 要件の「当日まで使える」と、`is_valid`の比べ方を見比べましょう。
- **ヒント2：** 要件の3つ目と、ファイルの上のほうを見比べましょう。
- **ヒント3：** 1つ目の問題に、今のテストは気づけたでしょうか。

**3. 山田さんと一緒に直す**

`pr/discount.py`を直し、`pr/test_discount.py`にテストを足します。環境変数は`os.environ["COUPON_API_KEY"]`で読めます（`import os`が必要です）。テストで環境変数を使うときは、pytestの`monkeypatch.setenv("COUPON_API_KEY", "test-key")`で、テストのあいだだけ値を入れられます。

書けたら、動作確認をします。

```bash
python check.py I01-GIT-004-R1
```

```text
✅ 1 レビューのコメントを書いた
✅ 2 有効期限の当日も使える
✅ 3 キーをコードに書かない
✅ 4 テストが境目のバグを見つけられる

合格：4/4。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-GIT-004-Q2`"

    あなたの`review.md`を、Claudeに見てもらいます。

    - 山田さんの立場で読んだとき、次に何をすればよいか、迷わず分かるでしょうか。
    - キーがすでにGitHubにpushされていたとしたら、コードを直すだけでは足りません。ほかに何をする必要がありますか。

## Claudeと答え合わせしよう

Q2は、`review.md`の中身も一緒に送ります。

```text
I01-GIT-004-Q2
私のレビュー（review.md）：
（ここに貼る）
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - テストが通っていても、要件どおりとは限らない。要件と見比べて読む
    - レビューコメントには、場所・何が問題か・なぜ・どう直すかを書く。必須と提案を分ける
    - 秘密情報はコードに書かず、環境変数などで渡す。pushしてしまったら、まずキーを無効にする
    - 見つけたバグは、直すだけでなく、テストを足して再発を防ぐ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `KeyError: 'COUPON_API_KEY'` | テストで`monkeypatch.setenv`を使ったか。`api_headers`を呼ぶ前に入れる |
| 「テストが境目のバグを見つけられる」が不合格 | 有効期限の**当日**のテストを足したか |
| 「キーをコードに書かない」が不合格 | キーの文字列を、コメントも含めて消したか |

!!! next "次のレベル"

    上級では、設計レビュー（変更の影響範囲、性能・セキュリティの観点）や、大きなPRを小さく分けて出す進め方を学びます。
