import json
import os
import subprocess
import tomllib
from pathlib import Path

import copier
import yaml

from checks.docs_check import check_repo

REPO_ROOT = Path(__file__).resolve().parents[2]
PYTHON_DEFAULT = {
    "project_name": "My Cool App",
    "project_slug": "my-cool-app",
    "description": "Demo Python repository",
}


def _load_yaml(dst: Path, rel: str) -> dict:
    return yaml.safe_load((dst / rel).read_text(encoding="utf-8"))


def _aggregate_step(ci: dict) -> dict:
    steps = [step for step in ci["jobs"]["ci"]["steps"] if "NEEDS_JSON" in step.get("env", {})]
    assert len(steps) == 1
    return steps[0]


def _run_aggregate(
    script: str, results: dict[str, str], cwd: Path
) -> subprocess.CompletedProcess[str]:
    needs = {job: {"result": result} for job, result in results.items()}
    return subprocess.run(
        ["bash", "-c", script],
        cwd=cwd,
        env={**os.environ, "NEEDS_JSON": json.dumps(needs)},
        text=True,
        capture_output=True,
    )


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


def test_render_fullstack_runs_locked_pnpm_toolchain_and_canonical_docs_check(
    tmp_path: Path,
) -> None:
    dst = tmp_path / "locked-full-app"
    _render(
        dst,
        {
            **PYTHON_DEFAULT,
            "project_name": "Locked Full App",
            "project_slug": "locked-full-app",
            "use_web_ts": True,
            "use_docs_check": True,
        },
    )
    assert (dst / "uv.lock").is_file()
    assert (dst / "web/pnpm-lock.yaml").is_file()
    assert not (dst / "web/pnpm-lock.yaml").is_symlink()
    assert (dst / ".github/scripts/docs_check.py").read_bytes() == (
        REPO_ROOT / "checks/docs_check.py"
    ).read_bytes()

    subprocess.run(
        ["pnpm", "--dir", "web", "install", "--frozen-lockfile", "--reporter", "append-only"],
        cwd=dst,
        check=True,
    )
    # CI installs with --locked directly; this must pass before any non-locked sync.
    subprocess.run(["uv", "sync", "--locked"], cwd=dst, check=True)
    subprocess.run(["just", "setup"], cwd=dst, check=True)
    subprocess.run(["just", "check"], cwd=dst, check=True)
    subprocess.run(["just", "test"], cwd=dst, check=True)


