from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"


def _load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def _step(job: dict, name: str) -> dict:
    return next(step for step in job["steps"] if step.get("name") == name)


def test_reusable_pr_check_exposes_versioned_checker_contract() -> None:
    doc = _load("reusable-pr-check.yml")
    checks_ref = doc[True]["workflow_call"]["inputs"]["checks_ref"]
    assert checks_ref == {
        "description": "Optional override ref for Rigel-yyy/rigel-repo-template checks/",
        "required": False,
        "type": "string",
        "default": "",
    }

    job = doc["jobs"]["pr-check"]
    assert job["name"] == "pr-check"
    assert _step(job, "Checkout caller repository")["with"]["fetch-depth"] == 0

    resolver = _step(job, "Resolve checker ref")
    assert resolver["env"]["INPUT_REF"] == "${{ inputs.checks_ref }}"
    assert resolver["env"]["WORKFLOW_REF"] == "${{ job.workflow_ref }}"
    assert resolver["run"].count('echo "value=') == 3

    template_checkout = _step(job, "Checkout template checks/")
    assert template_checkout["if"] == "steps.ref.outputs.value != 'SELF'"
    assert template_checkout["with"]["repository"] == "Rigel-yyy/rigel-repo-template"
    assert template_checkout["with"]["ref"] == "${{ steps.ref.outputs.value }}"
    assert template_checkout["with"]["path"] == "_template_checks"
    assert template_checkout["with"]["sparse-checkout"] == "checks"
    assert template_checkout["with"]["persist-credentials"] is False


def test_contributing_names_the_actual_reusable_workflow_check() -> None:
    for relative in ("CONTRIBUTING.md", "template/CONTRIBUTING.md"):
        contract = (ROOT / relative).read_text(encoding="utf-8")
        assert "`ci` and `call-pr-check / pr-check`" in contract


def test_pr_checker_receives_pr_data_only_through_environment() -> None:
    doc = _load("reusable-pr-check.yml")
    job = doc["jobs"]["pr-check"]
    for step in job["steps"]:
        assert "github.event.pull_request.body" not in step.get("run", "")

    setup_python = next(
        step for step in job["steps"] if step.get("uses") == "actions/setup-python@v5"
    )
    assert setup_python["with"]["python-version"] == "3.12"

    checker = _step(job, "Run PR contract checker")
    assert checker["env"] == {
        "PR_BODY": "${{ github.event.pull_request.body }}",
        "BASE_REF": "${{ github.base_ref }}",
        "CHECKER_ROOT": "${{ steps.ref.outputs.value == 'SELF' && '.' || '_template_checks' }}",
    }
    assert 'python3 "${CHECKER_ROOT}/checks/pr_check.py"' in checker["run"]
    assert "--template .github/PULL_REQUEST_TEMPLATE.md" in checker["run"]
    assert '--base-ref "$BASE_REF"' in checker["run"]


def test_dogfood_pr_check_covers_body_reviews_without_local_pins() -> None:
    doc = _load("pr-check.yml")
    pull_request = doc[True]["pull_request"]
    assert set(pull_request["types"]) == {"opened", "edited", "reopened", "synchronize"}
    assert "paths-ignore" not in pull_request

    job = doc["jobs"]["call-pr-check"]
    assert job["uses"] == "./.github/workflows/reusable-pr-check.yml"
    assert doc["concurrency"] == {
        "group": "pr-check-${{ github.event.pull_request.number }}",
        "cancel-in-progress": True,
    }


def test_ci_runs_quality_checks_docs_and_frontend_prerequisites() -> None:
    doc = _load("ci.yml")
    assert "paths-ignore" not in (doc[True].get("pull_request") or {})

    steps = doc["jobs"]["python"]["steps"]
    commands = [step.get("run") for step in steps if "run" in step]
    assert any(step.get("uses") == "astral-sh/setup-uv@v5" for step in steps)
    assert "uv python install 3.12" in commands
    assert "uv sync --locked" in commands
    assert "uv run --locked ruff check checks tests" in commands
    assert "uv run --locked ruff format --check checks tests" in commands
    assert "uv run --locked ty check checks" in commands
    assert "uv run --locked python checks/docs_check.py --root ." in commands
    assert "uv run --locked pytest -q" in commands

    pnpm = next(step for step in steps if step.get("uses") == "pnpm/action-setup@v4")
    node = next(step for step in steps if step.get("uses") == "actions/setup-node@v4")
    assert pnpm["with"]["version"] == 10
    assert node["with"]["node-version"] == "20"


def test_ci_installs_just_before_running_integration_tests() -> None:
    # tests/integration invokes the real just binary; a CI runner without it fails for
    # infrastructure reasons rather than product behavior.
    doc = _load("ci.yml")
    steps = doc["jobs"]["python"]["steps"]
    assert [step.get("uses") for step in steps if "uses" in step] == [
        "actions/checkout@v4",
        "extractions/setup-just@v2",
        "astral-sh/setup-uv@v5",
        "pnpm/action-setup@v4",
        "actions/setup-node@v4",
    ]
    run_commands = [step.get("run") for step in steps if "run" in step]
    assert run_commands[-1] == "uv run --locked pytest -q"


def test_ci_aggregate_cannot_hide_python_failure() -> None:
    doc = _load("ci.yml")
    aggregate = doc["jobs"]["ci"]
    assert aggregate["needs"] == ["python"]
    assert aggregate["if"] == "always()"

    verifier = _step(aggregate, "Verify all required jobs succeeded")
    assert verifier["env"] == {"RESULT_PYTHON": "${{ needs.python.result }}"}
    assert '[ "$RESULT_PYTHON" != "success" ]' in verifier["run"]
    assert "exit 1" in verifier["run"]
