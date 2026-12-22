# こもれび珈琲 席の予約（API と画面）

# ---- 1段目：ライブラリを入れる ----
FROM python:3.14-slim AS build
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- 2段目：動かすのに必要なものだけ ----
FROM python:3.14-slim
RUN useradd --create-home --uid 10001 app \
    && mkdir /data && chown app /data
COPY --from=build /venv /venv
WORKDIR /app
COPY main.py web.py ./
COPY db/ db/
COPY static/ static/
USER app
ENV PATH=/venv/bin:$PATH \
    CAFE_DB=/data/cafe.db
EXPOSE 8000
CMD ["uvicorn", "web:app", "--host", "0.0.0.0", "--port", "8000"]
