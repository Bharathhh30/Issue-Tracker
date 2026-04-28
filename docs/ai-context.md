# Issue Tracker — AI Context

> Share this file at the start of a new chat session:
> "Read docs/ai-context.md first, then help me with..."

---

## Project

Issue Tracker Platform — microservices architecture, 2-service MVP.
Repo: `git@git.epam.com:vasarla_nagasaibharath/issue-tracker.git`
Blueprint: Microservices Architecture Blueprint v2.0 (PDF)

---

## Architecture

```
Client → API Gateway (port 8000)
           ├── auth-service (port 8001) → auth_db (PostgreSQL) + Redis
           └── project-service (port 8002) → project_db (PostgreSQL)
```

Services: FastAPI + Python 3.12 + SQLAlchemy 2.0 + Alembic + Pydantic v2
Package manager: uv (Python), npm (Node)

---

## Folder Structure

```
issue-tracker/
├── .husky/                        # pre-commit → calls pre-commit tool; commit-msg → commitlint
├── .pre-commit-config.yaml        # ruff (backend) + biome (frontend) hooks
├── .gitlab-ci.yml                 # stages: lint, test
├── commitlint.config.js           # conventional commits config
├── package.json                   # root: husky + commitlint + biome binary only
├── pyproject.toml                 # root: ruff + pre-commit
├── auth-service/                  # FastAPI — auth, JWT, OAuth2, MFA, user profiles
├── project-service/               # FastAPI — projects, issues, comments
├── gateway/                       # FastAPI proxy
├── shared/                        # Python tracker_commons (shared middleware)
├── frontend/
│   ├── biome.json                 # Biome config scoped to src/**
│   ├── .github/
│   │   ├── copilot-instructions.md          # coding conventions
│   │   └── instructions/
│   │       └── design-system.instructions.md # UI design rules
│   └── src/
│       ├── assets/
│       ├── components/
│       │   ├── ui/        # shadcn — never edit manually
│       │   ├── motion/    # PageWrapper, StaggerList, StaggerItem
│       │   ├── layout/    # Sidebar, Topbar, AppLayout
│       │   ├── common/    # EmptyState, ConfirmDialog, StatusBadge
│       │   ├── issues/
│       │   ├── projects/
│       │   ├── auth/
│       │   └── dashboard/
│       ├── hooks/         # useIssues, useProjects etc.
│       ├── lib/           # motion.ts, queryKeys.ts, api.ts, utils.ts
│       ├── pages/         # route-level pages only
│       ├── router/        # React Router v6 setup + AuthGuard
│       ├── services/      # API fetcher functions
│       ├── store/         # theme state only
│       ├── types/         # Issue, Project, User, Comment
│       └── config/        # env config, constants
├── infra/                         # docker-compose.yml
├── scripts/
└── docs/
    └── documenting/
        └── bharath/               # frontend-tooling-setup.md, ci-pipeline-setup.md
```

---

## Tooling (completed)

| Tool | Purpose | Config |
|---|---|---|
| Biome | Frontend lint + format | `frontend/biome.json` |
| ruff | Backend lint + format | `.pre-commit-config.yaml` |
| pre-commit tool | Runs biome + ruff on staged files | `.pre-commit-config.yaml` |
| husky v9 | Owns `core.hooksPath=.husky` | `package.json` prepare script |
| commitlint | Validates commit messages | `commitlint.config.js` |
| GitLab CI | lint + test pipeline | `.gitlab-ci.yml` |

**Commit convention:** `type(scope): description`
Types: `feat fix chore docs style refactor test ci perf revert`

---

## Frontend Stack

React 18 · TypeScript · Vite · Tailwind CSS · shadcn/ui · Aceternity UI ·
Framer Motion · TanStack Query · React Router v6 · React Hook Form · Zod · Lucide React

**Key decisions:**
- Arrow functions only for components
- `ComponentNameProps` pattern for props interfaces
- TanStack Query only — no Zustand
- All query keys in `lib/queryKeys.ts`
- All animation presets in `lib/motion.ts` — never inline
- Path aliases: `@/` prefix
- React Hook Form + Zod for all forms

---

## Design System (summary)

- Accent: Amber (#D97706) — single accent color, no exceptions
- Fonts: Instrument Serif (display) · DM Sans (body) · JetBrains Mono (code)
- Dark mode: Tailwind `class` strategy, localStorage key `"theme"`
- Motion: purposeful only — `fadeUp` pages, `staggerItem` lists, `scaleIn` modals
- Icons: Lucide React exclusively, `size-4` standard

Full rules: `frontend/.github/instructions/design-system.instructions.md`

---

## What's Built

- [x] Folder structure (root + frontend/src/)
- [x] Pre-commit hooks (biome + ruff)
- [x] Commit message validation (commitlint)
- [x] GitLab CI pipeline (lint + test stages)
- [x] Copilot instructions (coding + design)
- [ ] Vite app scaffold (frontend/package.json)
- [ ] Auth service code
- [ ] Project service code
- [ ] Gateway code

---

## Team

- Bharath — frontend lead intern
- Other intern — frontend
- Backend team — auth-service, project-service (own their CI jobs)

---

*Last updated: April 27, 2026*
