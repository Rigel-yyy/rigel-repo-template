"""Pin Copier fixtures to committed production source.

Tests under tests/ are editable while authoring, so they are excluded from the guard.
Every other path (template/, copier.yml, checks/, root docs, workflows, and nested
directories) must match HEAD before a bare clone is taken, because the Copier fixtures
read committed objects while render tests read the working tree.
"""

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_TAG = "v0.1.0"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def dirty_production_paths(repo_root: Path) -> list[str]:
    # Staged, unstaged, and untracked changes to production paths all matter: the bare clone
    # below copies committed objects only, so any of them would silently differ from tests.
    output = git(
        repo_root,
        "-c",
        "core.excludesFile=/dev/null",
        "status",
        "--porcelain",
        "--untracked-files=all",
        "--",
        ".",
        ":(exclude)tests",
    )
    ignored = git(
        repo_root,
        "-c",
        "core.excludesFile=/dev/null",
        "ls-files",
        "--others",
        "--ignored",
        "--exclude-standard",
        "--",
        "template",
    )
    # An ignored file can enter a local render but never appear in the committed snapshot.
    return [*output.splitlines(), *(f"!! {path}" for path in ignored.splitlines())]


def tagged_source(tmp_path: Path, repo_root: Path = REPO_ROOT) -> Path:
    dirty = dirty_production_paths(repo_root)
    if dirty:
        pytest.fail(
            "production source must be committed before Copier fixtures are cloned; "
            f"dirty paths: {dirty}"
        )
    source = tmp_path / "source.git"
    git(tmp_path, "clone", "--bare", "--single-branch", str(repo_root), str(source))
    git(source, "tag", "-f", TEMPLATE_TAG)
    return source


def snapshot_bytes(source: Path, rel: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(source), "show", f"{TEMPLATE_TAG}:{rel}"],
        check=True,
        capture_output=True,
    ).stdout


def tracked_seed_changes(repo: Path) -> list[str]:
    return git(repo, "status", "--porcelain", "--untracked-files=no").splitlines()
