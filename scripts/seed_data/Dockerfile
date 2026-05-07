FROM python:3.12-slim

WORKDIR /app

# Install both services' dependencies
COPY auth-service/requirements.txt /tmp/auth-requirements.txt
COPY project-service/requirements.txt /tmp/project-requirements.txt
RUN pip install --no-cache-dir \
    -r /tmp/auth-requirements.txt \
    -r /tmp/project-requirements.txt \
    python-dotenv

# Copy service source (needed for model/config imports)
COPY auth-service/app /app/auth-service/app
COPY project-service/app /app/project-service/app

# Copy seed scripts
COPY scripts/seed_data /app/scripts/seed_data

# AUTH_DATABASE_URL and PROJECT_DATABASE_URL must be set via docker-compose environment
CMD ["python", "scripts/seed_data/seed_all.py"]
