#!/bin/sh
set -eu

log() {
  echo "[entrypoint] $*"
}

if [ -z "${DATABASE_URL:-}" ]; then
  log "ERROR: DATABASE_URL is not set"
  exit 1
fi

log "Database is expected to exist; skipping create-db bootstrap"

attempt=1
max_attempts=5
delay=5

while [ "$attempt" -le "$max_attempts" ]; do
  log "Running Alembic migrations (attempt ${attempt}/${max_attempts})"
  if alembic upgrade head; then
    log "Alembic migrations completed"
    break
  fi

  if [ "$attempt" -eq "$max_attempts" ]; then
    log "ERROR: Alembic migrations failed after ${max_attempts} attempts"
    exit 1
  fi

  log "Migration attempt failed, retrying in ${delay}s"
  sleep "$delay"
  attempt=$((attempt + 1))
done

port="${SERVICE_PORT:-8001}"
log "Starting auth-service with uvicorn on 0.0.0.0:${port}"
exec uvicorn app.main:app --host 0.0.0.0 --port "$port" --log-level warning --no-access-log