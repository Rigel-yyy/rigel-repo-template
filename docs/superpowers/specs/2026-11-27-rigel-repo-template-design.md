# rigel-repo-template Design Spec

**Date:** 2026-11-27
**Repository:** `Rigel-yyy/rigel-repo-template` (public; local `~/Code/personal/rigel-repo-template`)
**Companion Repository:** `.dotfiles` (`shared/claude/.claude/skills/` for cross-repo workflow skills)

## 1. Purpose and Success Criteria

`rigel-repo-template` provides a reusable, evolvable foundation for personal agent-native repositories. Even in single-owner personal projects, multiple coding agents execute work concurrently; the repository itself must therefore act as the audit surface for the human owner and the mechanical guardrail for every agent session.

A repository bootstrapped from or migrated to this template succeeds when it meets four criteria:

1. Every issue and pull request is auditable in one screen by an outcome owner, without exposing raw internal identifiers as prose or relying on agent memory of formatting rules.
2. Routing labels (`needs-triage`, `needs-design`, `mechanical`) control entry into unattended agent execution and remain human-gated.
3. Code style, structural complexity limits, static types, and test tiers are enforced mechanically by fast local commands and CI rather than prose instructions in `AGENTS.md`.
4. New projects bootstrap in under two minutes with `uvx copier copy`, existing personal repositories adopt the template non-destructively without losing existing files, and template upgrades propagate via `uvx copier update` and GitHub Reusable Workflows.

## 2. Scope and Boundaries

### 2.1 Dual-Repository Responsibility Split

The system splits cleanly between repository-local contracts and user-level workflow skills so skills are never copied into every business repository and repositories never depend on personal tooling.

| Owner | Path | Owns | Never Owns |
|---|---|---|---|
| `rigel-repo-template` | `copier.yml`, `template/` | Renderable repository contracts (templates, `CONTRIBUTING.md`, `AGENTS.md` / `CONTEXT.md` seeds, language/tooling configs, `justfile`, CI) | Personal harness hooks (Hindsight, Ears, Orca), secrets, machine-specific paths |
| `rigel-repo-template` | `.github/workflows/reusable-pr-check.yml`, `checks/` | Centralized CI enforcement logic referenced via `@v1` | Business-specific test logic |
| `.dotfiles` | `shared/claude/.claude/skills/{open-issue,pr-workflow,repo-adopt}/` | Generic multi-step agent procedures that read the target repository's templates and `CONTRIBUTING.md` at runtime | Hardcoded issue/PR schemas or repo-specific policies |

Existing first-party skills in `.dotfiles` (`grilling`, `grill-with-docs`, `domain-modeling`, `auto-inbox`, `writing-for-agents`) remain untouched and interoperate through standard repository paths.

### 2.2 Phasing

- **Phase 1 (this spec):** Build `rigel-repo-template` (Copier template with orthogonal capability flags, `reusable-pr-check.yml`, optional offline-capable `docs_check.py`, dogfooded self-governance, and automated verification suite) and add the three generic workflow skills (`open-issue`, `pr-workflow`, `repo-adopt`) to `.dotfiles`.
- **Phase 2 (deferred, out of scope here):** Generalize semantic PR preflight judging (`review-preflight` equivalent), configure automated template update PRs (Renovate Copier manager), and batch-migrate existing personal repositories.

### 2.3 Explicit Exclusions

Multi-package monorepo machinery is deliberately excluded from the template: `area:*` diff-derived labels, affected-project CI selectors, manual `docs-inventory.toml` ledgers, T2 content-to-content mesh bans, automated issue close/reopen timeline reconciliation, and IM bot dispatch. A repository that later grows into a multi-package monorepo can add those layers on top.

## 3. Template Architecture and Copier Configuration

### 3.1 Repository Layout of `rigel-repo-template`

