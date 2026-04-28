# Makefile
# Run 'make install' once after cloning the repo

.PHONY: install check

install:
	@echo -- Step 1/3: Installing Python tools...
	pip install pre-commit ruff
	@echo -- Step 2/3: Installing Node dependencies...
	npm install
	@echo -- Step 3/3: Verifying hooks are active...
	@if exist .husky\pre-commit (echo Hooks are live.) else (echo Hooks not found. Run: npx husky)
	@echo Setup complete.
	@echo   Every commit now runs: ruff + biome + commitlint
	@echo   Do NOT run 'pre-commit install' -- Husky manages hooks

check:
	@echo -- Running all checks manually...
	pre-commit run --all-files