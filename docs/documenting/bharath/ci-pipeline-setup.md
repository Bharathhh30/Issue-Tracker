# GitLab CI Pipeline Setup

Author: Bharath  
Date: April 26, 2026  
Scope: GitLab CI/CD pipeline for frontend and backend jobs

---

## Context

Following the frontend tooling setup (April 25, 2026), the CI pipeline was added to `.gitlab-ci.yml` at the repo root. This pipeline runs on every push and enforces the same checks that pre-commit hooks enforce locally — ensuring nothing broken makes it into shared branches even if someone skips local hooks.

---

## Pipeline Structure

```
Stage 1: lint        (runs in parallel)
  ├── lint:frontend  → biome check on frontend/ files
  └── lint:backend   → placeholder for backend team to fill

Stage 2: test        (runs after lint passes, runs in parallel)
  ├── test:frontend  → placeholder until vitest is set up
  └── test:backend   → placeholder for backend team to fill
```

Jobs within the same stage run in parallel. `test` stage only runs if `lint` stage passes.

---

## Jobs

### `lint:frontend`
- **Stage:** lint
- **Image:** `node:20-alpine`
- **Trigger:** only runs if `frontend/package.json` exists
- **What it does:**
  - Runs `npm install` at repo root — installs biome from root `package.json`
  - Runs `npx biome check frontend/` — reports lint and format errors, fails on any violation
- **Note:** Uses `--check` mode (read-only), not `--write`. CI reports errors, doesn't auto-fix them.

### `lint:backend`
- **Stage:** lint
- **Image:** `python:3.12-slim`
- **Trigger:** only runs if `auth-service/pyproject.toml` or `project-service/pyproject.toml` exists
- **What it does:** Placeholder `echo` — backend team owns this job

### `test:frontend`
- **Stage:** test
- **Image:** `node:20-alpine`
- **Trigger:** only runs if `frontend/package.json` exists
- **What it does:**
  - `cd frontend && npm install` — installs React/Vite deps
  - Placeholder `echo` until vitest is configured
- **To activate later:** Replace `echo` with `npx vitest run`

### `test:backend`
- **Stage:** test
- **Image:** `python:3.12-slim`
- **Trigger:** only runs if service `pyproject.toml` exists
- **What it does:** Placeholder `echo` — backend team owns this job

---

## The Full `.gitlab-ci.yml`

```yaml
stages:
  - lint
  - test

# ── Lint ──────────────────────────────────────────────────────────────

lint:frontend:
  stage: lint
  image: node:20-alpine
  rules:
    - exists:
        - frontend/package.json
  script:
    - npm install
    - npx biome check frontend/

lint:backend:
  stage: lint
  image: python:3.12-slim
  rules:
    - exists:
        - auth-service/pyproject.toml
        - project-service/pyproject.toml
  script:
    - echo "Backend lint — to be configured by backend team"

# ── Test ──────────────────────────────────────────────────────────────

test:frontend:
  stage: test
  image: node:20-alpine
  rules:
    - exists:
        - frontend/package.json
  script:
    - cd frontend
    - npm install
    - echo "No frontend tests yet — add vitest command here when ready"

test:backend:
  stage: test
  image: python:3.12-slim
  rules:
    - exists:
        - auth-service/pyproject.toml
        - project-service/pyproject.toml
  script:
    - echo "Backend tests — to be configured by backend team"
```

---

## Design Decisions

**Why `rules: exists:` instead of `only: changes:`**

`only: changes:` triggers based on which files changed in the commit. `rules: exists:` triggers based on whether the file exists in the repo at all. For early-stage development where entire service folders may not exist yet, `exists:` is safer — it simply skips the job cleanly rather than failing on a missing directory.

**Why biome runs from root, not `frontend/`**

Biome is installed in root `node_modules/` (via root `package.json`) because the pre-commit tool also needs it there. Running `npm install` at root in CI gives both the pre-commit tool and CI the same biome binary. Consistent.

**Why backend jobs are placeholders**

CI pipeline structure is owned by the whole team. Frontend scaffolded the stages and job naming pattern (`lint:*`, `test:*`) so backend can slot their jobs in without restructuring the file. Avoids merge conflicts later.

---

## What to Do When Adding Vitest

1. Install vitest inside `frontend/`:
   ```bash
   cd frontend && npm install --save-dev vitest @testing-library/react @testing-library/user-event jsdom
   ```
2. Add vitest config to `frontend/vite.config.ts`
3. Replace the `echo` in `test:frontend` with:
   ```yaml
   - npx vitest run
   ```
