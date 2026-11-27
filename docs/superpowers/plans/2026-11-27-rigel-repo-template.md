# rigel-repo-template Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the public Copier repository `Rigel-yyy/rigel-repo-template` (orthogonal capability flags, reusable PR check workflow, optional offline docs checker, dogfooded governance, full automated render/update/adopt test suite) and add the three companion generic workflow skills (`open-issue`, `pr-workflow`, `repo-adopt`) to `.dotfiles`.

**Architecture:** `rigel-repo-template` separates its own root governance and centralized CI checkers (`checks/`, `.github/workflows/reusable-pr-check.yml`, `tests/`) from the renderable Copier template under `template/` (`_subdirectory: template`). Template files split strictly into template-managed contracts (updated via `copier update` three-way merge) and `_skip_if_exists` seed files (never overwritten on brownfield adoption). Generic agent workflow procedures live once in `.dotfiles/shared/claude/.claude/skills/` and read target-repo templates dynamically at runtime.

**Tech Stack:** Python 3.12+, `uv`, `copier >= 9.8.0`, `ruff`, `ty`, `pytest`, `pyyaml`, `just`, GitHub Actions (`workflow_call`), Node 20 + `pnpm` + `biome` + `tsc` + `vitest` (optional `web/` stack).

**Spec:** `/Users/dp/Code/personal/rigel-repo-template/docs/superpowers/specs/2026-11-27-rigel-repo-template-design.md`

## Global Constraints

- Target template repository root: `/Users/dp/Code/personal/rigel-repo-template` (`Rigel-yyy/rigel-repo-template`, public, default branch `main`).
- Companion `.dotfiles` worktree root: `/Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo` (first-party skills under `shared/claude/.claude/skills/` require zero `configs.json` changes).
- `checks/pr_check.py` and `checks/docs_check.py` must use Python 3.12 standard library only (zero third-party runtime dependencies).
- No emoji or kaomoji anywhere in templates, docs, scripts, or skills; use ASCII tokens (`[ok]`, `[x]`, `[!]`, `->`).
- Prose in Markdown files is one line per paragraph (no column-width hard wrapping).
- Branch protection check names are fixed as `ci` and `pr-check`; neither `pr-check.yml` nor `ci.yml` may use `paths-ignore` on `pull_request`.
- `AGENTS.md` size cap is `english_words + cjk_chars <= 1000` (measured over the full file including code fences).
- Dead-record prefixes for `docs_check.py` are `docs/records/` and `docs/superpowers/`.
- Template copy `template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py` must remain a regular file (no symlinks) byte-identical to `checks/docs_check.py`.
- Skills in `.dotfiles/shared/claude/.claude/skills/` must be harness-neutral (no Claude-Code-only tool names like `AskUserQuestion`, `Read tool`, `Write tool`).

## Review Focus

