---
id: I01-DATA-001
title: pandasで整える
level: 中級
area: データ
required: true
time_min: 130
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  pandas: "3.1"
sources:
  - title: "pandas：read_csv"
    url: "https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html"
  - title: "pandas：Merge, join, concatenate and compare"
    url: "https://pandas.pydata.org/docs/user_guide/merging.html"
  - title: "pandas：DataFrame.merge（validate）"
    url: "https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html"
  - title: "pandas：DataFrame.drop_duplicates"
    url: "https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html"
  - title: "pandas：DataFrame.pivot_table"
    url: "https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.pivot_table.html"
  - title: "pandas：Migration guide for the new string data type (pandas 3.0)"
    url: "https://pandas.pydata.org/docs/user_guide/migration-3-strings.html"
---

# pandasで整える

## このページでできるようになること

- 案件の構成を図に描き、AIのレビューを手がかりに直せる
- 文字コード・日付・数の書き方がばらばらなCSVを、pandasで同じ形にそろえられる
- 二重に送られた行・空欄・余計な空白を、理由を説明しながら直せる
- そろえた表をまとめ、日ごと・商品ごとに集計できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `13-data/01-pandas/data/` | 最初からある（3店舗の売上とメニュー。2027年3月1日〜14日） |
| `13-data/01-pandas/peek.py` | 最初からある（そのまま読むと、どこで困るか） |
| `13-data/01-pandas/show_sales.py` | 最初からある（まとめた結果を表示する） |
| `13-data/01-pandas/clean_sales.py` | 自分で作る（`I01-DATA-001-H1`） |
| `13-data/01-pandas/architecture.drawio` | 自分で描く（`I01-DATA-001-D1`） |

## 案件の場面

!!! case "Issue #44　「3店舗の売上を、まとめて見たい」"

    **森店長より：**
    3店舗の2週間分の売上を、レジから出してもらいました。店ごとに、日ごとの売上と、よく売れている商品を比べたいです。

    **北村さん：** 3店舗はレジの機械が違うので、CSVの形もばらばらなんだ。文字コード、日付の書き方、列の名前、商品の表し方まで違う。まず全部を同じ形にそろえてから集計しよう。そろえ方を間違えると、数字がずれたまま会議に出てしまうから、1つずつ確かめながらね。

