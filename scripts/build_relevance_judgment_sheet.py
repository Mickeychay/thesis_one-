#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build relevance-judgment sheets for human social workers.

Purpose
-------
Chapter 1 §1.2 asks, as its first research question, how much H2L improves
retrieval quality, measured with nDCG@K, MAP and MRR. Chapter 4 §4.3 answers it.
Those metrics rest on `judge_relevance()`, which decides whether a document is
relevant by counting taxonomy keywords — the same lists that
`expand_query_with_problems()` injects into the query. The judge and the
contestant share a dictionary, so a system can score by retrieving documents
containing words it added itself. That is the circularity threat disclosed in
ch4 §4.3.1 and ch5 §5.4.2, and it is a measurement problem: it makes the reported
effect sizes unattributable, whatever the system's merits.

Fixing it needs relevance labels that do not come from those keyword lists. This
script produces the sheets three social workers fill in.

What the annotators are asked
-----------------------------
"Is this document about a problem that appears in this case?" — nothing more.

Not "could I act on this document", which an earlier version of the criteria
asked. That was wrong for this thesis: the system detects social problems in case
text and retrieves reference documents about them. It does not produce care plans
and does not decide what should be done next, so asking about actionability would
have measured a capability the work does not claim, and the labels would not have
answered the retrieval question they exist for. Under the corrected criteria a
bare code definition scores 2 when it names the case's problem precisely, even
though it prescribes no action.

Design decisions that matter for the result
-------------------------------------------
*Annotators never see any machine grade.* The keyword grade and the retrieval
score are recorded in the manifest, not in the sheets. Showing them would anchor
the judgment and destroy the independence the whole exercise depends on.

*Stratified, with weights recorded.* 90.4% of the pool is keyword-grade 0, so a
uniform sample would be almost entirely documents the keyword judge already calls
irrelevant and would say nothing about the boundary where it is contestable.
Sampling is stratified by keyword grade and the stratum weights are stored, so
both a per-stratum agreement and a weight-corrected pool-level estimate can be
reported. Reporting only the raw sample agreement would misstate both.

*Three annotators, three files, different row order.* Independent judgments are
what make the agreement statistic meaningful, so each annotator gets the same
pairs in a different order — that stops any order effect from being shared.

Three rather than two is deliberate. With two judges, disagreements have no
resolution short of the researcher adjudicating them, and the researcher knows
which outcome flatters the system. Those disagreements are by definition the
ambiguous pairs, i.e. exactly where that knowledge would bite. With three judges
the final label comes from a majority vote — an arithmetic rule, not a person — so
no single judge decides anything, and the researcher (who is one of the three)
holds one vote out of three and cannot tell which rows the others found
contestable. Fleiss' kappa is the correct statistic for three or more raters;
pairwise Cohen's kappa is also reported because it reveals an outlier rater that a
single group figure would hide.

*Full document text, not the preview.* `doc_details.text_preview` is truncated to
100 characters, which is not enough to judge relevance. The text is pulled from
the metadata store instead.

*Repeated pairs for intra-annotator consistency.* A few pairs appear twice in each
sheet. If someone's two answers for the same pair disagree often, their labels are
noisy and that has to be known before the labels are used. The instructions say
this is happening — hiding it is not necessary and being straight about it costs
nothing, since nobody remembers a specific row 80 rows later.

Output
------
    human_evaluation/relevance_judgment/
        INSTRUCTIONS.md          plain-Thai guide (no code, no jargon)
        judgment_sheet_A.csv     annotator A (opens in Excel / Numbers / Sheets)
        judgment_sheet_B.csv     annotator B, same pairs in different order
        judgment_sheet_C.csv     annotator C, same pairs in a third order
        _sample_manifest.json    strata, weights, hidden machine grades — for the
                                 researcher's analysis only, NOT for annotators

Usage
-----
    python scripts/build_relevance_judgment_sheet.py
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Excel on Windows and macOS needs a BOM to detect UTF-8, otherwise Thai text
# arrives as mojibake and the annotator cannot read anything.
CSV_ENCODING = "utf-8-sig"

DEFAULT_OUTPUT_DIR = ROOT / "human_evaluation" / "relevance_judgment"

# One sheet per annotator. Three rather than two so the final label can come from
# a majority vote — an arithmetic rule — instead of the researcher adjudicating
# the disagreements, which are exactly the ambiguous pairs.
ANNOTATORS = ("A", "B", "C")

# Sampling plan. Keys are keyword grades; values are how many pairs to draw.
# Deliberately over-samples the rare strata — that is where the keyword judge's
# decisions are contestable and where agreement is informative.
#
# Reduced from 90/55/55 (200 pairs) to 45/28/27 (100 pairs) because 200 pairs is
# ~83 minutes per annotator and three social workers could not commit that. The
# precision cost is small and worth stating: at an assumed true agreement of 0.75,
# the 95% CI on the agreement estimate widens from ±6.0 to ±8.5 points. That still
# supports reporting Fleiss' kappa with a stated interval, which is what the
# labels are for. Going below ~60 pairs was rejected: the interval reaches ±11 and
# the figure stops being able to answer "are these labels reliable?", which would
# spend the annotators' time for nothing.
#
# Stratum proportions are held at roughly 45/28/27 rather than following the pool
# (90.4% / 5.6% / 4.0%), so the rare grades stay over-sampled and the boundary the
# keyword judge gets wrong is still observable. Weights recorded in the manifest
# correct for this when estimating pool-level agreement.
STRATUM_PLAN = {0: 45, 1: 28, 2: 27}

# Pairs repeated within a sheet to measure intra-annotator consistency. Kept at 5
# even though the sample halved: fewer than this and a single inconsistent answer
# swings the rate from 0.8 to 0.6, which is too coarse to act on.
REPEAT_COUNT = 5

# Longest document cell shown to an annotator. The chunks run to 1,999 characters
# and the median cell was 1,213 — long enough that it gets skimmed rather than
# read, and a skimmed judgment is noise. This trims on a line boundary and says
# so in the cell, rather than silently truncating mid-sentence.
READABLE_CHAR_LIMIT = 900

# Longest single line shown before it is split further. Cleaning the markup was not
# enough: annotators reported the text still hard to follow, and the measurement
# agreed — 56 of 205 rows rendered as one unbroken block, and the longest single
# line ran to 900 characters. Thai has no inter-word spaces, so a long line has no
# visual foothold at all. Lines are split at sentence-ish boundaries below this
# length.
READABLE_LINE_LIMIT = 160

