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
