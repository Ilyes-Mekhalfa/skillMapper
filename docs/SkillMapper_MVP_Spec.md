# SkillMapper — MVP Specification & Development Phases

> Lean Startups 2026/2027 · ESI-SBA · Group 2
> Audience: the development team **and the AI coding agent** that will implement each phase.
> Language of the product (UI, documents, reports): **French**. Language of this spec and the code: **English**.

---

## 1. Product Summary

SkillMapper compares the content of a **university module syllabus (PDF, French)** with the skills requested in **real job ads**, and produces a **skills-gap report** (gap rate, missing skills, possibly outdated skills, recommendations) that a department head can read online and download as PDF.

**MVP field:** IT only. **Next field:** Economy (must be addable without touching the engine, see §12).

### 1.1 In scope (MVP)
- Login page (email + password).
- One dashboard page: institution information form + PDF upload + "Lancer l'analyse" button + live status.
- One results page: gap rate, charts/tables, "Télécharger le rapport PDF" button.
- AI engine: PDF text extraction → skill extraction → market demand → gap computation.
- Job-ad collection: small web-scraping module + seed dataset fallback.
- PDF report generation.

### 1.2 Out of scope (MVP)
Registration page, roles/permissions, multi-language UI, payments/licences, history/comparison of analyses across semesters, multi-module batch upload, OCR of scanned PDFs, fine-tuned ML models.

---

## 2. Tech Stack

| Layer | Choice | Notes |
|---|---|---|
| Frontend | **React (latest stable) + TypeScript (`.tsx` / `.ts` only, no `.jsx`)**, Vite, **MUI**, React Router, TanStack Query, Axios | Built **last** (Phase 11+). |
| Backend | **FastAPI (latest stable)**, Python 3.12+, Pydantic v2, SQLAlchemy 2.x + Alembic, Uvicorn | Swagger UI at `/docs`, ReDoc at `/redoc`. |
| DB | PostgreSQL (SQLite allowed in local dev) | |
| Cache / limiter | **Redis** | Rate limiting (and optional token deny-list). |
| Auth | Password hashing (**argon2** via `argon2-cffi`, or bcrypt), **JWT access + refresh tokens** | See §6. |
| AI / NLP | `pymupdf` (PDF text), `rapidfuzz` (fuzzy matching), `flashtext` or regex (alias matching), optional `sentence-transformers` (multilingual embeddings) | Rule/taxonomy-based first, embeddings optional. |
| Scraping | `httpx` + `beautifulsoup4`, `playwright` only if a site needs JS | Respect `robots.txt` and site terms. |
| PDF report | WeasyPrint (HTML → PDF) or ReportLab; charts via `matplotlib` | |
| Packaging | Docker Compose (api, db, redis, web) | Phase 15. |

> "Latest version" rule for the agent: install the latest **stable** release at implementation time and **pin exact versions** in `requirements.txt` / `package.json`.

---

## 3. Architecture

```
React (MUI)  ──HTTPS/JSON──▶  FastAPI  ──▶  PostgreSQL
                                 │
                                 ├──▶  Redis (rate limit)
                                 ├──▶  Background worker (analysis pipeline)
                                 │         └─ app/ai/* (extraction, matching, gap)
                                 └──▶  Storage (uploads/, reports/)
```

- Analysis runs **asynchronously**: the API returns immediately with an `analysis_id`; the frontend polls the status.
- MVP worker: FastAPI `BackgroundTasks`. Keep the pipeline behind a single function `run_analysis(analysis_id)` so it can later move to RQ/ARQ/Celery without changes.

---

## 4. Repository Structure

