"""I01-CAP-003-H1 のチェック内容。

- view.js の関数を Node.js で実際に動かして、結果を確かめる
- app.js が、決まった方法（fetch・Authorization・textContent）で API と画面を扱っているかを確かめる
- 学習者のテスト（tests/test_api.py）を、正しい API と、わざと壊した API で実行する
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from helpers import TARGET, load

HERE = Path(__file__).parent
STATIC = TARGET / "static"
CORRECT = (HERE / "main_correct.py").read_text(encoding="utf-8")

SCRIPT = """
const m = await import(process.argv[1]);
const slots = m.slotOptions();
console.log(JSON.stringify({
  slots,
  text: m.reservationText({id: 3, date: "2027-01-05", time: "12:00", people: 4}),
  headers: m.authHeaders("abc"),
  e401: m.errorText(401, {detail: "ログインしてください"}),
  e409: m.errorText(409, {detail: "満席です（残り 2 席）"}),
  e422: m.errorText(422, {detail: [{loc: ["body", "people"]}]}),
  e500: m.errorText(500, {}),
}));
"""

MUTANTS = {
    "ほかの人の予約も一覧に出る": ('WHERE user_id = ? ORDER BY', 'WHERE ? > 0 ORDER BY'),
    "ほかの人の予約も取り消せる": ('WHERE id = ? AND user_id = ?"', 'WHERE id = ? AND ? > 0"'),
    "ちょうど20席でも満席にする": ("if taken + body.people > SEATS_PER_SLOT:", "if taken + body.people >= SEATS_PER_SLOT:"),
    "9人でも予約できる": ("people: int = Field(ge=1, le=8)", "people: int = Field(ge=1, le=9)"),
    "8人を断る": ("people: int = Field(ge=1, le=8)", "people: int = Field(ge=1, le=7)"),
    "登録済みでも登録できる": ('raise HTTPException(status.HTTP_409_CONFLICT, "このメールアドレスは登録済みです") from None',
                       'return {"id": 0, "email": body.email}'),
}


def run_view():
    node = shutil.which("node")
    assert node, "Node.js が見つかりません。00章「中級の道具をそろえよう」の手順で入れよう"
    r = subprocess.run([node, "--no-warnings", "--input-type=module", "-e", SCRIPT, (STATIC / "view.js").as_uri()],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, "view.js を読み込めません：\n" + r.stderr[-600:]
    return json.loads(r.stdout)


def run_learner_tests(main_source):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "db").mkdir()
        (root / "tests").mkdir()
        shutil.copy(HERE / "schema_correct.sql", root / "db" / "schema.sql")
        shutil.copy(TARGET / "tests" / "test_api.py", root / "tests" / "test_api.py")
        (root / "main.py").write_text(main_source, encoding="utf-8")
        return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_api.py"],
                              capture_output=True, text=True, timeout=300, cwd=root,
                              env={**os.environ, "CAFE_DB": str(root / "fallback.db")})


def test_1_画面が配られる():
    os.environ["CAFE_DB"] = str(Path(tempfile.mkdtemp()) / "cafe.db")
    c = TestClient(load("web").app)
    page = c.get("/")
    assert page.status_code == 200, "web.py で、/ に static/index.html が配られていません"
    for id_, what in (("login-form", "ログインのフォーム"), ("reserve-form", "予約のフォーム"),
                      ("reservation-list", "予約の一覧"), ("message", "知らせを出す場所")):
        assert f'id="{id_}"' in page.text, f'index.html に、id が {id_} の{what}を置こう'
    assert re.search(r'<script[^>]*type="module"[^>]*src="/static/app\.js"', page.text), \
        'app.js は <script type="module" src="/static/app.js"> で読み込もう'
    assert c.get("/static/app.js").status_code == 200 and c.get("/static/view.js").status_code == 200, "static/app.js と view.js が配られていません"


def test_2_時刻の選択肢と表示用の文を作る():
    out = run_view()
    assert out["slots"][:2] == ["10:00", "10:30"] and out["slots"][-1] == "19:30" and len(out["slots"]) == 20, \
        f"slotOptions は、10:00 から 19:30 までの30分きざみ（20個）を返そう：{out['slots'][:3]}…"
    assert out["text"] == "1月5日 12:00 4名", f"reservationText の結果は「1月5日 12:00 4名」のはずですが、「{out['text']}」でした"


def test_3_トークンとエラーを扱う():
    out = run_view()
    assert out["headers"].get("Authorization") == "Bearer abc", "authHeaders は、Authorization: Bearer トークン を返そう"
    assert out["headers"].get("Content-Type") == "application/json", "authHeaders に、Content-Type: application/json も入れよう"
    assert out["e401"] == "ログインしてください", "401 は「ログインしてください」にしよう"
    assert out["e409"] == "満席です（残り 2 席）", "409 は、API が返した detail の文をそのまま出そう"
    assert out["e422"] == "入力を確かめてください", "422 は「入力を確かめてください」にしよう（detail は人が読む文ではない）"
    assert out["e500"] and out["e500"] not in (out["e401"], out["e422"]), "そのほかのエラーにも、分かる文を返そう"


def test_4_画面でAPIを使う():
    path = STATIC / "app.js"
    assert path.exists(), "17-cap/app/static/app.js を作ろう"
    js = path.read_text(encoding="utf-8")
    assert re.search(r"import\s*\{[^}]*\}\s*from\s*[\"']\./view\.js[\"']", js), "app.js で、view.js の関数を import しよう"
    for api in ("/login", "/signup", "/reservations"):
        assert api in js, f"app.js から {api} を呼ぼう"
    assert "fetch(" in js and "authHeaders(" in js, "fetch に、authHeaders で作った見出しを付けて呼ぼう"
    assert re.search(r"[\"']DELETE[\"']", js), "取り消しは、method: \"DELETE\" で呼ぼう"
    assert "sessionStorage" in js, "トークンは sessionStorage に置こう（タブを閉じると消える）"
    assert "textContent" in js, "画面に文を出すときは textContent を使おう"
    assert "innerHTML" not in js, "innerHTML は使わない。API から来た文に HTML が入っていると、XSS になる（11章）"


def test_5_テストで決まりのまちがいを見つける():
    assert (TARGET / "tests" / "test_api.py").exists(), "17-cap/app/tests/test_api.py を作ろう"
    r = run_learner_tests(CORRECT)
    assert r.returncode == 0, "正しい API で、テストが失敗しています：\n" + (r.stdout + r.stderr)[-800:]
    passed = re.search(r"(\d+) passed", r.stdout)
    assert passed and int(passed.group(1)) >= 6, "テストを6つ以上書こう（受け入れ条件の行ごとに）"
    missed = []
    for name, (old, new) in MUTANTS.items():
        assert old in CORRECT, f"チェックの準備に失敗しました（{name}）"
        if run_learner_tests(CORRECT.replace(old, new)).returncode == 0:
            missed.append(name)
    assert not missed, "次のまちがいがある API でも、テストが通ってしまいます。見つけるテストを足そう：" + "、".join(missed)
