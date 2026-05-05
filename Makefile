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
        lint lint-fix test-auth test-project test clean help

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

	@echo -e "$(CYAN)==> [6/7] Setting up auth-service .env...$(RESET)"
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
	openssl genrsa -out $(PRIVATE_KEY) 2048
	openssl rsa -in $(PRIVATE_KEY) -pubout -out $(PUBLIC_KEY)
	@echo -e "$(GREEN)✔  Keys written to $(PRIVATE_KEY) and $(PUBLIC_KEY)$(RESET)"

# ============================================================
#  setup-env — copy .env.example and inject real RSA keys
# ============================================================
setup-env:
	@if [ ! -f "$(ENV_EXAMPLE)" ]; then \
		echo -e "$(YELLOW)⚠  $(ENV_EXAMPLE) not found — skipping env setup.$(RESET)"; \
		exit 0; \
	fi
	@echo -e "$(YELLOW)Creating $(ENV_FILE) from $(ENV_EXAMPLE)...$(RESET)"
	cp $(ENV_EXAMPLE) $(ENV_FILE)
	@if [ -f "$(PRIVATE_KEY)" ] && [ -f "$(PUBLIC_KEY)" ]; then \
		PRIV_KEY_ESC=$$(awk '{printf "%s\\n", $$0}' $(PRIVATE_KEY)); \
		PUB_KEY_ESC=$$(awk '{printf "%s\\n", $$0}' $(PUBLIC_KEY)); \
		sed -i "s|^JWT_PRIVATE_KEY=.*|JWT_PRIVATE_KEY=$$PRIV_KEY_ESC|" $(ENV_FILE); \
		sed -i "s|^JWT_PUBLIC_KEY=.*|JWT_PUBLIC_KEY=$$PUB_KEY_ESC|" $(ENV_FILE); \
		echo -e "$(GREEN)✔  RSA keys injected into $(ENV_FILE)$(RESET)"; \
	else \
		echo -e "$(YELLOW)⚠  PEM files not found — run 'make gen-keys' first.$(RESET)"; \
	fi

# ============================================================
#  infra-up — start Postgres + Redis, then init databases
# ============================================================
infra-up:
	@echo -e "$(YELLOW)Starting Docker infrastructure...$(RESET)"
	docker compose -f $(INFRA_FILE) up -d --wait

	@echo -e "$(YELLOW)Waiting for auth_db to be ready...$(RESET)"
	@until docker exec auth_db pg_isready -U postgres -d auth_db > /dev/null 2>&1; do \
		echo "  auth_db not ready yet, waiting..."; sleep 2; \
	done
	@echo -e "$(GREEN)✔  auth_db is ready$(RESET)"

	@echo -e "$(YELLOW)Waiting for project_db to be ready...$(RESET)"
	@until docker exec project_db pg_isready -U postgres -d project_db > /dev/null 2>&1; do \
		echo "  project_db not ready yet, waiting..."; sleep 2; \
	done
	@echo -e "$(GREEN)✔  project_db is ready$(RESET)"

	@echo -e "$(YELLOW)Initialising auth database schema...$(RESET)"
	docker exec -i auth_db psql -U postgres -d auth_db \
		< $(INFRA_POSTGRES)/init-auth-db.sql
	@echo -e "$(GREEN)✔  auth_db initialised$(RESET)"

	@echo -e "$(YELLOW)Initialising project database schema...$(RESET)"
	docker exec -i project_db psql -U postgres -d project_db \
		< $(INFRA_POSTGRES)/init-project-db.sql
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
	@echo -e "  $(GREEN)setup-env$(RESET)        Create auth-service/.env from .env.example with RSA keys"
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
	@echo -e "  $(GREEN)clean$(RESET)            Remove __pycache__, .pytest_cache, *.pyc"
	@echo -e "  $(GREEN)help$(RESET)             Show this message"
	@echo -e ""
	@echo ""
	@echo "=== Step 3/7: Installing auth-service Python dependencies ==="
	cd auth-service && pip install -e ".[dev]"

	@echo ""
	@echo "=== Step 4/7: Installing project-service Python dependencies ==="
	@if [ -f project-service/pyproject.toml ]; then \
		cd project-service && pip install -e ".[dev]"; \
	else \
		echo "  project-service not scaffolded yet — skipping"; \
	fi

	@echo ""
	@echo "=== Step 5/7: Starting infrastructure (Postgres + Redis) ==="
	docker compose -f docker-compose.infra.yml up -d
	@echo "  Waiting 5s for Postgres to be ready..."
	sleep 5

	@echo ""
	@echo "=== Step 6/7: Running auth-service Alembic migrations ==="
	cd auth-service && alembic upgrade head

	@echo ""
	@echo "=== Step 7/7: Running project-service Alembic migrations ==="
	@if [ -f project-service/alembic.ini ]; then \
		cd project-service && alembic upgrade head; \
	else \
		echo "  project-service migrations not ready yet — skipping"; \
	fi

	@echo ""
	@echo "=== Setup complete! ==="
	@echo "  Every commit runs: ruff check + biome format + commitlint"
	@echo "  Run 'make lint-fix' before pushing to auto-fix import issues"
	@echo "  Run 'make test' to run all tests"
	@echo ""

