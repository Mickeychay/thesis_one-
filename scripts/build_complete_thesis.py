#!/usr/bin/env python3
"""Build a Word thesis from the versioned Markdown chapter sources.

The builder deliberately uses the files under ``md_report/chapters`` rather
than a previously generated master document.  This keeps the DOCX reproducible
from the latest Git checkout and avoids carrying formatting mistakes forward
from older artifacts.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import tempfile
import zipfile
from collections import deque
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

try:
    from pythainlp.tokenize import word_tokenize
except ImportError as exc:  # pragma: no cover - exercised only on bad setup
    raise SystemExit(
        "pythainlp is required to build this thesis. "
        "Install it with: pip install python-docx pythainlp"
    ) from exc

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover - the document still builds without diagrams
    Image = ImageDraw = ImageFont = None


ROOT = Path(__file__).resolve().parents[1]
CHAPTER_DIR = ROOT / "md_report" / "chapters"
DEFAULT_OUTPUT = ROOT / "Complete_Thesis_Formatted.docx"
FONT_NAME = "TH Sarabun PSK"
FONT_SIZE = 16
PAGE_WIDTH = Cm(21.0)
PAGE_HEIGHT = Cm(29.7)
TOP_MARGIN = Cm(3.81)
LEFT_MARGIN = Cm(3.81)
RIGHT_MARGIN = Cm(2.54)
BOTTOM_MARGIN = Cm(2.54)
HEADER_DISTANCE = Cm(2.54)
FOOTER_DISTANCE = Cm(2.54)
CONTENT_WIDTH_DXA = 8306  # A4 width minus 1.5in left and 1in right margins.
ZWSP = "\u200b"
FIGURE_DIR = Path(tempfile.gettempdir()) / f"complete_thesis_figures_{os.getpid()}"

CHAPTER_FILES = [
    CHAPTER_DIR / "ch1_intro.md",
    CHAPTER_DIR / "ch2_lit_review.md",
    CHAPTER_DIR / "ch3_methodology.md",
    CHAPTER_DIR / "ch4_results.md",
    CHAPTER_DIR / "ch5_conclusion.md",
]

# Decorative emoji markers in source Markdown are useful in notes, but are not
# appropriate in a formal thesis.  Removing them does not change the wording.
EMOJI_RE = re.compile(
    "["
    "\U0001F1E6-\U0001F1FF"
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F900-\U0001F9FF"
    "]+"
)
INLINE_RE = re.compile(r"(\*\*.*?\*\*|\*.*?\*|`.*?`)")
IMAGE_RE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<path>[^)]+)\)\s*$")
NUMBERED_RE = re.compile(r"^(?P<indent>\s*)\d+[.)]\s+(?P<text>.+)$")
SEPARATOR_RE = re.compile(r"^\s*:?[-=]{3,}:?\s*$")


def clean_source_text(value: str, *, strip: bool = True) -> str:
    """Remove Markdown-only decoration while keeping visible wording intact."""

    value = value.replace("\xa0", " ").replace("\r", "")
    value = EMOJI_RE.sub("", value)
    # A few source lines use an emoji as a bullet; after removal avoid a
    # visually awkward run of spaces at the beginning/end of a paragraph.
    if strip:
        return value.strip() if value.strip() else ""
    return value if value.strip() else ""


def set_font_properties(target, *, name: str = FONT_NAME, size: float = FONT_SIZE,
                        bold: bool | None = None, italic: bool | None = None) -> None:
    """Set all four Word font slots plus Thai language metadata."""

    target.font.name = name
    target.font.size = Pt(size)
    if bold is not None:
        target.bold = bold
    if italic is not None:
        target.italic = italic

    r_pr = target._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attribute in ("ascii", "hAnsi", "eastAsia", "cs"):
        r_fonts.set(qn(f"w:{attribute}"), name)

    lang = r_pr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        r_pr.append(lang)
    lang.set(qn("w:val"), "th-TH")
    lang.set(qn("w:eastAsia"), "th-TH")
    lang.set(qn("w:bidi"), "th-TH")

    # szCs is needed for Word to apply the requested size to complex scripts.
    sz_cs = r_pr.find(qn("w:szCs"))
    if sz_cs is None:
        sz_cs = OxmlElement("w:szCs")
        r_pr.append(sz_cs)
    sz_cs.set(qn("w:val"), str(round(size * 2)))


def set_style_font(style, *, size: float = FONT_SIZE, bold: bool = False,
                   italic: bool = False, name: str = FONT_NAME) -> None:
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    r_pr = style._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attribute in ("ascii", "hAnsi", "eastAsia", "cs"):
        r_fonts.set(qn(f"w:{attribute}"), name)
    lang = r_pr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        r_pr.append(lang)
    lang.set(qn("w:val"), "th-TH")
    lang.set(qn("w:eastAsia"), "th-TH")
    lang.set(qn("w:bidi"), "th-TH")
    sz_cs = r_pr.find(qn("w:szCs"))
    if sz_cs is None:
        sz_cs = OxmlElement("w:szCs")
        r_pr.append(sz_cs)
    sz_cs.set(qn("w:val"), str(round(size * 2)))


def configure_doc_defaults(doc: Document) -> None:
    styles = doc.styles.element
    doc_defaults = styles.find(qn("w:docDefaults"))
    if doc_defaults is None:
        doc_defaults = OxmlElement("w:docDefaults")
        styles.insert(0, doc_defaults)
    r_pr_default = doc_defaults.find(qn("w:rPrDefault"))
    if r_pr_default is None:
        r_pr_default = OxmlElement("w:rPrDefault")
        doc_defaults.append(r_pr_default)
    r_pr = r_pr_default.find(qn("w:rPr"))
    if r_pr is None:
        r_pr = OxmlElement("w:rPr")
        r_pr_default.append(r_pr)
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attribute in ("ascii", "hAnsi", "eastAsia", "cs"):
        r_fonts.set(qn(f"w:{attribute}"), FONT_NAME)
    lang = r_pr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        r_pr.append(lang)
    lang.set(qn("w:val"), "th-TH")
    lang.set(qn("w:eastAsia"), "th-TH")
    lang.set(qn("w:bidi"), "th-TH")
    for tag in ("w:sz", "w:szCs"):
        size = r_pr.find(qn(tag))
        if size is None:
            size = OxmlElement(tag)
            r_pr.append(size)
        size.set(qn("w:val"), str(FONT_SIZE * 2))


def configure_styles(doc: Document) -> None:
    configure_doc_defaults(doc)

    normal = doc.styles["Normal"]
    set_style_font(normal)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0
    normal.paragraph_format.first_line_indent = Inches(0.5)
    normal.paragraph_format.widow_control = True

    heading_tokens = {
        1: (18, WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 0),
        2: (16, WD_ALIGN_PARAGRAPH.LEFT, 10, 3, 0),
        3: (16, WD_ALIGN_PARAGRAPH.LEFT, 6, 2, 0.25),
        4: (16, WD_ALIGN_PARAGRAPH.LEFT, 5, 2, 0.25),
        5: (16, WD_ALIGN_PARAGRAPH.LEFT, 4, 2, 0.25),
    }
    for level, (size, alignment, before, after, indent) in heading_tokens.items():
        style = doc.styles[f"Heading {level}"]
        set_style_font(style, size=size, bold=True)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = 1.0
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.widow_control = True
        style.paragraph_format.first_line_indent = Inches(indent) if indent else None

    for style_name in ("List Bullet", "List Bullet 2", "List Bullet 3",
                       "List Number", "List Number 2", "List Number 3"):
        if style_name in [style.name for style in doc.styles]:
            style = doc.styles[style_name]
            set_style_font(style)
            style.paragraph_format.space_before = Pt(0)
            style.paragraph_format.space_after = Pt(0)
            style.paragraph_format.line_spacing = 1.0
            style.paragraph_format.left_indent = Inches(0.5)
            style.paragraph_format.first_line_indent = Inches(-0.25)

    if "Code" in [style.name for style in doc.styles]:
        code_style = doc.styles["Code"]
    else:
        code_style = doc.styles.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
    set_style_font(code_style, name="Courier New", size=9)
    code_style.paragraph_format.left_indent = Inches(0.25)
    code_style.paragraph_format.first_line_indent = Inches(0)
    code_style.paragraph_format.space_before = Pt(0)
    code_style.paragraph_format.space_after = Pt(0)
    code_style.paragraph_format.line_spacing = 1.0

    if "Table Caption" in [style.name for style in doc.styles]:
        caption_style = doc.styles["Table Caption"]
    else:
        caption_style = doc.styles.add_style("Table Caption", WD_STYLE_TYPE.PARAGRAPH)
    set_style_font(caption_style, size=16, bold=True)
    caption_style.paragraph_format.first_line_indent = Inches(0)
    caption_style.paragraph_format.space_before = Pt(6)
    caption_style.paragraph_format.space_after = Pt(2)

    if "Figure Caption" in [style.name for style in doc.styles]:
        fig_style = doc.styles["Figure Caption"]
    else:
        fig_style = doc.styles.add_style("Figure Caption", WD_STYLE_TYPE.PARAGRAPH)
    set_style_font(fig_style, size=16, bold=False)
    fig_style.paragraph_format.first_line_indent = Inches(0)
    fig_style.paragraph_format.space_before = Pt(2)
    fig_style.paragraph_format.space_after = Pt(6)


def set_outline_level(paragraph, level: int) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    outline = p_pr.find(qn("w:outlineLvl"))
    if outline is None:
        outline = OxmlElement("w:outlineLvl")
        p_pr.append(outline)
    outline.set(qn("w:val"), str(max(level - 1, 0)))


def set_paragraph_justification(paragraph, value: str = "both") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    jc = p_pr.find(qn("w:jc"))
    if jc is None:
        jc = OxmlElement("w:jc")
        p_pr.append(jc)
    jc.set(qn("w:val"), value)


def add_zwsp(text: str) -> str:
    """Insert invisible Thai word boundaries without changing visible text."""

    if not text or word_tokenize is None or not re.search(r"[\u0E00-\u0E7F]", text):
        return text
    # Keep equations and ASCII identifiers intact.  Newmm can split ``H2L``
    # into three tokens, and a ZWSP inside a code/variable name harms search
    # and copy/paste even though it is visually invisible.
    formula_parts = re.split(r"(\$\$.*?\$\$|\$[^$\n]+\$)", text)
    output_parts: list[str] = []
    for part in formula_parts:
        if not part or part.startswith("$"):
            output_parts.append(part)
            continue
        tokens = word_tokenize(part, engine="newmm", keep_whitespace=True)
        output: list[str] = []
        for token in tokens:
            if not token:
                continue
            previous = output[-1] if output else ""
            starts_space = token[0].isspace()
            ascii_word_join = (
                previous
                and previous[-1].isascii()
                and previous[-1].isalnum()
                and token[0].isascii()
                and token[0].isalnum()
            )
            if previous and not previous[-1].isspace() and not starts_space and not ascii_word_join:
                output.append(ZWSP)
            output.append(token)
        output_parts.append("".join(output))
    return "".join(output_parts)


def add_inline_runs(paragraph, text: str, *, size: float = FONT_SIZE,
                    default_bold: bool = False, default_italic: bool = False,
                    break_words: bool = True) -> None:
    for token in INLINE_RE.split(text):
        if not token:
            continue
        value = token
        bold = default_bold
        italic = default_italic
        code = False
        if token.startswith("**") and token.endswith("**"):
            value = token[2:-2]
            bold = True
        elif token.startswith("*") and token.endswith("*"):
            value = token[1:-1]
            italic = True
        elif token.startswith("`") and token.endswith("`"):
            value = token[1:-1]
            code = True
        # Preserve spaces around inline Markdown tokens.  Stripping each token
        # independently would turn ``**คำ** ถัดไป`` into ``คำถัดไป``.
        value = html.unescape(clean_source_text(value, strip=False))
        parts = re.split(r"<br\s*/?>", value, flags=re.IGNORECASE)
        for part_index, part in enumerate(parts):
            if part:
                if break_words and not code:
                    part = add_zwsp(part)
                run = paragraph.add_run(part)
                set_font_properties(
                    run,
                    name="Courier New" if code else FONT_NAME,
                    size=max(size - 2, 9) if code else size,
                    bold=bold,
                    italic=italic,
                )
            if part_index < len(parts) - 1:
                line_break = paragraph.add_run()
                set_font_properties(
                    line_break,
                    name="Courier New" if code else FONT_NAME,
                    size=max(size - 2, 9) if code else size,
                    bold=bold,
                    italic=italic,
                )
                line_break.add_break()


def set_section_start_type(section, value: str = "nextPage") -> None:
    sect_pr = section._sectPr
    start_type = sect_pr.find(qn("w:type"))
    if start_type is None:
        start_type = OxmlElement("w:type")
        sect_pr.insert(0, start_type)
    start_type.set(qn("w:val"), value)


def set_page_numbering(section, *, start: int | None = None) -> None:
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num_type)
    pg_num_type.set(qn("w:fmt"), "decimal")
    if start is None:
        pg_num_type.attrib.pop(qn("w:start"), None)
    else:
        pg_num_type.set(qn("w:start"), str(start))


def configure_section(section, *, chapter: bool,
                      restart_page_number: bool = False) -> None:
    section.page_width = PAGE_WIDTH
    section.page_height = PAGE_HEIGHT
    section.top_margin = TOP_MARGIN
    section.left_margin = LEFT_MARGIN
    section.right_margin = RIGHT_MARGIN
    section.bottom_margin = BOTTOM_MARGIN
    section.header_distance = HEADER_DISTANCE
    section.footer_distance = FOOTER_DISTANCE
    section.different_first_page_header_footer = chapter
    set_section_start_type(section)
    section.header.is_linked_to_previous = False
    section.first_page_header.is_linked_to_previous = False
    clear_paragraph(section.header.paragraphs[0])
    clear_paragraph(section.first_page_header.paragraphs[0])
    if chapter:
        set_page_numbering(section, start=1 if restart_page_number else None)
        add_page_field(section.header.paragraphs[0])
    section.header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    section.first_page_header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT


def clear_paragraph(paragraph) -> None:
    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)


def add_page_field(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0

    begin = paragraph.add_run()
    begin._r.append(OxmlElement("w:fldChar"))
    begin._r[-1].set(qn("w:fldCharType"), "begin")
    set_font_properties(begin, size=16)

    instruction = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    instruction._r.append(instr)
    set_font_properties(instruction, size=16)

    separate = paragraph.add_run()
    separate._r.append(OxmlElement("w:fldChar"))
    separate._r[-1].set(qn("w:fldCharType"), "separate")
    set_font_properties(separate, size=16)

    result = paragraph.add_run("1")
    set_font_properties(result, size=16)

    end = paragraph.add_run()
    end._r.append(OxmlElement("w:fldChar"))
    end._r[-1].set(qn("w:fldCharType"), "end")
    set_font_properties(end, size=16)


def add_update_fields_setting(doc: Document) -> None:
    settings = doc.settings.element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")

    compatibility = settings.find(qn("w:compat"))
    if compatibility is None:
        compatibility = OxmlElement("w:compat")
        settings.append(compatibility)
    do_not_expand = compatibility.find(qn("w:doNotExpandShiftReturn"))
    if do_not_expand is None:
        do_not_expand = OxmlElement("w:doNotExpandShiftReturn")
        compatibility.append(do_not_expand)

    auto_hyphenation = settings.find(qn("w:autoHyphenation"))
    if auto_hyphenation is None:
        auto_hyphenation = OxmlElement("w:autoHyphenation")
        settings.append(auto_hyphenation)
    auto_hyphenation.set(qn("w:val"), "false")


def add_font_fallback_alias(path: Path) -> None:
    """Add a local fallback for renderers that do not ship TH Sarabun PSK.

    Word still sees ``TH Sarabun PSK`` on every run and style.  The alias only
    helps a renderer such as LibreOffice on a machine where that proprietary
    font is unavailable; it falls back to the metrically compatible system
    ``Sarabun`` family so Thai glyphs remain visible during QA.
    """

    alias = (
        b'<w:font w:name="TH Sarabun PSK">'
        b'<w:altName w:val="Sarabun"/>'
        b'<w:family w:val="swiss"/><w:pitch w:val="variable"/>'
        b'</w:font>'
    )
    temporary = path.with_name(path.name + ".fontalias.tmp")
    with zipfile.ZipFile(path, "r") as source:
        members = {name: source.read(name) for name in source.namelist()}
    font_table = members.get("word/fontTable.xml")
    if font_table is None or b'w:name="TH Sarabun PSK"' in font_table:
        return
    members["word/fontTable.xml"] = font_table.replace(b"</w:fonts>", alias + b"</w:fonts>")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for name, data in members.items():
            target.writestr(name, data)
    temporary.replace(path)


def add_toc_field(doc: Document) -> None:
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.page_break_before = True
    title.paragraph_format.space_before = Pt(0)
    title.paragraph_format.space_after = Pt(8)
    title.paragraph_format.first_line_indent = Inches(0)
    run = title.add_run("สารบัญ")
    set_font_properties(run, size=18, bold=True)

    toc = doc.add_paragraph()
    toc.paragraph_format.first_line_indent = Inches(0)
    toc.paragraph_format.space_before = Pt(0)
    toc.paragraph_format.space_after = Pt(0)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), 'TOC \\o "1-5" \\h \\z \\u')
    result_run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    result_run.append(r_pr)
    text = OxmlElement("w:t")
    text.text = "สารบัญจะสร้างเมื่อกด Update Field ใน Word"
    result_run.append(text)
    field.append(result_run)
    toc._p.append(field)


def chapter_title(lines: list[str], chapter_number: int) -> tuple[str, set[int]]:
    """Return a clean two-line chapter title and source heading lines to skip."""

    first_h1 = next(
        ((index, line[2:].strip()) for index, line in enumerate(lines)
         if line.startswith("# ")),
        (None, ""),
    )
    index, raw = first_h1
    skipped: set[int] = set()
    if index is not None:
        skipped.add(index)
    raw = clean_source_text(raw)
    number_match = re.search(r"บทที่\s*\d+", raw)
    if number_match:
        remainder = raw[number_match.end():].strip(" :.-")
    else:
        remainder = raw

    if not remainder:
        # Chapter 4 stores its Thai title in the first H2 line.
        for next_index in range((index or 0) + 1, len(lines)):
            if lines[next_index].startswith("## "):
                remainder = clean_source_text(lines[next_index][3:].strip())
                skipped.add(next_index)
                break
    return remainder or f"บทที่ {chapter_number}", skipped


def add_heading_paragraph(doc: Document, level: int, text: str) -> None:
    level = min(max(level, 1), 5)
    paragraph = doc.add_paragraph(style=f"Heading {level}")
    paragraph.alignment = {
        1: WD_ALIGN_PARAGRAPH.CENTER,
        2: WD_ALIGN_PARAGRAPH.LEFT,
        3: WD_ALIGN_PARAGRAPH.LEFT,
        4: WD_ALIGN_PARAGRAPH.LEFT,
        5: WD_ALIGN_PARAGRAPH.LEFT,
    }[level]
    fmt = paragraph.paragraph_format
    fmt.first_line_indent = Inches(0) if level < 3 else Inches(0.25)
    fmt.keep_with_next = True
    fmt.widow_control = True
    if level == 1:
        fmt.space_before = Pt(10)
        fmt.space_after = Pt(3)
    add_inline_runs(paragraph, text, size=18 if level == 1 else 16,
                    default_bold=True, break_words=False)
    set_outline_level(paragraph, level)


def add_chapter_heading(doc: Document, number: int, title: str) -> None:
    paragraph = doc.add_paragraph(style="Heading 1")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fmt = paragraph.paragraph_format
    # The page has a 1.5in top margin; 0.5in paragraph-before places the
    # chapter title at the requested 2.0in from the physical top edge.
    fmt.space_before = Inches(0.5)
    fmt.space_after = Pt(8)
    fmt.line_spacing = 1.0
    fmt.keep_with_next = True
    fmt.widow_control = True
    fmt.first_line_indent = Inches(0)
    first = paragraph.add_run(f"บทที่ {number}")
    set_font_properties(first, size=18, bold=True)
    first.add_break()
    second = paragraph.add_run(clean_source_text(title))
    set_font_properties(second, size=18, bold=True)
    set_outline_level(paragraph, 1)


def is_special_start(line: str) -> bool:
    stripped = line.strip()
    return bool(
        stripped.startswith(("#", "```", "> ", "- ", "* ", "!["))
        or line.startswith("|")
        or NUMBERED_RE.match(line)
        or re.match(r"^\*\*?(?:ตาราง|ภาพ)ที่\s*", stripped)
        or stripped.startswith("คำบรรยายภาพ:")
        or stripped == "---"
    )


def split_table_row(line: str) -> list[str]:
    value = line.strip()
    if value.startswith("|"):
        value = value[1:]
    if value.endswith("|"):
        value = value[:-1]
    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for char in value:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    if escaped:
        current.append("\\")
    cells.append("".join(current).strip())
    return cells


def parse_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    rows = [split_table_row(line) for line in lines]
    if len(rows) < 2:
        raise ValueError("A Markdown table needs at least a header and separator")
    headers = rows[0]
    values = [row for row in rows[2:] if row and any(cell.strip() for cell in row)]
    return headers, values


def set_xml_attr(element, name: str, value: str) -> None:
    element.set(qn(name), value)


def set_cell_margins(cell, top: int = 90, bottom: int = 90,
                     start: int = 120, end: int = 120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", top), ("bottom", bottom), ("start", start), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        set_xml_attr(node, "w:w", str(value))
        set_xml_attr(node, "w:type", "dxa")


def set_cell_width(cell, width: int) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    set_xml_attr(tc_w, "w:w", str(width))
    set_xml_attr(tc_w, "w:type", "dxa")


def set_row_bottom_border(row, color: str = "000000", size: str = "8") -> None:
    for cell in row.cells:
        tc_pr = cell._tc.get_or_add_tcPr()
        borders = tc_pr.find(qn("w:tcBorders"))
        if borders is None:
            borders = OxmlElement("w:tcBorders")
            tc_pr.append(borders)
        bottom = borders.find(qn("w:bottom"))
        if bottom is None:
            bottom = OxmlElement("w:bottom")
            borders.append(bottom)
        set_xml_attr(bottom, "w:val", "single")
        set_xml_attr(bottom, "w:sz", size)
        set_xml_attr(bottom, "w:space", "0")
        set_xml_attr(bottom, "w:color", color)


def set_apa_table_geometry(table, widths: list[int]) -> None:
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.insert(0, tbl_w)
    set_xml_attr(tbl_w, "w:w", str(sum(widths)))
    set_xml_attr(tbl_w, "w:type", "dxa")
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    set_xml_attr(layout, "w:type", "fixed")
    indent = tbl_pr.find(qn("w:tblInd"))
    if indent is None:
        indent = OxmlElement("w:tblInd")
        tbl_pr.append(indent)
    set_xml_attr(indent, "w:w", "0")
    set_xml_attr(indent, "w:type", "dxa")

    grid = tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        set_xml_attr(col, "w:w", str(width))
        grid.append(col)

    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for side in ("top", "bottom"):
        border = borders.find(qn(f"w:{side}"))
        if border is None:
            border = OxmlElement(f"w:{side}")
            borders.append(border)
        set_xml_attr(border, "w:val", "single")
        set_xml_attr(border, "w:sz", "8")
        set_xml_attr(border, "w:space", "0")
        set_xml_attr(border, "w:color", "000000")
    for side in ("left", "right", "insideV", "insideH"):
        border = borders.find(qn(f"w:{side}"))
        if border is None:
            border = OxmlElement(f"w:{side}")
            borders.append(border)
        set_xml_attr(border, "w:val", "nil")

    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            set_cell_width(cell, width)
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def choose_table_widths(headers: list[str], rows: list[list[str]]) -> list[int]:
    count = max(len(headers), max((len(row) for row in rows), default=0))
    count = max(count, 1)
    maximums = [len(clean_source_text(headers[i])) if i < len(headers) else 1 for i in range(count)]
    for row in rows:
        for index in range(count):
            value = row[index] if index < len(row) else ""
            maximums[index] = max(maximums[index], len(clean_source_text(value)))
    # Give descriptive columns more room but keep short numeric columns usable.
    weights = [max(8, min(value, 60)) for value in maximums]
    minimum = 650 if count >= 6 else 850
    widths = [minimum] * count
    remaining = max(CONTENT_WIDTH_DXA - minimum * count, 0)
    total_weight = sum(weights)
    for index, weight in enumerate(weights):
        widths[index] += round(remaining * weight / total_weight)
    widths[-1] += CONTENT_WIDTH_DXA - sum(widths)
    return widths


def add_table_caption(doc: Document, text: str) -> None:
    add_body_paragraph(
        doc,
        text,
        style="Table Caption",
        alignment=WD_ALIGN_PARAGRAPH.LEFT,
        first_line_indent=None,
        before=4,
        after=2,
        bold=True,
    )
    doc.paragraphs[-1].paragraph_format.keep_with_next = True


def inferred_table_caption(chapter_number: int | None, table_number: int,
                           headers: list[str]) -> str:
    first_header = clean_source_text(headers[0]).lower() if headers else ""
    if first_header == "คำศัพท์":
        title = "นิยามศัพท์เฉพาะที่ใช้ในการวิจัย"
    elif first_header == "มิติการประเมิน":
        title = "กรอบการประเมินผลระบบ"
    elif first_header == "baseline":
        title = "คู่กลยุทธ์เปรียบเทียบระหว่าง Baseline และ H2L"
    else:
        title = "สรุปข้อมูลจากการวิเคราะห์"
    prefix = f"{chapter_number}.{table_number}" if chapter_number else str(table_number)
    return f"ตารางที่ {prefix} {title}"


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    headers = [clean_source_text(value) for value in headers]
    count = max(len(headers), max((len(row) for row in rows), default=0), 1)
    headers += [""] * (count - len(headers))
    normalized_rows = [row + [""] * (count - len(row)) for row in rows]
    table = doc.add_table(rows=1, cols=count)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    widths = choose_table_widths(headers, normalized_rows)

    for index, value in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = ""
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Inches(0)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        add_inline_runs(paragraph, value, size=16, default_bold=True, break_words=True)
    set_row_bottom_border(table.rows[0])
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    set_xml_attr(repeat, "w:val", "true")
    tr_pr.append(repeat)

    for row_index, values in enumerate(normalized_rows):
        row = table.add_row()
        for column, value in enumerate(values):
            cell = row.cells[column]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.first_line_indent = Inches(0)
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.alignment = (
                WD_ALIGN_PARAGRAPH.RIGHT if column and re.match(r"^\s*[+\-]?\d", value)
                else WD_ALIGN_PARAGRAPH.LEFT if column == 0
                else WD_ALIGN_PARAGRAPH.CENTER
            )
            add_inline_runs(paragraph, value, size=16, break_words=True)
    set_apa_table_geometry(table, widths)


def add_body_paragraph(doc: Document, text: str, *, style: str = "Normal",
                       alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                       first_line_indent: float | None = 0.5,
                       before: float = 0, after: float = 0,
                       italic: bool = False, bold: bool = False) -> None:
    paragraph = doc.add_paragraph(style=style)
    paragraph.alignment = alignment
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = 1.0
    fmt.widow_control = True
    if first_line_indent is None:
        fmt.first_line_indent = Inches(0)
    else:
        fmt.first_line_indent = Inches(first_line_indent)
    if alignment == WD_ALIGN_PARAGRAPH.JUSTIFY:
        # Explicit w:jc="both" is the stable Word representation for full
        # justification.  It avoids w:jc="thaiDistribute", which spreads
        # individual Thai glyphs instead of distributing word boundaries.
        set_paragraph_justification(paragraph, "both")
    add_inline_runs(paragraph, text, default_bold=bold, default_italic=italic)


def add_list_item(doc: Document, text: str, *, numbered: bool, level: int = 0) -> None:
    style_name = ("List Number" if numbered else "List Bullet")
    if level:
        style_name += f" {min(level + 1, 3)}"
    paragraph = doc.add_paragraph(style=style_name)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt = paragraph.paragraph_format
    fmt.left_indent = Inches(0.5 + level * 0.25)
    fmt.first_line_indent = Inches(-0.25)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing = 1.0
    fmt.widow_control = True
    add_inline_runs(paragraph, text, break_words=True)


def add_blockquote(doc: Document, text: str) -> None:
    paragraph = doc.add_paragraph(style="Normal")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt = paragraph.paragraph_format
    fmt.left_indent = Inches(0.5)
    fmt.first_line_indent = Inches(0)
    fmt.space_before = Pt(2)
    fmt.space_after = Pt(2)
    fmt.line_spacing = 1.0
    add_inline_runs(paragraph, text, size=15, default_italic=True)


def add_code_block(doc: Document, lines: list[str]) -> None:
    for line in lines:
        paragraph = doc.add_paragraph(style="Code")
        paragraph.paragraph_format.first_line_indent = Inches(0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = paragraph.add_run(clean_source_text(line))
        set_font_properties(run, name="Courier New", size=9)


def diagram_font(size: int):
    if ImageFont is None:
        raise RuntimeError(
            "Pillow is required to convert Mermaid diagrams to thesis figures. "
            "Install it with: pip install pillow"
        )
    candidates = [
        *Path("/System/Library/AssetsV2/com_apple_MobileAsset_Font8").glob(
            "*/AssetData/Sarabun.ttc"
        ),
        *Path.home().joinpath("Library/Fonts").glob("THSarabunIT*.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
        Path("/Library/Fonts/Arial Unicode.ttf"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    raise RuntimeError("No Thai-capable font was found for diagram rendering")


def parse_mermaid_node(fragment: str) -> tuple[str | None, str | None, str]:
    match = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)", fragment)
    if not match:
        return None, None, "rect"
    node_id = match.group(1)
    remainder = fragment[match.end():].strip()
    shape = "diamond" if remainder.startswith("{") else "rect"
    label_match = re.search(r'[\[{]\s*"(.*?)"\s*[\]}]', remainder)
    label = label_match.group(1) if label_match else None
    if label is not None:
        label = html.unescape(re.sub(r"<br\s*/?>", "\n", label, flags=re.IGNORECASE))
    return node_id, label, shape


def parse_mermaid(lines: list[str]) -> tuple[str, dict[str, dict[str, str]],
                                                list[tuple[str, str, str]]]:
    direction = "TD"
    nodes: dict[str, dict[str, str]] = {}
    edges: list[tuple[str, str, str]] = []
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("%%"):
            continue
        flowchart = re.match(r"(?:flowchart|graph)\s+(LR|RL|TD|TB|BT)", stripped)
        if flowchart:
            direction = flowchart.group(1)
            continue
        if "-->" not in stripped:
            continue
        left, right = stripped.split("-->", 1)
        edge_label = ""
        right = right.strip()
        if right.startswith("|") and "|" in right[1:]:
            edge_label, right = right[1:].split("|", 1)
            right = right.strip()
        source_id, source_label, source_shape = parse_mermaid_node(left)
        target_id, target_label, target_shape = parse_mermaid_node(right)
        if not source_id or not target_id:
            continue
        for node_id, label, shape in (
            (source_id, source_label, source_shape),
            (target_id, target_label, target_shape),
        ):
            entry = nodes.setdefault(node_id, {"label": node_id, "shape": "rect"})
            if label:
                entry["label"] = label
                entry["shape"] = shape
        edge_label = html.unescape(
            re.sub(r"<br\s*/?>", "\n", edge_label.strip(), flags=re.IGNORECASE)
        )
        edges.append((source_id, target_id, edge_label))
    return direction, nodes, edges


def wrap_diagram_text(draw, value: str, font, max_width: int) -> list[str]:
    wrapped: list[str] = []
    for logical_line in value.splitlines() or [""]:
        tokens = word_tokenize(logical_line, engine="newmm", keep_whitespace=True)
        current = ""
        for token in tokens:
            candidate = current + token
            if current and draw.textlength(candidate, font=font) > max_width:
                wrapped.append(current.strip())
                current = token.lstrip()
            else:
                current = candidate
        if current or not wrapped:
            wrapped.append(current.strip())

    result: list[str] = []
    for line in wrapped:
        if draw.textlength(line, font=font) <= max_width:
            result.append(line)
            continue
        current = ""
        for character in line:
            if current and draw.textlength(current + character, font=font) > max_width:
                result.append(current)
                current = character
            else:
                current += character
        if current:
            result.append(current)
    return result or [""]


def mermaid_ranks(nodes: dict[str, dict[str, str]],
                  edges: list[tuple[str, str, str]]) -> dict[str, int]:
    outgoing = {node_id: [] for node_id in nodes}
    indegree = {node_id: 0 for node_id in nodes}
    for source, target, _ in edges:
        outgoing[source].append(target)
        indegree[target] += 1
    queue = deque(node_id for node_id in nodes if indegree[node_id] == 0)
    ranks = {node_id: 0 for node_id in nodes}
    visited: set[str] = set()
    while queue:
        source = queue.popleft()
        visited.add(source)
        for target in outgoing[source]:
            ranks[target] = max(ranks[target], ranks[source] + 1)
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if len(visited) != len(nodes):
        for index, node_id in enumerate(nodes):
            if node_id not in visited:
                ranks[node_id] = max(ranks.values(), default=0) + index + 1
    return ranks


def draw_arrow(draw, points: list[tuple[int, int]]) -> None:
    color = "#53656F"
    draw.line(points, fill=color, width=4, joint="curve")
    x, y = points[-1]
    previous_x, previous_y = points[-2]
    delta_x = x - previous_x
    delta_y = y - previous_y
    length = max((delta_x ** 2 + delta_y ** 2) ** 0.5, 1)
    unit_x = delta_x / length
    unit_y = delta_y / length
    base_x = x - unit_x * 16
    base_y = y - unit_y * 16
    perpendicular_x = -unit_y * 9
    perpendicular_y = unit_x * 9
    arrow = [
        (x, y),
        (round(base_x + perpendicular_x), round(base_y + perpendicular_y)),
        (round(base_x - perpendicular_x), round(base_y - perpendicular_y)),
    ]
    draw.polygon(arrow, fill=color)


def render_mermaid_png(lines: list[str], output_path: Path) -> Path:
    if Image is None or ImageDraw is None:
        raise RuntimeError(
            "Pillow is required to convert Mermaid diagrams to thesis figures. "
            "Install it with: pip install pillow"
        )
    direction, nodes, edges = parse_mermaid(lines)
    if not nodes:
        raise ValueError("The Mermaid block does not contain a supported flowchart")

    font = diagram_font(46)
    label_font = diagram_font(34)
    scratch = Image.new("RGB", (16, 16), "white")
    measure = ImageDraw.Draw(scratch)
    node_width = 360
    horizontal_padding = 26
    vertical_padding = 24
    line_height = 56
    for node in nodes.values():
        node["lines"] = wrap_diagram_text(
            measure, node["label"], font, node_width - 2 * horizontal_padding
        )
        node["height"] = max(120, len(node["lines"]) * line_height + 2 * vertical_padding)

    ranks = mermaid_ranks(nodes, edges)
    grouped: dict[int, list[str]] = {}
    for node_id in nodes:
        grouped.setdefault(ranks[node_id], []).append(node_id)
    ordered_ranks = sorted(grouped)
    margin = 70
    cross_gap = 60
    main_gap = 135
    positions: dict[str, tuple[int, int, int, int]] = {}

    if direction in {"LR", "RL"}:
        rank_heights = {
            rank: sum(int(nodes[node_id]["height"]) for node_id in grouped[rank])
            + cross_gap * (len(grouped[rank]) - 1)
            for rank in ordered_ranks
        }
        columns = min(4, len(ordered_ranks))
        row_count = (len(ordered_ranks) + columns - 1) // columns
        rank_grid: dict[int, tuple[int, int]] = {}
        for rank_index, rank in enumerate(ordered_ranks):
            row = rank_index // columns
            offset = rank_index % columns
            column = offset if row % 2 == 0 else columns - 1 - offset
            rank_grid[rank] = (row, column)
        row_heights = {
            row: max(
                rank_heights[rank]
                for rank, (rank_row, _) in rank_grid.items()
                if rank_row == row
            )
            for row in range(row_count)
        }
        row_starts: dict[int, int] = {}
        next_y = margin
        for row in range(row_count):
            row_starts[row] = next_y
            next_y += row_heights[row] + main_gap
        image_height = next_y - main_gap + margin
        image_width = columns * node_width + (columns - 1) * main_gap + 2 * margin
        for rank in ordered_ranks:
            node_ids = grouped[rank]
            row, column = rank_grid[rank]
            y = row_starts[row] + (row_heights[row] - rank_heights[rank]) // 2
            x = margin + column * (node_width + main_gap)
            for node_id in node_ids:
                height = int(nodes[node_id]["height"])
                positions[node_id] = (x, y, x + node_width, y + height)
                y += height + cross_gap
    else:
        rank_heights = {
            rank: max(int(nodes[node_id]["height"]) for node_id in grouped[rank])
            for rank in ordered_ranks
        }
        rank_widths = {
            rank: len(grouped[rank]) * node_width + cross_gap * (len(grouped[rank]) - 1)
            for rank in ordered_ranks
        }
        ranks_per_column = 6
        chunks = [
            ordered_ranks[start:start + ranks_per_column]
            for start in range(0, len(ordered_ranks), ranks_per_column)
        ]
        column_widths = [max(rank_widths[rank] for rank in chunk) for chunk in chunks]
        column_heights = [
            sum(rank_heights[rank] for rank in chunk) + main_gap * (len(chunk) - 1)
            for chunk in chunks
        ]
        image_width = sum(column_widths) + main_gap * (len(chunks) - 1) + 2 * margin
        image_height = max(column_heights) + 2 * margin
        column_x = margin
        for column_index, chunk in enumerate(chunks):
            if column_index % 2 == 0:
                rank_y = margin
                rank_positions = []
                for rank in chunk:
                    rank_positions.append((rank, rank_y))
                    rank_y += rank_heights[rank] + main_gap
            else:
                rank_y = image_height - margin
                rank_positions = []
                for rank in chunk:
                    rank_y -= rank_heights[rank]
                    rank_positions.append((rank, rank_y))
                    rank_y -= main_gap
            for rank, y in rank_positions:
                x = column_x + (column_widths[column_index] - rank_widths[rank]) // 2
                for node_id in grouped[rank]:
                    height = int(nodes[node_id]["height"])
                    positions[node_id] = (x, y, x + node_width, y + height)
                    x += node_width + cross_gap
            column_x += column_widths[column_index] + main_gap

    canvas = Image.new("RGB", (image_width, image_height), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)
    for source, target, edge_label in edges:
        sx0, sy0, sx1, sy1 = positions[source]
        tx0, ty0, tx1, ty1 = positions[target]
        source_center = ((sx0 + sx1) // 2, (sy0 + sy1) // 2)
        target_center = ((tx0 + tx1) // 2, (ty0 + ty1) // 2)
        horizontal_edge = (
            abs(target_center[0] - source_center[0])
            >= abs(target_center[1] - source_center[1])
        )
        if horizontal_edge:
            if target_center[0] >= source_center[0]:
                start = (sx1, source_center[1])
                end = (tx0, target_center[1])
            else:
                start = (sx0, source_center[1])
                end = (tx1, target_center[1])
            mid = (start[0] + end[0]) // 2
            points = [start, (mid, start[1]), (mid, end[1]), end]
            label_at = (mid, start[1])
        else:
            if target_center[1] >= source_center[1]:
                start = (source_center[0], sy1)
                end = (target_center[0], ty0)
            else:
                start = (source_center[0], sy0)
                end = (target_center[0], ty1)
            mid = (start[1] + end[1]) // 2
            points = [start, (start[0], mid), (end[0], mid), end]
            label_at = (start[0], mid)
        draw_arrow(draw, points)
        if edge_label:
            label_lines = wrap_diagram_text(draw, edge_label, label_font, 300)
            label_text = "\n".join(label_lines)
            bbox = draw.multiline_textbbox(
                (0, 0), label_text, font=label_font, spacing=3, align="center"
            )
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
            lx, ly = label_at
            if horizontal_edge:
                ly -= height // 2 + 14
            else:
                side = 1 if target_center[0] >= source_center[0] else -1
                lx += side * (width // 2 + 22)
            label_box = [
                lx - width // 2 - 10,
                ly - height // 2 - 6,
                lx + width // 2 + 10,
                ly + height // 2 + 6,
            ]
            draw.rounded_rectangle(
                tuple(label_box),
                radius=5,
                fill="#FFFFFF",
            )
            draw.multiline_text(
                (lx - width // 2, ly - height // 2 - bbox[1]),
                label_text,
                font=label_font,
                fill="#263238",
                spacing=3,
                align="center",
            )

    indegree = {node_id: 0 for node_id in nodes}
    outdegree = {node_id: 0 for node_id in nodes}
    for source, target, _ in edges:
        outdegree[source] += 1
        indegree[target] += 1
    for node_id, node in nodes.items():
        x0, y0, x1, y1 = positions[node_id]
        if node["shape"] == "diamond":
            fill = "#FFF4D6"
            draw.polygon(
                [((x0 + x1) // 2, y0), (x1, (y0 + y1) // 2),
                 ((x0 + x1) // 2, y1), (x0, (y0 + y1) // 2)],
                fill=fill,
                outline="#455A64",
                width=4,
            )
        else:
            fill = "#E8F3EA" if indegree[node_id] == 0 else (
                "#EAF0F8" if outdegree[node_id] == 0 else "#F4F6F8"
            )
            draw.rounded_rectangle(
                (x0, y0, x1, y1), radius=12, fill=fill,
                outline="#455A64", width=4,
            )
        lines = node["lines"]
        total_height = len(lines) * line_height
        text_y = (y0 + y1 - total_height) // 2
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            draw.text(((x0 + x1 - text_width) // 2, text_y - bbox[1]),
                      line, font=font, fill="#172126")
            text_y += line_height

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG", dpi=(220, 220), optimize=True)
    return output_path


def add_figure_caption(doc: Document, text: str) -> None:
    caption = doc.add_paragraph(style="Figure Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.first_line_indent = Inches(0)
    caption.paragraph_format.keep_with_next = False
    add_inline_runs(caption, text, size=16, break_words=False)


def add_diagram_figure(doc: Document, image_path: Path, caption_text: str) -> None:
    with Image.open(image_path) as image:
        image_width, image_height = image.size
    width_inches = 5.55
    height_inches = width_inches * image_height / image_width
    if height_inches > 7.25:
        height_inches = 7.25
        width_inches = height_inches * image_width / image_height
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Inches(0)
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    inline_shape = paragraph.add_run().add_picture(
        str(image_path), width=Inches(width_inches), height=Inches(height_inches)
    )
    doc_pr = inline_shape._inline.docPr
    doc_pr.set("descr", clean_source_text(caption_text))
    add_figure_caption(doc, clean_source_text(caption_text))


def resolve_image(raw_path: str, source_path: Path) -> Path:
    relative = raw_path.strip().strip("<>")
    candidates = [source_path.parent / relative, ROOT / relative]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError(f"Image referenced by {source_path}: {raw_path}")


def add_figure(doc: Document, source_path: Path, alt: str, raw_path: str) -> None:
    image_path = resolve_image(raw_path, source_path)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Inches(0)
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    inline_shape = paragraph.add_run().add_picture(str(image_path), width=Inches(5.2))
    caption_text = clean_source_text(alt) or "ภาพประกอบ"
    inline_shape._inline.docPr.set("descr", caption_text)
    add_figure_caption(doc, caption_text)


def render_markdown(doc: Document, source_path: Path, lines: list[str], *,
                    skip: set[int], chapter_number: int | None = None) -> None:
    index = 0
    table_number = 0
    figure_number = 0
    table_caption_pending = False
    pending_figure_caption: str | None = None
    while index < len(lines):
        if index in skip:
            index += 1
            continue
        raw = lines[index].rstrip("\n")
        stripped = raw.strip()
        if not stripped:
            index += 1
            continue

        table_caption_line = bool(re.match(r"^\s*\**\s*ตารางที่\s*", stripped))
        figure_caption_line = bool(re.match(r"^\s*\**\s*ภาพที่\s*", stripped))
        if table_caption_pending and not raw.startswith("|") and not table_caption_line:
            table_caption_pending = False

        if table_caption_line:
            caption = re.sub(r"^\s*\*\*?|\*\*?\s*$", "", stripped)
            add_table_caption(doc, caption)
            table_caption_pending = True
            index += 1
            continue

        if figure_caption_line:
            pending_figure_caption = re.sub(r"^\s*\*\*?|\*\*?\s*$", "", stripped)
            index += 1
            continue

        if stripped.startswith("```"):
            fence_language = stripped[3:].strip().lower()
            code_lines: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index].rstrip("\n"))
                index += 1
            if index < len(lines):
                index += 1
            if fence_language == "mermaid":
                figure_number += 1
                caption = pending_figure_caption or (
                    f"ภาพที่ {chapter_number}.{figure_number} แผนภาพการทำงานของระบบ"
                    if chapter_number else f"ภาพที่ {figure_number} แผนภาพการทำงานของระบบ"
                )
                image_path = FIGURE_DIR / (
                    f"chapter_{chapter_number or 0}_figure_{figure_number}.png"
                )
                render_mermaid_png(code_lines, image_path)
                add_diagram_figure(doc, image_path, caption)
                pending_figure_caption = None
            else:
                if pending_figure_caption:
                    add_body_paragraph(doc, pending_figure_caption)
                    pending_figure_caption = None
                add_code_block(doc, code_lines)
            continue

        if raw.startswith("|"):
            table_lines = [raw]
            index += 1
            while index < len(lines) and lines[index].startswith("|"):
                table_lines.append(lines[index].rstrip("\n"))
                index += 1
            try:
                headers, rows = parse_table(table_lines)
            except ValueError:
                headers, rows = [], []
            if headers:
                table_number += 1
                if not table_caption_pending:
                    add_table_caption(
                        doc,
                        inferred_table_caption(chapter_number, table_number, headers),
                    )
                add_table(doc, headers, rows)
            table_caption_pending = False
            continue

        image_match = IMAGE_RE.match(stripped)
        if image_match:
            add_figure(doc, source_path, image_match.group("alt"), image_match.group("path"))
            index += 1
            continue

        if stripped == "---":
            index += 1
            continue

        if stripped.startswith("คำบรรยายภาพ:"):
            explanation = stripped.split(":", 1)[1].strip()
            if explanation:
                add_body_paragraph(doc, explanation)
            index += 1
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", raw)
        if heading_match:
            level = len(heading_match.group(1))
            add_heading_paragraph(doc, level, heading_match.group(2))
            index += 1
            continue

        if stripped.startswith("> "):
            add_blockquote(doc, stripped[2:])
            index += 1
            continue

        numbered = NUMBERED_RE.match(raw)
        if numbered:
            indentation = len(numbered.group("indent"))
            add_list_item(doc, numbered.group("text"), numbered=True,
                          level=min(indentation // 2, 2))
            index += 1
            continue

        bullet_match = re.match(r"^(?P<indent>\s*)[-*+]\s+(?P<text>.+)$", raw)
        if bullet_match:
            indentation = len(bullet_match.group("indent"))
            add_list_item(doc, bullet_match.group("text"), numbered=False,
                          level=min(indentation // 2, 2))
            index += 1
            continue

        # Join hard-wrapped prose lines into one readable paragraph.  A new
        # Markdown construct always terminates this accumulation.
        paragraph_lines = [raw.strip()]
        index += 1
        while index < len(lines):
            candidate = lines[index].rstrip("\n")
            if not candidate.strip() or is_special_start(candidate):
                break
            paragraph_lines.append(candidate.strip())
            index += 1
        add_body_paragraph(doc, " ".join(paragraph_lines))

    if pending_figure_caption:
        add_body_paragraph(doc, pending_figure_caption)


def build(output: Path) -> dict[str, int | str]:
    missing = [path for path in CHAPTER_FILES if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing chapter source(s): " + ", ".join(map(str, missing)))
    abstract_path = CHAPTER_DIR / "00_abstract.md"
    if not abstract_path.is_file():
        raise FileNotFoundError(f"Missing abstract source: {abstract_path}")

    doc = Document()
    configure_styles(doc)
    add_update_fields_setting(doc)
    configure_section(doc.sections[0], chapter=False)

    abstract_lines = abstract_path.read_text(encoding="utf-8").splitlines()
    render_markdown(doc, abstract_path, abstract_lines, skip=set(), chapter_number=None)
    add_toc_field(doc)

    for chapter_number, source_path in enumerate(CHAPTER_FILES, start=1):
        lines = source_path.read_text(encoding="utf-8").splitlines()
        section = doc.add_section(WD_SECTION.NEW_PAGE)
        configure_section(
            section,
            chapter=True,
            restart_page_number=(chapter_number == 1),
        )
        title, skip = chapter_title(lines, chapter_number)
        add_chapter_heading(doc, chapter_number, title)
        render_markdown(
            doc,
            source_path,
            lines,
            skip=skip,
            chapter_number=chapter_number,
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    add_font_fallback_alias(output)
    return {
        "output": str(output),
        "sections": len(doc.sections),
        "paragraphs": len(doc.paragraphs),
        "tables": len(doc.tables),
        "figures": len(doc.inline_shapes),
        "chapters": len(CHAPTER_FILES),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = build(args.output.resolve())
    print("Built complete thesis:")
    for key, value in result.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
