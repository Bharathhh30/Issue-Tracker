FROM python:3.12-slim

WORKDIR /app

# Install system deps required by asyncpg (libpq) and bcrypt (gcc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY entrypoint.sh ./entrypoint.sh
RUN chmod +x ./entrypoint.sh

COPY . .

EXPOSE 8001

ENTRYPOINT ["./entrypoint.sh"]
