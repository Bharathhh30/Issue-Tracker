SHELL := /bin/bash

# ============================================================
#  Paths
# ============================================================
AUTH_DIR        := auth-service
PROJECT_DIR     := project-service
INFRA_FILE      := docker-compose.infra.yml
INFRA_POSTGRES  := infra/postgres

PRIVATE_KEY     := $(AUTH_DIR)/private.pem
PUBLIC_KEY      := $(AUTH_DIR)/public.pem
ENV_EXAMPLE     := $(AUTH_DIR)/.env.example
ENV_FILE        := $(AUTH_DIR)/.env

# ============================================================
#  Colours (work in Git Bash)
# ============================================================
GREEN  := \033[0;32m
YELLOW := \033[1;33m
CYAN   := \033[0;36m
RED    := \033[0;31m
RESET  := \033[0m

.PHONY: install gen-keys setup-env infra-up infra-down \
        migrate migrate-auth migrate-project \
        migrate-prod migrate-prod-auth migrate-prod-project \
        lint lint-fix test-auth test-project test seed clean help

# ============================================================
#  install — full setup in order
# ============================================================
install:
	@echo -e "$(CYAN)==> [1/7] Installing Node dependencies (root)...$(RESET)"
	npm install

	@echo -e "$(CYAN)==> [2/7] Installing Python tooling (ruff)...$(RESET)"
	pip install ruff --quiet

	@echo -e "$(CYAN)==> [3/7] Installing auth-service Python packages...$(RESET)"
	cd $(AUTH_DIR) && pip install -r requirements.txt --quiet

	@echo -e "$(CYAN)==> [4/7] Installing project-service Python packages...$(RESET)"
	cd $(PROJECT_DIR) && pip install -r requirements.txt --quiet

	@echo -e "$(CYAN)==> [5/7] Generating RSA key pair...$(RESET)"
	"$(MAKE)" gen-keys

	@echo -e "$(CYAN)==> [6/7] Setting up .env files for both services...$(RESET)"
	"$(MAKE)" setup-env

	@echo -e "$(CYAN)==> [7/7] Starting Docker infra + running migrations...$(RESET)"
	"$(MAKE)" infra-up
	"$(MAKE)" migrate

	@echo -e "$(GREEN)✔  install complete.$(RESET)"

# ============================================================
#  gen-keys — RSA 2048-bit key pair
# ============================================================
gen-keys:
	@echo -e "$(YELLOW)Generating RSA 2048-bit key pair...$(RESET)"
	python -c "\
from cryptography.hazmat.primitives.asymmetric import rsa; \
from cryptography.hazmat.primitives import serialization; \
k = rsa.generate_private_key(public_exponent=65537, key_size=2048); \
open('$(PRIVATE_KEY)', 'wb').write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())); \
open('$(PUBLIC_KEY)', 'wb').write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)); \
print('Keys written.')"
	@echo -e "$(GREEN)✔  Keys written to $(PRIVATE_KEY) and $(PUBLIC_KEY)$(RESET)"

# ============================================================
#  setup-env — copy .env.example and inject real RSA keys
# ============================================================
setup-env:
	@echo -e "$(YELLOW)Creating .env files for both services...$(RESET)"
	python scripts/setup_env.py
	@echo -e "$(GREEN)✔  .env files ready$(RESET)"

# ============================================================
#  infra-up — start Postgres + Redis, then init databases
# ============================================================
infra-up:
	@echo -e "$(YELLOW)Starting Docker infrastructure...$(RESET)"
	docker compose -f $(INFRA_FILE) up -d --wait

	@echo -e "$(YELLOW)Waiting for auth_db to be ready...$(RESET)"
	@echo -e "$(GREEN)✔  All containers healthy$(RESET)"
	@echo -e "$(YELLOW)Initialising auth database schema...$(RESET)"
	docker exec -i auth_db psql -U postgres -d auth_db < $(INFRA_POSTGRES)/init-auth-db.sql
	@echo -e "$(GREEN)✔  auth_db initialised$(RESET)"
	@echo -e "$(YELLOW)Initialising project database schema...$(RESET)"
	docker exec -i project_db psql -U postgres -d project_db < $(INFRA_POSTGRES)/init-project-db.sql
	@echo -e "$(GREEN)✔  project_db initialised$(RESET)"

# ============================================================
#  infra-down — stop containers
# ============================================================
infra-down:
	@echo -e "$(YELLOW)Stopping Docker infrastructure...$(RESET)"
	docker compose -f $(INFRA_FILE) down
	@echo -e "$(GREEN)✔  Infrastructure stopped$(RESET)"

# ============================================================
#  migrate
# ============================================================
migrate: migrate-auth migrate-project

migrate-auth:
	@echo -e "$(YELLOW)Running Alembic migrations for auth-service...$(RESET)"
	cd $(AUTH_DIR) && alembic upgrade head
	@echo -e "$(GREEN)✔  auth-service migrations done$(RESET)"

migrate-project:
	@echo -e "$(YELLOW)Running Alembic migrations for project-service...$(RESET)"
	cd $(PROJECT_DIR) && alembic upgrade head
	@echo -e "$(GREEN)✔  project-service migrations done$(RESET)"

# ============================================================
#  migrate-prod — run migrations against production RDS
#  Pass RDS URLs as env vars:
#    make migrate-prod \
#      DATABASE_URL_AUTH=postgresql+asyncpg://auth_app:pass@<rds-endpoint>:5432/auth_db?ssl=require \
#      DATABASE_URL_PROJECT=postgresql+asyncpg://project_app:pass@<rds-endpoint>:5432/project_db?ssl=require
# ============================================================
migrate-prod: migrate-prod-auth migrate-prod-project

migrate-prod-auth:
	@echo -e "$(YELLOW)Running Alembic migrations for auth-service (production/RDS)...$(RESET)"
	@if [ -z "$(DATABASE_URL_AUTH)" ]; then \
		echo -e "$(RED)✖  DATABASE_URL_AUTH is not set.$(RESET)"; \
		echo -e "$(RED)   Usage: make migrate-prod-auth DATABASE_URL_AUTH=postgresql+asyncpg://...$(RESET)"; \
		exit 1; \
	fi
	cd $(AUTH_DIR) && DATABASE_URL=$(DATABASE_URL_AUTH) alembic upgrade head
	@echo -e "$(GREEN)✔  auth-service production migrations done$(RESET)"

migrate-prod-project:
	@echo -e "$(YELLOW)Running Alembic migrations for project-service (production/RDS)...$(RESET)"
	@if [ -z "$(DATABASE_URL_PROJECT)" ]; then \
		echo -e "$(RED)✖  DATABASE_URL_PROJECT is not set.$(RESET)"; \
		echo -e "$(RED)   Usage: make migrate-prod-project DATABASE_URL_PROJECT=postgresql+asyncpg://...$(RESET)"; \
		exit 1; \
	fi
	cd $(PROJECT_DIR) && DATABASE_URL=$(DATABASE_URL_PROJECT) alembic upgrade head
	@echo -e "$(GREEN)✔  project-service production migrations done$(RESET)"

# ============================================================
#  lint
# ============================================================
lint:
	@echo -e "$(YELLOW)Linting auth-service with ruff...$(RESET)"
	cd $(AUTH_DIR) && ruff check .

lint-fix:
	@echo -e "$(YELLOW)Auto-fixing ruff lint errors in auth-service...$(RESET)"
	cd $(AUTH_DIR) && ruff check --fix .

# ============================================================
#  test
# ============================================================
test: test-auth test-project

test-auth:
	@echo -e "$(YELLOW)Running pytest for auth-service...$(RESET)"
	cd $(AUTH_DIR) && pytest -v

test-project:
	@echo -e "$(YELLOW)Running pytest for project-service...$(RESET)"
	cd $(PROJECT_DIR) && pytest -v

# ============================================================
#  seed — populate both databases with realistic dev data
# ============================================================
seed:
	@echo -e "$(YELLOW)Seeding auth_db and project_db with dev data...$(RESET)"
	python scripts/seed_data/seed_all.py
	@echo -e "$(GREEN)✔  Seed complete$(RESET)"

# ============================================================
#  clean
# ============================================================
clean:
	@echo -e "$(YELLOW)Cleaning Python cache files...$(RESET)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc"        -delete 2>/dev/null || true
	@echo -e "$(GREEN)✔  Clean complete$(RESET)"

# ============================================================
#  help
# ============================================================
help:
	@echo -e ""
	@echo -e "$(CYAN)Available targets$(RESET)"
	@echo -e "$(CYAN)-----------------$(RESET)"
	@echo -e "  $(GREEN)install$(RESET)          Full setup: deps, keys, env, infra, migrations"
	@echo -e "  $(GREEN)gen-keys$(RESET)         Generate RSA 2048-bit key pair (private.pem / public.pem)"
	@echo -e "  $(GREEN)setup-env$(RESET)        Create .env for both services with RSA keys injected"
	@echo -e "  $(GREEN)infra-up$(RESET)         Start Postgres + Redis, initialise databases"
	@echo -e "  $(GREEN)infra-down$(RESET)       Stop infrastructure containers"
	@echo -e "  $(GREEN)migrate$(RESET)          Run Alembic migrations for both services"
	@echo -e "  $(GREEN)migrate-auth$(RESET)     Run Alembic migrations for auth-service only"
	@echo -e "  $(GREEN)migrate-project$(RESET)  Run Alembic migrations for project-service only"
	@echo -e "  $(GREEN)lint$(RESET)             Ruff lint check on auth-service"
	@echo -e "  $(GREEN)lint-fix$(RESET)         Ruff auto-fix lint errors in auth-service"
	@echo -e "  $(GREEN)test-auth$(RESET)        pytest for auth-service"
	@echo -e "  $(GREEN)test-project$(RESET)     pytest for project-service"
	@echo -e "  $(GREEN)test$(RESET)             pytest for both services"
	@echo -e "  $(GREEN)seed$(RESET)             Seed both DBs with 102 users, 8 projects, issues, comments"
	@echo -e "  $(GREEN)clean$(RESET)            Remove __pycache__, .pytest_cache, *.pyc"
	@echo -e "  $(GREEN)help$(RESET)             Show this message"
	@echo -e ""