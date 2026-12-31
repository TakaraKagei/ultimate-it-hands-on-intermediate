---
id: I01-DB-004
title: ORMとマイグレーション
level: 中級
area: データベース
required: true
time_min: 105
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-22
versions:
  python: "3.14"
  sqlalchemy: "2.1"
  alembic: "1.20"
sources:
  - title: "SQLAlchemy 2.1 Documentation：ORM Quick Start"
    url: "https://docs.sqlalchemy.org/en/21/orm/quickstart.html"
  - title: "SQLAlchemy 2.1 Documentation：Relationship Loading Techniques"
    url: "https://docs.sqlalchemy.org/en/21/orm/queryguide/relationships.html"
  - title: "Alembic Documentation：Tutorial"
    url: "https://alembic.sqlalchemy.org/en/latest/tutorial.html"
  - title: "Alembic Documentation：Auto Generating Migrations"
    url: "https://alembic.sqlalchemy.org/en/latest/autogenerate.html"
---

# ORMとマイグレーション

## このページでできるようになること

- ORM（SQLAlchemy）で、表をPythonのクラスとして扱い、データを出し入れできる
- ORMで起きやすい「N+1」の問題に気づき、まとめて読み込む書き方で直せる
- マイグレーション（Alembic）で、表の変更を記録し、当てたり戻したりできる
- 自動で作られたマイグレーションを、そのまま信じずにレビューできる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/04-orm/alembic.ini`、`migrations/env.py` | 最初からある（Alembicの設定） |
| `07-db/04-orm/migrations/versions/0001_create_tables.py` | 最初からある（最初の表を作る変更） |
| `07-db/04-orm/demo_n_plus_one.py` | 最初からある（N+1を見る） |
| `07-db/04-orm/models.py` | 自分で作る（`I01-DB-004-H1`） |
| `07-db/04-orm/repo.py` | 自分で作る（`I01-DB-004-H1`） |
| `07-db/04-orm/migrations/versions/0002_add_allergy.py` | コマンドで作る（`I01-DB-004-H1`） |

## 案件の場面

!!! case "Issue #55　予約にアレルギーの欄を足したい"

    **森店長より：**
    予約のときに、アレルギーを聞いておきたいです。キッチンで、当日の予約の一覧と一緒に見られるようにしてください。

    **北村さん：** 本番のデータベースには、もう予約が入っている。手で`ALTER TABLE`するのではなく、**マイグレーション**で変更を記録して、開発・テスト・本番に同じ手順で当てよう。
    それと、予約の処理は今後増えるから、SQLを毎回書くより、ORMで扱えるようにしておこう。

## まずイメージをつかもう

!!! analogy "例えると"

    **ORM**は、データベースとの**通訳**です。Pythonで「佐藤さんの予約を全部」と頼むと、通訳がSQLに訳して、データベースから受け取った行を、Pythonのオブジェクトにして渡してくれます。
    **マイグレーション**は、お店の**改装の記録**です。「2月1日：カウンターを作った」「2月15日：棚を1つ足した」と、番号を付けて記録しておけば、2号店を作るときも同じ順番で改装できます。間違えたら、1つ前に戻せます。

    **例えが合わないところ：** 通訳は、気をきかせてまとめて訳してはくれません。「1人ずつお客さまの名前を教えて」と頼み方を間違えると、20人なら20回、データベースに聞きに行きます（N+1）。何回聞きに行っているかは、自分で確かめる必要があります。

```mermaid
flowchart LR
  subgraph PY["Python"]
    M["models.py<br>class Reservation"]
    R["repo.py<br>reservations_on(day)"]
  end
  R --> ORM["SQLAlchemy<br>（通訳）"]
  M --> ORM
  ORM -- "SELECT …" --> DB[("データベース")]
  subgraph MIG["migrations/versions"]
    V1["0001 表を作る"] --> V2["0002 allergy を足す"]
  end
  MIG -- "alembic upgrade head" --> DB
