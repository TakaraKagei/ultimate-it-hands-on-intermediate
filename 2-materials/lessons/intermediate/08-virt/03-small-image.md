---
id: I01-VIRT-003
title: 小さく安全なイメージ
level: 中級
area: コンテナ
required: true
time_min: 80
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  docker: "29.10"
  python: "3.14"
sources:
  - title: "Docker Docs：Multi-stage builds"
    url: "https://docs.docker.com/build/building/multi-stage/"
  - title: "Docker Docs：Building best practices"
    url: "https://docs.docker.com/build/building/best-practices/"
  - title: "Docker Docs：Dockerfile reference — CMD（shell form と exec form）"
    url: "https://docs.docker.com/reference/dockerfile/#cmd"
  - title: "Docker Docs：.dockerignore files"
    url: "https://docs.docker.com/build/concepts/context/#dockerignore-files"
---

# 小さく安全なイメージ

## このページでできるようになること

- イメージが大きくなる原因を見つけ、小さい土台とマルチステージで小さくできる
- イメージの中に、パスワードや不要なファイルが入る危険を説明し、防げる
- root以外のユーザーでコンテナを動かせる
- `CMD`の書き方で、コンテナの止まり方が変わる理由を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/03-small-image/app.py`、`requirements.txt` | 最初からある（予約API） |
| `08-virt/03-small-image/Dockerfile.fat` | 最初からある（山田さんのDockerfile） |
| `08-virt/03-small-image/tests/`、`MEMO.md` | 最初からある（イメージには要らないもの） |
| `08-virt/03-small-image/Dockerfile` | 自分で作る（`I01-VIRT-003-H1`） |
| `08-virt/03-small-image/.dockerignore` | 自分で作る（`I01-VIRT-003-H1`） |

!!! mydiagram "今回作るアーキテクチャ"

    08章の最初に描いた自分の構成図（`08-virt/01-volume-network/architecture.drawio`）を開いて、横に置こう。

    - 今回作るのは、図の予約APIのコンテナの中身（イメージ）です
    - 図の予約APIに、イメージの大きさと、動かすユーザー（rootではない）を書きこもう

## 案件の場面

!!! case "PR #66　予約APIのDockerfileを追加しました"

    **山田さん：** 予約APIのDockerfileを書きました！ちゃんと動きます。

    **北村さん：** 動くのはいいね。でも、`docker image ls`で見たら**1.8GB**あるよ。サーバーに送るたびに時間がかかるし、置き場所の料金もかかる。
    それに、中を見てみて。`.env`が入っていないかな？rootで動いていないかな？`docker stop`に10秒かかっていないかな？
    レビューのつもりで、一緒に作り直そう。

## まずイメージをつかもう

!!! analogy "例えると"

    イメージは、お店に届ける**お弁当の箱**です。
    山田さんの箱には、お弁当のほかに、調理道具一式（ビルドの道具）、レシピのメモ（`MEMO.md`）、金庫の暗証番号のメモ（`.env`）まで入っていました。重いうえに、だれでも開けて読めます。
    **マルチステージ**は、厨房（1段目）で料理を作り、できた料理だけを、新しい箱（2段目）に詰めて届けるやり方です。

    **例えが合わないところ：** お弁当は、届けたら食べて終わりです。イメージは、レジストリに置かれ、何年も、何人もの手に渡ります。一度入れた暗証番号は、あとで消したつもりでも、古い層（レイヤー）に残ることがあります。

```mermaid
flowchart LR
  subgraph S1["1段目 build（厨房）"]
    A["python:3.14-slim"] --> B["venv を作る<br>pip install"]
  end
  subgraph S2["2段目（届ける箱）"]
    C["python:3.14-slim"] --> D["ユーザー app を作る"]
    D --> E["COPY --from=build /venv"]
    E --> F["COPY app.py"]
    F --> G["USER app<br>CMD [&quot;uvicorn&quot;, …]"]
  end
  B -- "できたものだけ" --> E
