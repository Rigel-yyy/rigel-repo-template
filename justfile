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
