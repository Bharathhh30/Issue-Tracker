# Frontend Tooling Setup

Author: Bharath  
Date: April 25, 2026  
Scope: Frontend linting, formatting, pre-commit hooks, commit message conventions

---

## What Was Set Up

### 1. Frontend Folder Structure

Added the `frontend/` directory to the monorepo with the following layout:

```
frontend/
├── public/
└── src/
    ├── assets/
    ├── components/
    │   ├── auth/        # Auth-specific components (login form, MFA input, etc.)
    │   ├── comments/    # Comment thread components
    │   ├── issues/      # Issue card, status badge, priority tag, etc.
    │   ├── projects/    # Project list, project header, member list, etc.
    │   └── ui/          # Shared UI primitives (buttons, inputs, modals, badges)
    ├── hooks/           # Custom React hooks wrapping TanStack Query calls
    ├── lib/             # Axios instance, query client config, utilities
    ├── pages/
    │   ├── auth/        # Login, Register, MFA verification pages
    │   ├── issues/      # Issue list, issue detail pages
    │   └── projects/    # Projects list, project detail pages
    ├── services/        # API client functions (fetchers called by hooks)
    ├── store/           # Global client state (auth state, etc.)
    └── types/           # TypeScript type definitions shared across the app
```

**Tech stack:** React 18 + TypeScript + Vite + TanStack Query + Tailwind CSS

---

### 2. Tool Decisions

| Concern | Tool | Reason |
|---|---|---|
| Linting + Formatting | Biome | Single tool, fast, same philosophy as `ruff` used on backend |
| Pre-commit file linting | `pre-commit` tool (Python) | Already used by backend, polyglot — handles both ruff and biome |
| Git hook dispatch | Husky v9 | Owns `core.hooksPath`, manages commit-msg hook |
| Commit message validation | commitlint | Enforces conventional commits for whole repo |

---

### 3. How the Pre-commit Flow Works

```
Developer runs: git commit -m "feat: add login page"

Step 1 — git fires .husky/pre-commit
  └── calls: pre-commit run --hook-stage pre-commit
        └── reads .pre-commit-config.yaml
              ├── ruff     → runs on staged .py files (backend)
              └── biome    → runs on staged .ts/.tsx/.js/.jsx files (frontend only)
        └── if any fail → commit BLOCKED

Step 2 (only if Step 1 passed) — git fires .husky/commit-msg
  └── calls: commitlint --edit $1
        └── validates message against conventional commit rules
        └── if fails → commit BLOCKED
```

**Key point:** Biome only runs on `frontend/` files (`^frontend/.*\.[jt]sx?$`). Backend files are untouched by biome. Ruff only runs on `.py` files. No overlap.

---

### 4. Files Created / Modified

#### `.husky/pre-commit`
Calls the `pre-commit` tool which reads `.pre-commit-config.yaml`:
```sh
pre-commit run --hook-stage pre-commit
```

#### `.husky/commit-msg`
Runs commitlint on the commit message:
```sh
npx --no -- commitlint --edit "$1"
```

#### `commitlint.config.js` (root)
Defines allowed commit types and rules:
```js
// Allowed types: feat, fix, chore, docs, style, refactor, test, ci, perf, revert
// Max header length: 72 characters
// Subject must be lowercase, no trailing full stop
```

#### `.pre-commit-config.yaml` (root) — added biome block
```yaml
# existing backend hook
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v0.11.8
  hooks:
    - id: ruff
    - id: ruff-format

# new frontend hook
- repo: local
  hooks:
    - id: biome-check
      name: Biome lint + format (frontend)
      language: system
      entry: node_modules/.bin/biome check --write
      files: ^frontend/.*\.[jt]sx?$
```

#### `biome.json` (root)
Biome configuration scoped to `frontend/src/**`:
- Indent: 2 spaces
- Line width: 100
- Quotes: double
- Trailing commas: ES5
- Semicolons: always
- `noUnusedVariables` and `noUnusedImports`: error
- `noExplicitAny`: warn
- Import organisation: enabled

#### `package.json` (root)
Root-level Node package for shared dev tooling:
```json
{
  "devDependencies": {
    "@biomejs/biome": "^1.9.4",
    "@commitlint/cli": "^20.5.2",
    "@commitlint/config-conventional": "^20.5.0",
    "husky": "^9.1.7"
  },
  "scripts": {
    "prepare": "husky"
  }
}
```

---

### 5. Conventional Commit Format

All commits in this repo must follow this format:

```
<type>(<optional scope>): <description>

Examples:
  feat: add login page
  feat(auth): add MFA verification flow
  fix: resolve CORS error on refresh token
  chore: update biome to v1.9.4
  ci: add frontend lint job to pipeline
  refactor(issues): extract status badge into shared component
```

**Allowed types:**

| Type | When to use |
|---|---|
| `feat` | New feature |
| `fix` | Bug fix |
| `chore` | Maintenance, dependency updates, config changes |
| `docs` | Documentation only |
| `style` | Formatting, no logic change |
| `refactor` | Code restructure, no feature or fix |
| `test` | Adding or fixing tests |
| `ci` | CI/CD pipeline changes |
| `perf` | Performance improvement |
| `revert` | Reverting a previous commit |

---

### 6. Developer Setup (One-time)

Everyone on the team needs to run these once after cloning:

```bash
# Install Python pre-commit tool (backend + frontend file linting)
pip install pre-commit

# Install Node deps at root (husky + commitlint + biome)
npm install

# Install frontend app deps
cd frontend && npm install
```

**Note:** `pre-commit install` is NOT needed. Husky owns the git hooks via `core.hooksPath=.husky`. The `pre-commit` tool is called directly by `.husky/pre-commit`.

---

### 7. Testing the Setup

```bash
# Test all hooks run against entire repo (manual check)
pre-commit run --all-files

# Test commitlint
echo "bad message" | npx commitlint           # should fail
echo "feat: add login page" | npx commitlint  # should pass
```