```
skillmapper/
├── backend/
│   ├── app/
│   │   ├── main.py                    # app factory, routers, middleware, swagger metadata
│   │   ├── core/
│   │   │   ├── config.py              # pydantic-settings, env vars
│   │   │   ├── security.py            # hashing, JWT create/verify
│   │   │   ├── rate_limit.py          # Redis limiter setup
│   │   │   └── logging.py
│   │   ├── db/
│   │   │   ├── session.py
│   │   │   ├── base.py
│   │   │   └── migrations/            # Alembic
│   │   ├── models/                    # SQLAlchemy models (user, refresh_token, analysis, job_ad, ...)
│   │   ├── schemas/                   # Pydantic request/response models
│   │   ├── api/
│   │   │   ├── deps.py                # get_db, get_current_user
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── analyses.py
│   │   │       ├── reports.py
│   │   │       └── health.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── analysis_service.py    # orchestration, state machine, concurrency lock
│   │   │   └── report_service.py      # PDF report
│   │   ├── ai/                        # <<< AI model, split by responsibility
│   │   │   ├── pdf_reader.py          # PDF → clean text
│   │   │   ├── text_normalizer.py     # lowercase, accents, tokens, French stopwords
│   │   │   ├── taxonomy.py            # load/validate skills taxonomy per field
│   │   │   ├── skill_extractor.py     # text → set of canonical skills (+ evidence)
│   │   │   ├── market_demand.py       # job ads → demand score per skill
│   │   │   ├── gap_analyzer.py        # syllabus skills vs demand → gap result
│   │   │   ├── recommender.py         # missing/outdated → recommendations (French text)
│   │   │   ├── embeddings.py          # OPTIONAL semantic matching
│   │   │   └── pipeline.py            # chains all steps, returns AnalysisResult
│   │   ├── scraping/
│   │   │   ├── base.py                # abstract Scraper, rate-limited, robots-aware
│   │   │   ├── emploitic.py           # first source (verify ToS before use)
│   │   │   ├── importer.py            # CSV/JSON → job_ads table
│   │   │   └── cli.py                 # `python -m app.scraping.cli run --field it`
│   │   └── utils/
│   ├── data/
│   │   └── fields/
│   │       └── it/
│   │           ├── skills.json        # taxonomy + aliases
│   │           ├── job_ads_seed.csv   # fallback dataset
│   │           └── config.json        # field-specific parameters (top-N, thresholds)
│   ├── tests/
│   ├── requirements.txt
│   ├── alembic.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── app/ (router.tsx, providers.tsx, theme.ts)
│   │   ├── api/ (client.ts, auth.ts, analyses.ts)
│   │   ├── features/ (auth/, analysis/, results/)
│   │   ├── components/
│   │   ├── i18n/fr.ts                 # all French strings
│   │   └── types/
│   ├── tsconfig.json
│   └── package.json
├── docker-compose.yml
└── README.md
```

**Rules for the agent:** one responsibility per file; no business logic in routers; no AI logic outside `app/ai/`; every public function typed and documented with a docstring.

---

## 5. Data Model

**users** — `id (uuid)`, `email (unique)`, `password_hash`, `full_name`, `is_active`, `created_at`

**refresh_tokens** — `id`, `user_id`, `token_hash`, `expires_at`, `revoked_at`, `replaced_by`, `created_at`

**analyses**
- `id (uuid)`, `user_id`
- Form data: `institution_name`, `department`, `module_name`, `academic_year`, `field` (`it`)
- File: `original_filename`, `stored_path`, `file_size`
- State: `status` (`queued | processing | done | failed`), `error_code`, `error_message`, `progress` (0–100), `current_step`
- Result: `result_json` (JSON, see §8.6), `report_path`
- Timestamps: `created_at`, `started_at`, `finished_at`

**job_ads** — `id`, `field`, `source`, `title`, `company`, `location`, `published_at`, `url`, `description`, `scraped_at`, `content_hash` (unique, dedup)

**skills (optional table; JSON files are the source of truth in MVP)**

---

## 6. Authentication & Security

- **Seeded admin users** (no registration page): created with a CLI command `python -m app.cli create-user`.
- **Password hashing:** argon2id (or bcrypt cost ≥ 12). Never store or log plain passwords.
- **Access token:** JWT, short-lived (15 min), claims: `sub`, `exp`, `iat`, `type=access`.
- **Refresh token:** JWT or opaque random string, long-lived (7 days), **stored hashed in DB**, **rotated on every use**; reuse of a revoked token revokes the whole chain.
- **Transport:** refresh token in an **httpOnly, Secure, SameSite=Strict cookie**; access token returned in the response body and kept **in memory** on the frontend (not localStorage).
- **Logout:** revokes the current refresh token.
- **Rate limiting (Redis):**
  - `POST /auth/login`: 5 requests/min per IP + 10/hour per email.
  - `POST /auth/refresh`: 30/min per IP.
  - `POST /analyses`: 3/min and 20/day per user.
  - Other endpoints: 60/min per user.
  - Responses: `429` with `Retry-After` header and a French error message.
