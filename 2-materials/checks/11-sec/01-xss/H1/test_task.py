"""I01-SEC-001-H1 のチェック内容（作ったHTMLを、ブラウザと同じように部品に分けて調べる）。"""

import json
import os
from html.parser import HTMLParser
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
ALLOWED_TAGS = {"li", "strong", "p", "a"}


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.text = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


def parse(fragment):
    c = Collector()
    c.feed(fragment)
    c.close()
    return c.tags, "".join(c.text)


def assert_safe(fragment, label):
    tags, _ = parse(fragment)
    for tag, attrs in tags:
        assert tag != "script", f"{label}：<script> がタグとして入っています。エスケープしよう"
        for name, value in attrs.items():
            assert not name.startswith("on"), f"{label}：{name} 属性ができています（属性の値の \" もエスケープしよう）"
            if name == "href":
                assert not (value or "").strip().lower().startswith(("javascript:", "data:", "vbscript:")), \
                    f"{label}：href が {value} になっています。safe_url を通そう"


def reviews():
    return json.loads((TARGET / "reviews.json").read_text(encoding="utf-8"))


def test_1_文字のエスケープ():
    m = load("board")
    assert m.esc("<b>&\"'") == "&lt;b&gt;&amp;&quot;&#x27;", "& < > \" ' の5つをエスケープしよう（html.escape の quote=True）"
    assert m.esc(5) == "5", "数を渡されても、文字にしてから扱おう"


def test_2_リンクは_httpとhttpsだけ():
    m = load("board")
    assert m.safe_url("https://example.com/a?x=1&y=2") == "https://example.com/a?x=1&amp;y=2", "http・https はエスケープして返そう"
    assert m.safe_url("http://example.com") == "http://example.com"
    for bad in ("javascript:alert(1)", "JavaScript:alert(1)", "  javascript:alert(1)", "data:text/html,<script>", "vbscript:x", "/menu"):
        assert m.safe_url(bad) == "#", f"safe_url(\"{bad}\") は \"#\" にしよう（http・https だけを許す）"


def test_3_評価の星():
    m = load("board")
    assert m.stars(3) == "★★★" and m.stars("5") == "★★★★★"
    for bad in (0, 6, "abc"):
        try:
            m.stars(bad)
        except ValueError:
            continue
        raise AssertionError(f"stars({bad!r}) は ValueError にしよう")


def test_4_攻撃の文字が動かない():
    m = load("board")
    for review in reviews():
        fragment = m.render_review(review)
        assert_safe(fragment, f"「{review['name'][:10]}」の口コミ")
        tags, text = parse(fragment)
        assert {t for t, _ in tags} <= ALLOWED_TAGS, f"使ってよいタグは li・strong・p・a だけです（{sorted({t for t, _ in tags})}）"
        assert review["comment"] in text, "口コミの文は、消さずに、そのままの文字として表示しよう"


def test_5_ページ全体とCSP():
    m = load("board")
    page = m.render_board(reviews())
    assert_safe(page, "ページ全体")
    tags, text = parse(page)
    metas = [a for t, a in tags if t == "meta" and (a.get("http-equiv") or "").lower() == "content-security-policy"]
    assert metas, "Content-Security-Policy の meta を入れよう"
    csp = metas[0].get("content") or ""
    assert "script-src" in csp and "unsafe-inline" not in csp, "CSP に script-src を書き、unsafe-inline は使わないようにしよう"
    assert "ラテの泡が <ふわふわ> でした & 店員さんが親切。" in text, "ふつうの口コミの < > & も、そのまま読めるように表示しよう"
