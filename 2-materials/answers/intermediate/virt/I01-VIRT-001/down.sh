#!/bin/bash
# 予約APIとデータベースを止める。データ（ボリューム cafe-data）は残す
set -euo pipefail

docker rm -f cafe-api cafe-db