# Characters of lead-in taken from the previous chunk. Enough to finish the
# sentence the fragment starts in, short enough that nobody mistakes it for the
# retrieved document.
LEAD_IN_CHAR_LIMIT = 200

# Markers that end a clause in these documents. Thai text here rarely uses full
# stops, so the reliable boundaries are enumerators ("1)", "(2)", "ก."), dashes
# used as list bullets, and the colon that introduces a list.
CLAUSE_BOUNDARY = re.compile(
    r"(?<=[:：])\s+"                     # after a colon introducing a list
    r"|\s+(?=\(?\d{1,2}\s*[\).])"        # before "1)" / "(2)" / "3."
    r"|\s+(?=[ก-ฮ]\s*[\).])"             # before "ก)" / "ข."
    r"|\s+-\s+"                          # a dash used as a list separator
    r"|(?<=[.!?])\s+"                    # after western punctuation
)

# Fallback boundaries for running prose, which is where the worst lines came from:
# a 750-character paragraph with no enumerator or dash anywhere. These are Thai
# discourse connectives that reliably begin a new clause, so breaking before them
# gives the eye a foothold without cutting a word. Applied only when a line is
# still over the limit after CLAUSE_BOUNDARY, so structured text keeps its own
# shape.
PROSE_BOUNDARY = re.compile(
    r"\s+(?="
    r"โดย|เพื่อ|ซึ่ง|ทั้งนี้|นอกจากนี้|อย่างไรก็ตาม|ดังนั้น|จึง|"
    r"รวมถึง|ในกรณี|กรณี|หากพบ|เมื่อ|ก่อน|หลังจาก|ระหว่าง|"
    r"การประเมิน|การวางแผน|การติดตาม|ข้อมูลที่ได้|ผลลัพธ์"
    r")"
)

# A chunk that opens with one of these is continuing a sentence cut off by the
# chunker, so the reader is dropped mid-thought. Flagged rather than hidden: the
# annotator needs to know the fragment is not the start of a section.
CONTINUATION_OPENERS = (
    "และ", "หรือ", "แต่", "ที่", "ซึ่ง", "โดย", "เช่น", "กับ", "ใน", "จาก",
    "เพื่อ", "ให้", "รวมถึง", "ตาม", "ทั้งนี้", "จึง", "แล้ว",
)

# Corpus filenames carry compression suffixes; these read as document titles.
SOURCE_LABEL_CLEANUP = (
    ("_compressed_compressed_typhoon.txt", ""),
    ("_compressed_typhoon.txt", ""),
    ("_typhoon.txt", ""),
    (".txt", ""),
    ("พรบ_", "พ.ร.บ. "),
    ("_", " "),
)

# Deterministic sample so the sheets can be rebuilt identically if lost.
RANDOM_SEED = 20260910


def _load_pool() -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], Dict[str, Any], Dict[str, str]]:
    """Collect every (case, chunk) pair any strategy retrieved, plus lookups.

    Pooling — judging only what some system actually returned — is the standard
    TREC approach. Judging all 896 chunks against all 101 cases would be 90,496
    pairs, which is not feasible by hand.
    """
    artifact = json.loads(
        (ROOT / "evaluation_results/proper_eval_latest_cases.json").read_text(encoding="utf-8")
    )
    cases = {
        case["case_id"]: case
        for case in json.loads(
            (ROOT / "data/expanded_ground_truth.json").read_text(encoding="utf-8")
        )["cases"]
    }
    metadata = json.loads(
        (ROOT / "data/vector_db_lancedb/metadata.json").read_text(encoding="utf-8")
    )
    chunk_text = {
        entry["chunk_id"]: (entry.get("text") or entry.get("content") or "")
        for entry in metadata
        if entry.get("chunk_id")
    }
    chunk_source = {
        entry["chunk_id"]: (entry.get("source_document") or "").strip()
        for entry in metadata
        if entry.get("chunk_id")
    }

    # Lead-in text from the preceding chunk of the same document.
    #
    # The chunker cuts on length, not on sentence or section boundaries: 514 of
    # 896 chunks are under 300 characters and the median is 240, so an annotator
    # is often shown two lines lifted from the middle of a page with no heading.
    # One sheet row opened "ยอมรับ มีการรังเกียจหรืออับอายสังคม..." — the sentence
    # begins in the previous chunk, and without it the reader cannot tell what is
    # being accepted or by whom.
    #
    # The tail of the previous chunk is supplied as clearly-labelled lead-in so the
    # fragment can be placed. It is kept visually separate from the retrieved text
    # and never counted as part of it: the judgment must be about what the system
    # actually returned, so blending the two would corrupt the label.
    chunk_lead_in: Dict[str, str] = {}
    by_document: Dict[str, List[Dict[str, Any]]] = {}
    for entry in metadata:
        if entry.get("chunk_id"):
            by_document.setdefault((entry.get("source_document") or "").strip(), []).append(entry)
    for entries in by_document.values():
        ordered = sorted(entries, key=lambda e: int(e.get("chunk_index") or 0))
        for position, entry in enumerate(ordered):
            if position == 0:
                continue
            previous = ordered[position - 1].get("text") or ordered[position - 1].get("content") or ""
            if previous:
                chunk_lead_in[entry["chunk_id"]] = previous[-LEAD_IN_CHAR_LIMIT:]

    pool: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for strategy, rows in artifact["per_strategy"].items():
        for row in rows:
            case_id = row.get("case_id")
            for rank, doc in enumerate(row.get("doc_details") or [], start=1):
                chunk_id = doc.get("chunk_id")
                key = (case_id, chunk_id)
                if key not in pool:
                    pool[key] = {
                        "case_id": case_id,
                        "chunk_id": chunk_id,
                        # Recorded for analysis, never shown to the annotator.
                        "keyword_grade": int(doc.get("relevance_grade", 0)),
                        "best_rank": rank,
                        "strategies": set(),
                    }
                pool[key]["strategies"].add(strategy)
                pool[key]["best_rank"] = min(pool[key]["best_rank"], rank)

    return pool, cases, {
        "text": chunk_text,
        "source": chunk_source,
        "lead_in": chunk_lead_in,
    }