```text
rigel-repo-template/
├── AGENTS.md                              # Dogfooded normative router for this template repo
├── CLAUDE.md                              # Single line: @AGENTS.md
├── CONTEXT.md                             # Ratified template/process vocabulary
├── CONTRIBUTING.md                        # Dogfooded collaboration norms
├── README.md                              # Human guide: copy, adopt, update, release
├── copier.yml                             # Copier questions, _subdirectory, _skip_if_exists
├── pyproject.toml                         # Dev/test environment for checks/ and template tests
├── justfile                               # setup / check / test / sync-labels
├── .pre-commit-config.yaml
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── issue.md
│   │   └── config.yml
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── labels.json
│   └── workflows/
│       ├── ci.yml                         # Tests checks/ and Copier render/update/adopt matrix
│       ├── pr-check.yml                   # Dogfoods reusable-pr-check.yml on this repo
│       └── reusable-pr-check.yml          # Public workflow_call entry consumed by downstream repos
├── checks/
│   ├── pr_check.py                        # Pure stdlib PR watermark, structure, and floor checker
│   └── docs_check.py                      # Pure stdlib 4-rule lightweight docs checker
├── template/                              # Copier _subdirectory rendered into target repos
│   ├── {{ _copier_conf.answers_file }}.jinja
│   ├── AGENTS.md.jinja
│   ├── CLAUDE.md
│   ├── CONTEXT.md.jinja
│   ├── CONTRIBUTING.md.jinja
│   ├── README.md.jinja
│   ├── .gitignore.jinja
│   ├── .pre-commit-config.yaml.jinja
│   ├── justfile.jinja
│   ├── .github/
│   │   ├── ISSUE_TEMPLATE/
│   │   │   ├── issue.md
│   │   │   └── config.yml
│   │   ├── PULL_REQUEST_TEMPLATE.md
│   │   ├── labels.json
│   │   ├── {% if use_docs_check %}scripts{% endif %}/
│   │   │   └── docs_check.py
│   │   └── workflows/
│   │       ├── ci.yml.jinja
│   │       └── pr-check.yml.jinja
│   ├── docs/
│   │   ├── adr/.gitkeep
│   │   ├── records/.gitkeep
│   │   └── superpowers/
│   │       ├── specs/.gitkeep
│   │       └── plans/.gitkeep
│   ├── {% if use_python %}pyproject.toml{% endif %}.jinja
│   ├── {% if use_python %}src{% endif %}/
│   │   └── {{ package_name }}/__init__.py.jinja
│   ├── {% if use_python %}tests{% endif %}/
│   │   ├── unit/test_smoke.py.jinja
│   │   ├── integration/.gitkeep
│   │   └── e2e/.gitkeep
│   └── {% if use_web_ts %}web{% endif %}/
│       ├── package.json.jinja
│       ├── tsconfig.json
│       ├── biome.json
│       ├── src/index.ts
│       └── tests/smoke.test.ts
├── docs/
│   ├── adr/
│   └── superpowers/
│       ├── specs/
│       └── plans/
└── tests/
    ├── unit/
    │   ├── test_pr_check.py
    │   └── test_docs_check.py
    └── integration/
        ├── test_template_render.py
        ├── test_template_update.py
        └── test_template_adopt.py
```

`checks/docs_check.py` is the canonical script. To avoid symlink portability issues on Windows checkouts, `template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py` is stored as a regular file and kept byte-identical to `checks/docs_check.py` by `tests/unit/test_docs_check.py` (`test_docs_check_sync`).

### 3.2 Orthogonal Copier Questions (`copier.yml`)

The template uses orthogonal boolean capability flags rather than mutually exclusive profiles so a pure Python project can add a TypeScript frontend later via `uvx copier update -d use_web_ts=true` without moving existing files.

| Key | Type | Default | Condition / Rule | Purpose |
|---|---|---|---|---|
| `project_name` | `str` | required | non-empty | Human-readable project title |
| `project_slug` | `str` | slugified `project_name` | `^[a-z0-9][a-z0-9-]*$` | Repository name, package dist name, directory slug |
| `description` | `str` | required | one line | Project summary for `README.md` and `pyproject.toml` |
| `github_owner` | `str` | `Rigel-yyy` | non-empty | GitHub user/org for workflow references and links |
| `use_python` | `bool` | `true` | always | Enables root Python toolchain (`uv`, `ruff`, `ty`, `pytest`) |
| `package_name` | `str` | `project_slug.replace('-', '_')` | when `use_python` | Python import package name under `src/` |
| `python_version` | `str` | `3.12` | when `use_python` | Minimum and CI Python version (`>=3.12`) |
| `use_web_ts` | `bool` | `false` | always | Enables `web/` TypeScript stack (`pnpm`, `biome`, `tsc`, `vitest`) |
| `use_docs_check` | `bool` | `false` | always | Enables 4-rule lightweight docs checker in `just check` and CI |
| `use_auto_inbox` | `bool` | `false` | always | Adds `Auto Inbox` coordinate block placeholder to `AGENTS.md` |
| `workflow_ref` | `str` | `v1` | always | Git ref used by caller `pr-check.yml` to pin `reusable-pr-check.yml` |