```

## 仕組みを知ろう

### SQLAlchemyのモデル

表は、`DeclarativeBase`を継承したクラスで表します。`Mapped[型]`で列の型を書き、`relationship`で表どうしのつながりを書きます。

```python
class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    day: Mapped[date]
    allergy: Mapped[str | None] = mapped_column(String(100))   # None を許す → NULL を許す列

    customer: Mapped["Customer"] = relationship(back_populates="reservations")
```

データの出し入れは、**セッション**（`Session`）を通して行います。`session.add()`で追加の予定に入れ、`session.commit()`で確定します。`session.flush()`は、確定はせずにSQLだけを送って、番号（`id`）を付けてもらいます。

### N+1の問題

`reservation.customer`のように、つながった先を使うと、SQLAlchemyはそのときにSQLを実行して、お客さまを読み込みます（**遅延読み込み**）。予約が20件あると、「予約の一覧で1回」＋「お客さまを1人ずつ20回」で、21回のSQLになります。これを**N+1**と呼びます。

```mermaid
flowchart TD
  subgraph N1["そのまま：21回"]
    A1["SELECT 予約（1回）"] --> A2["SELECT お客さま id=1"]
    A2 --> A3["SELECT お客さま id=2"]
    A3 --> A4["…あと18回"]
  end
  subgraph SI["selectinload：2回"]
    B1["SELECT 予約（1回）"] --> B2["SELECT お客さま<br>WHERE id IN (1, 2, …, 20)"]
  end
```

`.options(selectinload(Reservation.customer))`を付けると、お客さまをまとめて1回で読み込みます。

### マイグレーション

| コマンド | すること |
|---|---|
| `alembic upgrade head` | まだ当てていない変更を、いちばん新しいもの（head）まで当てる |
| `alembic downgrade -1` | 1つ前に戻す |
| `alembic current` | 今どこまで当てたかを表示する |
| `alembic revision --autogenerate -m "説明"` | モデルとデータベースを比べて、違いから変更のファイルを作る |

Alembicは、データベースの中の`alembic_version`という表に、どこまで当てたかを記録します。だから、同じコマンドを何回実行しても、当てていない変更だけが当たります。

!!! info "現場では"

    マイグレーションのファイルは、コードと一緒にGitで管理し、PRでレビューします。`--autogenerate`は便利ですが、**列の名前の変更を「削除＋追加」と判断する**など、意図と違うファイルを作ることがあります（Q2）。本番に当てる前に、必ず中身を読み、テスト用のデータベースで`upgrade`と`downgrade`を試します。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ORM（Object-Relational Mapping） | 表の行とプログラムのオブジェクトを対応させ、SQLを書かずにデータを扱う仕組み |
| <span class="term-star">★</span>マイグレーション（Migration） | データベースの表の変更を、番号付きのファイルとして記録し、順番に当てる仕組み |
| <span class="term-star">★</span>N+1問題 | 一覧を1回読んだあと、1件ごとに追加のSQLが走り、SQLの回数が件数に比例して増える問題 |
| ☆セッション（Session） | ORMで、データベースとのやり取りと、変更の予定をまとめて管理するもの |
| ☆遅延読み込み（Lazy loading） | つながった先のデータを、使うときに初めて読み込むこと |

!!! question "考えてみよう　`I01-DB-004-Q1`"

    北村さんは「SQLを毎回書くより、ORMで扱えるようにしよう」と言いました。

    - ORMを使うと、SQLを直接書くのに比べて、どんな良いことがありますか。2つ挙げてください。
    - 逆に、ORMを使うときに気をつけることは何ですか。このページで見たことから1つ、自分で考えたことから1つ挙げてください。

## 動かしてみよう

### 1. N+1を見る

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace/07-db/04-orm
source ~/ultimate-it-hands-on-intermediate/.venv/bin/activate
python demo_n_plus_one.py
```

```text
そのまま：予約 20 件の名前を出すのに、SQLを 21 回実行しました
selectinload を付ける：予約 20 件の名前を出すのに、SQLを 2 回実行しました
```

予約が1000件なら、そのままでは1001回です。1回のSQLが速くても、回数が増えると画面が遅くなります。

