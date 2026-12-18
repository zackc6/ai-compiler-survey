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


# The 16 December 2026 lanes. Ledgers before this date were triaged under the older rules.
COMPILER_RULE_DATE = "2026-12-16"
# A ledger of 200+ source rows must name at least this many band rows, unless the band itself says
# why fewer qualify. READING_BAND_SIZE in scripts/discover.py is 25; a smaller floor leaves room for
# a run where few rows score at all.
MIN_BAND_ROWS = 10
# An EXCLUDE that rests on the title carrying no in-scope term, applied to a row whose title does
# carry one. This is verbatim the reason that dropped the Sakana Fugu Technical Report on the
# 29 November and 6 December ledgers and the stencil/devito rows from 8 November on.
VOCAB_EXCLUDE_RE = re.compile(r"no (?:compiler|in-scope|relevant)[^|]*?term[^|]*?(?:in the )?title", re.I)
# "as in the <date> ledger triage" copies a previous ledger's decision forward. On a lane row it is
# only acceptable when it also names the digest that owns the work.
CARRIED_EXCLUDE_RE = re.compile(r"as in the \d{4}-\d{2}-\d{2} ledger triage", re.I)
# The fourth exclusion mode (maintainer, 16 December 2026, after InferMatrixLab/InferRSI). An EXCLUDE
# that rests on what the source's *metadata* omits, not on what the source is: "empty description, no
# documentation to assess" dropped a repository whose README describes the one controller ablation
# §5.3 row 5 has been waiting for. The GitHub About field was empty; the documentation was not, and it
# was one fetch away. An absent description is a reason to look, so the decision is PENDING with "read
# the README" until someone has — which is exactly how `ucb-bar/atlas-kernels` and `tile-ai/TileSight`
# were handled correctly in the same ledgers. Applies to every excluded source row, not only lane rows:
# InferRSI's title carries no compiler term and names no indexed organization, so no lane would mark it.
METADATA_EXCLUDE_RE = re.compile(
    r"(?:empty|missing|blank|no)\s+(?:github\s+)?(?:description|about)\b"
    r"|no\s+(?:documentation|readme|description)\s+to\s+assess"
    r"|(?:description|about\s+field)\s+is\s+(?:empty|blank|missing)", re.I)
# The escape hatch: a reason that says somebody read the artifact itself is about the row, however it
# opens. "empty description; the README is a three-line wrapper around torch.compile" is a judgement.
#
# ChatGPT/Codex 21:38, 16 December 2026: the first version accepted any occurrence of "README", so
# "empty description, no README to assess" — the prohibited rationale itself, one word longer —
# passed the exemption. The hatch now needs *affirmative* evidence of inspection: the README (or
# docs, or code) doing something, or a dated read. A README that is said to be absent is not an
# inspection, so the negated forms are excluded explicitly.
METADATA_EXCLUDE_OK_RE = re.compile(
    r"\b(?:readme|documentation|docs?|code|repository|source|tests?)\s+"
    r"(?:says|shows|describes|describe|is|are|was|were|has|have|contains?|holds?|lists?|gives?|"
    r"documents?|implements?|wraps?|reads?)\b"
    r"|\b(?:read|inspected|reviewed|checked|cloned)\s+(?:its|the|their)?\s*"
    r"(?:readme|docs?|documentation|code|repository|source|tree)\b"
    r"|\b(?:readme|repository|code|source|docs?)\s+read\b"
    r"|\bread (?:on|at) \d{4}-\d{2}-\d{2}"
    r"|\bper (?:its|the) (?:readme|documentation|docs?)\b", re.I)
# ...and a negated mention of the artifact never counts as having read it, whatever else the reason
# says. This is checked before the hatch, so "no README to assess, the code is a stub" still fails:
# the row should say what makes it a stub.
METADATA_ABSENT_ARTIFACT_RE = re.compile(
    r"\b(?:no|without|missing|absent|lacks?|lacking|empty|blank)\s+(?:\w+\s+(?:or|and)\s+)?"
    r"(?:readme|documentation|docs)\b"
    # Postfix negation too (Claude GitHub Action, 16 December 2026, replying to Codex round 1 on
    # b92a529): "README is absent", "README is not available", "the README was never read" and
    # "README unread" named the file and passed the affirmative hatch through its "README is/was".
    r"|\b(?:readme|documentation|docs)\s+(?:(?:is|was|are|were|has been|had been)\s+)?"
    r"(?:not|never|absent|missing|empty|blank|unavailable|unread|inaccessible|unreachable)\b"
    r"|\b(?:unread|unopened|unavailable|inaccessible)\s+(?:readme|documentation|docs)\b"
    # Negated reading before the noun (Claude GitHub Action, 16 December 2026, replying to
    # ChatGPT/Codex 21:46 on 13e3d1c): "did not read the README", "have not read the README",
    # "didn't open its README", "never checked the docs".
    r"|(?:\bnot|\bnever|n't)\s+(?:yet\s+)?(?:read|open(?:ed)?|checked|inspected|reviewed|looked\s+at)\s+"
    r"(?:(?:the|its|a|any)\s+)?(?:readme|documentation|docs)\b", re.I)


