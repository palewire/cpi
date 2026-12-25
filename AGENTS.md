# Agent Guide

## Project

`cpi` is a Python library and command-line tool for looking up U.S. Bureau of Labor Statistics Consumer Price Index values and adjusting dollar amounts for inflation. It reads data from a local SQLite database built from BLS tables. The `inflate` command is exposed through `cpi.cli:inflate`.

## Setup and checks

- Python 3.11 through 3.14 are supported. The development environment defaults to Python 3.14, configured in `.python-version`.
- Install the exact locked development environment with `make bootstrap`. In a linked worktree it also links a shared `.env`, if one exists, and writes an ignored `.env.worktree` with local settings (see `scripts/worktree_bootstrap.py`). Re-running it is safe.
- If your shell sets `UV_ENV_FILE=.env` but a fresh worktree has no `.env`, plain `uv run` stops with "No environment file found". The `make` targets handle this; for other commands use `make run ARGS="..."`. Never create or copy a `.env` just to silence the error.
- Use `make check` for Ruff lint/format, ty, Deptry, Zizmor, and the suppression check; `make test` for the pytest suite; and `make verify` for checks, tests, package build validation, and the strict docs build.
- Tests that call the real BLS website are marked `live`. They are skipped by default and run with `make test-live` or the manual Live tests workflow. Importing `cpi` for the first time still downloads the BLS data when `cpi/cpi.db` is missing, so the regular tests need network access once.
- Do not add `# noqa`, `# ty: ignore`, or `# type: ignore` comments to make a check pass. Fix the code first. If a suppression is truly needed, give the rule and a reason and get reviewer agreement; `scripts/suppression_baseline.json` tracks them. Per-file ignores in `pyproject.toml` need a reason too.
- Write Google-style docstrings for every function, including private ones, listing `Args`, `Returns` and `Raises`. The `inflate` command takes its `--help` text from the decorator in `cpi/cli.py`, not the docstring.
- Use `make format` only when formatting source changes is intended. `make hooks` runs all pre-commit hooks and may modify files.
- Keep Ruff pinned in `pyproject.toml`, `.pre-commit-config.yaml`, and CI aligned. Upgrade it deliberately and review any newly reported findings rather than letting CI select an unpinned release.

## Data updates

- `make update` runs the BLS downloader, executes `notebooks/analysis.ipynb` in place, and regenerates `sample.py` outputs. It needs network access and may take several minutes.
- The database at `cpi/cpi.db` is ignored by Git. Do not delete or overwrite it unless the user specifically asks for a local data rebuild.
- Monthly refreshes may require updating constants near the top of `tests/test_input.py`. Follow `.github/skills/monthly-cpi-data-update/SKILL.md` for the full workflow and checks.
- Review generated changes under `data/` and `notebooks/`; do not include unrelated notebook edits, caches, SQLite databases, coverage files, or build artifacts.

## Agent and worktree safety

- Start new work from the remote `main`: `git fetch origin main`, then `git worktree add -b my-branch ../cpi-my-branch origin/main`, then `make bootstrap` there. Never branch from a stale local `main`.
- Edit only the current checkout. Do not modify the primary checkout or sibling worktrees.
- Avoid broad clean, reset, or delete operations. Do not stop services that may be shared with another checkout or agent.
- Do not run `git stash`, `git reset`, `git clean`, or `git checkout -- .` in a checkout another session may use. Make a temporary WIP commit instead.
- After a pull request merges, remove its worktree and local branch. `make prune-worktrees` lists the ones that are safe to remove.
- Agent skills live in `.github/skills/`. `make link-skills` (part of `make bootstrap`) links `.claude/skills` to that folder.
- Coordinate ownership of shared files such as lockfiles, generated data, notebooks, and snapshots before parallel work.
- Do not hand-edit generated data or notebook outputs; use the documented generator commands.

## Packaging and releases

- Package metadata lives in `pyproject.toml`; versions come from Git tags through `setuptools-scm`.
- `make build` creates and checks source and wheel distributions. Keep package metadata, dependencies, the CLI entry point, and compatibility classifiers aligned.
- Pushing a `vMAJOR.MINOR.PATCH` tag starts the release workflow and may publish the package through PyPI Trusted Publishing. The GitHub workflow must be configured as a trusted publisher for the `cpi` project. Creating or moving tags, publishing releases, or changing deployment settings requires explicit user authorization. Do not report a release as published until its workflow completes successfully.

## Change guidelines

- Keep implementation, tests, packaging, and documentation aligned.
- Add tests for new behavior when appropriate.
- Do not commit local databases, caches, `.venv`, coverage data, or build artifacts.