### 2. 最初の表を作る

```bash
alembic upgrade head
alembic current
```

```text
INFO  [alembic.runtime.migration] Context impl SQLiteImpl.
INFO  [alembic.runtime.migration] Will assume non-transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, お客さまと予約の表を作る
...
0001 (head)
```

フォルダに`cafe.db`ができ、`0001`の変更が当たりました。

## 自分で書いてみよう　`I01-DB-004-H1`

Issue #55のために、モデル・予約の関数・マイグレーションを作ります。

```mermaid
flowchart TD
  A["1 models.py を書く<br>（0001 の表 ＋ allergy）"] --> B["2 alembic revision --autogenerate<br>→ 0002_add_allergy.py ができる"]
  B --> C["3 できたファイルを読んで確かめる"]
  C --> D["4 alembic upgrade head<br>downgrade -1 → upgrade head"]
  D --> E["5 repo.py を書く"]
  E --> F["python check.py"]
```

### 設計で使う書き方を小さく試そう

**これから何をするか：** このあと、SQLを直接書かずに、Pythonのクラスでデータベースを扱う（ORM）書き方で、予約のプログラムを作ります。

- `models.py`の`Customer`・`Reservation`：お客さまと予約の表を、クラスで書く
- `repo.py`の`add_reservation`：電話番号でお客さまを探し、いなければ追加してから、予約を追加する
- `repo.py`の`reservations_on`：その日の予約を、お客さまと一緒に読み込む

ORMには、SQLAlchemyを使います。

| 順 | 試すこと | 設計のどこで使うか |
|---|---|---|
| 1 | 表をクラスで書く | `models.py`の`Customer`・`Reservation` |
| 2 | 追加して、探す | `add_reservation`で、お客さまを探す・追加する・予約を追加して番号を付ける |
| 3 | `*`のあとは名前を付けて渡す | `add_reservation(session, *, phone, name, day, party, allergy=None)` |

書く前に、これらの書き方を、対話モードで小さく試します。作業フォルダで仮想環境を有効にし、`python`と打って対話モードを始めます。

#### 1. 表をクラスで書く

**目的：** `models.py`では、`customers`と`reservations`の表を、`CREATE TABLE`ではなくクラスで書きます。列の型・主キー・文字数の上限も、クラスの中に書きます。小さな`Item`の表で、書き方を試します。

SQLAlchemyでは、`DeclarativeBase`を受けつぐ`Base`を1つ作り、表ごとに`Base`を受けつぐクラスを書きます。`__tablename__`が表の名前、`Mapped[型]`の欄が列です。`mapped_column(…)`で、主キーや文字数の上限などを決めます。ここでは小さな`Item`の表で試します。

```python title="一般形"
class Base(DeclarativeBase):
    pass

class クラス名(Base):
    __tablename__ = "表の名前"
    列の名前: Mapped[型] = mapped_column(決まり)   # primary_key=True は主キー、String(文字数) は文字数の上限

engine = create_engine("データベースのURL")       # データベースにつなぐ準備をする
Base.metadata.create_all(engine)                  # クラスから表を作る
```

```pycon
>>> from sqlalchemy import String, create_engine, select
>>> from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
>>> class Base(DeclarativeBase):
...     pass
...
>>> class Item(Base):
...     __tablename__ = "items"
...     id: Mapped[int] = mapped_column(primary_key=True)
...     name: Mapped[str] = mapped_column(String(20), unique=True)
...     note: Mapped[str | None] = mapped_column(String(100))
...
>>> engine = create_engine("sqlite://")
>>> Base.metadata.create_all(engine)
```

`create_engine("sqlite://")`は、メモリの中だけのSQLiteにつなぎます。`Base.metadata.create_all(engine)`は、クラスから表を作ります（この演習では、表はAlembicで作ります）。`Mapped[str | None]`は「空（`NULL`）でもよい列」です。

