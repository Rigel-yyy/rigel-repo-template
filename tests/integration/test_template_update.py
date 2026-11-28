import json
import re
import shlex
import subprocess
from pathlib import Path

import copier
import yaml
from _source_snapshot import TEMPLATE_TAG, tagged_source

PYTHON_ANSWERS = {
    "project_name": "Demo App",
    "project_slug": "demo-app",
    "description": "Hot-plug update keeps custom Python intact 中文 \U0001f600",
}
CUSTOM_AGENTS_NOTE = "\nLocal rule: custom Python source stays authoritative.\n"
CUSTOM_SOURCE = '"""Custom Python module."""\n\n__version__ = "0.1.0"\n\nVALUE = 42\n'
PNPM_CHECK_ECHO = "> biome check . && tsc --noEmit"
SEED_FILES = (
    "README.md",
    "CONTEXT.md",
    ".gitignore",
    ".pre-commit-config.yaml",
    "justfile",
    "pyproject.toml",
    "uv.lock",
    "tests/unit/test_smoke.py",
    "docs/adr/.gitkeep",
    "docs/records/.gitkeep",
    "docs/superpowers/plans/.gitkeep",
    "docs/superpowers/specs/.gitkeep",
)


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _run(args: list[str], cwd: Path) -> str:
    result = subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout + result.stderr


