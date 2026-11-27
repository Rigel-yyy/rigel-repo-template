import subprocess
from pathlib import Path

import copier
import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_TAG = "v0.1.0"
PYTHON_ANSWERS = {
    "project_name": "Demo App",
    "project_slug": "demo-app",
    "description": "Hot-plug update keeps custom Python intact 中文 \U0001f600",
}
CUSTOM_AGENTS_NOTE = "\nLocal rule: custom Python source stays authoritative.\n"
CUSTOM_SOURCE = '"""Custom Python module."""\n\n__version__ = "0.1.0"\n\nVALUE = 42\n'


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


def _tagged_source(tmp_path: Path) -> Path:
    source = tmp_path / "source.git"
    _git(tmp_path, "clone", "--bare", "--single-branch", str(REPO_ROOT), str(source))
    _git(source, "tag", "-f", TEMPLATE_TAG)
    return source


def _hot_plug(tmp_path: Path) -> tuple[Path, bytes, bytes]:
    source = _tagged_source(tmp_path)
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
    agents_path = project / "AGENTS.md"
    source_path = project / "src/demo_app/__init__.py"
    agents_path.write_text(
        agents_path.read_text(encoding="utf-8") + CUSTOM_AGENTS_NOTE,
        encoding="utf-8",
    )
    source_path.write_text(CUSTOM_SOURCE, encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-m", "chore: customize generated project")
    agents_before = agents_path.read_bytes()
    source_before = source_path.read_bytes()

    copier.run_update(
        project,
        data={"use_web_ts": True},
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )
    return project, agents_before, source_before


def test_copier_update_hot_plugs_web_ts_without_clobbering_python(tmp_path: Path) -> None:
    project, agents_before, source_before = _hot_plug(tmp_path)

    assert (project / "AGENTS.md").read_bytes() == agents_before
    assert (project / "src/demo_app/__init__.py").read_bytes() == source_before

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

    _run(["just", "setup"], project)
    _run(["just", "check"], project)
    _run(["pnpm", "--dir", "web", "install", "--frozen-lockfile"], project)
    _run(["pnpm", "--dir", "web", "run", "check"], project)
    _run(["pnpm", "--dir", "web", "run", "test"], project)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="justfile is a skip_if_exists seed, so hot-plug never adds web recipes",
)
def test_hot_plugged_just_check_runs_web_stack(tmp_path: Path) -> None:
    project, _, _ = _hot_plug(tmp_path)
    assert "pnpm --dir web run check" in _run(["just", "--dry-run", "check"], project)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=".gitignore is a skip_if_exists seed, so hot-plug never ignores web/node_modules",
)
def test_hot_plugged_gitignore_ignores_web_node_modules(tmp_path: Path) -> None:
    project, _, _ = _hot_plug(tmp_path)
    ignored = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "-q", "web/node_modules/"],
        cwd=project,
        check=False,
    )
    assert ignored.returncode == 0
