"""I01-OPS-003-H1 のチェック内容。"""

import json
import os
import re
import tempfile
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
HEADINGS = ["概要", "影響", "タイムライン", "原因", "うまくいったこと", "うまくいかなかったこと", "再発防止策"]
KINDS = {"防ぐ", "早く気づく", "早く直す"}


def events_file(events):
    path = Path(tempfile.mkdtemp()) / "e.json"
    path.write_text(json.dumps(events, ensure_ascii=False), encoding="utf-8")
    return path


EVENTS = [
    {"time": "2027-03-01T09:20", "kind": "resolve", "text": "戻った"},
    {"time": "2027-03-01T08:50", "kind": "start", "text": "始まり"},
    {"time": "2027-03-01T09:05", "kind": "ack", "text": "見ます"},
    {"time": "2027-03-01T08:58", "kind": "detect", "text": "鳴った"},
]


def test_1_できごとを時刻の順に読む():
    m = load("timeline")
    got = m.load_events(events_file(EVENTS))
    assert [e["kind"] for e in got] == ["start", "detect", "ack", "resolve"], "時刻の順に並べかえて返そう"


def test_2_かかった時間():
    m = load("timeline")
    got = m.durations(m.load_events(events_file(EVENTS)))
    assert got == {"detect_min": 8, "ack_min": 7, "resolve_min": 30}, "発生→検知・検知→対応開始・発生→復旧 の分数を返そう"
    try:
        m.durations([e for e in EVENTS if e["kind"] != "detect"])
    except ValueError:
        pass
    else:
        raise AssertionError("detect がなければ ValueError にしよう")


def test_3_タイムラインの表():
    m = load("timeline")
    table = m.to_markdown(m.load_events(events_file(EVENTS))).splitlines()
    assert table[0] == "| 時刻 | 種類 | できごと |" and table[1] == "|---|---|---|", "見出しの2行を、設計のとおりにしよう"
    assert table[2] == "| 08:50 | 発生 | 始まり |", "時刻は HH:MM、種類は日本語（start → 発生）にしよう"
    assert table[-1] == "| 09:20 | 復旧 | 戻った |"


def sections(text):
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def doc():
    path = TARGET / "postmortem.md"
    assert path.exists(), "postmortem.md がありません"
    text = path.read_text(encoding="utf-8")
    assert "（" not in text.split("\n", 1)[0], "1行目の題に、何が起きたかを書こう（テンプレートの（ ）を残さない）"
    return text


def test_4_振り返りの形():
    text = doc()
    s = sections(text)
    found = [h for h in s if h in HEADINGS]
    assert found == HEADINGS, f"見出しを、この順にそろえよう：{'・'.join(HEADINGS)}"
    for h in HEADINGS:
        assert len(s[h].strip()) >= 20, f"「{h}」を書こう"
    assert "| 12:34 | 検知 |" in s["タイムライン"], "timeline.py の表を、タイムラインに貼ろう"
    assert "4分" in s["タイムライン"] and "12分" in s["タイムライン"], "発生から検知・復旧までの時間も書こう"
    for word in ("山田", "北村", "佐倉", "のせい", "不注意"):
        assert word not in s["原因"], f"「原因」に「{word}」があります。人ではなく、仕組みに注目して書こう"


def test_5_再発防止策():
    s = sections(doc())
    rows = [line for line in s["再発防止策"].splitlines() if line.startswith("|") and "---" not in line][1:]
    assert len(rows) >= 3, "再発防止策を、3つ以上書こう"
    kinds = set()
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert len(cells) == 4 and all(cells), f"対策・種類・担当・期限を、全部うめよう：{row}"
        assert cells[1] in KINDS, f"種類は「防ぐ・早く気づく・早く直す」のどれかにしよう：{cells[1]}"
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[3]), f"期限は 2027-02-20 の形で書こう：{cells[3]}"
        kinds.add(cells[1])
    assert len(kinds) >= 2, "「防ぐ」だけでなく、「早く気づく」「早く直す」の対策も考えよう"