Copier settings:

- `_subdirectory: template`
- `_answers_file: .copier-answers.yml`
- `_min_copier_version: "9.8.0"`

### 3.3 File Ownership Matrix (Managed vs Seed)

Files are divided into two strict ownership classes matching the `truth` vs `seed` pattern.

- **Template-managed files (participate in `copier update` three-way merge):**
  `.copier-answers.yml`, `.github/ISSUE_TEMPLATE/issue.md`, `.github/ISSUE_TEMPLATE/config.yml`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/labels.json`, `.github/workflows/pr-check.yml`, `.github/workflows/ci.yml`, `.github/scripts/docs_check.py` (when `use_docs_check`), and `CONTRIBUTING.md`.
- **Seed files (`_skip_if_exists: true`; generated only if absent, never overwritten on adoption or update):**
  `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, `.gitignore`, `.pre-commit-config.yaml`, `justfile`, `pyproject.toml`, `src/**`, `tests/**`, `web/**`, and `docs/**/.gitkeep`.

## 4. Collaboration Contracts and Enforcement

### 4.1 Wording Contract and Context Layering

Every repository generated from this template separates context by delivery timing:

1. `CLAUDE.md`: strictly `@AGENTS.md` (at most one heading line). Zero duplicated instructions.
2. `AGENTS.md`: injected session router capped at `1,000` weighted units (`english_words + cjk_chars`). Holds project identity, directory map, hard invariants that linters cannot enforce, command entry points (`just setup`, `just check`, `just test`), and doc routing pointers.
3. `CONTRIBUTING.md`: consulted collaboration norm body (issue/PR workflow, wording contract, label taxonomy, `CONTRACT()` / `WORKAROUND()` comment rules, design artifact pipeline, merge policy).
4. `CONTEXT.md`: ratified domain and process vocabulary registry. Only human-approved behavior PRs register or redefine terms; touching `CONTEXT.md` triggers the PR classification floor.
5. `docs/` lifetimes:
   - `alive`: `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, and active topic docs under `docs/` outside dead prefixes.
   - `terminal`: `docs/adr/**`, `CONTEXT.md`, `.github/*TEMPLATE*.md`, `CHANGELOG.md` (citable by living docs).
   - `dead`: `docs/records/**` and `docs/superpowers/**` (matches superpowers default `docs/superpowers/{specs,plans}/` so skills need no path overrides; living docs must never link into dead paths).
6. `.ai/`: listed in `.gitignore` as a zero-authority scratchpad for temporary agent drafts and handoffs.

Prose rules carried in `CONTRIBUTING.md`:

- Issue and PR rendered bodies: Chinese, one paragraph per line (no hard column wrapping), anchored to an outcome owner using `CONTEXT.md` terms and observable behavior sentences; code identifiers and file paths stay in links or local `<details>` folds, not prose.
- Commit messages and branch names: English, Conventional Commits (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`).
- Normative docs (`AGENTS.md`, `CONTRIBUTING.md`, `CONTEXT.md`): one paragraph per line, active voice, no emoji, no AI puffery.
- Workaround and contract comments: every linter/type exemption or temporary hack carries `CONTRACT(<name>):` or `WORKAROUND(<topic>):` stating the guard, marking the pattern as not to be imitated by agents, and (for `WORKAROUND`) stating the removal condition.

### 4.2 Issue Contract (`<!-- issue tpl:v1 -->`)

`.github/ISSUE_TEMPLATE/issue.md` is the single shared issue template and carries its full authoring rules in HTML comments plus a concise model example. `.github/ISSUE_TEMPLATE/config.yml` sets `blank_issues_enabled: false`.

- First line carries watermark `<!-- issue tpl:v1 -->` verbatim.
- Three required headings: `## 议题与背景`, `## 期望结果与范围` (opens with one core example: object/contract diagram or target code for capabilities, smallest actual-vs-expected scenario for defects, Mermaid sequence/state for flows; ends with explicit exclusions and one-line behavioral acceptance), and `## 讨论与依据` (may start empty).
- Labels live in `.github/labels.json` across three orthogonal dimensions:
  - **Type (exactly one):** `bug`, `enhancement`, `question`.
  - **Routing (exactly one on open issues; human-only):** `needs-triage` (applied at filing; human removes at triage), `needs-design` (human-agent judgment path), `mechanical` (explicit human approval for unattended agent execution). Unattended execution requires dual release: `needs-triage` absent AND `mechanical` present.
  - **Resolution (none on open issues; exactly one when closed and settled):** `resolution:resolved`, `resolution:duplicate`, `resolution:invalid`, `resolution:wontfix`.
- `just sync-labels` reads `.github/labels.json` and runs `gh label create <name> --description <desc> --color <hex> --force` for each entry. It is additive and idempotent and never deletes custom repository labels.

### 4.3 Pull Request Contract (`<!-- pr tpl:v1 -->`)

`.github/PULL_REQUEST_TEMPLATE.md` is self-contained in its HTML comments and mirrors `baic-agent`'s `pr tpl:v5` audit structure adapted to single-repo personal projects:

- Watermark: `<!-- pr tpl:v1 -->` copied verbatim.
- `## 分级`: first non-comment token must be `behavior`, `mechanical`, or `docs`.
  - **Classification floor:** any diff touching `src/`, `web/src/`, `pyproject.toml`, `web/package.json`, or `CONTEXT.md` cannot self-declare `mechanical` or `docs`.
  - **Short form:** `mechanical` and `docs` PRs keep only `## 分级` and a one-line `## Capability delta` (`无行为增量`) plus optional `**Out of scope:**`.
- Full skeleton required for `behavior` PRs:
  - `## Capability delta`: observable caller-visible behavior within a ~50-line one-screen budget across unfolded sections, ending with `**Out of scope:** ...`.
  - `## Spec delta`: design decisions written as choice points (`1. 规则（舍：被拒方案）`) or `无`, with an optional local `<details><summary>设计理由</summary>` fold for rationale and implementation notes.
  - `## 锚点`: pointers to pre-existing intent documents (issue / spec / grill / ADR).
  - `## Merge Danger`: `**契约影响:**`, `**Door:** <one-way | two-way>`, `**Blast radius:** <one word>`.
  - `## 证据`: reproducible observation, inspectable invariant, or code-reading boundary (never raw test counts alone), ending with `**最没把握的：** <one sentence>`.
- PRs open as drafts and merge by **squash** to keep `main` linear.

### 4.4 Reusable PR Check (`reusable-pr-check.yml` + `checks/pr_check.py`)

Downstream repos include a minimal `.github/workflows/pr-check.yml` (~15 lines) triggered on `pull_request` (`opened`, `edited`, `reopened`, `synchronize`) with `concurrency` cancellation and **no `paths-ignore`**, delegating to:

```yaml
uses: Rigel-yyy/rigel-repo-template/.github/workflows/reusable-pr-check.yml@v1
```

`reusable-pr-check.yml` defines a single job named `pr-check`. Inside `rigel-repo-template` itself, `.github/workflows/pr-check.yml` calls `./.github/workflows/reusable-pr-check.yml` directly so dogfooding works before any tag is published. The reusable workflow:

1. Checks out the caller repository (`fetch-depth: 0`) so `git diff --name-only origin/<base>...HEAD` resolves accurately.
2. Parses the ref from `github.workflow_ref` (with optional `checks_ref` input override) and sparse-checks out `checks/` from `Rigel-yyy/rigel-repo-template` into `_template_checks/`.
3. Executes `python3 _template_checks/checks/pr_check.py` passing PR body, base ref, and caller template path via environment variables (never raw shell interpolation of PR bodies).

`checks/pr_check.py` enforces five deterministic rules and exits nonzero with actionable error messages on any violation:

1. **Watermark match:** extracts `pr tpl:vN` from the caller's `.github/PULL_REQUEST_TEMPLATE.md` and verifies exact version match in the PR body (distinguishing missing vs stale watermark).
2. **Classification parse:** reads the first non-comment, non-blank token under `## 分级` and requires `behavior`, `mechanical`, or `docs`.
3. **Behavior skeleton and placeholders:** when `behavior`, asserts presence of all five remaining required headings (`## Capability delta`, `## Spec delta`, `## 锚点`, `## Merge Danger`, `## 证据`), all required bold fields (`**Out of scope:**`, `**契约影响:**`, `**Door:**`, `**Blast radius:**`, `**最没把握的：**`), and rejects unedited angle-bracket placeholders (`<one-way | two-way>`, `<one sentence>`, `<one word>`, `<list, or 无>`).
4. **Classification floor:** when `mechanical` or `docs`, inspects changed files against `origin/<base>...HEAD` and fails if any path matches `^(CONTEXT\.md|pyproject\.toml|src/|web/package\.json|web/src/)`.
5. **Door value sanity:** when `behavior`, asserts the `**Door:**` line resolves to `one-way` or `two-way`.

### 4.5 Optional Lightweight Docs Check (`checks/docs_check.py`)

Enabled when `use_docs_check=true`. Runs identically offline via `just check` and in CI via `ci.yml` (`python3 .github/scripts/docs_check.py`). Zero third-party dependencies, zero manual inventory file. Checks four invariants:

1. **`CLAUDE.md` purity:** file exists, contains `@AGENTS.md`, and contains at most one optional `# ...` heading line and no other non-blank prose.
2. **`AGENTS.md` size cap:** weighted length `english_words + cjk_chars <= 1000`, measured over the full file including code fences because fenced blocks consume injected session tokens equally.
3. **Link existence (living docs):** every relative Markdown link `[text](target)` in `alive` docs (`AGENTS.md`, `CONTRIBUTING.md`, `README.md`, and `docs/**/*.md` outside `docs/records/` and `docs/superpowers/`) must resolve to an existing file or directory after stripping `#anchor` and ignoring `http(s)://`, `mailto:`, and pure `#anchor` links. Fenced code blocks and inline code spans are ignored.
4. **T1 dead-record ban:** no `alive` doc may contain a Markdown link resolving inside `docs/records/` or `docs/superpowers/`.