- **Upload validation:** `Content-Type` and magic bytes must be PDF, max size **10 MB**, max **30 pages**, filename sanitized, stored under a random UUID name.
- **Other:** CORS restricted to the frontend origin, security headers, secrets only via env vars, consistent error format (§7.1).

---

## 7. API Specification (`/api/v1`)

Swagger/OpenAPI must be complete: tags, summaries, request/response models, example payloads, documented error responses (400, 401, 409, 413, 415, 422, 429), and the Bearer security scheme usable via the "Authorize" button.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | no | Liveness (+ db/redis check). |
| POST | `/auth/login` | no | Email + password → access token + refresh cookie. |
| POST | `/auth/refresh` | cookie | Rotate refresh token, return new access token. |
| POST | `/auth/logout` | cookie | Revoke refresh token. |
| GET | `/auth/me` | yes | Current user. |
| POST | `/analyses` | yes | `multipart/form-data`: form fields + PDF. Creates and starts analysis. Returns `202` + `{id, status}`. |
| GET | `/analyses/{id}` | yes | Status, progress, current step, error if failed. |
| GET | `/analyses/{id}/result` | yes | Full result JSON (only when `done`, else `409`). |
| GET | `/analyses/{id}/report` | yes | Download the PDF report (`application/pdf`). |
| GET | `/analyses/active` | yes | The user's currently running analysis, if any (lets the UI restore state after refresh). |

### 7.1 Error format
```json
{ "error": { "code": "ANALYSIS_ALREADY_RUNNING", "message": "Une analyse est déjà en cours.", "details": null } }
```

### 7.2 Concurrency rule (server-side)
A user may have **only one analysis in `queued`/`processing`** at a time. A second `POST /analyses` returns `409 ANALYSIS_ALREADY_RUNNING`. This is enforced in the backend (DB check inside a transaction, or Redis lock) **in addition to** the UI disabling the buttons.

### 7.3 Analysis state machine
`queued → processing → done` or `processing → failed`. A watchdog marks analyses stuck in `processing` for more than 5 minutes as `failed` (`TIMEOUT`). Failure codes: `INVALID_PDF`, `EMPTY_TEXT`, `NO_SKILLS_FOUND`, `NO_MARKET_DATA`, `TIMEOUT`, `INTERNAL_ERROR`.

---

## 8. AI Engine Specification (`app/ai/`)

Design goal: **simple, explainable, testable**. No model training in the MVP.

### 8.1 `pdf_reader.py`
- Extract text per page with PyMuPDF; join pages; remove headers/footers repeated on most pages, page numbers, hyphenation line breaks.
- If extracted text is < 200 characters → raise `EMPTY_TEXT` (likely scanned PDF; OCR out of scope).

### 8.2 `text_normalizer.py`
- Lowercase, unicode normalize (NFKC), remove accents (for matching only), collapse whitespace, keep tokens like `c++`, `c#`, `node.js`, `.net`.
- French stopword list; optional lemmatization (spaCy `fr_core_news_sm`) kept behind a flag.

### 8.3 `taxonomy.py` and `data/fields/<field>/skills.json`
```json
{
  "field": "it",
  "version": "1.0",
  "skills": [
    {
      "id": "sql",
      "canonical": "SQL",
      "category": "Bases de données",
      "aliases": ["sql", "langage sql", "requêtes sql", "postgresql", "mysql", "sql server"],
      "type": "technology"
    }
  ]
}
```
- Categories (IT): Langages de programmation, Web (front/back), Bases de données, DevOps & Cloud, Réseaux & Sécurité, IA & Data, Génie logiciel & méthodes, Systèmes d'exploitation, Outils.
- Loader validates the schema and builds a fast alias → skill index.

