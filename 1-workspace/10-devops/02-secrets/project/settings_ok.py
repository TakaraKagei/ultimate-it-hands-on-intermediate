"""秘密を環境変数から読む、よい例。"""

import os

PAYMENT_API_KEY = os.environ.get("PAYMENT_API_KEY", "")
DATABASE_URL = os.environ["DATABASE_URL"]
PASSWORD_HINT = "change-me"
