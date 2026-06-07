# Container for the Unified Retail Agent web demo.
# Runs anywhere a container runs: AWS App Runner, ECS Fargate, EB, local Docker.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

EXPOSE 8000

# App Runner / ECS inject $PORT; default to 8000 locally.
CMD ["sh", "-c", "uvicorn src.web.server:app --host 0.0.0.0 --port ${PORT:-8000}"]
