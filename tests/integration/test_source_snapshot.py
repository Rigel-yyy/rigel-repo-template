import os
from pathlib import Path
from unittest.mock import patch

import pytest
from _source_snapshot import git, snapshot_bytes, tagged_source

SAMPLE_TEST = "def test_ok() -> None:\n    assert True\n"


def _fixture_repo(root: Path) -> Path:
    repo = root / "fixture-template"
    (repo / "template").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "template/README.md").write_text("# Template\n", encoding="utf-8")
    (repo / "tests/test_ok.py").write_text(SAMPLE_TEST, encoding="utf-8")
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test User")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "fixture")
    return repo


def test_clean_fixture_clones_committed_head_and_tags_only_the_bare_copy(tmp_path: Path) -> None:
    repo = _fixture_repo(tmp_path)
    source = tagged_source(tmp_path, repo_root=repo)

    assert git(source, "tag", "-l", "v0.1.0").strip() == "v0.1.0"
    assert git(repo, "tag", "-l").strip() == ""
    assert git(source, "rev-parse", "v0.1.0^{commit}") == git(repo, "rev-parse", "HEAD")
    assert snapshot_bytes(source, "template/README.md") == b"# Template\n"


def test_untracked_production_file_fails_the_fixture(tmp_path: Path) -> None:
    repo = _fixture_repo(tmp_path)
    (repo / "template/new.md").write_text("uncommitted\n", encoding="utf-8")
    with pytest.raises(pytest.fail.Exception, match=r"template/new\.md"):
        tagged_source(tmp_path, repo_root=repo)


@pytest.mark.parametrize("stage", [False, True], ids=["unstaged", "staged"])
def test_modified_production_file_fails_the_fixture(tmp_path: Path, stage: bool) -> None:
    repo = _fixture_repo(tmp_path)
    (repo / "template/README.md").write_text("# Changed\n", encoding="utf-8")
    if stage:
        git(repo, "add", "template/README.md")
    with pytest.raises(pytest.fail.Exception, match=r"template/README\.md"):
        tagged_source(tmp_path, repo_root=repo)


def test_fixture_commit_ignores_host_signing_configuration(tmp_path: Path) -> None:
    global_config = tmp_path / "host.gitconfig"
    global_config.write_text(
        "[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = /nonexistent/gpg-for-template-fixture\n",
        encoding="utf-8",
    )
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path / "host-home"),
        "GIT_CONFIG_GLOBAL": str(global_config),
        "GIT_CONFIG_SYSTEM": str(tmp_path / "nonexistent-system.gitconfig"),
    }
    with patch.dict(os.environ, environment, clear=True):
        repo = _fixture_repo(tmp_path)

    assert git(repo, "config", "--local", "commit.gpgsign") == "false\n"
    assert git(repo, "rev-parse", "HEAD")


def test_ignored_untracked_production_file_fails_the_fixture(tmp_path: Path) -> None:
    repo = _fixture_repo(tmp_path)
    ignored_source = repo / "template/ignored.generated.py"
    ignored_source.write_text("untracked = True\n", encoding="utf-8")
    (repo / ".git/info/exclude").write_text("*.generated.py\n", encoding="utf-8")
    assert git(repo, "check-ignore", "-q", "template/ignored.generated.py") == ""

    with pytest.raises(pytest.fail.Exception, match=r"template/ignored\.generated\.py"):
        tagged_source(tmp_path, repo_root=repo)


def test_global_ignored_production_file_fails_the_fixture(tmp_path: Path) -> None:
    global_ignore = tmp_path / "host.ignore"
    global_ignore.write_text("*.generated.py\n", encoding="utf-8")
    global_config = tmp_path / "host.gitconfig"
    global_config.write_text(f"[core]\n\texcludesFile = {global_ignore}\n", encoding="utf-8")
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path / "host-home"),
        "GIT_CONFIG_GLOBAL": str(global_config),
        "GIT_CONFIG_SYSTEM": str(tmp_path / "nonexistent-system.gitconfig"),
    }
    with patch.dict(os.environ, environment, clear=True):
        repo = _fixture_repo(tmp_path)
        ignored_source = repo / "template/ignored.generated.py"
        ignored_source.write_text("untracked = True\n", encoding="utf-8")
        assert git(repo, "check-ignore", "-q", "template/ignored.generated.py") == ""

        with pytest.raises(pytest.fail.Exception, match=r"template/ignored\.generated\.py"):
            tagged_source(tmp_path, repo_root=repo)


def test_dirty_tests_directory_is_a_permitted_authoring_edit(tmp_path: Path) -> None:
    repo = _fixture_repo(tmp_path)
    (repo / "tests/test_ok.py").write_text(
        "def test_ok() -> None:\n    assert 1 == 1\n", encoding="utf-8"
    )
    (repo / "tests/test_new.py").write_text("def test_new() -> None:\n    pass\n", encoding="utf-8")
    source = tagged_source(tmp_path, repo_root=repo)
    assert snapshot_bytes(source, "template/README.md") == b"# Template\n"
    assert snapshot_bytes(source, "tests/test_ok.py") == SAMPLE_TEST.encode()
