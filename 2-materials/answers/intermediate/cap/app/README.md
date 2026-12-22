# こもれび珈琲 席の予約

お客さまが、ネットで席を予約・確認・取り消しできるシステムです。API（FastAPI）と画面（HTML・JavaScript）、データベース（SQLite）でできています。

## 必要なもの

- Docker（Docker Compose が使えるもの）
- 開発とテストをするときは、Python 3.14

## 起動のしかた

```bash
docker compose up -d --build
```

ブラウザで `http://localhost:8000/` を開きます。止めるときは次のとおりです。

```bash
docker compose down
```

予約のデータは `cafe-data` のボリュームに残ります。データも消すときは `docker compose down -v` を使います。

## テストのしかた

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

## 設定

| 環境変数 | 意味 | 既定 |
|---|---|---|
| `CAFE_DB` | SQLite のファイルの場所 | `cafe.db`（コンテナでは `/data/cafe.db`） |

## 構成

| ファイル | 役割 |
|---|---|
| `main.py` | API |
| `web.py` | API に画面を足して配る |
| `static/` | 画面 |
| `db/schema.sql` | テーブル |
| `tests/` | API のテスト |
| `docs/` | 要件と API の設計 |
