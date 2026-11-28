import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HEX_COLOR = re.compile(r"^[0-9a-fA-F]{6}$")


def test_labels_json_has_three_orthogonal_dimensions() -> None:
    labels = json.loads((ROOT / ".github/labels.json").read_text(encoding="utf-8"))
    names = {item["name"] for item in labels}
    assert names == {
        "bug",
        "enhancement",
        "question",
        "needs-triage",
        "needs-design",
        "mechanical",
        "resolution:resolved",
        "resolution:duplicate",
        "resolution:invalid",
        "resolution:wontfix",
    }
    for item in labels:
        assert len(item["description"]) <= 100
        assert HEX_COLOR.fullmatch(item["color"])


def test_pr_template_carries_exact_v1_watermark() -> None:
    pr_tpl = (ROOT / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    first_line = pr_tpl.splitlines()[0]
    assert first_line.startswith("<!-- pr tpl:v1 ")


def test_issue_template_frontmatter_and_exact_watermark() -> None:
    issue_tpl = (ROOT / ".github/ISSUE_TEMPLATE/issue.md").read_text(encoding="utf-8")
    lines = issue_tpl.splitlines()
    assert lines[0] == "---"
    frontmatter_end = lines.index("---", 1)
    frontmatter = yaml.safe_load("\n".join(lines[1:frontmatter_end]))
    assert frontmatter["about"]
    assert "description" not in frontmatter
    body_start = frontmatter_end + 1
    while lines[body_start].strip() == "":
        body_start += 1
    assert lines[body_start] == "<!-- issue tpl:v1 -->"


def test_claude_md_is_pure_pointer() -> None:
    content = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip()
    assert content == "@AGENTS.md"


def test_template_governance_files_match_root() -> None:
    for rel in (
        ".github/ISSUE_TEMPLATE/issue.md",
        ".github/ISSUE_TEMPLATE/config.yml",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/labels.json",
        "CLAUDE.md",
        "CONTRIBUTING.md",
    ):
        assert (ROOT / "template" / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
