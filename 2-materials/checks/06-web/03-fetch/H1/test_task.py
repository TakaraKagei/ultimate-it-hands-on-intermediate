"""I01-WEB-003-H1 のチェック内容。

画面の見た目は、ブラウザで自分の目で確かめよう。ここでは、
- view.js の関数を Node.js で実際に動かして、結果を確かめる
- app.js が、決まった方法（fetch・textContent）でAPIと画面を扱っているかを確かめる
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
STATIC = TARGET / "static"

SCRIPT = """
const m = await import(process.argv[1]);
const out = {
  text: m.reservationText({name: "佐藤", day: "2027-01-05", start: "18:30:00", party: 4}),
  payload: m.toPayload({name: " 鈴木 ", day: "2027-01-15", start: "12:00", party: "2"}),
  e422: m.errorText(422, {detail: [{loc: ["body", "party"]}, {loc: ["body", "name"]}]}),
  e409: m.errorText(409, {detail: "同じ予約がすでにあります"}),
  e500: m.errorText(500, {}),
};
console.log(JSON.stringify(out));
"""


def run_view():
    node = shutil.which("node")
    assert node, "Node.js が見つかりません。00章「中級の道具をそろえよう」の手順で入れよう"
    r = subprocess.run([node, "--input-type=module", "-e", SCRIPT, (STATIC / "view.js").as_uri()],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, "view.js を読み込めません：\n" + r.stderr[-600:]
    return json.loads(r.stdout)


def test_1_画面とファイルが配られる():
    c = TestClient(load("api_server").app)
    page = c.get("/")
    assert page.status_code == 200 and 'id="reserve-form"' in page.text and 'id="reservation-list"' in page.text, \
        "index.html に、id が reserve-form のフォームと、reservation-list の一覧を置こう"
    assert 'type="module"' in page.text, "app.js は <script type=\"module\" src=\"/static/app.js\"> で読み込もう"
    assert c.get("/static/app.js").status_code == 200, "static/app.js が配られていません"


def test_2_予約を表示用の文にする():
    out = run_view()
    assert out["text"] == "佐藤さん 1月5日 18:30 4名", f"reservationText の結果は「佐藤さん 1月5日 18:30 4名」のはずですが、「{out['text']}」でした"


def test_3_送るデータを作る():
    out = run_view()
    assert out["payload"] == {"name": "鈴木", "day": "2027-01-15", "start": "12:00", "party": 2}, \
        f"toPayload の結果が正しくありません：{out['payload']}。名前の前後の空白を取り、人数は数にしよう"


def test_4_エラーの文を作る():
    out = run_view()
    assert out["e422"] == "入力を確かめてください（party、name）", f"422 のときの文が正しくありません：「{out['e422']}」"
    assert out["e409"] == "同じ予約がすでにあります", "409 のときは、APIの detail をそのまま見せるはずです"
    assert out["e500"] == "予約できませんでした。時間をおいて、もう一度お試しください", "そのほかのエラーの文が正しくありません"


def test_5_APIを呼んで安全に表示する():
    code = (STATIC / "app.js").read_text(encoding="utf-8")
    assert re.search(r"fetch\(\s*[\"']/api/reservations[\"']", code), "fetch(\"/api/reservations\") でAPIを呼ぼう"
    assert re.search(r"method:\s*[\"']POST[\"']", code), "予約を送るときは method: \"POST\" にしよう"
    assert "JSON.stringify" in code and "application/json" in code, "送るデータは JSON.stringify し、Content-Type を application/json にしよう"
    assert "preventDefault" in code, "event.preventDefault() で、フォームを送ったときのページの再読み込みを止めよう"
    assert "innerHTML" not in code, "innerHTML は使わずに textContent で表示しよう（名前にタグが入っていると危ないため）"
    assert "textContent" in code, "画面に文字を出すときは textContent を使おう"