def _draw_sample(pool: Dict[Tuple[str, str], Dict[str, Any]], plan: Dict[int, int]):
    """Stratified draw by keyword grade, returning rows plus stratum weights."""
    rng = random.Random(RANDOM_SEED)
    by_stratum: Dict[int, List[Tuple[str, str]]] = {}
    for key, entry in pool.items():
        by_stratum.setdefault(entry["keyword_grade"], []).append(key)

    selected: List[Tuple[str, str]] = []
    weights: Dict[str, Dict[str, Any]] = {}
    for grade, wanted in sorted(plan.items()):
        available = sorted(by_stratum.get(grade, []))
        take = min(wanted, len(available))
        drawn = rng.sample(available, take) if take else []
        selected.extend(drawn)
        weights[str(grade)] = {
            "pool_size": len(available),
            "pool_share": round(len(available) / len(pool), 6) if pool else 0.0,
            "sampled": take,
            # Each sampled pair in this stratum represents this many pool pairs,
            # which is what turns a stratified sample into a pool-level estimate.
            "weight_per_sampled_pair": round(len(available) / take, 4) if take else None,
        }
    return selected, weights


def _readable_source(raw: str) -> str:
    """Turn a corpus filename into a document title a reader recognises.

    The annotator needs to know whether they are looking at a statute or a
    practice manual — it changes what "actionable" means. The raw value is a
    filename with pipeline suffixes attached.
    """
    label = (raw or "").strip()
    for needle, replacement in SOURCE_LABEL_CLEANUP:
        label = label.replace(needle, replacement)
    return " ".join(label.split())


def _split_long_line(line: str) -> List[str]:
    """Break an over-long line at clause boundaries, never mid-word.

    Thai has no inter-word spaces, so a 900-character line offers the eye no
    foothold. Splitting on enumerators and list dashes follows how these documents
    are actually written, rather than chopping at a fixed width.
    """
    if len(line) <= READABLE_LINE_LIMIT:
        return [line]

    pieces = [piece.strip() for piece in CLAUSE_BOUNDARY.split(line) if piece and piece.strip()]
    if not pieces:
        return [line]

    # Re-join pieces that are too short to stand alone, so the result is not a
    # list of fragments.
    merged: List[str] = []
    for piece in pieces:
        if merged and len(merged[-1]) + len(piece) + 1 <= READABLE_LINE_LIMIT:
            merged[-1] = f"{merged[-1]} {piece}"
        else:
            merged.append(piece)

    # Anything still over the limit is running prose with no enumerator or dash.
    # Fall back to Thai discourse connectives; leave the line whole if even those
    # are absent, because cutting at a fixed width would split a Thai word.
    result: List[str] = []
    for line in merged:
        if len(line) <= READABLE_LINE_LIMIT:
            result.append(line)
            continue
        prose_pieces = [p.strip() for p in PROSE_BOUNDARY.split(line) if p and p.strip()]
        if len(prose_pieces) <= 1:
            result.append(line)
            continue
        for piece in prose_pieces:
            if result and result[-1] is not line and len(result[-1]) + len(piece) + 1 <= READABLE_LINE_LIMIT:
                result[-1] = f"{result[-1]} {piece}"
            else:
                result.append(piece)
    return result


def _readable_document(raw: str) -> str:
    """Render a corpus chunk so a social worker can actually read it.

    The chunks are markdown extracted from Thai government PDFs, and a naive
    whitespace collapse — which is what this script did first — turns a markdown
    table into a single line of pipes. Measured on the 205-row sheet: 8,438 pipe
    characters, 109 of 205 rows carrying a collapsed table, median cell length
    1,213 characters. Row 27 read:

        | เลข | จำนวน | | --- | --- | | ๒๐๒ | ๑ | | ๒๐๓ | ๒ | | ๒๐๔ | ๑ | ...

    An annotator cannot judge relevance from that, and a judgment made from
    unreadable text measures legibility, not relevance — which would quietly
    corrupt the labels this whole exercise exists to produce.

    So tables are rewritten as readable lines, markdown decoration is dropped, and
    the result is kept short enough to read in a spreadsheet cell. Content is
    never paraphrased or summarised: only layout characters are removed and rows
    are re-joined, so the annotator still sees the document's own words.
    """
    if not raw:
        return ""

    # HTML tables appear alongside markdown ones in the extracted text. Convert
    # them to the same line-per-row shape before anything else, so a chunk that
    # mixes both formats reads consistently. Cell boundaries become separators;
    # row boundaries become line breaks.
    text_source = raw
    if "<" in text_source:
        text_source = re.sub(r"(?i)</\s*tr\s*>", "\n", text_source)
        text_source = re.sub(r"(?i)</\s*(?:td|th)\s*>", " | ", text_source)
        text_source = re.sub(r"(?i)<\s*br\s*/?\s*>", "\n", text_source)
        text_source = re.sub(r"(?i)</?\s*(?:table|thead|tbody|tr|td|th|p|div|span|b|i|em|strong|ul|ol|li)[^>]*>", " ", text_source)
        # Anything else angle-bracketed is markup noise, not content.
        text_source = re.sub(r"<[^>]{0,80}>", " ", text_source)

    lines: List[str] = []
    for chunk in text_source.replace("\r", "\n").split("\n"):
        # Table rows arrive both as real lines and as pipes run together on one
        # line, so split on the pipe pattern rather than trusting newlines.
        for piece in re.split(r"\|\s*\|", chunk):
            text = piece.strip()
            if not text:
                continue
            # A separator row (---|---) carries no information for a reader.
            if re.fullmatch(r"[\s|:\-–—]+", text):
                continue
            # Turn a table row into "cell — cell", which reads as a phrase.
            if "|" in text:
                cells = [cell.strip() for cell in text.split("|")]
                cells = [cell for cell in cells if cell and not re.fullmatch(r"[\-–—:]+", cell)]
                if not cells:
                    continue
                text = " — ".join(cells)
            # Strip markdown decoration; keep the words. Headings appear both at
            # the start of a line and run together mid-line ("...เอกชน #### 4)
            # การวางแผน"), so split on a mid-line heading marker rather than only
            # stripping a leading one — otherwise the hashes survive and two
            # sections read as one sentence.
            text = re.sub(r"^#{1,6}\s*", "", text)
            text = re.sub(r"\s#{1,6}\s*", "\n", text)
            text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)  # bold/italic
            # Unpaired emphasis markers survive the pass above; the extraction
            # leaves them when a bold span crosses a chunk boundary.
            text = text.replace("**", "")
            text = re.sub(r"`+", "", text)                   # code ticks
            text = re.sub(r"^\s*[>\\]+\s*", "", text)        # quotes, stray escapes
            text = re.sub(r"\\([)\].])", r"\1", text)        # escaped punctuation
            # LaTeX fragments appear in the source PDFs ("ADL $\ge 12$"); render
            # the comparison operators as symbols a reader recognises.
            text = re.sub(r"\$\s*\\?ge\s*", "≥ ", text)
            text = re.sub(r"\$\s*\\?le\s*", "≤ ", text)
            text = text.replace("$", "")
            text = re.sub(r"^\s*[-*+]\s+", "", text)         # bullet markers
            # A mid-line heading split may have produced several lines.
            for part in text.split("\n"):
                part = re.sub(r"\s+", " ", part).strip(" -–—")
                if part:
                    lines.append(part)

    # Deduplicate consecutive repeats; the extraction often doubles a heading.
    deduped: List[str] = []
    for line in lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)

    # Break over-long lines at clause boundaries. Cleaning markup alone left 56 of
    # 205 rows as a single unbroken block and one line at 900 characters, which is
    # what the annotators were reporting as unreadable.
    split_lines: List[str] = []
    for line in deduped:
        split_lines.extend(_split_long_line(line))
    deduped = split_lines

    # If the chunk opens mid-sentence — the chunker cuts on length, not on sentence
    # boundaries — say so. Otherwise the reader assumes they are seeing the start of
    # a section and cannot tell why it makes no sense.
    prefix_note = ""
    if deduped and deduped[0].startswith(CONTINUATION_OPENERS):
        prefix_note = "(ข้อความเริ่มกลางประโยค — ต่อจากส่วนก่อนหน้าในเอกสารเดียวกัน)\n"

    # Bullet each line so the cell reads as a list, not a wall of text. Excel
    # shows newlines inside a quoted CSV cell once wrap is on, and the
    # instructions tell the annotator to enable it.
    body = "\n".join(f"• {line}" for line in deduped)

    # Cap the length. A 2,000-character cell is not read, it is skimmed, and a
    # skimmed judgment is noise. Cut on a line boundary so no sentence is left
    # half-finished, and say plainly that there is more.
    if len(body) > READABLE_CHAR_LIMIT:
        kept: List[str] = []
        used = 0
        for line in deduped:
            entry = f"• {line}"
            if used + len(entry) + 1 > READABLE_CHAR_LIMIT:
                break
            kept.append(entry)
            used += len(entry) + 1
        if not kept:  # a single very long line
            kept = [f"• {deduped[0][:READABLE_CHAR_LIMIT]}"]
        body = "\n".join(kept) + "\n… (เอกสารยังมีต่อ — ตัดมาแสดงเท่าที่จำเป็นต่อการตัดสิน)"

    return prefix_note + body


