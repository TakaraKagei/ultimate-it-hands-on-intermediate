"""口コミの掲示板（XSSを直した版）。

外から来た文字は、HTMLに埋め込むときに必ずエスケープする。リンクは http・https だけを許す。

使い方:
    python board.py        # board.html を作る
"""

import html
import json
from pathlib import Path
from urllib.parse import urlsplit

ALLOWED_SCHEMES = ("http", "https")
CSP = "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'"


def esc(text) -> str:
    """HTMLの本文にも属性の値にも使えるように、& < > " ' をエスケープする。"""
    return html.escape(str(text), quote=True)


def safe_url(url: str) -> str:
    """http・https のURLならエスケープして返す。それ以外（javascript: など）は "#" を返す。"""
    scheme = urlsplit(url.strip()).scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        return "#"
    return esc(url.strip())


def stars(rating) -> str:
    """評価を、1〜5の★にする。数でない・範囲の外なら ValueError。"""
    value = int(rating)
    if not 1 <= value <= 5:
        raise ValueError(f"評価は1〜5です：{rating}")
    return "★" * value


def render_review(review: dict) -> str:
    name = esc(review["name"])
    link = ""
    if review.get("website"):
        link = f'<a href="{safe_url(review["website"])}" rel="nofollow noopener">サイト</a>'
    return (
        f'<li class="review" title="{name}さんの口コミ">'
        f'<strong>{name}</strong> {stars(review["rating"])}<p>{esc(review["comment"])}</p>{link}</li>'
    )


def render_board(reviews: list[dict]) -> str:
    items = "\n".join(render_review(r) for r in reviews)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="ja"><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{esc(CSP)}"><title>口コミ</title>\n'
        f"<ul>\n{items}\n</ul></html>\n"
    )


if __name__ == "__main__":
    reviews = json.loads(Path("reviews.json").read_text(encoding="utf-8"))
    Path("board.html").write_text(render_board(reviews), encoding="utf-8")
    print("board.html を作りました")
