#!/usr/bin/env bash
# ログのフォルダを調べて、エラーのまとめを表示する。
#
# 使い方: ./report.sh ログのフォルダ [日付（例：2027-03-12）]
set -euo pipefail

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
  echo "使い方: $0 ログのフォルダ [日付]" >&2
  exit 2
fi
dir=$1
day=${2:-}
if [ ! -d "$dir" ]; then
  echo "フォルダがありません: $dir" >&2
  exit 2
fi

# 数えて、多い順に並べる（引数があれば、その件数だけ）
top() {
  if [ $# -eq 0 ]; then
    sort | uniq -c | sort -rn
  else
    sort | uniq -c | sort -rn | head -n "$1"
  fi
}

echo "ログのフォルダ：$dir"
echo ".log のファイル：$(find "$dir" -type f -name "*${day}*.log" | wc -l | tr -d ' ')個"

echo "--- ステータス別の件数 ---"
find "$dir" -type f -name "access-*${day}*.log" -exec cat {} + | awk '{print $9}' | top

echo "--- 500エラーが多いパス（上位3件） ---"
find "$dir" -type f -name "access-*${day}*.log" -exec cat {} + | awk '$9 == 500 {print $7}' | top 3

echo "--- ERRORが多いメッセージ（上位3件） ---"
# grep は、1件も見つからないと終了コード1を返す。pipefail で止まらないように || true を付ける
{ find "$dir" -type f -name "*${day}*.log" -exec grep -h ' ERROR ' {} + || true; } \
  | cut -d' ' -f3- | sed -e 's/ order=.*//' -e 's/ key=.*//' | top 3