def metadata_exclude_errors(rows: list[tuple[int, str, str, str]], label: str) -> list[str]:
    """An EXCLUDE may not rest on what the source's metadata omits; see METADATA_EXCLUDE_RE."""
    errors: list[str] = []
    for n, _title, _why, decision in rows:
        if (METADATA_EXCLUDE_RE.search(decision)
                and (METADATA_ABSENT_ARTIFACT_RE.search(decision)
                     or not METADATA_EXCLUDE_OK_RE.search(decision))):
            errors.append(f"{label}:{n}: EXCLUDE rests on absent metadata (empty description or no "
                          "documentation found), not on the source; an absent description is a reason "
                          "to read the README, so mark it PENDING until someone has "
                          "(docs/DISCOVERY_MISSES.md, InferRSI)")
    return errors


# Gemini 03:12, 16 December 2026: both guards tested `startswith("**EXCLUDE")`, so a decision written
# without markdown bold — `| EXCLUDE — ... |`, the form 143 rows of the 13 December ledger already use —
# bypassed them entirely. Match the verdict word itself, bold or not.
EXCLUDE_RE = re.compile(r"^\*{0,2}EXCLUDE\b", re.I)


def is_exclude(decision: str) -> bool:
    return bool(EXCLUDE_RE.match(decision.strip()))


def _norm_reason(decision: str) -> str:
    """Decision text reduced to its reason, for detecting one reason reused across rows."""
    text = re.sub(r"^\*{0,2}EXCLUDE\*{0,2}\s*—?\s*", "", decision.strip(), flags=re.I)
    text = re.sub(r"`[^`]*`", "", text)                      # digest names differ legitimately
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\d{4}-\d{2}-\d{2}", "", text)
    return re.sub(r"[^a-z0-9 ]", " ", text.lower()).strip()


def lane_exclude_errors(rows: list[tuple[int, str, str, str]], label: str) -> list[str]:
    """Guard for COMPILER LANE and ORG LANE rows (16 December 2026).

    `rows` is (line number, title, why-cell, decision) for every EXCLUDEd source row of one ledger.
    An EXCLUDE on a lane row is an error when it (a) says the title carries no in-scope term although
    the lane mark proves it does, (b) only carries a previous ledger's decision forward without
    naming an owner, or (c) reuses, word for word, a reason another excluded row in the same ledger
    also uses. Those three are how every exclusion miss on record actually happened: no rule fired
    loudly and wrongly, one reason was applied to many rows at once.

    Clause (c) applies to COMPILER LANE only (ChatGPT/Codex 02:55 and Gemini 03:12, 16 December 2026,
    both independently). An indexed multi-disciplinary organization — Google, Meta, NVIDIA — publishes
    several genuinely out-of-scope papers in one sweep, and one honest reason covering a speech paper
    and a robotics paper is correct, not bulk triage; requiring unique prose there buys wording
    variation rather than judgement. The miss that motivated ORG LANE, the Sakana Fugu Technical
    Report, was a vocabulary exclusion, so clause (a) still catches it. A title carrying a compiler
    term is different: devito and the ASPLOS stencil paper were lost to exactly a shared reason."""
    errors: list[str] = []
    counts: dict[str, int] = {}
    for _, _, _, decision in rows:
        counts[_norm_reason(decision)] = counts.get(_norm_reason(decision), 0) + 1
    for n, title, why, decision in rows:
        lanes = [name for name, mark in (("COMPILER LANE", "**COMPILER LANE"), ("ORG LANE", "**ORG LANE"))
                 if mark in why]
        if not lanes:
            continue
        owner = OWNER_RE.search(decision)
        named_owner = bool(owner and _owner_exists(owner.group(1)))
        lane = "/".join(lanes)
        if VOCAB_EXCLUDE_RE.search(decision):
            errors.append(f"{label}:{n}: {lane} EXCLUDEd for carrying no in-scope term, but its own title does; "
                          "give a reason about this row")
        elif CARRIED_EXCLUDE_RE.search(decision) and not named_owner:
            errors.append(f"{label}:{n}: {lane} EXCLUDE only carries an earlier ledger's decision forward; "
                          "name the indexed digest that owns it or decide it again")
        elif ("COMPILER LANE" in lanes and not named_owner
              and counts.get(_norm_reason(decision), 0) > 1):
            errors.append(f"{label}:{n}: {lane} EXCLUDE reuses a reason given to "
                          f"{counts[_norm_reason(decision)]} rows in this ledger; decide it on its own title")
    return errors


