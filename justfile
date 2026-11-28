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
    @just _test-integration

_test-integration:
    uv run --locked python -c "import subprocess, sys; rc = subprocess.call([sys.executable, '-m', 'pytest', 'tests/integration', '-q']); sys.exit(0 if rc == 5 else rc)"

sync-labels:
    uv run --locked python -c 'import json, subprocess; [subprocess.run(["gh", "label", "create", l["name"], "--description", l["description"], "--color", l["color"], "--force"], check=True) for l in json.load(open(".github/labels.json", encoding="utf-8"))]'
