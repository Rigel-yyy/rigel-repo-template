from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

WATERMARK_RE = re.compile(r"<!--\s*pr tpl:(v\d+)(?:\s[\s\S]*?)?\s*-->")
FLOOR_RE = re.compile(r"^(?:CONTEXT\.md$|pyproject\.toml$|src/|web/package\.json$|web/src/)")

BEHAVIOR_HEADINGS = (
    "Capability delta",
    "Spec delta",
    "锚点",
    "Merge Danger",
    "证据",
)
BEHAVIOR_FIELDS = (
    "**Out of scope:**",
    "**契约影响:**",
    "**Door:**",
    "**Blast radius:**",
    "**最没把握的：**",
)
FORBIDDEN_PLACEHOLDERS = (
    "<one-way | two-way>",
    "<one sentence>",
    "<one word>",
    "<list, or 无>",
)
VALID_CLASSES = ("behavior", "mechanical", "docs")


def extract_template_version(template_text: str) -> str | None:
    match = WATERMARK_RE.search(template_text)
    return match.group(1) if match else None


def parse_classification(body: str) -> str | None:
    normalized = body.replace("\r\n", "\n")
    without_comments = re.sub(r"<!--.*?(?:-->|$)", "", normalized, flags=re.DOTALL)
    in_section = False
    for raw_line in without_comments.splitlines():
        line = raw_line.strip()
        if line.startswith("## 分级"):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section:
            continue
        if not line:
            continue
        token = line.split()[0].strip("*`").lower()
        if token in VALID_CLASSES:
            return token
        return None
    return None


def _check_door_value(normalized_body: str) -> str | None:
    match = re.search(r"\*\*Door:\*\*\s*([^\n]+)", normalized_body)
    if not match:
        return None
    raw_value = match.group(1).strip().strip("`*")
    if raw_value not in {"one-way", "two-way"}:
        return f"invalid **Door:** value '{raw_value}' (expected 'one-way' or 'two-way')"
    return None


def validate_pr(body: str, template_text: str, changed_files: list[str]) -> list[str]:
    errors: list[str] = []
    normalized = body.replace("\r\n", "\n")

    expected_version = extract_template_version(template_text)
    if not expected_version:
        return ["caller .github/PULL_REQUEST_TEMPLATE.md carries no watermark (pr tpl:vN)"]

    actual_version = extract_template_version(normalized)
    if actual_version != expected_version:
        if actual_version is not None:
            errors.append(
                f"stale template watermark: re-read .github/PULL_REQUEST_TEMPLATE.md "
                f"(now {expected_version}) and update the watermark comment verbatim."
            )
        else:
            errors.append(
                f"missing template watermark: copy '<!-- pr tpl:{expected_version} -->' "
                f"from .github/PULL_REQUEST_TEMPLATE.md into the PR body."
            )

    classification = parse_classification(normalized)
    if classification is None:
        errors.append(
            "cannot read classification under '## 分级' (expected: behavior | mechanical | docs)."
        )
        return errors

    if classification == "behavior":
        errors.extend(
            f"behavior PR is missing required section '## {heading}'."
            for heading in BEHAVIOR_HEADINGS
            if f"## {heading}" not in normalized
        )
        errors.extend(
            f"behavior PR is missing required field '{field}'."
            for field in BEHAVIOR_FIELDS
            if field not in normalized
        )
        errors.extend(
            f"PR body still contains template placeholder '{placeholder}'."
            for placeholder in FORBIDDEN_PLACEHOLDERS
            if placeholder in normalized
        )
        door_error = _check_door_value(normalized)
        if door_error:
            errors.append(door_error)
    else:
        violations = sorted(p for p in changed_files if FLOOR_RE.match(p))
        if violations:
            joined = ", ".join(violations)
            errors.append(
                f"classification floor: diff touches protected paths and cannot self-declare "
                f"'{classification}': {joined}"
            )

    return errors


def _git_changed_files(base_ref: str) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", "-z", f"origin/{base_ref}...HEAD"],
        check=True,
        capture_output=True,
    )
    # NUL-delimited git paths are unquoted. Escape invalid UTF-8 for readable diagnostics.
    output = result.stdout.decode("utf-8", errors="backslashreplace")
    return [path for path in output.split("\0") if path]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate PR body against template contract.")
    parser.add_argument("--template", default=".github/PULL_REQUEST_TEMPLATE.md")
    parser.add_argument("--base-ref", default="main")
    parser.add_argument("--body-file", default="")
    parser.add_argument("--changed-files-file", default="")
    args = parser.parse_args(argv)

    template_path = Path(args.template)
    if not template_path.is_file():
        print(f"[x] template not found: {template_path}")
        return 1
    try:
        template_text = template_path.read_text(encoding="utf-8")
        if args.body_file:
            body = Path(args.body_file).read_text(encoding="utf-8")
        else:
            body = os.environ.get("PR_BODY", "")

        if args.changed_files_file:
            raw = Path(args.changed_files_file).read_text(encoding="utf-8")
            changed_files = [line.strip() for line in raw.splitlines() if line.strip()]
        else:
            changed_files = _git_changed_files(args.base_ref)
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        detail = str(error)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            stderr = error.stderr
            if isinstance(stderr, bytes):
                detail = stderr.decode("utf-8", errors="backslashreplace").strip()
            else:
                detail = stderr.strip()
        print(f"::error::unable to read PR check inputs: {detail}")
        print("[x] PR check failed. Fix the inputs and rerun the checker.")
        return 1

    errors = validate_pr(body, template_text, changed_files)
    if errors:
        for err in errors:
            print(f"::error::{err}")
        print("[x] PR check failed. Read .github/PULL_REQUEST_TEMPLATE.md for full norms.")
        return 1

    cls = parse_classification(body)
    ver = extract_template_version(template_text)
    print(f"[ok] PR body conforms to template {ver} (classification: {cls}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
