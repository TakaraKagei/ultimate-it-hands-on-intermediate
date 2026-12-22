"""I01-GIT-004-R1 のチェック内容。"""

import os
from datetime import date
from pathlib import Path

from helpers import load, run_learner_tests

TARGET = Path(os.environ["UITHO_TARGET"])
PR = TARGET / "pr"
COUPON = {"percent": 10, "expires": date(2027, 2, 28)}


def test_1_レビューのコメントを書いた():
    path = TARGET / "review.md"
    assert path.exists(), "05-git/04-pr-review/review.md に、レビューのコメントを書こう"
    assert len(path.read_text(encoding="utf-8").strip()) >= 100, "review.md に、何を・なぜ・どう直してほしいかを書こう"


def test_2_有効期限の当日も使える():
    m = load("discount", PR)
    assert m.apply(1000, COUPON, date(2027, 2, 28)) == 900, "有効期限の当日（2月28日）は、割引されるはずです（要件：当日まで使える）"
    assert m.apply(1000, COUPON, date(2027, 3, 1)) == 1000, "有効期限の翌日は、割引されないはずです"


def test_3_キーをコードに書かない():
    text = (PR / "discount.py").read_text(encoding="utf-8")
    assert "dummy-live-key" not in text, "discount.py に、サービスのキーが直接書かれたままです"
    os.environ["COUPON_API_KEY"] = "key-from-env"
    try:
        headers = load("discount", PR).api_headers()
    finally:
        del os.environ["COUPON_API_KEY"]
    assert headers == {"Authorization": "Bearer key-from-env"}, "api_headers は、環境変数 COUPON_API_KEY の値を使うはずです"


def test_4_テストが境目のバグを見つけられる():
    correct = (Path(__file__).resolve().parent / "discount_correct.py").read_text(encoding="utf-8")
    ok = run_learner_tests(PR / "test_discount.py", "discount", correct)
    assert ok.returncode == 0, "正しい discount.py で、test_discount.py が不合格になります：\n" + ok.stdout[-500:]
    broken = correct.replace('today <= coupon["expires"]', 'today < coupon["expires"]')
    assert run_learner_tests(PR / "test_discount.py", "discount", broken).returncode != 0, \
        "有効期限の当日に使えない discount.py でも、テストが合格してしまいます。当日のテストを足そう"