def _hot_plug(tmp_path: Path) -> tuple[Path, dict[str, bytes]]:
    source = tagged_source(tmp_path)
    project = tmp_path / "demo-app"
    copier.run_copy(
        str(source),
        project,
        data=PYTHON_ANSWERS,
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    assert not (project / "web").exists()

    _git(project, "init", "-b", "main")
    _git(project, "config", "user.email", "test@example.com")
    _git(project, "config", "user.name", "Test User")
    _git(project, "config", "commit.gpgsign", "false")
    agents_path = project / "AGENTS.md"
    source_path = project / "src/demo_app/__init__.py"
    agents_path.write_text(
        agents_path.read_text(encoding="utf-8") + CUSTOM_AGENTS_NOTE,
        encoding="utf-8",
    )
    source_path.write_text(CUSTOM_SOURCE, encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-m", "chore: customize generated project")
    before = {
        "AGENTS.md": agents_path.read_bytes(),
        "src/demo_app/__init__.py": source_path.read_bytes(),
        **{rel: (project / rel).read_bytes() for rel in SEED_FILES},
    }

    copier.run_update(
        project,
        data={"use_web_ts": True},
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    return project, before


def test_copier_update_hot_plugs_web_ts_without_clobbering_python(tmp_path: Path) -> None:
    project, before = _hot_plug(tmp_path)

    for rel, content in before.items():
        assert (project / rel).read_bytes() == content, f"hot-plug changed {rel}"

    web = project / "web"
    for rel in (
        "biome.json",
        "tsconfig.json",
        "package.json",
        "pnpm-lock.yaml",
        "src/index.ts",
        "tests/smoke.test.ts",
    ):
        assert (web / rel).is_file(), f"hot-plug missing web/{rel}"
    assert not (web / "pnpm-lock.yaml").is_symlink()

    ci = yaml.safe_load((project / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert set(ci["jobs"]) == {"python", "web", "ci"}
    assert ci["jobs"]["ci"]["needs"] == ["python", "web"]

    answers = yaml.safe_load((project / ".copier-answers.yml").read_text(encoding="utf-8"))
    assert answers["use_web_ts"] is True
    assert answers["use_python"] is True
    assert answers["project_slug"] == "demo-app"


def test_hot_plugged_just_setup_check_test_run_real_web_stack(tmp_path: Path) -> None:
    project, _ = _hot_plug(tmp_path)
    lockfile = (project / "web/pnpm-lock.yaml").read_bytes()

    setup_log = _run(["just", "setup"], project)
    assert "uv sync --locked" in setup_log
    assert setup_log.count("Done in") == 1, "pnpm install must run exactly once per just setup"
    assert (project / "web/node_modules/.bin").is_dir()
    assert (project / "web/pnpm-lock.yaml").read_bytes() == lockfile

    check_log = _run(["just", "check"], project)
    assert "uv run --locked ruff check src tests" in check_log
    assert check_log.count(PNPM_CHECK_ECHO) == 1
    assert "vitest run" in check_log
    assert re.search(r"\b1 passed in [\d.]+s", check_log), "pytest must actually run"
    assert "Done in" not in check_log, "just check must not reinstall web dependencies"

    test_log = _run(["just", "test"], project)
    assert test_log.count(PNPM_CHECK_ECHO) == 1, "web check must run exactly once per just test"
    assert "[ok] no integration/e2e tests yet" in test_log


def test_setup_web_uses_frozen_lockfile(tmp_path: Path) -> None:
    project, _ = _hot_plug(tmp_path)
    _run(["just", "setup"], project)
    lockfile = (project / "web/pnpm-lock.yaml").read_bytes()
    package_path = project / "web/package.json"
    package = json.loads(package_path.read_text(encoding="utf-8"))
    package["devDependencies"]["left-pad"] = "^1.3.0"
    package_path.write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")

    result = subprocess.run(
        ["just", "setup-web"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0, "a stale lockfile must not be silently rewritten"
    combined = result.stdout + result.stderr
    assert "frozen-lockfile" in combined or "not up to date" in combined
    assert (project / "web/pnpm-lock.yaml").read_bytes() == lockfile


def test_web_failure_fails_just_check(tmp_path: Path) -> None:
    project, _ = _hot_plug(tmp_path)
    _run(["just", "setup"], project)
    (project / "web/src/index.ts").write_text(
        "export function greet(name: string): string {\n  return `bye, ${name}`;\n}\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["just", "check"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0, "a failing vitest suite must fail just check"
    # Hosted CI uses ANSI colors even though this subprocess is captured rather than a TTY.
    combined = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", result.stdout + result.stderr)
    assert re.search(r"\bTests\s+1\s+failed\b", combined)
    assert "formats a greeting" in combined, "vitest must name the failing test"


def test_hook_entry_installs_then_checks(tmp_path: Path) -> None:
    # Runs the hook's entry command directly. pre-commit file filtering and invocation are not
    # exercised here; that path was checked separately outside this suite.
    project, _ = _hot_plug(tmp_path)
    config = yaml.safe_load((project / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    hooks = [hook for repo in config["repos"] for hook in repo["hooks"]]
    web_hooks = [hook for hook in hooks if hook["id"] == "web-check"]
    assert len(web_hooks) == 1, "exactly one web hook must be seeded"
    hook = web_hooks[0]
    assert hook["name"] == "web check (biome, tsc, vitest)"
    assert hook["entry"] == "just setup-web check-web"
    assert hook["pass_filenames"] is False
    assert hook["language"] == "system"

    files = re.compile(hook["files"])
    assert files.search("web/src/index.ts")
    assert files.search("web/package.json")
    assert not files.search("AGENTS.md")
    assert not files.search("src/demo_app/__init__.py")

    lockfile = (project / "web/pnpm-lock.yaml").read_bytes()
    assert not (project / "web/node_modules").exists(), "fixture must start uninstalled"
    hook_log = _run(shlex.split(hook["entry"]), project)
    assert (project / "web/node_modules/.bin").is_dir()
    assert hook_log.count("Done in") == 1, "setup-web must run exactly once in the hook entry"
    assert hook_log.count(PNPM_CHECK_ECHO) == 1
    assert "vitest run" in hook_log
    assert (project / "web/pnpm-lock.yaml").read_bytes() == lockfile


def test_hot_plugged_gitignore_ignores_web_node_modules(tmp_path: Path) -> None:
    project, _ = _hot_plug(tmp_path)
    node_file = project / "web/node_modules/placeholder/index.js"
    node_file.parent.mkdir(parents=True)
    node_file.write_text("module.exports = {};\n", encoding="utf-8")

    ignored = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "-q", "web/node_modules/"],
        cwd=project,
        check=False,
    )
    assert ignored.returncode == 0
    untracked = _git(
        project,
        "-c",
        "core.excludesFile=/dev/null",
        "status",
        "--porcelain",
        "--untracked-files=all",
    )
    assert "web/node_modules" not in untracked


def test_baseline_python_repo_already_ignores_web_node_modules(tmp_path: Path) -> None:
    project = tmp_path / "baseline-app"
    copier.run_copy(
        str(tagged_source(tmp_path)),
        project,
        data=PYTHON_ANSWERS,
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    _git(project, "init", "-b", "main")
    ignored = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "-q", "web/node_modules/"],
        cwd=project,
        check=False,
    )
    assert ignored.returncode == 0


def _python_less_hot_plug(tmp_path: Path) -> tuple[Path, bytes]:
    source = tagged_source(tmp_path)
    project = tmp_path / "notes-app"
    copier.run_copy(
        str(source),
        project,
        data={
            "project_name": "Notes App",
            "project_slug": "notes-app",
            "description": "Python-less seed",
            "use_python": False,
            "use_web_ts": False,
            "use_docs_check": False,
        },
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    _git(project, "init", "-b", "main")
    _git(project, "config", "user.email", "test@example.com")
    _git(project, "config", "user.name", "Test User")
    _git(project, "config", "commit.gpgsign", "false")
    _git(project, "add", "-A")
    _git(project, "commit", "-m", "chore: python-less seed")
    gitignore_before = (project / ".gitignore").read_bytes()
    copier.run_update(
        project,
        data={"use_web_ts": True},
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    return project, gitignore_before


def test_python_less_hot_plug_ignores_web_dist_without_seed_change(tmp_path: Path) -> None:
    project, gitignore_before = _python_less_hot_plug(tmp_path)
    assert (project / ".gitignore").read_bytes() == gitignore_before
    dist_file = project / "web/dist/index.js"
    dist_file.parent.mkdir(parents=True)
    dist_file.write_text("export {};\n", encoding="utf-8")

    ignored = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "-q", "web/dist/"],
        cwd=project,
        check=False,
    )
    assert ignored.returncode == 0
    untracked = _git(
        project,
        "-c",
        "core.excludesFile=/dev/null",
        "status",
        "--porcelain",
        "--untracked-files=all",
    )
    assert "web/dist" not in untracked


def test_python_less_seed_ignores_web_dist_before_hot_plug(tmp_path: Path) -> None:
    project = tmp_path / "notes-seed"
    copier.run_copy(
        str(tagged_source(tmp_path)),
        project,
        data={
            "project_name": "Notes Seed",
            "project_slug": "notes-seed",
            "description": "Python-less seed",
            "use_python": False,
            "use_web_ts": False,
            "use_docs_check": False,
        },
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    _git(project, "init", "-b", "main")
    ignored = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "-q", "web/dist/"],
        cwd=project,
        check=False,
    )
    assert ignored.returncode == 0
