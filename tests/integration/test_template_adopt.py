from pathlib import Path

import copier
import yaml
from _source_snapshot import TEMPLATE_TAG, git, snapshot_bytes, tagged_source, tracked_seed_changes

ADOPTION_BRANCH = "chore/adopt-repo-template"
LEGACY_SEEDS: dict[str, bytes] = {
    "AGENTS.md": b"# Legacy Agents\r\n\r\nKeep the existing local rules.\r\n",
    "CLAUDE.md": b"# Legacy Claude\n\nExisting prose waits for semantic consolidation.\n",
    "CONTEXT.md": "# Legacy Context\n\n- 旧术语 stays as written\n".encode(),
    "README.md": b"# Legacy Readme\n",
    ".gitignore": b"*.log\n",
    ".pre-commit-config.yaml": b"repos: []\n",
    "justfile": b"check:\n    echo legacy\n",
    "pyproject.toml": b'[project]\nname = "legacy-repo"\nversion = "9.9.9"\n',
    "uv.lock": b"version = 1\n# legacy lock bytes\n",
    "src/legacy_repo/__init__.py": b'"""Legacy package."""\n\n__version__ = "9.9.9"\n',
    "tests/unit/test_legacy.py": b"def test_legacy() -> None:\n    assert True\n",
    "docs/adr/.gitkeep": b"legacy adr\n",
    "notes/local-only.txt": b"unmanaged local file\n",
}
MANAGED_FILES = (
    ".copier-answers.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/issue.md",
    ".github/labels.json",
    ".github/workflows/ci.yml",
    ".github/workflows/pr-check.yml",
    ".github/scripts/docs_check.py",
    "CONTRIBUTING.md",
)


def _init_legacy_repo(repo: Path) -> str:
    for rel, content in LEGACY_SEEDS.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test User")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "chore: legacy baseline")
    baseline = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "checkout", "-b", ADOPTION_BRANCH)
    return baseline


def test_brownfield_adoption_preserves_every_seed_byte(tmp_path: Path) -> None:
    source = tagged_source(tmp_path)
    repo = tmp_path / "legacy-repo"
    repo.mkdir()
    baseline = _init_legacy_repo(repo)

    copier.run_copy(
        str(source),
        repo,
        data={
            "project_name": "Legacy Repo",
            "project_slug": "legacy-repo",
            "description": "Existing project adopting the template",
            "use_python": True,
            "use_web_ts": False,
            "use_docs_check": True,
        },
        defaults=True,
        overwrite=True,
        vcs_ref=TEMPLATE_TAG,
    )

    for rel, expected in LEGACY_SEEDS.items():
        assert (repo / rel).read_bytes() == expected, f"clobbered seed {rel}"
    assert set(git(repo, "ls-files").splitlines()) == set(LEGACY_SEEDS)
    assert tracked_seed_changes(repo) == []
    assert git(repo, "rev-parse", "HEAD").strip() == baseline
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == ADOPTION_BRANCH

    for rel in MANAGED_FILES:
        assert (repo / rel).is_file(), f"missing managed file {rel}"

    answers = yaml.safe_load((repo / ".copier-answers.yml").read_text(encoding="utf-8"))
    assert answers["use_python"] is True
    assert answers["use_web_ts"] is False
    assert answers["use_docs_check"] is True
    assert answers["workflow_ref"] == "v1"

    issue = (repo / ".github/ISSUE_TEMPLATE/issue.md").read_text(encoding="utf-8")
    front_matter = yaml.safe_load(issue.split("---", 2)[1])
    assert front_matter.get("about"), "issue template must declare about:"
    assert "description" not in front_matter
    assert front_matter["labels"] == ["needs-triage"]

    pr_check = yaml.safe_load((repo / ".github/workflows/pr-check.yml").read_text(encoding="utf-8"))
    assert pr_check["jobs"]["call-pr-check"]["uses"] == (
        "Rigel-yyy/rigel-repo-template/.github/workflows/reusable-pr-check.yml@v1"
    )

    ci = yaml.safe_load((repo / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert set(ci["jobs"]) == {"python", "docs", "ci"}
    assert ci["jobs"]["ci"]["needs"] == ["python", "docs"]

    assert (repo / ".github/scripts/docs_check.py").read_bytes() == snapshot_bytes(
        source, "checks/docs_check.py"
    )
    assert (repo / "CONTRIBUTING.md").read_bytes() == snapshot_bytes(
        source, "template/CONTRIBUTING.md"
    )
    assert (repo / ".github/labels.json").read_bytes() == snapshot_bytes(
        source, "template/.github/labels.json"
    )


def test_staged_seed_edit_is_detected_by_tracked_status(tmp_path: Path) -> None:
    repo = tmp_path / "staged-seed"
    repo.mkdir()
    _init_legacy_repo(repo)
    (repo / "README.md").write_bytes(b"# Staged edit\n")
    git(repo, "add", "README.md")

    assert git(repo, "diff", "--name-only").strip() == ""
    assert tracked_seed_changes(repo) == ["M  README.md"]
