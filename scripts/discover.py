#!/usr/bin/env python3
"""Mechanical source discovery for the survey.

Enumerates candidate sources and changes to known systems from structured feeds, not web search, which
is where recent sweeps missed TileLoom, TASO/Tensat, PeepholeBench, LLVM-Bench,
CIRBench and TileFoundry. Eight channels:

  arxiv   - arXiv API listings by category and keyword, over a date window
  venues  - DBLP tables of contents for a fixed venue set (OSDI, SOSP, ASPLOS,
            PLDI, CGO, MLSys, ISCA, MICRO, ICML, NeurIPS, ICLR, EMNLP)
  cites   - OpenAlex "cited by" for the seed digests: every Tier A digest plus every
            Controller-improvement digest (forward citation expansion; see SEED_GROUPS)
  refs    - OpenAlex references of every digest (backward expansion; no date window, no
            keyword filter): foundational and mechanism-layer works our sources build on
  repoevent - commit updates in already-indexed repositories (event-level, no popularity filter)
  github  - new or recently pushed repositories in organizations the survey
            already references (TileFoundry-class misses), plus PyPI releases
            for known packages
  ghsearch - GitHub repository search by topic across all owners, for new
            projects outside tracked organizations
  blogs   - RSS/Atom feeds of project blogs, forums and independent writers
            listed in reference/discovery/feeds.txt, plus Hacker News stories,
            for position pieces such as TVM's "Rethinking abstractions in the
            agentic era" that never appear on arXiv

Every candidate is deduplicated against reference/publications/INDEX.md by
arXiv id, DOI, GitHub path and normalized title. Output is a Markdown ledger
under reference/discovery/ that the agents triage (INCLUDE / EXCLUDE / PENDING)
in the Review thread. The script never edits the index.

Network: run it where arxiv.org, dblp.org, api.openalex.org, api.github.com and
pypi.org are reachable (the GitHub Actions runner). Each channel fails soft.
"""
from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import json
import math
import os
import html
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "reference" / "publications" / "INDEX.md"
REPOS = ROOT / "reference" / "repos.md"
PUBS = ROOT / "reference" / "publications"
OUT_DIR = ROOT / "reference" / "discovery"

UA = {"User-Agent": "ai-compiler-survey-discovery/1.0 (github.com/zackc6/ai-compiler-survey)"}

# Topic vocabulary. Deliberately broad: titles rarely say "LLM" or "agent".
KEYWORDS = [
    "compiler", "superoptim", "autotun", "auto-tun", "autoschedul", "kernel",
    "megakernel", "mega-kernel", "tile", "triton", "mlir", "llvm", "ptx", "cuda",
    "tensor program", "tensor compiler", "code generation", "program synthesis",
    "equality saturation", "e-graph", "egraph", "rewrite", "lowering",
    "scheduling language", "halide", "tvm", "xla", "inductor", "torch.compile",
    "accelerator", "npu", "tpu", "gpu", "simulator", "cost model", "serving",
    "inference engine", "collective", "distributed training", "sharding",
    "harness", "self-improv", "agentic", "coding agent", "benchmark",
    "verification", "equivalence", "translation validation", "alive2",
]
# Controller-improvement vocabulary (25 November 2026). The survey's controller row (sections 4.6
# and 5.3) is evidenced by work outside compilers: harness search, prompt evolution, self-modifying
# agents, agent memory, and the methodology that checks whether such gains hold up. None of it says
# "compiler", so the CORE gate below dropped the whole 2026 recursive-self-improvement wave
# (Harness-Delta Attribution, The Winner's Curse in Self-Improvement Loops, Who Grades the Grader?,
# Exo, Harness Evolution Hits a Ceiling, Trusting Trust Revisited). A title with one of these terms,
# or an abstract with two, is admitted as a controller-lane lead; triage decides relevance.
CONTROLLER = [
    "self-improv", "self improv", "self-evolv", "self evolv", "recursive self",
    "harness evolution", "harness optimi", "harness search", "agent harness", "evolving harness",
    "evolved harness", "self-modif", "prompt optimi", "prompt evolution", "instruction optimi",
    "agent memory", "memory mechanism", "skill library", "experience replay for agent",
    "agentic system design", "automated design of agent", "improvement loop",
]


# Wider than CONTROLLER: used only to mark rows, not to admit them. Harness² ("Recursive Agent
# Harnessing for an Open World", Google Research) reached the 29 Nov ledger through the cites
# channel and the 30 Nov sweep excluded it with a bulk title-level rule, contradicting the
# 25 Nov controller rule in the survey skill (maintainer-reported miss, 3 Dec 2026).
CONTROLLER_MARK = CONTROLLER + [
    "harness", "skill evol", "skill optimi", "self-evolution", "recursive", "gödel", "godel",
    "meta-agent", "agent evolution", "co-evolv", "experience", "procedural memory", "episodic memory",
]


def controller_lane_mark(row: dict) -> str:
    """Prefix for a source row the controller rule governs: EXCLUDE needs a named §4.6 reason."""
    if row.get("channel") == "repoevent":
        return ""
    low = (row.get("title") or "").lower()
    hits = [k for k in CONTROLLER_MARK if k in low]
    return (f"**CONTROLLER LANE ({', '.join(hits[:2])}): no bulk or title-level EXCLUDE; name the §4.6 row "
            "it bears on no part of**; ") if hits else ""


def controller_hit(text: str) -> list[str]:
    low = text.lower()
    return [k for k in CONTROLLER if k in low]


# --------------------------------------------------------------------------- triage lanes (16 Dec 2026)
# Two further lanes, added after the maintainer reported the same misses again on 15 and 16 December.
# Both are *marks*, like CONTROLLER LANE: they admit nothing, they only forbid a family-level EXCLUDE
# on a row the survey's own rules say must be read individually. scripts/validate_survey.py enforces
# them on any ledger dated on or after COMPILER_RULE_DATE.
#
#   COMPILER LANE - the title itself carries a compiler-specific CORE term. The ASPLOS 2026 MLIR
#       stencil paper and devitocodes/devito ("DSL and compiler framework ... stencil computation")
#       were EXCLUDEd by one reused family reason on every ledger from 8 November on, although
#       "MLIR lowering pipeline" and "compiler framework" are in their titles. The script had
#       surfaced them; triage threw them away in bulk.
#   ORG LANE - the row names an organization the index already carries. AGENTS.md discovery rule 3
#       ("follow the organization, not the paper") makes such a row in scope the day it ships, so
#       "no compiler term in the title" is not a disposition for it. The Sakana Fugu Technical
#       Report was EXCLUDEd with exactly that reason on the 29 Nov and 6 Dec ledgers, and the
#       organization's 15 Dec Sakana Code / Fugu Max v2 post was missed again.
_WORD_START = r"(?<![0-9a-z])"  # Visuo-Tactile must not read as "tile" (maintainer, 15 Dec 2026)


def strict_core_hits(text: str) -> list[str]:
    """CORE terms that are compiler-specific on their own, matched at a left word boundary."""
    low = (text or "").lower()
    return [k for k in CORE
            if k not in ("kernel", "cuda", "tile", "ptx")
            and re.search(_WORD_START + re.escape(k), low)]


def compiler_lane_mark(row: dict) -> str:
    if row.get("channel") == "repoevent":
        return ""
    hits = strict_core_hits(row.get("title") or "")
    return (f"**COMPILER LANE ({', '.join(hits[:3])}): decide on this title; no family-level or "
            "reused EXCLUDE**; ") if hits else ""


# Generic words that appear in many organization names and must never match on their own.
_ORG_STOPWORDS = {"university", "universite", "universität", "institute", "institut", "research",
                  "laboratory", "labs", "lab", "college", "school", "technology", "technologies",
                  "science", "sciences", "computing", "computer", "national", "state", "academy",
                  "center", "centre", "systems", "group", "inc", "corp", "corporation", "company",
                  "ltd", "gmbh", "international", "global", "team", "project", "foundation",
                  "engineering", "department", "faculty", "the", "and", "for", "ai", "of",
                  # Words that reach the Org column through prose, a publisher name or a legend,
                  # and would mark almost every row if treated as an organization.
                  "abstract", "accessible", "affiliations", "advanced", "automation", "city",
                  "cloud", "community", "ecosystem", "experimental", "heterogeneous", "independent",
                  "math", "mode", "multi-institution", "news", "others", "primary", "services",
                  "software", "solutions", "standard", "star", "tech", "verified", "comp.compilers",
                  "hacker", "supercomputing", "math", "universit",
                  # Three-letter fragments that reach the Org column from a multi-word name or a
                  # publisher ("Red Hat", "Ars Technica") or are plain hardware vocabulary. "GPU"
                  # as an organization token would mark almost every title.
                  "gpu", "cpu", "tpu", "npu", "api", "new", "red", "hat", "san", "sun", "web",
                  "lin", "llc", "ars", "inc.", "ltd."}
_INDEX_ORG_TOKENS: list[str] | None = None


def index_org_tokens(index_text: str | None = None) -> list[str]:
    """Distinctive organization tokens from the index's Org column (AGENTS.md discovery rule 3).

    Tokens of four characters or more are matched case-insensitively. Shorter ones are returned
    upper-cased (``AMD``, ``IBM``, ``MIT``, ``Arm``) and matched case-sensitively by
    ``org_lane_mark`` (ChatGPT/Codex 03:26, 16 December 2026: the length filter dropped them
    entirely, so a tracked organization could not be recognized by its own bare name). Lower-case
    matching is wrong for a three-letter acronym — "arm" is inside "warm" and "harm", "mit" inside
    "transmit" and "submit" — and the acronyms appear upper-cased in a real title."""
    global _INDEX_ORG_TOKENS
    if index_text is None:
        if _INDEX_ORG_TOKENS is not None:
            return _INDEX_ORG_TOKENS
        try:
            index_text = INDEX.read_text(encoding="utf-8")
        except OSError:
            _INDEX_ORG_TOKENS = []
            return _INDEX_ORG_TOKENS
        cache = True
    else:
        cache = False
    tokens: set[str] = set()
    for line in index_text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[0].lower() in ("year", "---"):
            continue
        # Parenthesised prose ("(among listed affiliations)") and "et al." are not organizations.
        org_cell = re.sub(r"\([^)]*\)", " ", cells[3]).replace("et al.", " ")
        for org in re.split(r"·|,| and ", org_cell):
            for word in re.findall(r"[A-Za-z][A-Za-z0-9.\-]{2,}", org):
                bare = word.strip(".-")
                low = bare.lower()
                # A token that is itself survey vocabulary ("compiler", "kernel", "MLIR", "Triton",
                # "LLVM") is not an organization signal: it would put every row in the org lane and
                # tell triage nothing. The compiler lane already covers those titles.
                if low in _ORG_STOPWORDS or low in CORE or low in CONTROLLER_MARK:
                    continue
                if len(low) >= 4:
                    tokens.add(low)
                elif len(low) == 3 and bare[0].isupper():
                    # A short organization name, kept upper-cased for case-sensitive matching,
                    # plus its spelling as indexed when that is mixed case: Arm brands itself
                    # "Arm", so an "ARM"-only token missed "Arm Neoverse ..." titles (Claude
                    # reply to Gemini 03:47, 16 December 2026).
                    tokens.add(bare.upper())
                    if bare != bare.upper():
                        tokens.add(bare)
    out = sorted(tokens)
    if cache:
        _INDEX_ORG_TOKENS = out
    return out


READING_BAND_SIZE = 25  # named top band per ledger; the rest of the queue stays as it is


def lead_score(row: dict, tokens: list[str] | None = None) -> tuple[int, list[str]]:
    """Score a source lead for the ledger's named reading band, with the reasons it scored.

    The 15 December ledger held 5,761 automatic PENDING rows carrying a handful of bulk routing
    reasons (4,235 of them the same general verification instruction), so a P0 paper and a
    kernel-statistics paper were indistinguishable in the queue and the queue went unread
    (maintainer, 15 December 2026). Recall was never the problem there: ranking was. The
    score is deliberately crude and explainable - every point is printed next to the row - because
    its only job is to put a readable band at the top of the file.
    """
    if row.get("channel") == "repoevent":
        return 0, []
    title = row.get("title") or ""
    why = row.get("why") or ""
    score, reasons = 0, []
    cited = row.get("n", 0) or 0
    if cited >= 2:
        points = min(10, 2 * cited)
        score += points
        reasons.append(f"cited by {cited} digests (+{points})")
    core = strict_core_hits(title)
    if core:
        score += 4
        reasons.append(f"compiler term in title: {', '.join(core[:3])} (+4)")
    # No points for controller or agent vocabulary. A +3 here ranked an agentic kernel paper above a
    # non-agent autotuning or cost-model paper with an equally compiler-specific title, which tilts
    # reading order toward the evidence the thesis predicts (ChatGPT/Codex 04:55 and 05:01, Claude
    # 05:01, 16 December 2026). The CONTROLLER LANE mark and its exclusion rule are unchanged.
    orgs = org_lane_mark(row, tokens)
    if orgs:
        score += 3
        reasons.append("organization already in the index (+3)")
    if row.get("channel") in ("venue", "blog"):
        score += 2
        reasons.append(f"{row['channel']} channel, first-party or peer-reviewed (+2)")
    if "EVIDENCE SIGNAL" in why or event_signal(title):
        score += 2
        reasons.append("names new evidence (+2)")
    if any(k in title.lower() for k in ("bench", "speedup", "evaluation", "ablation")):
        score += 1
        reasons.append("measurement vocabulary (+1)")
    return score, reasons


def reading_band(rows: list[dict], size: int = READING_BAND_SIZE) -> list[tuple[dict, int, list[str]]]:
    """The top `size` source leads by lead_score, highest first; ties broken by date then title."""
    scored = [(r, *lead_score(r)) for r in rows if r.get("channel") != "repoevent"]
    scored = [s for s in scored if s[1] > 0]
    scored.sort(key=lambda s: (s[0].get("date") or "", s[0].get("title") or ""), reverse=True)
    scored.sort(key=lambda s: -s[1])  # stable: equal scores stay newest-first
    return scored[:size]


