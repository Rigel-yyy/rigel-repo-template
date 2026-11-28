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

Then reconcile `CLAUDE.md`/`AGENTS.md`, `pyproject.toml`, and `justfile` by hand, or with the optional `repo-adopt` helper when available, run `just check`, open a PR, and run `just sync-labels` after merge.

## Upgrade or add a capability later

From a clean working tree in any adopted repository:

```bash
uvx copier update
# Or hot-plug the TypeScript web stack onto an existing Python repo:
uvx copier update -d use_web_ts=true
```

Ownership boundary: `copier update` refreshes only managed files (CI workflows, issue and pull request templates, labels, `CONTRIBUTING.md`, the docs checker, and `.copier-answers.yml`). It never rewrites seed files: `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, `.gitignore`, `.pre-commit-config.yaml`, `justfile`, `pyproject.toml`, `uv.lock`, `src/`, `tests/`, `web/`, and `docs/**/.gitkeep`. Other existing `docs/` files are not update-protected by that pattern.

- Repositories generated from the current template include the predeclared web slots in `justfile`, the `web-check` hook, and the `web/node_modules/` and `web/dist/` ignores. Hot-plugging `use_web_ts` therefore works without rewriting those seeds.
- A legacy or custom `justfile`, `.pre-commit-config.yaml`, `.gitignore`, or any `web/` configuration keeps its bytes. It gains no web recipes, hook, or ignores until someone reconciles it by hand or with `repo-adopt`. `web/biome.json`, `web/package.json`, and `web/pnpm-lock.yaml` never upgrade automatically.
- No official generated repository predates `v0.1.0`, so the template ships no retrofit migration for old roots. A hand-made adopter from before that tag must reconcile manually.

## Development in this repository

```bash
just setup
just check
just test
```

## Historical design records

`docs/superpowers/` holds the original design spec and implementation plan. They are historical decisions. Where they describe behavior that was later changed (for example the minimal `just check` message or the brownfield test scope), the current behavior is documented here, in `copier.yml`, and in the generated templates; history is not rewritten.
