#!/usr/bin/env python3
"""Validate the survey structure, local links, and source-index consistency."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "reference" / "publications"
INDEX = PUB / "INDEX.md"

REQUIRED_SECTIONS = (
    "Key contributions",
    "Summary",
    "Key takeaways",
    "Why it matters",
)

REQUIRED_FIELDS = (
    "**Org**",
    "**Publisher**",
)

DIGEST_LINK_RE = re.compile(r"\]\(([a-zA-Z0-9_./+-]+\.md)\)")


def validate_narrative_and_links(errors: list[str]) -> None:
    survey = ROOT / "docs" / "SURVEY.md"
    text = survey.read_text(encoding="utf-8")
    sections = re.findall(r"^## (\d+|1b)\. ", text, re.MULTILINE)
    expected = ["0", "1", "1b", *map(str, range(2, 10))]
    if sections != expected:
        errors.append(f"SURVEY.md: expected main section order {expected}, found {sections}")
    for horizon in ("One year", "Three years", "Five years", "Ten years", "Beyond ten years"):
        if not re.search(r"^#### 5\.5\.\d+ " + horizon, text, re.MULTILINE):
            errors.append(f"SURVEY.md: missing forecast horizon {horizon!r}")

    # Old links remain valid through explicit anchors after heading rewrites.
    anchors = set(re.findall(r'<a id="([^"]+)"', text))
    for heading in re.findall(r"^#{1,6} (.+)$", text, re.MULTILINE):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        anchors.add(slug)
    documents = [ROOT / "README.md", *ROOT.glob("docs/*.md"),
                 *ROOT.glob("reference/*.md"), *PUB.glob("*.md")]
    for path in documents:
        body = path.read_text(encoding="utf-8-sig")
        for target in re.findall(r"\]\(([^\s)]+)\)", body):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue
            relative, _, fragment = target.partition("#")
            destination = (path.parent / relative).resolve() if relative else path.resolve()
            if not destination.exists():
                errors.append(f"{path.relative_to(ROOT)}: missing link target {target}")
            elif destination == survey and fragment and fragment not in anchors:
                errors.append(f"{path.relative_to(ROOT)}: missing survey anchor {fragment}")


CONTROLLER_RULE_DATE = "2026-11-25"  # the survey skill's controller rule; earlier ledgers were triaged before it
# Accepted EXCLUDE reasons on a controller-lane title (Codex 7 Dec 01:48: a bare "§4.6" or "already indexed"
# is not a disposition). Either (a) an owner is named — "already indexed" with a digest file or repos.md —
# or (b) §4.6 is cited together with an explicit disposition: the named row the lead was weighed against, or
# the reason it bears on none (domain application, keyword false positive, no controller change, a
# measurement claim weighed, an indexed mechanism family).
OWNER_RE = re.compile(r"already indexed[^|]*?`?([a-z0-9._-]+\.md)`?")
# A disposition carries content: the §4.6 row the lead was weighed against, in quotes; a domain application
# with the mechanism named in parentheses; a keyword false positive with its sense; or "no controller change".
DISPOSITION_RE = re.compile(r"§4\.6 row \"[^\"]{6,}\"|§4\.6's? [a-z-]+ rows? concern|domain application of [^;|]{8,}\([^)]{4,}\)|"
                            r"false positive — [^;|]{8,}|no controller change|"
                            r"bears on no §4\.6 row[^|]*?(?:beyond|because|:|, whose|, which)[^|]{8,}")


def _owner_exists(name: str) -> bool:
    return name == "repos.md" or (PUB / name).exists()


def controller_exclude_ok(decision: str) -> bool:
    m = OWNER_RE.search(decision)
    if m and _owner_exists(m.group(1)):
        return True
    return bool(DISPOSITION_RE.search(decision))


def _controller_keywords() -> list[str]:
    """The controller-lane keyword list lives in scripts/discover.py (CONTROLLER_MARK)."""
    text = (ROOT / "scripts" / "discover.py").read_text(encoding="utf-8")
    words: list[str] = []
    for block in ("CONTROLLER = [", "CONTROLLER_MARK = CONTROLLER + ["):
        start = text.find(block)
        if start < 0:
            continue
        end = text.find("]", start)
        words += re.findall(r'"([^"]+)"', text[start:end])
    return [w.lower() for w in words]


def ledger_row_errors(lines: list[str], ledger_date: str, keywords: list[str], label: str = "") -> list[str]:
    """Return the triage-guard errors for one ledger's lines (used by the validator and its tests).

    1. A literal bulk ``EXCLUDE (title-level)`` cell is always an error (Harness² miss, 3 Dec 2026).
    2. In a ledger dated on or after the controller rule (25 Nov 2026), a source row whose title carries a
       controller-lane keyword and whose decision is EXCLUDE must name a §4.6 disposition or an indexed
       owner; a generic EXCLUDE on such a row is an error (ChatGPT/Codex objection, 3 and 6 Dec 2026)."""
    found: list[str] = []
    for n, line in enumerate(lines, 1):
        if not line.startswith("| 20"):
            continue
        if "| **EXCLUDE (title-level)**" in line:
            found.append(f"{label}:{n}: bulk title-level EXCLUDE; decide the row under the controller rule")
            continue
        if ledger_date < CONTROLLER_RULE_DATE:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        title, decision = cells[1].lower(), cells[-1]
        if not decision.startswith("**EXCLUDE"):
            continue
        if any(k in title for k in keywords) and not controller_exclude_ok(decision):
            found.append(f"{label}:{n}: generic EXCLUDE on a controller-lane title; name the §4.6 row it bears on no part of, or the indexed owner")
    return found


def validate_ledgers(errors: list[str]) -> None:
    """Discovery-ledger triage guards; see ledger_row_errors."""
    keywords = _controller_keywords()
    for path in sorted((ROOT / "reference" / "discovery").glob("20*.md")):
        ledger_date = path.stem[:10]
        lines = path.read_text(encoding="utf-8").splitlines()
        errors.extend(ledger_row_errors(lines, ledger_date, keywords, str(path.relative_to(ROOT))))


def main() -> int:
    errors: list[str] = []
    validate_ledgers(errors)
    warnings: list[str] = []
    validate_narrative_and_links(errors)

    index_text = INDEX.read_text(encoding="utf-8")
    indexed = {
        Path(m).name
        for m in DIGEST_LINK_RE.findall(index_text)
        if not m.startswith("../") and Path(m).name != "INDEX.md"
    }
    digests = {
        p.name
        for p in PUB.glob("*.md")
        if p.name not in {"INDEX.md", "_TEMPLATE.md"}
    }

    for name in sorted(indexed - digests):
        errors.append(f"INDEX links missing file: reference/publications/{name}")
    for name in sorted(digests - indexed):
        errors.append(f"digest not in INDEX.md: reference/publications/{name}")

    for name in sorted(digests & indexed):
        text = (PUB / name).read_text(encoding="utf-8")
        for sec in REQUIRED_SECTIONS:
            if sec not in text:
                errors.append(f"{name}: missing section '{sec}'")
        for field in REQUIRED_FIELDS:
            if field not in text:
                errors.append(f"{name}: missing field {field}")

    m = re.search(r"\*\*Total:\*\*\s*(\d+)", index_text)
    if m and int(m.group(1)) != len(digests):
        errors.append(f"INDEX Total={m.group(1)} but found {len(digests)} digests")

    for bad in ("鈥", "\ufffd"):
        if bad in index_text:
            errors.append(f"INDEX.md contains mojibake marker {bad!r}")

    blueprint = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_blueprint.py"), "--check"],
        capture_output=True, text=True,
    )
    if blueprint.returncode != 0:
        errors.append(blueprint.stderr.strip() or "Architecture figure generation failed")
    narrative = (ROOT / "docs" / "SURVEY.md").read_text(encoding="utf-8")
    for name in ("architecture-overview.svg",):
        if not re.search(r'^!\[[^\]]+\]\(' + re.escape(name) + r'\)\n\n\*Figure \d+\.', narrative, re.MULTILINE):
            errors.append(f"SURVEY.md: {name} needs an image and an adjacent numbered caption")

    print(f"digests={len(digests)} indexed={len(indexed)}")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if errors:
        print(f"FAILED: {len(errors)} error(s)")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
