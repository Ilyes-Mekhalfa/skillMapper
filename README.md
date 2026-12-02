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
5. Fill `DATABASE_URL` with your Neon pooled URL and set a generated `JWT_SECRET_KEY`.
   Optionally set `DATABASE_URL_DIRECT` for migrations through Neon’s direct endpoint.
6. Run `make check`.
7. Run `make migrate` to apply the database migrations.
8. Run `make create-user INSTITUTION_NAME="ESI-SBA"` to provision an account. Enter the password interactively; do not put it in a command or file.
   For existing accounts, run `python -m app.cli set-institution --email <your email> --name "<Institution>"` from `backend/`.
9. Run `make run`, then open `http://localhost:8000/docs`.

Do not commit `backend/.env`.

## Phase 4: taxonomy and job-ad seed data

The IT taxonomy is hand-authored with categories inspired by ESCO-style groups; it is **not an ESCO export**. The included 92 `synthetic_seed` job ads use fictitious companies and `example.invalid` URLs. They are for exercising the pipeline and are **not real market data**. The syllabus PDFs are also fictitious test documents, not real university syllabi.

After applying migrations with `make migrate`, validate the files, import the seed, and inspect the resulting dataset:

```powershell
make validate-data
make import-seed
make import-seed
make stats
```

The second import is idempotent and should add zero rows. The commands can also be run from the `backend` directory without GNU Make:

```powershell
.\.venv\Scripts\python.exe -m app.scraping.cli validate-taxonomy --field it
.\.venv\Scripts\python.exe -m app.scraping.cli import-csv --field it --file data\fields\it\job_ads_seed.csv
.\.venv\Scripts\python.exe -m app.scraping.cli import-csv --field it --file data\fields\it\job_ads_seed.csv
.\.venv\Scripts\python.exe -m app.scraping.cli stats --field it
```

Replace or complement the synthetic ads with real, appropriately sourced data before presenting market-demand results.

## Reading a syllabus PDF

Extract and inspect a fixture with the CLI from the repository root:

```powershell
make read-pdf f=tests\fixtures\syllabus_bases_de_donnees.pdf
```

Or run it directly from `backend`:

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m app.ai.pdf_reader tests\fixtures\syllabus_bases_de_donnees.pdf --field it
Pop-Location
```

Use `--dump` to print the full extracted text. The reader enforces `MAX_PDF_PAGES` and uses the field's `min_syllabus_chars`; scanned PDFs are not OCR-processed. `USE_LEMMATIZATION` defaults to `false`; enabling it requires separately installing spaCy and its French model.

The corresponding `backend/.env.example` defaults are `MAX_PDF_PAGES=30` and `USE_LEMMATIZATION=false`. Add or override these values in your own `backend/.env` if needed.

## Extracting syllabus skills

Extract canonical skills with original-text evidence, or evaluate precision and recall on the labelled fixtures:

```powershell
make extract f=tests\fixtures\syllabus_bases_de_donnees.pdf
make evaluate
```

Equivalent commands from `backend`:

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m app.ai.skill_extractor extract tests\fixtures\syllabus_bases_de_donnees.pdf --field it
.\.venv\Scripts\python.exe -m app.ai.skill_extractor evaluate --field it
.\.venv\Scripts\python.exe -m app.ai.skill_extractor evaluate --field it --check-legacy
.\.venv\Scripts\python.exe -m app.ai.skill_extractor extract --field it --text "Java et JavaScript"
.\.venv\Scripts\python.exe -m app.ai.skill_extractor extract --field it --text "Experience en algorithmiqe et postgresq" --fuzzy
Pop-Location
```

`--no-fuzzy` disables typo matching, `--no-ignore-sections` includes prerequisites and bibliography, and `--json` emits the structured result. The sample ads and syllabus fixtures are synthetic test data; evaluation labels are draft and should be reviewed before using results as ground truth.

## Market demand and gap analysis

Run the end-to-end Phase 7 pipeline locally using the supplied CSV market snapshot. It reports market provenance, weighted coverage, missing and potentially low-demand technologies, and French recommendations:

```powershell
make analyze f=tests\fixtures\syllabus_bases_de_donnees.pdf
```