| 行 | すること |
|---|---|
| `class Base(DeclarativeBase): pass` | 表のクラスの親を1つ作る |
| `class Item(Base):` | `items`の表を表すクラス |
| `id: Mapped[int] = mapped_column(primary_key=True)` | 整数の主キーの列 |
| `name: Mapped[str] = mapped_column(String(20), unique=True)` | 20文字までの、重ならない文字の列（`Customer`の`phone`と同じ形） |
| `note`の行 | 空でもよい列（`Reservation`の`allergy`と同じ形） |
| `create_engine("sqlite://")` → `create_all(engine)` | メモリの中のSQLiteにつなぎ、クラスから表を作る（この演習では、表はAlembicで作る） |

#### 2. 追加して、探す

**目的：** `add_reservation`は、電話番号でお客さまを探し（`SELECT`にあたる）、いなければ追加し（`INSERT`にあたる）、予約を追加して番号の付いた予約を返します。そのための、追加・番号を付ける・探すの書き方を試します。

`Session`が、データベースとのやりとりをまとめます。`add`で追加し、`flush`でデータベースに送ると、番号（`id`）が付きます。`select(クラス).where(条件)`で探す文を作り、`scalar`で1件（なければ`None`）を取り出します。

```python title="一般形"
session = Session(engine)
session.add(インスタンス)                               # 追加する
session.flush()                                         # データベースに送る（番号が付く。確定はまだ）
session.scalar(select(クラス).where(クラス.列 == 値))   # 条件に合う1件を取り出す（なければ None）
session.commit()                                        # 確定する
session.close()                                         # 終わる
```

```pycon
>>> session = Session(engine)
>>> item = Item(name="ブレンド")
>>> print(item.id)
None
>>> session.add(item)
>>> session.flush()
>>> item.id
1
>>> found = session.scalar(select(Item).where(Item.name == "ブレンド"))
>>> found.name
'ブレンド'
>>> print(session.scalar(select(Item).where(Item.name == "ラテ")))
None
>>> session.close()
```

`flush`の前は`id`が`None`で、後は`1`になりました。`flush`は送るだけで、確定（`commit`）はまだです。

| 行 | すること |
|---|---|
| `item = Item(name="ブレンド")` | 追加するもの。まだ番号はない（`None`） |
| `session.add(item)` → `session.flush()` | 追加して、データベースに送る。番号の`1`が付いた。`add_reservation`は、ここまでして予約を返す |
| `session.scalar(select(Item).where(Item.name == "ブレンド"))` | 名前で探して1件取り出す（`add_reservation`で、電話番号でお客さまを探す） |
| `…(Item.name == "ラテ")` | いなければ`None`。そのときは追加する |

`flush`は送るだけで、確定（`commit`）はまだです。`commit`は、`add_reservation`を呼ぶ側がします。

#### 3. `*`のあとは名前を付けて渡す

**目的：** `add_reservation`は、電話番号・名前・日・人数など、引数がたくさんあります。順番を取り違えると、名前の欄に電話番号が入ってしまいます。そこで、名前を付けないと渡せないようにします。

関数の引数に`*`を書くと、そのあとの引数は、`phone="…"`のように名前を付けないと渡せません。たくさんの引数の取り違えを防げます。

```python title="一般形"
def 関数名(引数, *, 名前で渡す引数, 名前で渡す引数):
    処理

関数名(値, 名前で渡す引数=値, 名前で渡す引数=値)
```

```pycon
>>> def add(session, *, phone, name):
...     return f"{name}（{phone}）"
...
>>> add(None, phone="090", name="佐藤")
'佐藤（090）'
>>> add(None, "090", "佐藤")
Traceback (most recent call last):
  ...
TypeError: add() takes 1 positional argument but 3 were given
```

試し終わったら、`exit()`で対話モードを終わります。

### 書いてみよう

**作るファイル**（作業フォルダ`1-workspace`の中）：

- `07-db/04-orm/models.py`
- `07-db/04-orm/repo.py`
- `07-db/04-orm/migrations/versions/0002_add_allergy.py`（コマンドで作る）

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
touch 07-db/04-orm/models.py 07-db/04-orm/repo.py
```

<!-- design:07-db/04-orm/models.py -->
**`07-db/04-orm/models.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。
2. 使うものを読み込みます。

    ```python
    from datetime import date

    from sqlalchemy import CheckConstraint, ForeignKey, String
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
    ```