### 8.4 `skill_extractor.py`
1. **Exact/alias match** on normalized text with word boundaries (`flashtext` or compiled regex).
2. **Fuzzy match** (`rapidfuzz`, threshold ≥ 90) only for tokens of length ≥ 5, to catch typos.
3. **Optional semantic match** (`embeddings.py`, multilingual MiniLM) for conceptual terms ("conteneurisation" → Docker). Disabled by default; enabled via `field config`.
4. Output per skill: `{skill_id, canonical, category, count, evidence: [short snippets]}`.
- Same extractor is used for the syllabus **and** for job ads (guarantees comparable vocabulary).

### 8.5 `market_demand.py` and `gap_analyzer.py`
- **Demand score** for skill *s*: `demand(s) = (number of ads mentioning s) / (total ads)`, in `[0,1]`.
- Keep the **top-N** skills by demand (default N = 30, from `config.json`) → set `D`.
- Syllabus skills set `S`.
- **Covered** = `D ∩ S`; **Missing** = `D \ S`; **Possibly outdated** = skills in `S` with `demand < 0.05` (configurable).
- **Gap rate (weighted)**:

```
gap_rate = 1 − ( Σ demand(s) for s in D ∩ S ) / ( Σ demand(s) for s in D )
coverage_rate = 1 − gap_rate
```
- Severity labels on missing skills: `critique` (demand ≥ 0.5), `important` (0.25–0.5), `souhaitable` (< 0.25).
- Minimum market data: at least **30 ads** for the field, else `NO_MARKET_DATA`.

### 8.6 `recommender.py` and result schema
Rule-based French recommendations (templates), e.g. *"Intégrer Docker (demandé dans 62 % des offres) dans le module, par exemple via un TP de conteneurisation."*

```json
{
  "meta": { "field": "it", "module_name": "...", "ads_count": 87, "taxonomy_version": "1.0", "generated_at": "..." },
  "summary": { "gap_rate": 0.41, "coverage_rate": 0.59, "syllabus_skills_count": 18, "top_n": 30 },
  "covered": [{ "skill": "SQL", "category": "Bases de données", "demand": 0.71 }],
  "missing": [{ "skill": "Docker", "category": "DevOps & Cloud", "demand": 0.62, "severity": "critique" }],
  "outdated": [{ "skill": "...", "demand": 0.02 }],
  "by_category": [{ "category": "Web", "coverage": 0.45 }],
  "recommendations": ["..."]
}
```

### 8.7 `pipeline.py`
`run(pdf_path, field) → AnalysisResult`; reports `progress` and `current_step` via a callback: *Lecture du PDF (10%) → Extraction des compétences (40%) → Analyse du marché (65%) → Calcul de l'écart (85%) → Génération du rapport (100%)*.

---

## 9. Datasets

| Dataset | Source | Content |
|---|---|---|
| **IT skills taxonomy** | Based on the **ESCO** skills classification (free, French labels available), filtered to IT, plus a curated alias list for tools/frameworks common in Algerian job ads | `skills.json`, 150–250 skills |
| **Job ads (seed)** | Hand-collected ads + scraper output, junior developer profiles, Algeria first | `job_ads_seed.csv`, **60–100 ads**, columns: `source,title,company,location,published_at,url,description` |
| **Test syllabi** | 2–3 real French module syllabi (e.g. Algorithmique, Bases de données, Développement web) | PDFs in `tests/fixtures/` |

The dataset and taxonomy will be **provided by Claude in a dedicated phase (Phase 4)**; the team reviews and completes them.

**Demo rule:** the MVP demo uses a **frozen snapshot** of ads stored in the database; live scraping is run beforehand via the CLI, never during the demo.

---

## 10. Scraping Module

- CLI: `python -m app.scraping.cli run --source emploitic --field it --max-pages 5`.
- Polite scraping: `robots.txt` check, 2–5 s delay, descriptive User-Agent, retries with backoff, no login-walled content.
- Dedup via `content_hash`; store raw description text only (no personal data).
- Every scraper implements `base.Scraper.fetch() → Iterable[JobAdDTO]` so new sources/fields plug in easily.
- Terms of use of each site must be checked by the team and documented in `README`; if a source disallows scraping, use the manual CSV importer.

