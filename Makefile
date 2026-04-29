# Makefile — Issue Tracker Platform
# Full developer setup: make install
# Individual targets listed below.

.PHONY: install infra-up infra-down migrate migrate-project \
        lint lint-fix test test-auth test-project gen-keys setup-env clean help

# ──────────────────────────────────────────────────────────
# FULL SETUP — run once after cloning
# ──────────────────────────────────────────────────────────
install:
	@echo ""
	@echo "=== Step 1/7: Installing Node dependencies (commitlint + husky + biome) ==="
	npm install

	@echo ""
	@echo "=== Step 2/7: Installing Python tools (ruff) ==="
	pip install ruff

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