3. `class Base(DeclarativeBase): pass`を書きます。
4. `migrations/versions/0001_create_tables.py`を読み、同じ表を表すクラスを、**自分で考えて**書きます。

    | クラス | 表 | 列と、つながり |
    |---|---|---|
    | `Customer` | `customers` | `id`（主キー）、`name`（50文字まで）、`phone`（20文字まで、重ならない）。`reservations`で、そのお客さまの予約のリスト |
    | `Reservation` | `reservations` | `id`（主キー）、`customer_id`（`customers.id`への外部キー）、`day`（日付）、`party`（数）、**`allergy`（100文字まで、空でもよい）**。`customer`で、予約したお客さま |

5. `Reservation`には、0001と同じ`CheckConstraint`（名前も同じ`ck_reservations_party`）を、`__table_args__ = (…,)`で付けます。

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="07-db/04-orm/models.py（ファイル全体の形）"
"""お客さまと予約の表を、Pythonのクラスで表す（SQLAlchemy）。"""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Customer(Base):
    ...  # 自分で書く


class Reservation(Base):
    ...  # 自分で書く
```

**書き方のヒント**

- 文字数の上限は`mapped_column(String(50))`、重ならないのは`unique=True`
- 2つのクラスの`relationship`に、お互いの名前を`back_populates=`で書くと、両方向から行き来できる
- まだ定義していないクラスは、`Mapped[list["Reservation"]]`のように、文字列で書く
<!-- /design -->

models.pyが書けたら、モデルとデータベースの違いから、マイグレーションのファイルを作ります。`--rev-id 0002`で、変更の番号を`0002`にします。

```bash
cd 07-db/04-orm
alembic revision --autogenerate -m "add allergy" --rev-id 0002
```

```text
INFO  [alembic.autogenerate.compare.tables] Detected added column 'reservations.allergy'
Generating …/migrations/versions/0002_add_allergy.py ...  done
```

`Detected`の行が、`allergy`の1つだけなら、models.pyは0001の表と同じに書けています。ほかの行が出たら、models.pyを見直し、できたファイルを消してから、もう一度作ります。できた`0002_add_allergy.py`を開いて、`upgrade`と`downgrade`の中身を**読んで確かめましょう**。確かめたら、当てて、戻して、また当てます。

できたファイルの読み方です。`import sqlalchemy as sa`は、SQLAlchemyを`sa`という短い名前で読み込む行です。`from typing import Sequence, Union`の`Union[A, B]`は、型ヒントの「AかB」（`A | B`と同じ）、`Sequence`は「リストやタプルのような並び」です。`upgrade()`の`with op.batch_alter_table("reservations") as batch_op:`は、「`reservations`の表を変える準備」です。SQLiteは表の変更が苦手なので、新しい表を作って写す方法で、まとめて変えます。その中の`batch_op.add_column(…)`は、「100文字までの、空でもよい`allergy`の列を足す」という意味です。列の中身は、`sa.Column("allergy", sa.String(100), nullable=True)`で決めています。`downgrade()`の`batch_op.drop_column("allergy")`は、「その列を消す」です。

```bash
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

<!-- design:07-db/04-orm/repo.py -->
**`07-db/04-orm/repo.py`の設計**

1. ファイルの最初に、何をするファイルかを書きます（docstring）。
2. 使うものを読み込みます。

    ```python
    from datetime import date

    from sqlalchemy import select
    from sqlalchemy.orm import Session, selectinload

    from models import Customer, Reservation
    ```

    `from models import …`は、同じフォルダの`models.py`（上で書いたファイル）から、クラスを読み込む行です。

