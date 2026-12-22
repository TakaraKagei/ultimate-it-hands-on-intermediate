"""I01-DEVOPS-002-H1 のチェック内容。"""

import os
import shutil
import tempfile
from pathlib import Path

from helpers import load

TARGET = Path(os.environ["UITHO_TARGET"])
PROD = {"APP_ENV": "prod", "DATABASE_URL": "postgresql://app:s3cretpass@db/cafe", "PAYMENT_API_KEY": "kpay_live_abcdefghijklmnopqrstu"}


def raises_config_error(m, env):
    try:
        m.load_settings(env)
    except m.ConfigError as e:
        return str(e)
    return None


def test_1_開発環境の決まり():
    m = load("settings")
    s = m.load_settings({})
    assert s.app_env == "dev", "APP_ENV がなければ dev にしよう"
    assert s.database_url == "sqlite:///dev.db", "dev で DATABASE_URL がなければ sqlite:///dev.db にしよう"
    assert s.payment_api_key == "", "dev で PAYMENT_API_KEY がなければ空の文字列にしよう"
    assert s.debug is False, "DEBUG がなければ False にしよう"
    assert m.load_settings({"DEBUG": "true"}).debug is True, "dev では DEBUG=true にできる"


def test_2_本番では足りないものを全部知らせる():
    m = load("settings")
    s = m.load_settings(PROD)
    assert (s.app_env, s.database_url, s.payment_api_key) == ("prod", PROD["DATABASE_URL"], PROD["PAYMENT_API_KEY"])
    msg = raises_config_error(m, {"APP_ENV": "stg"})
    assert msg is not None, "stg で DATABASE_URL と PAYMENT_API_KEY がなければ ConfigError にしよう"
    assert "DATABASE_URL" in msg and "PAYMENT_API_KEY" in msg, "足りないものを、1つずつではなく全部、エラーの文に入れよう"
    msg = raises_config_error(m, {**PROD, "PAYMENT_API_KEY": ""})
    assert msg is not None and "PAYMENT_API_KEY" in msg, "空の値も「足りない」と扱おう"


def test_3_本番でデバッグと間違った環境名を止める():
    m = load("settings")
    assert raises_config_error(m, {**PROD, "DEBUG": "true"}) is not None, "prod で DEBUG=true なら ConfigError にしよう"
    assert raises_config_error(m, {**PROD, "DEBUG": "True"}) is not None, "DEBUG は、大文字・小文字を区別せずに true を判定しよう"
    assert raises_config_error(m, {"APP_ENV": "production"}) is not None, "APP_ENV が dev・stg・prod 以外なら ConfigError にしよう"


def test_4_ログに秘密を出さない():
    m = load("settings")
    s = m.load_settings(PROD)
    safe = s.safe_dict()
    assert safe["app_env"] == "prod" and safe["debug"] is False, "秘密でない項目は、そのまま残そう"
    assert safe["payment_api_key"] == "kpay****", "秘密は、先頭4文字のあとを **** にしよう"
    assert safe["database_url"] == "post****"
    for text in (repr(s), str(s), f"{s}"):
        assert "s3cretpass" not in text and "abcdefghijklmnopqrstu" not in text, \
            "print や f文字列で表示したときに、秘密が出ています。__repr__ を定義しよう"


def test_5_書かれてしまった秘密を見つける():
    m = load("find_secrets")
    folder = Path(tempfile.mkdtemp())
    try:
        files = {
            "app.py": 'KEY = "kpay_test_1234567890abcdefghij"\n',
            "conf/compose.yaml": "services:\n  db:\n    environment:\n      POSTGRES_PASSWORD: tanuki-2027\n",
            "docs/README.md": "接続先：\n\n    mysql://root:pa55word@localhost/cafe\n",
            "ok.py": 'import os\nAPI_KEY = os.environ["API_KEY"]\npassword = "change-me"\nurl = "postgresql://localhost/cafe"\n',
            "ok.yaml": "env:\n  TOKEN: ${{ secrets.TOKEN }}\n",
            ".git/config": 'token = "kpay_live_1234567890abcdefghij"\n',
        }
        for rel, text in files.items():
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_text(text, encoding="utf-8")
        (folder / "logo.png").write_bytes(bytes(range(256)))
        got = m.scan_dir(folder)
        paths = [r[0] for r in got]
        assert ("app.py", 1) in [(r[0], r[1]) for r in got], "決済の鍵（kpay_test_…）を見つけよう"
        assert ("conf/compose.yaml", 4) in [(r[0], r[1]) for r in got], "POSTGRES_PASSWORD: の値を見つけよう（パスは / 区切り）"
        assert ("docs/README.md", 3) in [(r[0], r[1]) for r in got], "URLの中のパスワード（://ユーザー:パスワード@）を見つけよう"
        assert "ok.py" not in paths and "ok.yaml" not in paths, \
            "環境変数の参照（os.environ、${{ … }}）や見本の値（change-me）、パスワードのないURLは、秘密として数えないようにしよう"
        assert not any(p.startswith(".git") for p in paths), ".git フォルダの中は調べないようにしよう"
        assert paths == sorted(paths), "結果は、パスの順に並べよう"
    finally:
        shutil.rmtree(folder)