```

## 仕組みを知ろう

### イメージが大きくなる原因

| 原因 | 山田さんのDockerfile | 直し方 |
|---|---|---|
| 土台が大きい | `FROM python:3.14`（1.64GB） | `python:3.14-slim`（207MB） |
| 動かすのに要らない道具 | `apt-get install build-essential vim curl` | 入れない。ビルドに要るなら1段目だけで使う |
| 要らないファイル | `COPY . /app`で、フォルダを丸ごと | 要るファイルだけ`COPY`する。`.dockerignore`で除く |
| ダウンロードの一時ファイル | `pip install`がキャッシュを残す | `pip install --no-cache-dir` |

この案件では、いちばん効くのは土台を`slim`にすることです。マルチステージは、ライブラリをソースからコンパイルする（`gcc`などが要る）ときに、特に効きます。コンパイルの道具を1段目だけに置き、2段目には持っていかないからです。

### イメージに入れてはいけないもの

`COPY . /app`は、フォルダの中身を**全部**入れます。`.env`があれば、パスワードごとイメージに入り、イメージを手に入れた人はだれでも読めます。`ENV DATABASE_URL=…`も同じで、`docker image inspect`で丸見えです。

| 入れない方法 | 例 |
|---|---|
| 要るファイルだけを`COPY`する | `COPY app.py .` |
| `.dockerignore`で除く | `.env`、`.git`、`tests/` |
| 秘密は起動するときに渡す | `docker run -e DATABASE_URL=…`、Composeの`environment` |

### rootで動かさない

コンテナの中のプログラムは、何も指定しないと**root**（何でもできる管理者）で動きます。予約APIに弱点があって乗っ取られたとき、rootなら、コンテナの中で何でもできてしまいます。`useradd`でユーザーを作り、`USER`で切りかえます。

### CMDの2つの書き方

```mermaid
flowchart TD
  subgraph SH["CMD uvicorn app:app …（shell form）"]
    S1["1番目のプロセス：/bin/sh -c …"] --> S2["uvicorn"]
    ST["docker stop → 合図は sh に届く"] --> S3["uvicorn に届かない<br>10秒後に強制終了"]
  end
  subgraph EX["CMD [&quot;uvicorn&quot;, &quot;app:app&quot;, …]（exec form）"]
    E1["1番目のプロセス：uvicorn"]
    ET["docker stop → 合図が uvicorn に届く"] --> E2["きれいに止まる"]
  end
```

`docker stop`は、まず1番目のプロセスに「止まって」の合図（SIGTERM）を送り、10秒たっても止まらなければ、強制終了（SIGKILL）します。shell formでは、1番目のプロセスが`/bin/sh`なので、合図が予約APIに届かず、毎回10秒待ったあと強制終了されます。処理の途中のリクエストも、途中で切られます。

!!! info "現場では"

    作ったイメージは、脆弱性（弱点）のスキャンにかけるのが一般的です。中身が少ないほど、見つかる弱点も、直す手間も減ります。また、`FROM python:latest`のように`latest`を使うと、ある日突然中身が変わるので、バージョンを書いて固定します。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>マルチステージビルド（Multi-stage build） | Dockerfileを複数の段に分け、最後の段に必要なものだけを持ってくる書き方 |
| <span class="term-star">★</span>.dockerignore | イメージを作るときに、送らない（入れない）ファイルを書くファイル |
| <span class="term-star">★</span>レイヤー（Layer） | Dockerfileの命令ごとに積み重なる、イメージの層。変わっていない層は使い回される |
| ☆SIGTERM / SIGKILL | プロセスに「止まって」と頼む合図 / 強制的に止める合図 |
| ☆PID 1 | コンテナの中で、最初に起動したプロセス。合図を受け取る役目がある |

!!! question "考えてみよう　`I01-VIRT-003-Q1`"

    `Dockerfile.fat`を読んで、北村さんの4つの指摘（大きい・`.env`・root・10秒）が、それぞれどの行のせいかを考えてください。まだビルドはしません。

## 動かしてみよう

山田さんのDockerfileで、イメージを作ります。`.env`があるときに何が起きるかを見るため、練習用の`.env`を作ってから始めます。

```bash title="一般形"
docker build -f Dockerfileのファイル -t イメージ名:タグ フォルダ   # 名前が Dockerfile でないファイルから、タグを付けてイメージを作る
```

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/08-virt/03-small-image
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
echo "POSTGRES_PASSWORD=practice" > .env
docker build -f Dockerfile.fat -t cafe-api:fat .
```

