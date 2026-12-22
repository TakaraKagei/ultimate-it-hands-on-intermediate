"""API（main.py）に、画面（static/）を足して配る。

    uvicorn web:app --reload

ブラウザで http://localhost:8000/ を開くと、static/index.html が表示される。
"""

from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from main import app

STATIC = Path(__file__).parent / "static"

app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")
