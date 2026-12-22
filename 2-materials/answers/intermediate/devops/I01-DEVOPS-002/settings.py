"""予約APIの設定を、環境変数から読む。環境（dev・stg・prod）ごとの決まりを確かめる。"""

from dataclasses import dataclass

ENVIRONMENTS = ("dev", "stg", "prod")
SECRET_FIELDS = ("database_url", "payment_api_key")


class ConfigError(Exception):
    """設定が足りない、または正しくないときの例外。"""


@dataclass(frozen=True)
class Settings:
    app_env: str
    debug: bool
    database_url: str
    payment_api_key: str

    def safe_dict(self) -> dict:
        """ログに出してよい形の辞書を返す。秘密は先頭4文字だけを残して伏せる。"""
        result = {}
        for name, value in self.__dict__.items():
            if name in SECRET_FIELDS and value:
                result[name] = value[:4] + "****"
            else:
                result[name] = value
        return result

    def __repr__(self) -> str:
        return f"Settings({self.safe_dict()})"


def load_settings(env: dict) -> Settings:
    """環境変数（の辞書）から設定を作る。

    - APP_ENV は dev・stg・prod のどれか（なければ dev）
    - dev だけは、DATABASE_URL がなければ sqlite:///dev.db、PAYMENT_API_KEY がなければ空でよい
    - stg・prod では、DATABASE_URL と PAYMENT_API_KEY が必須。足りないものを全部、ConfigError の文に入れる
    - DEBUG=true は dev だけ。stg・prod で true なら ConfigError
    """
    app_env = env.get("APP_ENV", "dev")
    if app_env not in ENVIRONMENTS:
        raise ConfigError(f"APP_ENV は {', '.join(ENVIRONMENTS)} のどれかにしてください（今は {app_env}）")
    debug = env.get("DEBUG", "false").lower() == "true"
    if debug and app_env != "dev":
        raise ConfigError(f"{app_env} では DEBUG=true にできません")
    if app_env == "dev":
        database_url = env.get("DATABASE_URL", "sqlite:///dev.db")
        payment_api_key = env.get("PAYMENT_API_KEY", "")
    else:
        missing = [name for name in ("DATABASE_URL", "PAYMENT_API_KEY") if not env.get(name)]
        if missing:
            raise ConfigError(f"{app_env} では次の環境変数が必要です：{', '.join(missing)}")
        database_url = env["DATABASE_URL"]
        payment_api_key = env["PAYMENT_API_KEY"]
    return Settings(app_env, debug, database_url, payment_api_key)
