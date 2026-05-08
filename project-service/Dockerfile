FROM python:3.12-slim

WORKDIR /app

# Install system deps required by asyncpg (libpq) and gcc for native extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Non-root user — never run application code as root
RUN adduser --disabled-password --no-create-home appuser
USER appuser

# Non-secret defaults — override at runtime via ECS task definition env vars.
# DB_HOST / DB_USERNAME / DB_PASSWORD come from Secrets Manager via ECS.
# DATABASE_URL is assembled from those at startup (see app/config.py).
ENV REDIS_URL=redis://redis:6379/2 \
    PROJECT_SERVICE_PORT=8002

EXPOSE 8002

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
