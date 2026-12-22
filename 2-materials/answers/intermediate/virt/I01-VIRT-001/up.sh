#!/bin/bash
# 予約APIとデータベースを起動する（何回実行してもよい）
set -euo pipefail
cd "$(dirname "$0")"

# 1. コンテナどうしが名前で通信するためのネットワーク（なければ作る）
docker network inspect cafe-net >/dev/null 2>&1 || docker network create cafe-net

# 2. データベースのデータを残すためのボリューム（なければ作る）
docker volume create cafe-data

# 3. データベース。ポートは外に出さない（APIからだけ使う）
docker run -d --name cafe-db \
  --network cafe-net \
  -v cafe-data:/var/lib/postgresql \
  -e POSTGRES_PASSWORD=practice \
  postgres:18

# 4. データベースが準備できるまで待つ
until docker exec cafe-db pg_isready -h localhost -U postgres >/dev/null 2>&1; do
  sleep 1
done

# 5. 予約APIのイメージを作って起動する。データベースは名前（cafe-db）で指す
docker build -t cafe-api api
docker run -d --name cafe-api \
  --network cafe-net \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql://postgres:practice@cafe-db:5432/postgres \
  cafe-api

echo "http://localhost:8000/ で動いています"
