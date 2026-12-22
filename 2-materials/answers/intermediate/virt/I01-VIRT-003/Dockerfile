# 予約APIのイメージ（小さく、安全に）

# ---- 1段目：ライブラリを入れる ----
FROM python:3.14-slim AS build
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- 2段目：動かすのに必要なものだけを持ってくる ----
FROM python:3.14-slim
RUN useradd --create-home --uid 10001 app
COPY --from=build /venv /venv
WORKDIR /app
COPY app.py .
USER app
ENV PATH=/venv/bin:$PATH
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