Equivalent commands from `backend`:

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m app.ai.gap_analyzer demo
.\.venv\Scripts\python.exe -m app.ai.pipeline tests\fixtures\syllabus_bases_de_donnees.pdf --field it --ads csv
.\.venv\Scripts\python.exe -m app.ai.pipeline tests\fixtures\syllabus_bases_de_donnees.pdf --field it --ads csv --scope all --top-n 30 --json --out result.json
.\.venv\Scripts\python.exe -m app.ai.pipeline tests\fixtures\syllabus_bases_de_donnees.pdf --field it --ads db
Pop-Location
```

The database source requires the job-ad migration and imported data. CSV is the default in the Make shortcut so the pipeline can be tried without a database connection. The included 92 ads are synthetic: results show a warning and must not be presented as real-market findings. Low-demand skills are not necessarily obsolete.

## Scraping

The team must review each source's terms of use before a live scrape. Emploitic's
robots.txt was checked on 2026-12-01: generic user agents may access the site except
`/partenaires/`. The team must not infer permission from robots.txt alone; leave the
ToS checkbox unchecked until the team has reviewed the terms.

The Emploitic listing currently appears to depend on client-side/private content rather
than server-rendered HTML, so live scraping is disabled. Use the CSV importer for
demonstrations and fallback data.

Windows examples (run from `backend/`):

```powershell
# Live scrape, refused until the team adds the source to SCRAPING_TOS_CONFIRMED_SOURCES
.\.venv\Scripts\python.exe -m app.scraping.cli run --source emploitic --field it --max-pages 5 --dry-run

# Import the seed CSV or a reusable external CSV
.\.venv\Scripts\python.exe -m app.scraping.cli import-csv --file data\fields\it\job_ads_seed.csv --field it
.\.venv\Scripts\python.exe -m app.scraping.cli import-csv --file ads.csv --field it --source kaggle --map title=job_title,description=job_description

# Inspect the persisted dataset
.\.venv\Scripts\python.exe -m app.scraping.cli stats --field it
```

Polite scraping rules: robots.txt is checked before every URL, a 2–5 second configured
delay is used, requests time out and retry at most three times for timeouts, `429`, and
`5xx`, and `401`/`403`, captcha, or login walls stop the source immediately. The
scraper never logs secrets, rotates user agents, uses proxies, solves captchas, or logs
in. Live scraping is a setup step before a demo, never a live demo dependency.

## Analyses API

Authenticated users can upload a syllabus PDF and track an asynchronous analysis:

```text
POST /api/v1/analyses
GET  /api/v1/analyses/active
GET  /api/v1/analyses/{id}
GET  /api/v1/analyses/{id}/result
```

The lifecycle is `queued -> processing -> done | failed`. Each user may have only one
queued or processing analysis. The watchdog marks processing analyses that exceed
`ANALYSIS_TIMEOUT_SECONDS` as `TIMEOUT` and marks stale queued work as interrupted.
Windows `curl.exe` example:

```cmd
curl.exe -X POST "http://localhost:8000/api/v1/analyses" ^
  -H "Authorization: Bearer <TOKEN>" ^
  -F "department=Informatique" ^
  -F "module_name=Bases de données" ^
  -F "academic_year=2026-2027" ^
  -F "field=it" ^
  -F "file=@tests\fixtures\syllabus_bases_de_donnees.pdf;type=application/pdf"
