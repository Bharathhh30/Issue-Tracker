# Makefile — Issue Tracker Platform
# Full developer setup: make install
# Requires: PowerShell (pwsh) or Windows PowerShell — works on Windows, macOS, Linux

SHELL := pwsh.exe
.SHELLFLAGS := -NoProfile -NonInteractive -Command

.PHONY: install infra-up infra-down migrate migrate-auth migrate-project \
        lint lint-fix test test-auth test-project gen-keys setup-env clean help

# ──────────────────────────────────────────────────────────
# RSA KEY GENERATION — run once per environment
# ──────────────────────────────────────────────────────────
gen-keys:
	openssl genrsa -out auth-service/private.pem 2048; \
	openssl rsa -in auth-service/private.pem -pubout -out auth-service/public.pem; \
	Write-Host "Keys written to auth-service/private.pem and auth-service/public.pem"; \
	Write-Host "IMPORTANT: Never commit these files."

setup-env:
	if (Test-Path auth-service/.env) { \
		Write-Host "auth-service/.env already exists — skipping. Delete it manually to regenerate."; \
	} else { \
		openssl genrsa -out auth-service/private.pem 2048 2>$$null; \
		openssl rsa -in auth-service/private.pem -pubout -out auth-service/public.pem 2>$$null; \
		$$priv = (Get-Content auth-service/private.pem -Raw).Trim() -replace "\`r\`n","\n" -replace "\`n","\n"; \
		$$pub  = (Get-Content auth-service/public.pem  -Raw).Trim() -replace "\`r\`n","\n" -replace "\`n","\n"; \
		Copy-Item auth-service/.env.example auth-service/.env -Force; \
		(Get-Content auth-service/.env) -replace 'JWT_PRIVATE_KEY=.*', "JWT_PRIVATE_KEY=`"$$priv`"" -replace 'JWT_PUBLIC_KEY=.*', "JWT_PUBLIC_KEY=`"$$pub`"" | Set-Content auth-service/.env; \
		Remove-Item auth-service/private.pem, auth-service/public.pem -ErrorAction SilentlyContinue; \
		Write-Host "auth-service/.env created with real RSA keys."; \
	}

# ──────────────────────────────────────────────────────────
# FULL SETUP — run once after cloning
# ──────────────────────────────────────────────────────────
install:
	Write-Host "=== Step 1/6: Installing Node dependencies ==="; \
	npm install; \
	Write-Host "=== Step 2/6: Installing Python tools ==="; \
	pip install ruff; \
	Write-Host "=== Step 3/6: Installing auth-service dependencies ==="; \
	Push-Location auth-service; pip install -e ".[dev]"; Pop-Location; \
	Write-Host "=== Step 3b: Installing project-service dependencies (if scaffolded) ==="; \
	if (Test-Path project-service/pyproject.toml) { Push-Location project-service; pip install -e ".[dev]"; Pop-Location } else { Write-Host "  project-service not scaffolded yet — skipping" }; \
	Write-Host "=== Step 4/6: Starting infrastructure (Postgres + Redis) ==="; \
	docker compose -f docker-compose.infra.yml up -d; \
	Write-Host "  Waiting 8s for Postgres to be ready..."; \
	Start-Sleep -Seconds 8; \
	Write-Host "=== Step 5/6: Running auth-service migrations ==="; \
	Push-Location auth-service; alembic upgrade head; Pop-Location; \
	Write-Host "=== Step 6/6: Running project-service migrations (if ready) ==="; \
	if (Test-Path project-service/alembic.ini) { Push-Location project-service; alembic upgrade head; Pop-Location } else { Write-Host "  project-service not ready — skipping" }; \
	Write-Host "=== Setup complete! Run: make test-auth ==="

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
	Push-Location auth-service; alembic upgrade head; Pop-Location; \
	if (Test-Path project-service/alembic.ini) { Push-Location project-service; alembic upgrade head; Pop-Location }

migrate-auth:
	Push-Location auth-service; alembic upgrade head; Pop-Location

migrate-project:
	if (Test-Path project-service/alembic.ini) { Push-Location project-service; alembic upgrade head; Pop-Location } else { Write-Host "project-service migrations not ready yet" }

# ──────────────────────────────────────────────────────────
# LINTING — always run lint-fix before pushing
# ──────────────────────────────────────────────────────────
lint:
	ruff check auth-service/

lint-fix:
	Write-Host "Auto-fixing ruff issues..."; \
	ruff check --fix auth-service/; \
	Write-Host "Done. Run make lint to verify."

# ──────────────────────────────────────────────────────────
# TESTS
# ──────────────────────────────────────────────────────────
test-auth:
	Push-Location auth-service; pytest -v; Pop-Location

test-project:
	if (Test-Path project-service/tests) { Push-Location project-service; pytest -v; Pop-Location } else { Write-Host "project-service tests not ready yet" }

test: test-auth test-project

# ──────────────────────────────────────────────────────────
# CLEANUP
# ──────────────────────────────────────────────────────────
clean:
	Get-ChildItem -Recurse -Filter "__pycache__" -Directory | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue; \
	Get-ChildItem -Recurse -Filter ".pytest_cache" -Directory | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue; \
	Get-ChildItem -Recurse -Filter "*.pyc" | Remove-Item -Force -ErrorAction SilentlyContinue; \
	Write-Host "Cleaned."

# ──────────────────────────────────────────────────────────
# HELP
# ──────────────────────────────────────────────────────────
help:
	Write-Host ""; \
	Write-Host "Available targets:"; \
	Write-Host "  make setup-env      - Create auth-service/.env with real RSA keys"; \
	Write-Host "  make install        - Full project setup (deps + docker + migrations)"; \
	Write-Host "  make infra-up       - Start Postgres + Redis containers"; \
	Write-Host "  make infra-down     - Stop containers"; \
	Write-Host "  make migrate        - Run all pending Alembic migrations"; \
	Write-Host "  make migrate-auth   - Run auth-service migrations only"; \
	Write-Host "  make lint           - Check for ruff lint errors"; \
	Write-Host "  make lint-fix       - Auto-fix ruff errors"; \
	Write-Host "  make test           - Run all tests"; \
	Write-Host "  make test-auth      - Run auth-service tests only"; \
	Write-Host "  make clean          - Remove __pycache__ and .pytest_cache"; \
	Write-Host ""

<<<<<<< Updated upstream
.PHONY: install infra-up infra-down migrate migrate-project \
        lint lint-fix test test-auth test-project gen-keys setup-env clean help
=======
>>>>>>> Stashed changes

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