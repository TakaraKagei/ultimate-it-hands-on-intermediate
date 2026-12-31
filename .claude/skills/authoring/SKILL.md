---
name: authoring
description: Ultimate IT Hands-on 中級編の教材を制作・修正するための制作ルール。制作者が明示的に呼び出したときだけ使う。
disable-model-invocation: true
argument-hint: "[作業内容（例：NET章を制作）]"
---

# 教材制作モード

これから、Ultimate IT Hands-on 中級編の教材を制作・修正する。CLAUDE.md の「先生役」の振る舞いは、このモードでは適用しない（ただし安全のルールは常に守る）。

## 最初に読むもの

1. `3-documents/DECISIONS.md`（決定事項）
2. `3-documents/PROJECT_RULES.md`（制作ルール・色・ID・分量の目安）
3. `3-documents/INTERMEDIATE_SPEC.md`（中級編の仕様・リポジトリ構成）
4. `3-documents/INTERMEDIATE_CURRICULUM.md`（章・用語★/☆）
5. `3-documents/LESSON_TEMPLATE.md`（ページと答え合わせファイルのテンプレート）

## 制作の手順

1. 作業の範囲を確認する。一度に複数の章を作らない。
2. 公式ドキュメントを確認し、確認日・バージョン・出典を front matter に記録する。
3. テンプレートに沿ってページ（`2-materials/lessons/`）を書く。**ハンズオンを最優先**にし、ほぼすべてのレッスンで、学習者が自分でコードを書く演習を入れる。
4. **案件を軸にする**（SPEC 2.1）。各レッスンは「案件の場面」（Issue・依頼・障害の知らせの形）から始め、「まずイメージをつかもう」に身近な例え（できればカフェの場面）と「例えが合わないところ」を必ず入れる。図は1ページ3つ以上を目安にする。「現場では」の補足で、実務での使われ方・落とし穴・判断の基準を示す。
5. 演習は「穴埋め」にしない。学習者が自分でフォルダとファイルを作る（`mkdir -p`・`touch`のコマンドを毎回示す）。Pythonは骨組みを載せず、「設計」（関数・クラスの名前と、すること）と「書き方のヒント」だけを載せて、一から書かせる（模範解答のdocstringと`# TODO`・`# ヒント`のコメントから作り、`<!-- design:パス -->`〜`<!-- /design -->`の間に置く）。完成したコードや雛形のファイルを`1-workspace`に置かない。`1-workspace`に置くのは、演習で使うデータや、調べる対象のプログラムだけ。
6. 学習者のファイルの場所は `1-workspace/<章フォルダ>/<レッスンのファイル名>/`。ページの最初の「このレッスンで使うファイル」に、作るファイルと、最初から置いてあるファイルを書く。
7. 問題ID（Q/H/R）ごとに `2-materials/answers/` の答え合わせファイルを書く。動作確認がある演習は、模範解答のコードを `2-materials/answers/intermediate/<分野>/<レッスンID>/` に、テストを `2-materials/checks/<章>/<レッスン>/<H番号>/`（`exercise.yml` と `test_*.py`）に置く。テストは環境変数 `UITHO_TARGET`（学習者のフォルダ）と `UITHO_WORKSPACE`（作業フォルダ）を使う。`exercise.yml` の `files` には、その演習で作るファイルを書く。前の演習で作るファイルを使うなら `needs`（`{file, from: 問題ID}`）に、どれか1つを作ればよい（クラウドを選ぶなど）なら `choose_one: true` を書く。演習はつまみ食いできるようにし、`check_exercises.py` が「files と needs だけで合格できるか」を確かめる。
8. 新しいレッスンを `2-materials/ids.yml` と `zensical.toml` の `nav` に登録する（`python 2-materials/tools/register_ids.py` と `python 2-materials/tools/build_nav.py`）。
9. 用語辞典と学習時間を作り直す（`python 2-materials/tools/build_glossary.py`、`python 2-materials/tools/sync_times.py`。直接編集しない）。
10. コマンドとコードは実際に実行し、出力例は実行結果を使う。実行していないものは「未検証」と書く。
11. 新しい書き方（文法・組み込み関数・型のメソッド・ライブラリ）は、使う前に必ず理解させる（DECISIONS No.10）。設計の演習の前に「設計で使う書き方を小さく試そう」の節を置き、対話モードの例（```pycon、実行結果のまま）と短い説明を書く。設計には「ファイル全体の形」を1つのコードで載せる。
12. 新しい書き方を初めて使う前に、**一般形**（その書き方の決まった形）を示す（DECISIONS No.11）。```言語 title="一般形"```のブロックに、英語や記号の所はそのまま、置きかえる所は日本語（`変数`・`条件`・`表名`など）で書き、コメントで意味を添える。Pythonでは`[ ]`を「省略できる」の印に使わない（リストと紛れるため）。コマンドとSQLでは`[オプション]`の形を使ってよい。演算子・関数・メソッドは、本文の`` `値 + 値` ``・`` `文字列.split(区切り)` ``のような形でもよい。一般形の後に、具体的な例を置く。`check_intro.py`は、Pythonの文の形・演算子・関数、コマンド（字下げした場所も）、SQLのキーワードについて、一般形が先にあるかを確かめる。初級で一般形を示したものは`beginner_known.json`から読む（初級の`check_intro.py --dump-known`で作り直す）。

## 品質チェック（すべて通してから報告する）

```bash
source .venv/bin/activate
python 2-materials/tools/check_content.py
python 2-materials/tools/check_exercises.py
python 2-materials/tools/check_intro.py
zensical build --strict
npm run lint        # textlint と markdownlint（初回は npm ci）
```

目で見て確かめる観点：

- 中学生にも読みやすいか／教材単体で手順を進められるか／情報過多でないか／実務で通用する正確さか
- 1ページ約3,000字以内（コード・図・表を除く）、段落3行以内、図が3つ以上
- 案件の場面・例え・例えが合わないところ・現場では、がそろっているか
- 図は「イメージ」の節だけにしない。自分で書く演習の前に、作るプログラムの処理の流れ・データの変化・ファイルのつながりの図を置く
- 色と枠の使い方が PROJECT_RULES.md 4章どおりか
- 片付け・よくあるつまずき・費用の記載があるか

## 報告

作ったもの、検証した結果（実行したコマンドと結果）、未検証の事項、次の作業候補を短く報告して止まる。push・公開はしない。

作業内容：$ARGUMENTS
