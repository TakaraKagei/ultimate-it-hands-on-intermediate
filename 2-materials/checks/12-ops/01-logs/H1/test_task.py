"""I01-OPS-001-H1 のチェック内容。"""

import io
import json
import uuid

from helpers import load


def logger_and_stream(m):
    stream = io.StringIO()
    return m.get_logger(f"check-{uuid.uuid4().hex}", stream=stream), stream


def lines(stream):
    out = []
    for line in stream.getvalue().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            raise AssertionError(f"1行が1つの JSON になっていません：{line[:80]}") from None
    return out


def test_1_1行に1つのJSON():
    m = load("jsonlog")
    log, stream = logger_and_stream(m)
    log.info("注文を受け付けました", extra={"order_id": "A-1001", "total": 450})
    (rec,) = lines(stream)
    assert rec["level"] == "INFO" and rec["message"] == "注文を受け付けました", "level と message を入れよう"
    assert rec["order_id"] == "A-1001" and rec["total"] == 450, "extra で渡した項目を、そのまま入れよう（数は数のまま）"
    assert "time" in rec and "logger" in rec, "time と logger も入れよう"
    assert "\\u" not in stream.getvalue(), "日本語がそのまま読めるように ensure_ascii=False にしよう"
    log2 = m.get_logger(log.name, stream=stream)
    log2.info("2回目")
    assert len(lines(stream)) == 2, "同じ名前で get_logger を2回呼んでも、1行ずつ書かれるようにしよう（ハンドラーを増やさない）"


def test_2_同じリクエストの項目を足す():
    m = load("jsonlog")
    log, stream = logger_and_stream(m)
    with m.bind(request_id="r1", user="tanaka"):
        log.info("始め")
        with m.bind(order_id="A-1"):
            log.info("中")
        log.info("終わり")
    log.info("外")
    a, b, c, d = lines(stream)
    assert a["request_id"] == "r1" and a["user"] == "tanaka", "bind の中のログに、項目を足そう"
    assert b["order_id"] == "A-1" and b["request_id"] == "r1", "bind を重ねたら、両方の項目を足そう"
    assert "order_id" not in c, "内側の with を出たら、内側の項目は消そう"
    assert "request_id" not in d, "with を出たら、項目を元に戻そう"


def test_3_秘密を伏せて例外を残す():
    m = load("jsonlog")
    log, stream = logger_and_stream(m)
    log.info("ログイン", extra={"user": "tanaka", "password": "latte-2027", "token": "abc"})
    try:
        {}["missing"]
    except KeyError:
        log.exception("予期しないエラー", extra={"order_id": "A-9"})
    a, b = lines(stream)
    assert a["password"] == "****" and a["token"] == "****" and a["user"] == "tanaka", "password・token などは **** にしよう"
    assert "latte-2027" not in stream.getvalue()
    assert b["level"] == "ERROR" and b["error_type"] == "KeyError", "例外のときは error_type に例外の名前を入れよう"
    assert "Traceback" in b["traceback"], "traceback も1つの項目に入れよう（1行の JSON のまま）"


LOG = "\n".join([
    '{"level": "INFO", "message": "始め", "request_id": "r1", "order_id": "A-1"}',
    '{"level": "INFO", "message": "決済", "request_id": "r1"}',
    '{"level": "INFO", "message": "始め", "request_id": "r2", "order_id": "A-2"}',
    "2027-02-14 11:58:02 ERROR 決済に失敗しました",
    "",
    '{"level": "ERROR", "message": "失敗", "request_id": "r2", "order_id": "A-2", "status": 500}',
    '{"level": "WARNING", "message": "遅い", "request_id": "r3"}',
])


def test_4_ログを読んで探す():
    m = load("search_logs")
    recs = m.read_logs(LOG)
    assert len(recs) == 6, "空の行は飛ばし、ほかは1行1件にしよう"
    assert recs[3] == {"level": "UNPARSED", "raw": "2027-02-14 11:58:02 ERROR 決済に失敗しました"}, \
        "JSON でない行は {\"level\": \"UNPARSED\", \"raw\": 行} にしよう"
    assert [r["message"] for r in m.where(recs, level="ERROR")] == ["失敗"]
    assert len(m.where(recs, level="ERROR", status="500")) == 1, "値は文字にして比べよう（500 と \"500\"）"
    assert m.where(recs, level="INFO", request_id="r9") == []


def test_5_集計とリクエストの追跡():
    m = load("search_logs")
    recs = m.read_logs(LOG)
    assert m.count_by(recs, "level") == {"INFO": 3, "ERROR": 1, "UNPARSED": 1, "WARNING": 1}
    assert list(m.count_by(recs, "level"))[0] == "INFO", "多い順に並べよう"
    assert m.count_by(recs, "status") == {500: 1}, "key がないものは数えない"
    got = m.trace(recs, "A-2")
    assert [r["message"] for r in got] == ["始め", "失敗"], "order_id から request_id を探し、そのリクエストのログを全部、順に返そう"
    assert [r["message"] for r in m.trace(recs, "A-1")] == ["始め", "決済"], "order_id のない行も、同じ request_id なら入れよう"
