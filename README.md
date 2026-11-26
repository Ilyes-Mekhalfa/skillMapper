# SkillMapper

SkillMapper is a French-language MVP that compares university module syllabi in the IT field with real market demand to produce clear skills-gap reports for department heads.

## Tech stack

- Backend: Python 3.12+, FastAPI, Pydantic, SQLAlchemy, PostgreSQL
- Frontend: React, TypeScript, MUI, Vite (scaffolded in Phase 11)
- AI/NLP: PyMuPDF, rapidfuzz, taxonomy-based matching
- Cache: Redis
- Tooling: Ruff, Black, mypy, pytest, pre-commit

## Repository structure

- `backend/`: Python application and tests
- `frontend/`: frontend placeholder until Phase 11
- `docs/`: MVP specification and future phase documents
- `Makefile`: development commands

## Quick start

1. Clone the repository.
2. Install GNU Make (`make --version`) if it is not already available.
3. From the repository root, run `make setup`.
4. Copy `backend/.env.example` to `backend/.env`.
5. Fill `DATABASE_URL` and `JWT_SECRET_KEY` yourself.
6. Run `make check`.

Do not commit `backend/.env`.

## Available Make commands

| Command | Purpose |
|---|---|
| `make setup` | Create `backend/.venv`, install pinned development tools, and install pre-commit hooks |
| `make lint` | Run Ruff and Black checks |
| `make format` | Apply Ruff fixes and Black formatting |
| `make typecheck` | Run strict mypy checks for `backend/app` |
| `make test` | Run pytest and coverage |
| `make check` | Run lint, typecheck, and tests |

## Branching and commits

- `main` is stable.
- Work on branches named `phase-N-short-name`.
- Use Conventional Commits: `feat:`, `fix:`, `chore:`, `docs:`, or `test:`.

## Phase roadmap

| Phase | Description | Status |
|---|---|---|
| 0 | Repository and tooling | Done |
| 1 | FastAPI application foundation | Planned |
| 2 | Authentication | Planned |
| 3 | Redis rate limiting | Planned |
| 4 | Database and migrations | Planned |
| 5 | Upload handling | Planned |
| 6 | AI PDF extraction | Planned |
| 7 | Taxonomy and skill extraction | Planned |
| 8 | Market demand and gaps | Planned |
| 9 | Analysis pipeline | Planned |
| 10 | Report generation | Planned |
| 11 | Frontend scaffold | Planned |
| 12 | Authentication UI | Planned |
| 13 | Analysis dashboard and results | Planned |
| 14 | Scraping and seed data | Planned |
| 15 | Docker Compose | Planned |
