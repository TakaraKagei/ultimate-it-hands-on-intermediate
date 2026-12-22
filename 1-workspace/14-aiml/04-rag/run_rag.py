"""質問に近い文書を探し、正解の文書が見つかった割合と、Claude への依頼を表示する。

使い方：
    python run_rag.py                       # 検索だけ（無料）
    python run_rag.py "質問"                 # その質問で検索して、依頼の中身を表示（無料）
    python run_rag.py "質問" --real          # 本物の Claude API に答えてもらう（費用がかかる）
"""

import csv
import json
import sys
from pathlib import Path

from rag import build_index, build_request, hit_rate, search

DATA = Path(__file__).parent / "data"


def load(name):
    with open(DATA / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    docs = load("docs.csv")
    index = build_index(docs)
    by_id = {d["id"]: d for d in docs}
    args = [a for a in sys.argv[1:] if not a.startswith("--")]

    if not args:
        questions = load("questions.csv")
        for q in questions:
            top = search(index, q["question"], 3)
            mark = "  " if q["answer_id"] in [i for i, _ in top] else "✗ "
            found = "  ".join(f"{i}({s:.2f})" for i, s in top)
            print(f"{mark}{q['question']:<24}正解 {q['answer_id']}  →  {found}")
        print(f"\n上位3件に正解が入った割合：{hit_rate(index, questions, 3):.0%}")
        return

    question = args[0]
    top = search(index, question, 3)
    req = build_request(question, [by_id[i] for i, _ in top])
    if "--real" not in sys.argv:
        print(json.dumps(req, ensure_ascii=False, indent=2))
        return
    import anthropic  # pip install anthropic

    response = anthropic.Anthropic().messages.create(**req)
    print(next((b.text for b in response.content if b.type == "text"), ""))
    print(f"（stop_reason={response.stop_reason}　入力 {response.usage.input_tokens}　出力 {response.usage.output_tokens} トークン）")


if __name__ == "__main__":
    main()
