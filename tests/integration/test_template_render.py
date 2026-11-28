import json
import os
import re
import subprocess
import tomllib
from pathlib import Path

import copier
import pytest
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

    justfile = (dst / "justfile").read_text(encoding="utf-8")
    assert justfile.count("--frozen-lockfile") == 2, "both setup-web variants must freeze"
    assert justfile.count("Get-Command pnpm -ErrorAction SilentlyContinue") == 2
    test_recipe = subprocess.run(
        ["just", "--show", "test"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "uv run --locked --no-sync python -c" in test_recipe
    assert "bash" not in test_recipe, "just test must not require Bash on Windows"

    # Exercise real rendered justfile setup -> check -> test (including empty integration dir rc=5).
    dry_setup = subprocess.run(
        ["just", "--dry-run", "setup"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "uv sync --locked" in dry_setup.stdout + dry_setup.stderr
    subprocess.run(["just", "setup"], cwd=dst, check=True)
    check = subprocess.run(["just", "check"], cwd=dst, check=True, capture_output=True, text=True)
    check_output = check.stdout + check.stderr
    assert check_output.count("[ok] web stack not enabled") == 1
    assert "pnpm" not in check_output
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
    check = subprocess.run(["just", "check"], cwd=dst, check=True, capture_output=True, text=True)
    assert (check.stdout + check.stderr).count("> biome check . && tsc --noEmit") == 1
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
    pre_commit = _load_yaml(dst, ".pre-commit-config.yaml")
    hooks = [hook for repo in pre_commit["repos"] for hook in repo["hooks"]]
    assert [hook["id"] for hook in hooks] == ["web-check"]
    assert hooks[0]["files"] == "^web/"
    assert hooks[0]["pass_filenames"] is False
    assert hooks[0]["entry"] == "just setup-web check-web"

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

    check = subprocess.run(
        ["just", "check"],
        cwd=dst,
        check=True,
        capture_output=True,
        text=True,
    )
    check_output = check.stdout + check.stderr
    assert check_output.count("[ok] web stack not enabled") == 1
    assert "uv " not in check_output
    assert "pnpm" not in check_output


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
    assert hook_ids == {"web-check"}

    subprocess.run(["just", "setup"], cwd=dst, check=True)
    check = subprocess.run(["just", "check"], cwd=dst, check=True, capture_output=True, text=True)
    check_output = check.stdout + check.stderr
    assert check_output.count("> biome check . && tsc --noEmit") == 1
    assert "vitest run" in check_output
    assert "python3 .github/scripts/docs_check.py" in check_output
    assert "uv " not in check_output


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


def test_web_biome_config_is_current_and_checks_without_infos(tmp_path: Path) -> None:
    dst = tmp_path / "biome-app"
    _render(
        dst,
        {
            **PYTHON_DEFAULT,
            "project_name": "Biome App",
            "project_slug": "biome-app",
            "use_web_ts": True,
        },
    )
    biome = json.loads((dst / "web/biome.json").read_text(encoding="utf-8"))
    assert biome["$schema"] == "https://biomejs.dev/schemas/2.6.9/schema.json"
    assert biome["linter"]["rules"]["preset"] == "recommended"
    assert "recommended" not in biome["linter"]["rules"]
    complexity = biome["linter"]["rules"]["complexity"]["noExcessiveCognitiveComplexity"]
    assert complexity["options"]["maxAllowedComplexity"] == 20

    pkg = json.loads((dst / "web/package.json").read_text(encoding="utf-8"))
    assert pkg["devDependencies"]["@biomejs/biome"] == "^2.6.9"
    lock = yaml.safe_load((dst / "web/pnpm-lock.yaml").read_text(encoding="utf-8"))
    assert lock["importers"]["."]["devDependencies"]["@biomejs/biome"]["specifier"] == "^2.6.9"

    subprocess.run(["just", "setup-web"], cwd=dst, check=True, capture_output=True, text=True)
    result = subprocess.run(
        ["pnpm", "--dir", "web", "exec", "biome", "check", "."],
        cwd=dst,
        check=False,
        capture_output=True,
        text=True,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "schema version does not match" not in output
    assert "DEPRECATED" not in output
    assert "infos" not in output


def test_readme_states_only_the_profile_dependencies(tmp_path: Path) -> None:
    python_dst = tmp_path / "python-readme"
    _render(python_dst, PYTHON_DEFAULT)
    web_dst = tmp_path / "web-readme"
    _render(
        web_dst,
        {
            "project_name": "Web Readme",
            "project_slug": "web-readme",
            "description": "Web only",
            "use_python": False,
            "use_web_ts": True,
        },
    )
    minimal_dst = tmp_path / "minimal-readme"
    _render(
        minimal_dst,
        {
            "project_name": "Minimal Readme",
            "project_slug": "minimal-readme",
            "description": "Minimal",
            "use_python": False,
            "use_web_ts": False,
            "use_docs_check": False,
        },
    )
    uv_word = re.compile(r"\buv\b")
    python_text = (python_dst / "README.md").read_text(encoding="utf-8")
    web_text = (web_dst / "README.md").read_text(encoding="utf-8")
    minimal_text = (minimal_dst / "README.md").read_text(encoding="utf-8")

    assert uv_word.search(python_text) and "uv sync --locked" in python_text
    assert "pnpm" not in python_text and "web-check" not in python_text

    assert not uv_word.search(web_text) and "uvx" not in web_text
    assert "pnpm --dir web install --frozen-lockfile" in web_text
    assert "Node 20" in web_text and "pnpm 10" in web_text
    assert "web-check" in web_text

    assert not uv_word.search(minimal_text) and "uvx" not in minimal_text
    assert "pnpm" not in minimal_text and "Node" not in minimal_text
    assert "web-check" not in minimal_text
    assert "no runtime toolchain" in minimal_text

    for text in (python_text, web_text, minimal_text):
        assert "just setup" in text and "just check" in text and "just test" in text


def test_minimal_readme_describes_stdlib_commands(tmp_path: Path) -> None:
    plain_dst = tmp_path / "plain-readme"
    docs_dst = tmp_path / "docs-readme"
    common = {
        "project_name": "Minimal Readme",
        "project_slug": "minimal-readme",
        "description": "Minimal with only standard-library helper commands",
        "use_python": False,
        "use_web_ts": False,
    }
    _render(plain_dst, {**common, "use_docs_check": False})
    _render(docs_dst, {**common, "use_docs_check": True})

    plain = (plain_dst / "README.md").read_text(encoding="utf-8")
    docs = (docs_dst / "README.md").read_text(encoding="utf-8")
    assert "both use" not in plain
    assert "`just sync-labels`; it uses the standard library only" in plain
    assert "`just setup` prints a message" in plain
    assert "`just check` also prints a message" in plain
    assert "both use the standard library only" in docs
    assert "`just check` also runs `just check-docs`" in docs


def test_rendered_just_test_fails_on_real_integration_failure(tmp_path: Path) -> None:
    dst = tmp_path / "failing-app"
    _render(dst, PYTHON_DEFAULT)
    subprocess.run(["just", "setup"], cwd=dst, check=True)
    # B011 flags bare `assert False`; a comparison failure reaches pytest instead of Ruff.
    (dst / "tests/integration/test_fail.py").write_text(
        "def test_boom() -> None:\n    assert 1 == 2\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["just", "test"],
        cwd=dst,
        check=False,
        capture_output=True,
        text=True,
    )
    combined = result.stdout + result.stderr
    assert result.returncode == 1
    assert "All checks passed!" in combined
    assert "FAILED tests/integration/test_fail.py::test_boom" in combined


def test_rendered_just_test_preserves_collection_error_exit(tmp_path: Path) -> None:
    # Only rc 5 (no tests collected) is blessable; a collection error (rc 2) must stay fatal.
    # A module-level exception leaves ruff/ty clean and fails during pytest collection.
    dst = tmp_path / "collection-error-app"
    _render(dst, PYTHON_DEFAULT)
    subprocess.run(["just", "setup"], cwd=dst, check=True)
    (dst / "tests/integration/test_broken.py").write_text(
        'raise RuntimeError("collection boom")\n',
        encoding="utf-8",
    )

    result = subprocess.run(
        ["just", "test"],
        cwd=dst,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    combined = result.stdout + result.stderr
    assert "test_broken.py" in combined
    assert "collection boom" in combined


def test_render_escapes_arbitrary_description_in_toml_python_and_markdown(
    tmp_path: Path,
) -> None:
    dst = tmp_path / "quoted-app"
    project_name = 'Quoted "Pipe" | App'
    astral = "\U0001f600"
    description = f'Quotes " backslash \\ triple """ pipe | unicode 中文 astral {astral} end'
    _render(
        dst,
        {
            "project_name": project_name,
            "project_slug": "quoted-app",
            "description": description,
        },
    )

    pyproject = tomllib.loads((dst / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["description"] == description

    init_path = dst / "src/quoted_app/__init__.py"
    init_source = init_path.read_text(encoding="utf-8")
    compile(init_source, str(init_path), "exec")
    assert '__version__ = "0.1.0"' in init_source

    subprocess.run(["just", "setup"], cwd=dst, check=True)
    subprocess.run(["just", "check"], cwd=dst, check=True)

    context = (dst / "CONTEXT.md").read_text(encoding="utf-8")
    row = next(line for line in context.splitlines() if line.startswith('| Quoted "Pipe"'))
    cells = re.split(r"(?<!\\)\|", row)
    assert len(cells) == 4
    assert cells[1].strip() == 'Quoted "Pipe" \\| App'
    assert cells[2].strip() == (
        f'Quotes " backslash \\ triple """ pipe \\| unicode 中文 astral {astral} end'
    )


def test_github_owner_routes_pr_check_caller_only(tmp_path: Path) -> None:
    # The owner question must control the caller prefix while the checker source stays trusted.
    dst = tmp_path / "owned-app"
    _render(dst, {**PYTHON_DEFAULT, "github_owner": "example-org"})

    pr_check = _load_yaml(dst, ".github/workflows/pr-check.yml")
    job = pr_check["jobs"]["call-pr-check"]
    assert job["uses"] == (
        "example-org/rigel-repo-template/.github/workflows/reusable-pr-check.yml@v1"
    )
    assert "run" not in job


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("project_slug", "Bad Slug!"),
        ("project_slug", "bad-app\n"),
        ("project_name", ""),
        ("project_name", "line\nbreak"),
        ("package_name", "bad-name"),
        ("package_name", "bad_app\n"),
        ("package_name", "class"),
        ("package_name", "import"),
        ("package_name", "return"),
        ("python_version", "3"),
        ("python_version", "3.x.y"),
        ("python_version", "3.11"),
        ("python_version", "3.12.4"),
        ("python_version", "3.12\n"),
        ("description", "line one\nline two"),
        ("description", "carriage\rreturn"),
        ("description", "tab\there"),
        ("description", "control\x01char"),
        ("description", "delete\x7fchar"),
        ("github_owner", "bad owner"),
        ("github_owner", "Rigel-yyy\n"),
    ],
)
def test_invalid_answers_fail_copier_validation(tmp_path: Path, field: str, value: str) -> None:
    data = {
        "project_name": "Invalid App",
        "project_slug": "invalid-app",
        "description": "Validation probe",
        field: value,
    }
    with pytest.raises(ValueError, match=f"question '{field}'"):
        _render(tmp_path / "invalid", data)
