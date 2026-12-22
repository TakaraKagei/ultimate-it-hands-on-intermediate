"""こもれび珈琲の注文API（Kubernetesで、何台も並べて動かすもの）。

どのコンテナ（Pod）が答えたかが分かるように、Pod の名前を返す。
データベースは使わない（どの Pod が答えても、同じ結果になる）。

環境変数:
    VERSION  アプリの版（例：1.0）。入れ替えたことを確かめるのに使う
"""

import os
import socket

from fastapi import FastAPI

VERSION = os.environ.get("VERSION", "1.0")

app = FastAPI(title="こもれび珈琲 注文API")


@app.get("/")
def index():
    return {"message": "こもれび珈琲 注文API", "pod": socket.gethostname(), "version": VERSION}


@app.get("/health")
def health():
    return {"status": "ok"}