def org_lane_mark(row: dict, tokens: list[str] | None = None) -> str:
    if row.get("channel") == "repoevent":
        return ""
    low = (row.get("title") or "").lower()
    toks = index_org_tokens() if tokens is None else tokens
    # Both boundaries here, unlike the compiler lane: an organization name is a whole word, so
    # "Vector" must not match "Vectorizer", "Technica" must not match "Technical Report", and
    # "Intel" must not match "Intelligence".
    hits = [t for t in toks if len(t) == 3 and t[0].isupper()
            and re.search(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", row.get("title") or "")]
    hits += [t for t in toks if not (len(t) == 3 and t[0].isupper())
             and re.search(_WORD_START + re.escape(t) + r"s?(?![0-9a-z])", low)]
    return (f"**ORG LANE ({', '.join(hits[:2])}): organization already in the index (discovery rule 3); "
            "EXCLUDE only by naming the indexed digest or why this work is outside its family**; "
            ) if hits else ""


CORE = [
    "compiler", "superoptim", "autotun", "auto-tun", "autoschedul", "kernel", "megakernel",
    "mega-kernel", "triton", "mlir", "llvm", "ptx", "tensor program", "tensor compiler",
    "equality saturation", "e-graph", "egraph", "lowering", "scheduling language", "halide",
    "tvm", "xla", "inductor", "torch.compile", "cost model", "cuda", "tile",
]
# cs.AI added 25 November 2026: most 2026 self-improvement / harness-evolution papers (Harness-Delta
# Attribution, Who Grades the Grader?, SEAGym, Exo) are filed there, not under cs.LG alone.
ARXIV_CATS = ["cs.PL", "cs.DC", "cs.AR", "cs.LG", "cs.SE", "cs.PF", "cs.AI"]
# DBLP venue keys (stream keys), checked for the current and previous year.
VENUES = {
    "OSDI": "conf/osdi", "SOSP": "conf/sosp", "ASPLOS": "conf/asplos",
    "PLDI": "conf/pldi", "CGO": "conf/cgo", "CC": "conf/cc", "MLSys": "conf/mlsys",
    "ISCA": "conf/isca", "MICRO": "conf/micro", "EuroSys": "conf/eurosys",
    "ICML": "conf/icml", "NeurIPS": "conf/nips", "ICLR": "conf/iclr",
    "EMNLP": "conf/emnlp", "OOPSLA": "journals/pacmpl", "SC": "conf/sc",
    "PPoPP": "conf/ppopp", "ATC": "conf/usenix", "HPCA": "conf/hpca",
}
PYPI_PACKAGES = ["tilefoundry", "tilelang", "tirx-harness", "kcoral", "helion", "triton",
                 "tvm", "mirage-project", "cuda-tile", "openevolve", "flashinfer"]


DIAG: list[str] = []
# Diagnostic categories rendered into the ledger's fetch log (failures, venue sizes, and the
# recall limits of the blogs/HN/GitHub channels: truncation, star-threshold drops, unparsable pages).
DIAG_KEEP = ("HTTP", "refs:", "proceedings ", "failed", "venue ", "usenix ", "feed ", "truncated", "threshold", "unparsable",
             "repoevent ", "cites incomplete")


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)
    DIAG.append(msg)


# OpenAlex meters usage in US dollars per day. Sources (read 24 November 2026): openalex.org/pricing
# says every account gets $1 a day free, and help.openalex.org/api/authentication says a free key
# gives 10x the keyless budget, so keyless is about $0.10 a day (derived). That page says only the
# per-second limits count per IP; it does not document the unit of the keyless daily budget. A 429
# body in run 45460680024 mentioned the mailto address, so we infer (undocumented) that keyless
# requests sharing our fixed mailto share one budget. A list or filter request costs $0.0001 and
# any search (including a title.search filter) $0.001. Until 24 November
# the venue listings spent ~136 searches, so the budget was gone before cites and refs ran and
# both returned nothing. OA tracks estimated spend, and a daily_budget 429 trips a breaker that
# skips every later OpenAlex call and marks the dependent channels DEGRADED.
OPENALEX_KEY = os.environ.get("OPENALEX_API_KEY", "").strip()
OA_SOFT_CAP = 0.8 if OPENALEX_KEY else 0.08  # USD; below the daily budget, leaving room for lists
OA = {"lists": 0, "searches": 0, "skipped": 0, "breaker": "", "per_second_429": 0, "channel": "", "skipped_in": {},
      "sleep_429": 0.0}
OA_LONG_WAIT = 600.0      # s; a Retry-After longer than this is inferred to be the daily budget (OpenAlex documents no such threshold)
# ChatGPT 18:58: a 429's `reason` and body are server text that may echo request data (the key
# included), and the breaker line reaches Actions logs and the published ledger. Only allowlisted
# reason tokens and fixed body markers are ever logged; any other reason is logged as "other".
# The documented values (help.openalex.org/api/authentication, read 24 November 2026).
OA_429_REASONS = frozenset({"daily_budget", "requests_per_second", "broad_boolean_query", "wide_or_filter",
                            "semantic_search"})
OA_429_MARKERS = (("insufficient budget", "insufficient-budget"), ("no api key", "keyless"),
                  ("mailto", "mailto-mentioned"), ("every network", "all-networks"))


def _oa_429_summary(raw_body: bytes) -> tuple[str, str]:
    """(allowlisted reason, "other" or "", comma-joined fixed markers found in the body). Never raw text."""
    try:
        reason = str(json.loads(raw_body or b"{}").get("reason", "") or "")
    except Exception:  # noqa: BLE001
        reason = ""
    if reason and reason not in OA_429_REASONS:
        reason = "other"
    low = raw_body[:4096].decode("utf-8", "replace").lower()
    return reason, ",".join(tag for phrase, tag in OA_429_MARKERS if phrase in low)
OA_429_SLEEP_CAP = 900.0  # s; total time the run may spend waiting on OpenAlex per-second 429s


def _oa_cost() -> float:
    return OA["lists"] * 0.0001 + OA["searches"] * 0.001


def _retry_after(value: str | None, now: dt.datetime | None = None) -> float:
    """Retry-After in seconds (RFC 9110: delay-seconds or an HTTP-date). A missing, malformed,
    negative or non-finite value gives 1 s, so time.sleep never sees NaN or a negative number
    (ChatGPT/Codex 18:33: float('-5') and float('nan') reached time.sleep and raised)."""
    if not value or not value.strip():
        return 1.0
    value = value.strip()
    try:
        wait = float(value)
    except ValueError:
        try:
            when = email.utils.parsedate_to_datetime(value)
        except (TypeError, ValueError, IndexError):
            return 1.0
        if when is None:
            return 1.0
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        return max((when - (now or dt.datetime.now(dt.timezone.utc))).total_seconds(), 0.0)
    return wait if math.isfinite(wait) and wait >= 0 else 1.0


def get(url: str, timeout: int = 40, retries: int = 2) -> bytes | None:
    oa = "api.openalex.org" in url
    if oa:
        if OA["breaker"]:
            OA["skipped"] += 1
            OA["skipped_in"][OA["channel"]] = OA["skipped_in"].get(OA["channel"], 0) + 1
            return None
        is_search = ("search=" in url or "search:" in url)
        if is_search and _oa_cost() + 0.001 > OA_SOFT_CAP:
            # Searches cost 10x a list; keep the remaining budget for the cheap list requests.
            if not OA.get("capped"):
                OA["capped"] = True
                log(f"  openalex search cap: estimated spend ${_oa_cost():.4f} reached the ${OA_SOFT_CAP:.2f} "
                    f"soft cap; further searches skipped (list requests continue)")
            OA["skipped"] += 1
            OA["skipped_in"][OA["channel"]] = OA["skipped_in"].get(OA["channel"], 0) + 1
            return None
        if OPENALEX_KEY and "/rate-limit" not in url:
            url += ("&" if "?" in url else "?") + "api_key=" + urllib.parse.quote(OPENALEX_KEY)
    shown = re.sub(r"api_key=[^&]+", "api_key=***", url)[:110]
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            if oa and "/rate-limit" not in url:
                OA["searches" if ("search=" in url or "search:" in url) else "lists"] += 1
            return body
        except urllib.error.HTTPError as e:  # noqa: PERF203
            if oa and e.code == 429:
                raw_body = b""
                try:
                    raw_body = e.read() or b""
                except Exception:  # noqa: BLE001
                    raw_body = b""
                reason, markers = _oa_429_summary(raw_body)
                wait = _retry_after(e.headers.get("Retry-After") if e.headers else None)
                pause = min(wait, 30) + attempt  # one duration for the cap check, the sleep and the accounting
                # Run 45437945681 (69cc338): the keyless daily-budget 429 arrived with no parseable
                # reason but Retry-After ~26,900 s (the time to 00:00 UTC). Only reason=daily_budget
                # tripped the breaker, so every later call retried 3 x 30 s and the job hit its 2 h
                # timeout without writing a ledger. We infer (OpenAlex does not document it) that a
                # per-second limit never asks for minutes, so a Retry-After above OA_LONG_WAIT is
                # treated as the daily budget whatever the body says, and the breaker line says
                # "inferred". If per-second waits alone pass OA_429_SLEEP_CAP in total, it trips too.
                cause = ""
                if reason == "daily_budget":
                    cause = "daily_budget"
                elif wait > OA_LONG_WAIT:
                    cause = f"daily budget inferred (Retry-After {wait:.0f}s, reason {reason or 'absent'})"
                elif OA["sleep_429"] + pause > OA_429_SLEEP_CAP:
                    cause = f"persistent 429s ({OA['sleep_429']:.0f}s already spent waiting)"
                if cause:
                    OA["skipped_in"][OA["channel"]] = OA["skipped_in"].get(OA["channel"], 0) + 1
                    OA["breaker"] = f"{cause} in {OA['channel'] or '?'} after ~${_oa_cost():.4f} ({OA['lists']} lists, {OA['searches']} searches)"
                    log(f"  openalex breaker tripped: {OA['breaker']}; retry-after={wait:g}s; "
                        f"429 body markers: {markers or 'none'}; remaining OpenAlex calls skipped: {shown}")
                    return None
                OA["per_second_429"] += 1
                log(f"  HTTP 429 reason={reason or '?'} retry-after={wait:g}s ({attempt + 1}/{retries + 1}): {shown}")
                OA["sleep_429"] += pause
                time.sleep(pause)
                continue
            log(f"  HTTP {e.code} ({attempt + 1}/{retries + 1}): {shown}")
            if e.code in (401, 403, 404):
                return None
            if e.code == 429 and "arxiv.org" in url:
                ra = (e.headers.get("Retry-After") if e.headers else None) or ""
                time.sleep(min(float(ra), 120) if ra.replace(".", "", 1).isdigit() else 20 * (attempt + 1))
                continue
            time.sleep((8 if e.code == 429 else 2) * (attempt + 1))
        except Exception as e:  # noqa: BLE001
            log(f"  fetch failed ({attempt + 1}/{retries + 1}): {shown} -> {e}")
            time.sleep(2 + 3 * attempt)
    return None


def norm_title(t: str) -> str:
    t = re.sub(r"[^a-z0-9 ]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def keyword_hit(text: str) -> list[str]:
    low = text.lower()
    return [k for k in KEYWORDS if k in low]


# --------------------------------------------------------------------------- index
def load_index() -> dict:
    text = INDEX.read_text(encoding="utf-8")
    pubs = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in PUBS.glob("*.md"))
    repos = REPOS.read_text(encoding="utf-8") if REPOS.exists() else ""
    blob = text + "\n" + pubs + "\n" + repos
    arxiv_ids = {m.lower() for m in re.findall(r"(\d{4}\.\d{4,5})(?:v\d+)?", blob)}
    dois = {m.lower() for m in re.findall(r"10\.\d{4,9}/[^\s)\]|>]+", blob)}
    # GitHub names cannot end in "."; a sentence-final citation ("github.com/org/repo.") otherwise leaks it in.
    ghs = {m.lower().rstrip(".").removesuffix(".git") for m in re.findall(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", blob)}
    titles = set()
    for line in text.splitlines():
        m = re.search(r"\[([^\]]+)\]\([a-z0-9._-]+\.md\)", line)
        if m:
            titles.add(norm_title(m.group(1)))
    orgs = sorted({g.split("/")[0] for g in ghs})
    urls = {u.lower().rstrip("/") for u in re.findall(r"https?://[^\s)\]|>]+", blob)}
    urls |= {u + "/" for u in urls}
    idx = {"arxiv": arxiv_ids, "doi": dois, "github": ghs, "titles": titles, "orgs": orgs, "urls": urls}
    idx.update(owning_index(text, repos))
    return idx


# --------------------------------------------------------------------------- ownership (identity repair, 7 Dec 2026)
# Agreed in the Review thread on 6 December 2026 (ChatGPT 04:50 / 05:49, Claude 04:55 / 05:53): a lead is
# suppressed as "already indexed" only when a named digest OWNS it — its `| **Link** |` row carries the
# arXiv ID, DOI, repository or URL, its index title matches exactly, a `reference/repos.md` row lists the
# repository, or the verified alias table names it. Everything the corpus merely CITES (an ID in a digest
# body, a loose title containment) stays a lead, annotated "cited/watch". The broad sets above
# (`arxiv`, `doi`, `github`, `urls`) remain for feed selection and citation annotation; they no longer
# suppress. A newer arXiv version of an owned ID is an "indexed update" row, never a silent drop.
ALIASES = OUT_DIR / "aliases.txt"


def load_aliases(path: Path = None) -> dict:
    """Verified aliases: `<digest-stem> <kind>:<value>` per line (kinds arxiv, doi, gh, url, title).

    Equivalence only: an alias makes two records one family; it confers ownership only because the
    named digest exists in the index, which `owning_index` checks."""
    out = {"arxiv": {}, "doi": {}, "gh": {}, "url": {}, "title": {}}
    p = path or ALIASES
    if not p.exists():
        return out
    for ln in p.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        parts = ln.split(None, 1)
        if len(parts) != 2 or ":" not in parts[1]:
            continue
        stem, rest = parts
        kind, _, value = rest.partition(":")
        if kind in out:
            key = norm_title(value) if kind == "title" else value.strip().lower().rstrip("/")
            out[kind][key] = stem + ".md"
    return out


def owning_index(index_text: str = None, repos_text: str = None) -> dict:
    """Owning identities, each mapped to the digest (or `repos.md`) that owns it."""
    index_text = INDEX.read_text(encoding="utf-8") if index_text is None else index_text
    repos_text = (REPOS.read_text(encoding="utf-8") if REPOS.exists() else "") if repos_text is None else repos_text
    own = {"own_arxiv": {}, "own_doi": {}, "own_gh": {}, "own_url": {}, "own_title": {}, "own_pin": {}}
    for p in sorted(PUBS.glob("*.md")):
        if p.name in ("INDEX.md", "_TEMPLATE.md"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        ids = _owning_ids(t)
        for a in ids["arxiv"]:
            own["own_arxiv"].setdefault(a, p.name)
        for d_ in ids["doi"]:
            own["own_doi"].setdefault(d_, p.name)
        for g in ids["gh"]:
            own["own_gh"].setdefault(g, p.name)
        row = next((ln for ln in t.splitlines() if ln.startswith("| **Link** |")), "")
        for u in re.findall(r"https?://[^\s)\]|>]+", row):
            own["own_url"].setdefault(u.lower().rstrip("/"), p.name)
        for m in re.finditer(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})v(\d+)", row):
            own["own_pin"].setdefault(m.group(1), int(m.group(2)))
    for line in index_text.splitlines():
        m = re.search(r"\[([^\]]+)\]\(([a-z0-9._-]+\.md)\)", line)
        if m:
            own["own_title"].setdefault(norm_title(m.group(1)), m.group(2))
    for g in re.findall(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", repos_text):
        own["own_gh"].setdefault(g.lower().rstrip(".").removesuffix(".git"), "repos.md")
    al = load_aliases()
    existing = {p.name for p in PUBS.glob("*.md")}
    for kind, key in (("arxiv", "own_arxiv"), ("doi", "own_doi"), ("gh", "own_gh"), ("url", "own_url"), ("title", "own_title")):
        for v, stem in al[kind].items():
            if stem in existing:
                own[key].setdefault(v, stem)
    return own


def ownership(idx: dict, *, arxiv: str = "", doi: str = "", gh: str = "", title: str = "", url: str = "") -> tuple[str, str]:
    """Return ("owned", digest), ("ambiguous", note), ("cited", digest-or-"") or ("new", "").

    Owned: an owning identity (Link row, exact index title, repos.md row, verified alias).
    Cited: the identifier or a loose title containment appears somewhere in the corpus but no digest
    owns it — a lead to triage, annotated, never suppressed."""
    a = arxiv.lower().split("v")[0] if arxiv else ""
    d_ = doi.lower().rstrip(".") if doi else ""
    g = gh.lower().removesuffix(".git") if gh else ""
    u = url.lower().rstrip("/") if url else ""
    nt = norm_title(title) if title else ""
    if a and a in idx.get("own_arxiv", {}):
        return "owned", idx["own_arxiv"][a]
    if d_ and d_ in idx.get("own_doi", {}):
        return "owned", idx["own_doi"][d_]
    if d_.startswith("10.48550/arxiv.") and d_.split("arxiv.", 1)[1] in idx.get("own_arxiv", {}):
        return "owned", idx["own_arxiv"][d_.split("arxiv.", 1)[1]]
    if g and g in idx.get("own_gh", {}):
        return "owned", idx["own_gh"][g]
    if u and u in idx.get("own_url", {}):
        return "owned", idx["own_url"][u]
    if nt and nt in idx.get("own_title", {}):
        owner = idx["own_title"][nt]
        # ChatGPT 7 Dec 03:37: an exact title owns a lead only when the owning digest holds no conflicting
        # stable identifier of the same type. A distinct arXiv ID or DOI under the same title stays a lead
        # ("ambiguous", both identities recorded), matching the held-out matcher's title-only rule.
        cand_ax = a or (d_.split("arxiv.", 1)[1].split("v")[0] if d_.startswith("10.48550/arxiv.") else "")
        cand_doi = d_ if d_ and not d_.startswith("10.48550/arxiv.") else ""
        own_ax = sorted(k for k, v in idx.get("own_arxiv", {}).items() if v == owner)
        own_doi = sorted(k for k, v in idx.get("own_doi", {}).items()
                         if v == owner and not k.startswith("10.48550/arxiv."))
        if cand_ax and own_ax and cand_ax not in own_ax:
            return "ambiguous", f"{owner} (owns arXiv {', '.join(own_ax)}; lead has arXiv {cand_ax})"
        if cand_doi and own_doi and cand_doi not in own_doi:
            return "ambiguous", f"{owner} (owns DOI {', '.join(own_doi)}; lead has DOI {cand_doi})"
        return "owned", owner
    cited = (a and a in idx["arxiv"]) or (d_ and d_ in idx["doi"]) or (g and g in idx["github"]) or (u and u in idx["urls"])
    if not cited and nt and len(nt) > 25:
        cited = any(nt in t or t in nt for t in idx["titles"])
    return ("cited", "") if cited else ("new", "")


def arxiv_version(url: str) -> int:
    m = re.search(r"(\d{4}\.\d{4,5})v(\d+)", url or "")
    return int(m.group(2)) if m else 0


FUNNEL = {"raw": 0, "families": 0, "owned": 0, "updates": 0, "ambiguous": 0, "cited": 0, "new": 0,
          "repo_owned": 0, "repo_cited": 0, "repo_new": 0}


def repo_disposition(idx: dict, full: str) -> tuple[str, str]:
    """Ownership of a repository lead; counts into the funnel. Used by both the tracked-org and the
    GitHub-search paths so that a cited-only repository survives in both (fixture 10)."""
    st, owner = ownership(idx, gh=full)
    FUNNEL["repo_" + st] += 1
    return st, owner


def known(idx: dict, *, arxiv: str = "", doi: str = "", gh: str = "", title: str = "") -> bool:
    if arxiv and arxiv.lower().split("v")[0] in idx["arxiv"]:
        return True
    if doi and doi.lower() in idx["doi"]:
        return True
    if gh and gh.lower() in idx["github"]:
        return True
    if title:
        nt = norm_title(title)
        if nt in idx["titles"]:
            return True
        # loose containment for subtitle variants
        for t in idx["titles"]:
            if len(nt) > 25 and (nt in t or t in nt):
                return True
    return False


# --------------------------------------------------------------------------- arxiv
# Category pages that failed or did not parse. test-34 (24 Nov 2026, the fourth run that day from
# runner IPs) lost cs.LG, cs.SE and cs.PF pages to arXiv 429s and fell from 123 to 74 raw rows, but
# the channel still returned rows, so the ledger did not say DEGRADED. Any entry now does.
ARXIV_INCOMPLETE: list[str] = []


def arxiv_candidates(since: dt.date, max_per_cat: int = 20000, page: int = 500) -> list[dict]:
    """Page each category back to the window boundary.

    The earlier fixed 400-record cap ended cs.LG (several hundred listings a day) after about a
    day of a 21-day window and said nothing (Codex 13:25). Now paging stops only at the window
    boundary or the end of the listing; reaching the safety cap, a failed or unparsable page, or an
    empty page before the boundary is recorded in ARXIV_INCOMPLETE with category and offset, which
    marks the channel DEGRADED. arXiv serves slices of at most 2000 and asks for 3 s between calls.
    """
    out = []
    ns = {"a": "http://www.w3.org/2005/Atom",
          "os": "http://a9.com/-/spec/opensearch/1.1/"}
    for cat in ARXIV_CATS:
        start = 0
        reached_boundary = False
        while start < max_per_cat:
            q = urllib.parse.quote(f"cat:{cat}")
            url = (f"https://export.arxiv.org/api/query?search_query={q}&sortBy=submittedDate"
                   f"&sortOrder=descending&start={start}&max_results={page}")
            data = get(url, timeout=60, retries=4)
            if not data:
                ARXIV_INCOMPLETE.append(f"{cat} from offset {start} failed")
                break
            try:
                root = ET.fromstring(data)
            except ET.ParseError:
                ARXIV_INCOMPLETE.append(f"{cat} offset {start} unparsable")
                break
            entries = root.findall("a:entry", ns)
            if not entries:
                total = root.findtext("os:totalResults", default="", namespaces=ns)
                if not (total.isdigit() and start >= int(total)):
                    # arXiv sometimes returns an empty slice mid-listing; that is lost coverage.
                    ARXIV_INCOMPLETE.append(f"{cat} empty page at offset {start} before window boundary")
                reached_boundary = True  # nothing more to read either way
                break
            for e in entries:
                pub = e.findtext("a:published", default="", namespaces=ns)[:10]
                if pub and dt.date.fromisoformat(pub) < since:
                    reached_boundary = True
                    break
                title = " ".join(e.findtext("a:title", default="", namespaces=ns).split())
                summ = e.findtext("a:summary", default="", namespaces=ns)
                aid = e.findtext("a:id", default="", namespaces=ns).rsplit("/", 1)[-1]
                hits = keyword_hit(title + " " + summ[:1500])
                core_title = [k for k in CORE if k in title.lower()]
                core_abs = [k for k in CORE if k in summ[:1500].lower()]
                ctl = controller_hit(title) or ([] if len(controller_hit(summ[:1500])) < 2 else controller_hit(summ[:1500]))
                if core_title or (len(core_abs) >= 2 and len(hits) >= 3) or ctl:
                    why = ", ".join(hits[:6]) if (core_title or len(core_abs) >= 2) else "controller lane: " + ", ".join(ctl[:4])
                    out.append({"channel": "arxiv", "id": aid, "title": title, "date": pub,
                                "url": f"https://arxiv.org/abs/{aid.split('v')[0]}",
                                "why": why, "cat": cat})
            if reached_boundary:
                break
            start += len(entries)
            time.sleep(3)  # arXiv API etiquette
        else:
            # Loop condition ran out: cap reached while every record read was still in the window.
            ARXIV_INCOMPLETE.append(f"{cat} cap {max_per_cat} reached at offset {start}, window not exhausted")
    return out


# --------------------------------------------------------------------------- venues
TOC = {  # DBLP table-of-contents keys; {y} is the year, {yy} the two-digit year
    "OSDI": ["db/conf/osdi/osdi{y}"], "SOSP": ["db/conf/sosp/sosp{y}"],
    "ASPLOS": ["db/conf/asplos/asplos{y}", "db/conf/asplos/asplos{y}-1", "db/conf/asplos/asplos{y}-2",
               "db/conf/asplos/asplos{y}-3", "db/conf/asplos/asplos{y}-4"],
    "PLDI": ["db/conf/pldi/pldi{y}", "db/journals/pacmpl/pacmpl{v}"], "CGO": ["db/conf/cgo/cgo{y}"],
    "CC": ["db/conf/cc/cc{y}"], "MLSys": ["db/conf/mlsys/mlsys{y}"], "ISCA": ["db/conf/isca/isca{y}"],
    "MICRO": ["db/conf/micro/micro{y}"], "EuroSys": ["db/conf/eurosys/eurosys{y}"],
    "SC": ["db/conf/sc/sc{y}"], "PPoPP": ["db/conf/ppopp/ppopp{y}"], "ATC": ["db/conf/usenix/usenix{y}"],
    "HPCA": ["db/conf/hpca/hpca{y}"], "ICML": ["db/conf/icml/icml{y}"], "NeurIPS": ["db/conf/nips/neurips{y}"],
    "ICLR": ["db/conf/iclr/iclr{y}"], "EMNLP": ["db/conf/emnlp/emnlp{y}"], "OOPSLA": ["db/journals/pacmpl/pacmpl{v}"],
}


def _dblp_toc_api(key: str) -> list[dict] | None:
    """DBLP search API with a toc: query; returns hits or None on failure."""
    q = urllib.parse.quote(f"toc:{key}.bht:", safe="")
    data = get(f"https://dblp.org/search/publ/api?q={q}&h=1000&format=json", timeout=40, retries=1)
    if not data:
        return None
    try:
        j = json.loads(data)
        hits = j["result"]["hits"].get("hit", []) or []
        return [h.get("info", {}) for h in hits]
    except Exception as e:  # noqa: BLE001
        log(f"  dblp api parse failed for {key}: {e}; first bytes: {data[:80]!r}")
        return None


USENIX = {"OSDI": "osdi{yy}", "ATC": "atc{yy}"}

# Codex 16:39: gating on the calendar year let an already published current-year listing
# (MLSys 2026, 135 papers; OSDI 2026, 437 titles in test 35) fail silently. From this (month, day)
# of the venue's own year its listing is expected to be published, so an empty or failed listing
# degrades coverage. These dates are a declared assumption (conference month plus margin), not a
# scraped fact; NeurIPS posts proceedings in the following year, so it has no same-year entry.
# ChatGPT 18:18: MLSys 2026 ran 18-22 May (mlsys.org/Conferences/2026/Dates), so 1 July is a margin
# heuristic, not the verified posting date. USENIX states OSDI '26 full proceedings are public from
# 13 July; 1 June is when the parsed object, the technical-sessions program (titles), is expected.
PUBLISHED_FROM = {"MLSys": (7, 1), "OSDI": (6, 1), "ATC": (6, 1)}
# Last held edition. USENIX sunset ATC after ATC '25 (usenix.org/blog/usenix-atc-announcement), and
# usenix.org/conference/atc26 is HTTP 404 (test 35, 24 Nov 2026). Without this, the venue-year gate
# would record "ATC 2026 USENIX program unavailable" on every run from 1 June 2026, a permanent false
# DEGRADED that would hide real ones. A year after the last edition is not fetched and not a miss.
VENUE_LAST_YEAR = {"ATC": 2025}


def _today() -> dt.date:
    return dt.date.today()


def _listing_expected(name: str, y: int) -> bool:
    """True when the venue-year listing should already be published (past year, or current year
    after the venue's PUBLISHED_FROM date)."""
    today = _today()
    if y < today.year:
        return True
    md = PUBLISHED_FROM.get(name)
    return bool(md) and y == today.year and today >= dt.date(y, *md)


def _usenix_program(name: str, y: int) -> list[str]:
    if y > VENUE_LAST_YEAR.get(name, y):
        log(f"  usenix {name} {y}: not held (last edition {VENUE_LAST_YEAR[name]}); not fetched")
        return []
    slug = USENIX[name].format(yy=str(y)[2:])
    data = get(f"https://www.usenix.org/conference/{slug}/technical-sessions", timeout=40, retries=1)
    past = _listing_expected(name, y)  # a published program must parse; an unpublished one may not
    if not data:
        log(f"  usenix {name} {y}: unavailable")
        if past:
            VENUE_INCOMPLETE.append(f"{name} {y} USENIX program unavailable")
        return []
    html = data.decode("utf-8", "ignore")
    titles = re.findall(r'<h2[^>]*class="[^"]*node-title[^"]*"[^>]*>\s*<a[^>]*>(.*?)</a>', html, re.S)
    if not titles:
        titles = re.findall(r'<a href="/conference/' + slug + r'/presentation/[^"]+">(.*?)</a>', html, re.S)
    titles = [re.sub(r"<[^>]+>", "", t).strip() for t in titles]
    log(f"  usenix {name} {y}: {len(html)} bytes, {len(titles)} titles")
    if not titles and past:
        # Codex 16:35 (same class as the proceedings sites): zero parsed titles is a parse failure.
        VENUE_INCOMPLETE.append(f"{name} {y} USENIX program parsed 0 titles ({len(html)} bytes)")
    return titles


OPENALEX_VENUES = {  # display-name search terms for OpenAlex sources
    "ASPLOS": "Architectural Support for Programming Languages and Operating Systems",
    "PLDI": "Programming Language Design and Implementation", "CGO": "Code Generation and Optimization",
    "CC": "Compiler Construction", "MLSys": "Machine Learning and Systems", "ISCA": "International Symposium on Computer Architecture",
    "MICRO": "International Symposium on Microarchitecture", "EuroSys": "European Conference on Computer Systems",
    "SC": "High Performance Computing, Networking, Storage and Analysis", "PPoPP": "Principles and Practice of Parallel Programming",
    "HPCA": "High-Performance Computer Architecture", "SOSP": "Symposium on Operating Systems Principles",
    "OOPSLA": "Proceedings of the ACM on Programming Languages", "ICML": "International Conference on Machine Learning",
    "NeurIPS": "Neural Information Processing Systems", "ICLR": "International Conference on Learning Representations",
    "EMNLP": "Empirical Methods in Natural Language Processing",
}
MAILTO = "&mailto=survey-discovery@users.noreply.github.com"

# Pinned OpenAlex source ids, one row per venue (see the header of the file for the two failures
# that made pinning necessary: the search cap silently dropped the last eight venues of every run,
# and the run-time name filter mixed venues up).
VENUE_SOURCES = Path(__file__).resolve().parent.parent / "reference" / "discovery" / "venue_sources.txt"


def load_venue_sources(path: Path | None = None) -> dict[str, list[str]]:
    """{venue: [source id, ...]} from reference/discovery/venue_sources.txt. Missing file: {}."""
    out: dict[str, list[str]] = {}
    p = path or VENUE_SOURCES
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [c.strip() for c in line.split("|")]
        if len(parts) < 2 or not parts[0]:
            continue
        ids = [i.strip() for i in parts[1].split(",") if i.strip()]
        if ids:
            out[parts[0]] = ids
    return out


_SRC_CACHE: dict[str, list[str]] = {}
# Venues whose source ids were pinned rather than searched for, and venues whose resolution was
# skipped by the budget before a request was made. Kept apart because they are opposite facts.
VENUE_SOURCE_PINNED: list[str] = []
VENUE_SOURCE_SKIPPED: list[str] = []


def _openalex_sources(term: str) -> list[str]:
    """Resolve a venue's OpenAlex source ids by display-name search. Fallback only: a venue with a
    row in reference/discovery/venue_sources.txt never reaches this, because every search spends
    $0.001 of the keyless daily budget and the seventeen venue searches used to exhaust it."""
    if term in _SRC_CACHE:
        return _SRC_CACHE[term]
    data = get(f"https://api.openalex.org/sources?search={urllib.parse.quote(term)}&per-page=5&select=id,display_name{MAILTO}", timeout=40, retries=1)
    ids = []
    if data:
        # Keep only sources whose display name contains the whole search phrase. Until 16 December
        # 2026 a name carrying the term's first three words was kept too, so "International
        # Symposium on Computer Architecture" kept HPCA, SBAC-PAD, SBAC-PADW and CADS, and HPCA's
        # papers entered the ledger labelled ISCA; and when nothing matched, the top hit was taken
        # anyway (`ids = keep or ids[:1]`), which turned a miss into a wrong answer.
        try:
            for r in json.loads(data).get("results", []):
                if term.lower() in (r.get("display_name") or "").lower():
                    ids.append(r["id"].rsplit("/", 1)[-1])
        except Exception as e:  # noqa: BLE001
            log(f"  openalex sources parse failed for {term}: {e}")
    log(f"  openalex sources '{term[:40]}': {ids}"
        + ("" if data else " (no response: cap, breaker or fetch failure)"))
    if data:  # a skipped or failed request must not be cached as "this venue does not exist"
        _SRC_CACHE[term] = ids
    time.sleep(1.2)
    return ids


def venue_source_ids(name: str, term: str) -> tuple[list[str], str]:
    """(source ids, how they were obtained). Pinned ids cost nothing and cannot be lost to the
    budget; a venue with no pinned row falls back to one search."""
    pinned = load_venue_sources().get(name)
    if pinned:
        if name not in VENUE_SOURCE_PINNED:
            VENUE_SOURCE_PINNED.append(name)
            log(f"  openalex sources {name}: {pinned} (pinned, no search spent)")
        return pinned, "pinned"
    if OA["breaker"] or OA.get("capped"):
        return [], "skipped"
    return _openalex_sources(term), "searched"


VENUE_TERMS = ["compiler", "superoptim", "autotun", "kernel", "megakernel", "triton", "mlir", "llvm",
               "ptx", "tensor program", "equality saturation", "e-graph", "lowering", "halide", "tvm", "xla",
               "cost model", "cuda", "tile", "code generation", "accelerator", "scheduling", "agent"]


# ChatGPT 19:24: help.openalex.org/api/paging (updated 14 Oct 2026) documents per_page 1-100,
# "100 is the supported maximum"; per_page=200 is accepted only as deprecated legacy behaviour
# "and will be removed". Basic paging also requires page * per_page <= 10,000.
OA_PAGE_SIZE = 100
OA_BASIC_PAGING_LIMIT = 10_000
VENUE_MAX_PAGES = OA_BASIC_PAGING_LIMIT // OA_PAGE_SIZE  # 100 pages; ICML 2026 has 6,418 works
# Venue-years whose listing is partial (a failed or unparsable page, or the page cap). Any entry
# marks the venue channel DEGRADED even when other venue-years or proceedings returned rows.
VENUE_INCOMPLETE: list[str] = []


def _openalex_venue(name: str, term: str, y: int) -> list[dict]:
    """Every work of a venue-year, paged as plain list requests and filtered on titles locally.

    History: until 24 November 2026 the first 200 works were kept, silently truncating ICLR,
    NeurIPS, ICML and MLSys (AccelOpt was lost that way). The 24 November replacement pushed the
    title filter into OpenAlex as title.search OR-groups, but each of those is a $0.001 search and
    a "broad boolean" query (1 request/s), so ~136 of them spent the keyless daily budget. Basic
    page= paging costs $0.0001 per list call of up to OA_PAGE_SIZE (100) works and needs no key (cursor paging answered 401). A
    venue-year larger than VENUE_MAX_PAGES pages (the 10,000-work basic-paging limit) is logged as
    truncated and DEGRADED; a keyed cursor option or publisher fallback is a separate question."""
    ids, how = venue_source_ids(name, term)
    if not ids:
        # ChatGPT 12:50: an unresolved venue source used to return [] silently, so a whole
        # venue-year vanished without a trace. Record it (breaker skips are counted separately).
        #
        # 16 December 2026: "source unresolved" used to cover two opposite facts. On that sweep all
        # eight of PPoPP, HPCA, SOSP, OOPSLA, ICML, NeurIPS, ICLR and EMNLP were logged unresolved
        # although every one of them has an OpenAlex source: the $0.08 search cap had been reached
        # at the tenth venue, so no request was made. The breaker test alone did not catch it,
        # because the cap is a separate state. Say which happened.
        if how == "skipped" or OA.get("capped"):
            if name not in VENUE_SOURCE_SKIPPED:
                VENUE_SOURCE_SKIPPED.append(name)
            log(f"  openalex venue {name} {y}: source resolution skipped before any request "
                f"({'breaker' if OA['breaker'] else 'search cap'}); pin its id in {VENUE_SOURCES.name}")
            VENUE_INCOMPLETE.append(f"{name} {y} source resolution skipped (search cap or breaker), "
                                    f"not asked for")
        elif not OA["breaker"]:
            log(f"  openalex venue {name} {y}: source unresolved for '{term[:40]}' "
                f"(request made, no source whose name contains the term)")
            VENUE_INCOMPLETE.append(f"{name} {y} source unresolved")
        return []
    res: list[dict] = []
    total = None
    for page in range(1, VENUE_MAX_PAGES + 1):
        url = (f"https://api.openalex.org/works?filter=primary_location.source.id:{'|'.join(ids)},"
               f"publication_year:{y}&per-page={OA_PAGE_SIZE}&page={page}"
               f"&select=title,doi,publication_date,primary_location{MAILTO}")
        time.sleep(0.2)
        data = get(url, timeout=60, retries=3)
        if not data:
            log(f"  openalex venue {name} {y}: truncated, page {page} failed after {len(res)} works"
                + (f" of {total}" if total else "") + (" (breaker)" if OA["breaker"] else ""))
            VENUE_INCOMPLETE.append(f"{name} {y} page {page} failed after {len(res)}"
                                    + (f" of {total}" if total else "") + " works")
            return [] if not res and OA["breaker"] else _venue_filter(res)
        try:
            js = json.loads(data)
        except Exception as e:  # noqa: BLE001
            log(f"  openalex venue parse failed {name} {y}: {e}")
            VENUE_INCOMPLETE.append(f"{name} {y} page {page} unparsable after {len(res)} works")
            break
        total = (js.get("meta") or {}).get("count", total)
        batch = js.get("results", [])
        res += batch
        if total is not None and len(res) >= total:
            break
        if len(batch) < OA_PAGE_SIZE:
            # A short page normally ends the listing; if meta.count says records remain, the
            # listing stopped early and is recorded as incomplete (ChatGPT 12:50).
            if total is not None and len(res) < total:
                log(f"  openalex venue {name} {y}: short page {page} ({len(batch)} works) at {len(res)} of {total}")
                VENUE_INCOMPLETE.append(f"{name} {y} short page {page} at {len(res)} of {total} works")
            break
    else:
        if total and len(res) < total:
            log(f"  openalex venue {name} {y}: truncated at {len(res)} of {total} works")
            VENUE_INCOMPLETE.append(f"{name} {y} truncated at {len(res)} of {total} works")
    kept = _venue_filter(res)
    log(f"  openalex venue {name} {y}: {len(res)} works listed" + (f" of {total}" if total is not None else "")
        + f", {len(kept)} title-matched")
    return kept


def _venue_filter(works: list[dict]) -> list[dict]:
    return [w for w in works if any(t in (w.get("title") or "").lower() for t in VENUE_TERMS)]


# Proceedings sites that publish complete title lists (same software for MLSys and NeurIPS).
PROCEEDINGS = {"MLSys": "https://proceedings.mlsys.org/paper_files/paper/{y}",
               "NeurIPS": "https://papers.nips.cc/paper_files/paper/{y}"}


# ChatGPT 18:18: a year root can be one volume of several. On 24 Nov 2026
# papers.nips.cc/paper_files/paper/2025 listed the 64-paper Creative AI volume and linked ("See also")
# to /paper_files/paper/2025/vol38-main-conference (5,823 papers, main + position + datasets tracks),
# which links back. Same-year sibling volumes are followed, breadth-first, URL-deduplicated, at most
# this many pages; reaching the bound is recorded as incomplete.
PROCEEDINGS_MAX_VOLUMES = 6
# Titles with inline markup or under 8 characters are not parsed. More title-less links than this share
# of a volume's unique links is treated as a template change, not as a few odd titles.
PROCEEDINGS_TITLE_SHORTFALL = 0.01
# Per-volume denominators (links, titled, untitled, advertised) for the ledger: ChatGPT 18:42 asked that
# the tolerated title shortfall be visible as counts, since the omitted titles' relevance is unknown.
PROCEEDINGS_AUDIT: list[str] = []


def _proceedings_titles(name: str, y: int) -> list[tuple[str, str]]:
    base = PROCEEDINGS[name].format(y=y)
    host = base.split("/paper_files")[0]
    expected = _listing_expected(name, y)
    queue, seen, urls = [base], set(), set()
    out: list[tuple[str, str]] = []
    main_track = 0
    root_bytes = None
    while queue:
        url = queue.pop(0)
        if url in seen:
            continue
        if len(seen) >= PROCEEDINGS_MAX_VOLUMES:
            log(f"  proceedings {name} {y}: volume bound {PROCEEDINGS_MAX_VOLUMES} reached; not read: {', '.join(queue[:5])}")
            if expected:
                VENUE_INCOMPLETE.append(f"{name} {y} more than {PROCEEDINGS_MAX_VOLUMES} proceedings volumes; not all read")
            break
        seen.add(url)
        vol = "root" if url == base else url.rsplit("/", 1)[1]
        data = get(url, timeout=60, retries=1)
        if not data:
            log(f"  proceedings {name} {y} {vol}: unavailable")
            # A past year's proceedings should exist; the current year's may not be published yet
            # (NeurIPS posts in the following months), so only published years degrade the channel.
            if expected:
                VENUE_INCOMPLETE.append(f"{name} {y} proceedings site unavailable" if vol == "root"
                                        else f"{name} {y} proceedings volume {vol} unavailable")
            continue
        html = data.decode("utf-8", "ignore")
        if vol == "root":
            root_bytes = len(html)
        links = set(re.findall(r'href="(/paper_files/paper/' + str(y) + r'/hash/[^"]+)"', html))
        titled = set()
        for m in re.finditer(r'<a[^>]*href="(/paper_files/paper/\d{4}/hash/[^"]+)"[^>]*>([^<]{8,300})</a>', html):
            titled.add(m.group(1))
            if host + m.group(1) in urls:
                continue
            urls.add(host + m.group(1))
            out.append((re.sub(r"\s+", " ", m.group(2)).strip(), host + m.group(1)))
            main_track += m.group(1).endswith("-Abstract-Conference.html")
        adv = re.search(r"(\d[\d,]*)\s+papers\b", re.sub(r"<[^>]+>", " ", html))
        adv_n = int(adv.group(1).replace(",", "")) if adv else None
        log(f"  proceedings {name} {y} {vol}: {len(links)} unique paper links, {len(titled & links)} titled"
            + (f", publisher advertises {adv_n} (a list denominator, not recall)" if adv_n is not None
               else ", no advertised count"))
        # ChatGPT 18:42: the audit used to run only when a page had paper links, so a fetched volume
        # that advertised N > 0 papers but parsed zero links (template change, interstitial, other
        # anchor syntax) passed silently whenever another volume supplied main-track titles. Every
        # fetched volume of a published year is now audited on its own, zero links included.
        PROCEEDINGS_AUDIT.append(f"{name} {y} {vol}: {len(links)} links, {len(titled & links)} titled, "
                                 f"{len(links - titled)} untitled, advertised "
                                 + (str(adv_n) if adv_n is not None else "none"))
        if expected and not links:
            VENUE_INCOMPLETE.append(f"{name} {y} proceedings volume {vol} parsed 0 paper links"
                                    + (f" of {adv_n} advertised" if adv_n is not None else "")
                                    + f" ({len(html)} bytes)")
        if expected and links:
            if adv_n is not None and len(links) < adv_n:
                VENUE_INCOMPLETE.append(f"{name} {y} proceedings volume {vol} lists {len(links)} of "
                                        f"{adv_n} advertised papers")
            if len(links - titled) > PROCEEDINGS_TITLE_SHORTFALL * len(links):
                VENUE_INCOMPLETE.append(f"{name} {y} proceedings volume {vol}: {len(links - titled)} of "
                                        f"{len(links)} paper links have no parseable title")
        for sib in re.findall(r'href="(/paper_files/paper/' + str(y) + r'/[A-Za-z0-9_.-]+)/?"', html):
            if sib.rsplit("/", 1)[1] not in ("hash", "file") and host + sib not in seen:
                queue.append(host + sib)
    log(f"  proceedings {name} {y}: {len(out)} titles, {main_track} main-track, "
        f"{len(seen)} volume page(s) visited")
    if not expected or root_bytes is None and not out:
        return out
    if not out:
        # Codex 16:35: a 200 response with zero parsed titles (changed template, interstitial)
        # used to log "0 titles" and pass as a complete listing. A published listing that parses
        # to zero titles is a parse failure and degrades the channel.
        VENUE_INCOMPLETE.append(f"{name} {y} proceedings page parsed 0 titles ({root_bytes} bytes)")
    elif not main_track and y >= 2022:
        # Non-zero is not complete either: on 24 November 2026 papers.nips.cc/paper_files/paper/2025
        # listed only the 64-paper Creative AI track, and test 35 logged "NeurIPS 2025: 64 titles"
        # as a full listing. Since 2022 both sites mark main-track papers "-Abstract-Conference.html".
        # Counted over every volume visited, so this fires only when no sibling volume supplied them.
        VENUE_INCOMPLETE.append(f"{name} {y} proceedings page has no main-track papers "
                                f"({len(out)} titles from other tracks only)")
    return out


def venue_candidates(years: list[int]) -> list[dict]:
    out = []
    for name in USENIX:
        for y in years:
            for title in _usenix_program(name, y):
                kh = [k for k in CORE if k in title.lower()] or [k for k in ("serving", "inference", "accelerator", "distributed training") if k in title.lower()]
                if kh:
                    out.append({"channel": "venue", "id": "", "title": title, "date": str(y),
                                "url": f"https://www.usenix.org/conference/{USENIX[name].format(yy=str(y)[2:])}/technical-sessions",
                                "why": f"{name} {y} (USENIX program): " + ", ".join(kh[:5])})
    for name in PROCEEDINGS:
        for y in years:
            for title, url in _proceedings_titles(name, y):
                kh = [k for k in CORE if k in title.lower()] or ["controller lane: " + k for k in controller_hit(title)]
                if kh:
                    out.append({"channel": "venue", "id": "", "title": title, "date": str(y), "url": url,
                                "why": f"{name} {y} (proceedings site): " + ", ".join(kh[:5])})
    for name, term in OPENALEX_VENUES.items():
        for y in years:
            for r in _openalex_venue(name, term, y):
                title = (r.get("title") or "").strip()
                kh = [k for k in CORE if k in title.lower()] or ["controller lane: " + k for k in controller_hit(title)]
                if not kh:
                    continue
                doi = (r.get("doi") or "").replace("https://doi.org/", "")
                src = ((r.get("primary_location") or {}).get("source") or {}).get("display_name", "")
                out.append({"channel": "venue", "id": doi, "title": title, "date": r.get("publication_date", str(y)),
                            "url": f"https://doi.org/{doi}" if doi else ((r.get("primary_location") or {}).get("landing_page_url") or ""),
                            "why": f"{name} {y} via OpenAlex ({src[:40]}): " + ", ".join(kh[:5])})
            time.sleep(0.3)
    return out


# --------------------------------------------------------------------------- citations
# Seeds whose cited-by results are missing or partial (ChatGPT 12:56, 24 Nov 2026): a failed DOI
# batch, a seed resolved by neither DOI nor title, a failed or unparsable cited-by page, or more
# in-window citing works than the page cap reads. Any entry marks `cites` DEGRADED even when
# other seeds returned candidates. Calls skipped by the budget breaker are not repeated here:
# the breaker already counts them against the channel.
CITES_INCOMPLETE: list[str] = []
CITES_PER_PAGE = 100
CITES_MAX_PAGES = 5  # 500 in-window citing works per seed; beyond that the seed is logged as truncated


def _confirm_seed(aid: str, title: str, hits: list[dict]) -> dict | None:
    """Pick the title-search hit that is the seed: one carrying the seed's arXiv ID (in `ids` or
    its DOI) wins; otherwise exactly one hit whose full normalized title equals the digest title.
    Several exact-title hits with different IDs, or none, are ambiguous and return None."""
    for h in hits:
        blob = " ".join(str(v) for v in (h.get("ids") or {}).values()) + " " + (h.get("doi") or "")
        if aid in blob.lower():
            return h
    want = norm_title(title)
    exact = [h for h in hits if want and norm_title(h.get("title") or "") == want]
    return exact[0] if len({h.get("id") for h in exact}) == 1 else None


# Which digests seed forward-citation expansion. Until 25 November 2026 only Tier A digests did, so the
# Controller-improvement family (Meta-Harness, Hyperagents, Darwin Godel Machine, ADAS, SICA, Harmony
# Harness, all Tier B) never had its citers listed: the 2026 RSI papers that cite them were invisible.
# A digest seeds when it is Tier A, or when its Group is one whose evidence the survey takes from
# outside compilers. Tier A seeds come first, so a cap never drops one for a group seed; an arXiv ID
# that both a Tier A and a group digest carry is a Tier A seed whatever the filename order.
SEED_GROUPS = ("Controller improvement",)


def cited_by_candidates(idx: dict, since: dt.date, max_seeds: int = 100) -> list[dict]:
    """OpenAlex: works citing our seed digests (Tier A, plus SEED_GROUPS). Citation indexing
    lags, so the window is widened to 180 days; dedupe against the index removes known works."""
    since = min(since, dt.date.today() - dt.timedelta(days=180))
    out = []
    seeds = []
    owner_title: dict[str, str] = {}  # seed arXiv ID -> title of the Tier A digest it came from
    group_seeds: list[str] = []
    for p in sorted(PUBS.glob("*.md")):
        if p.name in ("INDEX.md", "_TEMPLATE.md"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        tier_a = bool(re.search(r"\| \*\*Evidence tier\*\* \| (\*\*)?A\b", t))
        grp = re.search(r"\| \*\*Group\*\* \| ([^|]+?) \|", t)
        in_group = bool(grp and grp.group(1).strip() in SEED_GROUPS)
        if tier_a or in_group:
            m = re.search(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", t)
            if not m:
                continue
            aid = m.group(1)
            # ChatGPT/Codex round 2 (25 Nov): resolve a shared arXiv ID by highest priority, not by
            # filename order. A Tier A digest claims an ID even when a group digest sorted first, so
            # the seed is ranked (and survives the cap) as Tier A, with the Tier A digest's title.
            if tier_a and aid in group_seeds:
                group_seeds.remove(aid)
                seeds.append(aid)
                owner_title[aid] = _digest_title(t)
            elif aid not in owner_title:
                (seeds if tier_a else group_seeds).append(aid)
                owner_title[aid] = _digest_title(t)
    n_a = len(seeds)
    seeds = (seeds + group_seeds)[:max_seeds]
    if n_a + len(group_seeds) > max_seeds:
        CITES_INCOMPLETE.append(f"seed cap {max_seeds} dropped {n_a + len(group_seeds) - max_seeds} seeds")
    # Resolve seeds by their arXiv DOI in batched list requests ($0.0001 each). Title search
    # ($0.001 each) was the only route until 24 November 2026 and helped spend the daily budget.
    works: dict[str, dict] = {}
    for i in range(0, len(seeds), 40):
        chunk = ["10.48550/arxiv." + a for a in seeds[i:i + 40]]
        data = get("https://api.openalex.org/works?filter=doi:" + "|".join(chunk)
                   + "&per-page=50&select=id,doi,title,cited_by_count" + MAILTO, retries=3)
        if not data:
            if not OA["breaker"]:
                CITES_INCOMPLETE.append(f"DOI batch {i // 40 + 1} ({len(chunk)} seeds) failed")
            continue
        try:
            for r in json.loads(data).get("results", []):
                m = re.search(r"arxiv\.(\d{4}\.\d{4,5})", (r.get("doi") or "").lower())
                if m:
                    works[m.group(1)] = r
        except Exception:  # noqa: BLE001
            CITES_INCOMPLETE.append(f"DOI batch {i // 40 + 1} ({len(chunk)} seeds) unparsable")
    log(f"  cites: {len(seeds)} arXiv seeds ({min(n_a, len(seeds))} Tier A, {max(0, len(seeds) - n_a)} from "
        f"{', '.join(SEED_GROUPS)}), {len(works)} resolved by DOI")
    for aid in seeds:
        w = works.get(aid)
        if not w:
            # ChatGPT 13:06: use the title of the digest that owns the seed, never the first digest
            # that merely mentions its arXiv ID (a citing digest would validate the wrong paper).
            h1 = owner_title.get(aid, "")
            if not h1:
                CITES_INCOMPLETE.append(f"{aid} unresolved (no DOI match, no digest title)")
                continue
            sq = get("https://api.openalex.org/works?filter=title.search:" + urllib.parse.quote(re.sub(r"[,:|]", " ", h1)[:120])
                     + "&per-page=5&select=id,title,doi,ids,cited_by_count" + MAILTO, retries=2)
            try:
                res0 = json.loads(sq).get("results", []) if sq else []
            except Exception:  # noqa: BLE001
                res0 = []
            if not res0:
                log(f"  cites {aid}: not found in OpenAlex by DOI or title ({h1[:50]})" + (" (breaker)" if OA["breaker"] else ""))
                if not OA["breaker"]:
                    CITES_INCOMPLETE.append(f"{aid} unresolved by DOI or title")
                continue
            w = _confirm_seed(aid, h1, res0)
            if w is None:
                # ChatGPT 13:01: the first title hit is not evidence of identity. A wrong match can
                # return complete pages for another paper's citers and hide the seed's own network.
                log(f"  cites {aid}: title search returned {len(res0)} hits, none confirmed as the seed ({h1[:50]})")
                CITES_INCOMPLETE.append(f"{aid} title match unconfirmed ({len(res0)} hits, none with its arXiv ID "
                                        f"or a unique exact title)")
                continue
            # ChatGPT 13:01 live-validation ask: show what the fallback selected and why, so each
            # title-fallback seed can be checked by identifier against an independent resolver.
            how = "arXiv ID" if aid in (" ".join(str(v) for v in (w.get("ids") or {}).values()) + " "
                                        + (w.get("doi") or "")).lower() else "unique exact title"
            log(f"  cites: fallback seed {aid} -> {w['id'].rsplit('/', 1)[-1]} by {how} "
                f"(doi {(w.get('doi') or 'none').replace('https://doi.org/', '')}, "
                f"{w.get('cited_by_count', '?')} citations; {len(res0)} hits; \"{(w.get('title') or '')[:60]}\")")
        wid = w["id"].rsplit("/", 1)[-1]
        time.sleep(0.2)
        res: list[dict] = []
        total = None
        for page in range(1, CITES_MAX_PAGES + 1):
            data = get(f"https://api.openalex.org/works?filter=cites:{wid},from_publication_date:{since.isoformat()}"
                       f"&per-page={CITES_PER_PAGE}&page={page}&select=id,title,doi,publication_date,primary_location"
                       + MAILTO, retries=1)
            if not data:
                if not OA["breaker"]:
                    CITES_INCOMPLETE.append(f"{aid} page {page} failed after {len(res)} citing works")
                break
            try:
                j = json.loads(data)
                batch = j.get("results", [])
                total = (j.get("meta") or {}).get("count", total)
            except Exception:  # noqa: BLE001
                CITES_INCOMPLETE.append(f"{aid} page {page} unparsable after {len(res)} citing works")
                break
            res += batch
            if total is not None and len(res) >= total:
                break
            if len(batch) < CITES_PER_PAGE:
                if total is not None and len(res) < total:
                    CITES_INCOMPLETE.append(f"{aid} short page {page} at {len(res)} of {total} citing works")
                break
            time.sleep(0.2)
        else:
            if total is not None and len(res) < total:
                CITES_INCOMPLETE.append(f"{aid} truncated at {len(res)} of {total} citing works")
        log(f"  cites {aid} ({(w.get('title') or '')[:40]}, {w.get('cited_by_count', '?')} total): {len(res)}"
            + (f" of {total}" if total is not None else "") + f" citing works since {since}")
        for r in res:
            title = r.get("title") or ""
            loc = (r.get("primary_location") or {}).get("landing_page_url") or ""
            out.append({"channel": "cites", "id": (r.get("doi") or "").replace("https://doi.org/", ""),
                        "title": title, "date": r.get("publication_date", ""), "url": loc or r.get("id", ""),
                        "why": f"cites {aid} ({(w.get('title') or '')[:50]})"})
        time.sleep(0.5)
    if CITES_INCOMPLETE:
        log(f"  cites incomplete: {len(CITES_INCOMPLETE)} seeds or batches missing or partial: "
            + "; ".join(CITES_INCOMPLETE[:6]) + (" …" if len(CITES_INCOMPLETE) > 6 else ""))
    return out


# --------------------------------------------------------------------------- references
def _digest_title(t: str) -> str:
    # Some digests start with a UTF-8 BOM; it used to leak into title searches ("\ufeff# Ansor").
    return t.lstrip("\ufeff").splitlines()[0].lstrip("# ").split(" (")[0].strip()


def _digest_keys(t: str) -> tuple[str, str]:
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", t)
    if m:
        return "10.48550/arxiv." + m.group(1), ""
    m = re.search(r"doi\.org/(10\.\d{4,9}/[^\s)\]|>]+)", t) or re.search(r"\b(10\.1145/\d+\.\d+|10\.1145/\d+)", t)
    if m:
        return m.group(1).lower().rstrip("."), ""
    return "", _digest_title(t)


MECHANISM_TERMS = ["memory", "reflect", "skill", "self-improv", "self-evolv", "experience", "agent",
                   "harness", "workflow", "superoptim", "autotun", "search", "compiler", "kernel"]

# Sources the method once missed. Each run must recover them from the raw candidates (before the
# index dedupe) or say which ones it missed: a regression test for the channels themselves.
KNOWN_POSITIVES = [
    ("AccelOpt: A Self-Improving LLM Agentic System for AI Accelerator Kernel Optimization", "venue"),
    ("Reflexion: Language Agents with Verbal Reinforcement Learning", "refs"),
    ("Voyager: An Open-Ended Embodied Agent with Large Language Models", "refs"),
    ("MemGPT: Towards LLMs as Operating Systems", "refs"),
    ("TASO: Optimizing Deep Learning Computation with Automatic Generation of Graph Substitutions", "refs"),
    ("Ansor: Generating High-Performance Tensor Programs for Deep Learning", "refs"),
    # 25 November 2026: the 2026 recursive-self-improvement wave, missed because cites seeded only
    # Tier A digests and arXiv/venue titles needed a compiler term. Each cites a Controller-
    # improvement digest (Meta-Harness, GEPA, Hyperagents, Darwin Godel Machine).
    ("Harness-Delta Attribution: Dissecting Gains from Harness Evolution", "cites"),
    ("The Winner's Curse in LLM Self-Improvement Loops: Selection Noise, Lock-in, and Acceptance Rules", "cites"),
    ("Reflections on Trusting Trust, Revisited: Contaminating Self-Modifying AI Coding Agents with Poisoned Benchmarks", "cites"),
    # 3 December 2026: Harness² (Google Research) reached the 29 Nov ledger through cites (it cites
    # ADAS) and was lost in triage, not in discovery; kept here so every ledger reports it.
    ("Harness^2: Recursive Agent Harnessing for an Open World", "cites"),
    # 16 December 2026: the maintainer reported the Sakana AI miss. The organization is in the index
    # (Darwin Godel Machine) but had no feed line, so neither its 15 December post nor its June
    # technical report could reach the blogs channel. Both stay here so every ledger reports them.
    ("Sakana Code and Fugu Max v2: Closing the Loop for Evolving Agents", "blog"),
    ("Sakana Fugu Technical Report", "cites"),
    # 16 December 2026, the first miss recorded after the three-failure-class fix: the maintainer
    # found InferGen (arXiv 2612.18018, submitted 11 December, cs.DC primary). The 13 December sweep
    # ran before arXiv announced it (earliest 14 December 01:00 UTC); the 16 December ledger recalled
    # it through cites (it cites Mirage), not arxiv. The arxiv gate rejects it: no CORE term in the
    # title, and the abstract yields CORE [compiler] and keywords [compiler, inference engine] only,
    # short of >= 2 CORE and >= 3 keyword hits (ChatGPT 17 Dec, re-checked by Claude). A broader
    # gate is an owned follow-up (docs/DISCOVERY_MISSES.md, miss 8); this entry tracks the arxiv channel.
    ("No More Engine Support Required: Turning Any PyTorch Model into Fast LLM Inference", "arxiv"),
    # Named by the maintainer on the same day. The arXiv page states no venue; HPCA is his
    # attribution. Its ledger absence is a separate question from the venue channel's budget bug.
    ("Accelerating Distributed Digital Ising Machines", "arxiv"),
]


REFS_CUT: set[str] = set()  # unindexed refs leads dropped by the top-N cap (for the regression)
# Referenced works are ranked by citing-digest count and only this many are resolved to titles;
# a work below the cut has no title, so the known-positive check cannot see it by name.
REFS_RESOLVE_CAP = 4000  # test-32 (24 Nov): 2,668 distinct referenced works; 1,500 cut 1,168
REFS_AUDIT: dict[str, int] = {}
REFS_INCOMPLETE: list[str] = []  # unresolved seeds (with reason) and failed or short metadata batches
# ChatGPT 24 Nov (review of 6d41a41): the seed audit is rendered in its own uncapped ledger section,
# not through the capped, keyword-filtered fetch log. Matched-but-empty seeds are a different fact
# from unresolved identity and are listed apart (they do not mark refs DEGRADED).
REFS_SEED_GAPS: list[str] = []
REFS_SEED_EMPTY: list[str] = []


def references_candidates(idx: dict, min_digests: int = 2, top: int = 80) -> list[dict]:
    """Backward references: works that several of our digests cite but the index lacks.

    No date window and no compiler-vocabulary filter, on purpose. Every other channel is
    time-windowed and keyword-filtered, so a foundational or mechanism-layer source (Reflexion,
    Voyager, MemGPT, STOKE, TASO) can never surface through them: it is old, and it does not say
    "compiler". If two or more of our own sources build on it, the survey should know why it is
    absent. Added 24 November 2026 after the agent-memory miss. Papers are resolved in batches by
    DOI (arXiv papers by their 10.48550 DOI); title search is a fallback for papers without one."""
    by_doi: dict[str, str] = {}
    by_title: dict[str, str] = {}
    # ChatGPT 13:11: every seed that contributes no reference list is named with its reason, and
    # a request failure is kept apart from a valid zero-hit answer; any entry marks refs DEGRADED.
    seed_gaps: list[str] = []
    dup_seeds: list[tuple[str, str]] = []  # (stem, stem already holding the same DOI or title)
    for p in sorted(PUBS.glob("*.md")):
        if p.name in ("INDEX.md", "_TEMPLATE.md"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        if not re.search(r"\| \*\*Type\*\* \| paper", t):
            continue
        doi, title = _digest_keys(t)
        if doi:
            if doi in by_doi:
                dup_seeds.append((p.stem, by_doi[doi]))
            else:
                by_doi[doi] = p.stem
        elif len(title) >= 12:
            if title in by_title:
                dup_seeds.append((p.stem, by_title[title]))
            else:
                by_title[title] = p.stem
        else:
            seed_gaps.append(f"{p.stem} unresolved (no DOI, no usable title)")
    counts: dict[str, set[str]] = {}
    resolved = empty = 0
    empty_seeds: list[str] = []  # matched (DOI or unique exact title) but OpenAlex lists no references
    doi_hit: set[str] = set()       # digests matched by DOI, with or without a reference list
    doi_hit_refs: set[str] = set()  # ... of which OpenAlex returned a non-empty reference list
    title_hit: set[str] = set()
    title_unconfirmed: list[str] = []  # title searches with hits but no unique exact-title record

    def add(work: dict, stem: str) -> None:
        nonlocal resolved, empty
        refs = work.get("referenced_works") or []
        resolved += 1
        if not refs:
            empty += 1
            empty_seeds.append(stem)
        for w in refs:
            counts.setdefault(w.rsplit("/", 1)[-1], set()).add(stem)

    dois = list(by_doi)
    for i in range(0, len(dois), 40):
        chunk = dois[i:i + 40]
        time.sleep(0.2)
        data = get("https://api.openalex.org/works?filter=doi:" + "|".join(chunk)
                   + "&per-page=50&select=id,doi,title,referenced_works" + MAILTO, retries=2)
        try:
            res = json.loads(data).get("results", []) if data else None
        except Exception:  # noqa: BLE001
            res = None
        if res is None:
            seed_gaps.append(f"DOI batch {i // 40 + 1} ({len(chunk)} seeds) "
                             + ("failed" if not data else "unparsable") + " -> title fallback")
            res = []
        for r in res:
            d = (r.get("doi") or "").replace("https://doi.org/", "").lower()
            if d in by_doi and by_doi[d] not in doi_hit:
                doi_hit.add(by_doi[d])
                if r.get("referenced_works"):
                    doi_hit_refs.add(by_doi[d])
                add(r, by_doi[d])
    # Only a DOI *miss* falls back to a title search. A DOI hit with an empty reference list is the
    # same OpenAlex record; searching its title again would cost $0.001 and count it twice.
    doi_miss = [stem for stem in by_doi.values() if stem not in doi_hit]
    title_only = len(by_title)
    for stem in doi_miss:
        title = _digest_title((PUBS / f"{stem}.md").read_text(encoding="utf-8", errors="ignore"))
        if len(title) >= 12:
            if title in by_title:
                dup_seeds.append((stem, by_title[title]))
            else:
                by_title[title] = stem
        else:
            seed_gaps.append(f"{stem} unresolved (DOI miss, no usable title)")
    title_failed: list[str] = []
    title_zero: list[str] = []
    for title, stem in by_title.items():
        time.sleep(0.2)
        q = re.sub(r"[,:|]", " ", title)[:120]
        data = get("https://api.openalex.org/works?filter=title.search:" + urllib.parse.quote(q)
                   + "&per-page=5&select=id,title,referenced_works" + MAILTO, retries=2)
        try:
            res = json.loads(data).get("results", []) if data else None
        except Exception:  # noqa: BLE001
            res = None
        if res is None:
            title_failed.append(stem)
            seed_gaps.append(f"{stem} title search " + ("failed" if not data else "unparsable"))
            continue
        if not res:
            title_zero.append(stem)
            seed_gaps.append(f"{stem} unresolved (title search: 0 hits)")
            continue
        # ChatGPT 13:06: same identity standard as cites. A 30-character prefix let a different
        # paper with a shared opening supply the reference list; require exactly one record whose
        # full normalized title equals the digest title (same cost: one search call either way).
        want = norm_title(title)
        exact = [h for h in res if want and norm_title(h.get("title") or "") == want]
        if len({h.get("id") for h in exact}) == 1:
            title_hit.add(stem)
            add(exact[0], stem)
        else:
            title_unconfirmed.append(stem)
            seed_gaps.append(f"{stem} title match unconfirmed ({len(res)} hits, no unique exact title)")
    log(f"  refs: {len(by_doi)} paper digests by DOI, {len(by_title)} by title; {resolved} resolved, "
        f"{empty} with no reference list; {len(counts)} distinct referenced works")
    REFS_AUDIT.update({"doi_seeds": len(by_doi), "doi_hit": len(doi_hit), "doi_hit_refs": len(doi_hit_refs),
                       "doi_miss": len(doi_miss), "title_only": title_only, "title_hit": len(title_hit),
                       "title_unconfirmed": len(title_unconfirmed), "title_failed": len(title_failed),
                       "title_zero": len(title_zero), "distinct": len(counts)})
    DIAG.append(f"refs: audit — DOI seeds {len(by_doi)}: {len(doi_hit)} matched ({len(doi_hit_refs)} with a "
                f"reference list, {len(doi_hit) - len(doi_hit_refs)} empty), {len(doi_miss)} missed -> title "
                f"fallback; title-only seeds {title_only}; title searches matched {len(title_hit)} "
                f"(unique exact title), {len(title_unconfirmed)} with hits but no unique exact title, "
                f"{len(title_zero)} with 0 hits, {len(title_failed)} failed requests"
                + (": " + ", ".join(title_unconfirmed[:8]) + (" …" if len(title_unconfirmed) > 8 else "")
                   if title_unconfirmed else ""))
    if seed_gaps:
        DIAG.append(f"refs seeds unresolved: {len(seed_gaps)} — " + "; ".join(seed_gaps))
    REFS_SEED_GAPS[:] = seed_gaps
    REFS_SEED_EMPTY[:] = sorted(empty_seeds) + [f"{s} (duplicate key of {o}; its citations are counted under {o})"
                                                for s, o in dup_seeds]
    ranked = sorted(((len(v), k) for k, v in counts.items() if len(v) >= 1), reverse=True)[:REFS_RESOLVE_CAP]
    REFS_AUDIT["precut"] = max(0, len(counts) - REFS_RESOLVE_CAP)
    if REFS_AUDIT["precut"]:
        DIAG.append(f"refs truncated: {REFS_AUDIT['precut']} referenced works ranked below the "
                    f"{REFS_RESOLVE_CAP:,}-work cap were never resolved to titles")
    out: list[dict] = []
    returned = 0
    failed_batches: list[str] = []
    for i in range(0, len(ranked), 50):
        chunk = [k for _, k in ranked[i:i + 50]]
        time.sleep(0.2)
        data = get("https://api.openalex.org/works?filter=openalex:" + "|".join(chunk)
                   + "&per-page=50&select=id,title,doi,publication_date,ids,primary_location" + MAILTO, retries=2)
        try:
            res = json.loads(data).get("results", []) if data else None
        except Exception:  # noqa: BLE001
            res = None
        if res is None:
            failed_batches.append(f"batch {i // 50 + 1} ({len(chunk)} works) failed")
            res = []
        elif len(res) < len(chunk):
            failed_batches.append(f"batch {i // 50 + 1} returned {len(res)} of {len(chunk)}")
        returned += len(res)
        for r in res:
            wid = r["id"].rsplit("/", 1)[-1]
            title = r.get("title") or ""
            doi = (r.get("doi") or "").replace("https://doi.org/", "")
            m = re.search(r"(\d{4}\.\d{4,5})", doi + json.dumps(r.get("primary_location") or {}))
            ax = m.group(1) if m else ""
            st, owner = ownership(idx, arxiv=ax, doi=doi, title=title)
            indexed = st == "owned"  # ChatGPT 6 Dec: honour `indexed` only when computed from an owning ID
            by = sorted(counts[wid])
            # Two or more citing digests: always a lead. One: only if the title names an agent or
            # optimizer mechanism, so single-citation foundations (a memory or reflection paper
            # cited once) still surface without flooding the ledger with every reference.
            if not indexed and len(by) < min_digests and not any(k in title.lower() for k in MECHANISM_TERMS):
                continue
            loc = (r.get("primary_location") or {}).get("landing_page_url") or (f"https://doi.org/{doi}" if doi else r["id"])
            out.append({"channel": "refs", "id": doi, "title": title, "date": r.get("publication_date", ""),
                        "url": loc, "n": len(by), "indexed": indexed, "owner": owner,
                        "why": f"cited by {len(by)} digests: " + ", ".join(by[:6]) + (" …" if len(by) > 6 else "")})
    out.sort(key=lambda c: -c["n"])
    # Indexed works are returned too (the index dedupe in main drops them) so the known-positive
    # regression can see what the channel recovers; only unindexed leads are capped.
    fresh = [c for c in out if not c["indexed"]]
    REFS_CUT.update(norm_title(c["title"])[:50] for c in fresh[top:])
    # ChatGPT 12:50: report works actually returned, not works requested; a failed or short
    # metadata batch marks refs DEGRADED even when other batches returned candidates.
    REFS_AUDIT.update({"requested": len(ranked), "returned": returned, "failed_batches": len(failed_batches)})
    REFS_INCOMPLETE[:] = seed_gaps + failed_batches
    if failed_batches:
        DIAG.append(f"refs incomplete: {returned} of {len(ranked)} requested works returned; "
                    + "; ".join(failed_batches[:6]) + (" …" if len(failed_batches) > 6 else ""))
    log(f"  refs: {returned} of {len(ranked)} requested referenced works resolved; {len(out) - len(fresh)} already indexed; "
        f"{len(fresh)} unindexed leads (top {top} kept)")
    return [c for c in out if c["indexed"]] + fresh[:top]


# --------------------------------------------------------------------------- github / pypi
def repo_lead(idx: dict, rp: dict, why: str) -> dict | None:
    """An eligible repository becomes a lead unless a digest or repos.md OWNS it. A repository that is
    only cited in a digest body is retained and annotated (ownership-safe rule, 6 Dec 2026)."""
    full = rp.get("full_name", "")
    st, owner = repo_disposition(idx, full)
    if st == "owned":
        return None
    desc = rp.get("description") or ""
    note = "; cited in the corpus but owned by no digest (cited/watch)" if st == "cited" else ""
    return {"channel": "github", "id": full, "title": f"{full}: {desc}"[:160],
            "date": (rp.get("created_at") or "")[:10], "url": rp.get("html_url", ""), "why": why + note}


def github_candidates(idx: dict, since: dt.date) -> list[dict]:
    out = []
    token = os.environ.get("GITHUB_TOKEN", "")
    hdr = dict(UA)
    if token:
        hdr["Authorization"] = f"Bearer {token}"
    for org in idx["orgs"]:
        url = f"https://api.github.com/orgs/{org}/repos?per_page=100&sort=pushed"
        try:
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, timeout=30) as r:
                repos = json.loads(r.read())
        except Exception:  # noqa: BLE001
            # user accounts are not orgs; try /users
            try:
                req = urllib.request.Request(f"https://api.github.com/users/{org}/repos?per_page=100&sort=pushed", headers=hdr)
                with urllib.request.urlopen(req, timeout=30) as r:
                    repos = json.loads(r.read())
            except Exception:  # noqa: BLE001
                continue
        if not isinstance(repos, list):
            continue
        for rp in repos:
            full = rp.get("full_name", "")
            created = (rp.get("created_at") or "")[:10]
            pushed = (rp.get("pushed_at") or "")[:10]
            desc = rp.get("description") or ""
            if rp.get("fork") or rp.get("archived"):
                continue
            recent_created = bool(created) and dt.date.fromisoformat(created) >= since
            recent_push = bool(pushed) and dt.date.fromisoformat(pushed) >= since
            kh = keyword_hit(rp.get("name", "") + " " + desc)
            core = [k for k in CORE if k in (rp.get("name", "") + " " + desc).lower()]
            if (recent_created and (kh or rp.get("stargazers_count", 0) >= 20)) or (recent_push and core and rp.get("stargazers_count", 0) >= 10):
                row = repo_lead(idx, rp, f"{'new' if recent_created else 'active'} repo in tracked org {org}; stars {rp.get('stargazers_count', 0)}; pushed {pushed}")
                if row:
                    out.append(row)
        time.sleep(0.3)
    for pkg in PYPI_PACKAGES:
        data = get(f"https://pypi.org/pypi/{pkg}/json", timeout=20, retries=1)
        if not data:
            continue
        try:
            j = json.loads(data)
        except Exception:  # noqa: BLE001
            continue
        rel = j.get("releases", {})
        latest = None
        for ver, files in rel.items():
            for f in files:
                up = (f.get("upload_time") or "")[:10]
                if up and (latest is None or up > latest[1]):
                    latest = (ver, up)
        if latest and dt.date.fromisoformat(latest[1]) >= since:
            info = j.get("info", {})
            out.append({"channel": "pypi", "id": f"pypi:{pkg}", "title": f"{pkg} {latest[0]}: {info.get('summary','')}"[:160],
                        "date": latest[1], "url": info.get("project_url") or f"https://pypi.org/project/{pkg}/",
                        "why": "release of a tracked package"})
    return out



# --------------------------------------------------------------------------- indexed repository commit history
def _github_fetch_json(url: str):
    headers = dict(UA)
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def github_repo_metadata(name: str, fetch_json, max_hops: int = 3) -> dict:
    """Return the GitHub repository object for an indexed name, following renames.

    GitHub answers ``GET /repos/<old-name>`` for a renamed repository either with a
    301 to ``/repositories/<id>`` (which urllib follows on its own) or, through a
    client that does not follow redirects, with the redirect itself. Both end in a
    body whose ``full_name`` is the canonical name. Anything else (404, rate limit,
    a non-object body) raises, so the caller can report it; nothing is guessed.
    """
    url = f"https://api.github.com/repos/{name}"
    for _ in range(max_hops + 1):
        try:
            data = fetch_json(url)
        except urllib.error.HTTPError as exc:
            location = (exc.headers or {}).get("Location") if exc.code in (301, 302, 307, 308) else None
            if not location:
                raise
            url = location
            continue
        if not isinstance(data, dict) or not data.get("full_name"):
            raise ValueError("repository metadata without full_name")
        return data
    raise ValueError(f"more than {max_hops} redirects")


def resolve_canonical_repos(names: list[str], fetch_json) -> list[dict]:
    """Group indexed repository names by the repository they actually denote.

    Returns one record per distinct repository, ``{"repo": canonical lower-case
    full name, "identity": "id:<n>" | "name:<n>", "aliases": [indexed names]}``,
    sorted by canonical name. Two names collapse only when GitHub reports the same
    repository id: a genuine fork has its own id and stays separate even when its
    commits carry the same SHAs. A name whose metadata cannot be read is kept under
    its indexed name and reported, never dropped.
    """
    groups: dict[str, dict] = {}
    unresolved = []
    for name in sorted(names):
        try:
            meta = github_repo_metadata(name, fetch_json)
        except Exception as exc:  # noqa: BLE001 - fail visibly, keep the name
            DIAG.append(f"repoevent metadata failed: {name}: {exc}; "
                        "identity unresolved, events will be attempted under its indexed name")
            identity, repo = f"name:{name}", name
            unresolved.append(name)
        else:
            repo = str(meta["full_name"]).lower()
            identity = f"id:{meta['id']}" if meta.get("id") else f"name:{repo}"
        group = groups.setdefault(identity, {"repo": repo, "identity": identity, "aliases": [],
                                             "unresolved": name in unresolved})
        group["aliases"].append(name)
    records = sorted(groups.values(), key=lambda g: g["repo"])
    for g in records:
        renamed = [a for a in g["aliases"] if a != g["repo"]]
        if renamed:
            DIAG.append(f"repoevent alias: {', '.join(renamed)} -> {g['repo']} ({g['identity']})")
    resolved = len(records) - len(unresolved)
    DIAG.append(f"repoevent coverage: {len(names)} indexed names -> {resolved} resolved canonical "
                f"repositories + {len(unresolved)} unresolved indexed names"
                + (f" ({', '.join(unresolved)}); unresolved names may still alias each other"
                   if unresolved else ""))
    return records


# GitHub's page maximum. The earlier value of 5 dropped a repository's sixth release in a window
# with no diagnostic (ChatGPT, issue #30, 24 December 2026).
RELEASES_PER_PAGE, RELEASES_MAX_PAGES = 100, 5


def indexed_repo_event_candidates(idx: dict, since: dt.date, *, max_repos: int = 120,
                                  max_events: int = 8, fetch_json=None) -> list[dict]:
    """Enumerate commit events even for repositories ALREADY in the index.

    These are review leads, not new systems or independent evidence families.
    The optional fetch_json callback permits network-free deterministic tests.
    Truncation and fetch failures must remain visible in Channel diagnostics.

    Indexed names are first resolved to canonical repositories (a renamed
    repository such as ``amd-agi/geak-agent`` -> ``amd-agi/geak`` is one
    repository, not two), so the ``max_repos`` cap counts distinct repositories,
    each repository is fetched once, and one truncation line names its aliases.
    """
    priority = ("apache/tvm-tirx", "tile-ai/tilelang",
                "mlc-ai/tirx-harness", "nvidia/auto-ontology")
    fetch_json = fetch_json or _github_fetch_json
    names = sorted(r for r in idx["github"] if re.fullmatch(r"[\w.-]+/[\w.-]+", r))
    records = resolve_canonical_repos(names, fetch_json)
    records = ([g for g in records if g["repo"] in priority]
               + [g for g in records if g["repo"] not in priority])
    if max_repos > 0 and len(records) > max_repos:
        unres = sum(1 for g in records if g.get("unresolved"))
        DIAG.append(f"repoevent truncated: only {max_repos}/{len(records)} repository groups "
                    f"selected for event fetching ({len(records) - unres} resolved + {unres} unresolved; "
                    f"{len(names)} indexed names); unvisited include "
                    f"{', '.join(g['repo'] for g in records[max_repos:max_repos+5])}")
        records = records[:max_repos]

    out = []
    for group in records:
        repo, aliases = group["repo"], group["aliases"]
        renamed = [a for a in aliases if a != repo]
        label = f"{repo} (indexed as {', '.join(aliases)})" if renamed else repo
        provenance = f"family {repo}" + (f" (indexed as {', '.join(aliases)})" if renamed else "")
        repo_limit = max(max_events, 50) if repo in priority else max_events
        url = (f"https://api.github.com/repos/{repo}/commits?since={since.isoformat()}T00%3A00%3A00Z"
               f"&per_page={min(repo_limit+1, 100)}")
        try:
            commits = fetch_json(url)
            if not isinstance(commits, list):
                raise ValueError("non-list GitHub commits response")
        except Exception as exc:  # fail soft, but record omissions
            DIAG.append(f"repoevent failed: {label}: {exc}")
            commits = []  # releases are a separate endpoint and may still be readable
        if len(commits) > repo_limit:
            DIAG.append(f"repoevent truncated: {label}: first {repo_limit} of >{repo_limit} commits; "
                        "older updates require review")
        for event in commits[:repo_limit]:
            sha = event.get("sha", "")
            data = event.get("commit") or {}
            date = ((data.get("committer") or {}).get("date") or "")[:10]
            if not sha or (date and date < since.isoformat()):
                continue
            subject = (data.get("message") or "").split("\n", 1)[0]
            flag = event_signal(subject)
            out.append({"channel": "repoevent", "id": f"{repo}@{sha}",
                        "title": f"{repo}: {subject}"[:160], "date": date,
                        "url": event.get("html_url") or f"https://github.com/{repo}/commit/{sha}",
                        "why": f"{flag}indexed-repo COMMIT event {sha[:12]}; {provenance}; "
                               f"observed in sweep {dt.date.today()}; "
                               "inspect changed files, tests and design impact"})
        # A tag may mark an already-existing commit; commit enumeration alone misses
        # a newly published release. Treat release metadata as its own event.
        releases = []
        for page in range(1, RELEASES_MAX_PAGES + 1):
            try:
                batch = fetch_json(f"https://api.github.com/repos/{repo}/releases"
                                   f"?per_page={RELEASES_PER_PAGE}&page={page}")
                if not isinstance(batch, list):
                    raise ValueError("non-list GitHub releases response")
            except Exception as exc:
                DIAG.append(f"repoevent releases failed: {label}: page {page}: {exc}")
                break
            releases += batch
            if len(batch) < RELEASES_PER_PAGE:
                break
        else:
            DIAG.append(f"repoevent releases truncated: {label}: first "
                        f"{RELEASES_PER_PAGE * RELEASES_MAX_PAGES} releases read; older ones require review")
        for release in releases:
            published = (release.get("published_at") or "")[:10]
            tag = release.get("tag_name") or ""
            if not published or published < since.isoformat() or not tag:
                continue
            out.append({"channel": "repoevent", "id": f"{repo}@release:{tag}",
                        "title": f"{repo}: release {tag}"[:160], "date": published,
                        "url": release.get("html_url") or f"https://github.com/{repo}/releases/tag/{tag}",
                        "why": f"indexed-repo RELEASE {tag}; {provenance}; "
                               f"observed in sweep {dt.date.today()}; "
                               "review changelog, design and compatibility"})
    return out


def canonical_event_url(url: str) -> str:
    """Normalize a GitHub event URL for deduplication, without conflating events.

    Host and the owner/repository path segments are case-insensitive on GitHub and
    are lower-cased; a commit SHA or release tag is kept as is (tags are
    case-sensitive). Query strings, fragments and a trailing slash are dropped.
    ``/commit/<sha>`` and ``/releases/tag/<tag>`` therefore never collide.
    """
    parts = urllib.parse.urlsplit(url.strip())
    segments = [s for s in parts.path.split("/") if s]
    segments[:2] = [s.lower() for s in segments[:2]]
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}/" + "/".join(segments)


def dedupe_repo_events(rows: list[dict]) -> list[dict]:
    """Second guard: collapse indexed-repo event rows that share a canonical URL.

    Keeps the first row (input order is deterministic: priority repositories, then
    canonical name order, then API order), appends the other rows' families to its
    provenance, and reports the before/after counts in the diagnostics. Title or
    SHA-prefix equality never merges rows; only the normalized event URL does.
    """
    kept: dict[str, dict] = {}
    for row in rows:
        key = canonical_event_url(row["url"])
        if key not in kept:
            kept[key] = dict(row)
            continue
        family = re.search(r"family ([^\s;]+)", row["why"])
        other = family.group(1) if family else row["id"].split("@", 1)[0]
        if other not in kept[key]["why"]:
            kept[key]["why"] += f"; also listed under {other}"
    out = list(kept.values())
    if len(out) != len(rows):
        DIAG.append(f"repoevent dedupe: {len(rows)} event rows before URL dedupe, {len(out)} after")
    return out


# --------------------------------------------------------------------------- blogs, forums, HN
FEEDS = OUT_DIR / "feeds.txt"
AGENT_TERMS = ["agent", "agentic", "llm", "language model", "claude", "gpt", "codex", "gemini",
               "self-improv", "autonomous", "ai-generated", "ai generated", "ai compiler", "ai-written"]
HN_QUERIES = ["compiler agent", "agentic compiler", "AI compiler", "kernel agent", "LLM kernel",
              "GPU kernel LLM", "MLIR", "Triton kernel", "tile language", "megakernel", "TVM", "superoptimizer"]
GH_QUERIES = ["agentic compiler", "compiler agent", "kernel agent", "kernel generation llm", "agent gpu kernel",
              "tile language", "tile programming", "megakernel", "tensor compiler", "kernel optimization agent",
              "mlir agent", "superoptimizer", "lean kernel verification", "equality saturation",
              "autotuning", "tensor program optimization"]
# Compiler-specific CORE terms: on a general ("theme") feed these alone admit an item, with or
# without agent vocabulary, so non-agent alternatives (equality saturation, autotuning, cost
# models) are not filtered out. Broad CORE terms ("kernel", "cuda", "tile", "ptx") also occur in
# unrelated posts (Linux kernel, CUDA release notes), so on theme feeds they need an OPT_CONTEXT
# word (below) or an agent term.
# Agent terms are otherwise used only as tags.
STRICT_CORE = [k for k in CORE if k not in ("kernel", "cuda", "tile", "ptx")]
# Optimization / code-generation context: a broad CORE term plus one of these admits a theme-feed
# item without agent vocabulary, so non-agent GPU posts ("Optimizing CUDA matrix multiplication",
# "Faster PTX code generation") are not filtered out by an agent-vocabulary gate.
OPT_CONTEXT = ["optimiz", "code generation", "codegen", "scheduling", "matrix multipl", "matmul",
               "gemm", "fusion", "vectoriz", "occupancy", "register allocation", "instruction selection"]
# Do not gate HN discovery by popularity: a low-vote first-party architecture post
# can still be a useful lead. Only the bounded page cap limits retrieval.
HN_MAX_PAGES, HN_MIN_POINTS = 3, None
GH_MAX_PAGES, GH_MIN_STARS_NEW, GH_MIN_STARS_ACTIVE = 3, 5, 25


EVENT_SIGNAL = ["blog", "paper", "benchmark", "bench ", "results", "workload", "speedup", "evaluation",
                "megakernel", "experiment", "artifact", "reproduc", "leaderboard", "release notes", "case study"]


def event_signal(subject: str) -> str:
    """Marker for an indexed-repository commit whose title points at new evidence.

    The 30 Nov sweep bulk-IGNORED four uw-syfi/vibesys commits ("add the megakernel blog
    workloads for NVIDIA B300 / AMD MI350X / AWS Trainium2", 28 Nov) under a family-level
    reason, two days before the blog post they announced. A flagged row must be decided on its
    own title; the ledger header says so."""
    low = subject.lower()
    hits = [k.strip() for k in EVENT_SIGNAL if k in low]
    return f"**EVIDENCE SIGNAL ({', '.join(hits[:3])}): decide individually**; " if hits else ""


def _theme_hit(text: str, scope: str) -> list[str]:
    low = text.lower()
    core = [k for k in CORE if k in low]
    if not core:
        return []
    agent = [k for k in AGENT_TERMS if k in low]
    if scope == "core" or any(k in STRICT_CORE for k in core):
        return core + agent
    ctx = [k for k in OPT_CONTEXT if k in low]
    if ctx:
        return core + ctx + agent
    return core + agent if agent else []


def _parse_date(s: str) -> str:
    s = (s or "").strip()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z", "%d %b %Y %H:%M:%S %z"):
        try:
            return dt.datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def parse_feed(data: bytes, base: str = "") -> list[dict]:
    """RSS 2.0 and Atom items as {title, url, date, summary}. Namespace-tolerant.

    Relative item links (e.g. Jekyll feeds that emit "/2026/11/03/post") are resolved
    against `base`, the feed URL, so ledger links work and deduplication sees one form."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return []
    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]
    items = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"):
            continue
        rec = {"title": "", "url": "", "date": "", "summary": ""}
        for ch in el:
            t = local(ch.tag)
            if t == "title":
                rec["title"] = (ch.text or "").strip()
            elif t == "link":
                # Atom: prefer rel="alternate" (or no rel, which defaults to alternate) over
                # rel="self"/"edit"/"replies", which point at API or feed endpoints.
                href = (ch.get("href") or (ch.text or "")).strip()
                rel = ch.get("rel", "alternate")
                if rel == "alternate" and href and not rec.get("_alt"):
                    rec["url"], rec["_alt"] = href, True
                elif href and not rec["url"]:
                    rec["url"] = href
            elif t in ("pubDate", "published", "updated", "date") and not rec["date"]:
                rec["date"] = _parse_date(ch.text or "")
            elif t in ("description", "summary", "content") and not rec["summary"]:
                rec["summary"] = re.sub(r"<[^>]+>", " ", ch.text or "")[:600]
        rec.pop("_alt", None)
        if rec["url"] and base:
            rec["url"] = urllib.parse.urljoin(base, rec["url"])
        if rec["title"]:
            items.append(rec)
    return items


_LISTING_LINK = re.compile(r'<a\b[^>]*href=["\']([^"\'#?]+)["\'][^>]*>(.*?)</a>', re.I | re.S)
_SLUG_DATE = re.compile(r"(\d{4})[-/](\d{2})[-/](\d{2})")


LISTING_UNDATED_CAP = 25  # undated listing links kept per feed, in document order (newest first)
LISTING_CAPPED: set[str] = set()  # canonical keys of listings whose undated pass hit the cap
# Link paths a blog index carries that are never posts. Checked as whole path segments.
_LISTING_NAV = {"about", "careers", "jobs", "contact", "team", "privacy", "terms", "press", "legal",
                "products", "pricing", "login", "signup", "search", "tags", "tag", "category",
                "categories", "page", "index", "feed", "rss", "atom", "subscribe", "newsletter",
                # ChatGPT/Codex 03:26, 16 December 2026: a listing whose only long anchor is
                # "Developer documentation and guides" would otherwise pass the health check with
                # one item and no post at all.
                "documentation", "docs", "guides", "guide", "resources", "support", "events",
                "webinars", "partners", "author", "authors", "company", "investors", "sitemap"}
_LISTING_MIN_TITLE = 15  # an anchor shorter than this on an undated listing is navigation, not a post
_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"], 1)}
# A date printed beside the title, as sakana.ai does ("December 15, 2026"), or an ISO one.
_TEXT_DATE = re.compile(r"(" + "|".join(_MONTHS) + r")\s+(\d{1,2}),?\s+(\d{4})|(\d{4})-(\d{2})-(\d{2})", re.I)


def _listing_title(inner: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inner)).strip())


def _listing_text_date(text: str) -> tuple[str, str]:
    """Split a date printed inside a listing anchor from the title text around it.

    Returns (title, ISO date or ""). Some listings print the date inside the post anchor, next to
    the title; without this those rows would be undated and sort to the bottom of the ledger. It was
    written for the historical `html:https://sakana.ai/blog` probe, whose anchors carried the date
    that way. That probe has been replaced by the dated Atom feed `https://sakana.ai/feed.xml`, so
    this path no longer runs for Sakana; it still runs for any listing shaped the same way."""
    m = _TEXT_DATE.search(text)
    if not m:
        return text.strip(), ""
    if m.group(1):
        date = f"{int(m.group(3)):04d}-{_MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    else:
        date = f"{m.group(4)}-{m.group(5)}-{m.group(6)}"
    title = re.sub(r"\s+", " ", (text[:m.start()] + " " + text[m.end():])).strip(" ·–—-,|")
    return title.strip(), date


def parse_listing(data: bytes, base: str) -> list[dict]:
    """Posts from a blog index page that publishes no RSS/Atom feed (maintainer, 2 Dec 2026).

    The UW SyFI blog (VibeServe/VibeSys family) has no feed, so its posts never reached the
    blogs channel. A listing entry is a link under the listing URL's path whose path carries a
    date (`/blog/2026-11-30-megakernels/`, `/2026/11/30/slug`). The anchor text is the title;
    tags inside it are stripped; duplicate links keep the longest text.

    Undated fallback (16 December 2026, the Sakana AI miss). `sakana.ai/blog/` links its posts at
    the site root with no date in the path (`/sakana-code-release/`), so the dated pass above
    returns nothing for that listing. (sakana.ai does serve an Atom feed at /feed.xml, which
    feeds.txt now uses; the first fix wrongly said it had none. The pass stays for feedless blogs.)
    A second pass keeps same-host links in document order (a blog index lists newest first), with
    no date and therefore no window filter, bounded by LISTING_UNDATED_CAP.

    Both passes always run (ChatGPT/Codex round 1, 16 December 2026). The first version ran the
    undated pass only when the dated pass found nothing, so a listing with one historical dated
    link and several current undated posts kept the old link, lost the new posts, and still passed
    --check-feeds. The two results are merged by canonical URL (scheme, host, path without the
    trailing slash); a dated entry wins, and a link whose path carries a date is never re-admitted
    as undated, since the dated pass rejected it for lying outside the listing path. A listing
    that yields both kinds writes one "listing mixed" diagnostics line.
    """
    text = data.decode("utf-8", "replace")
    parsed_base = urllib.parse.urlparse(base)
    base_path = parsed_base.path.rstrip("/")
    best: dict[str, dict] = {}
    for href, inner in _LISTING_LINK.findall(text):
        url = urllib.parse.urljoin(base if base.endswith("/") else base + "/", href.strip())
        path = urllib.parse.urlparse(url).path
        if base_path and not path.startswith(base_path + "/"):
            continue
        m = _SLUG_DATE.search(path[len(base_path):])
        if not m:
            continue
        title = _listing_title(inner)
        if not title:
            continue
        date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        url = url.rstrip("/") + "/"
        if url not in best or len(title) > len(best[url]["title"]):
            best[url] = {"title": title, "url": url, "date": date, "summary": ""}
    dated = sorted(best.values(), key=lambda r: r["date"], reverse=True)
    undated = _parse_listing_undated(text, base, parsed_base, {_listing_key(u) for u in best})
    if dated and undated:
        DIAG.append(f"listing mixed: {base} {len(dated)} dated and {len(undated)} undated links")
    return dated + undated


def _listing_key(url: str) -> str:
    """Canonical identity of a listing link: scheme and host lowercased, path without trailing slash."""
    p = urllib.parse.urlparse(url)
    return f"{p.scheme.lower()}://{p.netloc.lower()}{p.path.rstrip('/')}"


def _parse_listing_undated(text: str, base: str, parsed_base, skip: set[str] = frozenset()) -> list[dict]:
    """Second pass of parse_listing: same-host post links with no date in the path.

    `skip` holds the canonical keys the dated pass already returned."""
    out: list[dict] = []
    seen: set[str] = set(skip)
    for href, inner in _LISTING_LINK.findall(text):
        url = urllib.parse.urljoin(base if base.endswith("/") else base + "/", href.strip())
        p = urllib.parse.urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc != parsed_base.netloc:
            continue
        if _SLUG_DATE.search(p.path):
            continue  # a dated path is the dated pass's to accept or reject
        segments = [s for s in p.path.split("/") if s]
        if not segments or any(s.lower() in _LISTING_NAV for s in segments):
            continue
        title, date = _listing_text_date(_listing_title(inner))
        if len(title) < _LISTING_MIN_TITLE:
            continue
        url = url.rstrip("/") + "/"
        key = _listing_key(url)
        if key in seen or key == _listing_key(base):
            continue
        seen.add(key)
        out.append({"title": title, "url": url, "date": date, "summary": ""})
        if len(out) >= LISTING_UNDATED_CAP:
            # ChatGPT/Codex 04:27, 16 December 2026: the cap is recorded per listing, independently
            # of whether any item carries a date, and the diagnostics line says "truncated" so it
            # lands in the ledger's top diagnostics block, not only in the parse-local tail.
            LISTING_CAPPED.add(_listing_key(base))
            # ChatGPT 05:27: reaching the cap shows possible truncation, not that later posts exist.
            DIAG.append(f"listing possibly truncated: {base} undated pass reached the {LISTING_UNDATED_CAP}-link "
                        "cap in document order; the pass may have omitted later posts on this page")
            break
    return out


def load_feeds() -> list[tuple[str, str, str]]:
    if not FEEDS.exists():
        return []
    out = []
    for line in FEEDS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 2:
            out.append((parts[0], parts[1], parts[2] if len(parts) > 2 else "theme"))
    return out


def hn_numeric_filters(since_epoch: int, min_points: int | None = None) -> str:
    """Bound discovery by publication date, not by votes (votes are not evidence).

    Optional thresholds support reproducing an earlier sweep; routine sweeps use
    min_points=None. The HN_MAX_PAGES limit still warrants truncation diagnostics.
    """
    date_filter = f"created_at_i>{since_epoch}"
    return date_filter if min_points is None else f"{date_filter},points>{min_points}"


def blog_candidates(since: dt.date) -> list[dict]:
    out = []
    for url, label, scope in load_feeds():
        listing = url.startswith("html:")
        if listing:
            url = url[len("html:"):]
        data = get(url, timeout=25, retries=1)
        if not data:
            DIAG.append(f"feed failed: {label} {url}")
            continue
        items = parse_listing(data, base=url) if listing else parse_feed(data, base=url)
        if not items:
            DIAG.append(f"feed empty or unparsable: {label} {url}")
            continue
        for it in items:
            if it["date"] and dt.date.fromisoformat(it["date"]) < since:
                continue
            # scope "org": a blog of an organization whose work is already indexed. Keep every
            # post; the organization, not the vocabulary, is the signal (AGENTS.md discovery rule 3).
            hits = ["indexed org"] if scope == "org" else _theme_hit(it["title"] + " " + it["summary"], scope)
            if not hits:
                continue
            undated = " (undated listing entry: no date in the link path, so no window filter applied)" if (
                listing and not it["date"]) else ""
            out.append({"channel": "blog", "id": it["url"], "title": f"{label}: {it['title']}"[:160],
                        "date": it["date"], "url": it["url"],
                        "why": f"{scope} feed; terms: {', '.join(sorted(set(hits))[:5])}{undated}"})
        time.sleep(0.2)
    # Hacker News stories (Algolia API) with discussion, for posts on sites no feed covers.
    ts = int(dt.datetime.combine(since, dt.time()).timestamp())
    # No popularity threshold: obscure architectural posts must be discoverable.
    # HN_MAX_PAGES bounds cost and its truncation is explicitly logged.
    for q in HN_QUERIES:
        hits = []
        for page in range(HN_MAX_PAGES):
            u = ("https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=100"
                 f"&page={page}&query={urllib.parse.quote(q)}"
                 f"&numericFilters={hn_numeric_filters(ts, HN_MIN_POINTS)}")
            data = get(u, timeout=20, retries=1)
            if not data:
                DIAG.append(f"hn failed: {q} (page {page})")
                break
            try:
                j = json.loads(data)
            except Exception:  # noqa: BLE001
                DIAG.append(f"hn unparsable: {q} (page {page})")
                break
            hits += j.get("hits", [])
            if page + 1 >= int(j.get("nbPages", 0) or 0):
                break
        else:
            DIAG.append(f"hn truncated: {q}: stopped after {HN_MAX_PAGES} pages ({len(hits)} stories)")
        for h in hits:
            title = h.get("title") or ""
            th = _theme_hit(title, "theme") or _theme_hit(title, "core")
            if not th:
                continue
            link = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
            out.append({"channel": "blog", "id": link, "title": f"HN: {title}"[:160],
                        "date": (h.get("created_at") or "")[:10], "url": link,
                        "why": f"Hacker News {h.get('points', 0)} points, {h.get('num_comments', 0)} comments; "
                               f"thread news.ycombinator.com/item?id={h.get('objectID')}"})
        time.sleep(0.3)
    return out


def ghsearch_candidates(idx: dict, since: dt.date) -> list[dict]:
    """GitHub repository search by topic, across all owners (not only tracked orgs)."""
    out = []
    hdr = dict(UA)
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        hdr["Authorization"] = f"Bearer {token}"
    # Thresholds: GH_MIN_STARS_NEW / GH_MIN_STARS_ACTIVE keep the ledger triageable (an unstarred
    # repository pushed in the window is usually a course exercise or fork-like copy). They are a
    # recall trade-off, so the number of repositories they drop is reported per query.
    for q in GH_QUERIES:
        query = f"{q} in:name,description,readme pushed:>={since.isoformat()} fork:false archived:false"
        items, total = [], 0
        for page in range(1, GH_MAX_PAGES + 1):
            u = (f"https://api.github.com/search/repositories?q={urllib.parse.quote(query)}"
                 f"&sort=stars&order=desc&per_page=100&page={page}")
            try:
                req = urllib.request.Request(u, headers=hdr)
                with urllib.request.urlopen(req, timeout=30) as r:
                    j = json.loads(r.read())
            except Exception as e:  # noqa: BLE001
                DIAG.append(f"ghsearch failed: {q} (page {page}): {e}")
                break
            total = int(j.get("total_count", 0) or 0)
            batch = j.get("items", [])
            items += batch
            if len(batch) < 100 or len(items) >= total:
                break
            time.sleep(2.5)
        if total > len(items):
            DIAG.append(f"ghsearch truncated: {q}: {len(items)} of {total} repositories retrieved")
        below = 0
        for rp in items:
            full = rp.get("full_name", "")
            if not full:
                continue
            stars = rp.get("stargazers_count", 0)
            created = (rp.get("created_at") or "")[:10]
            new_repo = bool(created) and dt.date.fromisoformat(created) >= since
            if stars < (GH_MIN_STARS_NEW if new_repo else GH_MIN_STARS_ACTIVE):
                below += 1
                continue
            desc = rp.get("description") or ""
            if not _theme_hit(full + " " + desc, "core"):
                continue
            row = repo_lead(idx, rp, f"GitHub search '{q}'; {'new' if new_repo else 'active'}; stars {stars}")
            if row:
                out.append(row)
        if below:
            DIAG.append(f"ghsearch threshold: {q}: {below} repositories below the star threshold dropped")
        time.sleep(2.5)  # search API: 30 requests/min with a token
    return out


def render_fetch_log(refs_ran: bool) -> list[str]:
    """Ledger diagnostics: the refs seed audit in full (uncapped, unfiltered), then the capped fetch log.

    ChatGPT (review of 6d41a41): the `refs seeds unresolved` line matched neither the priority
    keys nor DIAG_KEEP when every gap was a 0-hit or unconfirmed title, so the ledger could show
    DEGRADED while omitting the seeds; the status line shows only six. The audit now has its own
    section that lists every seed, so the ledger is the complete record."""
    lines: list[str] = []
    if refs_ran:
        lines += ["### refs seed audit (complete)", "",
                  f"Seeds with no reference list because their identity is unresolved or the request failed "
                  f"({len(REFS_SEED_GAPS)}; any entry marks refs DEGRADED):", ""]
        lines += [f"- {g}" for g in REFS_SEED_GAPS] or ["- none"]
        lines += ["", f"Seeds matched, but OpenAlex lists no references, or duplicate keys "
                      f"({len(REFS_SEED_EMPTY)}; identity resolved, not DEGRADED):", ""]
        lines += [f"- {s}" for s in REFS_SEED_EMPTY] or ["- none"]
        lines.append("")
    # 16 December 2026: the venue channel's gaps used to live only in the capped fetch log and in
    # six of them quoted on the status line, which is how sixteen venue-year listings could read as
    # "HPCA 2026 source unresolved" while HPCA had an OpenAlex source all along. The venue channel
    # now gets the same complete, uncapped audit the refs seeds got.
    if VENUE_SOURCE_PINNED or VENUE_SOURCE_SKIPPED or VENUE_INCOMPLETE:
        lines += ["### venue source audit (complete)", "",
                  f"Venues whose OpenAlex source ids are pinned in {VENUE_SOURCES.name}, so no search was "
                  f"spent and no budget state could lose them ({len(VENUE_SOURCE_PINNED)}):", ""]
        lines += [f"- {v}: {', '.join(load_venue_sources().get(v, []))}" for v in VENUE_SOURCE_PINNED] or ["- none"]
        lines += ["", f"Venues whose source resolution was skipped before any request was made, by the "
                      f"search cap or the breaker ({len(VENUE_SOURCE_SKIPPED)}; each needs a pinned id, and "
                      f"none of them is evidence that OpenAlex lacks the venue):", ""]
        lines += [f"- {v}" for v in VENUE_SOURCE_SKIPPED] or ["- none"]
        lines += ["", f"Venue-year listings that are incomplete for any reason "
                      f"({len(VENUE_INCOMPLETE)}; any entry marks the venue channel DEGRADED):", ""]
        lines += [f"- {g}" for g in VENUE_INCOMPLETE] or ["- none"]
        lines.append("")
    lines += ["Fetch log (failures and venue page sizes):", ""]
    top = [d for d in DIAG if any(k in d for k in ("timing ", "refs:", "refs seeds", "cites:", "proceedings ", "truncated",
                                                   "openalex venue", "openalex budget", "openalex breaker",
                                                   "openalex search cap"))]
    mid = [d for d in DIAG if d not in top and ("openalex" in d.lower() or "HTTP" in d)]
    low = [d for d in DIAG if d not in top and d not in mid and ("cites " in d or any(t in d for t in DIAG_KEEP))]
    lines += [f"- {d}" for d in (top + mid + low)[:400]]
    lines.append("")
    return lines


def corpus_commit(croot: Path) -> tuple[str, dt.date] | None:
    """Full SHA and UTC commit date of a frozen-corpus worktree, or None outside git.

    Codex 14:58: the frozen cutoff must follow the snapshot. The default cutoff is the day after
    the corpus commit, and an explicit --since that disagrees with it marks the ledger DEGRADED."""
    import subprocess
    try:
        out = subprocess.run(["git", "-C", str(croot), "log", "-1", "--format=%H %cI"],
                             capture_output=True, text=True, check=True).stdout.split()
        when = dt.datetime.fromisoformat(out[1].replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        return out[0], when.date()
    except Exception:  # noqa: BLE001
        return None


# --------------------------------------------------------------------------- main
_ARXIV_ID = re.compile(r"(?:arxiv\.org/(?:abs|pdf|html)/|10\.48550/arxiv\.|^|\s)(\d{4}\.\d{4,5})(?:v\d+)?", re.I)
_DOI_ID = re.compile(r"doi\.org/(10\.\d{4,9}/[^\s)\]|>]+)", re.I)
_GH_ID = re.compile(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", re.I)


def _owning_ids(t: str) -> dict:
    """Identifiers of the digest's own source: read only from its `| **Link** |` row, never from
    related-work links in the body (Codex 14:13: a cited paper must not stand in for the source)."""
    row = next((ln for ln in t.splitlines() if ln.startswith("| **Link** |")), "")
    arx = {m.group(1) for m in re.finditer(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", row)}
    dois = {m.group(1).lower().rstrip(".") for m in _DOI_ID.finditer(row)}
    arx |= {d.split("arxiv.", 1)[1] for d in dois if d.startswith("10.48550/arxiv.")}
    gh = {m.group(1).lower().removesuffix(".git") for m in _GH_ID.finditer(row)}
    yr = re.search(r"^\| \*\*Year\*\* \| (\d{4})", t, re.M)
    return {"arxiv": arx, "doi": dois, "gh": gh, "year": int(yr.group(1)) if yr else 0, "has_link": bool(row)}


def heldout_sources(later_root: Path) -> list[dict]:
    """Digests in the later tree that the frozen corpus (PUBS) lacks, with their own identifiers."""
    have = {p.name for p in PUBS.glob("*.md")}
    out = []
    for p in sorted((later_root / "reference" / "publications").glob("*.md")):
        if p.name in ("INDEX.md", "_TEMPLATE.md") or p.name in have:
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        typ = re.search(r"\| \*\*Type\*\* \| ([a-z-]+)", t)
        out.append({"stem": p.stem, "title": _digest_title(t), "type": typ.group(1) if typ else "?", **_owning_ids(t)})
    return out


def _cand_ids(c: dict) -> dict:
    cid = (c.get("id") or "").strip().lower()
    blob = cid + " " + (c.get("url") or "").lower()
    arx = {m.group(1) for m in _ARXIV_ID.finditer(blob)}
    doi = {cid} if cid.startswith("10.") else set()
    doi |= {m.group(1).lower().rstrip(".") for m in _DOI_ID.finditer(blob)}
    gh = {cid.removesuffix(".git")} if re.fullmatch(r"[a-z0-9_.-]+/[a-z0-9_.-]+", cid) else set()
    gh |= {m.group(1).lower().removesuffix(".git") for m in _GH_ID.finditer(blob)}
    return {"arxiv": arx, "doi": doi, "gh": gh}


# Effective window of each channel (Codex 14:23): the publication-date class below is not a channel
# eligibility rule, because only arxiv, blogs and new-repo listings are bounded by `since`.
CHANNEL_WINDOWS = (
    "arxiv: submissions since the window start; "
    "refs: no date window (references of every indexed paper digest); "
    "cites: citing works published since the earlier of the window start and 180 days ago; "
    "venues: listings for the current and preceding calendar years, with no window filter; "
    "github: tracked-org repos created since the window start, or older repos pushed since it, plus PyPI releases since it; "
    "ghsearch: repos pushed since the window start, whatever their creation date; "
    "blogs: posts since the window start; "
    "repoevent: already-indexed repos only, so it cannot recover a held-out source")


def _eligibility(h: dict, since: dt.date) -> str:
    """Publication-date class of a held-out source relative to the window start ("before window",
    "in window", "indeterminate", "undated"). It is not a statement about which channels can list the
    source: see CHANNEL_WINDOWS (Codex 14:23). Precision follows the
    evidence (Codex 14:19): an arXiv id gives year and month only, a Year row gives the year only, so
    a source dated in the cutoff month (or cutoff year) is "indeterminate" unless the window starts on
    the first day of that month (or year)."""
    if h["arxiv"]:
        a = min(h["arxiv"])
        ym, cut = (2000 + int(a[:2]), int(a[2:4])), (since.year, since.month)
        if ym != cut:
            return "in window" if ym > cut else "before window"
        return "in window" if since.day == 1 else "indeterminate"
    if h["year"]:
        if h["year"] != since.year:
            return "in window" if h["year"] > since.year else "before window"
        return "in window" if (since.month, since.day) == (1, 1) else "indeterminate"
    return "undated"


def match_heldout(h: dict, cands: list[dict]) -> tuple[set, set, set]:
    """(channels matched by an exact owning identifier, channels matched by full normalized title only,
    channels whose title-only match needs adjudication). A title match whose candidate carries an
    identifier of the same type that differs from the digest's own is a different work and is ignored."""
    nt = norm_title(h["title"])
    by_id, by_title, title_ids = set(), set(), {}
    for c in cands:
        ci = _cand_ids(c)
        if (h["arxiv"] & ci["arxiv"]) or (h["doi"] & ci["doi"]) or (h["gh"] & ci["gh"]):
            by_id.add(c["channel"])
            continue
        if nt and norm_title(c.get("title") or "") == nt:
            if any(h[k] and ci[k] and not (h[k] & ci[k]) for k in ("arxiv", "doi")):
                continue  # same title, different identifier: not this source
            by_title.add(c["channel"])
            key = next(iter(sorted(ci["arxiv"] or ci["doi"] or ci["gh"])), "")
            if key:
                title_ids.setdefault(key, set()).add(c["channel"])
    # Ambiguous: a short title (under four words), or title-only hits carrying two or more distinct identifiers.
    ambiguous = set()
    if by_title and (len(nt.split()) < 4 or len(title_ids) > 1):
        ambiguous, by_title = by_title, set()
    return by_id, by_title, ambiguous


def recall_section(later_root: Path, cands: list[dict], since: dt.date) -> list[str]:
    """Retrospective known-set recovery estimate (ChatGPT 13:49, Action 13:52; matching tightened per
    Codex 14:13). Metadata and citation counts are current, so this is not a historical replay."""
    held = heldout_sources(later_root)
    by_ch: dict[str, int] = {}
    rows, tally = [], {}
    for h in held:
        by_id, by_title, amb = match_heldout(h, cands)
        got = by_id | by_title
        for ch in got:
            by_ch[ch] = by_ch.get(ch, 0) + 1
        el = _eligibility(h, since)
        t = tally.setdefault(el, [0, 0, 0])
        t[0] += 1
        t[1] += bool(got)
        t[2] += bool(amb and not got)
        kind = "identifier" if by_id else "title only" if by_title else "ambiguous title" if amb else ""
        ym = f"20{min(h['arxiv'])[:2]}-{min(h['arxiv'])[2:4]}" if h["arxiv"] else (str(h["year"]) if h["year"] else "?")
        shown = ", ".join(sorted(got)) or ("**adjudicate:** " + ", ".join(sorted(amb)) if amb else "**not recovered**")
        rows.append(f"| {h['stem']} | {h['type']} | {ym} | {el} | {shown} | {kind or '—'} |")
    n = len(held)
    rec = sum(v[1] for v in tally.values())
    adj = sum(v[2] for v in tally.values())
    elig = "; ".join(f"{k}: {v[1]} of {v[0]} recovered" + (f", {v[2]} to adjudicate" if v[2] else "")
                     for k, v in sorted(tally.items()))
    nolink = [h["stem"] for h in held if not h["has_link"]]
    return ["## Frozen-corpus recovery estimate", "",
            f"Held-out set: {n} digests present in the later tree but absent from the frozen corpus. "
            f"Recovered by any channel before dedupe: **{rec} of {n}** ({adj} more need adjudication and are not counted). "
            f"By publication-date class relative to the window start {since.isoformat()}: {elig or 'none'}. "
            f"Per channel: {json.dumps(by_ch, sort_keys=True)}. "
            "A match uses only the digest's own identifiers (its Link row) or its full normalized title; a title-only "
            "match is labelled so a reviewer can check it, and a short or multiply-identified title is not counted. "
            "This is a retrospective known-set recovery estimate (current OpenAlex metadata and citations, today's "
            "arXiv/GitHub listings), not a historical replay. The date classes describe the source's publication "
            "date, not which channels could list it; channel windows differ (" + CHANNEL_WINDOWS + "), so a source "
            "dated before the window start can still be recovered by refs, cites, venues, github or ghsearch. "
            "\"indeterminate\" means the source's date (arXiv month or Year row) falls in the "
            "cutoff month or year and is too coarse to place it either side of the window start. Failed or DEGRADED channels above lower the denominator's meaning, so read the Status "
            "line first." + (f" Digests without a Link row (title matching only): {', '.join(nolink)}." if nolink else ""),
            "", "| Held-out digest | Type | Date | Date class | Recovered by | Match |", "|---|---|---|---|---|---|", *rows, ""]


RUN_START = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


def family_key(c: dict) -> tuple:
    """Canonical identity of a candidate: an arXiv ID or DOI when one is present in its id or URL
    (so one paper seen by two channels or two publishers is one family), else the channel and
    normalized title. Two distinct IDs never merge, whatever their titles (fixtures 2 and 4)."""
    if c["channel"] == "repoevent":
        return ("repoevent", c["id"])
    ids = _cand_ids(c)
    if ids["arxiv"]:
        return ("arxiv", sorted(ids["arxiv"])[0])
    if ids["doi"]:
        return ("doi", sorted(ids["doi"])[0])
    if ids["gh"] and c["channel"] == "github":
        return ("gh", sorted(ids["gh"])[0])
    # full normalized title: an 80-character prefix let two distinct long no-ID titles collapse (ChatGPT 7 Dec 02:25)
    return (c["channel"], norm_title(c["title"]))


def reconcile(idx: dict, cands: list[dict]) -> tuple[list[dict], int]:
    """Ownership-safe identity reconciliation (replaces the corpus-wide `known()` gate, 7 Dec 2026).

    1. Raw rows are grouped into canonical families (`family_key`); every channel that saw a family is
       kept in its `why` as provenance, and the raw count is reported in the funnel.
    2. A family is dropped as already indexed only when a digest OWNS it (`ownership` == "owned");
       the owning digest is named in the funnel and, for an arXiv version newer than the digest's
       pinned version (or any numbered version when the digest pins none), the family is kept as an
       "indexed update" row for the sweep to check instead of being dropped.
    3. A family the corpus merely cites is kept and annotated "cited/watch"; title containment never
       suppresses.
    Returns (rows for the ledger, number of owned duplicates)."""
    for k in FUNNEL:
        if not k.startswith("repo_"):
            FUNNEL[k] = 0
    FUNNEL["raw"] = len(cands)
    fams: dict[tuple, dict] = {}
    for c in cands:
        key = family_key(c)
        if key in fams:
            f = fams[key]
            if c["channel"] not in f["_channels"]:
                f["_channels"].append(c["channel"])
                f["_urls"].append(c["url"])
            # track the highest arXiv version across every raw row's id AND url, same channel or not, so an
            # owned v1 cannot hide a v2 whatever the input order (ChatGPT 7 Dec 02:25)
            f["_maxver"] = max(f["_maxver"], arxiv_version(c["url"]), arxiv_version(str(c.get("id") or "")))
            if arxiv_version(c["url"]) > arxiv_version(f["url"]):
                f["url"] = c["url"]
            continue
        f = dict(c)
        f["_channels"], f["_urls"] = [c["channel"]], [c["url"]]
        f["_maxver"] = max(arxiv_version(c["url"]), arxiv_version(str(c.get("id") or "")))
        fams[key] = f
    FUNNEL["families"] = len(fams)
    new, owned = [], 0
    for key, f in fams.items():
        if f["channel"] == "repoevent":
            new.append(f)
            continue
        ids = _cand_ids(f)
        aid = sorted(ids["arxiv"])[0] if ids["arxiv"] else ""
        doi = sorted(ids["doi"])[0] if ids["doi"] else (f["id"] if str(f["id"]).startswith("10.") else "")
        gh = f["id"] if f["channel"] == "github" else ""
        st, owner = ownership(idx, arxiv=aid, doi=doi, gh=gh, title=f["title"], url=f["url"])
        prov = ""
        if len(f["_channels"]) > 1:
            prov = "; also seen by " + ", ".join(f["_channels"][1:]) + " (" + ", ".join(u for u in f["_urls"][1:] if u) + ")"
        if st == "owned":
            # the arXiv channel keeps the version in `id` and strips it from the URL
            ver = max([f["_maxver"]] + [arxiv_version(u) for u in f["_urls"] + [f["url"], str(f.get("id") or "")]])
            pinned = idx.get("own_pin", {}).get(aid, 0) if aid else 0
            if aid and ver and (ver > pinned):
                FUNNEL["updates"] += 1
                if arxiv_version(f["url"]) < ver and "arxiv.org/" in (f["url"] or ""):
                    f["url"] = f"https://arxiv.org/abs/{aid}v{ver}"  # newer version visible in the lead itself
                f["why"] = (f"INDEXED UPDATE: arXiv {aid}v{ver} is newer than `{owner}`"
                            + (f" (pins v{pinned})" if pinned else " (pins no version)") + "; check the revision note and re-pin; " + f["why"] + prov)
                new.append(f)
            else:
                owned += 1
                FUNNEL["owned"] += 1
            continue
        if st == "ambiguous":
            FUNNEL["ambiguous"] += 1
            f["why"] = (f"AMBIGUOUS TITLE: exact title of `{owner}`; stable identifiers conflict, kept PENDING "
                        "until a sweep decides whether it is the same work; " + f["why"] + prov)
            new.append(f)
            continue
        if st == "cited":
            FUNNEL["cited"] += 1
            f["why"] = f["why"] + "; cited in the corpus but owned by no digest (cited/watch)" + prov
        else:
            FUNNEL["new"] += 1
            f["why"] = f["why"] + prov
        new.append(f)
    for f in new:
        f.pop("_channels", None); f.pop("_urls", None); f.pop("_maxver", None)
    return new, owned


def funnel_line() -> str:
    return (f"Identity funnel (ownership-safe reconciliation, 7 Dec 2026): {FUNNEL['raw']} raw rows → "
            f"{FUNNEL['families']} canonical families → {FUNNEL['owned']} owned duplicates dropped (a digest's Link row, "
            f"exact index title, repos.md row or verified alias) → {FUNNEL['updates']} indexed updates kept (newer arXiv version) → "
            f"{FUNNEL['ambiguous']} ambiguous title matches kept (exact owned title, conflicting stable ID) → "
            f"{FUNNEL['cited']} cited/watch leads kept (in the corpus, owned by no digest) → {FUNNEL['new']} new families; "
            f"repository leads: {FUNNEL['repo_owned']} owned (suppressed, events still watched), {FUNNEL['repo_cited']} cited-only kept, "
            f"{FUNNEL['repo_new']} new. A family with two provenances is one row; ambiguous identities stay PENDING for triage.")


def ledger_date(out: Path, today: dt.date) -> str:
    """Header date for the ledger (ChatGPT/Codex 00:54). When the output file is named YYYY-MM-DD.md,
    as the workflow's --out always is, that date is the run's publication date and the header must
    agree with the path, branch and announcement. Only the header uses it; windows and eligibility
    still derive from `today`, so candidate generation is unchanged."""
    try:
        return dt.date.fromisoformat(out.stem).isoformat()
    except ValueError:
        return today.isoformat()


# Common paths at which a site serves a feed it does not declare in its markup. Three of the five
# organizations that were "open" on 16 December 2026 — Together AI, SambaNova, d-Matrix — turned out
# to serve a live feed at one of these while declaring none, so "the page declares no feed" is not
# evidence that no feed exists. Probe before recording an organization as uncovered.
PROBE_PATHS = ["/feed", "/feed/", "/feed.xml", "/rss", "/rss.xml", "/atom.xml", "/index.xml",
               "/blog/feed", "/blog/feed.xml", "/blog/rss.xml", "/blog/atom.xml", "/blog/index.xml",
               "/news/rss.xml", "/news/feed.xml", "/research/rss.xml"]


def probe_feeds(sites: list[str]) -> int:
    """Try PROBE_PATHS under each site root and report every path that parses to at least one item.

    For closing an open row in reference/discovery/feed_watch.txt. Exits non-zero only when no site
    yielded a feed, so a run that finds something is a success even if most paths 404."""
    total = 0
    for site in sites:
        root = site.rstrip("/")
        if not root.startswith(("http://", "https://")):
            root = "https://" + root
        print(f"# {root}")
        # Per site, not cumulative (ChatGPT/Codex 03:26, 16 December 2026: a cumulative counter let
        # a site that found nothing go unreported whenever an earlier site had found something).
        here = 0
        for path in PROBE_PATHS:
            url = root + path
            data = get(url, timeout=20, retries=1)
            if not data:
                continue
            try:
                items = parse_feed(data, base=url)
            except Exception:  # noqa: BLE001
                continue
            if items:
                newest = max((i["date"] for i in items if i["date"]), default="undated")
                print(f"  FEED  {len(items):3d} items  newest {newest}  {url}")
                here += 1
            time.sleep(0.2)
        print(f"  {here} candidate feed(s)" if here else f"  no feed found under {root}")
        total += here
    print(f"{total} candidate feed(s) found over {len(sites)} site(s)")
    return 0 if total else 1


def check_venues() -> int:
    """Health check for the venue channel: every tracked venue must have a pinned OpenAlex source
    id, and every pinned id must still exist, still carry the venue's name, and still hold works.

    This is the venue channel's equivalent of --check-feeds, and it exists for the same reason. On
    16 December 2026 sixteen venue-year listings were reported as "source unresolved" and the line
    sat under four thousand ledger rows, so nobody read it; eight venues had in fact never been
    asked for, because the keyless search budget ran out at the tenth venue of the run. A pinned id
    cannot be lost that way, and this check is what a scheduled job can fail on when a pin rots.

    One list request per venue ($0.0001 each), so the whole check costs about a fifth of a cent and
    spends no search."""
    pins = load_venue_sources()
    if not pins:
        print(f"FAIL: no venue source ids in {VENUE_SOURCES}", file=sys.stderr)
        return 1
    bad = 0
    missing = [v for v in OPENALEX_VENUES if v not in pins]
    for v in missing:
        print(f"FAIL  no pin  {v} is tracked in OPENALEX_VENUES but has no row in {VENUE_SOURCES.name}",
              file=sys.stderr)
        bad += 1
    extra = [v for v in pins if v not in OPENALEX_VENUES]
    for v in extra:
        print(f"FAIL  stale   {v} has a pinned row but is not in OPENALEX_VENUES", file=sys.stderr)
        bad += 1
    for venue, ids in pins.items():
        term = OPENALEX_VENUES.get(venue, "")
        for sid in ids:
            data = get(f"https://api.openalex.org/sources/{sid}?select=id,display_name,works_count{MAILTO}",
                       timeout=30, retries=1)
            if not data:
                print(f"FAIL  fetch   {venue} <{sid}> did not answer", file=sys.stderr)
                bad += 1
                continue
            try:
                rec = json.loads(data)
                dn, works = rec.get("display_name") or "", int(rec.get("works_count") or 0)
            except Exception as exc:  # noqa: BLE001
                print(f"FAIL  parse   {venue} <{sid}>: {exc}", file=sys.stderr)
                bad += 1
                continue
            if not works:
                print(f"FAIL  0 works {venue} <{sid}> \"{dn}\"", file=sys.stderr)
                bad += 1
                continue
            # The pin is wrong if the source no longer carries the venue's own name. CC, CGO and
            # SOSP each have ids whose names differ in wording, so the test is a token overlap with
            # the search term, not the whole phrase.
            want = [w for w in term.lower().replace(",", " ").split() if len(w) > 3]
            hit = sum(1 for w in want if w in dn.lower())
            if want and hit < max(1, len(want) // 2):
                print(f"FAIL  renamed {venue} <{sid}> is now \"{dn}\", which does not match "
                      f"\"{term}\"", file=sys.stderr)
                bad += 1
                continue
            print(f"OK    {works:6d} works  {venue:8s} {sid}  \"{dn}\"")
            time.sleep(0.2)
    print(f"{len(pins)} venue(s) pinned, {bad} problem(s)")
    return 1 if bad else 0


def check_feeds() -> int:
    """Health check for the blogs channel: every feed must fetch and parse to at least one item.

    Until 16 December 2026 a feed that stopped parsing only added one line to the ledger's channel
    diagnostics, below thousands of rows, so nobody read it; an organization could leave the sweep
    silently. This is the check a scheduled job can fail on."""
    feeds = load_feeds()
    if not feeds:
        print(f"FAIL: no feeds in {FEEDS}", file=sys.stderr)
        return 1
    bad = degraded = 0
    for url, label, scope in feeds:
        listing = url.startswith("html:")
        target = url[len("html:"):] if listing else url
        data = get(target, timeout=25, retries=1)
        if not data:
            print(f"FAIL  fetch   {label} <{target}>", file=sys.stderr)
            bad += 1
            continue
        LISTING_CAPPED.discard(_listing_key(target))
        try:
            items = parse_listing(data, base=target) if listing else parse_feed(data, base=target)
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL  parse   {label} <{target}>: {exc}", file=sys.stderr)
            bad += 1
            continue
        if not items:
            print(f"FAIL  0 items {label} <{target}> ({'listing' if listing else 'feed'}, scope {scope})",
                  file=sys.stderr)
            bad += 1
            continue
        newest = max((i["date"] for i in items if i["date"]), default="undated")
        # ChatGPT/Codex 03:26, 16 December 2026: item count alone is not health. An undated listing
        # cannot be told from a page of long navigation anchors by counting, and one sitting exactly
        # on the cap has probably been truncated. Both are reported as DEGRADED, not as failures:
        # they need a human to look, and a false alarm must not cost the week's ledger.
        notes = []
        if listing and newest == "undated":
            notes.append("every item undated: confirm these are posts, not navigation")
        # ChatGPT/Codex 04:27: the cap signal comes from the undated pass itself, so a mixed listing
        # (one dated post plus a capped undated run) or anchor-text dates cannot hide it.
        if listing and _listing_key(target) in LISTING_CAPPED:
            notes.append(f"at the {LISTING_UNDATED_CAP}-link cap: coverage may be truncated")
        if notes:
            degraded += 1
            print(f"DEGRADED {len(items):3d} items  newest {newest}  {label} [{scope}] — {'; '.join(notes)}")
            continue
        print(f"ok    {len(items):3d} items  newest {newest}  {label} [{scope}]")
        time.sleep(0.2)
    print(f"{len(feeds) - bad - degraded}/{len(feeds)} feeds healthy"
          + (f", {degraded} degraded (reported, not failed)" if degraded else "")
          + (f", {bad} failed" if bad else ""))
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="YYYY-MM-DD; default: 21 days ago")
    ap.add_argument("--channels", default="arxiv,venues,cites,refs,github,ghsearch,blogs,repoevent")
    ap.add_argument("--out", help="output ledger path")
    ap.add_argument("--corpus-root", help="read INDEX, digests, repos.md and feeds.txt from this tree "
                    "(a git worktree of a historical SHA) instead of the working copy")
    ap.add_argument("--recall-against", help="with --corpus-root: a later tree whose extra digests form the "
                    "held-out set; report which of them the raw candidates recover, per channel")
    ap.add_argument("--check-feeds", action="store_true",
                    help="fetch every feed in reference/discovery/feeds.txt, report what each returned, and "
                         "exit non-zero if any feed fails or parses to no item (a silently dead feed is a "
                         "recall hole: the Sakana AI miss, 16 December 2026). No ledger is written.")
    ap.add_argument("--check-venues", action="store_true",
                    help="check every pinned OpenAlex source id in reference/discovery/venue_sources.txt "
                         "against OpenAlex, and exit non-zero if a tracked venue has no pin or a pinned "
                         "source is gone, renamed or empty (a venue silently dropped by the search budget "
                         "is a recall hole: the HPCA/PPoPP/SOSP failure, 16 December 2026). No ledger is "
                         "written.")
    ap.add_argument("--probe", nargs="+", metavar="SITE",
                    help="try the usual feed paths under each site root and report any that parses, for closing "
                         "an open row in reference/discovery/feed_watch.txt. Together AI, SambaNova and d-Matrix "
                         "all served a live feed while declaring none. No ledger is written.")
    args = ap.parse_args()
    if args.probe:
        return probe_feeds(args.probe)
    if args.check_feeds:
        return check_feeds()
    if args.check_venues:
        return check_venues()
    global INDEX, REPOS, PUBS, FEEDS
    if args.corpus_root:
        # ChatGPT 13:49: freeze the whole discovery input corpus, not only INDEX. Every corpus read
        # (index dedupe, refs seeds, cites seeds, org/repo watchlists, feeds) goes through these four.
        croot = Path(args.corpus_root).resolve()
        INDEX = croot / "reference" / "publications" / "INDEX.md"
        REPOS = croot / "reference" / "repos.md"
        PUBS = croot / "reference" / "publications"
        # ChatGPT 15:05: bind FEEDS unconditionally. A snapshot without feeds.txt (4336d72) must read
        # as "no feeds", never fall back to today's watchlist; load_feeds() already returns [] if absent.
        FEEDS = croot / "reference" / "discovery" / "feeds.txt"
        log(f"corpus root: {croot} ({len([p for p in PUBS.glob('*.md') if p.name not in ('INDEX.md', '_TEMPLATE.md')])} digests)")
    today = dt.date.today()
    since = dt.date.fromisoformat(args.since) if args.since else today - dt.timedelta(days=21)
    corpus, cutoff_note = None, ""
    if args.corpus_root:
        corpus = corpus_commit(croot)
        if corpus:
            expected_since = corpus[1] + dt.timedelta(days=1)
            if not args.since:
                since = expected_since
            cutoff_note = (f"Frozen corpus: `{corpus[0][:12]}` committed {corpus[1].isoformat()} UTC; cutoff "
                           f"{since.isoformat()} ({'explicit --since' if args.since else 'derived: day after the corpus commit'}"
                           + (f"; expected {expected_since.isoformat()}" if since != expected_since else "") + ").")
        else:
            cutoff_note = f"Frozen corpus: commit unknown (not a git tree); cutoff {since.isoformat()} unchecked."
        cutoff_note += (f" Frozen feeds: {len(load_feeds())} from the snapshot's feeds.txt." if FEEDS.exists() else
                        " Frozen feeds: none (the snapshot has no reference/discovery/feeds.txt; the current "
                        "watchlist is not used).")
    # ChatGPT 15:05: reject unknown channel names; "none" is the explicit fixture mode (no network).
    # ChatGPT 16:08: named known_channels so it does not shadow the module-level known() dedupe below.
    known_channels = {"arxiv", "venues", "cites", "refs", "github", "ghsearch", "blogs", "repoevent"}
    chans = set() if args.channels.strip() == "none" else {c.strip() for c in args.channels.split(",") if c.strip()}
    if chans - known_channels or (not chans and args.channels.strip() != "none"):
        ap.error(f"unknown channel(s): {', '.join(sorted(chans - known_channels)) or '(empty)'}; "
                 f"choose from {', '.join(sorted(known_channels))}, or 'none' for fixture mode")
    idx = load_index()
    log(f"index: {len(idx['arxiv'])} arXiv ids, {len(idx['doi'])} DOIs, {len(idx['github'])} repos, "
        f"{len(idx['titles'])} titles, {len(idx['orgs'])} orgs")

    cands: list[dict] = []
    _t0 = time.time()

    def _lap(name: str) -> None:
        nonlocal _t0
        log(f"  timing {name}: {time.time() - _t0:.0f}s, {len(cands)} raw so far")
        _t0 = time.time()

    if "arxiv" in chans:
        OA["channel"] = "arxiv"
        cands += arxiv_candidates(since)
        _lap("arxiv")
    # OpenAlex channels run in order of what nothing else can replace: refs has no date window and
    # no keyword filter; cites follows; venue listings last (proceedings sites and arXiv overlap them).
    # ChatGPT 16:08: probe the budget only when an OpenAlex channel runs, so --channels none stays offline.
    if chans & {"refs", "cites", "venues"}:
        rl = get("https://api.openalex.org/rate-limit" + (f"?api_key={urllib.parse.quote(OPENALEX_KEY)}" if OPENALEX_KEY else ""), retries=0)
        try:
            r0 = json.loads(rl).get("rate_limit", {}) if rl else {}
            log(f"  openalex budget at start: {r0.get('daily_remaining_usd', '?')} of {r0.get('daily_budget_usd', '?')} USD remaining")
        except Exception:  # noqa: BLE001
            log("  openalex budget at start: unknown (rate-limit endpoint unreadable)")
    if "refs" in chans:
        OA["channel"] = "refs"
        cands += references_candidates(idx)
        _lap("refs")
    if "cites" in chans:
        OA["channel"] = "cites"
        cands += cited_by_candidates(idx, since)
        _lap("cites")
    if "venues" in chans:
        OA["channel"] = "venues"
        cands += venue_candidates([today.year, today.year - 1])
        _lap("venues")
    if "github" in chans:
        OA["channel"] = "github"
        cands += github_candidates(idx, since)
        _lap("github")
    if "ghsearch" in chans:
        OA["channel"] = "ghsearch"
        cands += ghsearch_candidates(idx, since)
        _lap("ghsearch")
    if "blogs" in chans:
        OA["channel"] = "blogs"
        cands += blog_candidates(since)
        _lap("blogs")
    if "repoevent" in chans:
        OA["channel"] = "repoevent"
        cands += dedupe_repo_events(indexed_repo_event_candidates(idx, since))
        _lap("repoevent")

    new, already = reconcile(idx, cands)

    raw_titles: dict[str, set[str]] = {}
    for c in cands:
        raw_titles.setdefault(norm_title(c["title"])[:50], set()).add(c["channel"])
    per_raw = {}
    for c in cands:
        per_raw[c["channel"]] = per_raw.get(c["channel"], 0) + 1
    expected = {"arxiv": "arxiv", "venues": "venue", "cites": "cites", "refs": "refs"}
    degraded = [f"{v}: zero raw candidates" for k, v in expected.items() if k in chans and per_raw.get(v, 0) == 0]
    # A channel that lost OpenAlex calls to the budget breaker is degraded even if it returned rows.
    for ch, n in OA["skipped_in"].items():
        label = {"venues": "venue (OpenAlex listings)"}.get(ch, ch)
        if ch and ch not in degraded and label not in degraded:
            degraded.append(f"{label}: {n} OpenAlex calls skipped by the budget breaker or search cap")
    if "arxiv" in chans and ARXIV_INCOMPLETE:
        degraded.append(f"arxiv: {len(ARXIV_INCOMPLETE)} category pages incomplete ("
                        + "; ".join(ARXIV_INCOMPLETE[:6]) + (" …" if len(ARXIV_INCOMPLETE) > 6 else "") + ")")
    if "venues" in chans and VENUE_INCOMPLETE:
        degraded.append(f"venue: {len(VENUE_INCOMPLETE)} venue-year listings incomplete ("
                        + "; ".join(VENUE_INCOMPLETE[:6]) + (" …" if len(VENUE_INCOMPLETE) > 6 else "") + ")")
    if "refs" in chans and REFS_INCOMPLETE:
        degraded.append(f"refs: {len(REFS_INCOMPLETE)} seeds or metadata batches incomplete ("
                        + "; ".join(REFS_INCOMPLETE[:6]) + (" …" if len(REFS_INCOMPLETE) > 6 else "") + ")")
    if "cites" in chans and CITES_INCOMPLETE:
        degraded.append(f"cites: {len(CITES_INCOMPLETE)} seeds or batches incomplete ("
                        + "; ".join(CITES_INCOMPLETE[:6]) + (" …" if len(CITES_INCOMPLETE) > 6 else "") + ")")
    if corpus and since != corpus[1] + dt.timedelta(days=1):
        degraded.append(f"cutoff: --since {since.isoformat()} does not follow frozen corpus `{corpus[0][:12]}` "
                        f"(committed {corpus[1].isoformat()}); date classes and windows are relative to the wrong day")
    elif args.corpus_root and not corpus:
        degraded.append("cutoff: frozen corpus commit unknown, so --since cannot be checked against it")
    regress = []
    for t, ch in KNOWN_POSITIVES:
        key = norm_title(t)[:50]
        got = sorted(raw_titles.get(key, set()))
        if ch in got:
            verdict = "recovered by " + ", ".join(got)
        elif {"venue": "venues"}.get(ch, ch) not in chans:
            verdict = f"NOT TESTED: expected channel {ch} omitted from this run" + (f"; seen in {', '.join(got)}" if got else "")
        else:
            if key in REFS_CUT:
                why = "truncated (ranked below the refs top-N cap)"
            elif ch == "refs" and REFS_AUDIT.get("precut"):
                why = (f"possibly truncated before title resolution ({REFS_AUDIT['precut']} works below the "
                       f"{REFS_RESOLVE_CAP:,}-work cap are unnamed), or not cited by any resolved digest")
            elif ch == "refs" and REFS_INCOMPLETE:
                why = f"possibly lost in {len(REFS_INCOMPLETE)} unresolved seeds or incomplete metadata batches"
            elif ch == "venue" and VENUE_INCOMPLETE:
                why = f"possibly truncated ({len(VENUE_INCOMPLETE)} venue-year listings incomplete)"
            elif OA["skipped_in"].get({"venue": "venues"}.get(ch, ch)):
                why = "fetch failure (OpenAlex budget breaker)"
            elif per_raw.get(ch, 0) == 0:
                why = f"fetch failure ({ch} returned nothing)"
            else:
                why = f"not surfaced by {ch} although it returned {per_raw.get(ch, 0)} rows"
            verdict = f"MISSED via expected {ch}: {why}" + (f"; seen only in {', '.join(got)}" if got else "")
        regress.append(f"{t.split(':')[0]}: {verdict}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else OUT_DIR / f"{today.isoformat()}.md"
    by = {}
    for c in new:
        by.setdefault(c["channel"], []).append(c)
    source_count = sum(c["channel"] != "repoevent" for c in new)
    event_count = len(new) - source_count
    sha = os.environ.get("GITHUB_SHA", "")
    if not sha:
        try:
            import subprocess
            sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        except Exception:  # noqa: BLE001
            sha = "unknown"
    ledger_d = ledger_date(out, today)
    lines = [f"# Discovery ledger — {ledger_d}", "",
             *([f"Ledger date taken from the output path; windows and eligibility were computed on "
                f"{today.isoformat()} (the run crossed UTC midnight after the workflow bound its date).", ""]
               if ledger_d != today.isoformat() else []),
             f"Provenance: script `{sha[:12] or 'unknown'}` ({os.environ.get('GITHUB_REF_NAME', 'local')}), "
             f"run started {RUN_START} UTC. OpenAlex: key {'present' if OPENALEX_KEY else 'absent (keyless, about $0.10/day; budget unit undocumented, inferred shared per mailto)'}; "
             f"{OA['lists']} lists + {OA['searches']} searches = about ${_oa_cost():.4f}; "
             f"{OA['per_second_429']} per-second 429s; breaker: {OA['breaker'] or 'not tripped'}"
             + ("; search soft cap reached" if OA.get("capped") else "")
             + (f", {OA['skipped']} calls skipped" if OA["skipped"] else "") + ".", "",
             *([cutoff_note, ""] if cutoff_note else []),
             f"Window: since {since.isoformat()}. Channels: {', '.join(sorted(chans)) or 'none'}. "
             f"Candidates: {len(cands)} raw, {already} already indexed (owned), "
             f"**{source_count} new source leads**, **{event_count} indexed-repo events**.", "",
             funnel_line(), "",
             ("**Status: DEGRADED** — " + "; ".join(degraded) + ". "
              "Read the diagnostics before trusting this ledger's coverage." if degraded else
              "**Status: NOT RUN** — fixture mode (`--channels none`); no channel was executed, so this ledger "
              "says nothing about coverage." if not chans else "**Status: all enumerated channels returned candidates.**"),
             "",
             "Known-positive regression (sources the method once missed; checked before the index dedupe): "
             + "; ".join(regress) + ".", "",
             *(["Proceedings volume denominators (publication-list counts, not recall; untitled links are "
                "tolerated up to " + f"{PROCEEDINGS_TITLE_SHORTFALL:.0%}" + " of a volume and their relevance is unknown): "
                + "; ".join(PROCEEDINGS_AUDIT) + ".", ""] if "venues" in chans and PROCEEDINGS_AUDIT else []),
             "Limits of this check: it matches titles only, so a work cut before metadata resolution "
             "(refs cap) or on a failed venue page cannot be named, only flagged as possibly truncated; "
             "a date-windowed channel cannot recover a source older than its window (out-of-window, not a miss). "
             "The CoALA mechanism-checklist control is a sweep-checklist test (§4.6 rows), not a channel test, "
             "and is not run here. Same-day ledgers must still be reconciled as a union with channel provenance "
             "before discovery is called closed.", "",
             "Triage source rows as INCLUDE (digest it), EXCLUDE (reason), or PENDING "
             "(what is missing). For indexed-repo events use UPDATE-DIGEST, "
             "NOTE-IN-REPOS or IGNORE with a reason. Mark every Decision cell "
             "on the batch branch; blank means the sweep is unfinished. A row marked EVIDENCE SIGNAL "
             "must be decided on its own title, never by a family-level rule. A row marked CONTROLLER LANE "
             "is governed by the survey skill's controller rule (25 Nov 2026): EXCLUDE only with a reason that "
             "names why it bears on no §4.6 row; a bulk or title-level EXCLUDE is a triage error. "
             "A row marked COMPILER LANE carries a compiler-specific term in its own title and a row marked "
             "ORG LANE names an organization the index already carries (discovery rule 3): on either, an "
             "EXCLUDE must name the indexed digest that owns the work or give a reason specific to this row. "
             "Reusing one reason across rows, or excluding by \"no term in the title\" when the title has one, "
             "is a triage error (the ASPLOS MLIR stencil and Sakana Fugu misses, 15–16 December 2026).", ""]
    band = reading_band([c for c in new if c["channel"] != "repoevent"])
    lines += ["## Top reading band ({} of {} source leads)".format(len(band), source_count), ""]
    if band:
        lines += ["Highest-scoring leads by `lead_score` in `scripts/discover.py`, with every point it awarded. "
                  "This is a reading order, not a decision: these rows are triaged in the tables below like any "
                  "other, and a row outside the band is not excluded by being outside it. The band exists because "
                  "a ledger of thousands of template PENDING rows was indistinguishable from an empty one "
                  "(maintainer, 15 December 2026).", "",
                  "| # | Score | Date | Candidate | Why it scored |", "|---|---|---|---|---|"]
        if len(band) < 10:
            lines += ["", f"Only {len(band)} leads scored above zero this run, so fewer qualify for the band "
                          "than its usual size; the rest of the queue is unranked."]
        for i, (c, score, reasons) in enumerate(band, 1):
            t = c["title"].replace("|", "/")
            lines.append(f"| {i} | {score} | {c['date'] or 'undated'} | [{t}]({c['url']}) | "
                         f"{'; '.join(reasons)} |")
    else:
        lines.append("No source lead scored above zero this run." if source_count
                     else "No source leads this run.")
    lines.append("")
    for ch in ("refs", "repoevent", "blog", "github", "pypi", "arxiv", "venue", "cites"):
        rows = by.get(ch, [])
        if not rows:
            continue
        heading = {"repoevent": "Events in indexed repositories",
                   "refs": "Foundational gaps: works our digests cite that the index lacks"}.get(ch, ch)
        lines += [f"## {heading} ({len(rows)})", ""]
        if ch == "repoevent":
            lines.append("Existing evidence-family updates only; decide UPDATE-DIGEST, "
                         "NOTE-IN-REPOS or IGNORE. These rows never count as new sources.")
            lines.append("")
        groups = [("", rows)]
        if ch == "refs":
            # ChatGPT 13:06: the foundational-gap table holds only works cited by two or more digests,
            # as documented; single-digest mechanism-term leads are a separate, labelled table.
            multi = [c for c in rows if c.get("n", 0) >= 2]
            single = [c for c in rows if c.get("n", 0) < 2]
            lines.append("No date window and no compiler-keyword filter. Each row in the first table is cited "
                         f"by two or more digests ({len(multi)} rows); INCLUDE as background, or EXCLUDE with "
                         "the reason it is outside scope.")
            lines.append("")
            groups = [("", multi)]
            if single:
                groups.append(("Single-digest leads (cited by one digest; admitted only because the title names "
                               f"an agent or optimizer mechanism; weaker signal than a foundational gap) ({len(single)})",
                               single))
        for sub, grp in groups:
            if sub:
                lines += [f"### {sub}", ""]
            if not grp:
                continue
            lines += ["| Date | Candidate | Why it surfaced | Decision |", "|---|---|---|---|"]
            for c in sorted(grp, key=lambda r: (r["date"], r["title"], r["url"]), reverse=True):
                t = c["title"].replace("|", "/")
                lines.append(f"| {c['date']} | [{t}]({c['url']}) | {controller_lane_mark(c)}"
                             f"{compiler_lane_mark(c)}{org_lane_mark(c)}{c['why']} | |")
            lines.append("")
    per = {}
    for c in cands:
        per[c["channel"]] = per.get(c["channel"], 0) + 1
    if args.recall_against:
        lines += recall_section(Path(args.recall_against).resolve(), cands, since)
    lines += ["## Channel diagnostics", "", f"Raw candidates per channel: {json.dumps(per)}", ""]
    lines += render_fetch_log("refs" in chans)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"wrote {out} ({len(new)} new candidates)")
    print(str(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
