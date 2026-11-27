from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

CJK_RE = re.compile(r"[㐀-䶿一-鿿]")
WORD_RE = re.compile(r"[A-Za-z0-9_]+")
ATX_HEADING_RE = re.compile(r"^#{1,6}(?:[ \t]|$)")
FENCE_START_RE = re.compile(r"^[ \t]*(`{3,}(?=[^`]*$)|~{3,})")
INLINE_CODE_RE = re.compile(r"(?P<ticks>`+)(?:(?!(?P=ticks))[^\n])*?(?P=ticks)")
MD_LINK_RE = re.compile(
    r"(?<!!)\[[^\]]+\]\(\s*(?:<([^>\n]*)>|([^)\s]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
REF_DEF_RE = re.compile(r"^[ \t]{0,3}\[[^\]]+\]:[ \t]*(?:<([^>\n]*)>|(\S+))", re.MULTILINE)

DEAD_PREFIXES = ("docs/records/", "docs/superpowers/")
SKIP_SCHEMES = ("http://", "https://", "mailto:")


class _UnreadableDocError(Exception):
    pass


def weighted_length(text: str) -> int:
    return len(CJK_RE.findall(text)) + len(WORD_RE.findall(text))


def _is_dead_rel(rel_posix: str) -> bool:
    return any(
        rel_posix == prefix.removesuffix("/") or rel_posix.startswith(prefix)
        for prefix in DEAD_PREFIXES
    )


def _living_docs(root: Path) -> list[Path]:
    docs: list[Path] = []
    for top_name in ("AGENTS.md", "CONTRIBUTING.md", "README.md"):
        candidate = root / top_name
        if candidate.is_file():
            docs.append(candidate)

    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.rglob("*.md")):
            rel = path.relative_to(root).as_posix()
            if _is_dead_rel(rel) or rel.startswith("docs/adr/"):
                continue
            docs.append(path)
    return docs


def _printable(text: str) -> str:
    return "".join(
        f"\\x{ord(char):02x}" if unicodedata.category(char) == "Cc" else char for char in text
    )


def _read_doc(path: Path, shown: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise _UnreadableDocError(
            f"{shown}: not valid UTF-8 (byte {error.start}: {error.reason})."
        ) from None
    except OSError as error:
        raise _UnreadableDocError(
            f"{shown}: cannot read file ({error.strerror or error})."
        ) from None


def _check_claude_purity(root: Path) -> list[str]:
    claude = root / "CLAUDE.md"
    if not claude.is_file():
        return ["CLAUDE.md is missing (expected single '@AGENTS.md' pointer)."]

    try:
        text = _read_doc(claude, "CLAUDE.md")
    except _UnreadableDocError as error:
        return [str(error)]
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    non_headings = [line for line in lines if not ATX_HEADING_RE.match(line)]
    headings = [line for line in lines if ATX_HEADING_RE.match(line)]
    if non_headings != ["@AGENTS.md"] or len(headings) > 1:
        return [
            "CLAUDE.md must contain only '@AGENTS.md' (and at most one optional '# ...' heading)."
        ]
    return []


def _check_agents_budget(root: Path, max_units: int) -> list[str]:
    agents = root / "AGENTS.md"
    if not agents.is_file():
        return ["AGENTS.md is missing."]

    try:
        text = _read_doc(agents, "AGENTS.md")
    except _UnreadableDocError as error:
        return [str(error)]
    units = weighted_length(text)
    if units > max_units:
        return [
            f"AGENTS.md exceeds size cap: {units} weighted units (max {max_units}). "
            "Move detail into CONTRIBUTING.md or docs/."
        ]
    return []


def _strip_fenced_code(text: str) -> tuple[str, int | None]:
    stripped: list[str] = []
    active_fence: tuple[str, int] | None = None
    unclosed_line: int | None = None
    for lineno, line in enumerate(text.splitlines(keepends=True), start=1):
        if active_fence is not None:
            marker, opening_length = active_fence
            close_re = re.compile(rf"^[ \t]*{re.escape(marker)}{{{opening_length},}}[ \t]*\r?\n?$")
            if close_re.match(line):
                active_fence = None
            stripped.append("\n" if line.endswith(("\r", "\n")) else "")
            continue

        opening = FENCE_START_RE.match(line)
        if opening:
            fence = opening.group(1)
            active_fence = (fence[0], len(fence))
            unclosed_line = lineno
            stripped.append("\n" if line.endswith(("\r", "\n")) else "")
        else:
            stripped.append(line)
    if active_fence is None:
        unclosed_line = None
    return "".join(stripped), unclosed_line


def _active_links(text: str) -> tuple[list[str], int | None]:
    stripped, unclosed_line = _strip_fenced_code(text)
    without_code = INLINE_CODE_RE.sub("", stripped)
    targets = [angle or bare for angle, bare in MD_LINK_RE.findall(without_code)]
    targets.extend(angle or bare for angle, bare in REF_DEF_RE.findall(without_code))
    return targets, unclosed_line


def _check_living_links(root: Path) -> list[str]:
    errors: list[str] = []
    resolved_root = root.resolve()
    for doc in _living_docs(root):
        shown_doc = _printable(doc.relative_to(root).as_posix())
        try:
            text = _read_doc(doc, shown_doc)
        except _UnreadableDocError as error:
            errors.append(str(error))
            continue
        targets, unclosed_line = _active_links(text)
        if unclosed_line is not None:
            errors.append(
                f"{shown_doc}: unclosed code fence starting at line {unclosed_line}; "
                "links after it were not checked."
            )
        for target in targets:
            if target.lower().startswith(SKIP_SCHEMES):
                continue

            path_part = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not path_part:
                continue

            shown = _printable(target)
            try:
                resolved = (doc.parent / path_part).resolve()
            except (OSError, ValueError):
                errors.append(f"{shown_doc}: invalid link target '{shown}'.")
                continue
            try:
                target_rel = resolved.relative_to(resolved_root).as_posix()
            except ValueError:
                errors.append(f"{shown_doc}: link escapes repository root '{shown}'.")
                continue

            if _is_dead_rel(target_rel):
                errors.append(
                    f"{shown_doc}: T1 violation: living doc must not link to dead record "
                    f"'{_printable(target_rel)}' (cite by plain-text name/date instead)."
                )
                continue
            try:
                exists = resolved.exists()
            except (OSError, ValueError):
                errors.append(f"{shown_doc}: invalid link target '{shown}'.")
                continue
            if not exists:
                errors.append(f"{shown_doc}: broken link target '{shown}'.")
    return errors


def check_repo(root: Path, max_agents_units: int = 1000) -> list[str]:
    errors: list[str] = []
    errors.extend(_check_claude_purity(root))
    errors.extend(_check_agents_budget(root, max_agents_units))
    errors.extend(_check_living_links(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run lightweight repository docs checks.")
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument("--max-units", type=int, default=1000)
    args = parser.parse_args(argv)

    errors = check_repo(args.root, max_agents_units=args.max_units)
    if errors:
        for error in errors:
            print(f"[x] {error}")
        return 1
    print("[ok] docs check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