## 5. Code Quality, Tooling, and Slotted CI

### 5.1 Python Stack (`use_python=true`)

- Dependency management: `uv` with single `uv.lock`, `requires-python = ">={{ python_version }}"`, `[dependency-groups] dev = ["pytest>=8.3", "ruff>=0.11", "ty>=0.0.1a1"]` (exact current versions pinned at implementation time).
- Layout: `src/<package_name>/` + `tests/{unit,integration,e2e}/`.
- `ruff` configuration in `pyproject.toml`:
  - `line-length = 100`, `target-version = "py312"` (matching `python_version`).
  - `lint.select = ["E", "F", "W", "I", "N", "UP", "B", "SIM", "C4", "PTH", "RUF", "RET", "PERF", "TC", "ARG", "PLC0415", "T201", "C901", "PLR0911", "PLR0912", "PLR0913", "PLR0915", "PLR0917"]`
  - `lint.ignore = ["RUF001", "RUF002", "RUF003"]` (avoids false positives on Chinese punctuation in user-facing strings and comments).
  - Structural caps: `mccabe.max-complexity = 20`, `pylint.max-returns = 8`, `max-branches = 25`, `max-statements = 80`, `max-args = 8`, `max-positional-args = 6`.
  - Per-file ignores: `"tests/**"` allows `ARG`, `PLR2004`, `T201`; every non-test exemption requires a `CONTRACT(<name>):` or `WORKAROUND(<topic>):` comment above it.
