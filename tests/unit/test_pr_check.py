from pathlib import Path

import pytest

from checks.pr_check import extract_template_version, main, parse_classification, validate_pr

TEMPLATE = (Path(__file__).resolve().parents[2] / ".github/PULL_REQUEST_TEMPLATE.md").read_text(
    encoding="utf-8"
)
ROOT = Path(__file__).resolve().parents[2]

VALID_BEHAVIOR_BODY = """<!-- pr tpl:v1 -->

## 分级

behavior

## Capability delta

新增 PR 模板校验脚本，可拦截缺失水印与错误分级。

**Out of scope:** 语义级审阅预检。

## Spec delta

1. 分级下限按 diff 路径强制判定（舍：仅靠作者自判）。

## 锚点

关联 #1

## Merge Danger

**契约影响:** 无

**Door:** two-way

**Blast radius:** CI

## 证据

运行 `pytest tests/unit/test_pr_check.py` 验证分级与水印检查。

**最没把握的：** 非常规 Markdown 标题缩进可能导致分级解析失败。
"""

VALID_MECHANICAL_BODY = """<!-- pr tpl:v1 -->

## 分级

<!-- multi-line
     comment before token -->
**mechanical**

## Capability delta

无行为增量
"""


def test_extract_template_version() -> None:
    # A regex that misses the watermark or drops its numeric component fails here.
    assert extract_template_version(TEMPLATE) == "v1"
    assert extract_template_version("no watermark here") is None


def test_parse_classification_handles_multiline_comments_crlf_and_case() -> None:
    # A parser that stops at the first line of a comment or mishandles CRLF fails here.
    body = VALID_MECHANICAL_BODY.replace("**mechanical**", "**Mechanical**").replace("\n", "\r\n")
    assert parse_classification(body) == "mechanical"
    assert parse_classification("") is None


@pytest.mark.parametrize("token", ["documentation", "docs-update", "mechanically", "behavioral"])
def test_parse_classification_rejects_partial_or_arbitrary_tokens(token: str) -> None:
    # Prefix or substring matching would incorrectly accept each of these class names.
    body = VALID_MECHANICAL_BODY.replace("**mechanical**", token)
    assert parse_classification(body) is None
    assert any("cannot read classification" in error for error in validate_pr(body, TEMPLATE, []))


def test_valid_behavior_pr_passes_with_both_door_values() -> None:
    # Dropping a valid Door option or rejecting a complete behavior body fails here.
    assert validate_pr(VALID_BEHAVIOR_BODY, TEMPLATE, ["src/app.py"]) == []
    assert (
        validate_pr(VALID_BEHAVIOR_BODY.replace("two-way", "one-way"), TEMPLATE, ["src/app.py"])
        == []
    )


def test_valid_mechanical_and_docs_prs_pass_when_below_floor() -> None:
    # Treating every PR as behavior, or applying the floor to unprotected paths, fails here.
    assert validate_pr(VALID_MECHANICAL_BODY, TEMPLATE, ["tests/unit/test_a.py"]) == []
    docs_body = "<!-- pr tpl:v1 -->\n\n## 分级\n\ndocs\n\n## Capability delta\n\n无行为增量\n"
    assert validate_pr(docs_body, TEMPLATE, ["README.md", "docs/guide.md"]) == []


def test_missing_stale_and_non_comment_watermarks_fail() -> None:
    # Accepting any version, v10 as v1, or an arbitrary substring would fail this contract.
    no_wm = VALID_BEHAVIOR_BODY.replace("<!-- pr tpl:v1 -->", "")
    errors_missing = validate_pr(no_wm, TEMPLATE, ["src/app.py"])
    assert any("missing template watermark" in error for error in errors_missing)

    stale_wm = VALID_BEHAVIOR_BODY.replace("pr tpl:v1", "pr tpl:v10")
    errors_stale = validate_pr(stale_wm, TEMPLATE, ["src/app.py"])
    assert any("stale template watermark" in error for error in errors_stale)

    not_a_comment = VALID_BEHAVIOR_BODY.replace("<!-- pr tpl:v1 -->", "prefix pr tpl:v1")
    errors_text = validate_pr(not_a_comment, TEMPLATE, ["src/app.py"])
    assert any("missing template watermark" in error for error in errors_text)