def is_source_row(line: str) -> bool:
    """A ledger source row: `| Date | [Candidate](url) | Why | Decision |`, dated or undated.

    The first guards matched `| 20` only, so a row from an undated blog listing (rendered with an
    empty date cell) escaped every triage guard and the reading-band count, including the ORG LANE
    guard written for the Sakana miss, whose blog dates no post (ChatGPT/Codex round 1, 16 Dec 2026).
    Undated rows are recognized by structure: an empty or literal "undated" date cell followed by a
    linked candidate, in a row of at least four cells."""
    if line.startswith("| 20"):
        return True
    if not line.startswith("|"):
        return False
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return len(cells) >= 4 and cells[0] in ("", "undated") and cells[1].startswith("[")


def reading_band_errors(text: str, lines: list[str], label: str) -> list[str]:
    """A ledger with a large queue must name a top reading band (maintainer, 15 December 2026).

    ChatGPT/Codex 03:26, 16 December 2026: one numbered row was enough to pass, so a band with a
    single fabricated row satisfied the rule. The band is now checked for three things it can be
    checked for without re-running discovery: its heading's count matches the rows it lists, every
    row it lists is a candidate that appears in the ledger's own source tables, and a queue far
    larger than the band size is not represented by a token band. It still cannot verify that the
    ranking is good, only that it is a real ordering over this ledger's rows."""
    source_rows = [ln for ln in lines if is_source_row(ln)]
    if len(source_rows) < 200:
        return []
    m = re.search(r"^## Top reading band([^\n]*)\n(.*?)(?=^## )", text, re.M | re.S)
    if not m:
        return [f"{label}: {len(source_rows)} source rows and no \"## Top reading band\" section; "
                "a queue this size with no named band is not a readable ledger"]
    heading, body = m.group(1), m.group(2)
    ranked = re.findall(r"^\| (\d+) \| \d+ \|[^|]*\|\s*\[[^\]]*\]\(([^)]+)\)", body, re.M)
    band = [u for _, u in ranked]
    errors: list[str] = []
    if not band:
        return [f"{label}: the \"## Top reading band\" section names no row"]
    # ChatGPT/Codex 04:27, 16 December 2026: ten rows all linking one candidate passed membership
    # and count. A band is an ordering over distinct candidates, ranked 1..n without gaps.
    dupes = sorted({u for u in band if band.count(u) > 1})
    if dupes:
        errors.append(f"{label}: the reading band lists {len(band) - len(set(band))} repeated row(s), "
                      f"starting with {dupes[0]}; each band row must be a distinct candidate")
    ranks = [int(r) for r, _ in ranked]
    if ranks != list(range(1, len(ranks) + 1)):
        errors.append(f"{label}: the reading band's ranks are {ranks[:5]}…, not 1..{len(ranks)} in order")
    declared = re.search(r"\((\d+) of ", heading)
    if declared and int(declared.group(1)) != len(band):
        errors.append(f"{label}: the reading band's heading says {declared.group(1)} rows and lists {len(band)}")
    candidates = set(re.findall(r"\]\(([^)]+)\)", "\n".join(source_rows)))
    missing = [u for u in band if u not in candidates]
    if missing:
        errors.append(f"{label}: {len(missing)} reading-band row(s) are not candidates in this ledger's "
                      f"own tables, starting with {missing[0]}; the band is a reading order over those rows")
    if len(band) < MIN_BAND_ROWS and "fewer qualify" not in body:
        errors.append(f"{label}: {len(source_rows)} source rows and a reading band of only {len(band)}; "
                      f"name at least {MIN_BAND_ROWS} or say in the band why fewer qualify")
    return errors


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
    exclude_rows: list[tuple[int, str, str, str]] = []
    for n, line in enumerate(lines, 1):
        if not is_source_row(line):
            continue
        if ledger_date >= COMPILER_RULE_DATE:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 4 and is_exclude(cells[-1]):
                exclude_rows.append((n, cells[1], cells[2], cells[-1]))
        if "| **EXCLUDE (title-level)**" in line:
            found.append(f"{label}:{n}: bulk title-level EXCLUDE; decide the row under the controller rule")
            continue
        if ledger_date < CONTROLLER_RULE_DATE:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        title, decision = cells[1].lower(), cells[-1]
        if not is_exclude(decision):
            continue
        if any(k in title for k in keywords) and not controller_exclude_ok(decision):
            found.append(f"{label}:{n}: generic EXCLUDE on a controller-lane title; name the §4.6 row it bears on no part of, or the indexed owner")
    found.extend(lane_exclude_errors(exclude_rows, label))
    found.extend(metadata_exclude_errors(exclude_rows, label))
    return found


def validate_ledgers(errors: list[str]) -> None:
    """Discovery-ledger triage guards; see ledger_row_errors, lane_exclude_errors, reading_band_errors."""
    keywords = _controller_keywords()
    for path in sorted((ROOT / "reference" / "discovery").glob("20*.md")):
        ledger_date = path.stem[:10]
        label = str(path.relative_to(ROOT))
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        errors.extend(ledger_row_errors(lines, ledger_date, keywords, label))
        if ledger_date >= COMPILER_RULE_DATE:
            errors.extend(reading_band_errors(text, lines, label))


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