def _mostly_duplicates(lead_in: str, document: str) -> bool:
    """True when lead-in adds nothing the document does not already say.

    The chunker emits overlapping windows, so the tail of the previous chunk is
    frequently the opening of this one. Comparison ignores whitespace and bullet
    marks, and looks only at the document's opening — that is where an overlap
    would land.
    """
    left = "".join(lead_in.replace("•", "").split())
    right = "".join(document.replace("•", "").split())
    if not left or not right:
        return False
    window = right[: len(left) + 80]
    return difflib.SequenceMatcher(None, left, window).ratio() > 0.55


def _trim_to_word_start(text: str) -> str:
    """Drop a partial word at the start of lead-in taken mid-stream.

    The tail is cut by character count, so it can begin inside a Thai word
    ("• าอิจฉาบุตร"). Thai has no spaces to align on, so the fix is to start at the
    first token that follows a space or a bullet — losing a few characters of
    context is better than opening on a fragment that reads as a typo.
    """
    stripped = text.lstrip("• \n")
    if not stripped:
        return text
    first_break = re.search(r"[\s•]", stripped)
    if not first_break:
        return text
    # Only trim when the leading token looks like a fragment: short and not a word
    # the reader would recognise as a start.
    head = stripped[: first_break.start()]
    if len(head) <= 12 and not re.match(r"^(การ|ความ|ผู้|ปัญหา|นัก|และ|หรือ|เช่น|โดย|\d)", head):
        return stripped[first_break.start():].lstrip()
    return text


def _document_kind(rendered: str) -> str:
    """Label what sort of text this is, so the reader knows what they are judging.

    27% of the sampled rows are taxonomy code listings — "0204 — เพศสัมพันธ์ใน
    สายเลือดเดียวกัน", one line per code. They are only 3% of the corpus, so
    retrieval over-selects them nine-fold, which is exactly the keyword-overlap
    effect these judgments exist to measure. They must therefore stay in the
    sample. But an annotator asked "can I act on this?" needs to know they are
    looking at an index rather than guidance, or they will read 900 characters
    before working out that the question does not apply.

    Naming the type up front is not a hint about relevance: a code listing can be
    highly relevant (it names the client's problem) or useless, and the annotator
    still decides.
    """
    lines = [line.lstrip("• ").strip() for line in rendered.splitlines() if line.strip()]
    if not lines:
        return ""

    coded = sum(1 for line in lines if re.match(r"^\d{2,4}\s*—", line))
    if coded >= max(2, len(lines) * 0.4):
        return "ตารางรหัสปัญหา (รายการรหัสและชื่อปัญหา)"

    scaled = sum(1 for line in lines if re.match(r"^\d\)\s*(น้อย|มาก|ปานกลาง)", line))
    if scaled >= 2:
        return "แบบประเมิน / มาตรวัดระดับคะแนน"

    if len(re.findall(r"[A-Za-z]{4,}", rendered)) > 8:
        return "ข้อความภาษาอังกฤษ / แบบฟอร์ม"

    return "เนื้อความแนวทางปฏิบัติ"