3. 次の関数を、**中身を自分で考えて**書きます。

    | 関数 | すること |
    |---|---|
    | `add_reservation(session, *, phone, name, day, party, allergy=None)` | 電話番号のお客さまを探し、いなければ追加する。予約を追加し、`flush`して、番号の付いた予約を返す。`commit`は呼ぶ側がする |
    | `reservations_on(session, day)` | その日の予約を、番号の順にリストで返す。お客さまもまとめて読み込む（N+1にしない） |

ファイル全体は、次の形になります。`...  # 自分で書く`のところを、上の表と下の「書き方のヒント」を見ながら、自分で考えて書きます。それ以外は、このまま打ち込みます。インデント（字下げ）も、この形のとおりにします。必要なら、自分で小さな関数を足してもかまいません。

```python title="07-db/04-orm/repo.py（ファイル全体の形）"
"""予約のデータを出し入れする関数（画面やAPIからは、これを呼ぶ）。"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Customer, Reservation


def add_reservation(session: Session, *, phone: str, name: str, day: date, party: int,
                    allergy: str | None = None) -> Reservation:
    """予約を追加する。電話番号のお客さまがいなければ、お客さまも追加する。"""
    ...  # 自分で書く


def reservations_on(session: Session, day: date) -> list[Reservation]:
    """その日の予約を、番号の順に返す。お客さまの情報も、まとめて読み込んでおく。"""
    ...  # 自分で書く
```

**書き方のヒント**

- 1件を探すのは`session.scalar(select(Customer).where(Customer.phone == phone))`（なければ`None`）
- 何件かを取り出すのは`list(session.scalars(stmt))`
- `Reservation(customer=customer, …)`のように、`relationship`にオブジェクトを渡すと、`customer_id`は自動で入る
- 引数の`*`のあとは、`phone="…"`のように名前を付けて渡す決まり
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-intermediate/1-workspace
python check.py I01-DB-004-H1
```

```text
✅ 1 表をクラスで表せる
✅ 2 予約を追加できる
✅ 3 その日の予約をまとめて読む
✅ 4 変更を当てて戻せる
✅ 5 クラスと表の定義がそろっている

合格：5/5。Claudeと答え合わせをしてみよう。
```

!!! question "考えてみよう　`I01-DB-004-Q2`"

    しばらくして、店長から「`allergy`という名前は分かりにくいので、`allergy_note`にしてほしい」と頼まれました。山田さんがmodels.pyの列の名前を変えて、`--autogenerate`を実行すると、次のファイルができました。

    ```python
    def upgrade() -> None:
        with op.batch_alter_table('reservations', schema=None) as batch_op:
            batch_op.add_column(sa.Column('allergy_note', sa.String(length=100), nullable=True))
            batch_op.drop_column('allergy')
    ```

    - このまま本番に当てると、何が起きますか。
    - どう直せばよいでしょうか。

## Claudeと答え合わせしよう

```text
I01-DB-004-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ORMは、表をクラスとして扱える通訳。でも、裏で何回SQLが走っているかは、自分で確かめる
    - 一覧でつながった先を使うときは、`selectinload`などでまとめて読み込み、N+1を防ぐ
    - 表の変更はマイグレーションで記録し、どの環境にも同じ手順で当てる。戻す手順（`downgrade`）も書く
    - 自動で作られたマイグレーションは、必ず読んでから当てる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `alembic: command not found` | 仮想環境を有効にしたか。`pip install -r requirements.txt`をしたか |
| `FAILED: Can't locate revision identified by '0002'` | `cafe.db`に、消したファイルの番号が記録されている。`cafe.db`を消して`alembic upgrade head`からやり直す（練習用のデータベースなので消してよい） |
| `--autogenerate`で、`allergy`以外も`Detected`と出る | models.pyの列の名前・型・文字数・`unique`・外部キーが、0001と同じか |
| 「その日の予約をまとめて読む」が不合格 | `.options(selectinload(Reservation.customer))`を付けたか |

!!! next "次のレベル"

    上級では、止めずに表を変える方法（列を足す→両方に書く→読み替える→消す、の段階的な変更）、大きな表のマイグレーションにかかる時間の見積もり、ORMの非同期の使い方を学びます。