# ──────────────────────────────────────────────────────────
# RSA KEY GENERATION — run once per environment
# ──────────────────────────────────────────────────────────
gen-keys:
	@echo "Generating RSA-2048 key pair for JWT signing..."
	@openssl genrsa -out auth-service/private.pem 2048 2>/dev/null
	@openssl rsa -in auth-service/private.pem -pubout -out auth-service/public.pem 2>/dev/null
	@echo "  Keys written to auth-service/private.pem and auth-service/public.pem"
	@echo "  IMPORTANT: Never commit these files — add them to .gitignore"

setup-env:
	@if [ -f auth-service/.env ]; then \
		echo "  auth-service/.env already exists — skipping to avoid overwriting secrets."; \
		echo "  Delete it manually and re-run if you want a fresh setup."; \
	else \
		echo "Generating RSA-2048 key pair..."; \
		openssl genrsa -out /tmp/auth_private.pem 2048 2>/dev/null; \
		openssl rsa -in /tmp/auth_private.pem -pubout -out /tmp/auth_public.pem 2>/dev/null; \
		PRIV=$$(awk 'NF{printf "%s\\n", $$0}' /tmp/auth_private.pem | sed 's/\\n$$//'); \
		PUB=$$(awk 'NF{printf "%s\\n", $$0}' /tmp/auth_public.pem | sed 's/\\n$$//'); \
		cp auth-service/.env.example auth-service/.env; \
		sed -i "s|JWT_PRIVATE_KEY=.*|JWT_PRIVATE_KEY=\"$$PRIV\"|" auth-service/.env; \
		sed -i "s|JWT_PUBLIC_KEY=.*|JWT_PUBLIC_KEY=\"$$PUB\"|" auth-service/.env; \
		rm -f /tmp/auth_private.pem /tmp/auth_public.pem; \
		echo "  auth-service/.env created with real RSA keys."; \
	fi

# ──────────────────────────────────────────────────────────
# INFRASTRUCTURE
# ──────────────────────────────────────────────────────────
infra-up:
	docker compose -f docker-compose.infra.yml up -d

infra-down:
	docker compose -f docker-compose.infra.yml down

# ──────────────────────────────────────────────────────────
# MIGRATIONS
# ──────────────────────────────────────────────────────────
migrate:
	cd auth-service && alembic upgrade head
	@if [ -f project-service/alembic.ini ]; then cd project-service && alembic upgrade head; fi

migrate-auth:
	cd auth-service && alembic upgrade head

migrate-project:
	@if [ -f project-service/alembic.ini ]; then \
		cd project-service && alembic upgrade head; \
	else \
		echo "project-service migrations not ready yet"; \
	fi

# ──────────────────────────────────────────────────────────
# LINTING  — always run lint-fix before pushing
# ──────────────────────────────────────────────────────────
lint:
	ruff check auth-service/ project-service/

lint-fix:
	@echo "Auto-fixing all ruff issues (import sort, formatting)..."
	ruff check --fix auth-service/ project-service/
	@echo "Done. Run 'make lint' to verify no remaining issues."

# ──────────────────────────────────────────────────────────
# TESTS
# ──────────────────────────────────────────────────────────
test-auth:
	cd auth-service && pytest -v

test-project:
	@if [ -d project-service/tests ]; then \
		cd project-service && pytest -v; \
	else \
		echo "project-service tests not ready yet"; \
	fi

test: test-auth test-project

# ──────────────────────────────────────────────────────────
# CLEANUP
# ──────────────────────────────────────────────────────────
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true

# ──────────────────────────────────────────────────────────
# HELP
# ──────────────────────────────────────────────────────────
help:
	@echo ""
	@echo "Available targets:"
	@echo "  make install        — Full project setup (deps + docker + migrations)"
	@echo "  make infra-up       — Start Postgres + Redis containers"
	@echo "  make infra-down     — Stop containers"
	@echo "  make migrate        — Run all pending Alembic migrations"
	@echo "  make migrate-auth   — Run auth-service migrations only"
	@echo "  make lint           — Check for ruff lint errors"
	@echo "  make lint-fix       — Auto-fix ruff errors (run before pushing!)"
	@echo "  make gen-keys       — Generate RSA-2048 key pair to auth-service/*.pem"
	@echo "  make setup-env      — Create auth-service/.env with real RSA keys (safe, skips if exists)"
	@echo "  make test           — Run all tests"
	@echo "  make test-auth      — Run auth-service tests only"
	@echo "  make clean          — Remove __pycache__ and .pytest_cache"
	@echo ""