def _sheet_rows(
    selected: List[Tuple[str, str]],
    cases: Dict[str, Any],
    lookups: Dict[str, Dict[str, str]],
) -> List[Dict[str, str]]:
    """One row per pair, with everything an annotator needs and nothing else.

    Deliberately does not take the pool: the pool carries the keyword grade and
    retrieval rank, and a sheet must not contain either.
    """
    rows = []
    for index, key in enumerate(selected, start=1):
        case_id, chunk_id = key
        case = cases.get(case_id, {})
        document = _readable_document(lookups["text"].get(chunk_id) or "")
        narrative = " ".join((case.get("case_description") or "").split())
        # Lead-in wherever the previous chunk exists.
        #
        # An earlier version supplied it only when the fragment opened with a known
        # Thai connective, which caught 24 of 205 rows and missed the case the
        # annotators actually complained about: a row opening "ยอมรับ มีการรังเกียจ
        # หรืออับอายสังคม..." — the verb belongs to a sentence that ends in the
        # previous chunk, but "ยอมรับ" is not a connective so the check passed it.
        #
        # Measuring properly: 327 of 896 chunks (36%) do not begin with a heading,
        # an enumerator or a clear noun phrase. Rather than grow the keyword list
        # and keep missing cases, lead-in is now attached whenever a predecessor
        # exists. It sits in its own labelled column, so more of it costs the reader
        # nothing and never blurs into the retrieved text.
        lead_in = ""
        tail = lookups.get("lead_in", {}).get(chunk_id, "")
        if tail:
            lead_in = _readable_document(_trim_to_word_start(tail))
            # Chunks overlap, so the tail of the predecessor is often the opening of
            # this chunk repeated. Measured: 56 of 205 rows. Showing it doubles the
            # reading load and gives the annotator nothing, so drop it when it is
            # largely the same text.
            if lead_in and _mostly_duplicates(lead_in, document):
                lead_in = ""
        rows.append(
            {
                "ลำดับ": str(index),
                "รหัสอ้างอิง": f"{case_id}::{chunk_id}",
                "เคส (สถานการณ์ผู้รับบริการ)": narrative,
                "ประเภทของเอกสาร": _document_kind(document),
                "เอกสารที่ระบบค้นมาให้": document,
                "แหล่งที่มาของเอกสาร": _readable_source(lookups["source"].get(chunk_id, "")),
                # Deliberately the last content column: it is background, not the
                # thing being judged, and the header says so.
                "ข้อความก่อนหน้าในเอกสารเดียวกัน (บริบท — ไม่ใช่ส่วนที่ระบบค้นมา)": lead_in,
                "คะแนนของคุณ (0/1/2)": "",
                "หมายเหตุ (ไม่บังคับ)": "",
            }
        )
    return rows