def test_render_python_default_omits_disabled_docs_web_and_uses_uv_label_sync(
    tmp_path: Path,
) -> None:
    dst = tmp_path / "no-docs-app"
    _render(dst, PYTHON_DEFAULT)

    assert not (dst / ".github/scripts").exists()
    assert not (dst / ".github/docs_check.py").exists()
    assert not (dst / "web").exists()
    assert "## Auto Inbox" not in (dst / "AGENTS.md").read_text(encoding="utf-8")

    ci_text = (dst / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    ci = yaml.safe_load(ci_text)
    assert set(ci["jobs"]) == {"python", "ci"}
    assert ci["jobs"]["ci"]["needs"] == ["python"]
    assert ci["jobs"]["ci"]["if"] == "always()"
    assert "docs_check.py" not in ci_text
    assert "needs: []" not in ci_text
    assert _aggregate_step(ci)["env"]["NEEDS_JSON"] == "${{ toJSON(needs) }}"

    pr_check = _load_yaml(dst, ".github/workflows/pr-check.yml")
    assert pr_check["concurrency"]["group"] == "pr-check-${{ github.event.pull_request.number }}"
    assert pr_check["jobs"]["call-pr-check"]["uses"] == (
        "Rigel-yyy/rigel-repo-template/.github/workflows/reusable-pr-check.yml@v1"
    )

    answers = _load_yaml(dst, ".copier-answers.yml")
    assert answers["project_slug"] == "my-cool-app"
    assert answers["use_docs_check"] is False

    dry_labels = subprocess.run(
        ["just", "--dry-run", "sync-labels"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "uv run --locked python -c" in dry_labels.stdout + dry_labels.stderr

    pre_commit = _load_yaml(dst, ".pre-commit-config.yaml")
    hook_ids = {hook["id"] for repo in pre_commit["repos"] for hook in repo["hooks"]}
    assert {"ruff-check", "ruff-format", "ty-check"} <= hook_ids


def test_render_minimal_ci_has_no_needs_and_gate_passes(tmp_path: Path) -> None:
    dst = tmp_path / "notes-gate"
    _render(
        dst,
        {
            "project_name": "Notes Gate",
            "project_slug": "notes-gate",
            "description": "Minimal governance-only repo",
            "use_python": False,
            "use_web_ts": False,
            "use_docs_check": False,
        },
    )

    assert not (dst / ".github/scripts").exists()
    assert not (dst / ".github/docs_check.py").exists()
    assert _load_yaml(dst, ".pre-commit-config.yaml") == {"repos": []}

    setup = subprocess.run(
        ["just", "setup"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "[ok] no runtime toolchain enabled" in setup.stdout
    ci_text = (dst / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    ci = yaml.safe_load(ci_text)
    assert set(ci["jobs"]) == {"ci"}
    job = ci["jobs"]["ci"]
    assert "needs" not in job
    assert "if" not in job
    assert "needs: []" not in ci_text
    assert "NEEDS_JSON" not in json.dumps(job)

    gate = subprocess.run(
        ["bash", "-c", job["steps"][0]["run"]],
        cwd=dst,
        check=False,
        capture_output=True,
        text=True,
    )
    assert gate.returncode == 0, gate.stderr
    assert "[ok]" in gate.stdout

    dry_check = subprocess.run(
        ["just", "--dry-run", "check"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    )
    dry_output = dry_check.stdout + dry_check.stderr
    assert "[ok] no checks configured" in dry_output
    assert "uv " not in dry_output
    assert "pnpm " not in dry_output


def test_render_web_only_flags_emit_exact_enabled_jobs(tmp_path: Path) -> None:
    dst = tmp_path / "web-only"
    _render(
        dst,
        {
            "project_name": "Web Only",
            "project_slug": "web-only",
            "description": "TypeScript plus docs checker without Python",
            "use_python": False,
            "use_web_ts": True,
            "use_docs_check": True,
        },
    )

    assert not (dst / "pyproject.toml").exists()
    assert not (dst / "uv.lock").exists()
    assert not (dst / "src").exists()
    assert not (dst / "tests").exists()
    assert (dst / "web/package.json").is_file()
    assert (dst / ".github/scripts/docs_check.py").is_file()

    ci_text = (dst / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    ci = yaml.safe_load(ci_text)
    assert set(ci["jobs"]) == {"web", "docs", "ci"}
    assert ci["jobs"]["ci"]["needs"] == ["web", "docs"]
    assert "needs: []" not in ci_text

    gitignore = (dst / ".gitignore").read_text(encoding="utf-8")
    assert ".venv/" not in gitignore
    assert "web/node_modules/" in gitignore

    pre_commit = _load_yaml(dst, ".pre-commit-config.yaml")
    hook_ids = {hook["id"] for repo in pre_commit["repos"] for hook in repo["hooks"]}
    assert hook_ids == {"biome-check"}

    dry_check = subprocess.run(
        ["just", "--dry-run", "check"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    )
    dry_output = dry_check.stdout + dry_check.stderr
    assert "pnpm --dir web run check" in dry_output
    assert "pnpm --dir web run test" in dry_output
    assert "python3 .github/scripts/docs_check.py" in dry_output
    assert "uv " not in dry_output


def test_ci_aggregate_rejects_skipped_failed_and_cancelled_jobs(tmp_path: Path) -> None:
    dst = tmp_path / "gate-full-app"
    _render(
        dst,
        {
            **PYTHON_DEFAULT,
            "project_name": "Gate Full App",
            "project_slug": "gate-full-app",
            "use_web_ts": True,
            "use_docs_check": True,
            "use_auto_inbox": True,
        },
    )
    agents = (dst / "AGENTS.md").read_text(encoding="utf-8")
    assert "```text\nbase_token:\ntable_id:\nform_url:\n```" in agents
    assert "/Users/" not in agents

    ci = _load_yaml(dst, ".github/workflows/ci.yml")
    job = ci["jobs"]["ci"]
    assert job["if"] == "always()"
    assert job["needs"] == ["python", "web", "docs"]
    step = _aggregate_step(ci)
    assert step["env"]["NEEDS_JSON"] == "${{ toJSON(needs) }}"
    script = step["run"]

    ok = _run_aggregate(script, {"python": "success", "web": "success", "docs": "success"}, dst)
    assert ok.returncode == 0, ok.stderr
    assert "[ok] all CI jobs succeeded" in ok.stdout

    for bad_result in ("skipped", "failure", "cancelled"):
        gate = _run_aggregate(
            script,
            {"python": "success", "web": bad_result, "docs": "success"},
            dst,
        )
        assert gate.returncode != 0, f"{bad_result!r} must fail the aggregate gate"
        assert "web" in gate.stderr


def test_second_copy_preserves_seed_files_and_refreshes_managed_files(tmp_path: Path) -> None:
    dst = tmp_path / "adopted-repo"
    data = {
        "project_name": "Adopted Repo",
        "project_slug": "adopted-repo",
        "description": "Brownfield adoption target",
        "use_python": False,
        "use_web_ts": False,
        "use_docs_check": False,
    }
    _render(dst, data)

    (dst / "justfile").write_text("# local justfile\n", encoding="utf-8")
    (dst / "README.md").write_text("# Local README\n", encoding="utf-8")
    (dst / "docs/adr/.gitkeep").write_text("local adr\n", encoding="utf-8")
    (dst / ".github/workflows/ci.yml").write_text("local workflow\n", encoding="utf-8")

    copier.run_copy(
        str(REPO_ROOT),
        dst,
        data=data,
        defaults=True,
        unsafe=False,
        overwrite=True,
    )

    assert (dst / "justfile").read_text(encoding="utf-8") == "# local justfile\n"
    assert (dst / "README.md").read_text(encoding="utf-8") == "# Local README\n"
    assert (dst / "docs/adr/.gitkeep").read_text(encoding="utf-8") == "local adr\n"
    assert "name: CI" in (dst / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_rendered_just_test_fails_on_real_integration_failure(tmp_path: Path) -> None:
    dst = tmp_path / "failing-app"
    _render(dst, PYTHON_DEFAULT)
    subprocess.run(["just", "setup"], cwd=dst, check=True)
    (dst / "tests/integration/test_fail.py").write_text(
        "def test_boom() -> None:\n    assert False\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["just", "test"],
        cwd=dst,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "test_boom" in result.stdout + result.stderr
