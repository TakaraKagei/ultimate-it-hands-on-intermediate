"""お問い合わせを分類して、結果・正解率・トークン・料金を表示する。

使い方：
    python run_classify.py          # 練習用の偽物で動かす（無料）
    python run_classify.py --real   # 本物の Claude API を呼ぶ（費用がかかる）
"""

import csv
import sys
from pathlib import Path

from classify import MODEL, PRICES, accuracy, build_request, classify_all, cost_usd
from fake_client import FakeClient, Usage

DATA = Path(__file__).parent / "data"


def load_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return [{"id": r["id"], "text": r["text"]} for r in csv.DictReader(f)]


def load_labels(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {r["id"]: r["label"] for r in csv.DictReader(f)}


def real_client(rows):
    """本物のクライアントを作る。呼ぶ前に、最大の料金を見せて確かめる。"""
    import anthropic  # pip install anthropic

    max_out = build_request("")["max_tokens"]
    worst = len(rows) * max_out * PRICES[MODEL][1] / 1_000_000
    print(f"{len(rows)}件を {MODEL} で分類します。")
    print(f"出力の料金は、最大で ${worst:.2f}（max_tokens {max_out} × {len(rows)}件）。入力の分は、実行後に表示します。")
    if input("続けますか？ [y/N] ").strip().lower() != "y":
        sys.exit("やめました。")
    return anthropic.Anthropic()


def main():
    rows = load_rows(DATA / "inquiries.csv")
    labels = load_labels(DATA / "labels.csv")
    client = real_client(rows) if "--real" in sys.argv else FakeClient()

    results = classify_all(client, rows)
    for r in results:
        mark = "？" if r["category"] == "要確認" else ("  " if r["category"] == labels[r["id"]] else "✗ ")
        print(f"{mark}{r['id']}  {r['category']:<4}  （正解 {labels[r['id']]}）  {r['reason']}")

    correct, judged = accuracy(results, labels)
    review = len(results) - judged
    print(f"\n正解率：{correct}/{judged}（要確認 {review}件は、人が見る）")

    usage = Usage(sum(r["input_tokens"] for r in results), sum(r["output_tokens"] for r in results))
    print(f"トークン：入力 {usage.input_tokens:,}　出力 {usage.output_tokens:,}")
    for model in PRICES:
        print(f"  {model:<16} ${cost_usd(usage, model):.4f}")


if __name__ == "__main__":
    main()
