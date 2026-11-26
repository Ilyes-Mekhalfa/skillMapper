ifeq ($(OS),Windows_NT)
VENV_PYTHON = backend\.venv\Scripts\python.exe
VENV_RUFF = backend\.venv\Scripts\ruff.exe
VENV_BLACK = backend\.venv\Scripts\black.exe
VENV_MYPY = backend\.venv\Scripts\mypy.exe
VENV_PYTEST = backend\.venv\Scripts\pytest.exe
VENV_PRE_COMMIT = backend\.venv\Scripts\pre-commit.exe
else
VENV_PYTHON = backend/.venv/bin/python
VENV_RUFF = backend/.venv/bin/ruff
VENV_BLACK = backend/.venv/bin/black
VENV_MYPY = backend/.venv/bin/mypy
VENV_PYTEST = backend/.venv/bin/pytest
VENV_PRE_COMMIT = backend/.venv/bin/pre-commit
endif

.PHONY: setup lint format typecheck test check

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