---

## 11. Frontend Specification (built last)

**Stack:** React latest, TypeScript strict (`.tsx` only), MUI, React Router, TanStack Query, Axios with an interceptor that refreshes the access token once on `401`. All text lives in `i18n/fr.ts`.

### 11.1 Routes
- `/login` — public.
- `/` — Dashboard (protected).
- `/analyses/:id/resultat` — Results (protected).

### 11.2 Login page
- Fields: email, password; validation messages in French.
- **The "Se connecter" button is disabled and shows a loading state while the request is in progress.**
- Errors: invalid credentials, too many attempts (`429`, show remaining wait time).

### 11.3 Dashboard page (single simple interface)
- Header: app name, logged-in user, logout.
- **Form:** Établissement (institution name), Département, Nom du module, Année universitaire, Domaine (fixed: "Informatique", disabled; economy later), PDF upload (drag & drop or button; shows file name and size; client-side checks: PDF only, ≤ 10 MB).
- Button **"Lancer l'analyse"**.
- **Anti-duplicate behaviour (mandatory):**
  - While the upload/request is in flight → the file input, form fields and "Lancer l'analyse" button are **disabled**.
  - While the analysis status is `queued`/`processing` → everything stays disabled; a progress bar + current step label are shown.
  - On `failed` → controls are re-enabled, a French error message is shown with a "Réessayer" action.
  - On `done` → a button **"Voir les résultats"** appears; upload stays disabled until the user starts a new analysis explicitly ("Nouvelle analyse").
  - After a page refresh, the UI calls `GET /analyses/active` and restores the correct state.

### 11.4 Results page
- KPI cards: gap rate, coverage rate, number of ads analysed, number of skills found.
- Chart: coverage by category (bar chart); table of **missing skills** with demand % and severity chips; list of covered skills; outdated skills; recommendations.
- Button **"Télécharger le rapport PDF"** (disabled with spinner while downloading) and "Retour".

### 11.5 UX rules
MUI theme (palette decided in the UI phase), responsive layout, loading skeletons, empty and error states, accessible labels.

---

## 12. Extensibility: adding the Economy field later

- All field-specific data lives in `backend/data/fields/<field>/` (`skills.json`, `config.json`, seed ads).
- Adding economy = new folder + new scraper config + enabling `economy` in the field enum and the dashboard select. **No change** to `app/ai/*` code.
- `field` is a column on `analyses` and `job_ads` from day one.

---

## 13. Non-Functional Requirements

- Analysis of one syllabus (≤ 30 pages) completes in **< 60 s** on a standard laptop.
- Unit-test coverage ≥ 70 % on `app/ai/` and `app/core/security.py`.
- Structured logging, no sensitive data in logs.
- Reproducible setup: `docker compose up` starts the full stack.
- Privacy: uploaded files are deleted after N days (configurable) and never shared.

---

## 14. Development Phases

Each phase is **short and independently reviewable**, given to the AI agent with this spec. A phase is finished only when its **acceptance criteria** pass. The UI starts at Phase 11.

### Phase 0 — Repository & tooling
- Create the monorepo structure (§4), `.env.example`, linting/formatting (ruff, black, mypy; ESLint/Prettier later), pre-commit, README skeleton.
- **Done when:** repo clones and installs cleanly; CI-style lint command passes.

### Phase 1 — Backend core
- FastAPI app factory, `pydantic-settings`, DB session, Alembic, base models, `/health`, standard error handler, Swagger metadata.
- **Done when:** `/docs` loads; `/health` checks DB and Redis; first migration applies.

### Phase 2 — Authentication
- `users`, `refresh_tokens`; argon2 hashing; login/refresh/logout/me; token rotation with reuse detection; httpOnly refresh cookie; `create-user` CLI.
- **Done when:** tests cover valid login, wrong password, expired token, rotation, reuse detection, logout; Swagger "Authorize" works.

### Phase 3 — Rate limiting (Redis)
- Limiter middleware/dependencies with the limits in §6; `429` + `Retry-After`; French messages.
- **Done when:** tests prove limits trigger per IP/user and reset after the window.

