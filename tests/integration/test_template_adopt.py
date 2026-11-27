import subprocess
from pathlib import Path

import copier
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_TAG = "v0.1.0"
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


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _tagged_source(tmp_path: Path) -> Path:
    source = tmp_path / "source.git"
    _git(tmp_path, "clone", "--bare", "--single-branch", str(REPO_ROOT), str(source))
    _git(source, "tag", "-f", TEMPLATE_TAG)
    return source


def _init_legacy_repo(repo: Path) -> str:
    for rel, content in LEGACY_SEEDS.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "chore: legacy baseline")
    baseline = _git(repo, "rev-parse", "HEAD").strip()
    _git(repo, "checkout", "-b", ADOPTION_BRANCH)
    return baseline


def test_brownfield_adoption_preserves_every_seed_byte(tmp_path: Path) -> None:
    source = _tagged_source(tmp_path)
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
    assert set(_git(repo, "ls-files").splitlines()) == set(LEGACY_SEEDS)
    assert _git(repo, "status", "--porcelain", "--untracked-files=no").strip() == ""
    assert _git(repo, "rev-parse", "HEAD").strip() == baseline
    assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == ADOPTION_BRANCH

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

    assert (repo / ".github/scripts/docs_check.py").read_bytes() == (
        REPO_ROOT / "checks/docs_check.py"
    ).read_bytes()
    assert (repo / "CONTRIBUTING.md").read_bytes() == (
        REPO_ROOT / "template/CONTRIBUTING.md"
    ).read_bytes()
    assert (repo / ".github/labels.json").read_bytes() == (
        REPO_ROOT / "template/.github/labels.json"
    ).read_bytes()
