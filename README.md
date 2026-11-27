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
