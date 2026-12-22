# Ultimate IT Hands-on 中級編

[初級編](https://github.com/TakaraKagei/ultimate-it-hands-on)の次に進む、オープンな実践教材です（中級編を制作中）。**複数の技術を組み合わせて、一般的なシステムを自分で作り・運用できる**ようになることを目指します。

- 架空のカフェチェーン「こもれび珈琲」の予約・注文システムの案件を通して、現場の場面から学びます。
- **自分の手でファイルを作り、コードを一から書いて**学びます。穴埋めではありません。
- 難しい内容は、図と身近な例えで説明します。
- 答え合わせは、Claude Code との対話で行います（Claudeの有料プランが必要です）。
- 教材サイト：<https://takarakagei.github.io/ultimate-it-hands-on-intermediate/>（公開準備中）

## はじめ方

詳しい手順は、教材の「[00 中級の始め方](2-materials/lessons/intermediate/00-start/index.md)」にあります。

まず、ブラウザでこのリポジトリをForkします（コマンドではなく、GitHubの画面で行います）。

1. <https://github.com/TakaraKagei/ultimate-it-hands-on-intermediate> を開く。
2. 右上の「Fork」ボタンを押し、「Create fork」を押す。
3. ページ左上が「あなたのユーザー名 / ultimate-it-hands-on-intermediate」になれば、Forkできている。

続けて、ターミナルで次を実行します。

```bash
# 1. 自分のFork（元のリポジトリではない）をcloneし、元の教材を upstream として登録する
git clone https://github.com/<あなたのユーザー名>/ultimate-it-hands-on-intermediate.git
cd ultimate-it-hands-on-intermediate
git remote add upstream https://github.com/TakaraKagei/ultimate-it-hands-on-intermediate.git

# 2. 仮想環境を作り、必要なパッケージを入れる
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. 作業フォルダをVS Codeで開く（ここでファイルを作っていく）
code 1-workspace

# 4. 演習の動作確認（作業フォルダの中で）
cd 1-workspace
python check.py I01-PROG-001-H1
```

## フォルダ構成

初級編と同じく、大きく3つに分かれています。学習者が触るのは、基本的に`1-workspace`だけです。

| パス | 内容 | 学習者は |
|---|---|---|
| [`1-workspace/`](1-workspace/) | **作業フォルダ**。自分でフォルダとファイルを作り、コードを書く場所。演習で使うデータと、動作確認の入口`check.py`、自分だけのノート`progress/`がある | VS Codeで開いて作業する |
| `2-materials/` | **教材**。`lessons/`（教材サイトの本文）、`answers/`（模範解答と答え合わせの観点）、`checks/`（動作確認のテスト）、`tools/`（検査スクリプト） | 教材サイトで読む（直接開かなくてよい） |
| `3-documents/` | **設計資料**。方針は [`3-documents/DECISIONS.md`](3-documents/DECISIONS.md) | 読まなくてよい |
| `.claude/` | Claude Code の設定（先生役 `tutor`、制作用 `authoring`） | — |

## 参加する

誤りの報告や改善の提案は [CONTRIBUTING.md](.github/CONTRIBUTING.md) をご覧ください。

## ライセンス

- 教材の文章・図：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)（[LICENSE-CONTENT](LICENSE-CONTENT)）
- コード（演習コード・スクリプト・サイト設定など）：[MIT](LICENSE)

作者名（TakaraKagei）とライセンスを表示すれば、改変・再配布・商用利用を含めて自由に使えます。

登場する会社・人物（こもれび珈琲など）は架空のもので、実在のものとは関係ありません。
