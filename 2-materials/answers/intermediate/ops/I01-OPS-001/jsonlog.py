"""1行に1つの JSON で、ログを書く（構造化ログ）。

使い方:
    from jsonlog import bind, get_logger
    log = get_logger("orders")
    with bind(request_id="abc123"):
        log.info("注文を受け付けました", extra={"order_id": "A-1001"})
"""

import contextvars
import json
import logging
import sys
from contextlib import contextmanager
from datetime import datetime, timezone

_context: contextvars.ContextVar[dict] = contextvars.ContextVar("log_context", default={})

# logging.LogRecord がもともと持っている属性（extra で足したものと見分けるため）
_STANDARD = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime", "taskName"}
SECRET_KEYS = {"password", "token", "card_number", "authorization"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        data.update(_context.get())
        for key, value in vars(record).items():
            if key not in _STANDARD and not key.startswith("_"):
                data[key] = value
        for key in data.keys() & SECRET_KEYS:
            data[key] = "****"
        if record.exc_info:
            data["error_type"] = record.exc_info[0].__name__
            data["traceback"] = self.formatException(record.exc_info)
        return json.dumps(data, ensure_ascii=False, default=str)


def get_logger(name: str, stream=None) -> logging.Logger:
    """JSON で書くロガーを返す。同じ名前で何度呼んでも、ハンドラーは1つだけ。"""
    logger = logging.getLogger(name)
    if not any(getattr(h, "_jsonlog", False) for h in logger.handlers):
        handler = logging.StreamHandler(stream or sys.stdout)
        handler.setFormatter(JsonFormatter())
        handler._jsonlog = True
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


@contextmanager
def bind(**fields):
    """この with の中で書くログすべてに、fields を足す。"""
    token = _context.set({**_context.get(), **fields})
    try:
        yield
    finally:
        _context.reset(token)
