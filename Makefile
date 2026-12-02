ifeq ($(OS),Windows_NT)
VENV_PYTHON = backend\.venv\Scripts\python.exe
VENV_RUFF = backend\.venv\Scripts\ruff.exe
VENV_BLACK = backend\.venv\Scripts\black.exe
VENV_MYPY = backend\.venv\Scripts\mypy.exe
VENV_PYTEST = backend\.venv\Scripts\pytest.exe
VENV_PRE_COMMIT = backend\.venv\Scripts\pre-commit.exe
else
VENV_RUFF = backend/.venv/bin/ruff
VENV_BLACK = backend/.venv/bin/black
VENV_MYPY = backend/.venv/bin/mypy
VENV_PYTEST = backend/.venv/bin/pytest
VENV_PRE_COMMIT = backend/.venv/bin/pre-commit
VENV_PYTHON = backend/.venv/bin/python
endif

.PHONY: setup lint format typecheck test check migrate migration downgrade run create-user check-db check-redis validate-data import-seed stats read-pdf extract evaluate analyze fe-install fe-dev fe-check

setup:
	python -m venv backend/.venv
	$(VENV_PYTHON) -m pip install --upgrade pip
	$(VENV_PYTHON) -m pip install -r backend/requirements.txt
	$(VENV_PYTHON) -m pip install -r backend/requirements-dev.txt
	$(VENV_PRE_COMMIT) install

lint:
	cd backend && $(abspath $(VENV_RUFF)) check app tests
	cd backend && $(abspath $(VENV_BLACK)) --check app tests

format:
	cd backend && $(abspath $(VENV_RUFF)) check --fix app tests
	cd backend && $(abspath $(VENV_BLACK)) app tests

typecheck:
	cd backend && $(abspath $(VENV_MYPY)) app

test:
	cd backend && $(abspath $(VENV_PYTEST))

check: lint typecheck test

migrate:
	cd backend && $(abspath $(VENV_PYTHON)) -m alembic upgrade head

migration:
	cd backend && $(abspath $(VENV_PYTHON)) -m alembic revision --autogenerate -m "$(m)"

downgrade:
	cd backend && $(abspath $(VENV_PYTHON)) -m alembic downgrade -1

run:
	cd backend && $(abspath $(VENV_PYTHON)) -m uvicorn app.main:app --reload --port 8000

create-user:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.cli create-user --institution-name "$(INSTITUTION_NAME)"

check-db:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.cli check-db

check-redis:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.cli check-redis

validate-data:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.scraping.cli validate-taxonomy --field it

import-seed:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.scraping.cli import-csv --field it --file data/fields/it/job_ads_seed.csv

stats:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.scraping.cli stats --field it

read-pdf:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.ai.pdf_reader "$(f)" --field it

extract:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.ai.skill_extractor extract "$(f)" --field it

evaluate:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.ai.skill_extractor evaluate --field it

analyze:
	cd backend && $(abspath $(VENV_PYTHON)) -m app.ai.pipeline "$(f)" --field it --ads csv

# ---------------------------------------------------------------------------
# Frontend shortcuts (wraps npm run ... in frontend/)
# Plain npm run commands are listed in frontend/package.json.
# ---------------------------------------------------------------------------

fe-install:
	cd frontend && npm ci

fe-dev:
	cd frontend && npm run dev

fe-check:
	cd frontend && npm run check