def _write_sheet(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding=CSV_ENCODING, newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


INSTRUCTIONS = """# คู่มือการให้คะแนนความเกี่ยวข้องของเอกสาร

> เอกสารนี้เขียนสำหรับนักสังคมสงเคราะห์ผู้ให้คะแนน ไม่ต้องมีความรู้ด้านโปรแกรม

## 1. เรากำลังทำอะไร และทำไม

งานวิจัยนี้พัฒนาระบบที่อ่านข้อความบันทึกเคส แล้ว **ค้นหาเอกสารระเบียบ/แนวปฏิบัติ**
ที่นักสังคมสงเคราะห์ควรอ่านเพื่อจัดการเคสนั้น

ปัญหาที่พบคือ ที่ผ่านมา **ระบบเป็นคนตรวจงานตัวเอง** — โปรแกรมตัดสินว่า "เอกสารนี้เกี่ยวข้อง"
โดยการนับว่าเอกสารมีคำตรงกับคำในบัญชีรหัสปัญหาหรือไม่ ซึ่งเป็นบัญชีคำชุดเดียวกับที่ระบบ
ใช้ในการค้นหา จึงเท่ากับ **ระบบได้คะแนนจากการหาเจอคำที่ตัวเองใส่เข้าไป** ไม่ใช่จากการ
ตอบโจทย์ของเคสได้จริง

**สิ่งที่ต้องการจากท่าน**: คำตัดสินจากวิชาชีพว่าเอกสารนั้นช่วยจัดการเคสได้จริงหรือไม่
โดยไม่สนใจว่ามีคำตรงกันหรือไม่

## 2. ท่านต้องทำอะไร

เปิดไฟล์ที่ได้รับ (`judgment_sheet_A.csv`, `judgment_sheet_B.csv` หรือ `judgment_sheet_C.csv`)
ด้วย **Excel, Numbers หรือ Google Sheets** จะเห็นตารางที่แต่ละแถวมี:

| ช่อง | ความหมาย |
|:---|:---|
| เคส (สถานการณ์ผู้รับบริการ) | ข้อความบันทึกเคส |
| **ประเภทของเอกสาร** | บอกว่าข้อความที่ระบบค้นมาเป็นชนิดใด (ดูหัวข้อ 2.1) |
| **เอกสารที่ระบบค้นมาให้** | **เนื้อหาที่ต้องให้คะแนน** |
| แหล่งที่มาของเอกสาร | ชื่อเอกสารต้นทาง (พ.ร.บ. หรือคู่มือปฏิบัติงาน) |
| ข้อความก่อนหน้าในเอกสารเดียวกัน | บริบทช่วยอ่าน — **ไม่ใช่ส่วนที่ต้องให้คะแนน** (ดูหัวข้อ 2.2) |
| **คะแนนของคุณ (0/1/2)** | **ช่องที่ท่านต้องกรอก** |
| หมายเหตุ (ไม่บังคับ) | เขียนได้ถ้าลังเลหรืออยากอธิบายเหตุผล |

กรอกเฉพาะช่อง **คะแนนของคุณ** ด้วยเลข `0`, `1` หรือ `2` แล้วบันทึกไฟล์ไว้ที่เดิม

### 2.1 ช่อง "ประเภทของเอกสาร" — อ่านก่อนเสมอ

เอกสารในคลังมีหลายชนิด ช่องนี้บอกล่วงหน้าว่ากำลังดูข้อความชนิดใด เพื่อให้ท่าน
ไม่ต้องอ่านทั้งย่อหน้าก่อนจะรู้:

| ป้ายที่เห็น | หมายถึง | ควรพิจารณาอย่างไร |
|:---|:---|:---|
| เนื้อความแนวทางปฏิบัติ | ข้อความบรรยายขั้นตอน สิทธิ หรือแนวทาง | ถามว่าพูดถึงปัญหาเดียวกับเคสหรือไม่ |
| ตารางรหัสปัญหา | รายการรหัสและชื่อปัญหา | **ได้ 2 ได้** ถ้ารหัสในตารางตรงกับปัญหาของเคสอย่างเจาะจง — ไม่ต้องบอกวิธีทำงาน |
| แบบประเมิน / มาตรวัดระดับคะแนน | ตารางให้คะแนน 1–5 ของแบบประเมิน | ถามว่าแบบประเมินนี้ประเมินปัญหาเดียวกับที่เคสมีหรือไม่ |
| ข้อความภาษาอังกฤษ / แบบฟอร์ม | ข้อความปนภาษาอังกฤษหรือเป็นแบบฟอร์มเปล่า | ถ้าอ่านไม่ได้ความจนบอกไม่ได้ว่าพูดถึงปัญหาอะไร ให้ 0 และเขียนหมายเหตุ |

ป้ายนี้**ไม่ได้บอกว่าเอกสารเกี่ยวข้องหรือไม่** — บอกแค่ว่าเป็นข้อความชนิดใด ท่านยังเป็นผู้ตัดสิน

### 2.2 ช่อง "ข้อความก่อนหน้า" — ใช้ช่วยอ่าน ไม่ใช่สิ่งที่ให้คะแนน

เอกสารในคลังถูกตัดเป็นชิ้นตามความยาว **ไม่ได้ตัดตามขอบประโยคหรือหัวข้อ** ชิ้นที่ท่านเห็น
จึงมักเริ่มกลางเรื่อง (ความยาวกลางอยู่ที่ราว 240 อักขระ) ช่องนี้แสดงข้อความ**ก่อนหน้า**
ในเอกสารฉบับเดียวกัน เพื่อให้ท่านรู้ว่าชิ้นนั้นอยู่ในหัวข้ออะไร

**สำคัญ**: ให้คะแนนจากช่อง "เอกสารที่ระบบค้นมาให้" เท่านั้น ระบบไม่ได้ค้นข้อความในช่องบริบทมาให้
ถ้าให้คะแนนรวมบริบทเข้าไป ผลการวิจัยจะวัดสิ่งที่ระบบไม่ได้ทำ

บางแถวไม่มีบริบทแสดง เพราะเป็นชิ้นแรกของเอกสาร หรือบริบทซ้ำกับเนื้อหาที่เห็นอยู่แล้ว

### ตั้งค่าให้อ่านง่ายก่อนเริ่ม (ใช้เวลาไม่ถึงหนึ่งนาที)

ช่องเอกสารมีหลายบรรทัด ถ้าไม่เปิดการตัดคำจะเห็นแค่บรรทัดแรกบรรทัดเดียว:

| โปรแกรม | วิธีเปิดการตัดคำ |
|:---|:---|
| **Excel** | เลือกคอลัมน์ "เอกสารที่ระบบค้นมาให้" → แท็บ Home → กด **Wrap Text** → ลากขยายความกว้างคอลัมน์ |
| **Numbers** (Mac) | เลือกคอลัมน์ → Format → Cell → ติ๊ก **Wrap text in cell** |
| **Google Sheets** | เลือกคอลัมน์ → Format → Wrapping → **Wrap** |

แนะนำให้ขยายความกว้างคอลัมน์เอกสารให้กว้างที่สุดเท่าที่หน้าจอรับได้ และขยายความสูงของแถว
จะช่วยให้อ่านได้ต่อเนื่องโดยไม่ต้องเลื่อน

**เนื้อหาในช่องเอกสารถูกจัดรูปแบบใหม่เพื่อให้อ่านง่ายขึ้น** — เอกสารต้นฉบับเป็นไฟล์ที่สกัดจาก PDF
ราชการ จึงมีตารางและสัญลักษณ์จัดหน้า (`|`, `---`, `#`, แท็ก HTML) ปนอยู่จำนวนมาก
ระบบได้จัดรูปแบบใหม่โดย**แปลงแถวตารางเป็นบรรทัดที่อ่านได้ และลบสัญลักษณ์จัดหน้าออก**
โดย**ไม่แก้ถ้อยคำหรือสรุปย่อเนื้อหาใด ๆ** ท่านจึงยังเห็นถ้อยคำของเอกสารตามต้นฉบับ
แต่ละบรรทัดขึ้นต้นด้วย `•`

หากเอกสารต้นฉบับยาวมาก จะแสดงเฉพาะส่วนต้นและมีข้อความ
`… (เอกสารต้นฉบับยาวกว่านี้ — ตัดมาบางส่วน)` กำกับไว้ท้ายช่อง กรณีนี้**ให้คะแนนจากส่วนที่เห็น**
ตามปกติ ไม่ต้องพยายามคาดเดาส่วนที่ไม่ได้แสดง

## 3. เกณฑ์การให้คะแนน

**สิ่งที่งานวิจัยนี้ทำ**: ระบบอ่านบันทึกเคสแล้วระบุว่า**มีปัญหาทางสังคมสงเคราะห์ใดบ้าง**
จากนั้นใช้รหัสปัญหาที่ระบุได้ไปค้นเอกสารอ้างอิงที่เกี่ยวกับปัญหาเหล่านั้น
**ระบบไม่ได้ทำแผนการรักษาหรือแผนช่วยเหลือ** และไม่ได้ตัดสินว่าควรดำเนินการอย่างไรต่อ

ดังนั้นคำถามที่ใช้ตัดสินคือ:

> **"เอกสารฉบับนี้เกี่ยวข้องกับปัญหาที่ปรากฏในเคสนี้หรือไม่"**

**ไม่ใช่** "เอกสารนี้ช่วยให้ฉันทำงานต่อได้หรือไม่" — เพราะการตัดสินว่าจะช่วยเหลืออย่างไร
เป็นวิจารณญาณของนักสังคมสงเคราะห์ ไม่ใช่สิ่งที่ระบบนี้ทำ

| คะแนน | ความหมาย | ลักษณะที่พบ |
|:---:|:---|:---|
| **2** | **เกี่ยวข้องตรงประเด็น** | เอกสารพูดถึง**ปัญหาเดียวกับที่ปรากฏในเคส** อย่างเจาะจง เช่น เคสมีปัญหาผู้ป่วยระยะท้ายไร้ญาติ และเอกสารพูดถึงการดูแลผู้ป่วยระยะท้ายโดยตรง |
| **1** | **เกี่ยวข้องบางส่วน** | เอกสารพูดถึงปัญหาที่**ใกล้เคียงหรือคาบเกี่ยว** กับเคส แต่ไม่ตรงประเด็นหลัก เช่น เคสมีปัญหาการดูแลระยะท้าย แต่เอกสารพูดถึงสวัสดิการผู้สูงอายุทั่วไป |
| **0** | **ไม่เกี่ยวข้อง** | เอกสารพูดถึงปัญหาคนละเรื่องกับเคส **แม้จะมีคำที่ดูคล้ายกันก็ให้ 0** |

### หลักที่ต้องยึด

1. **ตัดสินจากความตรงกันของ "ปัญหา" ไม่ใช่ความตรงกันของ "คำ"**
   เอกสารอาจมีคำว่า "ผู้สูงอายุ" ตรงกับเคส แต่ถ้าพูดถึงปัญหาคนละเรื่อง ให้ `0`
   นี่เป็นหัวใจของงานวิจัย — เราต้องการทราบว่าระบบค้นเจอเอกสารที่ตรงปัญหาจริง
   หรือเพียงค้นเจอเอกสารที่มีคำเหมือนกัน

2. **ไม่ต้องพิจารณาว่านำไปใช้ปฏิบัติได้หรือไม่**
   เอกสารที่เป็นเพียงคำนิยามของปัญหา หรือรายการรหัสปัญหา ก็ได้ `2` ได้
   ถ้ามันพูดถึงปัญหาเดียวกับเคสอย่างเจาะจง — ไม่จำเป็นต้องบอกขั้นตอนการช่วยเหลือ

3. **เอกสารไม่จำเป็นต้องครอบคลุมทุกปัญหาในเคส**
   ถ้าเคสมีสามปัญหาและเอกสารพูดถึงหนึ่งปัญหาอย่างตรงประเด็น ก็ให้ `2` ได้

4. **ถ้าลังเลระหว่าง 1 กับ 2** ให้ถามว่า *"เอกสารนี้พูดถึงปัญหาหลักของเคสโดยตรงไหม"*
   - ตรงประเด็นหลัก → `2`
   - เกี่ยวแต่เป็นประเด็นรอบข้าง → `1`

5. **ถ้าลังเลระหว่าง 0 กับ 1** ให้ถามว่า *"ปัญหาในเอกสารกับปัญหาในเคส เป็นเรื่องเดียวกันไหม"*
   - เกี่ยวข้องกัน → `1`
   - คนละเรื่อง (คำคล้ายแต่ปัญหาต่างกัน) → `0`

6. **เอกสารบางฉบับเป็นตารางหรือข้อความที่ตัดมาไม่สมบูรณ์** ให้ตัดสินจากเท่าที่อ่านได้
   ถ้าอ่านไม่รู้เรื่องเลยจนตัดสินไม่ได้ ให้ `0` และเขียนหมายเหตุว่า "ข้อความไม่สมบูรณ์"

### ตัวอย่างการตัดสิน

**เคส**: "ชายอายุ 70 ปี ติดเตียงจากมะเร็งตับระยะสุดท้าย ไม่มีญาติ ค้างโรงพยาบาล
ต้องการการดูแลแบบประคับประคอง"

**ปัญหาที่ปรากฏในเคส**: ผู้ป่วยระยะท้าย · ไร้ผู้ดูแล/ไม่มีญาติ · ค้างโรงพยาบาล

| เอกสาร | คะแนน | เหตุผล |
|:---|:---:|:---|
| "ผู้ป่วยโรคมะเร็ง การดูแลสุขภาพระยะยาวและผู้ป่วยระยะท้าย..." | **2** | พูดถึงปัญหาผู้ป่วยระยะท้ายตรงประเด็น |
| "0807 — ผู้ป่วยเรื้อรังที่เข้ารับการรักษาในโรงพยาบาล (มีญาติและไม่มีญาติ)" | **2** | เป็นเพียงรายการรหัสปัญหา แต่ตรงกับปัญหาของเคสอย่างเจาะจง |
| "ผู้ป่วยสูงอายุที่ขาดรายได้ อาจได้รับเงินช่วยเหลือผู้สูงอายุจากรัฐ..." | **1** | เกี่ยวกับผู้สูงอายุแต่เป็นปัญหาด้านรายได้ ไม่ใช่ประเด็นหลักของเคส |
| "แนวทางการคุ้มครองสวัสดิภาพเด็กและกรณีทารุณกรรม..." | **0** | ปัญหาคนละเรื่องกับเคสโดยสิ้นเชิง |

## 4. ข้อสำคัญ 3 ข้อ

1. **อย่าปรึกษากันระหว่างให้คะแนน** — งานวิจัยต้องวัดว่านักสังคมสงเคราะห์ **3 คน**
   เห็นตรงกันมากน้อยเพียงใด (ค่า Fleiss' kappa) ถ้าปรึกษากันค่านี้จะไม่มีความหมาย
   และต้องเริ่มใหม่ทั้งหมด **พูดคุยกันได้หลังส่งไฟล์ครบทั้งสามชุดแล้ว**

2. **ท่านจะไม่เห็นคำตอบของระบบหรือของผู้ให้คะแนนคนอื่น** — เป็นความตั้งใจ
   เพื่อไม่ให้คำตัดสินของท่านถูกชักนำ

3. **มีบางแถวที่ซ้ำกันโดยตั้งใจ** (ประมาณ 5 แถว) เพื่อวัดความสม่ำเสมอของการให้คะแนน
   ไม่ต้องพยายามจำหรือหาว่าแถวไหน ให้คะแนนตามที่เห็นในแต่ละแถวตามปกติ

## 4.1 คะแนนสุดท้ายตัดสินอย่างไร

ผู้ให้คะแนนทั้ง 3 คนมีสถานะ**เท่ากัน** ไม่มีใครเป็นผู้ชี้ขาด คะแนนสุดท้ายของแต่ละแถว
กำหนดด้วยกฎที่ตั้งไว้**ล่วงหน้าก่อนเริ่มให้คะแนน**:

| สถานการณ์ | คะแนนสุดท้าย |
|:---|:---|
| อย่างน้อย 2 คนให้คะแนนเดียวกัน | ใช้คะแนนนั้น (เสียงข้างมาก) |
| ทั้ง 3 คนให้คะแนนต่างกันหมด (เช่น 0, 1, 2) | ใช้ค่ากลาง (median) |

เหตุที่ใช้กฎนี้: **ไม่มีมนุษย์คนใดตัดสินแถวที่มีข้อขัดแย้งด้วยตัวเอง** — คะแนนสุดท้าย
มาจากการคำนวณ จึงตัดโอกาสที่ผู้วิจัย (ซึ่งเป็นหนึ่งในสามคน) จะมีอิทธิพลต่อผลลัพธ์
ท่านจึงให้คะแนนตามวิชาชีพได้เต็มที่ ไม่ต้องกังวลว่าคะแนนของท่านจะ "ขัด" กับใคร

## 5. เวลาที่ใช้

ประมาณ **45 นาที** สำหรับ 105 แถว (เฉลี่ยราว 25 วินาทีต่อแถว)
แบ่งทำหลายรอบได้ ไม่ต้องทำจบในครั้งเดียว — บันทึกไฟล์ไว้แล้วเปิดต่อได้

## 6. เมื่อเสร็จแล้ว

บันทึกไฟล์ (รูปแบบ CSV เดิม) แล้วส่งคืน โดยตั้งชื่อให้รู้ว่าเป็นของใคร เช่น
`judgment_sheet_A_เสร็จแล้ว.csv`

ผลที่ได้จะถูกใช้เพื่อ:
- ตรวจสอบว่าการให้คะแนนโดยระบบอัตโนมัติเชื่อถือได้เพียงใด
- คำนวณค่าความสอดคล้องระหว่างผู้ให้คะแนน (Fleiss' kappa สำหรับทั้งสามคน และ Cohen's kappa รายคู่) ซึ่งจะรายงานในวิทยานิพนธ์
- สร้างชุดเฉลยความเกี่ยวข้อง (qrels) ที่เป็นอิสระจากบัญชีคำของระบบ

ขอบคุณครับ — งานส่วนนี้เป็นสิ่งที่ทำให้ตัวเลขในวิทยานิพนธ์เชื่อถือได้
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build human relevance-judgment sheets for two social workers"
    )
    parser.add_argument("--sample-size", type=int, default=sum(STRATUM_PLAN.values()),
                        help="total pairs to sample (scales the stratum plan)")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    args = parser.parse_args()

    pool, cases, lookups = _load_pool()
    print(f"pool: {len(pool)} distinct (case, chunk) pairs")

    plan = STRATUM_PLAN
    requested = sum(STRATUM_PLAN.values())
    if args.sample_size != requested:
        scale = args.sample_size / requested
        plan = {grade: max(1, round(count * scale)) for grade, count in STRATUM_PLAN.items()}

    selected, weights = _draw_sample(pool, plan)
    print(f"sampled: {len(selected)} pairs")
    for grade, info in sorted(weights.items()):
        print(
            f"  keyword grade {grade}: {info['sampled']} of {info['pool_size']} "
            f"({info['pool_share'] * 100:.1f}% of pool, "
            f"weight {info['weight_per_sampled_pair']})"
        )

    rng = random.Random(RANDOM_SEED)

    # Repeated pairs measure whether one annotator is self-consistent.
    repeats = rng.sample(selected, min(REPEAT_COUNT, len(selected)))
    with_repeats = selected + repeats

    output_dir = Path(args.output_dir)
    # One sheet per annotator, each in its own row order so no order effect is
    # shared between them.
    for annotator in ANNOTATORS:
        order = with_repeats[:]
        rng.shuffle(order)
        _write_sheet(
            output_dir / f"judgment_sheet_{annotator}.csv",
            _sheet_rows(order, cases, lookups),
        )
    (output_dir / "INSTRUCTIONS.md").write_text(INSTRUCTIONS, encoding="utf-8")

    manifest = {
        "purpose": (
            "Human relevance judgments to break the circularity between "
            "judge_relevance() and expand_query_with_problems(), which share the "
            "taxonomy keyword lists."
        ),
        "random_seed": RANDOM_SEED,
        "pool_size": len(pool),
        "sample_size": len(selected),
        "rows_per_sheet": len(with_repeats),
        "repeat_pairs": [f"{c}::{k}" for c, k in repeats],
        "stratum_plan": {str(g): n for g, n in plan.items()},
        "stratum_weights": weights,
        "annotators": list(ANNOTATORS),
        "label_aggregation": {
            "rule": "majority_vote",
            "tie_rule": "median",
            "note": (
                "Pre-specified before any sheet was returned. With three raters "
                "the final label is arithmetic, so no single judge — including "
                "the researcher, who is one of the three — decides a contested "
                "pair. Recorded here so the rule cannot be chosen after seeing "
                "the data."
            ),
        },
        "agreement_statistics": {
            "primary": "fleiss_kappa",
            "secondary": "cohen_kappa_pairwise",
            "note": (
                "Fleiss' kappa is the correct statistic for three or more raters. "
                "Pairwise Cohen's kappa is also reported because a single group "
                "figure hides an outlier rater."
            ),
        },
        "independence": (
            "Sheets contain no machine grade and no retrieval score; each "
            "annotator's rows are in a different order; all three sheets must be "
            "returned before anyone sees another's answers."
        ),
        # Held here, never in the sheets, so agreement can be computed afterwards.
        "hidden_reference": {
            f"{case_id}::{chunk_id}": {
                "keyword_grade": pool[(case_id, chunk_id)]["keyword_grade"],
                "best_rank": pool[(case_id, chunk_id)]["best_rank"],
                "retrieved_by": sorted(pool[(case_id, chunk_id)]["strategies"]),
            }
            for case_id, chunk_id in selected
        },
    }
    (output_dir / "_sample_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print()
    print(f"rows per sheet: {len(with_repeats)} ({len(selected)} unique + {len(repeats)} repeated)")
    print(f"annotators: {len(ANNOTATORS)} ({', '.join(ANNOTATORS)})")
    print(f"written to: {output_dir}")
    print("  INSTRUCTIONS.md")
    for annotator in ANNOTATORS:
        print(f"  judgment_sheet_{annotator}.csv")
    print("  _sample_manifest.json")
    print()
    print("Give INSTRUCTIONS.md plus ONE sheet to each annotator.")
    print("_sample_manifest.json is for analysis only — it contains the machine grades.")
    print("All sheets must be returned before anyone sees another's answers.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
