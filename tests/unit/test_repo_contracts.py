import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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
        assert len(item["color"]) == 6


def test_templates_carry_v1_watermarks() -> None:
    pr_tpl = (ROOT / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    issue_tpl = (ROOT / ".github/ISSUE_TEMPLATE/issue.md").read_text(encoding="utf-8")
    assert "pr tpl:v1" in pr_tpl
    assert "issue tpl:v1" in issue_tpl


def test_claude_md_is_pure_pointer() -> None:
    content = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip()
    assert content == "@AGENTS.md"