!!! info "初級の復習"

    CSVの集計とpandasの基本は、初級の「[CSVを整えて集計しよう](https://takarakagei.github.io/ultimate-it-hands-on/beginner/13-data/02-csv/)」、文字コードは01章03で学びました。

## まず想像で構成図を描こう　`I01-DATA-001-D1`

仕組みを学ぶ前に、この案件の構成を、頭の中にあるイメージで図にしてみます。まちがえてかまいません。描いた図はClaudeにレビューしてもらって直し、**この章で作るアーキテクチャ**として、章の最後まで使います。

**作るファイル：** `13-data/01-pandas/architecture.drawio`

!!! tip "draw.ioの使い方"

    使い方は、03章の「[まず想像で構成図を描こう](../03-net/01-subnet.md)」にまとめてあります。図形には役割の分かる名前を付け、矢印の両端を図形につなぎます。AIに見えている形は、`python diagram.py 13-data/01-pandas/architecture.drawio`で確かめられます。

### 描くもの

こもれび珈琲の3店舗の売上を集めて、毎朝、表とグラフにする仕組みを図にします。

描き方は2つから選べます。何も見ずに描きたい人は、1つめのタブだけを読もう。

=== "流れから描く"

    次の流れが、図から読み取れるようにします。

    - 3店舗のレジのCSVとメニューから、同じ形にそろえるまで
    - そろえたデータを、データベースに入れて集計し、グラフにするまで
    - 毎朝自動で動かしても、二重にならない仕組み

=== "文章を図に直す"

    次の文章を、図に直そう。太字が図形、「〜に」「〜から」が矢印です。

    1. **三条店**・**北山店**・**駅前店**のレジは、形のちがうCSVを出す。北山店の商品コードは、**メニュー**の表で名前と値段に変える
    2. pandasで、店・日付・商品・数・金額の形に**そろえる**
    3. そろえたデータを**SQLite**に入れ、SQLで日ごとの売上と7日の移動平均（その日までの7日間の平均）を集計して、**グラフ**にする
    4. 毎朝6時に**自動で動かす**。印のファイル（.done）がそろった日だけを処理し、日ごとのファイルを置きかえる（何回動かしても同じ結果）

### 確かめる

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DATA-001-D1
```

チェックが見るのは、骨組み（だれが、何を通って、どこにつながるか）だけです。足りない部品や、もっと良い置き方は、Claudeに見てもらいます。

### Claudeにレビューしてもらう

```text
I01-DATA-001-D1
architecture.drawio をレビューしてください。「描くもの」の流れに合わないところや、足りない部品を教えてください。答えは言わずに、ヒントからお願いします。
```

言われたことは、すぐに直さないで、どの流れに関係するかを確かめてから直そう。

!!! mydiagram "これが、この章で作るアーキテクチャ"

    レビューで直した図を、この章のあいだ使います。このあとのレッスンでは、最初にこの図を開き、「今回作るのは図のどこか」を確かめてから進めます。

    このレッスンを読み終えたら、もう一度図を見直そう。分かったことを書きこんだり、まちがいに気づいたところを直したりしてかまいません。

## まずイメージをつかもう

!!! analogy "例えると"

    3店舗のCSVをまとめるのは、**3つの国から届いた家計簿**を1冊にまとめるのと同じです。

    - 言葉（文字コード）が違えば、まず読める言葉に直します
    - 日付の書き方（`2027/03/01`・`2027-3-1`）や、お金の書き方（`1,100`）をそろえます
    - 同じページが2回コピーされていたら、1回分だけ数えます
    - 空欄があれば、ほかの欄から計算できるなら埋め、できなければ印を付けます

    **例えが合わないところ：** 家計簿なら、人が読んでおかしいと気づけます。データは何千行もあるので、気づくための確かめ（合計・行数・あり得ない値）を、プログラムに書いておきます。

```mermaid
flowchart LR
  S["三条店<br>cp932・2027/03/01<br>金額 1,100"] --> T["そろえる<br>store・date・item・qty・amount"]
  K["北山店<br>商品コード・単価<br>二重送信・返品"] --> T
  E["駅前店<br>BOM付き・2027-3-1<br>空白・空欄"] --> T
  M["メニュー<br>コード・名前・単価"] --> T
  T --> C["まとめる"] --> R["日ごと・商品ごと"]
```

## 仕組みを知ろう

### そのまま読むと、どこで困るか

`peek.py`で、3つのCSVを、何も指定せずに`pd.read_csv`で読みました。

```text
== data/sanjo.csv
  読めない：UnicodeDecodeError: invalid start byte（位置 0）
== data/kitayama.csv
  383行　列：['receipt_no', 'date', 'time', 'item_code', 'qty', 'unit_price']
  型：receipt_no=str, date=str, time=str, item_code=str, qty=int64, unit_price=int64
  欠けている値：
（途中は省略）
== data/ekimae.csv
  415行　列：['販売日', '商品名', '個数', '売上']
  型：販売日=str, 商品名=str, 個数=float64, 売上=int64
  欠けている値：個数=10
```

| 店 | 困ること | 直し方 |
|---|---|---|
| 三条 | cp932なので、UTF-8として読めない。金額が`"1,100"`の文字 | `encoding="cp932"`。カンマを取ってから数にする |
| 北山 | 商品がコード。3月8日の分が2回送られている（同じ`receipt_no`が25行） | メニューと結合する。`receipt_no`で重複を消す |
| 駅前 | `個数`が空欄の行がある（そのため`float64`になる）。商品名の前後に空白 | 売上÷単価で埋める。空白を取る |

駅前店の商品名は、見た目は同じでも、別のものとして数えられてしまいます。

```text
['\u3000コーヒーゼリー', ..., 'カフェラテ', 'カフェラテ ', 'カフェラテ\u3000', ...]
```

`\u3000`は全角の空白です。Pythonの`str.strip()`（pandasでは`.str.strip()`）は、全角の空白も取ります。

### pandas 3の型

pandas 3では、文字の列は`str`という型になりました（それまでは`object`）。日付は`pd.to_datetime`で日付の型にします。`format`を書いておくと、`03/04`が3月4日か4月3日か、で迷うことがありません。

| 列 | そろえる型 | 理由 |
|---|---|---|
| `date` | 日付（datetime） | 並べ替え・曜日・期間の計算ができる |
| `qty`・`amount` | 整数 | 空欄があると小数（`float64`）になる。埋めたあと整数に戻す |
| `store`・`item` | 文字 | そのまま |

### 結合（merge）と、確かめ

北山店の商品コードを、メニューの名前と単価に変えるには、`merge`で結合します。

```mermaid
flowchart LR
  A["北山店<br>item_code=L01, qty=2"] --> M{"merge<br>on=item_code"}
  B["メニュー<br>L01=カフェラテ, 550円"] --> M
  M --> C["カフェラテ, 2個, 1,100円"]
```

`validate="many_to_one"`を付けると、メニューの側に同じコードが2つあったとき、エラーにしてくれます。また、`how="left"`で結合すると、メニューにないコードは名前が空（欠けている値）になります。黙って捨てずに、エラーにして知らせます。

!!! info "現場では"

    - そろえたあと、**行数と合計**を確かめます。「元のCSVの売上の合計」と「まとめた表の合計」が合わないなら、どこかで行を落としたか、二重に数えています
    - 返品（個数がマイナス）は、消さずに残します。消すと、売上が実際より多く見えます
    - 重複を消すときは、**何が同じなら同じ行か**（ここでは`receipt_no`）を決めてから消します。全部の列が同じでも、同じ時刻に同じ商品が2つ売れることはあります

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>データクレンジング（Data cleansing） | データの形・書き方・誤りを直して、使える形にそろえること |
| <span class="term-star">★</span>結合（merge・join） | 2つの表を、共通の列で横につなぐこと |
| ☆重複の削除（drop_duplicates） | 同じとみなす行を、1つだけ残して消すこと |
| ☆ピボットテーブル（pivot table） | 行と列に項目を並べ、値を集計した表 |

!!! question "考えてみよう　`I01-DATA-001-Q1`"

    北山店の3月8日の分は、2回送られていました。

    - 重複を消さずに集計すると、北山店の売上はどう見えますか。そのまま会議に出すと、どんな判断を間違えるおそれがありますか。
    - `drop_duplicates()`（列を指定しない）で消すのと、`drop_duplicates(subset="receipt_no")`で消すのとでは、考え方がどう違いますか。どちらが安全ですか。

## 自分で書いてみよう　`I01-DATA-001-H1`

3店舗のCSVを、同じ形にそろえてまとめる道具を作ります。

```mermaid
flowchart TD
  M["load_menu"] --> K["load_kitayama"]
  M --> E["load_ekimae"]
  S["load_sanjo"] --> C["combine"]
  K --> C
  E --> C
  C --> D["daily_sales"]
  C --> R["item_ranking"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと`clean_sales.py`で、形のばらばらな3つのお店の売上のCSVを読み、同じ形の1つの表にまとめて集計します。表を扱うのに、pandasを使います。

- `load_sanjo`・`load_kitayama`・`load_ekimae`：お店ごとのCSVを読み、日付・金額・商品名を直して、`store`・`date`・`item`・`qty`・`amount`の5列の表にする
- `combine`：3つの表を1つにまとめて並べる
- `daily_sales`・`item_ranking`：日付×お店の売上の表と、商品ごとの売上の順位を作る

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 表を作る・CSVを読む | 3つの`load_…`で、CSVを全部文字のまま読む |
| 2 | 列を直す | `load_sanjo`で金額のカンマを取って数にし、日付を直す。`load_ekimae`で商品名の空白を取る |
| 3 | 新しい表に組み立てる・列を足す | 3つの`load_…`で、直した列から5列の表を組み立て、`store`の列を足す |
| 4 | 重なりを消す | `load_kitayama`で、2回入ったレシートを1回にする |
| 5 | 結合する | `load_kitayama`で、商品コードからメニューの名前と値段をつなぐ |
| 6 | 空を見つける | `load_kitayama`で、メニューにない商品コードを見つけて`ValueError`にする |
| 7 | 辞書で置きかえる・空を埋める | `load_ekimae`で、個数の空欄を「売上÷単価」で埋める |
| 8 | 縦につなぐ | `combine`で、3つの表を1つにする |
| 9 | 並べる | `combine`で、日付・お店の順に並べる |
| 10 | 集計の表を作る | `daily_sales` |
| 11 | グループごとに集計する | `item_ranking` |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

pandasの表（**DataFrame**）と列（**Series**）の使い方を、小さな表で1つずつ試します。使う書き方の一般形を、先にまとめておきます。

```python title="一般形"
表 = pd.DataFrame({"列名": 値のリスト, "列名": 値のリスト})   # 表を作る
表 = pd.read_csv(ファイル, dtype=str)                        # CSVを読む（dtype=str は、全部を文字のまま）
列 = pd.Series(値のリスト)                                   # 列を作る
表["列名"]                                                   # 列を取り出す
列.str.replace("前", "後", regex=False)                      # どの行の文字も置きかえる（.str.strip() なども）
列.astype(型)                                                # 型を変える
pd.to_datetime(列, format="形")                              # 文字を日付にする
表.assign(列名=値)                                           # 列を足した表を返す
表[["列名", "列名"]]                                         # 列を選んで並べかえる
表.drop_duplicates(subset="列名")                            # その列が同じ行の、2つめ以降を消す
表.merge(別の表, on="列名", how="left")                      # その列でつなぐ（LEFT JOIN と同じ）
列.isna()                                                    # 空かどうか
表.loc[行の条件, "列名"]                                     # 条件に合う行の、その列
列.unique()                                                  # 重ならない値
列.map(辞書)                                                 # 辞書で置きかえる
列.fillna(値か列)                                            # 空のところを埋める
pd.concat([表, 表], ignore_index=True)                       # 縦につなぐ
表.sort_values(["列名", "列名"]).reset_index(drop=True)      # 並べて、行の番号を振り直す
表.pivot_table(index="行にする列", columns="列にする列", values="集計する列", aggfunc="sum", fill_value=0)   # 集計の表
```

#### 1. 表を作る・CSVを読む

**目的：** 3つの`load_…`は、まずCSVを全部文字のまま読みます。数のように見える列を勝手に変換されると、`"1,100"`のようなカンマ付きの金額を正しく直せないからです。

`pd.DataFrame({列名: 値のリスト, …})`で表を作れます。`pd.read_csv`は、ファイルの代わりに`io.StringIO(文字)`も読めます。`dtype=str`にすると、全部の列を文字のまま読みます。

```pycon
>>> import io
>>> import pandas as pd
>>> raw = pd.read_csv(io.StringIO("日付,商品,金額\n2027/03/01,ブレンド,\"1,100\"\n2027/03/02,ラテ,550\n"), dtype=str)
>>> raw
           日付    商品     金額
0  2027/03/01  ブレンド  1,100
1  2027/03/02    ラテ    550
>>> raw["金額"]
0    1,100
1      550
Name: 金額, dtype: str
```

#### 2. 列を直す

**目的：** 三条店の金額は`"1,100"`のようなカンマ付きの文字、日付は`2027/03/01`の形です。`load_sanjo`は、これを数と日付に直します。駅前店は商品名の前後に空白があるので、`load_ekimae`は取り除きます。

列の`.str.replace(",", "", regex=False)`は、どの行の文字も置きかえます。`.astype(int)`は型を変えます。`pd.to_datetime(列, format="%Y/%m/%d")`は、その形の文字を日付にします。

```pycon
>>> raw["金額"].str.replace(",", "", regex=False).astype(int)
0    1100
1     550
Name: 金額, dtype: int64
>>> pd.to_datetime(raw["日付"], format="%Y/%m/%d")
0   2027-03-01
1   2027-03-02
Name: 日付, dtype: datetime64[us]
>>> " ラテ ".strip()
'ラテ'
>>> pd.Series([" ラテ ", "ブレンド"]).str.strip()
0      ラテ
1    ブレンド
dtype: str
```

#### 3. 新しい表に組み立てる・列を足す

**目的：** 3つの`load_…`は、直した列を集めて、`store`・`date`・`item`・`qty`・`amount`の決まった5列の表を作ります。どのお店のデータかが分かるように、`store`の列を足します。

`pd.DataFrame({列名: Series, …})`で、直した列から新しい表を作れます。`assign(列名=値)`は、列を足した表を返します。`表[列名のリスト]`で、列を選んで並べかえます。

```pycon
>>> df = pd.DataFrame({"date": pd.to_datetime(raw["日付"], format="%Y/%m/%d"), "item": raw["商品"], "amount": raw["金額"].str.replace(",", "", regex=False).astype(int)})
>>> df.assign(store="三条")[["store", "date", "item", "amount"]]
  store       date  item  amount
0    三条 2027-03-01  ブレンド    1100
1    三条 2027-03-02    ラテ     550
```

#### 4. 重なりを消す

**目的：** 北山店のCSVには、同じレシートが2回入っています。`load_kitayama`は、レシートの番号が同じ行の2つめ以降を消します。

`drop_duplicates(subset=列)`は、その列が同じ行の2つめ以降を消します。同じレシートが2回入ってしまった売上を、1回にします。

```pycon
>>> sales = pd.DataFrame({"receipt_no": ["r1", "r1", "r2"], "item_code": ["A", "A", "Z"], "qty": [2, 2, 1]})
>>> sales = sales.drop_duplicates(subset="receipt_no")
>>> sales
  receipt_no item_code  qty
0         r1         A    2
2         r2         Z    1
```

#### 5. 結合する

**目的：** 北山店のCSVには、商品名と値段がなく、商品コードだけが入っています。`load_kitayama`は、商品コードでメニューの表とつないで、名前と値段を取り出します。

`merge(別の表, on=列, how="left")`は、その列で別の表とつなぎます（SQLの`LEFT JOIN`と同じ）。つなぐ相手がない行は、空（`NaN`）になります。`validate="many_to_one"`は、「メニューの側に同じコードが2つない」ことを確かめる指定です。

```pycon
>>> menu = pd.DataFrame({"item_code": ["A", "B"], "name": ["ブレンド", "ラテ"], "price": [480, 550]})
>>> merged = sales.merge(menu, on="item_code", how="left", validate="many_to_one")
>>> merged
  receipt_no item_code  qty  name  price
0         r1         A    2  ブレンド  480.0
1         r2         Z    1   NaN    NaN
```

商品コード`Z`はメニューにないので、`name`と`price`が空になりました。

#### 6. 空を見つける

**目的：** メニューにない商品コードは、つないでも名前が空になります。`load_kitayama`は、そういう行があれば、そのコードを並べて`ValueError`にします。

`isna()`は、値ごとに空かどうかを`True`・`False`で返します。`.any()`は、1つでも`True`があるかです。

```pycon
>>> merged["name"].isna()
0    False
1     True
Name: name, dtype: bool
>>> merged["name"].isna().any()
np.True_
```

`np.True_`は、numpy（pandasの中で使われているライブラリ）の`True`で、ふつうの`True`と同じように使えます。

`表.loc[行の条件, 列名]`は、条件に合う行の、その列だけを取り出します。`unique()`は、重ならない値です。これで、メニューにない商品コードの一覧が作れます。

```pycon
>>> merged.loc[merged["name"].isna(), "item_code"]
1    Z
Name: item_code, dtype: str
>>> sorted(merged.loc[merged["name"].isna(), "item_code"].unique())
['Z']
```

#### 7. 辞書で置きかえる・空を埋める

**目的：** 駅前店のCSVには、個数が空欄の行があります。`load_ekimae`は、商品名から値段を引いて、空欄のところだけ「売上÷値段」で埋めます。

`列.map(辞書)`は、値を辞書で置きかえます（ない値は空）。`列.fillna(別の列)`は、空のところだけを、別の列の同じ行の値で埋めます。

```pycon
>>> price = pd.Series(["ブレンド", "ラテ"]).map({"ブレンド": 480, "ラテ": 550})
>>> price
0    480
1    550
dtype: int64
>>> qty = pd.Series([2, None])
>>> qty.fillna(pd.Series([960, 1100]) // price)
0    2.0
1    2.0
dtype: float64
```

#### 8. 縦につなぐ

**目的：** `combine`は、3つのお店の表（同じ5列）を縦につないで、1つの表にします。

`pd.concat([表, 表], ignore_index=True)`は、表を縦につなぎます。`ignore_index=True`は、行の番号を0から振り直す指定です。

```pycon
>>> a = pd.DataFrame({"store": ["北山"], "date": ["03-02"], "item": ["ラテ"], "amount": [550]})
>>> b = pd.DataFrame({"store": ["三条", "三条"], "date": ["03-01", "03-02"], "item": ["ブレンド", "ラテ"], "amount": [480, 1100]})
>>> both = pd.concat([a, b], ignore_index=True)
>>> both
  store   date  item  amount
0    北山  03-02    ラテ     550
1    三条  03-01  ブレンド     480
2    三条  03-02    ラテ    1100
```

#### 9. 並べる

**目的：** `combine`は、まとめた表を日付・お店の順に並べ、行の番号を振り直します。

`sort_values([列, …])`で、その列の順に並べます。並べると行の番号がばらばらになるので、`reset_index(drop=True)`で0から振り直します。`kind="stable"`は、同じ値の行の順番を変えない並べ方です。

```pycon
>>> both = both.sort_values(["date", "store"], kind="stable").reset_index(drop=True)
>>> both
  store   date  item  amount
0    三条  03-01  ブレンド     480
1    三条  03-02    ラテ    1100
2    北山  03-02    ラテ     550
```

#### 10. 集計の表を作る

**目的：** `daily_sales`は、行を日付・列をお店にして、売上の合計を並べた表を作ります。

`pivot_table`は、行（`index`）と列（`columns`）を決めて、値（`values`）を集計した表を作ります。`aggfunc="sum"`は合計、`fill_value=0`は、値がないところを0にする指定です。

```pycon
>>> both.pivot_table(index="date", columns="store", values="amount", aggfunc="sum", fill_value=0)
store    三条   北山
date
03-01   480    0
03-02  1100  550
```

#### 11. グループごとに集計する

**目的：** `item_ranking`は、商品ごとに個数と売上を合計し、売上の多い順に並べます。

`groupby(列)`で同じ値の行をまとめ、`.agg(新しい列名=(列, "sum"))`で、まとめた行ごとに合計します。SQLの`GROUP BY`と同じ考え方です。

```pycon
>>> both.groupby("item").agg(amount=("amount", "sum")).sort_values("amount", ascending=False)
      amount
item
ラテ      1650
ブレンド     480
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル：** `13-data/01-pandas/clean_sales.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
source ../.venv/bin/activate
touch 13-data/01-pandas/clean_sales.py
```

<!-- design:13-data/01-pandas/clean_sales.py -->
**`13-data/01-pandas/clean_sales.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。`import pandas as pd`を書きます。
2. 3つの店を読む関数は、どれも同じ列の表を返します。

    | 列 | 型 | 中身 |
    |---|---|---|
    | `store` | 文字 | `"三条"`・`"北山"`・`"駅前"` |
    | `date` | 日付 | 売れた日 |
    | `item` | 文字 | 商品名（メニューの`name`と同じ） |
    | `qty` | 整数 | 個数（返品はマイナス） |
    | `amount` | 整数 | 金額（円） |

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `load_menu(path)` | `menu.csv`（`item_code`, `name`, `price`）を読む |
    | `load_sanjo(path)` | 三条店。cp932、日付は`2027/03/01`、金額はカンマ付きの文字 |
    | `load_kitayama(path, menu)` | 北山店。`receipt_no`の重複を消す。メニューと結合し、金額＝個数×単価。メニューにないコードがあれば`ValueError` |
    | `load_ekimae(path, menu)` | 駅前店。BOM付きUTF-8、日付は`2027-3-1`。商品名の前後の空白を取る。個数の空欄は売上÷単価で埋める |
    | `combine(frames)` | 表のリストを1つにまとめ、日付・店の順に並べ、行の番号を0から振り直す |
    | `daily_sales(df)` | 行が日付・列が店の、売上の合計の表 |
    | `item_ranking(df)` | 商品ごとの`qty`と`amount`の合計（列はこの順）を、金額の多い順に |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="13-data/01-pandas/clean_sales.py（ファイル全体の形）"
"""3店舗の売上CSVを、同じ形にそろえてまとめる。"""

import pandas as pd

# 必要なら、ここに決まった値（正規表現など）を、自分で考えて書く


def load_menu(path):
    """メニュー（item_code, name, price）を読む。"""
    ...  # 自分で書く


def load_sanjo(path):
    """三条店：cp932、日付は 2027/03/01、金額は "1,100" のようにカンマ付き。"""
    ...  # 自分で書く


def load_kitayama(path, menu):
    """北山店：商品はコードで、単価と個数から金額を出す。同じレシートが2回送られた日がある。"""
    ...  # 自分で書く


def load_ekimae(path, menu):
    """駅前店：BOM付き、日付は 2027-3-1、商品名の前後に空白、個数が空欄の行がある（売上÷単価で埋める）。"""
    ...  # 自分で書く


def combine(frames):
    """そろえた表を1つにまとめ、日付・店の順に並べる。"""
    ...  # 自分で書く


def daily_sales(df):
    """日ごと・店ごとの売上の合計（行：日付、列：店）。"""
    ...  # 自分で書く


def item_ranking(df):
    """商品ごとの個数と金額の合計を、金額の多い順に。"""
    ...  # 自分で書く
```

**書き方のヒント**

- `pd.read_csv(path, encoding="cp932", dtype=str)`のように、まず文字として読むと、思わぬ変換が起きない
- カンマを取るのは`.str.replace(",", "", regex=False)`、整数にするのは`.astype(int)`
- 結合は`raw.merge(menu, on="item_code", how="left", validate="many_to_one")`
- 空欄を別の列から埋めるのは`.fillna(別のSeries)`
- 並べ替えは`sort_values(["date", "store"])`、番号の振り直しは`reset_index(drop=True)`
- 集計の表は`pivot_table(index=..., columns=..., values=..., aggfunc="sum")`
<!-- /design -->

```bash
cd 13-data/01-pandas
python show_sales.py
```

```text
三条：469行　売上 358,320円
北山：358行　売上 267,550円
駅前：415行　売上 307,210円

合計：1242行　売上 933,080円

== 日ごとの売上（最初の7日）
store          三条     北山     駅前
date
2027-03-01  21190  18130  14910
2027-03-02  20810  17560  17080
2027-03-03  23770  16550  14720
2027-03-04  22190  16170  17020
2027-03-05  20430  18230  22450
2027-03-06  35270  25660  29760
2027-03-07  36630  27460  33940

== 商品ごと
         qty  amount
item
カフェラテ    532  292600
ブレンド     468  210600
抹茶ラテ     280  168000
サンドイッチ   182  118300
チーズケーキ   195   93600
コーヒーゼリー  119   49980
```

北山店は383行から、重複の25行を消して358行になりました。3月6日・7日（土日）は、どの店も売上が増えています。

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DATA-001-H1
```

```text
✅ 1 三条店を読む
✅ 2 北山店を読む
✅ 3 駅前店を読む
✅ 4 まとめて集計する

合格：4/4。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DATA-001-Q2`"

    来月から、4店舗めの「河原町店」が加わります。レジは北山店と同じ機械ですが、メニューに河原町店だけの商品（`K01`・季節のタルト）があります。

    - 今の`load_kitayama`をそのまま使うと、何が起きますか。それは良いことですか、困ることですか。
    - 店が増えても、そろえ方の間違いにすぐ気づけるようにするには、どんな確かめを足しますか。

## Claudeと答え合わせしよう

```text
I01-DATA-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - まず全部を同じ形（列・型・書き方）にそろえてから、まとめて集計する
    - 文字コード・日付の形は、推測させずに指定する
    - 重複は「何が同じなら同じ行か」を決めて消す。返品は消さない
    - 行数と合計を確かめ、おかしなデータは黙って捨てずにエラーにする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `UnicodeDecodeError` | 三条店を`encoding="cp932"`で読んだか |
| 駅前店の商品が6種類より多くなる | 商品名の前後の空白（全角の空白も）を取ったか |
| `qty`が小数（`float64`）のまま | 空欄を埋めたあと、整数（`int64`）に戻したか |
| 北山店が383行のまま | `receipt_no`で重複を消したか |
| 合計が933,080円にならない | 店ごとの行数と合計を、`show_sales.py`の結果と比べたか。どの店でずれているか |

!!! next "次のレベル"

    上級では、大きなデータを速く扱う方法（Polars・Parquet・DuckDB）、データの品質を自動で確かめる仕組み（スキーマの検証）、データの変更の履歴を残す方法を学びます。
