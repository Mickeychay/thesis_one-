#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared Thai tokenization, compound-actor boundary matching, and clause scoping.

Single source of truth consumed by:
- ``h2l/core.py`` (`calculate_sentence_polarity` negation and subject scoping)
- ``h2l/detector.py`` (evidence boundaries and reference scoping)
- ``api/main.py`` (`_sentence_profile`, `_candidate_polarity_signal`, span derivation)
"""

from __future__ import annotations

import logging
import re
import threading
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

logger = logging.getLogger(__name__)

try:
    from pythainlp import word_tokenize as _th_word_tokenize
except ImportError:  # pragma: no cover - pythainlp is a declared dependency
    _th_word_tokenize = None

_THAI_CHAR_RE = re.compile(r"[\u0e00-\u0e7f]")
_TOKEN_CACHE_LOCK = threading.Lock()
_TOKEN_BOUNDARY_CACHE: Dict[str, Tuple[Set[int], Set[int], List[Tuple[int, int, str]]]] = {}
_TOKEN_BOUNDARY_CACHE_LIMIT = 512

DEFAULT_SENTENCE_BREAKERS: Tuple[str, ...] = (".", "。", "!", "?", "\n", ";", "；")

REPORTING_VERB_CUES: Tuple[str, ...] = (
    "บอก", "ระบุ", "แจ้ง", "เล่า", "ยืนยัน", "ให้การ", "รายงาน", "กล่าว",
)

_POLARITY_REPORTING_CUES: Tuple[str, ...] = REPORTING_VERB_CUES + (
    "ยอมรับ", "พบ", "ทราบ",
)

# Phrases ending in "ว่า" that are lexical verbs/conjunctions rather than
# clause-splitting reporting complements.
_NON_REPORTING_WA_PREFIXES: Tuple[str, ...] = ("ด่า", "กล่าวหา", "ถือ", "กังวล", "สงสัย")

POLARITY_SCOPE_BREAKERS: Tuple[str, ...] = (
    ",", "，", ".", "。", ";", "；", "\n",
    "แต่", " แต่", "ทว่า", " ทว่า", "อย่างไรก็ตาม", " อย่างไรก็ตาม",
    "แล้ว", " แล้ว", "จึง", " จึง", "เลย", " เลย",
    "เพราะ", " เพราะ", "เนื่องจาก", " เนื่องจาก",
    "ทำให้", " ทำให้", "ส่งผลให้", " ส่งผลให้",
    "และ", " และ", "และยัง", " และยัง", "รวมถึง", " รวมถึง", "พร้อมทั้ง", " พร้อมทั้ง",
    "ยอมรับ", " ยอมรับ", "พบว่า", " พบว่า", "ระบุว่า", " ระบุว่า", "บอกว่า", " บอกว่า",
    "แจ้งว่า", " แจ้งว่า", "เล่าว่า", " เล่าว่า", "ยืนยันว่า", " ยืนยันว่า",
    " ปัจจุบัน", " วันนี้", " ตอนนี้", " ขณะนี้",
    " ปัญหาคือ", " ปัญหาของ", " ปัญหาที่", " ปัญหาแท้จริงคือ",
    "ดังกล่าว ",
)

GUARDED_BOUNDARY_MARKERS: Set[str] = {"และ", "โดย", "ว่า", "ส่วน"}

DEFAULT_BOUNDARY_FOLLOW_CUES: Tuple[str, ...] = (
    "ไม่", "ไม่ได้", "ไม่เคย", "เคย", "ถูก", "โดน",
    "เด็ก", "บุตร", "ลูก", "ผู้ป่วย", "ผู้รับบริการ", "ผู้สูงอายุ", "ผู้พิการ",
    "พ่อ", "แม่", "บิดา", "มารดา", "สามี", "ภรรยา", "แฟน",
    "เพื่อน", "ญาติ", "ครู", "ลุง", "ป้า", "น้า", "อา", "ปู่", "ย่า", "ตา", "ยาย", "พี่", "น้อง", "หลาน",
    "ตี", "ดุด่า", "ทำร้าย", "ทุบตี", "รังแก", "ทอดทิ้ง", "ล่วงละเมิด", "ข่มขืน", "กรีด", "ตัดเอง",
)

ACTION_CLAUSE_MARKERS: Tuple[str, ...] = (
    ",", "，", ".", "。", ";", "；", "\n", "(", ")",
    " แต่", " แล้ว", " จึง", " จน", " เพราะ", " เนื่องจาก", " ว่า", "ว่า",
    " ถูก", " โดน", " ไม่อยาก", " ไม่รู้", " เพิ่ง", " ช็อก",
    " ปัจจุบัน", " วันนี้", " ตอนนี้", " ขณะนี้",
    "แต่", "แล้ว", "จึง", "จน", "เพราะ", "เนื่องจาก",
    "ถูก", "โดน", "ไม่อยาก", "ไม่รู้", "เพิ่ง", "ช็อก",
    "อย่างไรก็ตาม", "ขณะเดียวกัน", "ส่วน", "อีกทั้ง", "โดย", "และ", "และยัง",
    "ทว่า", "ต่อมา", "ภายหลัง", "จากนั้น",
)

REFERENCE_CLAUSE_MARKERS: Tuple[str, ...] = (
    ",", "，", ".", "。", ";", "；", "\n", "(", ")",
    " แต่", " แล้ว", " จึง", " จน", " เพราะ", " เนื่องจาก",
    " อย่างไรก็ตาม", " ขณะเดียวกัน", " ส่วน", " อีกทั้ง", " โดย", " และ", " ว่า", "ว่า",
    " ปัจจุบัน", " วันนี้", " ตอนนี้", " ขณะนี้",
    "แต่", "แล้ว", "จึง", "จน", "เพราะ", "เนื่องจาก",
    "อย่างไรก็ตาม", "ขณะเดียวกัน", "ส่วน", "อีกทั้ง", "โดย", "และ",
    "ทว่า", "ต่อมา", "ภายหลัง", "จากนั้น",
)

# Note: Do NOT split polarity scope on passive auxiliaries "ถูก"/"โดน"
# (e.g. "ไม่ได้ถูกทำร้าย" needs "ไม่ได้" and "ทำร้าย" in the same clause).
POLARITY_CLAUSE_MARKERS: Tuple[str, ...] = (
    ",", "，", ".", "。", ";", "；", "\n", "(", ")",
    " แต่", " แล้ว", " จึง", " จน", " เพราะ", " เนื่องจาก",
    " อย่างไรก็ตาม", " ขณะเดียวกัน", " ส่วน", " อีกทั้ง", " โดย", " ว่า", "ว่า",
    " ปัจจุบัน", " วันนี้", " ตอนนี้", " ขณะนี้",
    " ปัญหาคือ", " ปัญหาของ", " ปัญหาที่", " ปัญหาแท้จริงคือ", "ดังกล่าว ",
    "แต่", "แล้ว", "จึง", "จน", "เพราะ", "เนื่องจาก",
    "อย่างไรก็ตาม", "ขณะเดียวกัน", "ส่วน", "อีกทั้ง", "โดย", "และ", "และยัง",
    "ทว่า", "รวมถึง", "พร้อมทั้ง", "ทำให้", "ส่งผลให้", "ปัญหาคือ", "ปัญหาแท้จริงคือ",
)

DISALLOWED_LEFT_ONLY_TOKENS: Dict[str, Set[str]] = {
    "ตี": {
        "ตีความ", "ตีกอล์ฟ", "ตีพิมพ์", "ตีลังกา", "ตีสนิท", "ตีราคา",
        "ตีตั๋ว", "ตีตรา", "ตีแผ่", "ตีบท", "ตีคู่", "ตีเส้น", "ตีตัว",
    },
    "ตบ": {
        "ตบมือ", "ตบตา", "ตบแต่ง",
    },
}

DEFAULT_COMPOUND_ACTOR_PIECES: Set[str] = {
    "พ่อ", "แม่", "บิดา", "มารดา", "ลูก", "บุตร", "เด็ก",
    "สามี", "ภรรยา", "คู่", "รัก", "สมรส", "แฟน",
    "ปู่", "ย่า", "ตา", "ยาย", "ลุง", "ป้า", "น้า", "อา",
    "พี่", "น้อง", "หลาน", "ญาติ", "เครือ",
    "ชาย", "หญิง", "สาว", "แก่", "เล็ก", "ใหญ่", "บุญธรรม", "เลี้ยง", "ของ",
}


def contains_thai(text: str) -> bool:
    return bool(text and _THAI_CHAR_RE.search(text))


def thai_token_boundaries(
    text: str,
) -> Tuple[Set[int], Set[int], List[Tuple[int, int, str]]]:
    """Return `(starts, ends, [(start, end, token), ...])` for `text` using newmm."""
    with _TOKEN_CACHE_LOCK:
        cached = _TOKEN_BOUNDARY_CACHE.get(text)
        if cached is not None:
            return cached

    starts: Set[int] = {0}
    ends: Set[int] = {len(text)}
    tokens: List[Tuple[int, int, str]] = []
    if _th_word_tokenize is not None and text:
        try:
            cursor = 0
            for token in _th_word_tokenize(text, engine="newmm", keep_whitespace=True):
                tok_start = cursor
                starts.add(tok_start)
                cursor += len(token)
                ends.add(cursor)
                tokens.append((tok_start, cursor, token))
        except Exception:  # pragma: no cover - defensive tokenizer fallback
            logger.debug("word_tokenize failed in clause_utils; falling back to permissive boundaries")
            permissive = set(range(len(text) + 1))
            return permissive, permissive, []
    else:
        permissive = set(range(len(text) + 1))
        return permissive, permissive, []

    result = (starts, ends, tokens)
    with _TOKEN_CACHE_LOCK:
        if len(_TOKEN_BOUNDARY_CACHE) >= _TOKEN_BOUNDARY_CACHE_LIMIT:
            _TOKEN_BOUNDARY_CACHE.clear()
        _TOKEN_BOUNDARY_CACHE[text] = result
    return result


@lru_cache(maxsize=4096)
def _can_partition_compound_with_span(
    token: str,
    rel_start: int,
    rel_end: int,
    pieces_key: frozenset,
) -> bool:
    """True when `token` decomposes cleanly into `pieces_key` honoring `[rel_start, rel_end)`."""
    n = len(token)
    if rel_start < 0 or rel_end > n or rel_start >= rel_end:
        return False

    # DP over character positions that must pass through both rel_start and rel_end.
    reachable: List[bool] = [False] * (n + 1)
    reachable[0] = True
    for i in range(n):
        if not reachable[i]:
            continue
        if i == rel_start:
            # Must consume [rel_start, rel_end) as one piece (or sequence ending at rel_end).
            if token[rel_start:rel_end] in pieces_key:
                reachable[rel_end] = True
            for piece in pieces_key:
                plen = len(piece)
                if i + plen <= rel_end and token.startswith(piece, i):
                    reachable[i + plen] = True
            continue
        for piece in pieces_key:
            plen = len(piece)
            next_pos = i + plen
            if next_pos <= n and token.startswith(piece, i):
                # Do not bridge strictly across rel_start or rel_end inside one piece.
                if (i < rel_start < next_pos) or (i < rel_end < next_pos):
                    continue
                reachable[next_pos] = True
    return reachable[n]


def is_bounded_term_match(
    text_lower: str,
    term: str,
    start: int,
    *,
    one_side_min_len: int = 5,
    compound_pieces: Optional[frozenset] = None,
    left_only_terms: Optional[Set[str]] = None,
    disallowed_left_tokens: Optional[Dict[str, Set[str]]] = None,
) -> bool:
    """Validate that `term` at `start` respects word boundaries without Thai compound blindness."""
    if not term or start < 0:
        return False
    end = start + len(term)
    if end > len(text_lower):
        return False

    if not contains_thai(term):
        left = text_lower[start - 1] if start > 0 else " "
        right = text_lower[end] if end < len(text_lower) else " "
        left_ok = not (left.isascii() and left.isalnum())
        right_ok = not (right.isascii() and right.isalnum())
        return left_ok and right_ok

    starts, ends, tokens = thai_token_boundaries(text_lower)
    left_hard = start == 0 or not contains_thai(text_lower[start - 1])
    right_hard = end >= len(text_lower) or not contains_thai(text_lower[end])
    hits_left = (start in starts) or left_hard
    hits_right = (end in ends) or right_hard

    if hits_left and hits_right:
        return True

    if compound_pieces:
        for tok_s, tok_e, tok_text in tokens:
            if tok_s <= start and end <= tok_e:
                if _can_partition_compound_with_span(
                    tok_text,
                    start - tok_s,
                    end - tok_s,
                    compound_pieces,
                ):
                    return True
                break

    if left_only_terms and term in left_only_terms and hits_left:
        disallowed = (disallowed_left_tokens or {}).get(term, set())
        enclosing = next((tok for tok_s, tok_e, tok in tokens if tok_s <= start < tok_e), "")
        if not enclosing or enclosing not in disallowed:
            return True

    if len(term) >= one_side_min_len and (hits_left or hits_right):
        return True

    return False


def find_bounded_term_spans(
    text_lower: str,
    term: str,
    *,
    one_side_min_len: int = 5,
    compound_pieces: Optional[frozenset] = None,
    left_only_terms: Optional[Set[str]] = None,
    disallowed_left_tokens: Optional[Dict[str, Set[str]]] = None,
) -> List[Tuple[int, int]]:
    """Return every token-boundary-validated `(start, end)` occurrence of `term`."""
    spans: List[Tuple[int, int]] = []
    if not term or not text_lower:
        return spans
    search_at = 0
    while True:
        found = text_lower.find(term, search_at)
        if found < 0:
            break
        if is_bounded_term_match(
            text_lower,
            term,
            found,
            one_side_min_len=one_side_min_len,
            compound_pieces=compound_pieces,
            left_only_terms=left_only_terms,
            disallowed_left_tokens=disallowed_left_tokens,
        ):
            spans.append((found, found + len(term)))
            search_at = found + len(term)
        else:
            search_at = found + 1
    return spans


def sentence_bounds_for_text(text_lower: str, position: int) -> Tuple[int, int]:
    """Return enclosing `(left, right)` sentence offsets for `position`."""
    left = 0
    right = len(text_lower)
    for marker in DEFAULT_SENTENCE_BREAKERS:
        search_at = 0
        while True:
            found = text_lower.find(marker, search_at)
            if found < 0:
                break
            marker_end = found + len(marker)
            if marker_end <= position:
                left = max(left, marker_end)
            elif found >= position:
                right = min(right, found)
                break
            search_at = marker_end
    return left, right


def scan_text_boundaries(
    text_lower: str,
    position: int,
    markers: Sequence[str],
    *,
    guarded_markers: Optional[Set[str]] = None,
    follow_cues: Optional[Sequence[str]] = None,
    polarity_mode: bool = False,
    marker_end_left: bool = True,
) -> Tuple[int, int]:
    """Locate left/right clause boundaries around `position` using guarded Thai markers."""
    left_boundaries = [0]
    right_boundaries = [len(text_lower)]
    guards = guarded_markers if guarded_markers is not None else GUARDED_BOUNDARY_MARKERS
    cues = follow_cues if follow_cues is not None else DEFAULT_BOUNDARY_FOLLOW_CUES

    def marker_is_boundary(found: int, marker: str) -> bool:
        stripped = marker.strip()
        if stripped not in guards and marker not in guards:
            return True
        marker_end = found + len(marker)
        prev_window = text_lower[max(0, found - 20):found]
        next_window = text_lower[marker_end:min(len(text_lower), marker_end + 20)]
        if stripped == "ว่า":
            if any(prev_window.endswith(prefix) for prefix in _NON_REPORTING_WA_PREFIXES):
                return False
            if polarity_mode:
                # Preserve negation scope across denied complement clauses
                # (e.g. "ไม่พบหลักฐานว่าผู้รับบริการติดสารเสพติด", "ปฏิเสธว่ามีอาการ").
                if any(neg in prev_window for neg in ("ไม่", "ปฏิเสธ", "ไร้")):
                    return False
                return any(cue in prev_window for cue in _POLARITY_REPORTING_CUES)
            return any(cue in prev_window for cue in REPORTING_VERB_CUES)
        return any(cue in next_window for cue in cues)

    for marker in markers:
        search_at = 0
        while True:
            found = text_lower.find(marker, search_at)
            if found < 0:
                break
            marker_end = found + len(marker)
            if not marker_is_boundary(found, marker):
                search_at = marker_end
                continue
            left_value = marker_end if marker_end_left else found
            if marker_end <= position:
                left_boundaries.append(left_value)
            elif found >= position:
                right_boundaries.append(found)
            search_at = marker_end
    return max(left_boundaries), min(right_boundaries)


def polarity_clause_bounds(
    text_lower: str,
    position: int,
    extra_markers: Optional[Iterable[str]] = None,
) -> Tuple[int, int]:
    """Return negation/subject-scoping `(clause_start, clause_end)` around `position`."""
    markers = list(POLARITY_CLAUSE_MARKERS)
    if extra_markers:
        seen = set(markers)
        for item in extra_markers:
            norm = str(item or "").lower()
            if norm and norm not in seen:
                markers.append(norm)
                seen.add(norm)
    return scan_text_boundaries(text_lower, position, markers, polarity_mode=True)


def action_clause_bounds(
    text_lower: str,
    position: int,
    *,
    follow_cues: Optional[Sequence[str]] = None,
) -> Tuple[int, int]:
    """Return event/role `(clause_start, clause_end)` around `position`."""
    return scan_text_boundaries(
        text_lower,
        position,
        ACTION_CLAUSE_MARKERS,
        follow_cues=follow_cues,
        polarity_mode=False,
    )


def reference_clause_bounds(
    text_lower: str,
    position: int,
    *,
    follow_cues: Optional[Sequence[str]] = None,
) -> Tuple[int, int]:
    """Return reference-resolution `(clause_start, clause_end)` around `position`."""
    return scan_text_boundaries(
        text_lower,
        position,
        REFERENCE_CLAUSE_MARKERS,
        follow_cues=follow_cues,
        polarity_mode=False,
    )
