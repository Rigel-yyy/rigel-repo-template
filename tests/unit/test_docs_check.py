import sys
import unicodedata
from pathlib import Path

import pytest

from checks.docs_check import check_repo, main, weighted_length


def _has_control_character(text: str) -> bool:
    return any(unicodedata.category(char) == "Cc" for char in text)


def _write(root: Path, relative: str, content: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _init_minimal_valid_repo(tmp_path: Path) -> None:
    _write(tmp_path, "AGENTS.md", "# Project\n\nSee [README](README.md).\n")
    _write(tmp_path, "CLAUDE.md", "@AGENTS.md\n")
    _write(tmp_path, "README.md", "# Project\n")


def test_weighted_length_counts_english_words_not_spaces() -> None:
    # Splitting on whitespace or counting characters would miss these word totals.
    assert weighted_length("hello world") == 2
    assert weighted_length("hello   world\n") == 2
    assert weighted_length("hello-world") == 2


def test_weighted_length_counts_cjk_and_glossary_terms() -> None:
    # Treating each Chinese phrase as one word would break the bilingual budget.
    assert weighted_length("你好世界") == 4
    assert weighted_length("真源 生成态 层 条目") == 8
    assert weighted_length("hello 你好 world 世界") == 6
    assert weighted_length("㐀䶿一鿿") == 4


def test_valid_repo_passes_and_dead_or_terminal_bodies_are_exempt(tmp_path: Path) -> None:
    # Scanning dead records, superpowers history, or terminal ADRs would create false errors.
    _init_minimal_valid_repo(tmp_path)
    for relative in (
        "docs/records/old.md",
        "docs/superpowers/specs/old.md",
        "docs/adr/0001-old.md",
    ):
        _write(
            tmp_path,
            relative,
            "Broken [link](does-not-exist.md) and [record](../records/old.md).\n",
        )
    assert check_repo(tmp_path) == []


def test_missing_required_root_documents_are_reported(tmp_path: Path) -> None:
    # Empty-return or existence-check regressions would let an invalid repository pass.
    errors = check_repo(tmp_path)
    assert any("CLAUDE.md is missing" in error for error in errors)
    assert any("AGENTS.md is missing" in error for error in errors)


@pytest.mark.parametrize("heading", ["#", "# Repo", "##\tRepo", "###### Repo"])
def test_claude_md_accepts_pointer_with_optional_heading_or_comment(
    tmp_path: Path, heading: str
) -> None:
    # Treating legal ATX headings as prose would reject valid pointer files.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "CLAUDE.md", f"{heading}\n\n@AGENTS.md\n")
    assert check_repo(tmp_path) == []

    _write(tmp_path, "CLAUDE.md", "# Simple comments\n@AGENTS.md\n")
    assert check_repo(tmp_path) == []


@pytest.mark.parametrize("invalid_heading", ["#not-a-heading", "####### text"])
def test_claude_md_rejects_non_atx_heading_syntax(tmp_path: Path, invalid_heading: str) -> None:
    # Prefix-only heading checks would let normative prose masquerade as a comment.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "CLAUDE.md", f"{invalid_heading}\n@AGENTS.md\n")
    errors = check_repo(tmp_path)
    assert any("CLAUDE.md" in error for error in errors)


def test_claude_md_rejects_duplicated_normative_content(tmp_path: Path) -> None:
    # Checking only for the pointer would allow a second copy of repository rules.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "CLAUDE.md", "@AGENTS.md\n\nExtra rule here.\n")
    errors = check_repo(tmp_path)
    assert any("CLAUDE.md" in error for error in errors)

    _write(tmp_path, "CLAUDE.md", "# One\n# Two\n@AGENTS.md\n")
    errors = check_repo(tmp_path)
    assert any("CLAUDE.md" in error for error in errors)


def test_agents_md_size_cap_boundary_includes_code_fences(tmp_path: Path) -> None:
    # Off-by-one limits, plain character counts, or fence stripping fail at this boundary.
    _init_minimal_valid_repo(tmp_path)
    boundary = "```\n" + "word " * 998 + "真源\n```\n"
    _write(tmp_path, "AGENTS.md", boundary)
    assert check_repo(tmp_path) == []

    _write(tmp_path, "AGENTS.md", boundary.replace("真源", "真源字"))
    errors = check_repo(tmp_path)
    assert any("AGENTS.md" in error and "1001" in error for error in errors)


def test_link_targets_strip_anchors_queries_and_exempt_external_schemes(tmp_path: Path) -> None:
    # Valid local targets with URL suffixes or exempt schemes must not spawn file checks.
    _init_minimal_valid_repo(tmp_path)
    _write(
        tmp_path,
        "README.md",
        "Valid [agents](AGENTS.md#top) and [query](README.md?mode=1#top).\n"
        "External [web](https://example.com), [http](http://example.com), "
        "[mail](mailto:dev@example.com), and [anchor](#local).\n",
    )
    assert check_repo(tmp_path) == []


@pytest.mark.parametrize("target", ["HTTPS://example.com", "MailTo:dev@example.com"])
def test_external_uri_schemes_are_case_insensitive(tmp_path: Path, target: str) -> None:
    # Case-sensitive scheme matching would turn external URIs into missing local paths.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", f"[external]({target})\n")
    assert check_repo(tmp_path) == []


def test_living_doc_broken_link_is_actionable(tmp_path: Path) -> None:
    # Missing local-link validation or diagnostics without the target would fail here.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "Broken [doc](docs/missing.md?old=1#section).\n")
    errors = check_repo(tmp_path)
    assert any("broken link" in error and "docs/missing.md" in error for error in errors)


def test_links_in_fenced_and_inline_code_are_ignored(tmp_path: Path) -> None:
    # Regex scans without Markdown code exclusion would report every example link.
    _init_minimal_valid_repo(tmp_path)
    _write(
        tmp_path,
        "README.md",
        "Inline `[fake](missing1.md)` and ``[also fake](missing2.md)`` are ignored.\n"
        "```markdown\n[fenced](missing3.md)\n```\n"
        "~~~markdown\n[tilde fenced](missing4.md)\n~~~\n"
        "![image](missing5.png)\n",
    )
    assert check_repo(tmp_path) == []


def test_indented_fences_inside_list_items_are_ignored(tmp_path: Path) -> None:
    # CommonMark allows fences nested in list items (indented past three spaces); scanning
    # their contents reports fake links.
    _init_minimal_valid_repo(tmp_path)
    _write(
        tmp_path,
        "README.md",
        "- example:\n\n    ```markdown\n    [fake](missing.md)\n    ```\n\n"
        "- tilde:\n\n    ~~~~\n    [also fake](missing2.md)\n    ~~~~\n",
    )
    assert check_repo(tmp_path) == []


def test_percent_encoded_and_angle_bracket_local_links_resolve(tmp_path: Path) -> None:
    # Percent-encoded or angle-bracket targets are valid Markdown links, not missing files.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "docs/a b.md", "# A\n")
    _write(
        tmp_path,
        "README.md",
        "See [encoded](docs/a%20b.md) and [angle](<docs/a b.md>).\n",
    )
    assert check_repo(tmp_path) == []


def test_percent_encoded_nul_link_reports_diagnostic(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A decoded NUL must become a link diagnostic, not an uncaught ValueError traceback.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "[nul](a%00b.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "invalid link target" in errors[0]
    assert "a%00b.md" in errors[0]

    assert main(["--root", str(tmp_path), "--max-units", "1000"]) == 1
    captured = capsys.readouterr()
    assert captured.out.startswith("[x] ")
    assert "a%00b.md" in captured.out
    assert captured.err == ""


def test_unclosed_indented_fence_reports_diagnostic(tmp_path: Path) -> None:
    # An unclosed fence must not silently hide every later link without an actionable finding.
    _init_minimal_valid_repo(tmp_path)
    _write(
        tmp_path,
        "README.md",
        "- example:\n\n    ```markdown\n    [fake](missing.md)\n\n[dead](docs/records/old.md)\n",
    )
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert errors[0].startswith("README.md: ")
    assert "unclosed code fence" in errors[0]
    assert "line 3" in errors[0]


def test_reference_definitions_are_links_for_t1(tmp_path: Path) -> None:
    # Reference-style definitions are link declarations; ignoring them hides dead-record links.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "docs/records/old.md", "# Old\n")
    _write(tmp_path, "docs/guide.md", "[old]: records/old.md\n\nUse [old][old].\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "T1" in errors[0] and "docs/records/old.md" in errors[0]


def test_angle_bracket_targets_cannot_escape_repository_root(tmp_path: Path) -> None:
    # Decoding must happen before containment, and containment must precede existence checks.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "[absolute](</etc/passwd>)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "escapes repository root" in errors[0]


def test_all_living_doc_locations_are_scanned(tmp_path: Path) -> None:
    # Omitting any living-doc source would leave broken links in that location unchecked.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "CONTRIBUTING.md", "[missing](not-here.md)\n")
    _write(tmp_path, "docs/nested/guide.md", "[missing](../../also-not-here.md)\n")
    errors = check_repo(tmp_path)
    assert any(error.startswith("CONTRIBUTING.md:") for error in errors)
    assert any(error.startswith("docs/nested/guide.md:") for error in errors)


def test_repository_escaping_link_is_rejected_before_existence_check(tmp_path: Path) -> None:
    # Existence checks before containment checks misclassify escapes and allow external probing.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "[escape](../outside-the-repository.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "escapes repository root" in errors[0]


def test_t1_blocks_living_doc_links_to_dead_records(tmp_path: Path) -> None:
    # Dropping either dead prefix or failing to strip URL suffixes would miss a T1 error.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "docs/records/grill.md", "# Grill\n")
    _write(tmp_path, "docs/superpowers/specs/s.md", "# Spec\n")
    _write(
        tmp_path,
        "docs/guide.md",
        "See [grill](records/grill.md#decision) and [spec](superpowers/specs/s.md?historical=1).\n",
    )
    errors = check_repo(tmp_path)
    assert len(errors) == 2
    assert all("T1" in error and "plain-text" in error for error in errors)


def test_t1_blocks_dead_link_even_when_target_is_missing(tmp_path: Path) -> None:
    # A broken-link early return would bypass the independent living-to-dead prohibition.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "[old](docs/records/missing.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "T1" in errors[0]


def test_main_reports_stdout_and_exit_status_and_honors_max_units(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Wrong CLI plumbing, output stream, or status breaks the required script contract.
    _init_minimal_valid_repo(tmp_path)
    args = ["--root", str(tmp_path), "--max-units", "1000"]
    assert main(args) == 0
    captured = capsys.readouterr()
    assert captured.out == "[ok] docs check passed.\n"
    assert captured.err == ""

    _write(tmp_path, "AGENTS.md", "字" * 1001)
    assert main(args) == 1
    captured = capsys.readouterr()
    assert captured.out.startswith("[x] ")
    assert "AGENTS.md" in captured.out and "1001" in captured.out
    assert captured.err == ""

    assert main(["--root", str(tmp_path), "--max-units", "1001"]) == 0
    assert capsys.readouterr().out == "[ok] docs check passed.\n"


def test_docs_check_sync() -> None:
    repo = Path(__file__).resolve().parents[2]
    canonical_path = repo / "checks/docs_check.py"
    assert canonical_path.is_file() and not canonical_path.is_symlink()
    canonical = canonical_path.read_bytes()
    template_copy = (
        repo / "template/.github/{% if use_docs_check %}scripts{% endif %}/docs_check.py"
    )
    assert template_copy.is_file() and not template_copy.is_symlink()
    assert template_copy.read_bytes() == canonical


def test_triple_backtick_inline_span_is_not_an_unclosed_fence(tmp_path: Path) -> None:
    # An info string cannot contain backticks, so a line opening with an inline span is not a fence.
    _init_minimal_valid_repo(tmp_path)
    _write(
        tmp_path,
        "README.md",
        "```uv run``` installs deps, then see [missing](missing.md).\n",
    )
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "unclosed" not in errors[0]
    assert "broken link target 'missing.md'" in errors[0]


def test_unclosed_backtick_fence_with_info_string_is_still_reported(tmp_path: Path) -> None:
    # Narrowing fence recognition must keep real, unterminated fences loud.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "```markdown\n[fake](missing.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "unclosed code fence" in errors[0]


def test_overlong_link_target_reports_diagnostic_not_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Existence probes can raise OSError(ENAMETOOLONG); that must become a link diagnostic.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", f"[long]({'a' * 300}.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert errors[0].startswith("README.md: ")
    assert "invalid link target" in errors[0]

    assert main(["--root", str(tmp_path), "--max-units", "1000"]) == 1
    captured = capsys.readouterr()
    assert captured.out.startswith("[x] ")
    assert captured.err == ""


def test_raw_control_characters_in_link_targets_are_escaped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Printing a raw NUL or BEL makes the diagnostic invisible or corrupts the terminal.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", "[nul](a\x00b.md) and [bell](c\x07d.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 2
    assert all("\x00" not in error and "\x07" not in error for error in errors)
    assert "a\\x00b.md" in errors[0]
    assert "c\\x07d.md" in errors[1]

    assert main(["--root", str(tmp_path), "--max-units", "1000"]) == 1
    assert "\x00" not in capsys.readouterr().out


@pytest.mark.parametrize("link_target", ["docs/records/x%07.md", "docs/records/x\x07.md"])
def test_t1_dead_record_report_escapes_control_characters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], link_target: str
) -> None:
    # Percent-decoded or raw BEL in a dead-record path must render as a visible escape.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "README.md", f"[record]({link_target})\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert "T1" in errors[0]
    assert "docs/records/x\\x07.md" in errors[0]
    assert not _has_control_character(errors[0])

    assert main(["--root", str(tmp_path), "--max-units", "1000"]) == 1
    captured = capsys.readouterr()
    assert captured.out.startswith("[x] README.md: T1 violation")
    assert "docs/records/x\\x07.md" in captured.out
    assert not _has_control_character(captured.out.rstrip("\n"))
    assert captured.err == ""


@pytest.mark.skipif(sys.platform == "win32", reason="control bytes are not valid in Windows names")
def test_living_doc_path_control_characters_are_escaped(tmp_path: Path) -> None:
    # A control byte in a tracked documentation filename must not reach the terminal raw.
    _init_minimal_valid_repo(tmp_path)
    _write(tmp_path, "docs/a\x07b.md", "[missing](missing.md)\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert errors[0].startswith("docs/a\\x07b.md: ")
    assert not _has_control_character(errors[0])


def test_invalid_utf8_living_doc_is_a_diagnostic_not_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A decoding failure must name the file and exit 1 instead of raising from the checker.
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "README.md").write_bytes(b"# Bad \xff\xfe bytes\n")
    errors = check_repo(tmp_path)
    assert len(errors) == 1
    assert errors[0].startswith("README.md: ")
    assert "not valid UTF-8" in errors[0]

    assert main(["--root", str(tmp_path), "--max-units", "1000"]) == 1
    captured = capsys.readouterr()
    assert captured.out.startswith("[x] README.md: not valid UTF-8")
    assert captured.err == ""


def test_invalid_utf8_claude_md_is_a_diagnostic(tmp_path: Path) -> None:
    # CLAUDE.md is read before any link scan; decoding failures there must be reported.
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "CLAUDE.md").write_bytes(b"@AGENTS.md\n\xff\n")
    errors = check_repo(tmp_path)
    assert any(error.startswith("CLAUDE.md: ") and "not valid UTF-8" in error for error in errors)


def test_invalid_utf8_in_dead_record_stays_out_of_scope(tmp_path: Path) -> None:
    # Dead records are exempt from living-doc checks, so their bytes must not be decoded.
    _init_minimal_valid_repo(tmp_path)
    (tmp_path / "docs/records").mkdir(parents=True)
    (tmp_path / "docs/records/old.md").write_bytes(b"\xff\xfe historical\n")
    assert check_repo(tmp_path) == []