数分かかります。できたら、中を調べます。

```bash title="一般形"
docker image ls [イメージの名前]        # イメージの一覧と大きさ
docker run --rm イメージ コマンド       # コンテナの中でコマンドを1つ実行し、終わったらコンテナを消す
```

```bash
docker image ls cafe-api
docker run --rm cafe-api:fat ls -a /app
docker run --rm cafe-api:fat cat /app/.env
docker run --rm cafe-api:fat whoami
```

```text
REPOSITORY   TAG   IMAGE ID       CREATED         SIZE
cafe-api     fat   …              …               1.82GB
.
..
.env
Dockerfile.fat
MEMO.md
app.py
requirements.txt
tests
POSTGRES_PASSWORD=practice
root
```

1.82GBあり、`.env`のパスワードが読めて、rootで動いています。`docker image inspect cafe-api:fat`の`Env`にも、`DATABASE_URL`のパスワードが見えます。

## 自分で書いてみよう　`I01-VIRT-003-H1`

PR #66を、小さく安全なDockerfileに作り直します。

```mermaid
flowchart TD
  F1["FROM python:3.14-slim AS build"] --> V["RUN python -m venv /venv"]
  V --> R["COPY requirements.txt ."]
  R --> P["RUN /venv/bin/pip install --no-cache-dir -r requirements.txt"]
  P --> F2["FROM python:3.14-slim"]
  F2 --> U["RUN useradd …"]
  U --> C["COPY --from=build /venv /venv"]
  C --> A["WORKDIR /app → COPY app.py ."]
  A --> US["USER app → ENV PATH → CMD [&quot;uvicorn&quot;, …]"]
```

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `08-virt/03-small-image/Dockerfile`
- `08-virt/03-small-image/.dockerignore`

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 08-virt/03-small-image/Dockerfile 08-virt/03-small-image/.dockerignore
```

この演習で使う、新しいDockerfileの命令の一般形は、次のとおりです（`FROM`・`COPY`・`RUN`・`CMD`などは、初級08章03で学びました）。

```dockerfile title="一般形"
FROM イメージ名:タグ AS 段の名前            # 段に名前を付ける（1段目）
RUN コマンド
FROM イメージ名:タグ                        # ここから2段目。最後の段が、できあがるイメージになる
COPY --from=段の名前 コピー元 コピー先      # 前の段から、ファイルを持ってくる
RUN useradd --create-home --uid 番号 ユーザー名   # ユーザーを作る
USER ユーザー名                             # ここから後は、このユーザーで動かす
ENV 名前=値                                 # 環境変数を決める（$名前 で、今の値を使える）
CMD ["コマンド", "引数", "引数"]            # exec form（" で囲んで、, で区切る）
```

`.dockerignore`は、送らないファイルの名前の形を、1行に1つずつ書くファイルです。

```text title="一般形"
ファイル名
フォルダ名/
*.拡張子          # * は「何でもよい」
```

<!-- design:08-virt/03-small-image/Dockerfile -->
**`08-virt/03-small-image/Dockerfile`の設計**

上の図の流れで、**命令を自分で考えて**書きます。次の決まりを守ります。

| 決まり | 理由 |
|---|---|
| 土台は、2つの段とも`python:3.14-slim` | 小さく、バージョンが決まっている |
| 1段目（`AS build`）で`venv`を作り、ライブラリを入れる。`pip install`には`--no-cache-dir` | 2段目には、できた`/venv`だけを持っていく |
| `COPY requirements.txt` → `RUN pip install` → `COPY app.py`の順 | `app.py`を直しても、ライブラリの層は使い回せる |
| `COPY .`は使わない | 要らないファイルを入れない |
| 2段目で`useradd --create-home --uid 10001 app`でユーザーを作り、`USER app`で切りかえる | rootで動かさない |
| `ENV PATH=/venv/bin:$PATH` | `uvicorn`を`venv`の中から見つけられるようにする |
| `CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]` | exec formで、止める合図を届ける |
| パスワードや`DATABASE_URL`を`ENV`に書かない | 起動するときに渡す |

**書き方のヒント**

- 段に名前を付けるのは`FROM python:3.14-slim AS build`、前の段から持ってくるのは`COPY --from=build /venv /venv`
- `EXPOSE 8000`は、「このイメージは8000番を使う」という説明書き（書いておくとよい）
<!-- /design -->

<!-- design:08-virt/03-small-image/.dockerignore -->
**`08-virt/03-small-image/.dockerignore`の設計**

イメージを作るときに送らないファイルを、1行に1つずつ書きます。少なくとも、`.env`と`.env.*`、`.git`、`__pycache__/`、`tests/`、`*.md`、`Dockerfile*`を書きます。
<!-- /design -->

書けたら、イメージを作って比べます。

```bash
cd 08-virt/03-small-image
docker build -t cafe-api:small .
docker image ls cafe-api
docker run --rm cafe-api:small ls -a /app
docker run --rm cafe-api:small whoami
```

```text
REPOSITORY   TAG     IMAGE ID       CREATED         SIZE
cafe-api     small   …              …               281MB
cafe-api     fat     …              …               1.82GB
.
..
app.py
app
```

1.82GBが281MBになり、`/app`には`app.py`だけ、ユーザーは`app`になりました。`app.py`に1行コメントを足して、もう一度`docker build`してみましょう。ライブラリを入れる層は使い回されるので、すぐ終わります。動作確認をします。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-VIRT-003-H1
```

