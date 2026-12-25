.DEFAULT_GOAL := help

UV ?= uv
UV_PYTHON ?=
PYTHON ?= python3
PACKAGE ?= cpi
COVERAGE_FAIL_UNDER ?= 80
TEST_ARGS ?=
# uv stops with "No environment file found" when UV_ENV_FILE names a file that
# does not exist (common in a fresh worktree). Skip dotenv loading only when the
# file uv would read is missing; a file that exists is always used.
ENV_FILE := $(or $(UV_ENV_FILE),.env)
# Escape spaces so wildcard treats a path with spaces as one filename.
EMPTY :=
SPACE := $(EMPTY) $(EMPTY)
ENV_FILE_ESCAPED := $(subst $(SPACE),\$(SPACE),$(ENV_FILE))
RUN = $(if $(UV_PYTHON),UV_PYTHON=$(UV_PYTHON)) $(UV) run $(if $(wildcard $(ENV_FILE_ESCAPED)),,--no-env-file)

.PHONY: all help bootstrap prune-worktrees run install install-all install-dev install-test install-docs check verify diff-check lint format-check format fix type-check dependency-check workflow-check manifest-check test test-serial test-parallel coverage build package-check package-verify docs docs-check linkcheck build-docs serve-docs hooks clean suppression-check link-skills test-live update

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*## "}; /^[a-zA-Z0-9_-]+:.*## / {printf "%-18s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

bootstrap: ## Prepare this checkout and install locked dependencies
	$(PYTHON) scripts/worktree_bootstrap.py --uv "$(UV)"
	$(MAKE) link-skills

link-skills: ## Link .claude/skills to .github/skills so Claude Code finds the project skills
	@if [ -e .claude/skills ] && [ ! -L .claude/skills ]; then \
		echo ".claude/skills is a real folder, not a link. Move it aside first (keep any skills you wrote there), then run make link-skills again." >&2; \
		exit 1; \
	fi
	mkdir -p .claude
	ln -sfn ../.github/skills .claude/skills

prune-worktrees: ## List finished worktrees that are safe to remove (ARGS=--apply removes them)
	$(PYTHON) scripts/worktree_prune.py $(ARGS)

run: ## Run any command in the project environment, for example: make run ARGS="pytest -x"
	$(RUN) $(ARGS)

install: install-all ## Install all development dependencies

install-all: ## Install every optional dependency group
	$(UV) sync --all-groups --locked

install-dev: ## Install dependencies for static checks
	$(UV) sync --group dev --locked

install-test: ## Install dependencies for tests
	$(UV) sync --group test --locked $(if $(UV_PYTHON),--python $(UV_PYTHON))

install-docs: ## Install dependencies for documentation
	$(UV) sync --group docs --locked

all: verify ## Run the complete verification suite

check: diff-check lint format-check type-check dependency-check workflow-check suppression-check ## Run fast, non-mutating code checks

verify: check test manifest-check build docs-check ## Run all local CI checks

diff-check: ## Check the diff for whitespace errors
	git diff --check

lint: ## Check code with Ruff
	$(RUN) ruff check

format-check: ## Check formatting with Ruff
	$(RUN) ruff format --check

format: ## Format code with Ruff
	$(RUN) ruff format

fix: ## Apply Ruff lint fixes and formatting
	$(RUN) ruff check --fix
	$(RUN) ruff format

type-check: ## Check static types with ty
	$(RUN) ty check

dependency-check: ## Check dependency declarations with Deptry
	$(RUN) deptry cpi --known-first-party cpi

workflow-check: ## Audit GitHub Actions workflows with Zizmor
	$(RUN) zizmor .github/workflows

suppression-check: ## Fail if lint or type-check suppressions grew past the baseline
	$(RUN) python scripts/check_suppression_inventory.py

manifest-check: ## Check source distribution contents
	$(RUN) check-manifest

cpi/cpi.db: ## Download the BLS data once, so parallel test workers do not each download it
	$(RUN) python -c 'import cpi'

test: cpi/cpi.db ## Run the test suite in parallel with coverage (skips live tests)
	$(RUN) pytest -n auto --cov=cpi --cov-report term-missing $(TEST_ARGS)

test-live: cpi/cpi.db ## Run tests that call the real BLS website (slow, needs network)
	$(RUN) pytest -m live $(TEST_ARGS)

update: ## Refresh BLS data and regenerate the notebook and sample outputs
	$(RUN) python -m cpi.download
	$(RUN) jupyter execute --inplace notebooks/analysis.ipynb
	$(RUN) python sample.py

test-serial: cpi/cpi.db ## Run tests without parallel workers
	$(RUN) pytest $(TEST_ARGS)

test-parallel: test ## Alias for test

coverage: ## Enforce coverage for PACKAGE
	@test -n "$(PACKAGE)" || { echo "Set PACKAGE to the library import name."; exit 2; }
	$(RUN) pytest $(TEST_ARGS) --cov="$(PACKAGE)" --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under="$(COVERAGE_FAIL_UNDER)"

build: ## Build source and wheel distributions
	rm -rf dist
	test -f cpi/cpi.db
	$(UV) build --sdist --wheel
	$(RUN) twine check dist/*
	$(RUN) check-wheel-contents dist/*.whl

package-check: ## Build, install, and import PACKAGE in an isolated environment
	@test -n "$(PACKAGE)" || { echo "Set PACKAGE to the library import name."; exit 2; }
	@temp_dir=$$(mktemp -d); trap 'rm -rf "$$temp_dir"' EXIT; \
	$(UV) build --wheel --out-dir "$$temp_dir/dist"; \
	$(RUN) check-wheel-contents "$$temp_dir"/dist/*.whl; \
	$(UV) venv --no-project "$$temp_dir/venv"; \
	$(UV) pip install --python "$$temp_dir/venv/bin/python" "$$temp_dir"/dist/*.whl; \
	cd "$$temp_dir" && "$$temp_dir/venv/bin/python" -c 'import importlib; importlib.import_module("$(PACKAGE)")'

package-verify: package-check coverage ## Run package import and coverage checks

docs: cpi/cpi.db ## Build HTML documentation
	$(RUN) sphinx-build -M html docs/src docs/_build

docs-check: cpi/cpi.db ## Build documentation and fail on warnings
	$(RUN) sphinx-build -M html docs/src docs/_build -W --keep-going

linkcheck: ## Check documentation links and fail on warnings
	$(RUN) sphinx-build -M linkcheck docs/src docs/_build -W --keep-going

build-docs: docs ## Build HTML documentation

serve-docs: ## Serve documentation with live reload
	$(RUN) sphinx-autobuild -b html docs/src docs/_build/html

hooks: ## Run all pre-commit hooks (may modify files)
	$(RUN) pre-commit run --all-files

clean: ## Remove generated files and caches
	rm -rf build dist docs/_build .coverage htmlcov .pytest_cache .ruff_cache .ty
	find . -maxdepth 1 -type d -name "*.egg-info" -prune -exec rm -rf {} +
	find . -path ./.venv -prune -o -type d -name __pycache__ -prune -exec rm -rf {} +