- Type checking: `ty check src/`.
- Pre-commit: `.pre-commit-config.yaml` runs `ruff-check`, `ruff-format`, and local `ty check src/` (plus `biome` when `use_web_ts=true`).

### 5.2 TypeScript Web Stack (`use_web_ts=true`)

- Isolated under `web/` so adding or evolving a frontend never disturbs Python root paths.
- Package manager: `pnpm` (`packageManager` field declared in `web/package.json`).
- `web/biome.json`: single binary for formatting and linting (`recommended: true`, `complexity.noExcessiveCognitiveComplexity` enabled with threshold 20).
- `web/tsconfig.json`: `strict: true`, `noUncheckedIndexedAccess: true`, `noImplicitOverride: true`, `noEmit: true`.
- Testing: `vitest run` (`web/tests/smoke.test.ts`).
- Scripts in `web/package.json`: `check` (`biome check . && tsc --noEmit`), `test` (`vitest run`), `format` (`biome check --write .`).

### 5.3 Unified Developer Entry (`justfile`)

Every rendered repository exposes the same four top-level verbs regardless of enabled flags, dispatching to slotted recipes:

- `just setup`: runs `uv sync` (when `use_python`) and `pnpm --dir web install --frozen-lockfile` (when `use_web_ts`), plus `uvx pre-commit install` hint; in a `minimal` repo (both false), prints `[ok] no runtime toolchain enabled` and exits 0.
- `just check`: fast pre-commit/pre-PR gate -> `check-python` (`ruff check`, `ruff format --check`, `ty check src/`, `pytest tests/unit -q`) + `check-web` (`pnpm --dir web run check && pnpm --dir web run test`) + `check-docs` (`python3 .github/scripts/docs_check.py`); in a `minimal` repo without `use_docs_check`, exits 0 with `[ok] no checks configured`.
- `just test`: full verification -> `check` plus `pytest tests/integration tests/e2e -q` (if tests exist; handles pytest exit code 5 when placeholder directories contain no tests yet).
- `just sync-labels`: reads `.github/labels.json` via inline Python and runs `gh label create --force` idempotently.

