FROM python:3.14-slim
WORKDIR /app
COPY pricing.py .
CMD ["python", "-c", "from pricing import total; print(total([450, 480], '店内'))"]
