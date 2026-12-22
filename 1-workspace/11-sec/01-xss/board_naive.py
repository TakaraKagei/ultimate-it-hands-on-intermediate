"""口コミの掲示板（山田さんの最初の版。XSSの脆弱性がある。練習用なので、公開しない）。

使い方:
    python board_naive.py        # board_naive.html を作る
"""

import json
from pathlib import Path


def render_review(review: dict) -> str:
    stars = "★" * review["rating"]
    link = f'<a href="{review["website"]}">サイト</a>' if review["website"] else ""
    return (
        f'<li class="review" title="{review["name"]}さんの口コミ">'
        f'<strong>{review["name"]}</strong> {stars}<p>{review["comment"]}</p>{link}</li>'
    )


def render_board(reviews: list[dict]) -> str:
    items = "\n".join(render_review(r) for r in reviews)
    return f'<!DOCTYPE html>\n<html lang="ja"><meta charset="utf-8"><title>口コミ</title>\n<ul>\n{items}\n</ul></html>\n'


if __name__ == "__main__":
    reviews = json.loads(Path("reviews.json").read_text(encoding="utf-8"))
    Path("board_naive.html").write_text(render_board(reviews), encoding="utf-8")
    print("board_naive.html を作りました")
