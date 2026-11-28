# Contributing

Normative collaboration contract for humans and coding agents working in this repository. The checked-in templates and standards are self-contained; user-level workflow skills such as `open-issue`, `pr-workflow`, and `repo-adopt` may assist with procedures when available, but nothing here requires them. This file owns the norms.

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
- **Required checks:** `ci` and `call-pr-check / pr-check` must pass before merging. The latter is the combined caller/reusable-job check name; copy the observed names when enabling branch protection. Direct pushes and force-pushes to `main` are forbidden once branch protection is enabled.

## Workaround and contract comments

Every linter or type-checker exemption outside `tests/` and every deliberate temporary hack must carry a comment prefixed with `CONTRACT(<name>):` or `WORKAROUND(<topic>):`. State the guard, mark the pattern as not to be imitated by agents, and (for `WORKAROUND`) state the removal condition.

## Document lifetimes

- **Alive:** `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, and active topic docs under `docs/` outside dead prefixes.
- **Terminal:** `docs/adr/**`, `CONTEXT.md`, `.github/*TEMPLATE*.md`, `CHANGELOG.md` (citable by living docs).
- **Dead:** `docs/records/**` and `docs/superpowers/**` (point-in-time grill, spec, plan, and review records; living docs must never link to them).
- **Scratchpad:** `.ai/` (gitignored, zero authority).