### Phase 4 — Taxonomy & datasets
- Define `skills.json` schema + loader/validator; produce IT taxonomy (ESCO-based + aliases), `config.json`, `job_ads_seed.csv` (60–100 ads), 2–3 test syllabi.
- **Done when:** validator passes; `importer` loads seed ads into DB; dataset stats printed (ads count, top skills).

### Phase 5 — AI: PDF reading & normalization
- `pdf_reader.py`, `text_normalizer.py` with tests on fixture PDFs.
- **Done when:** clean French text extracted; scanned/empty PDF raises `EMPTY_TEXT`.

### Phase 6 — AI: skill extraction
- `skill_extractor.py` (alias + fuzzy), evidence snippets; optional `embeddings.py` behind a flag.
- **Done when:** on fixture syllabi, precision/recall on a small hand-labelled set is reported (target ≥ 0.8 precision on exact-alias matches).

### Phase 7 — AI: market demand & gap analysis
- `market_demand.py`, `gap_analyzer.py`, `recommender.py`, `pipeline.py` with progress callback; result JSON (§8.6).
- **Done when:** a CLI `python -m app.ai.pipeline <pdf> --field it` prints a valid result; unit tests on gap formula with hand-computed examples.

### Phase 8 — Scraping module
- `base.py`, first scraper, importer, CLI, dedup, polite behaviour; document ToS check.
- **Done when:** CLI collects ≥ 50 ads into DB without duplicates; failures degrade gracefully to the CSV importer.
- **Status: Done**

### Phase 9 — Analysis API & processing
- `POST /analyses` (validation, storage, 202), background execution, status/progress, `/result`, `/active`, server-side concurrency lock (409), watchdog timeout.
- **Done when:** end-to-end API test: upload → poll → done → result; second concurrent upload returns `409`; invalid files rejected with proper codes.

### Phase 10 — PDF report
- **Status: Done**
- `report_service.py` (HTML template in French + charts) and `/analyses/{id}/report`.
- **Done when:** generated PDF contains institution info, KPIs, charts, missing-skills table, recommendations; opens correctly.

### Phase 11 — Frontend foundation
- Vite + React + TypeScript strict, MUI provider/theme, router, Axios client with refresh interceptor, auth context (token in memory), `i18n/fr.ts`, protected routes.
- **Done when:** app builds with zero TS errors; protected route redirects to `/login`; silent refresh works.

### Phase 12 — Login page
- Form, validation, disabled/loading login button, error and `429` handling.
- **Done when:** login/logout flow works against the real API.

### Phase 13 — Dashboard (form + upload + progress)
- Form, upload component, client checks, **disable logic of §11.3**, polling with TanStack Query, restore state via `/analyses/active`, failure and retry states.
- **Done when:** double-click or second upload during processing is impossible; refresh mid-analysis restores the progress view.

### Phase 14 — Results page & report download
- KPIs, charts, tables, chips, recommendations, PDF download with loading state.
- **Done when:** results match the API JSON; PDF downloads correctly.

### Phase 15 — Hardening & delivery
- Docker Compose, README (setup, env, scraping, demo script), error/empty states pass, security review checklist, demo data snapshot, final test run.
- **Done when:** fresh machine → `docker compose up` → login → analysis → result → PDF works.

---

## 15. Instructions for the AI Coding Agent (apply to every phase)

1. Read this spec fully; implement **only the current phase**.
2. Respect the folder structure and file responsibilities (§4, §8).
3. Type everything (Python type hints, TS strict); no `any`, no `.jsx`.
4. Write tests with the code; list what was tested at the end.
5. Do not add libraries beyond §2 without justification.
6. Keep functions small and documented; no hard-coded secrets or magic numbers (use config).
7. End each phase with: summary of changes, how to run/verify, and known limitations.
8. Never break previous phases' tests.

---

## 16. Open Points to Confirm

1. Exact info fields on the dashboard (current assumption: institution, department, module, academic year, field).
2. Hashing choice (argon2 vs bcrypt) and whether refresh token is cookie-based (recommended) or body-based.
3. Which job site is the first scraping target after the ToS check.
4. Retention period of uploaded PDFs.
5. UI palette and logo (decided in Phase 11).