def test_empty_body_fails_cleanly() -> None:
    # Aborting before gathering basic diagnostics, or accepting an empty body, fails here.
    errors = validate_pr("", TEMPLATE, ["README.md"])
    assert any("missing template watermark" in error for error in errors)
    assert any("## 分级" in error for error in errors)


@pytest.mark.parametrize(
    "heading", ["Capability delta", "Spec delta", "锚点", "Merge Danger", "证据"]
)
def test_behavior_missing_each_section_fails(heading: str) -> None:
    # Omitting any heading from the behavior-section checks lets an incomplete PR pass.
    bad = VALID_BEHAVIOR_BODY.replace(f"## {heading}", f"## Notes {heading}")
    errors = validate_pr(bad, TEMPLATE, ["src/app.py"])
    assert any(f"## {heading}" in error for error in errors)


@pytest.mark.parametrize(
    "field",
    ["**Out of scope:**", "**契约影响:**", "**Door:**", "**Blast radius:**", "**最没把握的：**"],
)
def test_behavior_missing_each_field_fails(field: str) -> None:
    # Omitting any bold field from the behavior-field checks lets an incomplete PR pass.
    bad = VALID_BEHAVIOR_BODY.replace(field, field.replace("**", ""))
    errors = validate_pr(bad, TEMPLATE, ["src/app.py"])
    assert any(field in error for error in errors)


@pytest.mark.parametrize(
    "placeholder",
    ["<one-way | two-way>", "<one sentence>", "<one word>", "<list, or 无>"],
)
def test_behavior_unedited_placeholders_fail(placeholder: str) -> None:
    # An incomplete placeholder denylist would let the corresponding template text pass.
    body = f"{VALID_BEHAVIOR_BODY}\n{placeholder}\n"
    errors = validate_pr(body, TEMPLATE, ["src/app.py"])
    assert any(placeholder in error for error in errors)


def test_behavior_invalid_door_fails() -> None:
    # Merely checking that **Door:** exists would accept an unresolved value.
    bad_door = VALID_BEHAVIOR_BODY.replace("two-way", "maybe")
    errors = validate_pr(bad_door, TEMPLATE, ["src/app.py"])
    assert any("Door" in error for error in errors)


@pytest.mark.parametrize(
    "path",
    ["src/pkg/core.py", "web/src/App.tsx", "pyproject.toml", "web/package.json", "CONTEXT.md"],
)
def test_classification_floor_blocks_each_protected_path(path: str) -> None:
    # Removing this path or making its prefix too narrow would allow a false mechanical claim.
    errors = validate_pr(VALID_MECHANICAL_BODY, TEMPLATE, [path])
    assert any("classification floor" in error and path in error for error in errors)


def test_classification_floor_does_not_overmatch_similar_paths() -> None:
    # A startswith('src') check would incorrectly block these unprotected sibling names.
    assert validate_pr(VALID_MECHANICAL_BODY, TEMPLATE, ["scripts/app.py"]) == []
    assert validate_pr(VALID_MECHANICAL_BODY, TEMPLATE, ["web/source/App.tsx"]) == []


def test_main_reports_success_and_failure_via_stdout_and_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Incorrect stdout protocol, status codes, or changed-files-file plumbing fails here.
    body_file = tmp_path / "body.md"
    changed_files = tmp_path / "changed.txt"
    body_file.write_text(VALID_MECHANICAL_BODY, encoding="utf-8")
    changed_files.write_text("tests/unit/test_a.py\n", encoding="utf-8")
    args = [
        "--template",
        str(ROOT / ".github/PULL_REQUEST_TEMPLATE.md"),
        "--body-file",
        str(body_file),
        "--changed-files-file",
        str(changed_files),
    ]

    assert main(args) == 0
    assert (
        "[ok] PR body conforms to template v1 (classification: mechanical)."
        in capsys.readouterr().out
    )

    changed_files.write_text("src/app.py\n", encoding="utf-8")
    assert main(args) == 1
    output = capsys.readouterr().out
    assert "::error::classification floor:" in output
    assert "[x] PR check failed." in output