- **GitHub PR body quirks (`None`/empty body, CRLF `\r\n`, multi-line HTML comments under `## 分级`):** `pr_check.py` must normalize CRLF, fail cleanly with a readable message on an empty body, and skip multi-line `<!-- ... -->` blocks before parsing classification (pinned in Task 2).
- **Bilingual `AGENTS.md` counting and fenced/inline code false-positive links:** `docs_check.py` must count English words plus CJK characters accurately and ignore `[text](target)` patterns inside fenced code blocks or inline backticks (pinned in Task 3).
- **`minimal` profile CI and `just test` empty-suite exit code 5:** When all optional flags are `false`, rendered `ci.yml` must omit `needs:` rather than emitting `needs: []`, and `just test` must treat pytest exit code 5 (no tests collected in placeholder `integration/` or `e2e/` dirs) as pass (pinned in Task 5).
- **Brownfield adoption overwriting existing seed files:** Every seed file (`AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, `.gitignore`, `.pre-commit-config.yaml`, `justfile`, `pyproject.toml`) must be listed in `_skip_if_exists` so `copier copy` preserves existing bytes verbatim (pinned in Task 6).
- **Cross-harness skill portability in `.dotfiles`:** All three new `.dotfiles` skills must pass frontmatter, harness-neutrality, and `.dotfiles` full manifest/docs/unittest gates (pinned in Task 7).

---

### Task 1: Bootstrap `rigel-repo-template` Root Governance and Dev Environment

**Files:**
- Create: `/Users/dp/Code/personal/rigel-repo-template/pyproject.toml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/justfile`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.gitignore`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.pre-commit-config.yaml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/AGENTS.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/CLAUDE.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/CONTEXT.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/CONTRIBUTING.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/README.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/ISSUE_TEMPLATE/issue.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/ISSUE_TEMPLATE/config.yml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/PULL_REQUEST_TEMPLATE.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/labels.json`
- Test: `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_repo_contracts.py`

**Interfaces:**
- Produces: canonical `.github/PULL_REQUEST_TEMPLATE.md` (`<!-- pr tpl:v1 -->`), `.github/ISSUE_TEMPLATE/issue.md` (`<!-- issue tpl:v1 -->`), `.github/labels.json` (10 labels across Type/Routing/Resolution), `pyproject.toml` (`uv` dev environment with `pytest`, `ruff`, `ty`, `pyyaml`, `copier`), and `justfile` (`setup`, `check`, `test`, `sync-labels`).

- [ ] **Step 1: Create `pyproject.toml`, `.gitignore`, `.pre-commit-config.yaml`, and `justfile`**

Write `/Users/dp/Code/personal/rigel-repo-template/pyproject.toml`:

```toml
[project]
name = "rigel-repo-template"
version = "0.1.0"
description = "Agent-native personal repository template (Copier) and reusable GitHub Actions workflows."
requires-python = ">=3.12"

[tool.uv]
package = false

[dependency-groups]
dev = [
  "copier>=9.8.0",
  "pytest>=8.3.0",
  "pyyaml>=6.0.2",
  "ruff>=0.11.0",
  "ty>=0.0.1a1",
]

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"
extend-exclude = ["template"]

[tool.ruff.lint]
select = [
  "E", "F", "W", "I", "N", "UP", "B", "SIM", "C4", "PTH", "RUF",
  "RET", "PERF", "TC", "ARG", "PLC0415", "T201",
  "C901", "PLR0911", "PLR0912", "PLR0913", "PLR0915", "PLR0917",
]
ignore = ["RUF001", "RUF002", "RUF003"]

[tool.ruff.lint.mccabe]
max-complexity = 20

[tool.ruff.lint.pylint]
max-returns = 8
max-branches = 25
max-statements = 80
max-args = 8
max-positional-args = 6

# CONTRACT(checker-stdout-protocol): checks/ CLIs emit human/CI diagnostics to
# stdout and signal pass/fail via exit code; print() is part of their contract.
[tool.ruff.lint.per-file-ignores]
"checks/*.py" = ["T201"]
"tests/**" = ["ARG", "T201", "PLC0415"]
```

Write `/Users/dp/Code/personal/rigel-repo-template/.gitignore`:

```gitignore
# Agent scratchpad (zero authority)
.ai/
.orca/
.superpowers/

# Python
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/

# OS / editors
.DS_Store
Thumbs.db
```

Write `/Users/dp/Code/personal/rigel-repo-template/.pre-commit-config.yaml`:

```yaml
# Local fast feedback; CI remains the authoritative gate.
# Install: uvx pre-commit install
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.11.0
    hooks:
      - id: ruff-check
        files: ^(checks|tests)/
      - id: ruff-format
        files: ^(checks|tests)/
  - repo: local
    hooks:
      - id: ty-check
        name: ty check (checks/)
        entry: uv run --locked ty check checks/
        language: system
        files: ^checks/
        pass_filenames: false
```

Write `/Users/dp/Code/personal/rigel-repo-template/justfile`:

```just
set shell := ["bash", "-cu"]
set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

default:
    just --list

setup:
    uv sync --locked
    @echo "[ok] environment ready; run 'uvx pre-commit install' to enable local hooks"

check:
    uv run --locked ruff check checks tests
    uv run --locked ruff format --check checks tests
    uv run --locked ty check checks
    uv run --locked pytest tests/unit -q

test: check
    uv run --locked pytest tests/integration -q

sync-labels:
    python3 -c 'import json, subprocess; [subprocess.run(["gh", "label", "create", l["name"], "--description", l["description"], "--color", l["color"], "--force"], check=True) for l in json.load(open(".github/labels.json", encoding="utf-8"))]'
```

- [ ] **Step 2: Create dogfooded governance docs and GitHub templates**

Write `/Users/dp/Code/personal/rigel-repo-template/CLAUDE.md`:

```markdown
@AGENTS.md
```

Write `/Users/dp/Code/personal/rigel-repo-template/AGENTS.md`:

```markdown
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
```

Write `/Users/dp/Code/personal/rigel-repo-template/CONTEXT.md`:

```markdown
# CONTEXT

Ratified vocabulary for `rigel-repo-template`. Only human-approved `behavior` PRs add or redefine terms here; touching `CONTEXT.md` triggers the PR classification floor.

## Template terms

| Term | Meaning |
|---|---|
| Template-managed file | A file rendered by Copier without `_skip_if_exists`, updated across downstream repos via `copier update` three-way merge |
| Seed file | A file listed in `_skip_if_exists`, generated once when absent and never overwritten during brownfield adoption or template updates |
| Capability flag | An orthogonal boolean question in `copier.yml` (`use_python`, `use_web_ts`, `use_docs_check`, `use_auto_inbox`) that enables a stack or guardrail additively |
| Brownfield adoption | Applying `copier copy` onto a pre-existing repository to lay down managed governance files without overwriting existing seed files |

## Process terms

| Term | Meaning |
|---|---|
| Classification (`分级`) | PR self-declared class (`behavior`, `mechanical`, `docs`); diff shape sets a floor that prevents downgrading source or `CONTEXT.md` changes |
| Capability delta | One-screen statement of observable behavior changes and explicit `Out of scope` exclusions |
| Spec delta | Condensed design rules added by a PR, written as choice points with rejected alternatives in parentheses |
| Merge Danger | Effect-level reversibility (`Door: one-way` or `two-way`), external contract impact, and one-word blast radius |
| Dual release (`双放行`) | Human gate required before unattended agent execution on an issue: `needs-triage` absent AND `mechanical` present |
```

Write `/Users/dp/Code/personal/rigel-repo-template/CONTRIBUTING.md`:

```markdown
# Contributing

Normative collaboration contract for humans and coding agents working in this repository. Procedural walkthroughs live in user-level workflow skills (`open-issue`, `pr-workflow`, `repo-adopt`); this file owns the norms they enforce.

## Wording contract

Every artifact anchors to its actual readers. Use active voice, concrete behavior sentences, no emoji, and no AI puffery. Write each prose paragraph on a single line without column-width hard wrapping.

| Artifact | Reader | Language | Term rule |
|---|---|---|---|
| Issue / PR body | Outcome owner | Chinese, one paragraph per line | Registered [CONTEXT.md](CONTEXT.md) terms or observable behavior sentences; keep raw identifiers in links or `<details>` folds |
| Commit message / branch | Code archaeologists | English (Conventional Commits) | Free |
| Normative docs (`AGENTS.md`, `CONTRIBUTING.md`, `CONTEXT.md`) | Agents and maintainer | English or Chinese, one paragraph per line | Ratified terms only |
| Template HTML comments | Authoring agent | English | Unconstrained |

## Issues

File issues using `.github/ISSUE_TEMPLATE/issue.md` and copy its watermark (`<!-- issue tpl:v1 -->`) verbatim as the first line. The template comments own the authoring rules (example-first `期望结果与范围`, three sections, behavioral acceptance).

Labels are defined canonically in `.github/labels.json` across three orthogonal dimensions. An open issue carries exactly one Type label, exactly one Routing label, and zero Resolution labels; a settled closed issue carries zero Routing labels and exactly one Resolution label. Routing labels are human-only: agents apply `needs-triage` on filing and never apply `mechanical` or `needs-design` or remove `needs-triage`. Unattended agent execution requires dual release (`needs-triage` absent AND `mechanical` present).

| Dimension | Label | Who may apply | Meaning |
|---|---|---|---|
| Type | `bug` | Agent or maintainer | Observed behavior differs from expected behavior |
| Type | `enhancement` | Agent or maintainer | Desired capability or outcome |
| Type | `question` | Agent or maintainer | Explanation, discussion, or judgment requested |
| Routing | `needs-triage` | Filing agent; maintainer removes | Human triage pending; no unattended execution |
| Routing | `needs-design` | Maintainer only | Human-agent design path; no unattended execution |
| Routing | `mechanical` | Maintainer only | Human-approved unattended implementation |
| Resolution | `resolution:resolved` | Maintainer | Request satisfied |
| Resolution | `resolution:duplicate` | Maintainer | Superseded by another issue |
| Resolution | `resolution:invalid` | Maintainer | Issue premise does not hold |
| Resolution | `resolution:wontfix` | Maintainer | Deliberately not pursued |

## Pull requests

Open pull requests as drafts using `.github/PULL_REQUEST_TEMPLATE.md` (its HTML comments own the complete schema) and merge with **squash** to keep `main` linear. Copy the watermark (`<!-- pr tpl:v1 -->`) verbatim.

- **Classification floor:** Any diff touching `src/`, `web/src/`, `pyproject.toml`, `web/package.json`, or `CONTEXT.md` cannot self-declare `mechanical` or `docs`.
- **Short form:** `mechanical` and `docs` PRs keep only `## 分级` and a one-line `## Capability delta` (`无行为增量`).
- **Required checks:** `ci` and `pr-check` must pass before merging. Direct pushes and force-pushes to `main` are forbidden once branch protection is enabled.

## Workaround and contract comments

Every linter or type-checker exemption outside `tests/` and every deliberate temporary hack must carry a comment prefixed with `CONTRACT(<name>):` or `WORKAROUND(<topic>):`. State the guard, mark the pattern as not to be imitated by agents, and (for `WORKAROUND`) state the removal condition.

## Document lifetimes

- **Alive:** `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, and active topic docs under `docs/` outside dead prefixes.
- **Terminal:** `docs/adr/**`, `CONTEXT.md`, `.github/*TEMPLATE*.md`, `CHANGELOG.md` (citable by living docs).
- **Dead:** `docs/records/**` and `docs/superpowers/**` (point-in-time grill, spec, plan, and review records; living docs must never link to them).
- **Scratchpad:** `.ai/` (gitignored, zero authority).
```

Write `/Users/dp/Code/personal/rigel-repo-template/README.md`:

```markdown
# rigel-repo-template

Copier template and reusable GitHub Actions checks for personal agent-native repositories (Python primary, optional TypeScript `web/` stack with Biome).

## Bootstrap a new repository

```bash
uvx copier copy gh:Rigel-yyy/rigel-repo-template ~/Code/personal/<slug>
cd ~/Code/personal/<slug>
git init -b main && git add -A && git commit -m "chore: bootstrap from rigel-repo-template"
just setup && just check
gh repo create Rigel-yyy/<slug> --private --source=. --push
just sync-labels
```

## Adopt into an existing repository

Create a dedicated branch and run Copier in non-destructive overlay mode (seed files listed in `_skip_if_exists` are never overwritten):

```bash
git checkout -b chore/adopt-repo-template
uvx copier copy gh:Rigel-yyy/rigel-repo-template .
```

Then reconcile `CLAUDE.md`/`AGENTS.md`, `pyproject.toml`, and `justfile` (or invoke the `repo-adopt` workflow skill), run `just check`, open a PR, and run `just sync-labels` after merge.

## Upgrade or add a capability later

From a clean working tree in any adopted repository:

```bash
uvx copier update
# Or hot-plug the TypeScript web stack onto an existing Python repo:
uvx copier update -d use_web_ts=true
```

## Development in this repository

```bash
just setup
just check
just test
```
```

Write `/Users/dp/Code/personal/rigel-repo-template/.github/ISSUE_TEMPLATE/config.yml`:

```yaml
blank_issues_enabled: false
```

Write `/Users/dp/Code/personal/rigel-repo-template/.github/ISSUE_TEMPLATE/issue.md`:

```markdown
---
name: 问题、需求或讨论
description: 使用共用模板记录议题；类型与路由由标签表达
labels: [needs-triage]
---

<!-- issue tpl:v1 -->
<!-- Copy the watermark comment above verbatim as the first line of the issue body. Bump vN on any semantic schema change. -->
<!-- Authoring rules

The core example carries the requirement. It answers "what does this issue add or change, and what must hold?" rather than "how will we verify it?".

Choose the expression by request kind:
- New capability or design problem: target code and expected result, or the object/contract structure (`classDiagram` / Markdown table) comparing before and after.
- Behavior defect: smallest scenario with actual and expected side by side.
- Concurrency, state, or flow: a compact Mermaid sequence, flow, or state diagram.
- Geometry or UI: an uploaded image attachment if needed.

Rules:
- Open `期望结果与范围` with ONE core example before any bullet constraints.
- Describe stable, observable behavior; do not pin internal line numbers, throwaway scripts, or undecided storage layouts.
- Write rendered prose in Chinese for an outcome owner, one paragraph per line (no hard column wrapping).
- Express Type and Routing strictly through labels (`bug`/`enhancement`/`question`, `needs-triage`); never duplicate them in the body.
- State uncertainty explicitly in one line instead of fabricating requirements, root causes, or decisions.
- If no example fits, say so in one line and let concise prose stand.
-->

<!-- Model body (enhancement): copy the shape, not the content.

## 议题与背景

`tool convert` 目前一次只处理单个输入文件，批量目录只能由调用方循环，单项失败时无法分辨来源。

## 期望结果与范围

让 `tool convert` 接受目录输入，并为每个输入产出独立结果；批次退出码由各项结果汇总。

```mermaid
classDiagram
    class BatchResult {
        +ItemResult[] items
        +int exit_code
        +list failed_items
    }
    class ItemResult {
        +status
        +diagnostic
        +output_path
    }
    BatchResult *-- ItemResult
```

- 每个输入项独立成功或失败，互不影响。
- 单项失败不阻断其余项；批次退出码非零并列出失败项。
- 验收：目录含 1 个合法项与 1 个非法项时，批次退出码非零，合法项产物存在，非法项输出可定位诊断。

本单不包含：并行执行、重试与断点续跑。

## 讨论与依据

沿用现有单项转换的诊断结构（相关 PR 或文档链接）。
-->

## 议题与背景

<!-- One to three sentences on what prompted this issue, why it matters, and supporting evidence. Distinguish observations from suspected causes. Do not design the solution here. -->

## 期望结果与范围

<!-- Lead with the core example. Follow with short behavioral constraints, explicit exclusions ("本单不包含：..."), and a one-line behavioral acceptance criterion. -->

## 讨论与依据

<!-- Current understanding, open questions, and links with context explaining how each link relates. May be empty at filing. -->
```

Write `/Users/dp/Code/personal/rigel-repo-template/.github/PULL_REQUEST_TEMPLATE.md`:

```markdown
<!-- pr tpl:v1 — watermark checked by CI (pr-check). Copy this comment verbatim into the PR body; it never renders. A missing or stale watermark fails the check: it proves you read THIS version of the template. Bump vN on any semantic change. -->

<!-- Global rules:
     - One-screen budget: unfolded delta-carrying lines total <= ~50. Overflow means split the PR or move design detail into a spec.
     - Prose is one paragraph per line (no column-width hard wrapping).
     - Folds are local: place `<details>` inside the section it supplements (never a global appendix). Never fold decisions, claims, or deltas that approval covers.
     - Active voice, concrete over abstract, no emoji, no AI puffery. -->

## 分级

<!-- behavior | mechanical | docs. Floor rule: any diff touching src/, web/src/, pyproject.toml, web/package.json, or CONTEXT.md cannot self-declare mechanical or docs. Short form: mechanical/docs PRs keep only ## 分级 and a one-line ## Capability delta ("无行为增量"); delete every other section. -->

## Capability delta

<!-- Reader anchor: an outcome owner who has not read the diff. State caller-visible behavior in CONTEXT.md domain language (Chinese, one paragraph per line). Keep internal symbol names and file paths in links or a local <details> fold. End with "**Out of scope:** ..." (write "无" if none). Prefer one compact visual (control-flow diff-sketch, shallow file tree, or Mermaid diagram) when clearer than prose. -->

**Out of scope:** <list, or 无>

## Spec delta

<!-- Design commitments added by this PR as numbered choice points with the rejected alternative in parentheses, or write "无":
     1. 异常输入：拒绝并诊断（舍：静默跳过）
     2. 机械变更判定：按 diff 形状设下限（舍：作者自判）
     Do not put document links here; pointers live once in 锚点. -->

<details><summary>设计理由（备选、权衡、实现备注）</summary>

<!-- Optional depth explaining why each choice point landed where it did. -->

</details>

## 锚点

<!-- Pointers to intent documents that existed when this PR opened: issue, spec, grill record, or ADR. Required for behavior PRs. -->

## Merge Danger

<!-- 契约影响: observable breakages outside this tree or across persisted/wire formats (or 无).
     Door: one-way | two-way judged at effect level (reverting a commit does not un-ship published contracts or deleted data).
     Blast radius: one word naming what breaks if wrong. -->

**契约影响:** <list, or 无>

**Door:** <one-way | two-way>

**Blast radius:** <one word>

## 证据

<!-- Carry only verifiable material: (1) a reproducible observation (scenario, outcome, how to repeat), (2) an inspectable invariant/CI constraint, or (3) the isolated code-reading boundary. Raw test counts or "CI green" alone are not evidence. End with the concrete risk line below. -->

**最没把握的：** <one sentence>
```

Write `/Users/dp/Code/personal/rigel-repo-template/.github/labels.json`:

```json
[
  {
    "name": "bug",
    "color": "d73a4a",
    "description": "Type: observed behavior differs from expected behavior"
  },
  {
    "name": "enhancement",
    "color": "a2eeef",
    "description": "Type: desired capability or outcome"
  },
  {
    "name": "question",
    "color": "d876e3",
    "description": "Type: explanation, discussion, or judgment requested"
  },
  {
    "name": "needs-triage",
    "color": "fbca04",
    "description": "Routing: human allocation pending; no unattended execution"
  },
  {
    "name": "needs-design",
    "color": "0e8a16",
    "description": "Routing: human-agent design path; no unattended execution"
  },
  {
    "name": "mechanical",
    "color": "1d76db",
    "description": "Routing: human-approved unattended implementation"
  },
  {
    "name": "resolution:resolved",
    "color": "006b75",
    "description": "Resolution: request satisfied"
  },
  {
    "name": "resolution:duplicate",
    "color": "cfd3d7",
    "description": "Resolution: superseded by another issue"
  },
  {
    "name": "resolution:invalid",
    "color": "e4e669",
    "description": "Resolution: issue premise does not hold"
  },
  {
    "name": "resolution:wontfix",
    "color": "ffffff",
    "description": "Resolution: deliberately not pursued"
  }
]
```

- [ ] **Step 3: Write `tests/unit/test_repo_contracts.py` and run `uv sync` + `just check`**

Write `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_repo_contracts.py`:

```python
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_labels_json_has_three_orthogonal_dimensions() -> None:
    labels = json.loads((ROOT / ".github/labels.json").read_text(encoding="utf-8"))
    names = {item["name"] for item in labels}
    assert names == {
        "bug",
        "enhancement",
        "question",
        "needs-triage",
        "needs-design",
        "mechanical",
        "resolution:resolved",
        "resolution:duplicate",
        "resolution:invalid",
        "resolution:wontfix",
    }
    for item in labels:
        assert len(item["description"]) <= 100
        assert len(item["color"]) == 6


def test_templates_carry_v1_watermarks() -> None:
    pr_tpl = (ROOT / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    issue_tpl = (ROOT / ".github/ISSUE_TEMPLATE/issue.md").read_text(encoding="utf-8")
    assert "pr tpl:v1" in pr_tpl
    assert "issue tpl:v1" in issue_tpl


def test_claude_md_is_pure_pointer() -> None:
    content = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip()
    assert content == "@AGENTS.md"
```

Create empty `checks/__init__.py` or leave `checks/` until Task 2? Create `checks/.gitkeep` or create `checks/` directory with a placeholder? Avoid placeholders: create `tests/integration/.gitkeep` and have `just check` run once `checks/` exists; run `uv sync` now to generate `uv.lock`, and run `uv run --locked pytest tests/unit/test_repo_contracts.py -v` + `uv run --locked ruff check tests` + `uv run --locked ruff format --check tests`.

Run:
```bash
cd /Users/dp/Code/personal/rigel-repo-template
uv sync
uv run --locked pytest tests/unit/test_repo_contracts.py -v
uv run --locked ruff check tests
uv run --locked ruff format --check tests
```
Expected: 3 passed, ruff check & format pass, `uv.lock` created.

- [ ] **Step 4: Commit Task 1**

```bash
git -C /Users/dp/Code/personal/rigel-repo-template add pyproject.toml uv.lock justfile .gitignore .pre-commit-config.yaml AGENTS.md CLAUDE.md CONTEXT.md CONTRIBUTING.md README.md .github/ tests/unit/test_repo_contracts.py
git -C /Users/dp/Code/personal/rigel-repo-template commit -m "chore: bootstrap root governance, templates, and dev tooling"
```

---

### Task 2: Implement `checks/pr_check.py` (TDD)

**Files:**
- Create: `/Users/dp/Code/personal/rigel-repo-template/checks/pr_check.py`
- Create: `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_pr_check.py`

**Interfaces:**
- Produces:
  - `extract_template_version(template_text: str) -> str | None`
  - `parse_classification(body: str) -> str | None`
  - `validate_pr(body: str, template_text: str, changed_files: list[str]) -> list[str]`
  - `main(argv: list[str] | None = None) -> int` (flags: `--template PATH`, `--base-ref REF`, `--body-file PATH`, `--changed-files-file PATH`; defaults to `PR_BODY` env var and `git diff --name-only origin/<base>...HEAD`).
- Consumed by: Task 4 (`reusable-pr-check.yml`).

- [ ] **Step 1: Write failing unit tests in `tests/unit/test_pr_check.py`**

```python
from pathlib import Path

from checks.pr_check import extract_template_version, parse_classification, validate_pr

TEMPLATE = (
    Path(__file__).resolve().parents[2] / ".github/PULL_REQUEST_TEMPLATE.md"
).read_text(encoding="utf-8")

VALID_BEHAVIOR_BODY = """<!-- pr tpl:v1 -->

## 分级

behavior

## Capability delta

新增 PR 模板校验脚本，可拦截缺失水印与错误分级。

**Out of scope:** 语义级审阅预检。

## Spec delta

1. 分级下限按 diff 路径强制判定（舍：仅靠作者自判）。

## 锚点

关联 #1

## Merge Danger

**契约影响:** 无

**Door:** two-way

**Blast radius:** CI

## 证据

运行 `pytest tests/unit/test_pr_check.py` 验证 10 类正反用例通过。

**最没把握的：** 非常规 Markdown 标题缩进可能导致分级解析失败。
"""

VALID_MECHANICAL_BODY = """<!-- pr tpl:v1 -->

## 分级

<!-- multi-line
     comment before token -->
**mechanical**

## Capability delta

无行为增量
"""


def test_extract_template_version() -> None:
    assert extract_template_version(TEMPLATE) == "v1"
    assert extract_template_version("no watermark here") is None


def test_parse_classification_handles_multiline_comments_and_crlf() -> None:
    body = VALID_MECHANICAL_BODY.replace("\n", "\r\n")
    assert parse_classification(body) == "mechanical"
    assert parse_classification("") is None


def test_valid_behavior_pr_passes() -> None:
    assert validate_pr(VALID_BEHAVIOR_BODY, TEMPLATE, ["src/app.py"]) == []


def test_valid_mechanical_and_docs_prs_pass_when_below_floor() -> None:
    assert validate_pr(VALID_MECHANICAL_BODY, TEMPLATE, ["tests/unit/test_a.py"]) == []
    docs_body = "<!-- pr tpl:v1 -->\n\n## 分级\n\ndocs\n\n## Capability delta\n\n无行为增量\n"
    assert validate_pr(docs_body, TEMPLATE, ["README.md", "docs/guide.md"]) == []


def test_missing_and_stale_watermarks_fail() -> None:
    no_wm = VALID_BEHAVIOR_BODY.replace("<!-- pr tpl:v1 -->", "")
    errors_missing = validate_pr(no_wm, TEMPLATE, ["src/app.py"])
    assert any("missing template watermark" in e for e in errors_missing)

    stale_wm = VALID_BEHAVIOR_BODY.replace("pr tpl:v1", "pr tpl:v0")
    errors_stale = validate_pr(stale_wm, TEMPLATE, ["src/app.py"])
    assert any("stale template watermark" in e for e in errors_stale)


def test_empty_body_fails_cleanly() -> None:
    errors = validate_pr("", TEMPLATE, ["README.md"])
    assert any("missing template watermark" in e for e in errors)
    assert any("## 分级" in e for e in errors)


def test_behavior_missing_section_field_or_placeholder_fails() -> None:
    bad = VALID_BEHAVIOR_BODY.replace("## 证据", "## Notes")
    errors = validate_pr(bad, TEMPLATE, ["src/app.py"])
    assert any("## 证据" in e for e in errors)

    with_placeholder = VALID_BEHAVIOR_BODY.replace("two-way", "<one-way | two-way>")
    errors_ph = validate_pr(with_placeholder, TEMPLATE, ["src/app.py"])
    assert any("<one-way | two-way>" in e for e in errors_ph)

    bad_door = VALID_BEHAVIOR_BODY.replace("two-way", "maybe")
    errors_door = validate_pr(bad_door, TEMPLATE, ["src/app.py"])
    assert any("Door" in e for e in errors_door)


def test_classification_floor_blocks_source_and_context_changes() -> None:
    floor_paths = [
        "src/pkg/core.py",
        "web/src/App.tsx",
        "pyproject.toml",
        "web/package.json",
        "CONTEXT.md",
    ]
    for path in floor_paths:
        errors = validate_pr(VALID_MECHANICAL_BODY, TEMPLATE, [path])
        assert any("classification floor" in e and path in e for e in errors), path
```

- [ ] **Step 2: Run unit tests to verify they fail**

Run: `uv run --locked pytest tests/unit/test_pr_check.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'checks'`)

- [ ] **Step 3: Implement `checks/pr_check.py`**

Write `/Users/dp/Code/personal/rigel-repo-template/checks/pr_check.py`:

```python
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

WATERMARK_RE = re.compile(r"<!--\s*pr tpl:(v\d+)\b")
FLOOR_RE = re.compile(r"^(CONTEXT\.md|pyproject\.toml|src/|web/package\.json|web/src/)")

BEHAVIOR_HEADINGS = (
    "Capability delta",
    "Spec delta",
    "锚点",
    "Merge Danger",
    "证据",
)
BEHAVIOR_FIELDS = (
    "**Out of scope:**",
    "**契约影响:**",
    "**Door:**",
    "**Blast radius:**",
    "**最没把握的：**",
)
FORBIDDEN_PLACEHOLDERS = (
    "<one-way | two-way>",
    "<one sentence>",
    "<one word>",
    "<list, or 无>",
)
VALID_CLASSES = ("behavior", "mechanical", "docs")


def extract_template_version(template_text: str) -> str | None:
    match = WATERMARK_RE.search(template_text)
    return match.group(1) if match else None


def parse_classification(body: str) -> str | None:
    normalized = body.replace("\r\n", "\n")
    in_section = False
    in_comment = False
    for raw_line in normalized.splitlines():
        line = raw_line.strip()
        if line.startswith("## 分级"):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section:
            continue
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if line.startswith("<!--"):
            if "-->" not in line:
                in_comment = True
            continue
        if not line:
            continue
        token = line.split()[0].strip("*`").lower()
        for cls in VALID_CLASSES:
            if token.startswith(cls):
                return cls
        return None
    return None


def _check_door_value(normalized_body: str) -> str | None:
    match = re.search(r"\*\*Door:\*\*\s*([^\n]+)", normalized_body)
    if not match:
        return None
    raw_value = match.group(1).strip().strip("`*")
    if raw_value not in {"one-way", "two-way"}:
        return f"invalid **Door:** value '{raw_value}' (expected 'one-way' or 'two-way')"
    return None


def validate_pr(body: str, template_text: str, changed_files: list[str]) -> list[str]:
    errors: list[str] = []
    normalized = body.replace("\r\n", "\n")

    expected_version = extract_template_version(template_text)
    if not expected_version:
        return ["caller .github/PULL_REQUEST_TEMPLATE.md carries no watermark (pr tpl:vN)"]

    if f"pr tpl:{expected_version}" not in normalized:
        if "pr tpl:" in normalized:
            errors.append(
                f"stale template watermark: re-read .github/PULL_REQUEST_TEMPLATE.md "
                f"(now {expected_version}) and update the watermark comment verbatim."
            )
        else:
            errors.append(
                f"missing template watermark: copy '<!-- pr tpl:{expected_version} -->' "
                f"from .github/PULL_REQUEST_TEMPLATE.md into the PR body."
            )

    classification = parse_classification(normalized)
    if classification is None:
        errors.append(
            "cannot read classification under '## 分级' (expected: behavior | mechanical | docs)."
        )
        return errors

    if classification == "behavior":
        for heading in BEHAVIOR_HEADINGS:
            if f"## {heading}" not in normalized:
                errors.append(f"behavior PR is missing required section '## {heading}'.")
        for field in BEHAVIOR_FIELDS:
            if field not in normalized:
                errors.append(f"behavior PR is missing required field '{field}'.")
        for placeholder in FORBIDDEN_PLACEHOLDERS:
            if placeholder in normalized:
                errors.append(f"PR body still contains template placeholder '{placeholder}'.")
        door_error = _check_door_value(normalized)
        if door_error:
            errors.append(door_error)
    else:
        violations = sorted(p for p in changed_files if FLOOR_RE.match(p))
        if violations:
            joined = ", ".join(violations)
            errors.append(
                f"classification floor: diff touches protected paths and cannot self-declare "
                f"'{classification}': {joined}"
            )

    return errors


def _git_changed_files(base_ref: str) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", f"origin/{base_ref}...HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate PR body against template contract.")
    parser.add_argument("--template", default=".github/PULL_REQUEST_TEMPLATE.md")
    parser.add_argument("--base-ref", default="main")
    parser.add_argument("--body-file", default="")
    parser.add_argument("--changed-files-file", default="")
    args = parser.parse_args(argv)

    template_path = Path(args.template)
    if not template_path.is_file():
        print(f"[x] template not found: {template_path}")
        return 1
    template_text = template_path.read_text(encoding="utf-8")

    if args.body_file:
        body = Path(args.body_file).read_text(encoding="utf-8")
    else:
        body = os.environ.get("PR_BODY", "")

    if args.changed_files_file:
        raw = Path(args.changed_files_file).read_text(encoding="utf-8")
        changed_files = [line.strip() for line in raw.splitlines() if line.strip()]
    else:
        changed_files = _git_changed_files(args.base_ref)

    errors = validate_pr(body, template_text, changed_files)
    if errors:
        for err in errors:
            print(f"::error::{err}")
        print("[x] PR check failed. Read .github/PULL_REQUEST_TEMPLATE.md for full norms.")
        return 1

    cls = parse_classification(body)
    ver = extract_template_version(template_text)
    print(f"[ok] PR body conforms to template {ver} (classification: {cls}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

Also add `pythonpath = ["."]` under `[tool.pytest.ini_options]` in `pyproject.toml` so `from checks.pr_check import ...` resolves reliably without installing a wheel.

- [ ] **Step 4: Run `just check` to verify Task 2 passes**

Run: `cd /Users/dp/Code/personal/rigel-repo-template && just check`
Expected: `ruff check`, `ruff format --check`, `ty check checks`, and all tests in `tests/unit/` pass.

- [ ] **Step 5: Commit Task 2**

```bash
git -C /Users/dp/Code/personal/rigel-repo-template add checks/pr_check.py tests/unit/test_pr_check.py pyproject.toml
git -C /Users/dp/Code/personal/rigel-repo-template commit -m "feat(checks): add stdlib PR template and classification floor checker"
```

---

### Task 3: Implement `checks/docs_check.py` (TDD)

**Files:**
- Create: `/Users/dp/Code/personal/rigel-repo-template/checks/docs_check.py`
- Create: `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_docs_check.py`

**Interfaces:**
- Produces:
  - `weighted_length(text: str) -> int`
  - `check_repo(root: Path, max_agents_units: int = 1000) -> list[str]`
  - `main(argv: list[str] | None = None) -> int` (flags: `--root PATH`, `--max-units INT`).
- Consumed by: Task 5 (copied into `template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py` and verified byte-equal).

- [ ] **Step 1: Write failing unit tests in `tests/unit/test_docs_check.py`**

```python
from pathlib import Path

from checks.docs_check import check_repo, weighted_length


def _init_minimal_valid_repo(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "# Project\n\nSee [README](README.md).\n", encoding="utf-8"
    )
    (tmp_path / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Project\n", encoding="utf-8")


def test_weighted_length_counts_english_words_and_cjk_chars() -> None:
    assert weighted_length("hello world") == 2
    assert weighted_length("你好世界") == 4
    assert weighted_length("hello 你好 world 世界") == 6


def test_valid_repo_passes_all_four_checks(tmp_path: Path) -> None:
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "docs/superpowers/specs").mkdir(parents=True)
    # Dead docs are exempt from outbound link checks.
    (tmp_path / "docs/superpowers/specs/old.md").write_text(
        "Broken [link](does-not-exist.md).\n", encoding="utf-8"
    )
    assert check_repo(tmp_path) == []


def test_claude_md_purity_accepts_optional_heading_and_rejects_prose(tmp_path: Path) -> None:
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "CLAUDE.md").write_text("# Repo\n\n@AGENTS.md\n", encoding="utf-8")
    assert check_repo(tmp_path) == []

    (tmp_path / "CLAUDE.md").write_text("@AGENTS.md\n\nExtra rule here.\n", encoding="utf-8")
    errors = check_repo(tmp_path)
    assert any("CLAUDE.md" in e for e in errors)


def test_agents_md_size_cap_boundary(tmp_path: Path) -> None:
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "AGENTS.md").write_text("字" * 1000, encoding="utf-8")
    assert check_repo(tmp_path) == []

    (tmp_path / "AGENTS.md").write_text("字" * 1001, encoding="utf-8")
    errors = check_repo(tmp_path)
    assert any("AGENTS.md" in e and "1001" in e for e in errors)


def test_living_doc_broken_link_and_code_fence_exemption(tmp_path: Path) -> None:
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "README.md").write_text(
        "Valid [agents](AGENTS.md#top) and external [web](https://example.com).\n"
        "Inline `[fake](missing1.md)` is ignored.\n"
        "```markdown\n[fenced](missing2.md)\n```\n",
        encoding="utf-8",
    )
    assert check_repo(tmp_path) == []

    (tmp_path / "README.md").write_text("Broken [doc](docs/missing.md).\n", encoding="utf-8")
    errors = check_repo(tmp_path)
    assert any("broken link" in e and "docs/missing.md" in e for e in errors)


def test_t1_blocks_living_doc_links_to_dead_records(tmp_path: Path) -> None:
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "docs/records").mkdir(parents=True)
    (tmp_path / "docs/superpowers/specs").mkdir(parents=True)
    (tmp_path / "docs/records/grill.md").write_text("# Grill\n", encoding="utf-8")
    (tmp_path / "docs/superpowers/specs/s.md").write_text("# Spec\n", encoding="utf-8")
    (tmp_path / "docs/guide.md").write_text(
        "See [grill](records/grill.md) and [spec](superpowers/specs/s.md).\n",
        encoding="utf-8",
    )
    errors = check_repo(tmp_path)
    assert len(errors) == 2
    assert all("T1" in e for e in errors)
```

- [ ] **Step 2: Run tests to verify failure**

Run: `uv run --locked pytest tests/unit/test_docs_check.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'checks.docs_check'`)

- [ ] **Step 3: Implement `checks/docs_check.py`**

Write `/Users/dp/Code/personal/rigel-repo-template/checks/docs_check.py`:

```python
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CJK_RE = re.compile(r"[一-鿿㐀-䶿]")
WORD_RE = re.compile(r"[A-Za-z0-9_]+")
FENCE_RE = re.compile(r"^```.*?^```[ \t]*$", re.MULTILINE | re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")

DEAD_PREFIXES = ("docs/records/", "docs/superpowers/")
SKIP_SCHEMES = ("http://", "https://", "mailto:", "#")


def weighted_length(text: str) -> int:
    cjk_count = len(CJK_RE.findall(text))
    word_count = len(WORD_RE.findall(text))
    return cjk_count + word_count


def _is_dead_rel(rel_posix: str) -> bool:
    return any(rel_posix.startswith(prefix) for prefix in DEAD_PREFIXES)


def _living_docs(root: Path) -> list[Path]:
    docs: list[Path] = []
    for top_name in ("AGENTS.md", "CONTRIBUTING.md", "README.md"):
        candidate = root / top_name
        if candidate.is_file():
            docs.append(candidate)
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.rglob("*.md")):
            rel = path.relative_to(root).as_posix()
            if _is_dead_rel(rel) or rel.startswith("docs/adr/"):
                continue
            docs.append(path)
    return docs


def _check_claude_purity(root: Path) -> list[str]:
    claude = root / "CLAUDE.md"
    if not claude.is_file():
        return ["CLAUDE.md is missing (expected single '@AGENTS.md' pointer)."]
    lines = [line.strip() for line in claude.read_text(encoding="utf-8").splitlines() if line.strip()]
    non_heading = [line for line in lines if not line.startswith("#")]
    headings = [line for line in lines if line.startswith("#")]
    if non_heading != ["@AGENTS.md"] or len(headings) > 1:
        return [
            "CLAUDE.md must contain only '@AGENTS.md' (and at most one optional '# ...' heading)."
        ]
    return []


def _check_agents_budget(root: Path, max_units: int) -> list[str]:
    agents = root / "AGENTS.md"
    if not agents.is_file():
        return ["AGENTS.md is missing."]
    units = weighted_length(agents.read_text(encoding="utf-8"))
    if units > max_units:
        return [
            f"AGENTS.md exceeds size cap: {units} weighted units (max {max_units}). "
            f"Move detail into CONTRIBUTING.md or docs/."
        ]
    return []


def _check_living_links(root: Path) -> list[str]:
    errors: list[str] = []
    resolved_root = root.resolve()
    for doc in _living_docs(root):
        raw = doc.read_text(encoding="utf-8")
        stripped = INLINE_CODE_RE.sub("", FENCE_RE.sub("", raw))
        doc_rel = doc.relative_to(root).as_posix()
        for target in MD_LINK_RE.findall(stripped):
            if target.startswith(SKIP_SCHEMES):
                continue
            path_part = target.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                continue
            resolved = (doc.parent / path_part).resolve()
            if not resolved.exists():
                errors.append(f"{doc_rel}: broken link target '{target}'.")
                continue
            try:
                target_rel = resolved.relative_to(resolved_root).as_posix()
            except ValueError:
                errors.append(f"{doc_rel}: link escapes repository root '{target}'.")
                continue
            if _is_dead_rel(target_rel):
                errors.append(
                    f"{doc_rel}: T1 violation — living doc must not link to dead record "
                    f"'{target_rel}' (cite by plain-text name/date instead)."
                )
    return errors


def check_repo(root: Path, max_agents_units: int = 1000) -> list[str]:
    errors: list[str] = []
    errors.extend(_check_claude_purity(root))
    errors.extend(_check_agents_budget(root, max_agents_units))
    errors.extend(_check_living_links(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run lightweight repository docs checks.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--max-units", type=int, default=1000)
    args = parser.parse_args(argv)

    errors = check_repo(Path(args.root), max_agents_units=args.max_units)
    if errors:
        for err in errors:
            print(f"[x] {err}")
        return 1
    print("[ok] docs check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run `just check` and verify `docs_check.py` passes on this repo itself**

Run:
```bash
cd /Users/dp/Code/personal/rigel-repo-template
just check
uv run --locked python checks/docs_check.py
```
Expected: All unit tests pass, lint/type clean, `[ok] docs check passed.`

- [ ] **Step 5: Commit Task 3**

```bash
git -C /Users/dp/Code/personal/rigel-repo-template add checks/docs_check.py tests/unit/test_docs_check.py
git -C /Users/dp/Code/personal/rigel-repo-template commit -m "feat(checks): add stdlib 4-rule lightweight docs checker"
```

---

### Task 4: Wire GitHub Actions Workflows (`reusable-pr-check.yml`, `pr-check.yml`, `ci.yml`)

**Files:**
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/workflows/reusable-pr-check.yml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/workflows/pr-check.yml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/.github/workflows/ci.yml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_workflows.py`

**Interfaces:**
- Produces:
  - `Rigel-yyy/rigel-repo-template/.github/workflows/reusable-pr-check.yml` (`workflow_call`, optional input `checks_ref`, job `pr-check`)
  - Dogfooded `pr-check.yml` and `ci.yml` (aggregate job `ci`)
- Consumes: `checks/pr_check.py`, `checks/docs_check.py`.

- [ ] **Step 1: Write failing workflow contract tests in `tests/unit/test_workflows.py`**

```python
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"


def _load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def test_reusable_pr_check_contract() -> None:
    raw = (WORKFLOWS / "reusable-pr-check.yml").read_text(encoding="utf-8")
    doc = yaml.safe_load(raw)
    assert "workflow_call" in doc[True]
    assert "pr-check" in doc["jobs"]
    # PR body must pass via env:, never interpolated directly into shell run:.
    for step in doc["jobs"]["pr-check"]["steps"]:
        run_block = step.get("run", "")
        assert "github.event.pull_request.body" not in run_block


def test_caller_workflows_have_no_paths_ignore_and_stable_names() -> None:
    pr_check = _load("pr-check.yml")
    assert "paths-ignore" not in (pr_check[True].get("pull_request") or {})

    ci = _load("ci.yml")
    assert "paths-ignore" not in (ci[True].get("pull_request") or {})
    assert "ci" in ci["jobs"]
```

- [ ] **Step 2: Run test to verify failure**

Run: `uv run --locked pytest tests/unit/test_workflows.py -v`
Expected: FAIL (`FileNotFoundError`)

- [ ] **Step 3: Create the three GitHub Actions workflow files**

Write `/Users/dp/Code/personal/rigel-repo-template/.github/workflows/reusable-pr-check.yml`:

```yaml
name: Reusable PR check

on:
  workflow_call:
    inputs:
      checks_ref:
        description: "Optional override ref for Rigel-yyy/rigel-repo-template checks/"
        required: false
        type: string
        default: ""

permissions:
  contents: read

jobs:
  pr-check:
    name: pr-check
    runs-on: ubuntu-latest
    steps:
      - name: Checkout caller repository
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Resolve checker ref
        id: ref
        env:
          INPUT_REF: ${{ inputs.checks_ref }}
          WORKFLOW_REF: ${{ github.workflow_ref }}
          IS_SELF: ${{ github.repository == 'Rigel-yyy/rigel-repo-template' }}
        run: |
          if [ -n "$INPUT_REF" ]; then
            echo "value=$INPUT_REF" >> "$GITHUB_OUTPUT"
          elif [ "$IS_SELF" = "true" ]; then
            echo "value=SELF" >> "$GITHUB_OUTPUT"
          else
            parsed="${WORKFLOW_REF##*@}"
            echo "value=${parsed:-main}" >> "$GITHUB_OUTPUT"
          fi

      - name: Checkout template checks/
        if: steps.ref.outputs.value != 'SELF'
        uses: actions/checkout@v4
        with:
          repository: Rigel-yyy/rigel-repo-template
          ref: ${{ steps.ref.outputs.value }}
          path: _template_checks
          sparse-checkout: checks
          persist-credentials: false

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Run PR contract checker
        env:
          PR_BODY: ${{ github.event.pull_request.body }}
          BASE_REF: ${{ github.base_ref }}
          CHECKER_ROOT: ${{ steps.ref.outputs.value == 'SELF' && '.' || '_template_checks' }}
        run: |
          python3 "${CHECKER_ROOT}/checks/pr_check.py" \
            --template .github/PULL_REQUEST_TEMPLATE.md \
            --base-ref "$BASE_REF"
```

Write `/Users/dp/Code/personal/rigel-repo-template/.github/workflows/pr-check.yml`:

```yaml
name: PR check

on:
  pull_request:
    types: [opened, edited, reopened, synchronize]

concurrency:
  group: pr-check-${{ github.event.pull_request.number }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  call-pr-check:
    uses: ./.github/workflows/reusable-pr-check.yml
```

Write `/Users/dp/Code/personal/rigel-repo-template/.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: astral-sh/setup-uv@v5
      - run: uv python install 3.12
      - run: uv sync --locked
      - uses: pnpm/action-setup@v4
        with:
          version: 10
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: uv run --locked ruff check checks tests
      - run: uv run --locked ruff format --check checks tests
      - run: uv run --locked ty check checks
      - run: uv run --locked python checks/docs_check.py
      - run: uv run --locked pytest -q

  ci:
    needs: [python]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - name: Verify all required jobs succeeded
        env:
          RESULT_PYTHON: ${{ needs.python.result }}
        run: |
          if [ "$RESULT_PYTHON" != "success" ]; then
            echo "[x] python job did not succeed: $RESULT_PYTHON"
            exit 1
          fi
          echo "[ok] all CI jobs succeeded"
```

- [ ] **Step 4: Run `just check`**

Run: `cd /Users/dp/Code/personal/rigel-repo-template && just check`
Expected: PASS.

- [ ] **Step 5: Commit Task 4**

```bash
git -C /Users/dp/Code/personal/rigel-repo-template add .github/workflows/ tests/unit/test_workflows.py
git -C /Users/dp/Code/personal/rigel-repo-template commit -m "ci: add reusable-pr-check workflow and dogfooded CI"
```

---

### Task 5: Author `copier.yml`, `template/` Tree, and Render Matrix Integration Tests

**Files:**
- Create: `/Users/dp/Code/personal/rigel-repo-template/copier.yml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{{ _copier_conf.answers_file }}.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/AGENTS.md.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/CLAUDE.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/CONTEXT.md.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/CONTRIBUTING.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/README.md.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.gitignore.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.pre-commit-config.yaml.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/justfile.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/ISSUE_TEMPLATE/issue.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/ISSUE_TEMPLATE/config.yml`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/PULL_REQUEST_TEMPLATE.md`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/labels.json`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/workflows/pr-check.yml.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/.github/workflows/ci.yml.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/docs/adr/.gitkeep`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/docs/records/.gitkeep`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/docs/superpowers/specs/.gitkeep`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/docs/superpowers/plans/.gitkeep`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_python %}pyproject.toml{% endif %}.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_python %}src{% endif %}/{{ package_name }}/__init__.py.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_python %}tests{% endif %}/unit/test_smoke.py.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_python %}tests{% endif %}/integration/.gitkeep`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_python %}tests{% endif %}/e2e/.gitkeep`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_web_ts %}web{% endif %}/package.json.jinja`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_web_ts %}web{% endif %}/tsconfig.json`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_web_ts %}web{% endif %}/biome.json`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_web_ts %}web{% endif %}/src/index.ts`
- Create: `/Users/dp/Code/personal/rigel-repo-template/template/{% if use_web_ts %}web{% endif %}/tests/smoke.test.ts`
- Modify: `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_docs_check.py` (add `test_docs_check_sync`)
- Modify: `/Users/dp/Code/personal/rigel-repo-template/tests/unit/test_repo_contracts.py` (add root-vs-template sync assertions)
- Create: `/Users/dp/Code/personal/rigel-repo-template/tests/integration/test_template_render.py`

**Interfaces:**
- Produces: complete Copier template (`copier.yml` + `template/`).
- Consumes: root `.github/{ISSUE_TEMPLATE/issue.md,PULL_REQUEST_TEMPLATE.md,labels.json}`, `checks/docs_check.py`, `reusable-pr-check.yml`.

- [ ] **Step 1: Write failing integration test `tests/integration/test_template_render.py` and sync assertions**

Write `/Users/dp/Code/personal/rigel-repo-template/tests/integration/test_template_render.py`:

```python
import json
import subprocess
import tomllib
from pathlib import Path

import copier
import yaml

from checks.docs_check import check_repo

REPO_ROOT = Path(__file__).resolve().parents[2]


def _render(dst: Path, data: dict) -> None:
    copier.run_copy(
        str(REPO_ROOT),
        dst,
        data=data,
        defaults=True,
        unsafe=False,
    )


def test_render_python_default_passes_real_toolchain(tmp_path: Path) -> None:
    dst = tmp_path / "my-cool-app"
    _render(
        dst,
        {
            "project_name": "My Cool App",
            "project_slug": "my-cool-app",
            "description": "Demo Python repository",
        },
    )
    assert (dst / "src/my_cool_app/__init__.py").is_file()
    assert not (dst / "web").exists()
    assert not (dst / ".github/scripts").exists()
    assert check_repo(dst) == []

    pyproject = tomllib.loads((dst / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["name"] == "my-cool-app"

    ci = yaml.safe_load((dst / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert "python" in ci["jobs"]
    assert "web" not in ci["jobs"]
    assert ci["jobs"]["ci"]["needs"] == ["python"]

    # Exercise real rendered justfile setup -> check -> test (including empty integration dir rc=5).
    subprocess.run(["just", "setup"], cwd=dst, check=True)
    subprocess.run(["just", "check"], cwd=dst, check=True)
    subprocess.run(["just", "test"], cwd=dst, check=True)


def test_render_fullstack_with_docs_check(tmp_path: Path) -> None:
    dst = tmp_path / "full-app"
    _render(
        dst,
        {
            "project_name": "Full App",
            "project_slug": "full-app",
            "description": "Python plus TypeScript web repo",
            "use_python": True,
            "use_web_ts": True,
            "use_docs_check": True,
            "use_auto_inbox": True,
        },
    )
    assert (dst / "web/biome.json").is_file()
    assert (dst / "web/tsconfig.json").is_file()
    assert (dst / ".github/scripts/docs_check.py").is_file()
    assert "## Auto Inbox" in (dst / "AGENTS.md").read_text(encoding="utf-8")

    pkg = json.loads((dst / "web/package.json").read_text(encoding="utf-8"))
    assert "biome check ." in pkg["scripts"]["check"]
    assert "tsc --noEmit" in pkg["scripts"]["check"]

    ci = yaml.safe_load((dst / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert set(ci["jobs"]["ci"]["needs"]) == {"python", "web", "docs"}

    subprocess.run(["python3", ".github/scripts/docs_check.py"], cwd=dst, check=True)


def test_render_minimal_has_valid_ci_without_empty_needs(tmp_path: Path) -> None:
    dst = tmp_path / "notes-repo"
    _render(
        dst,
        {
            "project_name": "Notes Repo",
            "project_slug": "notes-repo",
            "description": "Minimal governance-only repo",
            "use_python": False,
            "use_web_ts": False,
            "use_docs_check": False,
        },
    )
    assert not (dst / "pyproject.toml").exists()
    assert not (dst / "src").exists()
    assert not (dst / "web").exists()
    assert check_repo(dst) == []

    ci = yaml.safe_load((dst / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert "needs" not in ci["jobs"]["ci"]
    subprocess.run(["just", "check"], cwd=dst, check=True)
    subprocess.run(["just", "test"], cwd=dst, check=True)
```

Also append `test_docs_check_sync` to `tests/unit/test_docs_check.py`:

```python
def test_docs_check_sync() -> None:
    repo = Path(__file__).resolve().parents[2]
    canonical = (repo / "checks/docs_check.py").read_bytes()
    template_copy = (
        repo / "template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py"
    )
    assert template_copy.is_file() and not template_copy.is_symlink()
    assert template_copy.read_bytes() == canonical
```

And append `test_template_governance_files_match_root` to `tests/unit/test_repo_contracts.py`:

```python
def test_template_governance_files_match_root() -> None:
    for rel in (
        ".github/ISSUE_TEMPLATE/issue.md",
        ".github/ISSUE_TEMPLATE/config.yml",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/labels.json",
        "CLAUDE.md",
        "CONTRIBUTING.md",
    ):
        assert (ROOT / "template" / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
```

- [ ] **Step 2: Write `copier.yml` and all files under `template/`**

Write `/Users/dp/Code/personal/rigel-repo-template/copier.yml`:

```yaml
_min_copier_version: "9.8.0"
_subdirectory: template
_answers_file: .copier-answers.yml

_skip_if_exists:
  - AGENTS.md
  - CLAUDE.md
  - CONTEXT.md
  - README.md
  - .gitignore
  - .pre-commit-config.yaml
  - justfile
  - pyproject.toml
  - src/**
  - tests/**
  - web/**
  - docs/**/.gitkeep

project_name:
  type: str
  help: Human-readable project name (e.g. "My Tool")
  validator: "{% if not project_name.strip() %}project_name must not be empty{% endif %}"

project_slug:
  type: str
  help: Repository slug in kebab-case (e.g. "my-tool")
  default: "{{ project_name | lower | replace(' ', '-') | replace('_', '-') }}"
  validator: "{% if not (project_slug | regex_search('^[a-z0-9][a-z0-9-]*$')) %}must match ^[a-z0-9][a-z0-9-]*${% endif %}"

description:
  type: str
  help: One-line summary of the repository
  validator: "{% if not description.strip() %}description must not be empty{% endif %}"

github_owner:
  type: str
  help: GitHub owner (user or org)
  default: Rigel-yyy

use_python:
  type: bool
  help: Enable root Python toolchain (uv + ruff + ty + pytest)
  default: true

package_name:
  type: str
  when: "{{ use_python }}"
  help: Python import package name under src/
  default: "{{ project_slug | replace('-', '_') }}"
  validator: "{% if not (package_name | regex_search('^[a-z][a-z0-9_]*$')) %}must be valid snake_case identifier{% endif %}"

python_version:
  type: str
  when: "{{ use_python }}"
  help: Minimum and CI Python version
  default: "3.12"

use_web_ts:
  type: bool
  help: Enable TypeScript web/ stack (pnpm + biome + tsc + vitest)
  default: false

use_docs_check:
  type: bool
  help: Enable offline 4-rule lightweight docs checker in just check and CI
  default: false

use_auto_inbox:
  type: bool
  help: Include Auto Inbox coordinate block placeholder in AGENTS.md
  default: false

workflow_ref:
  type: str
  help: Git ref for Rigel-yyy/rigel-repo-template reusable workflows
  default: v1
```

Write `template/{{ _copier_conf.answers_file }}.jinja`:

```jinja
# Changes here will be overwritten by Copier; do not edit manually.
{{ _copier_answers | to_nice_yaml -}}
```

Copy identical root files into `template/`:
- `CLAUDE.md` -> `template/CLAUDE.md`
- `CONTRIBUTING.md` -> `template/CONTRIBUTING.md`
- `.github/ISSUE_TEMPLATE/issue.md` -> `template/.github/ISSUE_TEMPLATE/issue.md`
- `.github/ISSUE_TEMPLATE/config.yml` -> `template/.github/ISSUE_TEMPLATE/config.yml`
- `.github/PULL_REQUEST_TEMPLATE.md` -> `template/.github/PULL_REQUEST_TEMPLATE.md`
- `.github/labels.json` -> `template/.github/labels.json`
- `checks/docs_check.py` -> `template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py`

Write `template/AGENTS.md.jinja`:

```markdown
# {{ project_name }}

Instructions for coding agents working in this repository. Claude Code loads this file through `CLAUDE.md`; other harnesses read it directly.

## What this repo is

{{ description }}

## Layout

{% if use_python -%}
- `src/{{ package_name }}/`: Python source package.
- `tests/{unit,integration,e2e}/`: tiered pytest suites.
{% endif -%}
{% if use_web_ts -%}
- `web/`: TypeScript frontend (`pnpm` + `biome` + `tsc` + `vitest`).
{% endif -%}
- `docs/adr/`: architectural decision records (terminal, citable).
- `docs/superpowers/{specs,plans}/` and `docs/records/`: point-in-time design records (dead; never link from living docs).

## Hard rules

1. Run `just check` before committing or opening a pull request.
2. Any linter or type exemption outside tests carries a `CONTRACT(<name>):` or `WORKAROUND(<topic>):` comment marking it as not to be imitated.
3. Never apply or remove issue routing labels (`mechanical`, `needs-design`) or remove `needs-triage`; routing is human-only.
4. Keep `.ai/` out of version control and never cite files inside `.ai/` as authority.

## Commands

- `just setup` -> install local dependencies
- `just check` -> fast static checks and unit tests
- `just test` -> full check and test suite
- `just sync-labels` -> idempotently sync `.github/labels.json` to GitHub

## Further reading

- Collaboration norms, wording contract, and label taxonomy: [CONTRIBUTING.md](CONTRIBUTING.md)
- Ratified domain vocabulary: [CONTEXT.md](CONTEXT.md)
- Human overview: [README.md](README.md)
{% if use_auto_inbox %}
## Auto Inbox

Pending-issue intake queue backed by Feishu Base; procedure owned by user-level skill `auto-inbox`.

```text
base_token:
table_id:
form_url:
```
{% endif -%}
```

Write `template/CONTEXT.md.jinja`:

```markdown
# CONTEXT — {{ project_name }}

Ratified domain and process vocabulary. Only human-approved `behavior` PRs add or redefine terms here; touching `CONTEXT.md` triggers the PR classification floor.

## Domain vocabulary

| Term | Meaning (one line) |
|---|---|
| {{ project_name }} | {{ description }} |

## Process vocabulary

| Term | Meaning (one line) |
|---|---|
| Classification (`分级`) | PR self-declared class (`behavior`, `mechanical`, `docs`); diff shape enforces a floor |
| Capability delta | One-screen statement of observable behavior changes and explicit `Out of scope` exclusions |
| Spec delta | Condensed design decisions written as choice points with rejected alternatives in parentheses |
| Merge Danger | Effect-level reversibility (`Door: one-way` or `two-way`), external contract impact, and blast radius |
| Dual release (`双放行`) | Human gate for unattended agent execution on an issue: `needs-triage` absent AND `mechanical` present |
```

Write `template/README.md.jinja`:

```markdown
# {{ project_name }}

{{ description }}

## Quickstart

```bash
just setup
just check
just test
```

## Documentation

- Agent entry router: [AGENTS.md](AGENTS.md)
- Collaboration contract and label taxonomy: [CONTRIBUTING.md](CONTRIBUTING.md)
- Ratified domain terminology: [CONTEXT.md](CONTEXT.md)
```

Write `template/.gitignore.jinja`:

```gitignore
# Agent scratchpad (zero authority)
.ai/
.orca/
.superpowers/

# OS / editors
.DS_Store
Thumbs.db
{% if use_python %}
# Python
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
dist/
{% endif %}{% if use_web_ts %}
# Web (TypeScript / pnpm)
web/node_modules/
web/dist/
{% endif -%}
```

Write `template/.pre-commit-config.yaml.jinja`:

```yaml
# Local fast feedback; CI remains the authoritative gate.
# Install: uvx pre-commit install
{% if not use_python and not use_web_ts %}repos: []
{% else %}repos:
{% if use_python %}  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.11.0
    hooks:
      - id: ruff-check
        files: ^(src|tests)/
      - id: ruff-format
        files: ^(src|tests)/
  - repo: local
    hooks:
      - id: ty-check
        name: ty check (src/)
        entry: uv run --locked ty check src/
        language: system
        files: ^src/
        pass_filenames: false
{% endif %}{% if use_web_ts %}  - repo: local
    hooks:
      - id: biome-check
        name: biome check (web/)
        entry: pnpm --dir web run check
        language: system
        files: ^web/
        pass_filenames: false
{% endif %}{% endif -%}
```

Write `template/justfile.jinja`:

```just
set shell := ["bash", "-cu"]
set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

default:
    just --list

setup:
{% if use_python %}    uv sync
{% endif %}{% if use_web_ts %}    pnpm --dir web install
{% endif %}{% if not use_python and not use_web_ts %}    @echo "[ok] no runtime toolchain enabled"
{% else %}    @echo "[ok] setup complete; run 'uvx pre-commit install' to enable local hooks"
{% endif %}
{% if use_python %}
check-python:
    uv run --locked ruff check src tests
    uv run --locked ruff format --check src tests
    uv run --locked ty check src
    uv run --locked pytest tests/unit -q
{% endif %}{% if use_web_ts %}
check-web:
    pnpm --dir web run check
    pnpm --dir web run test
{% endif %}{% if use_docs_check %}
check-docs:
    python3 .github/scripts/docs_check.py
{% endif %}
check:{% if use_python %} check-python{% endif %}{% if use_web_ts %} check-web{% endif %}{% if use_docs_check %} check-docs{% endif %}
{% if not use_python and not use_web_ts and not use_docs_check %}    @echo "[ok] no checks configured"
{% endif %}
test: check
{% if use_python %}    @bash -c 'uv run --locked pytest tests/integration tests/e2e -q; rc=$?; if [ "$rc" -eq 5 ]; then echo "[ok] no integration/e2e tests yet"; exit 0; fi; exit "$rc"'
{% endif %}
sync-labels:
    python3 -c 'import json, subprocess; [subprocess.run(["gh", "label", "create", l["name"], "--description", l["description"], "--color", l["color"], "--force"], check=True) for l in json.load(open(".github/labels.json", encoding="utf-8"))]'
```

`template/.github/workflows/pr-check.yml.jinja`:

```yaml
name: PR check

on:
  pull_request:
    types: [opened, edited, reopened, synchronize]

concurrency:
  group: pr-check-${{ "{{" }} github.event.pull_request.number {{ "}}" }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  call-pr-check:
    uses: Rigel-yyy/rigel-repo-template/.github/workflows/reusable-pr-check.yml@{{ workflow_ref }}
```

`template/.github/workflows/ci.yml.jinja`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
{% if use_python %}  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv python install {{ python_version }}
      - run: uv sync --locked
      - run: uv run --locked ruff check src tests
      - run: uv run --locked ruff format --check src tests
      - run: uv run --locked ty check src
      - run: uv run --locked pytest -q

{% endif %}{% if use_web_ts %}  web:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: web
    steps:
      - uses: actions/checkout@v4
      - uses: pnpm/action-setup@v4
        with:
          version: 10
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
          cache: pnpm
          cache-dependency-path: web/pnpm-lock.yaml
      - run: pnpm install --frozen-lockfile
      - run: pnpm run check
      - run: pnpm run test

{% endif %}{% if use_docs_check %}  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python3 .github/scripts/docs_check.py

{% endif %}  ci:
{% set enabled_jobs = [] %}{% if use_python %}{% set _ = enabled_jobs.append("python") %}{% endif %}{% if use_web_ts %}{% set _ = enabled_jobs.append("web") %}{% endif %}{% if use_docs_check %}{% set _ = enabled_jobs.append("docs") %}{% endif %}{% if enabled_jobs %}    needs: [{{ enabled_jobs | join(", ") }}]
    if: always()
{% endif %}    runs-on: ubuntu-latest
    steps:
      - name: Aggregate CI results
{% if enabled_jobs %}        env:
          NEEDS_JSON: ${{ "{{" }} toJSON(needs) {{ "}}" }}
        run: |
          python3 -c 'import json, os, sys; needs = json.loads(os.environ["NEEDS_JSON"]); failed = [k for k, v in needs.items() if v.get("result") != "success"]; sys.exit(f"[x] failed jobs: {failed}") if failed else print("[ok] all CI jobs succeeded")'
{% else %}        run: echo "[ok] minimal repository CI passed"
{% endif %}
```

`template/{% if use_python %}pyproject.toml{% endif %}.jinja`:

```toml
[project]
name = "{{ project_slug }}"
version = "0.1.0"
description = "{{ description }}"
requires-python = ">={{ python_version }}"
dependencies = []

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/{{ package_name }}"]

[dependency-groups]
dev = [
  "pytest>=8.3.0",
  "ruff>=0.11.0",
  "ty>=0.0.1a1",
]

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py{{ python_version | replace('.', '') }}"

[tool.ruff.lint]
select = [
  "E", "F", "W", "I", "N", "UP", "B", "SIM", "C4", "PTH", "RUF",
  "RET", "PERF", "TC", "ARG", "PLC0415", "T201",
  "C901", "PLR0911", "PLR0912", "PLR0913", "PLR0915", "PLR0917",
]
ignore = ["RUF001", "RUF002", "RUF003"]

[tool.ruff.lint.mccabe]
max-complexity = 20

[tool.ruff.lint.pylint]
max-returns = 8
max-branches = 25
max-statements = 80
max-args = 8
max-positional-args = 6

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["ARG", "T201", "PLC0415"]
```

`template/{% if use_python %}src{% endif %}/{{ package_name }}/__init__.py.jinja`:

```python
"""{{ description }}"""

__version__ = "0.1.0"
```

`template/{% if use_python %}tests{% endif %}/unit/test_smoke.py.jinja`:

```python
import {{ package_name }}


def test_package_exposes_version() -> None:
    assert {{ package_name }}.__version__ == "0.1.0"
```

`template/{% if use_web_ts %}web{% endif %}/package.json.jinja`:

```json
{
  "name": "{{ project_slug }}-web",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "packageManager": "pnpm@10.0.0",
  "scripts": {
    "check": "biome check . && tsc --noEmit",
    "format": "biome check --write .",
    "test": "vitest run"
  },
  "devDependencies": {
    "@biomejs/biome": "^2.0.0",
    "typescript": "^5.8.0",
    "vitest": "^3.1.0"
  }
}
```

`template/{% if use_web_ts %}web{% endif %}/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitOverride": true,
    "noEmit": true,
    "skipLibCheck": true
  },
  "include": ["src", "tests"]
}
```

`template/{% if use_web_ts %}web{% endif %}/biome.json`:

```json
{
  "$schema": "https://biomejs.dev/schemas/2.0.0/schema.json",
  "formatter": {
    "enabled": true,
    "indentStyle": "space",
    "indentWidth": 2,
    "lineWidth": 100
  },
  "linter": {
    "enabled": true,
    "rules": {
      "recommended": true,
      "complexity": {
        "noExcessiveCognitiveComplexity": {
          "level": "error",
          "options": {
            "maxAllowedComplexity": 20
          }
        }
      }
    }
  }
}
```

`template/{% if use_web_ts %}web{% endif %}/src/index.ts`:

```ts
export function greet(name: string): string {
  return `hello, ${name}`;
}
```

`template/{% if use_web_ts %}web{% endif %}/tests/smoke.test.ts`:

```ts
import { describe, expect, it } from "vitest";
import { greet } from "../src/index";

describe("greet", () => {
  it("formats a greeting", () => {
    expect(greet("world")).toBe("hello, world");
  });
});
```

- [ ] **Step 3: Run `just test` against the live template working tree**

Run: `cd /Users/dp/Code/personal/rigel-repo-template && just test`
Expected: All unit tests (`test_repo_contracts`, `test_pr_check`, `test_docs_check`, `test_workflows`) and all 3 `test_template_render.py` integration tests pass.

- [ ] **Step 4: Commit Task 5**

```bash
git -C /Users/dp/Code/personal/rigel-repo-template add copier.yml template/ tests/unit/test_docs_check.py tests/unit/test_repo_contracts.py tests/integration/test_template_render.py
git -C /Users/dp/Code/personal/rigel-repo-template commit -m "feat(template): add Copier template with orthogonal capability flags"
```

---

### Task 6: Add Copier Upgrade (`copier update`), Hot-Plug, and Brownfield Adoption Tests

**Files:**
- Create: `/Users/dp/Code/personal/rigel-repo-template/tests/integration/test_template_update.py`
- Create: `/Users/dp/Code/personal/rigel-repo-template/tests/integration/test_template_adopt.py`

**Interfaces:**
- Consumes: `copier.yml` and `template/` from Task 5.
- Produces: regression tests proving (a) `copier update -d use_web_ts=true` hot-plugs `web/` cleanly without touching custom Python code or `AGENTS.md`, and (b) `copier copy` onto a brownfield repo preserves every existing seed file byte-for-byte.

- [ ] **Step 1: Write `tests/integration/test_template_update.py`**

```python
import shutil
import subprocess
from pathlib import Path

import copier
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )


def _init_git_repo(path: Path) -> None:
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "user.name", "Test User")


def test_copier_update_hot_plugs_web_ts_without_clobbering_python(tmp_path: Path) -> None:
    # Clone the template into a tagged local copy so copier update has a clean tag ref.
    tpl_copy = tmp_path / "tpl"
    shutil.copytree(REPO_ROOT, tpl_copy, ignore=shutil.ignore_patterns(".venv", ".ruff_cache", ".pytest_cache"))
    _git(tpl_copy, "tag", "-f", "v0.1.0")

    project = tmp_path / "demo-app"
    copier.run_copy(
        str(tpl_copy),
        project,
        data={
            "project_name": "Demo App",
            "project_slug": "demo-app",
            "description": "Hot-plug update test",
            "use_python": True,
            "use_web_ts": False,
        },
        defaults=True,
        vcs_ref="v0.1.0",
    )
    _init_git_repo(project)
    custom_agents = (project / "AGENTS.md").read_text(encoding="utf-8") + "\nCustom note.\n"
    (project / "AGENTS.md").write_text(custom_agents, encoding="utf-8")
    custom_init = '"""Custom module."""\n\nVALUE = 42\n'
    (project / "src/demo_app/__init__.py").write_text(custom_init, encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-m", "chore: initial project")

    copier.run_update(
        project,
        data={"use_web_ts": True},
        defaults=True,
        overwrite=True,
        vcs_ref="v0.1.0",
    )

    assert (project / "AGENTS.md").read_text(encoding="utf-8") == custom_agents
    assert (project / "src/demo_app/__init__.py").read_text(encoding="utf-8") == custom_init
    assert (project / "web/biome.json").is_file()
    ci = yaml.safe_load((project / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert "web" in ci["jobs"]
    assert "python" in ci["jobs"]
```

- [ ] **Step 2: Write `tests/integration/test_template_adopt.py`**

```python
from pathlib import Path

import copier

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_brownfield_adoption_preserves_all_existing_seed_files(tmp_path: Path) -> None:
    repo = tmp_path / "legacy-repo"
    repo.mkdir()
    existing_seeds = {
        "AGENTS.md": "# Legacy Agents\n",
        "CLAUDE.md": "# Legacy Claude instructions\n",
        "CONTEXT.md": "# Legacy Context\n",
        "README.md": "# Legacy Readme\n",
        ".gitignore": "*.log\n",
        ".pre-commit-config.yaml": "repos: []\n",
        "justfile": "check:\n    echo legacy\n",
        "pyproject.toml": '[project]\nname = "legacy-repo"\n',
    }
    for rel, content in existing_seeds.items():
        (repo / rel).write_text(content, encoding="utf-8")

    copier.run_copy(
        str(REPO_ROOT),
        repo,
        data={
            "project_name": "Legacy Repo",
            "project_slug": "legacy-repo",
            "description": "Existing project adopting template",
            "use_python": True,
            "use_web_ts": False,
            "use_docs_check": True,
        },
        defaults=True,
    )

    for rel, expected in existing_seeds.items():
        assert (repo / rel).read_text(encoding="utf-8") == expected, f"clobbered {rel}"

    for managed in (
        ".copier-answers.yml",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/ISSUE_TEMPLATE/issue.md",
        ".github/labels.json",
        ".github/workflows/pr-check.yml",
        ".github/scripts/docs_check.py",
        "CONTRIBUTING.md",
    ):
        assert (repo / managed).is_file(), f"missing managed file {managed}"
```

- [ ] **Step 3: Run `just test`**

Run: `cd /Users/dp/Code/personal/rigel-repo-template && just test`
Expected: All unit and integration tests pass.

- [ ] **Step 4: Commit Task 6**

```bash
git -C /Users/dp/Code/personal/rigel-repo-template add tests/integration/test_template_update.py tests/integration/test_template_adopt.py
git -C /Users/dp/Code/personal/rigel-repo-template commit -m "test: verify copier update hot-plug and brownfield seed preservation"
```

---

### Task 7: Add Generic Workflow Skills (`open-issue`, `pr-workflow`, `repo-adopt`) to `.dotfiles`

**Files (in `/Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo/`):**
- Create: `shared/claude/.claude/skills/open-issue/SKILL.md`
- Create: `shared/claude/.claude/skills/pr-workflow/SKILL.md`
- Create: `shared/claude/.claude/skills/repo-adopt/SKILL.md`
- Modify: `tests/test_skill_compatibility.py`

**Interfaces:**
- Consumes: target repo's `.github/ISSUE_TEMPLATE/issue.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `CONTRIBUTING.md`, `.github/labels.json`, and `Rigel-yyy/rigel-repo-template`.
- Produces: three cross-harness first-party skills deployed automatically via `.dotfiles` symlink-scan (no `configs.json` edits).

- [ ] **Step 1: Write failing compatibility tests in `.dotfiles/tests/test_skill_compatibility.py`**

Append to `SkillCompatibilityTests` in `/Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo/tests/test_skill_compatibility.py`:

```python
    def test_repo_workflow_skills_are_harness_neutral_and_schema_delegating(self):
        expected_phrases = {
            "open-issue": (".github/ISSUE_TEMPLATE/issue.md", "needs-triage"),
            "pr-workflow": (".github/PULL_REQUEST_TEMPLATE.md", "CONTRIBUTING.md"),
            "repo-adopt": ("Rigel-yyy/rigel-repo-template", "WORKAROUND(migration):"),
        }
        for skill_name, phrases in expected_phrases.items():
            path = SKILLS / skill_name / "SKILL.md"
            self.assertTrue(path.is_file(), f"missing skill {skill_name}")
            content = path.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("---\n"))
            for harness_term in ("AskUserQuestion", "Read tool", "Write tool", "用 Read", "用 Write"):
                self.assertNotIn(harness_term, content, f"{skill_name} contains {harness_term}")
            for phrase in phrases:
                self.assertIn(phrase, content, f"{skill_name} missing {phrase}")
```

- [ ] **Step 2: Run `.dotfiles` unittest to verify failure**

Run: `python3 -m unittest tests/test_skill_compatibility.py -v` (in `/Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo`)
Expected: FAIL (`AssertionError: False is not true : missing skill open-issue`)

- [ ] **Step 3: Author the three generic skills**

Write `shared/claude/.claude/skills/open-issue/SKILL.md`:

```markdown
---
name: open-issue
description: Use when asked to open, file, or track a GitHub issue via gh CLI in a repository that carries a structured issue template. Reads the repository's template and CONTRIBUTING.md dynamically instead of hardcoding schemas, and enforces the human-only Routing label boundary.
---

# Open Issue

Procedure half of GitHub issue authoring. The target repository's `.github/ISSUE_TEMPLATE/issue.md` owns the body schema and authoring rules; `CONTRIBUTING.md` owns the label taxonomy. Never copy or memorize a repo's schema across repositories.

## Procedure

1. Identify the repository with `gh repo view --json nameWithOwner,defaultBranchRef`.
2. Read `.github/ISSUE_TEMPLATE/issue.md` and `CONTRIBUTING.md` in the current repository.
   - If `.github/ISSUE_TEMPLATE/issue.md` exists, follow its HTML comment rules verbatim and copy its top watermark comment (`<!-- issue tpl:... -->`) onto the first line of the issue body.
   - If the repository has no `.github/ISSUE_TEMPLATE/issue.md` (legacy repo), state that explicitly and ask the user whether to file a plain issue or adopt the template first.
3. Choose exactly one Type label (`bug`, `enhancement`, or `question`). Add `area:*` labels only if the repository's `CONTRIBUTING.md` explicitly defines an Area label table.
4. Draft the issue body in a temporary file, checking before filing:
   - Required sections present and visible (for `issue tpl:v1`: `## 议题与背景`, `## 期望结果与范围`, `## 讨论与依据`).
   - Core example opens `## 期望结果与范围` when example-expressible.
   - Prose is one line per paragraph (no hard column wrapping), written in the language specified by `CONTRIBUTING.md`.
   - Unknowns are stated explicitly rather than fabricated.
5. Create the issue with `gh issue create --repo <owner/repo> --title "<summary>" --label "<type>" --label "needs-triage" --body-file <file>`.

## Hard boundaries

- Never apply or remove `mechanical` or `needs-design`, and never remove `needs-triage`. Routing labels are human-only.
- Never combine multiple Type labels (`bug` + `enhancement`).
- Never author from memory without reading the repository's current template file.
```

Write `shared/claude/.claude/skills/pr-workflow/SKILL.md`:

```markdown
---
name: pr-workflow
description: Use when explicitly asked to create, inspect, edit, retarget, mark ready, merge, or restack a pull request via gh CLI. Reads the target repository's .github/PULL_REQUEST_TEMPLATE.md and CONTRIBUTING.md dynamically, guards dirty worktrees, checks classification floors, and handles ordinary or stacked PRs.
---

# PR Workflow

Procedure half of the pull-request lifecycle. The target repository's `.github/PULL_REQUEST_TEMPLATE.md` owns the body schema and `CONTRIBUTING.md` owns merge policy and classification floor rules.

## When to use

Invoke only for explicit PR operations (open, view, edit, retarget, mark ready, merge, restack). Do not infer PR write intent from questions about branch state or code diffs.

## Procedure

1. Inspect repository state before any action:
   - Run `gh repo view --json nameWithOwner,defaultBranchRef` and `git fetch`.
   - Check `git status --short`. A dirty working tree blocks all PR writes (create, edit, ready, merge, rebase); stop and ask the user how to proceed rather than committing implicitly.
2. Read `.github/PULL_REQUEST_TEMPLATE.md` and `CONTRIBUTING.md`. If a template-managed repository is missing them unexpectedly, report the missing files and stop rather than inventing policy.
3. Determine ordinary vs stacked PR:
   - Treat as stacked only when the user names a parent PR/base or GitHub shows an open PR whose `headRefName` is the current branch's base; otherwise target the default branch.
4. Before creating or editing a PR body:
   - Inspect `git diff --name-only <base>...HEAD` against the classification floor in `CONTRIBUTING.md` / the template (`src/`, `web/src/`, `pyproject.toml`, `web/package.json`, `CONTEXT.md` forbid `mechanical` or `docs`).
   - Copy the template watermark comment verbatim (`<!-- pr tpl:... -->`).
   - Fill every required section for `behavior` PRs and delete all angle-bracket placeholders; use short form only when `mechanical` or `docs` is legal.
5. Open new PRs as drafts (`gh pr create --draft --base <base> --title "<title>" --body-file <file>`), then report the PR URL and check status.
6. When merging, verify required checks are green and use `--squash` by default unless `CONTRIBUTING.md` specifies an exception.
```

Write `shared/claude/.claude/skills/repo-adopt/SKILL.md`:

```markdown
---
name: repo-adopt
description: Use when asked to migrate or adopt an existing repository onto Rigel-yyy/rigel-repo-template. Runs non-destructive Copier overlay on a dedicated branch and guides one-time semantic reconciliation of AGENTS.md, CLAUDE.md, pyproject.toml, justfile, and labels.
---

# Repo Adopt

Non-destructive brownfield adoption workflow for bringing an existing repository onto `Rigel-yyy/rigel-repo-template`.

## Procedure

1. Verify a clean working tree (`git status --short`). If dirty, stop and ask the user before making changes.
2. Create a dedicated adoption branch: `git checkout -b chore/adopt-repo-template`.
3. Inspect the repository's existing stack (Python, TypeScript `web/`, existing docs, Auto Inbox) and run Copier overlay:
   ```bash
   uvx copier copy gh:Rigel-yyy/rigel-repo-template .
   ```
   Choose capability flags matching the repository's actual stack. Verify via `git status` and `git diff` that no existing seed files were overwritten.
4. Perform one-time semantic reconciliation:
   - **Entry router:** merge legacy `CLAUDE.md` instructions into `AGENTS.md` (keep `AGENTS.md` under 1,000 weighted units) and replace `CLAUDE.md` with `@AGENTS.md`.
   - **Static gates:** align `pyproject.toml` ruff/ty baselines; quarantine legacy violations under `[tool.ruff.lint.per-file-ignores]` with `WORKAROUND(migration):` comments stating the removal condition instead of mixing large refactors into the adoption PR.
   - **Command surface:** update `justfile` to expose `setup`, `check`, `test`, and `sync-labels` wrapping the repository's real commands.
   - **Docs and scratchpad:** add `.ai/` to `.gitignore` and ensure `docs/adr/` and `docs/superpowers/{specs,plans}/` exist without relocating legacy docs.
5. Run `just check` (and `python3 .github/scripts/docs_check.py` if `use_docs_check` was enabled) and confirm all checks pass.
6. Open a draft PR via the `pr-workflow` skill. After merge, remind the user to run `just sync-labels` and enable branch protection for `ci` and `pr-check`.
```

- [ ] **Step 4: Run `.dotfiles` full local gate**

Run (in `/Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo`):
```bash
python3 -m unittest discover -s tests
python3 scripts/check.py
python3 scripts/docs.py --check
```
Expected: All three commands exit 0.

- [ ] **Step 5: Commit Task 7 in `.dotfiles` worktree**

```bash
git -C /Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo add shared/claude/.claude/skills/open-issue shared/claude/.claude/skills/pr-workflow shared/claude/.claude/skills/repo-adopt tests/test_skill_compatibility.py
git -C /Users/dp/.dotfiles/.orca/worktrees/.dotfiles/better-repo commit -m "feat(skills): add generic open-issue, pr-workflow, and repo-adopt skills"
```

---

### Post-Implementation Release Checklist (in `rigel-repo-template`)

Once Tasks 1-6 are merged on `main` and CI is green:
1. Tag initial release `v0.1.0` and moving major tag `v1`:
   ```bash
   git -C /Users/dp/Code/personal/rigel-repo-template tag -a v0.1.0 -m "Initial release"
   git -C /Users/dp/Code/personal/rigel-repo-template tag -f v1 v0.1.0
   git -C /Users/dp/Code/personal/rigel-repo-template push origin v0.1.0 v1
   ```
2. Run `just sync-labels` in `rigel-repo-template` to populate the 10 standard GitHub labels.
3. Smoke-test `uvx copier copy gh:Rigel-yyy/rigel-repo-template /Users/dp/Code/scratch/smoke-template-check` (using `~/Code/scratch`, never `/tmp`) and remove the throwaway directory afterward.