```

## Report

Finished analyses can be downloaded as a French A4 PDF:

```text
GET /api/v1/analyses/{id}/report
```

The report contains the institution snapshot from the account, module form data, KPIs, category chart, missing and
covered skills, recommendations, and methodology. It never includes syllabus text,
job-ad text, evidence snippets, or email addresses. Reports are generated during
the analysis worker and regenerated on demand if the stored file is missing.

```cmd
Push-Location backend
.\.venv\Scripts\python.exe -m app.ai.pipeline tests\fixtures\syllabus_bases_de_donnees.pdf --field it --ads csv --json-out result.json
.\.venv\Scripts\python.exe -m app.services.report_service --result result.json --out rapport.pdf
Pop-Location
```

## Available Make commands

| Command | Purpose |
|---|---|
| `make setup` | Create `backend/.venv`, install pinned development tools, and install pre-commit hooks |
| `make lint` | Run Ruff and Black checks |
| `make format` | Apply Ruff fixes and Black formatting |
| `make typecheck` | Run strict mypy checks for `backend/app` |
| `make test` | Run pytest and coverage |
| `make check` | Run lint, typecheck, and tests |
| `make migrate` | Apply Alembic migrations |
| `make migration m="message"` | Generate an autogenerate migration |
| `make downgrade` | Revert one migration |
| `make create-user INSTITUTION_NAME="ESI-SBA"` | Provision a user account with its institution |
| `make check-db` | Check PostgreSQL connectivity and latency |
| `make check-redis` | Check Redis connectivity and latency |
| `make validate-data` | Validate taxonomy and field configuration |
| `make import-seed` | Import the synthetic seed CSV (safe to repeat) |
| `make stats` | Print job-ad, demand, and taxonomy statistics |
| `make read-pdf f="tests\fixtures\file.pdf"` | Extract and preview a PDF syllabus |
| `make extract f="tests\fixtures\file.pdf"` | Extract canonical syllabus skills with evidence |
| `make evaluate` | Evaluate extraction against labelled syllabus fixtures |
| `make analyze f="tests\fixtures\file.pdf"` | Run market demand and gap analysis using the CSV snapshot |
| `make run` | Start the development API at port 8000 |

### Authentication walkthrough

In Swagger, call `POST /api/v1/auth/login` with the account created above. Copy the `access_token` from the response into **Authorize** as a Bearer token, then call `GET /api/v1/auth/me`. The refresh token is stored in an httpOnly cookie; call `POST /api/v1/auth/refresh` to rotate it and `POST /api/v1/auth/logout` to revoke it and clear the cookie.

### Redis

Set `REDIS_URL` in your own `backend/.env`; Redis URLs using `redis://` and TLS URLs using `rediss://` are supported.

- **Docker:** `docker run --name skillmapper-redis -p 6379:6379 redis:7`; use `redis://localhost:6379/0`.
- **Memurai (Windows):** install and start Memurai, then use `redis://localhost:6379/0`.
- **Hosted (Upstash):** copy the database's TLS connection URL (`rediss://...`) into `REDIS_URL`.

Verify Redis from the repository root in PowerShell:

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m app.cli check-redis
Pop-Location
```

Or activate `backend/.venv` and run `python -m app.cli check-redis` from `backend/`. Use `python -m app.cli check-db` for PostgreSQL.

Rate-limit settings can be overridden in `backend/.env`: `RL_LOGIN_IP_PER_MINUTE`, `RL_LOGIN_EMAIL_PER_HOUR`, `RL_REFRESH_IP_PER_MINUTE`, `RL_LOGOUT_IP_PER_MINUTE`, `RL_ANALYSES_PER_MINUTE`, `RL_ANALYSES_PER_DAY`, and `RL_USER_DEFAULT_PER_MINUTE`. For production, keep `RATE_LIMIT_ENABLED=true`, set `RATE_LIMIT_FAIL_OPEN=false`, and configure `TRUSTED_PROXY_COUNT` to match the trusted reverse proxies.

## Branching and commits

- `main` is stable.
- Work on branches named `phase-N-short-name`.
- Use Conventional Commits: `feat:`, `fix:`, `chore:`, `docs:`, or `test:`.

## Phase roadmap

| Phase | Description | Status |
|---|---|---|
| 0 | Repository and tooling | Done |
| 1 | FastAPI application foundation | Done |
| 2 | Authentication | Done |
| 3 | Redis rate limiting | Done |
| 4 | Taxonomy and datasets | Done |
| 5 | PDF reading and text normalization | Done |
| 6 | Taxonomy and skill extraction | Planned |
| 7 | Market demand and gaps | Planned |
| 8 | Analysis pipeline | Planned |
| 9 | Upload handling | Planned |
| 10 | Report generation | Planned |
| 11 | Frontend scaffold | Planned |
| 12 | Authentication UI | Planned |
| 13 | Analysis dashboard and results | Planned |
| 14 | Live scraping | Planned |
| 15 | Docker Compose | Planned |