### 5.4 Slotted CI (`template/.github/workflows/ci.yml.jinja`)

- Trigger: `push` on `main`, `pull_request` (no `paths-ignore`), `workflow_dispatch`.
- Jobs are emitted conditionally from Copier flags:
  - `python` (when `use_python`): installs `uv`, runs `uv sync --locked`, `ruff check`, `ruff format --check`, `ty check src/`, `pytest -q`.
  - `web` (when `use_web_ts`): installs `pnpm` + Node 20, runs `pnpm install --frozen-lockfile`, `pnpm run check`, `pnpm run test`.
  - `docs` (when `use_docs_check`): runs `python3 .github/scripts/docs_check.py`.
  - `ci` (always present): `needs: [...]` (all enabled jobs; empty when all flags are false), `if: always()`, inspects `needs.*.result` and fails if any upstream job did not return `success`. Branch protection pins two stable check names across all repositories: `ci` and `pr-check`.

## 6. `.dotfiles` Generic Workflow Skills

Three first-party skills are added under `.dotfiles/shared/claude/.claude/skills/` (auto-deployed by `.dotfiles`'s symlink-scan mechanism with zero `configs.json` edits). Each skill owns procedure only and treats the target repository's checked-in files as the sole schema authority.

### 6.1 `open-issue`

- **Triggers:** user asks to open/file/track a GitHub issue in any repository using a structured issue template.
- **Procedure:**
  1. Resolve repo and default branch via `gh repo view`.
  2. Read `.github/ISSUE_TEMPLATE/issue.md` and `CONTRIBUTING.md`. If the template is missing in a repo expected to have one, stop and report rather than inventing a schema; if the repo is an unmigrated legacy repo without `.github/ISSUE_TEMPLATE/issue.md`, state that explicitly and ask before falling back to a plain issue.
  3. Pick one `Type` label (`bug` / `enhancement` / `question`), copy the watermark comment verbatim, author the three sections following the template's HTML comments (example-first, Chinese prose one paragraph per line, no fabricated requirements).
  4. Apply `needs-triage` alongside the `Type` label (and `area:*` only if the repo's `CONTRIBUTING.md` declares an `area:*` table).
- **Hard boundaries:** never apply or remove `mechanical` or `needs-design`, never remove `needs-triage`, never author from memory without re-reading the template.

### 6.2 `pr-workflow`

- **Triggers:** explicit user intent to create, update, inspect, retarget, mark ready, merge, or restack a PR.
- **Procedure:**
  1. Resolve repo and default branch dynamically via `gh repo view`; run `git fetch`; check `git status` (block any PR write if working tree is dirty and ask the user).
  2. Read `.github/PULL_REQUEST_TEMPLATE.md` and `CONTRIBUTING.md`; stop if missing rather than fabricating policy.
  3. Determine ordinary vs stacked PR from explicit user intent or open GitHub PR base chains (`headRefName` / `baseRefName`).
  4. Verify diff shape against the classification floor before choosing `behavior` / `mechanical` / `docs`; copy watermark verbatim; fill all required sections and remove placeholders.
  5. Open as draft (`gh pr create --draft`), report PR URL and check status; merge via squash by default unless `CONTRIBUTING.md` documents a merge-commit exception.

### 6.3 `repo-adopt`

- **Triggers:** user asks to migrate or adopt an existing repository onto `rigel-repo-template`.
- **Procedure:**
  1. Verify clean working tree and create a dedicated adoption branch (e.g. `chore/adopt-repo-template`).
  2. Run `uvx copier copy gh:Rigel-yyy/rigel-repo-template .` with flags matching the repo's real stack; verify no seed files were clobbered via `git status` and `git diff`.
  3. Perform one-time semantic reconciliation checklist:
     - Merge existing `CLAUDE.md` content into `AGENTS.md` (trimming to <= 1,000 weighted units) and replace `CLAUDE.md` with `@AGENTS.md`.
     - Align `pyproject.toml` ruff/ty baselines; quarantine legacy violations in `per-file-ignores` with `WORKAROUND(migration):` comments rather than mixing large refactors into the adoption PR.
     - Align `justfile` to expose `setup`, `check`, `test`, `sync-labels` wrapping the repo's real commands.
     - Ensure `.ai/` is in `.gitignore` and create `docs/adr/` and `docs/superpowers/{specs,plans}/` without moving legacy docs.
  4. Run `just check`, verify green, and remind the user to run `just sync-labels` and enable branch protection (`ci`, `pr-check`) after merge.

## 7. Greenfield, Brownfield, and Upgrade Lifecycles

- **New repo:** `uvx copier copy gh:Rigel-yyy/rigel-repo-template ~/Code/personal/<slug>` -> `git init -b main` -> `just setup && just check` -> `gh repo create Rigel-yyy/<slug> --private --source=. --push` -> `just sync-labels`.
- **Upgrade existing adopted repo:** from a clean working tree, run `uvx copier update` (or `uvx copier update -d use_web_ts=true` to hot-plug a new stack), resolve any three-way merge markers in managed files, run `just check`, and land as a PR.
- **Template release discipline:** bump template watermark (`pr tpl:vN` / `issue tpl:vN`) on any semantic schema change, tag `v0.1.0` -> `v1.0.0`, and advance the moving major tag `v1` for backward-compatible workflow fixes so downstream callers receive CI bugfixes without manual PR churn.

## 8. Verification Plan

`rigel-repo-template` verifies itself on every PR and push to `main`:

1. **Unit tests for `checks/pr_check.py`:** valid `behavior`/`mechanical`/`docs` bodies, missing watermark, stale watermark, missing behavior section, missing required bold field, leftover placeholder, invalid `Door` value, and classification floor violations across `src/`, `web/src/`, `pyproject.toml`, `web/package.json`, and `CONTEXT.md`.
2. **Unit tests for `checks/docs_check.py`:** `CLAUDE.md` purity pass/fail, bilingual word+CJK budget boundary (`<= 1000` pass, `1001` fail), relative link resolution pass/fail (ignoring code blocks and external URLs), T1 dead-record link rejection (`docs/records/` and `docs/superpowers/`), and byte-equality check between `checks/docs_check.py` and the template copy.
3. **Copier render matrix integration tests:** render four combinations (`python` default, `python + web_ts`, `minimal` with both false, `python + docs_check + auto_inbox`) into temp directories; for each rendered repo, validate YAML/TOML/JSON syntax, verify expected files exist and disabled-flag directories are absent, and run real `ruff check`, `ruff format --check`, `ty check`, `pytest`, and `docs_check.py` (plus `biome`/`tsc`/`vitest` in CI where Node+pnpm are available).
4. **Copier update and hot-plug integration test:** render `use_python=true, use_web_ts=false`, commit to a temp git repo, run `copier update --defaults -d use_web_ts=true`, and verify existing Python files remain intact while `web/` and updated `ci.yml` appear cleanly.
5. **Brownfield adoption integration test:** create a temp git repo containing pre-existing custom `AGENTS.md`, `CLAUDE.md`, `README.md`, `pyproject.toml`, and `justfile`; run `copier copy --defaults`; assert all five pre-existing seed files keep their exact original bytes while `.github/*`, `CONTRIBUTING.md`, and `.copier-answers.yml` are created.
6. **`.dotfiles` gate:** after adding the three generic skills to `.dotfiles`, run `.dotfiles`'s local checks (`python3 -m unittest discover -s tests`, `python3 scripts/check.py`, `python3 scripts/docs.py --check`) and verify all pass.
