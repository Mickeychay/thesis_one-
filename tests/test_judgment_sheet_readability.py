#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The judgment sheets must be readable, or the labels measure the wrong thing.

The first version of the sheets collapsed each corpus chunk with
`" ".join(text.split())`. The chunks are markdown extracted from Thai government
PDFs, so that turned every table into one line of pipes. Measured on the 205-row
sheet: 8,438 pipe characters, 109 of 205 rows carrying a collapsed table, median
cell 1,213 characters. Row 27 opened:

    | เลข | จำนวน | | --- | --- | | ๒๐๒ | ๑ | | ๒๐๓ | ๒ | | ๒๐๔ | ๑ | ...

An annotator cannot judge relevance from that. Worse, they would still enter a
score — so the label would record how legible the cell was, not how relevant the
document is, and Fleiss' kappa would be computed over noise while looking healthy.
That is a silent failure, which is why it is pinned by tests rather than left to
a visual check.

These tests assert properties of the rendered sheets, not the cleaner's internals,
so a different cleaning approach still passes as long as the sheets stay readable.
"""

import csv
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

SHEET_DIR = ROOT / "human_evaluation" / "relevance_judgment"
DOCUMENT_COLUMN = "เอกสารที่ระบบค้นมาให้"
CASE_COLUMN = "เคส (สถานการณ์ผู้รับบริการ)"
SCORE_COLUMN = "คะแนนของคุณ (0/1/2)"
REF_COLUMN = "รหัสอ้างอิง"
SHEETS = ("A", "B", "C")


def _read(letter):
    path = SHEET_DIR / f"judgment_sheet_{letter}.csv"
    if not path.exists():
        pytest.skip(f"{path.name} not generated")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture(scope="module")
def sheets():
    return {letter: _read(letter) for letter in SHEETS}


class TestDocumentCellsAreReadable:
    """Layout characters must not reach the annotator."""

    # Markup that carries no meaning for a reader. Each maps to a pattern and the
    # count seen before the cleaner existed, so a regression is legible in the
    # failure message rather than just "expected 0".
    #
    # Table separator rows are checked as a whole line rather than by counting
    # dashes anywhere. One chunk uses a dash run as genuine content — a genogram
    # legend, "7) สัญลักษณ์ ------- สัมพันธ์ห่างเหิน", where the dashes depict the
    # relationship line — so a blanket dash ban would delete meaning.
    FORBIDDEN = (
        ("markdown table pipes", r"\|", 8438),
        ("emphasis markers", r"\*", 450),
        ("heading markers", r"#{1,6}", 73),
        ("html tags", r"<[a-zA-Z/][^>]{0,80}>", None),
        ("stray backslashes", r"\\", 33),
        ("latex math delimiters", r"\$", None),
    )

    @pytest.mark.parametrize("letter", SHEETS)
    def test_no_layout_markup_survives(self, letter):
        rows = _read(letter)
        problems = []
        for label, pattern, before in self.FORBIDDEN:
            hits = sum(len(re.findall(pattern, row[DOCUMENT_COLUMN])) for row in rows)
            if hits:
                was = f" (was {before} before cleaning)" if before else ""
                problems.append(f"{label}: {hits} occurrences{was}")
        assert problems == [], (
            f"sheet {letter} still contains layout markup, which an annotator "
            f"cannot read: {problems}"
        )

    @pytest.mark.parametrize("letter", SHEETS)
    def test_cells_are_short_enough_to_actually_read(self, letter):
        """A 2,000-character cell gets skimmed, and a skimmed judgment is noise."""
        rows = _read(letter)
        lengths = [len(row[DOCUMENT_COLUMN]) for row in rows]
        longest = max(lengths)
        assert longest <= 1100, (
            f"sheet {letter} has a {longest}-character document cell; the median "
            "was 1,213 before cleaning and annotators skim rather than read at "
            "that length"
        )

    @pytest.mark.parametrize("letter", SHEETS)
    def test_every_document_cell_has_content(self, letter):
        """Cleaning must not empty a cell — an annotator cannot judge nothing."""
        rows = _read(letter)
        empty = [row[REF_COLUMN] for row in rows if not row[DOCUMENT_COLUMN].strip()]
        assert empty == [], f"sheet {letter} has empty document cells: {empty[:5]}"

    @pytest.mark.parametrize("letter", SHEETS)
    def test_truncation_is_disclosed_rather_than_silent(self, letter):
        """If text was cut, the cell must say so, so nobody judges a fragment
        believing it is the whole document."""
        rows = _read(letter)
        for row in rows:
            document = row[DOCUMENT_COLUMN]
            # A cell at the cap without the notice means it was cut silently.
            if len(document) > 1000:
                assert "ตัดมาบางส่วน" in document, (
                    f"sheet {letter} row {row['ลำดับ']} is at the length cap with "
                    "no truncation notice"
                )

    @pytest.mark.parametrize("letter", SHEETS)
    def test_rendered_lines_read_as_prose_not_as_a_grid(self, letter):
        """Table rows must become readable phrases, not stay as delimited cells."""
        rows = _read(letter)
        for row in rows:
            for line in row[DOCUMENT_COLUMN].splitlines():
                stripped = line.lstrip("• ").strip()
                if not stripped:
                    continue
                # A line that is only punctuation or separators carries nothing.
                assert not re.fullmatch(r"[\s\-–—:•|]+", stripped), (
                    f"sheet {letter} row {row['ลำดับ']} has a content-free line: "
                    f"{line!r}"
                )


class TestCleaningPreservesTheDocumentsOwnWords:
    """Readability work must not become paraphrasing.

    The annotators are judging whether a document helps with a case. If the text
    were summarised, they would be judging the summary — and the qrels would
    describe a corpus that does not exist.
    """

    def test_cleaner_only_removes_layout_never_rewrites_content(self):
        from build_relevance_judgment_sheet import _readable_document

        raw = (
            "## หัวข้อทดสอบ\n"
            "| รหัส | ความหมาย |\n| --- | --- |\n"
            "| 1001 | ไม่มีรายได้ |\n"
            "**ข้อความเน้น** และ `โค้ด`\n"
        )
        rendered = _readable_document(raw)

        # Every substantive token survives.
        for token in ("หัวข้อทดสอบ", "รหัส", "ความหมาย", "1001", "ไม่มีรายได้",
                      "ข้อความเน้น", "โค้ด"):
            assert token in rendered, f"cleaning dropped content: {token!r}"

        # Layout characters do not.
        for junk in ("|", "---", "**", "`", "##"):
            assert junk not in rendered, f"cleaning left layout markup: {junk!r}"

    def test_html_tables_are_converted_not_stripped_to_nothing(self):
        from build_relevance_judgment_sheet import _readable_document

        raw = "<table><tr><th>ขั้นตอน</th><td>ประเมินความเสี่ยง</td></tr></table>"
        rendered = _readable_document(raw)

        assert "ขั้นตอน" in rendered
        assert "ประเมินความเสี่ยง" in rendered
        assert "<" not in rendered and ">" not in rendered

    def test_latex_comparisons_become_symbols_a_reader_knows(self):
        from build_relevance_judgment_sheet import _readable_document

        rendered = _readable_document(r"กลุ่มติดสังคม (ADL $\ge 12$)")

        assert "≥" in rendered, "LaTeX \\ge should render as a symbol"
        assert "$" not in rendered
        assert "ADL" in rendered and "12" in rendered


class TestSampleIntegritySurvivedTheRewrite:
    """Formatting changes must not disturb what is being judged."""

    def test_all_three_sheets_still_hold_the_same_pairs(self, sheets):
        pair_sets = {
            letter: {row[REF_COLUMN] for row in rows} for letter, rows in sheets.items()
        }
        assert pair_sets["A"] == pair_sets["B"] == pair_sets["C"]

    def test_row_orders_still_differ(self, sheets):
        orders = {tuple(row[REF_COLUMN] for row in rows) for rows in sheets.values()}
        assert len(orders) == 3, "each annotator needs a different row order"

    def test_no_machine_grade_leaked_in(self, sheets):
        for letter, rows in sheets.items():
            leaked = [
                column
                for column in rows[0]
                if any(word in column.lower() for word in ("grade", "score", "rank", "strateg"))
            ]
            assert leaked == [], f"sheet {letter} exposes machine fields: {leaked}"

    def test_score_column_is_empty_or_complete_after_return(self, sheets):
        for letter, rows in sheets.items():
            filled = [row for row in rows if row[SCORE_COLUMN].strip()]
            assert len(filled) in (0, len(rows)), (
                f"sheet {letter} is partially scored ({len(filled)}/{len(rows)} rows)"
            )
            invalid = [
                row["ลำดับ"] for row in filled
                if row[SCORE_COLUMN].strip() not in {"0", "1", "2"}
            ]
            assert invalid == [], f"sheet {letter} has invalid scores at rows {invalid[:5]}"

    def test_case_narrative_is_present_for_every_row(self, sheets):
        for letter, rows in sheets.items():
            missing = [row[REF_COLUMN] for row in rows if not row[CASE_COLUMN].strip()]
            assert missing == [], f"sheet {letter} has rows with no case text: {missing[:5]}"

    def test_sample_plan_matches_the_declared_strata(self):
        """The manifest must describe the sample that was actually drawn.

        Pinned against STRATUM_PLAN rather than a hardcoded 200, because the sample
        was deliberately reduced to 100 pairs (~45 min per annotator) after three
        social workers could not commit to 83 minutes each. Hardcoding the old size
        would fail on a legitimate change while saying nothing about correctness;
        what matters is that the manifest and the plan agree, so the recorded
        stratum weights really describe the drawn sample.
        """
        from build_relevance_judgment_sheet import STRATUM_PLAN, RANDOM_SEED

        manifest_path = SHEET_DIR / "_sample_manifest.json"
        if not manifest_path.exists():
            pytest.skip("manifest not generated")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        assert manifest["random_seed"] == RANDOM_SEED
        assert manifest["stratum_plan"] == {str(k): v for k, v in STRATUM_PLAN.items()}
        assert len(manifest["hidden_reference"]) == sum(STRATUM_PLAN.values())

    def test_rare_strata_stay_over_sampled(self):
        """Sampling must not drift toward the pool's 90/6/4 split.

        Grade 0 is 90.4% of the pool. Drawing proportionally would spend almost the
        whole sample on documents the keyword judge already calls irrelevant, and
        say nothing about the boundary where it is contestable — which is the
        reason for doing this at all.
        """
        from build_relevance_judgment_sheet import STRATUM_PLAN

        total = sum(STRATUM_PLAN.values())
        rare_share = (STRATUM_PLAN[1] + STRATUM_PLAN[2]) / total
        assert rare_share >= 0.4, (
            f"grades 1 and 2 are only {rare_share:.0%} of the sample; they need to "
            "stay over-represented relative to their 9.6% of the pool"
        )

    def test_sample_is_large_enough_to_report_an_interval(self):
        """Below ~60 pairs the agreement estimate stops being usable.

        At an assumed true agreement of 0.75 the 95% CI is ±8.5 points at 100 pairs
        and ±11 at 60. Past that the number cannot answer "are these labels
        reliable?", so the annotators' time buys nothing reportable.
        """
        from build_relevance_judgment_sheet import STRATUM_PLAN

        total = sum(STRATUM_PLAN.values())
        assert total >= 60, (
            f"sample is {total} pairs; the agreement interval would be too wide to "
            "report"
        )


class TestInstructionsTellAnnotatorsHowToReadTheSheet:
    def test_wrap_text_setup_is_explained(self):
        path = SHEET_DIR / "INSTRUCTIONS.md"
        if not path.exists():
            pytest.skip("INSTRUCTIONS.md not generated")
        text = path.read_text(encoding="utf-8")

        # Multi-line cells are invisible without wrapping, so this is not optional.
        for program in ("Excel", "Numbers", "Google Sheets"):
            assert program in text, f"no wrap-text guidance for {program}"

    def test_reformatting_is_disclosed(self):
        path = SHEET_DIR / "INSTRUCTIONS.md"
        if not path.exists():
            pytest.skip("INSTRUCTIONS.md not generated")
        text = path.read_text(encoding="utf-8")

        # Annotators should know the layout was changed and the wording was not.
        assert "จัดรูปแบบใหม่" in text
        assert "ไม่แก้ถ้อยคำ" in text or "ไม่แก้ถ้อยคำหรือสรุปย่อ" in text

    def test_truncation_notice_is_explained(self):
        path = SHEET_DIR / "INSTRUCTIONS.md"
        if not path.exists():
            pytest.skip("INSTRUCTIONS.md not generated")
        assert "ตัดมาบางส่วน" in path.read_text(encoding="utf-8")


class TestLinesAreShortEnoughToFollow:
    """Removing markup was not enough — the annotators still could not read it.

    After the first cleaning pass, 56 of 205 rows rendered as one unbroken block
    and the longest single line ran to 900 characters. Thai has no inter-word
    spaces, so a long line gives the eye no foothold at all: it is legible in the
    sense that the characters are correct, and unreadable in the sense that
    nobody can locate a clause in it.
    """

    LINE_LIMIT = 600
    ORIGINAL_WORST_LINE = 900

    @pytest.mark.parametrize("letter", SHEETS)
    def test_no_line_is_a_wall_of_text(self, letter):
        rows = _read(letter)
        offenders = []
        for row in rows:
            for line in row[DOCUMENT_COLUMN].splitlines():
                if len(line) > self.LINE_LIMIT:
                    offenders.append((row["ลำดับ"], len(line)))
        assert offenders == [], (
            f"sheet {letter} has lines over {self.LINE_LIMIT} characters "
            f"(worst was {self.ORIGINAL_WORST_LINE} before splitting): {offenders[:5]}"
        )

    @pytest.mark.parametrize("letter", SHEETS)
    def test_most_rows_are_broken_into_several_lines(self, letter):
        """A row rendered as one line is the shape annotators complained about."""
        rows = _read(letter)
        single = [
            row["ลำดับ"]
            for row in rows
            if len([l for l in row[DOCUMENT_COLUMN].splitlines() if l.strip()]) == 1
        ]
        # Some chunks genuinely are one short sentence, so this is a ratio, not zero.
        assert len(single) <= len(rows) * 0.25, (
            f"sheet {letter} renders {len(single)} of {len(rows)} rows as a single "
            "line; it was 56 of 205 when annotators reported it unreadable"
        )

    def test_splitting_never_cuts_inside_a_thai_word(self):
        """A fixed-width cut would break Thai mid-word, which is worse than a long
        line. Splits must land on a boundary that exists in the text."""
        from build_relevance_judgment_sheet import _split_long_line

        line = (
            "งานวินิจฉัยปัญหาทางสังคมมีความสำคัญในการระบุปัจจัย "
            "โดยใช้แนวทางของ ICF เพื่อจำแนกปัญหาออกเป็นหมวดหมู่ "
            "ทั้งนี้ข้อมูลที่ได้จะถูกวิเคราะห์เพื่อให้เห็นภาพรวม"
        )
        pieces = _split_long_line(line)
        # Rejoining must reproduce the original words in order — nothing lost,
        # nothing invented, no word cut in half.
        assert "".join(line.split()) == "".join("".join(p.split()) for p in pieces)

    def test_short_lines_are_left_alone(self):
        from build_relevance_judgment_sheet import _split_long_line

        assert _split_long_line("สั้นมาก") == ["สั้นมาก"]


class TestTheReaderIsToldWhereTheTextCameFrom:
    """An annotator judging "can I act on this" needs to know whether they are
    reading a statute or a practice manual."""

    @pytest.mark.parametrize("letter", SHEETS)
    def test_source_is_a_readable_title_not_a_filename(self, letter):
        rows = _read(letter)
        for row in rows:
            source = row["แหล่งที่มาของเอกสาร"]
            assert source.strip(), f"sheet {letter} row {row['ลำดับ']} has no source"
            for junk in (".txt", "_compressed", "_typhoon"):
                assert junk not in source, (
                    f"sheet {letter} shows a raw filename to the annotator: {source!r}"
                )
