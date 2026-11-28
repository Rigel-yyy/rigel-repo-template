# rigel-repo-template

Instructions for coding agents working in this repository. Claude Code loads this file through `CLAUDE.md`; other harnesses read it directly.

## What this repo is

`rigel-repo-template` is a public Copier repository template for personal agent-native repositories (Python primary, optional TypeScript `web/` stack) plus centralized GitHub Actions reusable workflows.

## Layout

- `copier.yml` and `template/`: Copier questions and renderable target files (`_subdirectory: template`).
- `checks/`: stdlib-only Python checkers (`pr_check.py`, `docs_check.py`) consumed by CI and tests.
- `.github/workflows/`: `reusable-pr-check.yml` (public `workflow_call` consumed by downstream repos), `pr-check.yml` (local dogfood), and `ci.yml`.
- `tests/{unit,integration}/`: unit tests for checkers/workflows and Copier render/update/adopt integration tests.
- `docs/superpowers/{specs,plans}/`: historical design specs and implementation plans (dead records; never link from living docs).

## Hard rules

1. `checks/pr_check.py` and `checks/docs_check.py` use Python 3.12 standard library only.
2. `template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py` must stay byte-identical to `checks/docs_check.py` as a regular file (no symlinks).
3. Every seed file in `template/` must appear in `_skip_if_exists` in `copier.yml` so brownfield adoption never overwrites existing repository files.
4. Any semantic schema change to `.github/PULL_REQUEST_TEMPLATE.md` or `.github/ISSUE_TEMPLATE/issue.md` must bump its watermark (`pr tpl:vN` / `issue tpl:vN`) and stay synced with `template/.github/`.
5. Every lint or type exemption outside `tests/` carries a `CONTRACT(<name>):` or `WORKAROUND(<topic>):` comment explaining the guard and non-imitation rule.

## Commands

- `just setup` -> sync `uv` workspace from `uv.lock`
- `just check` -> `ruff check`, `ruff format --check`, `ty check`, and unit tests
- `just test` -> `just check` plus Copier render/update/adopt integration tests
- `just sync-labels` -> idempotently sync `.github/labels.json` to GitHub

## Further reading

- Collaboration norms, wording contract, and label taxonomy: [CONTRIBUTING.md](CONTRIBUTING.md)
- Ratified terminology: [CONTEXT.md](CONTEXT.md)
- Human quickstart and lifecycle guide: [README.md](README.md)