```text
✅ 1 小さい土台で2段に分ける
✅ 2 rootで動かさない
✅ 3 止める合図が届く書き方
✅ 4 秘密をイメージに入れない
✅ 5 キャッシュが効く順番

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-VIRT-003-Q2`"

    データベースとつないで、2つのイメージを動かし、`docker stop`にかかる時間を比べると、次のようになりました。

    ```text
    small stop: 0s
    fat stop: 10s
    ```

    - `fat`の10秒のあいだ、予約APIの中では何が起きていますか。最後はどうやって止まりますか。
    - 本番で、新しい版に入れかえるたびに、これが起きると、お客さまにはどんな影響がありますか。

## Claudeと答え合わせしよう

```text
I01-VIRT-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 土台は小さいもの（`slim`）を、バージョンを固定して使う。ビルドの道具は最後の段に持っていかない
    - `COPY .`で全部入れない。`.dockerignore`で`.env`などを除き、秘密は起動するときに渡す
    - root以外のユーザーで動かす
    - `CMD`はexec form（JSONのリスト）で書き、止める合図をプログラムに届ける

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `exec: "uvicorn": executable file not found in $PATH` | `ENV PATH=/venv/bin:$PATH`を書いたか。`COPY --from=build /venv /venv`の場所が合っているか |
| `useradd: command not found` | 土台が`python:3.14-slim`か（`alpine`系は`adduser`を使う） |
| `COPY failed: file not found in build context or excluded by .dockerignore`など、`requirements.txt`が見つからない（表示はDockerの版によって違う） | `.dockerignore`で`requirements.txt`を除いていないか。`*.txt`のように広く書いていないか |
| `CMD`が「止める合図が届く書き方」で不合格 | `"`（ダブルクォート）で囲んだJSONのリストか。`'`は使えない |

片付けるときは、練習で作った`.env`とイメージを消します。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/08-virt/03-small-image
rm .env
docker image rm cafe-api:fat cafe-api:small
```

!!! next "次のレベル"

    上級では、`distroless`などのさらに小さい土台、イメージの脆弱性スキャンと署名、ビルドのときだけ秘密を使う方法（BuildKitのsecret）を学びます。
