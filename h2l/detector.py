#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
H2L-Detect V3: Generic Context-Aware Detection
================================================
🎯 ออกแบบให้รองรับปัญหาทางสังคมที่หลากหลาย
🎯 ไม่ Hardcode - ใช้ Context Rules จาก Taxonomy
🎯 แยกแยะ "ใคร" กระทำต่อ "ใคร" ได้อัตโนมัติ

หลักการ:
1. ทุก Problem Code มี "context_actors" ที่ระบุว่าต้องการบริบทอะไร
2. ถ้า keyword match แต่ไม่มี context → ลด confidence + flag L2
3. L2 LLM จะวิเคราะห์ความสัมพันธ์แบบ semantic

ตัวอย่าง Context Rules (จาก category):
- 01: คู่สมรส → ต้องมี ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "สามีภรรยา"]
- 02: พ่อแม่-ลูก → ต้องมี ["พ่อ", "แม่", "บิดา", "มารดา", "ลูก", "บุตร"]
- 03: ครอบครัว → ต้องมี ["ครอบครัว", "พี่น้อง", "ญาติ"]
- X60-X84: ทำร้ายตัวเอง → ต้องมี ["ตัวเอง", "ตนเอง"] หรือไม่มีการระบุผู้อื่น
"""

import json
import logging
import re
import threading
import time
import os
from pathlib import Path
from typing import Any, Iterable, List, Dict, Optional, Sequence, Tuple, Set
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

try:
    from pythainlp import word_tokenize as _th_word_tokenize
except ImportError:  # pragma: no cover - pythainlp is a declared dependency
    _th_word_tokenize = None

try:
    from h2l.negation_handler import filter_negated_problems, analyze_negation_patterns
    _negation_available = True
except ImportError:  # pragma: no cover
    _negation_available = False
    filter_negated_problems = None
    analyze_negation_patterns = None

_THAI_CHAR = re.compile(r"[฀-๿]")

# keyword ภาษาไทยที่สั้นกว่านี้ต้องชนขอบโทเคนทั้งสองด้าน
# (เช่น "อา" ต้องไม่แมตช์กลางคำ "อาการ"/"อายุ"/"อาหาร")
MIN_UNAMBIGUOUS_THAI_KEYWORD = 3

_TOKEN_BOUNDARY_CACHE: Dict[str, Tuple[Set[int], Set[int]]] = {}
_TOKEN_BOUNDARY_CACHE_LIMIT = 512


def _contains_thai(text: str) -> bool:
    return bool(_THAI_CHAR.search(text))


def _token_boundaries(text: str) -> Tuple[Set[int], Set[int]]:
    """คืน (ตำแหน่งเริ่มโทเคน, ตำแหน่งจบโทเคน) ของข้อความ โดย cache ไว้ต่อข้อความ"""
    cached = _TOKEN_BOUNDARY_CACHE.get(text)
    if cached is not None:
        return cached
    starts: Set[int] = {0}
    ends: Set[int] = {len(text)}
    if _th_word_tokenize is not None:
        try:
            cursor = 0
            for token in _th_word_tokenize(text, engine="newmm", keep_whitespace=True):
                starts.add(cursor)
                cursor += len(token)
                ends.add(cursor)
        except Exception:  # pragma: no cover - tokenizer ล้มเหลวไม่ควรทำ detection ล่ม
            logger.debug("word_tokenize failed; falling back to permissive boundaries")
            return (set(range(len(text) + 1)), set(range(len(text) + 1)))
    else:
        return (set(range(len(text) + 1)), set(range(len(text) + 1)))
    if len(_TOKEN_BOUNDARY_CACHE) >= _TOKEN_BOUNDARY_CACHE_LIMIT:
        _TOKEN_BOUNDARY_CACHE.clear()
    _TOKEN_BOUNDARY_CACHE[text] = (starts, ends)
    return starts, ends


def is_word_boundary_match(keyword: str, text: str, start: int) -> bool:
    """ตรวจว่า keyword ที่พบตำแหน่ง start เป็นคำจริง ไม่ใช่เศษกลางคำอื่น

    ออกแบบให้ครอบคลุมทั่วระบบ (ไม่ผูกกับ problem code ใด):
      - keyword ที่ไม่ใช่ภาษาไทย ใช้ขอบเขตแบบ \\b (เช่น "copd" ใน "(copd)" ผ่าน แต่ "xcopdy" ไม่ผ่าน)
      - keyword ไทยสั้น (< MIN_UNAMBIGUOUS_THAI_KEYWORD) ต้องชนขอบโทเคน/วรรคตอนทั้งสองด้าน
      - keyword ไทยที่ยาวกว่านั้น ยอมรับเมื่อชนขอบด้านใดด้านหนึ่ง
        (รองรับคำประสมที่ตัวตัดคำรวมเป็นโทเคนเดียว เช่น "ทำร้าย" ใน "ทำร้ายร่างกาย")
    """
    if not keyword or start < 0:
        return False
    end = start + len(keyword)
    if end > len(text):
        return False

    if not _contains_thai(keyword):
        left = text[start - 1] if start > 0 else " "
        right = text[end] if end < len(text) else " "
        left_ok = not (left.isascii() and left.isalnum())
        right_ok = not (right.isascii() and right.isalnum())
        return left_ok and right_ok

    starts, ends = _token_boundaries(text)
    left_hard = start == 0 or not _contains_thai(text[start - 1])
    right_hard = end >= len(text) or not _contains_thai(text[end])

    if len(keyword) < MIN_UNAMBIGUOUS_THAI_KEYWORD:
        return (start in starts or left_hard) and (end in ends or right_hard)
    return (start in starts) or (end in ends) or left_hard or right_hard


def find_word_boundary_occurrences(text: str, keyword: str) -> List[int]:
    """คืนทุกตำแหน่งของ keyword ที่ผ่านการตรวจขอบเขตคำ"""
    positions: List[int] = []
    if not keyword:
        return positions
    start = text.find(keyword)
    while start >= 0:
        if is_word_boundary_match(keyword, text, start):
            positions.append(start)
        start = text.find(keyword, start + 1)
    return positions


def keyword_in_text(keyword: str, text: str) -> bool:
    """แทน `keyword in text` โดยบังคับขอบเขตคำ"""
    return bool(find_word_boundary_occurrences(text, keyword))


# P3: Keywords ที่มี suffix-match ambiguity สูง (>50% เป็น false positive)
# ต้องมี co-evidence จาก keyword อื่นของ code เดียวกัน
SUFFIX_AMBIGUOUS_KEYWORDS = {
    'ตาย',   # ฆ่าตัวตาย, เนื้อตาย vs legitimate เสียชีวิต
    'ร้าง',  # งานก่อสร้าง vs legitimate หย่าร้าง
    'น้า',   # หน้า, ใบหน้า vs legitimate ญาติ
}


def is_suffix_only_match(keyword: str, text: str, start: int) -> bool:
    """
    ตรวจว่า keyword ที่พบตำแหน่ง start เป็น suffix-only match หรือไม่
    (ชนขอบขวาเท่านั้น ไม่ชนขอบซ้าย → อาจเป็นส่วนท้ายของคำอื่น)

    ใช้สำหรับระบุ keyword ที่ต้องการ co-evidence
    """
    if not keyword or start < 0 or not _contains_thai(keyword):
        return False

    end = start + len(keyword)
    if end > len(text):
        return False

    starts, ends = _token_boundaries(text)
    left_hard = start == 0 or not _contains_thai(text[start - 1])
    right_hard = end >= len(text) or not _contains_thai(text[end])

    # ชนขอบขวา (hard หรือ token boundary)
    hits_right = (end in ends) or right_hard
    # ชนขอบซ้าย (hard หรือ token boundary)
    hits_left = (start in starts) or left_hard

    # suffix-only = ชนขวา แต่ไม่ชนซ้าย
    return hits_right and not hits_left


# ============================================================================
# P4: Third-Person Medical Context Detection
# ============================================================================

# Third-person actors ที่ถ้าตามด้วย medical keyword = ไม่ใช่ปัญหาของผู้รับบริการ
_THIRD_PERSON_ACTORS = {
    # Family members (เมื่อเป็นประธาน)
    'สามี', 'ภรรยา', 'คู่สมรส', 'แฟน',
    'มารดา', 'บิดา', 'มารดาเลี้ยง', 'บิดาเลี้ยง',
    'แม่', 'พ่อ', 'แม่เลี้ยง', 'พ่อเลี้ยง',
    'ลูก', 'บุตร', 'ธิดา', 'ลูกสาว', 'ลูกชาย',
    'พี่', 'น้อง', 'พี่ชาย', 'พี่สาว', 'น้องชาย', 'น้องสาว',
    'ปู่', 'ย่า', 'ตา', 'ยาย', 'หลาน',
    # หมายเหตุ: ไม่ใส่ 'ผู้ป่วย'/'คนไข้' เพราะในบันทึกเคสไทยสองคำนี้
    # มักหมายถึงผู้รับบริการเอง (first-person referent) ไม่ใช่บุคคลที่สาม
    # กรณี "เคยดูแลผู้ป่วย..." เป็นบทบาทอาชีพ ซึ่ง P4.3 occupational filter จับอยู่แล้ว
    'ญาติ',
    # Informational context
    'แผ่นพับ', 'โปสเตอร์', 'เอกสาร', 'บทความ',
}

# Medical codes ที่ต้องตรวจ third-person context
_MEDICAL_CODES_NEEDING_FIRST_PERSON_CHECK = {
    # NCDs
    '1705',  # Diabetes
    'E11', 'E10',  # Diabetes ICD-10
    'I10',  # Hypertension
    'E78.5',  # Hyperlipidemia
    # Cancer (ใช้ prefix matching)
    'C22', 'C50', 'C34',
    # Infectious
    'B20', 'A15',  # HIV, TB
    '1201',  # TB
    # Neurological
    'I64', 'G80.0',
    # Mental health
    'F32', 'F43.0', 'F43.2', 'F50.0',
    'F20', 'F20-F29',  # Schizophrenia
    '0804',  # Mental health (Thai code)
}

def _code_matches_medical_check(code: str) -> bool:
    """Check if code needs first-person validation (with prefix matching for ranges)"""
    if code in _MEDICAL_CODES_NEEDING_FIRST_PERSON_CHECK:
        return True
    # Check prefixes (broader coverage)
    if code.startswith('C'):  # All cancer codes C00-C99
        return True
    if code.startswith('F2'):  # Schizophrenia/psychotic disorders F20-F29
        return True
    if code.startswith('F3'):  # Mood disorders F30-F39
        return True
    if code.startswith('F4'):  # Anxiety/stress disorders F40-F49
        return True
    if code.startswith('F5'):  # Eating/sleeping disorders F50-F59
        return True
    if code.startswith('E1'):  # Diabetes E10-E14
        return True
    if code.startswith('I'):  # Cardiovascular I00-I99
        return True
    if code.startswith('B2'):  # HIV B20-B24
        return True
    if code.startswith('A15'):  # TB A15-A19
        return True
    return False

def is_third_person_medical_context(keyword: str, text: str, start: int, code: str) -> bool:
    """
    ตรวจว่า keyword นี้อยู่ในบริบท third-person medical condition หรือไม่

    เช่น:
    - "สามีเป็นมะเร็ง" → True (third-person)
    - "เป็นมะเร็ง" → False (first-person, legitimate)
    - "มารดาป่วยเป็นเบาหวาน" → True (third-person)
    - "โรคจิตเภทเป็นการวินิจฉัยของพี่ชาย" → True (actor หลัง keyword)
    - "สามีของผู้รับบริการเป็นมะเร็ง" → True (ของ ก่อน เป็น ไม่ใช่หลัง)

    Args:
        keyword: คำที่แมตช์
        text: ข้อความทั้งหมด
        start: ตำแหน่งเริ่มต้นของ keyword
        code: รหัสปัญหาที่กำลังตรวจ

    Returns:
        True ถ้าเป็น third-person medical context (ควรกรอง)
    """
    # เฉพาะ medical codes
    if not _code_matches_medical_check(code):
        return False

    end = start + len(keyword)

    # ขยาย window ให้ดูทั้งก่อนและหลัง keyword (ครอบคลุมทั้งประโยค)
    window_start = max(0, start - 80)
    window_end = min(len(text), end + 80)
    full_context = text[window_start:window_end]

    # First-person re-claim markers
    first_person_markers = ['ตัวเอง', 'ของเรา', 'ของฉัน', 'ของข้า']

    # เช็คว่ามี third-person actor ที่เชื่อมกับ keyword โดยตรงหรือไม่
    # ห้ามใช้เพียงการพบ actor ในหน้าต่างกว้าง เพราะข้อความไทยมักมีหลาย
    # clause เช่น "แม่ดุด่าเด็ก ... เด็กเครียด" ซึ่ง stress เป็นของเด็ก
    for actor in _THIRD_PERSON_ACTORS:
        if actor in full_context:
            actor_pos = full_context.find(actor)
            kw_pos = full_context.find(keyword)

            # Pattern 1: Actor มาก่อน keyword (เช่น "สามีเป็นมะเร็ง")
            if actor_pos < kw_pos:
                actor_end = actor_pos + len(actor)
                between = full_context[actor_end:kw_pos]
                connecting_words = ['เป็น', 'ป่วย', 'มี', 'ติด', 'เจ็บ']
                connector_positions = [between.find(conn) for conn in connecting_words]
                connector_positions = [pos for pos in connector_positions if pos >= 0]
                # Actor -> connector -> keyword must be one short clause. This
                # avoids inheriting an actor from a preceding abuse/finance
                # clause while retaining "สามีเป็นโรค..." and "แม่มี...".
                if connector_positions:
                    connector_pos = min(connector_positions)
                    after_connector = between[connector_pos:]
                    has_boundary = any(mark in after_connector for mark in [',', '.', '!', '?', '\n', 'และ', 'แต่', 'เพราะ', 'จึง'])
                    has_first_person_claim = any(m in after_connector for m in first_person_markers)
                    if (
                        connector_pos <= 20
                        and len(after_connector) <= 24
                        and not has_boundary
                        and not has_first_person_claim
                    ):
                        return True

            # Pattern 2: Keyword มาก่อน actor (เช่น "โรคจิตเภทเป็นการวินิจฉัยของพี่ชาย")
            elif kw_pos < actor_pos:
                snippet = full_context[kw_pos:actor_pos + len(actor)]
                possession_markers = ['ของ', 'เป็นการวินิจฉัยของ', 'วินิจฉัยของ']
                has_possession = any(p in snippet for p in possession_markers)
                has_first_person_claim = any(m in snippet for m in first_person_markers)

                if has_possession and not has_first_person_claim:
                    return True

    return False


# ============================================================================
# P4.1: Temporal Context Detection (Past/Resolved)
# ============================================================================

_TEMPORAL_PAST_MARKERS = [
    'เคย', 'เมื่อ', 'ก่อน', 'เมื่อก่อน', 'ตอนก่อน',
    'เมื่อหลายปีก่อน', 'เมื่อสิบปีก่อน', 'เมื่อหลายปีที่แล้ว',
]

_TEMPORAL_RESOLVED_MARKERS = [
    'แต่ปัจจุบัน', 'ปัจจุบัน', 'ตอนนี้', 'ขณะนี้', 'ปัจจุบันนี้',
    'หายดี', 'หายแล้ว', 'เลิก', 'เลิกแล้ว', 'ไม่มีแล้ว',
    'ไม่ได้ทำแล้ว', 'ได้รับการรักษาจนหายดี', 'ไม่มีความคิดดังกล่าว',
]

def is_temporal_resolved_context(keyword: str, text: str, start: int) -> bool:
    """
    P4.1 — ตรวจว่า keyword อยู่ในบริบทอดีตที่แก้ไขแล้วหรือไม่

    Pattern: [เคย/เมื่อ...ก่อน] + keyword + [แต่ปัจจุบันหายดี/เลิก/ไม่มีแล้ว]

    Examples:
    - "เคยคิดฆ่าตัวตายเมื่อสิบปีก่อน แต่ปัจจุบันหายดี" → True
    - "เคยติดสุรา แต่เลิกแล้ว 3 ปี" → True
    - "เคยคิดฆ่าตัวตาย และยังคิดอยู่" → False

    Args:
        keyword: คำที่แมตช์
        text: ข้อความทั้งหมด
        start: ตำแหน่งเริ่มต้นของ keyword

    Returns:
        True ถ้าเป็นบริบทอดีตที่แก้ไขแล้ว (ควรกรอง)
    """
    # ดู context ก่อน keyword และหลัง keyword อย่างชัดเจน เพื่อป้องกัน temporal bleeding
    window_start = max(0, start - 60)
    end = start + len(keyword)
    window_end = min(len(text), end + 80)
    
    preceding = text[window_start:end]
    after_keyword = text[end:window_end]

    # Check if has past marker strictly preceding or attaching to the keyword
    has_past = any(marker in preceding for marker in _TEMPORAL_PAST_MARKERS)

    # Check if has resolved marker following the keyword
    has_resolved = any(marker in after_keyword for marker in _TEMPORAL_RESOLVED_MARKERS)

    return has_past and has_resolved


def has_current_anaphoric_reassertion(text: str, start: int, keyword: str = "") -> bool:
    """Detect a current clause that reasserts a previously mentioned problem.

    Thai case notes often introduce a resolved family member and then refer to
    the same condition anaphorically, for example
    ``แม่เคยป่วยเป็นโรคซึมเศร้าแต่หายแล้ว แต่ปัจจุบันลูกสาวกำลังป่วยเป็นโรคเดียวกัน``.
    A keyword-only detector sees the historical mention, so this narrow rule
    preserves it when a later current clause explicitly says the condition is
    ongoing and the same disease is being referenced.
    """
    if not text:
        return False
    end = max(0, start) + len(keyword or "")
    tail = text[end:]
    current_markers = ("ปัจจุบัน", "ตอนนี้", "ขณะนี้", "กำลัง", "ยัง")
    if not any(marker in tail for marker in current_markers):
        return False
    same_condition = (
        "โรคเดียวกัน" in tail
        or "อาการเดียวกัน" in tail
        or "ภาวะเดียวกัน" in tail
    )
    active_state = any(marker in tail for marker in ("ป่วย", "มีอาการ", "เป็นโรค"))
    return same_condition and active_state


# ============================================================================
# P4.2: Informational Context Detection
# ============================================================================

_INFORMATIONAL_MARKERS = [
    # Reading/media
    'อ่าน', 'อ่านข่าว', 'อ่านแผ่นพับ', 'อ่านเอกสาร',
    'ข่าว', 'หนังสือพิมพ์', 'แผ่นพับ', 'โปสเตอร์', 'เอกสาร',

    # Screening/assessment
    'แบบคัดกรอง', 'แบบสอบถาม', 'แบบประเมิน', 'คำถาม',
    'มีคำถามว่า', 'ถามว่า',

    # Witnessing/testimony
    'พยาน', 'เตรียมให้ปากคำ', 'ในฐานะพยาน',

    # Media/games
    'เกม', 'เล่นเกม', 'ฉาก', 'มีฉาก',

    # Writing assignments
    'เขียนเรียงความ', 'เรียงความ', 'การบ้าน',
]

def is_informational_context(keyword: str, text: str, start: int) -> bool:
    """
    P4.2 — ตรวจว่า keyword อยู่ในบริบท informational/media หรือไม่

    Examples:
    - "อ่านข่าวยาเสพติดระบาด" → True
    - "แบบคัดกรองมีคำถามว่าเคยคิดฆ่าตัวตายหรือไม่" → True
    - "เล่นเกมที่มีฉากทำร้าย" → True
    - "ใช้ยาเสพติดจริง" → False

    Args:
        keyword: คำที่แมตช์
        text: ข้อความทั้งหมด
        start: ตำแหน่งเริ่มต้นของ keyword

    Returns:
        True ถ้าเป็นบริบท informational (ควรกรอง)
    """
    # ดู context ก่อนหน้า keyword (80 ตัวอักษร)
    window_start = max(0, start - 80)
    context = text[window_start:start + len(keyword)]

    return any(marker in context for marker in _INFORMATIONAL_MARKERS)


# ============================================================================
# P4.3: Occupational/Role Context Detection
# ============================================================================

_OCCUPATIONAL_MARKERS = [
    # Professional role
    'ในประวัติการทำงาน', 'เคยทำงาน', 'เคยดูแล',
    'ในฐานะ', 'เป็นพยาบาล', 'เป็นครู', 'เป็นอาสาสมัคร',

    # Caregiver role (non-self)
    'ดูแลผู้ป่วย', 'เคยดูแลผู้ป่วย',

    # Volunteer/training
    'อาสาสมัคร', 'เข้าร่วมกิจกรรม', 'อบรม', 'ฝึกอบรม',
]

def is_occupational_context(keyword: str, text: str, start: int) -> bool:
    """
    P4.3 — ตรวจว่า keyword อยู่ในบริบทอาชีพ/บทบาท ไม่ใช่ปัญหาส่วนตัว

    Examples:
    - "ในประวัติการทำงานเคยดูแลผู้ป่วยโรคจิต" → True
    - "เข้าร่วมกิจกรรมเตรียมงานสำหรับผู้พ้นโทษในฐานะอาสาสมัคร" → True
    - "เป็นโรคจิตเอง" → False

    Args:
        keyword: คำที่แมตช์
        text: ข้อความทั้งหมด
        start: ตำแหน่งเริ่มต้นของ keyword

    Returns:
        True ถ้าเป็นบริบทอาชีพ/บทบาท (ควรกรอง)
    """
    # ดู context ก่อนหน้า keyword (100 ตัวอักษร)
    window_start = max(0, start - 100)
    context = text[window_start:start + len(keyword)]

    return any(marker in context for marker in _OCCUPATIONAL_MARKERS)


# ============================================================================
# P2: Negation Scope Detection
# ============================================================================

# Negation markers ที่บ่งชี้การปฏิเสธ
_STRONG_NEGATION = [
    'ไม่ได้', 'ไม่เคย', 'ไม่มี', 'ไม่ใช่',
    'ปฏิเสธ', 'ยืนยันว่าไม่', 'บอกว่าไม่',
]

# Keywords ที่ "ไม่มี X" หมายถึง "ขาด X" ไม่ใช่ negation ของ X
_LACK_KEYWORDS = {
    'เงิน', 'รายได้', 'งาน', 'ที่อยู่', 'บ้าน', 'ญาติ',
    'อาหาร', 'น้ำ', 'ไฟฟ้า', 'ความรู้', 'การศึกษา',
}

# Abstract noun heads ที่ "ไม่มี <head>..." เป็น negation operator ชัดเจน
# ไม่ใช่ lack/absence — ตรงข้ามกับ _LACK_KEYWORDS ข้างบน
#
#   "ไม่มีปัญหาทางการเงิน"   = ไม่มีปัญหา (negation)   ≠ ขาดปัญหา
#   "ไม่มีเงิน"              = ขาดเงิน   (lack)        → ปัญหาจริง
#
# heads เหล่านี้จำเป็นเพราะ marker 'ไม่มี<head>' มีหางเป็น "หัวของ keyword"
# เอง จึงอยู่ที่/หลัง keyword_pos และไม่เคยปรากฏใน context_before
_ABSTRACT_NEGATION_HEADS = (
    'ปัญหา',
    'อาการ',
    'ความคิด',
)


def is_keyword_negated(keyword: str, text: str, keyword_pos: int) -> bool:
    """
    P2.1 — ตรวจว่า keyword ตำแหน่ง keyword_pos ถูก negate หรือไม่

    แนวทาง conservative: filter เฉพาะ strong negation ที่ชัดเจน
    ไม่แตะ "ไม่มี" + noun เพราะ ambiguous (อาจเป็น lack/absence ซึ่งคือปัญหาจริง)

    กฎ:
    - Strong negation: [ไม่ได้/ไม่เคย/ปฏิเสธ/บอกว่าไม่/ยืนยันว่าไม่]
      + <0-30 chars> + [keyword]
      → filter (เช่น "ไม่ได้ใช้สารเสพติด", "ไม่เคยคิดฆ่าตัวตาย")

    - "ไม่มี" + keyword → SKIP (ไม่ filter) เพราะ:
      • "ไม่มีเงิน" = lack of money (ปัญหาจริง)
      • "ไม่มีที่อยู่" = homelessness (ปัญหาจริง)
      • "ไม่มีงาน" = unemployment (ปัญหาจริง)
      แยกระหว่าง lack vs negation operator ทำไม่ได้อย่างแม่นยำด้วย rule-based

    - ข้อยกเว้น: "ไม่มี" + abstract_noun ที่ชัดเจนว่าเป็น negation:
      • "ไม่มีอาการ" + [โรค]
      • "ไม่มีความคิด" + [ฆ่าตัวตาย]
      • "ไม่มีปัญหา" + [ทางการเงิน]

    Args:
        keyword: คำสำคัญที่ตรวจพบ
        text: ข้อความต้นฉบับ
        keyword_pos: ตำแหน่งเริ่มต้นของ keyword

    Returns:
        True ถ้า keyword ถูก negate อย่างชัดเจน (ควร filter ออก)
    """
    if keyword_pos < 0 or keyword_pos >= len(text):
        return False

    # ตรวจ context ก่อนหน้า keyword (20 chars — tighter window)
    window_start = max(0, keyword_pos - 20)
    context_before = text[window_start:keyword_pos]

    # Thai double negation such as "ไม่ใช่ว่าไม่มีปัญหา..." re-asserts that
    # the issue exists.  Do this before checking the individual "ไม่มี" marker
    # so the affirmative clause is not incorrectly removed.
    if any(marker in context_before for marker in ("ไม่ใช่ว่าไม่มี", "ไม่ใช่ว่าไม่")):
        return False

    # Abstract-head negation: marker 'ไม่มี<head>' มีหางเป็น "หัวของ keyword"
    # เอง จึงอยู่ที่/หลัง keyword_pos และไม่เคยปรากฏใน context_before ต้อง probe
    # ข้อความที่ "คร่อม" keyword_pos แทน
    #
    #   text = "ผู้ป่วยไม่มีปัญหาทางการเงิน", keyword = "ปัญหาทางการเงิน" (pos=12)
    #   context_before = "ผู้ป่วยไม่มี"   → 'ไม่มีปัญหา' ไม่อยู่ในนี้ → พลาด
    #   span           = ทั้งวลี          → เจอที่ 7..17 ซึ่งคร่อม pos=12 → จับได้
    #
    # marker ต้องเริ่มก่อน keyword (marker_start < keyword_pos) เพื่อไม่ยิงผิดกับ
    # marker ที่อยู่คนละ clause ท้ายประโยค แล้วรับสองกรณี:
    #   overlap  — marker คร่อม keyword ("ไม่มีปัญหา" vs "ปัญหาทางการเงิน")
    #   precede  — marker จบก่อน keyword และห่างไม่เกิน 15 chars
    #              ("ไม่มีปัญหาทางการเงิน" vs keyword "การเงิน")
    span_end = min(len(text), keyword_pos + len(keyword))
    span = text[window_start:span_end]
    for head in _ABSTRACT_NEGATION_HEADS:
        marker = 'ไม่มี' + head
        search_from = 0
        while True:
            found = span.find(marker, search_from)
            if found < 0:
                break
            marker_start = window_start + found
            marker_end = marker_start + len(marker)
            if marker_start < keyword_pos:
                if marker_end >= keyword_pos:
                    return True  # overlap
                gap = text[marker_end:keyword_pos]
                if len(gap.strip()) < 15:
                    return True  # precede
            search_from = found + 1

    # Strong negation markers (เรียงจากยาวไปสั้น เพื่อ greedy match)
    # หมายเหตุ: 'ไม่มีอาการ'/'ไม่มีความคิด'/'ไม่มีปัญหา' ย้ายไปอยู่ใน
    # _ABSTRACT_NEGATION_HEADS ข้างบนแล้ว เพราะต้องเช็คแบบคร่อม keyword
    strong_markers = [
        'ยืนยันว่าไม่',
        'บอกว่าไม่',
        'ไม่ได้',
        'ไม่เคย',
        'ปฏิเสธ',
    ]

    # ตรวจว่า marker อยู่ใกล้ keyword (< 15 chars ระหว่างกลาง)
    for marker in strong_markers:
        if marker in context_before:
            marker_pos_in_context = context_before.rfind(marker)
            between = context_before[marker_pos_in_context + len(marker):]
            if len(between.strip()) < 15:
                # "ไม่ได้รับเงิน", "ไม่ได้ส่งประกันสังคม" และ "ไม่ได้จ่าย
                # เงินทดแทน" เป็นเหตุการณ์ที่ก่อให้เกิดปัญหา ไม่ใช่การปฏิเสธ
                # ปัญหา คงไว้ให้ taxonomy/context rules ตัดสินต่อ
                if marker == 'ไม่ได้' and between.strip().startswith((
                    'รับ', 'ส่ง', 'จ่าย', 'ชำระ', 'ทำงาน', 'เรียน', 'ไป', 'ดูแล'
                )):
                    continue
                return True

    # Generic "ไม่" — แต่ skip ถ้าเป็น "ไม่มี" (ambiguous lack/absence)
    if 'ไม่' in context_before:
        # ตรวจว่า "ไม่" ตัวนี้เป็นส่วนหนึ่งของ "ไม่มี" หรือไม่
        not_pos = context_before.rfind('ไม่')
        # ถ้าหลัง "ไม่" ตามด้วย "มี" → skip (อาจเป็น lack)
        after_not = text[window_start + not_pos + 3:keyword_pos]  # 3 = len("ไม่")
        if after_not.strip().startswith('มี'):
            return False  # "ไม่มี" + noun → ไม่ filter
        # ไม่ใช่ "ไม่มี" → เป็น negation ธรรมดา
        between = context_before[not_pos + 3:]
        if len(between.strip()) < 15:
            # Generic "ไม่" is only a denial when it modifies a state/action
            # whose absence negates the problem. "ไม่ส่ง/ไม่จ่าย/ไม่ช่วย" are
            # adverse events and must remain detectable (e.g. labour rights).
            denial_cues = (
                'คิด', 'เป็น', 'มี', 'ใช้', 'ดื่ม', 'ถูก', 'เคย', 'พบ',
                'ต้องการ', 'อยาก', 'ทราบ', 'เข้าใจ', 'ยอมรับ',
            )
            if between.strip().startswith(denial_cues):
                return True

    return False


def filter_negated_keywords(
    problems: List['DetectedProblem'],
    text: str
) -> List['DetectedProblem']:
    """
    P2.2 — กรอง keyword ที่ถูก negate ออกจาก DetectedProblem
    ถ้าหลังกรองแล้วไม่มี keyword เหลือ → ตัด problem ออกทั้งหมด
    ถ้ายังมี keyword เหลือ → เก็บ problem ไว้

    Args:
        problems: รายการ DetectedProblem จาก L1
        text: ข้อความต้นฉบับ

    Returns:
        รายการ DetectedProblem ที่ผ่านการกรอง negation
    """
    filtered = []

    for prob in problems:
        # ตรวจทุก keyword ที่แมตช์
        matched_keywords = prob.matched_keywords if hasattr(prob, 'matched_keywords') else []

        if not matched_keywords:
            # ไม่มี matched_keywords → เก็บไว้ (อาจมาจาก L2 หรือ context rule)
            filtered.append(prob)
            continue

        # หา keyword ที่ไม่ถูก negate
        surviving_keywords = []
        text_lower = text.lower()
        for kw in matched_keywords:
            # หาตำแหน่งของ keyword ในข้อความ (case-insensitive)
            kw_lower = kw.lower()
            positions = find_word_boundary_occurrences(text_lower, kw_lower)

            # เช็คว่า keyword ถูก negate ที่ทุกตำแหน่งหรือไม่
            all_negated = True
            for pos in positions:
                if not is_keyword_negated(kw_lower, text_lower, pos):
                    all_negated = False
                    break

            # ถ้า keyword มีตำแหน่งที่ไม่โดน negate → เก็บไว้
            if not all_negated:
                surviving_keywords.append(kw)
            else:
                logger.debug(
                    f"P2: Removed negated keyword '{kw}' from {prob.code}"
                )

        # ถ้ายังมี keyword เหลือ → เก็บ problem (อัพเดต matched_keywords)
        if surviving_keywords:
            prob.matched_keywords = surviving_keywords
            filtered.append(prob)
        else:
            logger.debug(
                f"P2: Filtered entire problem {prob.code} — all keywords negated"
            )

    return filtered


# ---------------------------------------------------------------------------
# Code notation normalization
#
# taxonomy กับ ground truth เขียนรหัส ICD คนละรูปได้ เช่น taxonomy เก็บช่วง
# "F32-F33" แต่ผู้บันทึกเขียน "F32" หรือ "F32.3"; taxonomy เก็บ "Z61.0" แต่
# ผู้บันทึกเขียน "Z61" กฎด้านล่าง derive ความสัมพันธ์จากรูปแบบรหัสเอง
# (block letter + ตัวเลข + ทศนิยม) จึงรองรับช่วง/รหัสย่อยที่จะเพิ่มในอนาคต
# โดยไม่ต้องมาไล่แก้ตารางแมปมือ
# ---------------------------------------------------------------------------

_ICD_RANGE_RE = re.compile(r"^([A-Z])(\d+)\s*-\s*([A-Z]?)(\d+)$")
_ICD_CODE_RE = re.compile(r"^([A-Z])(\d+)(?:\.(\d+))?$")


def _parse_icd_range(code: str) -> Optional[Tuple[str, int, int]]:
    """แยกรหัสช่วง เช่น 'F32-F33' -> ('F', 32, 33); คืน None ถ้าไม่ใช่ช่วง"""
    match = _ICD_RANGE_RE.match(code.strip().upper())
    if not match:
        return None
    letter, low, end_letter, high = match.groups()
    if end_letter and end_letter != letter:
        return None
    return letter, int(low), int(high)


def _parse_icd_code(code: str) -> Optional[Tuple[str, int]]:
    """แยกรหัสเดี่ยว เช่น 'F32.3' -> ('F', 32); คืน None ถ้าไม่ใช่รูปแบบ ICD"""
    match = _ICD_CODE_RE.match(code.strip().upper())
    if not match:
        return None
    return match.group(1), int(match.group(2))


def codes_refer_to_same_problem(code_a: str, code_b: str) -> bool:
    """รหัสสองตัวหมายถึงปัญหาเดียวกันหรือไม่ (ต่างแค่รูปการเขียน)

    ครอบคลุมสามรูปแบบที่ derive ได้จากตัวรหัส:
      1. เหมือนกันตรงตัว
      2. รหัสเดี่ยวอยู่ในรหัสช่วง — 'F32', 'F32.3' อยู่ใน 'F32-F33'
      3. รหัสหนึ่งเป็น parent ของอีกตัว — 'Z61' กับ 'Z61.0'
    """
    a = (code_a or "").strip().upper()
    b = (code_b or "").strip().upper()
    if not a or not b:
        return False
    if a == b:
        return True

    for first, second in ((a, b), (b, a)):
        span = _parse_icd_range(first)
        if span is None:
            continue
        letter, low, high = span
        parsed = _parse_icd_code(second)
        if parsed and parsed[0] == letter and low <= parsed[1] <= high:
            return True

    # parent ↔ descendant เท่านั้น เช่น 'Z61' กับ 'Z61.0'
    # ห้ามจับรหัสพี่น้อง (เช่น L89.3 ระยะ 3 กับ L89.4 ระยะ 4, T74.1 ทำร้ายร่างกาย
    # กับ T74.2 ล่วงละเมิดทางเพศ) เพราะเป็นปัญหาต่างกันจริง ไม่ใช่คนละรูปการเขียน
    if _parse_icd_code(a) and _parse_icd_code(b):
        a_stem, _, a_sub = a.partition(".")
        b_stem, _, b_sub = b.partition(".")
        if a_stem == b_stem and (not a_sub or not b_sub):
            return True
    return False


def resolve_code_to_taxonomy(code: str, taxonomy_codes: Iterable[str]) -> Optional[str]:
    """หา key ใน taxonomy ที่ตรงกับรหัสที่ให้มา โดยยอมรับรูปการเขียนที่ต่างกัน

    คืน key ที่ตรงตัวก่อน ถ้าไม่มีจึงหาตัวที่หมายถึงปัญหาเดียวกัน โดยเลือก
    ตัวที่เจาะจงที่สุด (ความยาวรหัสมากสุด) เพื่อให้ผลลัพธ์ไม่ขึ้นกับลำดับ dict
    """
    if not code:
        return None
    target = code.strip().upper()
    candidates = list(taxonomy_codes)
    for candidate in candidates:
        if candidate.strip().upper() == target:
            return candidate

    matches = [c for c in candidates if codes_refer_to_same_problem(target, c)]
    if not matches:
        return None
    return max(matches, key=lambda c: (len(c), c))


REFERENCE_TERMS = [
    "เขา", "เธอ", "รายนี้", "รายดังกล่าว", "รายเดิม",
    "คนนี้", "คนดังกล่าว", "คนเดิม",
]

DOCUMENT_REVIEW_CODES = {"1302", "1304", "1306", "1307"}
DOCUMENT_REVIEW_HINTS = [
    "ตรวจเอกสาร", "เอกสาร", "ทะเบียน", "สัญชาติ", "พาสปอร์ต", "วีซ่า",
    "สิทธิ", "ประกันสังคม", "บัตรทอง", "ใบส่งต่อ", "ขึ้นทะเบียน",
]

# ---------------------------------------------------------------------------
# Temporal lexicons — split along 5 independent axes.
#
# The previous single PAST_RESOLVED_MARKERS list conflated "happened in the
# past" with "no longer a problem", so any past reference (เคย / เมื่อ) silently
# filtered a code out even with no evidence of resolution. Keeping the axes
# separate lets the resolver compose them, so unseen phrasings are handled by
# the composition rules rather than needing a new literal per case.
# ---------------------------------------------------------------------------

# Axis 1: past-time reference only — says WHEN, says nothing about resolution.
PAST_TIME_MARKERS = [
    "เคย", "เมื่อก่อน", "ในอดีต", "อดีต", "สมัยก่อน", "แต่ก่อน",
    "ปีที่แล้ว", "ปีก่อน", "เดือนที่แล้ว", "เดือนก่อน",
    "สัปดาห์ที่แล้ว", "สัปดาห์ก่อน", "วันก่อน", "ก่อนหน้านี้",
    "ครั้งนั้น", "ตอนนั้น", "ช่วงนั้น",
]

# Axis 2: recent-past reference — grammatically past, semantically current.
# Guards against "ทำร้ายเมื่อคืนนี้" being read as an old, settled event.
RECENT_PAST_MARKERS = [
    "เมื่อคืน", "คืนนี้", "เมื่อวาน", "เมื่อวานนี้", "เมื่อเช้า", "เช้านี้",
    "วันนี้", "เมื่อสักครู่", "สักครู่", "เพิ่ง", "เพิ่งจะ", "ล่าสุด",
    "เมื่อไม่นาน", "ไม่นานมานี้", "สัปดาห์นี้", "เดือนนี้", "ระยะนี้",
    "ช่วงนี้", "ตอนนี้เอง",
]

# Axis 3: explicit resolution / cessation of the problem itself.
RESOLUTION_MARKERS = [
    # Recovery
    "หายแล้ว", "หายดีแล้ว", "ดีขึ้นแล้ว", "รักษาจนหาย",
    "ได้รับการรักษาจนหาย", "ไม่เป็นอีกแล้ว", "ไม่มีอาการแล้ว",
    "อาการดีขึ้น", "ทุเลาแล้ว", "ฟื้นตัวแล้ว",
    # Relationship ended
    "หย่ากันแล้ว", "หย่ากันไปแล้ว", "หย่าแล้ว", "แยกทางกันแล้ว",
    "แยกทางแล้ว", "เลิกกันแล้ว", "เสียชีวิตแล้ว", "เสียชีวิตไปแล้ว",
    "ตายไปแล้ว", "เสียไปแล้ว", "ไม่ได้อยู่ด้วยกันแล้ว",
    "ไม่ได้พบกันแล้ว", "ไม่ได้เจออีกแล้ว",
    # Action stopped
    "แต่ก็ไม่ได้ทำ", "แต่ไม่ได้ทำ", "แต่ไม่ได้กระทำ", "ไม่ได้ทำอีกแล้ว",
    "หยุดทำแล้ว", "เลิกทำแล้ว", "เลิกไปแล้ว", "เลิกได้แล้ว", "เลิกแล้ว",
    "ไม่ได้ดื่มอีกแล้ว", "ไม่ดื่มแล้ว", "เลิกดื่มแล้ว", "หยุดแล้ว",
    # Generic closure
    "แก้ไขแล้ว", "คลี่คลายแล้ว", "ยุติแล้ว", "สิ้นสุดแล้ว", "จบแล้ว",
    "ได้รับการช่วยเหลือแล้ว", "ช่วยเหลือแล้ว",
]

# Axis 4: present-time deictics — neutral pointers to "now". On their own they
# do NOT mean the problem persists; polarity comes from what follows them.
PRESENT_DEICTIC_MARKERS = ["ปัจจุบัน", "ตอนนี้", "ขณะนี้", "ทุกวันนี้", "เวลานี้"]

# Axis 5: genuinely ongoing/recurring aspect markers.
ONGOING_MARKERS = [
    "กำลัง", "อยู่ในขณะนี้", "ยังคง", "ยัง", "ต่อเนื่อง", "เรื่อยมา",
    "ทุกวัน", "เสมอ", "เป็นประจำ", "บ่อยครั้ง", "หลายครั้ง", "ทุกครั้ง",
    "ซ้ำ ๆ", "ไม่หยุด", "มาตลอด", "ตลอดมา",
]

# Positive / problem-free state words. Composed with a present deictic these
# signal resolution, which generalises past the handful of exact phrases the
# old RESOLVED_WITH_PRESENT list enumerated.
POSITIVE_STATE_TERMS = [
    "หาย", "ดีขึ้น", "ปกติ", "ทุเลา", "ฟื้นตัว", "แข็งแรง", "สุขภาพดี",
    "ปลอดภัย", "พ้นภัย", "มั่นคง", "มีความสุข", "สบายดี", "สุขสบาย",
    "ราบรื่น", "ไม่มีปัญหา", "ไม่มีอาการ", "ไม่มีความเสี่ยง",
    "แต่งงานใหม่", "เริ่มต้นใหม่", "ตั้งตัวได้", "ดูแลดี", "ดูแลได้ดี",
    "รับผิดชอบ", "เลี้ยงดู", "มีงานทำ", "มีรายได้", "พึ่งพาตนเองได้",
    "ช่วยเหลือตัวเองได้", "ใช้ชีวิตปกติ", "กลับมาดูแล", "กลับมาแล้ว",
]

# Backward-compatible union: any single signal that a problem may be historical.
PAST_RESOLVED_MARKERS = PAST_TIME_MARKERS + RESOLUTION_MARKERS

# Characters after a present deictic that still count as its predicate. Wide
# enough for a Thai clause, narrow enough not to reach the next sentence.
_DEICTIC_WINDOW = 60

# Parent-Child Relationship Indicators
PARENT_CHILD_ACTORS = {
    "parent": ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง", "แม่ของเด็ก", "พ่อของเด็ก",
               "พ่อแม่", "บิดามารดา", "ปู่", "ย่า", "ตา", "ยาย"],
    "child": ["ลูก", "บุตร", "ลูกชาย", "ลูกสาว", "เด็ก", "ทารก", "ลูกของตน", "บุตรของตน", "ลูกเลี้ยง",
              "หลาน", "ทารก", "เด็กทารก"]
}

# Spouse Relationship Indicators
SPOUSE_ACTORS = ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "คู่รัก", "ผัว", "เมีย", "สามีภรรยา", "ภริยา", "คู่ชีวิต"]

# Self-reference Indicators (for X60-X84, self-harm)
SELF_REFERENCE_INDICATORS = ["ตัวเอง", "ตนเอง", "ฉัน", "ผม", "ดิฉัน", "ข้าพเจ้า", "ตน", "ตัวของตนเอง"]

# Violence/Harm Action Keywords
VIOLENCE_KEYWORDS = ["ทำร้าย", "ทุบตี", "ตี", "เตะ", "ทารุณ", "รุนแรง", "ทำร้ายร่างกาย", "ทอดทิ้ง",
                     "ละเลย", "บีบคอ", "ฟาด", "ตบ", "ผลักล้ม", "ทำให้บาดเจ็บ"]


def classify_review_status_dict(item: Dict, *, filtered: bool = False, baseline: bool = False) -> Dict:
    code = str(item.get("code") or "")
    confidence = float(item.get("confidence", 0.0) or 0.0)
    detection_level = str(item.get("detection_level") or "")
    context_valid = bool(item.get("context_valid", True))
    reasoning_bits = " ".join(
        str(item.get(field, "") or "")
        for field in ("reasoning", "validation_notes", "polarity_reason")
    ).lower()
    needs_documents = code in DOCUMENT_REVIEW_CODES or any(hint in reasoning_bits for hint in DOCUMENT_REVIEW_HINTS)

    if filtered:
        if needs_documents:
            status = "verify_documents"
            label = "Verify Documents"
            action = "verify_documents"
            note = "ยังไม่ควรสรุปจนกว่าจะตรวจเอกสารหรือสิทธิที่เกี่ยวข้อง"
            tone = "warning"
        elif baseline:
            status = "baseline_filtered"
            label = "Baseline Filtered"
            action = "baseline_preview"
            note = "เป็น candidate จาก baseline preview ที่ยังไม่ควรใช้สรุปเป็นผลยืนยัน"
            tone = "neutral"
        else:
            status = "filtered"
            label = "Filtered"
            action = "discard"
            note = "ระบบลดน้ำหนักหรือคัดออกจากผลลัพธ์สุดท้าย"
            tone = "neutral"
        return {
            **item,
            "review_status": status,
            "review_label": label,
            "review_action": action,
            "review_note": note,
            "review_tone": tone,
        }

    if baseline:
        status = "baseline_candidate"
        label = "Baseline Candidate"
        action = "baseline_preview"
        note = "แสดงเป็น lexical/context preview ของ baseline ยังไม่ถือเป็นผลยืนยัน"
        tone = "neutral"
    elif needs_documents:
        status = "verify_documents"
        label = "Verify Documents"
        action = "verify_documents"
        note = "มีสัญญาณปัญหา แต่ควรยืนยันด้วยเอกสารหรือหลักฐานสิทธิ"
        tone = "warning"
    elif context_valid and confidence >= 0.6 and detection_level in {"L1", "L2"}:
        status = "confirmed"
        label = "Confirmed"
        action = "keep"
        note = "บริบทและความเชื่อมั่นเพียงพอสำหรับสรุปเป็นปัญหาหลัก"
        tone = "live"
    else:
        status = "needs_review"
        label = "Needs Review"
        action = "human_review"
        note = "ควรให้ผู้ใช้หรือผู้เชี่ยวชาญทบทวนบริบทเพิ่มเติม"
        tone = "warning"

    return {
        **item,
        "review_status": status,
        "review_label": label,
        "review_action": action,
        "review_note": note,
        "review_tone": tone,
    }

# =============================================================================
# CONTEXT RULES - Data-Driven, ไม่ Hardcode เฉพาะปัญหาใดปัญหาหนึ่ง
# =============================================================================

# =============================================================================
# CATEGORY SEMANTIC PROFILES (สถาปัตยกรรมมิติความหมายระดับหมวดหมู่)
# กำหนด Semantic Facets, Relational Scope, Required Context, และ Fallback Subsumption
# ครอบคลุมทั้ง 17 หมวดหมู่ปัญหา และกลุ่มรหัสวินิจฉัย ICD-10
# =============================================================================
CATEGORY_SEMANTIC_PROFILES = {
    # หมวด 01: ปัญหาคู่สมรสและการครองเรือน
    "01": {
        "category_name": "ปัญหาคู่สมรสและการครองเรือน",
        "relational_scope": "spouse",
        "required_actors": ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "สามีภรรยา", "คู่รัก", "แต่งงาน", "สามีตัวเอง", "ภรรยาตัวเอง", "ผัว", "เมีย", "คู่ชีวิต"],
        "conflicting_actors": ["ลูก", "บุตร", "เด็ก", "หลาน"],
        "exclude_if_self": True,
        "generic_fallback_codes": ["0107"],
    },
    
    # หมวด 02: ปัญหาระหว่างบิดา มารดา บุตร
    "02": {
        "category_name": "ปัญหาระหว่างบิดา มารดา บุตร",
        "relational_scope": "parent_child",
        "required_actors": ["พ่อ", "แม่", "บิดา", "มารดา", "ลูก", "บุตร", "ลูกชาย", "ลูกสาว", "พ่อเลี้ยง", "แม่เลี้ยง", "ผู้ปกครอง", "เด็ก", "หลาน"],
        "exclude_if_self": True,
        "generic_fallback_codes": ["0209"],
    },
    
    # หมวด 03: ปัญหาความแตกแยกในครอบครัว
    "03": {
        "category_name": "ปัญหาความแตกแยกในครอบครัว",
        "relational_scope": "family_structural",
        "required_actors": [
            "ครอบครัว", "บ้านแตก", "หย่า", "แยกกัน", "ทิ้ง",
            "สามี", "ภรรยา", "คู่สมรส", "ผัว", "เมีย", "พ่อ", "แม่", "ลูก", "หย่าร้าง"
        ],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0305"],
    },
    
    # หมวด 04: ปัญหาความสัมพันธ์ระหว่างเครือญาติ
    "04": {
        "category_name": "ปัญหาความสัมพันธ์ระหว่างเครือญาติ",
        "relational_scope": "extended_kin",
        "required_actors": ["ญาติ", "ปู่", "ย่า", "ตา", "ยาย", "ลุง", "ป้า", "น้า", "อา", "พี่", "น้อง", "หลาน", "เครือญาติ"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0403"],
    },
    
    # หมวด 05: ปัญหาความรัก
    "05": {
        "category_name": "ปัญหาความรัก",
        "relational_scope": "romantic_partner",
        "required_actors": ["แฟน", "คนรัก", "คู่รัก", "คนคุย", "กิ๊ก", "คนรักเก่า", "ชีวิตคู่"],
        "requires_problem_evidence": True,
        "problem_indicators": [
            "อกหัก", "เลิก", "นอกใจ", "คบซ้อน", "ทะเลาะ", "ผิดหวัง", "ตัดสัมพันธ์",
            "บอกเลิก", "ไม่เข้าใจกัน", "ทิ้ง", "กลัว", "วิตกกังวล", "ระแวง", "ถูกหลอก"
        ],
        "neutral_indicators": ["มีแฟน", "คบกัน", "แฟน"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0507"],
    },

    # หมวด 06: ปัญหาทางเพศ
    "06": {
        "category_name": "ปัญหาทางเพศ",
        "relational_scope": "sexual_issues",
        "required_actors": [],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0605"],
    },
    
    # หมวด 07: ปัญหาภาระในการดูแลผู้เจ็บป่วย/ผู้พิการ/ผู้สูงอายุ
    "07": {
        "category_name": "ปัญหาภาระในการดูแลผู้เจ็บป่วย/ผู้พิการ/ผู้สูงอายุ",
        "relational_scope": "caregiver_burden",
        "required_actors": ["ผู้ป่วย", "ผู้พิการ", "ผู้สูงอายุ", "ดูแล", "พยาบาล", "เฝ้าไข้", "ติดเตียง", "ช่วยเหลือตัวเองไม่ได้", "คนแก่"],
        "requires_problem_evidence": True,
        "problem_indicators": ["ภาระ", "เหนื่อย", "ไม่ไหว", "ไม่มีคนช่วย", "ไม่มีเวลา", "พักผ่อนไม่พอ", "ลำบาก", "เครียด", "ล้า", "รับภาระ"],
        "neutral_indicators": ["ดูแล", "ช่วยดูแล", "เป็นผู้ดูแล", "คอยดูแล"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0703"],
    },

    # หมวด 08: ปัญหาที่อยู่อาศัย/สภาพแวดล้อม
    "08": {
        "category_name": "ปัญหาที่อยู่อาศัย/สภาพแวดล้อม",
        "relational_scope": "housing_environment",
        "required_actors": [],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0803"],
    },

    # หมวด 09: ปัญหาที่เกิดจากบุคคลอื่นนอกครอบครัว
    "09": {
        "category_name": "ปัญหาที่เกิดจากบุคคลอื่นนอกครอบครัว",
        "relational_scope": "external_community",
        "required_actors": ["เพื่อนบ้าน", "เพื่อนร่วมงาน", "เพื่อน", "เจ้าหนี้", "นายจ้าง", "คนอื่น", "คนนอก", "ผู้พักร่วม", "เจ้าของบ้านเช่า", "ชุมชน"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["0903"],
    },
    
    # หมวด 10: ปัญหาการเงิน
    "10": {
        "category_name": "ปัญหาการเงิน",
        "relational_scope": "financial_distress",
        "requires_problem_evidence": True,
        "problem_indicators": [
            "หนี้", "หนี้สิน", "ไม่มีเงิน", "เงินไม่พอ", "รายได้ไม่พอ", "ค้างชำระ", "ค่าเช่า",
            "กู้ยืม", "ดอกเบี้ย", "ขาดแคลน", "ยากจน", "ขัดสน", "ไม่พอจ่าย", "หมุนเงิน"
        ],
        "neutral_indicators": ["เงิน", "การเงิน", "จ่ายเงิน", "ได้รับเงิน"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1005"],
    },
    
    # หมวด 11: ปัญหาการศึกษา
    "11": {
        "category_name": "ปัญหาการศึกษา",
        "relational_scope": "education_issues",
        "requires_problem_evidence": True,
        "problem_indicators": [
            "เรียนไม่จบ", "ออกจากโรงเรียน", "ไม่ได้เรียน", "ขาดเรียน", "โดดเรียน", "ไม่มีค่าเทอม",
            "มีปัญหาการเรียน", "เกเร", "ไม่สนใจเรียน", "สอบตก", "ไม่อยากไปโรงเรียน", "ไม่อยากเรียน", "เบื่อเรียน"
        ],
        "neutral_indicators": ["เรียน", "การศึกษา", "กำลังเรียน", "จบชั้น"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1106"],
    },
    
    # หมวด 12: ปัญหาการประกอบอาชีพ
    "12": {
        "category_name": "ปัญหาการประกอบอาชีพ",
        "relational_scope": "occupational_issues",
        "requires_problem_evidence": True,
        "problem_indicators": [
            "ว่างงาน", "ตกงาน", "ไม่มีงาน", "ทำงานไม่ได้", "งานไม่มั่นคง", "ถูกเลิกจ้าง",
            "ถูกไล่ออก", "เปลี่ยนงานบ่อย", "หางานไม่ได้", "ไม่มีอาชีพ", "ถูกกดขี่", "เอาเปรียบ", "ไม่จ่ายค่าแรง"
        ],
        "neutral_indicators": ["อาชีพ", "ทำงาน", "รับจ้าง", "ขายของ", "เดิมทำงาน", "ประกอบอาชีพ"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1205"],
    },

    # หมวด 13: ปัญหาทางกฎหมาย
    "13": {
        "category_name": "ปัญหาทางกฎหมาย",
        "relational_scope": "legal_dispute",
        "requires_problem_evidence": True,
        "problem_indicators": [
            "คดี", "ฟ้อง", "ศาล", "จับ", "จำคุก", "คุมประพฤติ", "ผิดกฎหมาย", "ต่างด้าว",
            "ไร้สัญชาติ", "ไม่มีเอกสาร", "ประกันสังคม", "ถูกฟ้อง", "ถูกจับ", "ละเมิดสิทธิ"
        ],
        "neutral_indicators": ["กฎหมาย", "ประเทศ", "สัญชาติ"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1307"],
    },

    # หมวด 14: ปัญหาที่เป็นอุปสรรคต่อการดูแลสุขภาพ
    "14": {
        "category_name": "ปัญหาที่เป็นอุปสรรคต่อการดูแลสุขภาพ",
        "relational_scope": "healthcare_barrier",
        "requires_problem_evidence": True,
        "problem_indicators": [
            "ไม่มีสิทธิ", "ไม่มีเงินรักษา", "ไม่ยอมรักษา", "ขาดยา", "เดินทางลำบาก",
            "ไม่มีคนพาไป", "ปฏิเสธการรักษา", "สิทธิบัตรทอง", "ถูกปฏิเสธสิทธิ"
        ],
        "neutral_indicators": ["รักษา", "โรงพยาบาล", "สุขภาพ"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1408"],
    },

    # หมวด 15: ปัญหาความเชื่อ วัฒนธรรม และการเมือง
    "15": {
        "category_name": "ปัญหาความเชื่อ วัฒนธรรม และการเมือง",
        "relational_scope": "cultural_conflict",
        "requires_problem_evidence": True,
        "problem_indicators": ["ขัดแย้ง", "ถูกรังเกียจ", "ไม่ยอมรับ", "เลือกปฏิบัติ", "ความเชื่อ", "ไสยศาสตร์", "กีดกัน"],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1505"],
    },

    # หมวด 16: ปัญหาสารเสพติด
    "16": {
        "category_name": "ปัญหาสารเสพติด",
        "relational_scope": "substance_use",
        "check_temporal_context": True,
        "required_actors": [],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1603"],
    },

    # หมวด 17: ปัญหาปรากฏการณ์ทางสังคม/จิตสังคมอื่นๆ
    "17": {
        "category_name": "ปัญหาปรากฏการณ์ทางสังคม/จิตสังคมอื่นๆ",
        "relational_scope": "social_phenomena",
        "required_actors": [],
        "exclude_if_self": False,
        "generic_fallback_codes": ["1709"],
    },
    
    # หมวด F: โรคทางจิตเวช (ICD-10)
    "F": {
        "category_name": "โรคทางจิตเวช (ICD-10)",
        "relational_scope": "psychiatric_mental_health",
        "check_temporal_context": True,
        "required_actors": [],
        "exclude_if_other_actor": True,
        "generic_fallback_codes": ["F99"],
    },

    # หมวด T: กลุ่มอาการจากการถูกกระทำ (ICD-10)
    "T": {
        "category_name": "กลุ่มอาการจากการถูกทารุณกรรม (ICD-10)",
        "relational_scope": "maltreatment_syndrome",
        "requires_passive": True,
        "check_temporal_context": True,
        "generic_fallback_codes": ["T74"],
    },

    # หมวด X: การทำร้ายตนเอง (ICD-10)
    "X": {
        "category_name": "การทำร้ายตนเอง (ICD-10)",
        "relational_scope": "self_harm",
        "requires_self_reference": True,
        "check_temporal_context": True,
        "generic_fallback_codes": [],
    },

    # หมวด Z: ปัญหาอื่นๆ (ICD-10)
    "Z": {
        "category_name": "ปัญหาอื่นๆ (ICD-10)",
        "relational_scope": "general_social_economic",
        "required_actors": [],
        "exclude_if_other_actor": True,
        "generic_fallback_codes": ["Z59", "Z63", "Z65.9"],
    },
}

# Alias for backwards compatibility
CATEGORY_CONTEXT_RULES = CATEGORY_SEMANTIC_PROFILES

# Validation rule keys the context validator understands.
# Any key a taxonomy entry declares under "context_validation" must appear here,
# otherwise it is ignored with a warning instead of silently doing nothing.
# When adding a new validation behaviour, register its key here as well.
RULE_KEYS = frozenset({
    # Gate flags - turn a validation branch on for a code
    "check_temporal_context",
    "requires_self_reference",
    "requires_passive",
    "requires_spouse_relationship",
    "requires_spouse_communication_context",
    "requires_parent_child_relationship",
    "requires_parenting_context",
    "requires_disinterest_behavior_context",
    "requires_romantic_context",
    "requires_distress_context",
    "requires_external_harm_context",
    "requires_external_relationship_context",
    "requires_caregiver_burden_context",
    "requires_education_impairment_context",
    "requires_education_problem_context",
    "requires_occupation_problem_context",
    "requires_financial_context",
    "requires_healthcare_rights_context",
    "requires_labor_rights_context",
    "requires_legal_issue_context",
    "requires_migration_context",
    "requires_problem_evidence",
    "relational_scope",
    # Lexicons / thresholds consumed by the branches above
    "self_indicators",
    "passive_indicators",
    "spouse_actors",
    "parent_actors",
    "child_victims",
    "partner_terms",
    "external_terms",
    "communication_indicators",
    "parenting_indicators",
    "disinterest_indicators",
    "external_stressor_indicators",
    "generic_keywords",
    "violence_indicators",
    "distress_indicators",
    "impact_indicators",
    "impairment_indicators",
    "issue_indicators",
    "problem_indicators",
    "learning_indicators",
    "migration_indicators",
    "non_migration_contexts",
    "country_terms",
    "denial_indicators",
    "neutral_indicators",
    "mild_indicators",
    "severity_indicators",
    "stressor_indicators",
    "required_actors",
    "conflicting_actors",
    "exclude_if_self",
    "exclude_if_other_actor",
    "minimum_signal_count",
    "generic_fallback_codes",
    # Cross-code arbitration
    "conflicting_codes",
    "prefer_specific_codes",
})

# Context Rules สำหรับ Code เฉพาะที่ต้องการความระวังเป็นพิเศษ
# ใช้สำหรับ codes ที่มี keywords คล้ายกันแต่หมายความต่างกัน
SPECIFIC_CODE_RULES = {
    # 0101: ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส
    "0101": {
        "requires_spouse_communication_context": True,
        "spouse_actors": ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "ผัว", "เมีย", "คู่รัก"],
        "parent_actors": ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง"],
        "child_victims": ["ลูก", "บุตร", "เด็ก", "หลาน"],
        "communication_indicators": [
            "สื่อสาร", "พูดคุย", "ไม่พูดกัน", "พูดไม่เข้าใจ", "ทะเลาะ", "ด่า", "ว่า",
            "พูดรุนแรง", "หยาบคาย", "ประชด", "ตำหนิ", "ไม่รับฟัง", "ไม่ยอมฟัง", "เถียง", "ไม่เข้าใจกัน"
        ],
        "conflicting_codes": ["0202", "0206"],
    },

    # 0102: ความรุนแรงระหว่างคู่สมรส
    "0102": {
        "requires_spouse_relationship": True,
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่แก้ไขแล้วหรือไม่
        "spouse_actors": ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "ผัว", "เมีย", "คู่รัก"],
        "violence_indicators": ["ทำร้าย", "ทุบตี", "ตี", "เตะ", "ทารุณ", "รุนแรง", "ทำร้ายร่างกาย"],
        "conflicting_codes": ["0206", "X60-X84"],  # ห้ามปะปนกับทารุณกรรมต่อบุตรหรือทำร้ายตัวเอง
    },

    # 0202: ปัญหาการอบรมเลี้ยงดูบุตร
    "0202": {
        "requires_parenting_context": True,
        "parent_actors": ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง"],
        "child_victims": ["ลูก", "บุตร", "เด็ก", "หลาน"],
        "parenting_indicators": [
            "ไม่สนใจ", "สนใจน้อย", "ไม่มีเวลา", "ไม่มีเวลาให้", "เลี้ยงดู", "ปล่อยปละละเลย",
            "ทอดทิ้ง", "ไม่ดูแล", "ตามใจ", "ขัดแย้งการเลี้ยงดู", "ปกป้องเกิน", "ให้ความสนใจน้อย"
        ],
    },

    # 0206: การกระทำทารุณกรรมต่อบุตร
    "0206": {
        "requires_parent_child_relationship": True,
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่แก้ไขแล้วหรือไม่
        "parent_actors": ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง", "แม่ของเด็ก", "พ่อของเด็ก"],
        "child_victims": ["ลูก", "บุตร", "ลูกชาย", "ลูกสาว", "เด็ก", "ลูกของตน"],
        "violence_indicators": ["ทำร้าย", "ทุบตี", "ตี", "เตะ", "ทารุณ", "ทำร้ายร่างกาย", "ทอดทิ้ง", "ละเลย"],
        "conflicting_codes": ["0102", "X60-X84"],  # ห้ามปะปนกับความรุนแรงคู่สมรสหรือทำร้ายตัวเอง
    },

    # X60-X84: ทำร้ายตัวเอง/ฆ่าตัวตาย
    "X60-X84": {
        "requires_self_reference": True,  # ต้องอ้างถึงตัวเอง
        "self_indicators": ["ตัวเอง", "ตนเอง", "ฉัน", "ผม", "ตาย", "ไม่อยากมีชีวิต", "ไม่อยากอยู่"],
        "check_temporal_context": True,  # ต้องตรวจสอบว่าเป็นปัจจุบันหรืออดีต
        "conflicting_codes": ["0102", "0206", "T74"],  # codes ที่ keywords คล้ายกัน
    },
    
    # T74: ทารุณกรรม - ต้องเป็นการถูกกระทำ
    "T74": {
        "requires_passive": True,  # ต้องเป็น passive voice
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่แก้ไขแล้วหรือไม่
        "passive_indicators": ["ถูก", "โดน", "ถูกทำร้าย", "ถูกทารุณ", "ถูกกระทำ"],
        "conflicting_codes": ["X60-X84"],
    },

    # 0208: การทอดทิ้ง/ละเลยบุตร
    "0208": {
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่แก้ไขแล้วหรือไม่
    },

    # 1201: ปัญหาการใช้สุรา
    "1201": {
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่เลิกแล้วหรือไม่
    },

    # 1601: ปัญหาติดสุรา/สารเสพติด
    "1601": {
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่เลิกแล้วหรือไม่
    },

    # F32: ซึมเศร้า
    "F32": {
        "requires_self_reference": True,
        "check_temporal_context": True,  # ตรวจสอบว่าเป็นอดีตที่หายแล้วหรือไม่
        "self_indicators": ["เศร้า", "ซึม", "ท้อแท้", "หมดหวัง", "ไม่มีความสุข"],
        "conflicting_codes": [],
    },

    # F43.2: Adjustment/stress reaction - plain "เครียด" needs functional context
    "F43.2": {
        "requires_distress_context": True,
        "distress_indicators": [
            "เครียด", "ความเครียด", "ภาวะเครียด", "วิตกกังวล", "กังวล",
            "กดดัน", "ปรับตัวไม่ได้", "รับมือไม่ไหว"
        ],
        "impact_indicators": [
            "ไม่อยากไปโรงเรียน", "ไม่อยากไปเรียน", "ไม่อยากเรียน",
            "ไม่อยากทำงาน", "ทำงานไม่ได้", "เรียนไม่ได้", "ไม่อยากออกจากบ้าน",
            "นอนไม่หลับ", "ไม่อยากกินข้าว", "กินข้าวไม่ได้", "ร้องไห้",
            "ไม่มีสมาธิ", "ปวดท้อง", "ปวดหัว"
        ],
        "stressor_indicators": [
            "ดุด่า", "ทำร้าย", "ทารุณ", "ข่มขู่", "ทอดทิ้ง",
            "รังแก", "กลั่นแกล้ง", "ล้อเลียน",
            "โพสต์รูปล้อเลียน", "รายได้น้อย", "ไม่มีรายได้", "หนี้",
            "ตกงาน", "ถูกไล่ออก", "ครอบครัว", "ทะเลาะ", "แฟนทิ้ง",
            "หย่า", "สูญเสีย", "เจ็บป่วย", "ดูแลผู้ป่วย", "คดี"
        ],
        "severity_indicators": ["มาก", "หนัก", "รุนแรง", "สะสม", "จน", "ไม่ไหว", "เป็นประจำ", "บ่อย"],
        "mild_indicators": ["นิดหน่อย", "เล็กน้อย", "ตามปกติ", "ยังทำงานได้", "ยังเรียนได้"],
        "minimum_signal_count": 2,
        "conflicting_codes": [],
    },

    "0501": {
        "requires_romantic_context": True,
        "partner_terms": ["แฟน", "คนรัก", "คู่รัก", "สามี", "ภรรยา"],
        "problem_indicators": ["ผิดหวัง", "อกหัก", "ถูกปฏิเสธ", "ตัดสัมพันธ์", "ถูกหลอก", "เสียใจ"],
        "neutral_indicators": ["รัก", "คบกัน", "มีแฟน"],
    },

    "0502": {
        "requires_romantic_context": True,
        "partner_terms": ["แฟน", "คนรัก", "คู่รัก", "สามี", "ภรรยา"],
        "problem_indicators": ["ทะเลาะ", "ขัดแย้ง", "เลิกกัน", "งอน", "ไม่เข้าใจกัน", "นอกใจ"],
        "neutral_indicators": ["แฟน", "คนรัก"],
    },

    "0506": {
        "requires_romantic_context": True,
        "partner_terms": ["แฟน", "คนรัก", "คู่รัก", "สามี", "ภรรยา", "ชีวิตคู่"],
        "problem_indicators": ["กลัว", "วิตกกังวล", "กังวล", "ไม่มั่นใจ", "ระแวง"],
        "neutral_indicators": ["ชีวิตคู่", "ความรัก"],
    },

    "0703": {
        "requires_caregiver_burden_context": True,
        "prefer_specific_codes": ["0701", "0702", "1405", "1406"],
        "problem_indicators": [
            "ภาระดูแล", "เหนื่อยดูแล", "เครียดดูแล", "ดูแลไม่ไหว", "ไม่มีคนช่วยดูแล",
            "พักผ่อนไม่พอ", "ผู้ดูแลล้า", "รับภาระลำพัง",
        ],
        "neutral_indicators": ["ดูแล", "ช่วยดูแล", "เป็นผู้ดูแล"],
    },

    # 1005: generic money words need real financial-problem context
    "1005": {
        "requires_financial_context": True,
        "prefer_specific_codes": ["1001", "1002", "1003", "1004"],
        "problem_indicators": [
            "หนี้", "หนี้สิน", "หนี้นอกระบบ", "กู้ยืม", "ดอก", "ดอกร้อยละ",
            "ค้างชำระ", "ค้างค่าเช่า", "ค่าเช่า", "ค่าใช้จ่าย", "รายได้ไม่พอ",
            "รายได้ไม่เพียงพอ", "เงินไม่พอ", "ไม่มีเงิน", "ไม่พอจ่าย", "จ่ายไม่ไหว",
            "หมุนเวียน", "นำส่ง", "ยังไม่ได้นำส่ง", "ขาดเงินทุน",
        ],
        "denial_indicators": [
            "ไม่มีปัญหาการเงิน", "ไม่ได้มีปัญหาเรื่องเงิน", "ไม่ติดหนี้",
        ],
    },

    # 1205: neutral occupation mentions must not become an occupation problem
    "1205": {
        "requires_occupation_problem_context": True,
        "prefer_specific_codes": ["1201", "1202", "1203", "1204"],
        "problem_indicators": [
            "ว่างงาน", "ตกงาน", "ไม่มีงาน", "ทำงานไม่ได้", "งานไม่มั่นคง",
            "รายได้ไม่แน่นอน", "ถูกเลิกจ้าง", "ถูกไล่ออก", "เปลี่ยนงานบ่อย",
            "หางาน", "ไม่มีอาชีพ", "อาชีพไม่มั่นคง", "งานหนัก", "ทำงานเสี่ยง",
        ],
        "neutral_indicators": [
            "อาชีพ", "ทำงาน", "รับจ้าง", "ขาย", "เปิดร้าน", "เดิมทำงาน",
        ],
    },

    "1101": {
        "requires_disinterest_behavior_context": True,
        "disinterest_indicators": [
            "ไม่สนใจเรียน", "ไม่อยากเรียน", "เบื่อเรียน", "โดดเรียน", "หนีเรียน",
            "ไม่ยอมไปโรงเรียน", "ไม่อยากไปโรงเรียน", "ปฏิเสธการเรียน", "ติดเกม", "หนีเที่ยว",
            "ไม่ทำการบ้าน", "ไม่ส่งงาน", "เกเร", "ไม่ตั้งใจเรียน"
        ],
        "external_stressor_indicators": [
            "ถูกทำร้าย", "ตีเด็ก", "ทำร้ายร่างกาย", "ทารุณ", "ถูกตี", "ตีลูก", "ทำร้ายเด็ก",
            "ไม่มีเงิน", "ขาดค่าเทอม", "ไม่มีค่าเทอม", "ยากจน", "เจ็บป่วย",
            "ป่วย", "ไม่มีคนดูแล", "ดูแลผู้ป่วย", "รับภาระ", "หาเงินไม่ทัน", "ค่าใช้จ่าย"
        ],
        "generic_keywords": ["ขาดเรียน", "ไม่ได้เข้าเรียน", "ไม่ได้เรียน", "ออกจากโรงเรียน", "ขาดเรียนบ่อย"],
    },

    "1106": {
        "requires_education_problem_context": True,
        "prefer_specific_codes": ["1101", "1102", "1103", "1104", "1105"],
        "problem_indicators": [
            "มีปัญหาการศึกษา", "เรียนไม่ได้", "ไม่อยากไปโรงเรียน", "ขาดเรียน",
            "เรียนไม่จบ", "สอบตก", "ออกจากโรงเรียน", "ไม่มีค่าเทอม", "โดน bully",
        ],
        "neutral_indicators": ["เรียน", "การศึกษา", "จบชั้น", "กำลังเรียน", "เคยเรียน"],
    },

    "0901": {
        "requires_external_relationship_context": True,
        "external_terms": ["เพื่อนบ้าน", "เพื่อนร่วมงาน", "เจ้าของบ้านเช่า", "ผู้พักร่วม", "เพื่อน"],
        "problem_indicators": ["เข้ากับ", "ทะเลาะ", "มีปัญหากับ", "ขัดแย้ง", "ไม่ถูกกัน", "อยู่ร่วมไม่ได้"],
        "neutral_indicators": ["เพื่อนบ้าน", "เพื่อนร่วมงาน", "ผู้พักร่วม"],
    },

    "0902": {
        "requires_external_harm_context": True,
        "external_terms": ["เพื่อนบ้าน", "เพื่อนร่วมงาน", "เพื่อน", "เจ้าของบ้านเช่า", "คนอื่น", "คนนอก"],
        "problem_indicators": ["ข่มขู่", "ดูถูก", "ล้อเลียน", "ใส่ร้าย", "กลั่นแกล้ง", "หลอก", "เอาเปรียบ", "นินทา"],
    },

    "0401": {
        "requires_external_relationship_context": True,
        "external_terms": ["ญาติ", "ญาติพี่น้อง", "วงศ์ญาติ", "พี่", "น้อง", "ลุง", "ป้า", "น้า", "อา", "หลาน"],
        "problem_indicators": ["ไม่เข้าใจกัน", "ทะเลาะ", "ไม่ไว้วางใจ", "แตกร้าว", "ขัดแย้ง"],
        "neutral_indicators": ["ญาติพี่น้อง", "วงศ์ญาติ", "ญาติ"],
    },

    "1102": {
        "requires_education_impairment_context": True,
        "learning_indicators": ["เรียนไม่ทัน", "บกพร่องทางการเรียนรู้", "LD", "มีปัญหาการเรียน", "เรียนช้า"],
        "impairment_indicators": ["สมาธิสั้น", "สติปัญญา", "ปัญหาทางสมอง", "อุบัติเหตุ", "บกพร่อง", "พิการ"],
    },

    "1302": {
        "requires_labor_rights_context": True,
        "issue_indicators": [
            "นายจ้างไม่ส่งประกันสังคม", "ไม่ส่งประกันสังคม", "ถูกปฏิเสธเงินทดแทน",
            "เบิกประกันสังคมไม่ได้", "เคลมไม่ได้", "ค้างค่าแรง", "ไม่จ่ายค่าแรง",
            "ถูกหลอกใช้แรงงาน", "ละเมิดสิทธิแรงงาน",
        ],
        "neutral_indicators": ["ประกันสังคม", "คุ้มครองแรงงาน", "เงินทดแทน"],
    },

    "1304": {
        "requires_healthcare_rights_context": True,
        "issue_indicators": [
            "ใช้สิทธิไม่ได้", "สิทธิขาด", "สิทธิหมด", "ถูกปฏิเสธสิทธิ",
            "ค่ารักษาเกินสิทธิ์", "เบิกไม่ได้", "ไม่มีสิทธิรักษา", "ส่งต่อไม่ได้",
            "ต้องขอใบส่งต่อ", "ขอใบส่งต่อ",
        ],
        "neutral_indicators": ["สิทธิการรักษา", "หลักประกันสุขภาพ", "บัตรทอง", "เบิกจ่ายตรง"],
    },

    # 1306: country names alone are not enough; require migration/legal-status context
    "1306": {
        "requires_migration_context": True,
        "migration_indicators": [
            "ต่างด้าว", "ต่างชาติ", "แรงงานข้ามชาติ", "เข้าเมือง", "หลบหนีเข้าเมือง",
            "ข้ามชาติ", "สัญชาติ", "พาสปอร์ต", "หนังสือเดินทาง", "วีซ่า",
            "เอกสาร", "ทะเบียน", "บัตร", "บัตรต่างด้าว", "ขึ้นทะเบียน",
        ],
        "country_terms": ["เมียนมา", "กัมพูชา", "ลาว"],
        "non_migration_contexts": ["แกง", "อาหาร", "ภาษา", "สำเนียง", "เพลง"],
    },

    "1307": {
        "requires_legal_issue_context": True,
        "prefer_specific_codes": ["1301", "1302", "1303", "1304", "1305", "1306"],
        "issue_indicators": ["คดี", "ฟ้อง", "ฟ้องร้อง", "ถูกจับ", "ดำเนินคดี", "ข้อพิพาท", "ศาล", "หมายเรียก", "ละเมิดสิทธิ"],
        "neutral_indicators": ["กฎหมาย"],
    },

    "Z59": {
        "prefer_specific_codes": ["Z59.0", "0801", "0806", "1001", "1002", "1003"],
    },

    "Z63": {
        "prefer_specific_codes": ["0201", "0202", "0301", "0302", "0401", "0701", "0702", "1405", "1406"],
    },
}

EXACT_DUPLICATE_CODE_GROUPS = [
    {
        "codes": ["0801", "Z59.0"],
        "preferred": "0801",
        "label": "ภาวะไม่มีที่อยู่อาศัย/เร่ร่อน",
    },
]


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class DetectedProblem:
    code: str
    name: str
    category: str
    severity: int
    confidence: float
    # "L1"                  L1 confident, never queued for L2
    # "L1-NeedsValidation"  L1 queued it for L2, L2 not yet consulted
    # "L1-Validated"        L2 was asked and endorsed it
    # "L1-L2Disagreed"      L2 was asked and rejected it (kept by override)
    # "L1-L2Unadjudicated"  L2 was asked and gave no verdict (confidence reduced)
    # "L2" / "L2-NeedsReview"  proposed by L2 as an implicit problem
    detection_level: str
    reasoning: str
    matched_keywords: List[str] = field(default_factory=list)
    matched_spans: List[Dict] = field(default_factory=list)
    evidence_spans: List[Dict] = field(default_factory=list)
    context_valid: bool = True
    validation_notes: str = ""


# =============================================================================
# L1 DETECTOR - Generic Context-Aware
# =============================================================================

class L1ContextAwareDetector:
    """
    L1 Detector ที่ตรวจสอบ Context โดยอัตโนมัติ
    
    กระบวนการ:
    1. Keyword Matching (เหมือนเดิม)
    2. Context Validation (ใหม่)
       - ดูว่า code อยู่ในหมวดไหน
       - เช็คว่ามี required_actors หรือไม่
       - ถ้าไม่มี → ลด confidence + flag NeedsValidation
    3. Conflict Resolution (ใหม่)
       - ถ้ามี conflicting codes → ให้ L2 ตัดสิน
    """
    
    def __init__(
        self,
        taxonomy_path: str = None,
        taxonomy: Dict = None,
        allow_exclusive_derived_only: bool = False,
    ):
        # Derived keywords are useful recall signals, but can be too broad when
        # they are shared by several taxonomy entries.  Keep the conservative
        # default for direct L1 callers and let the H2L orchestrator opt in to
        # exclusive (single-code) derived evidence.
        self.allow_exclusive_derived_only = bool(allow_exclusive_derived_only)
        self.taxonomy = {}
        if taxonomy:
            self.taxonomy = taxonomy
        elif taxonomy_path:
            self._load_taxonomy(taxonomy_path)

        # Build keyword index for fast lookup
        self._build_keyword_index()

        # Resolve the effective validation rules (taxonomy-declared + hardcoded)
        self._build_code_rules()

        logger.info(f"✅ [L1-ContextAware] Loaded {len(self.taxonomy)} problem codes")

    def _build_code_rules(self):
        """Resolve effective per-code validation rules.

        A code's rules may come from two places:
          1. ``SPECIFIC_CODE_RULES`` in this module (rules needing extra lexicons).
          2. ``context_validation`` in the taxonomy JSON (data-driven, no code change).

        Merging both means declaring a rule in the taxonomy is enough to activate
        it, so newly added codes never silently skip validation just because the
        hardcoded table was not updated. List values are unioned (taxonomy
        extends the lexicon) and scalars are overridden by the taxonomy, which is
        the more specific source.
        """
        self.code_rules: Dict[str, Dict] = {
            code: dict(rule) for code, rule in SPECIFIC_CODE_RULES.items()
        }

        for code, info in self.taxonomy.items():
            if not isinstance(info, dict):
                continue
            declared = (info or {}).get("context_validation") or {}
            if not isinstance(declared, dict) or not declared:
                continue

            merged = self.code_rules.setdefault(code, {})
            for key, value in declared.items():
                if key not in RULE_KEYS:
                    logger.warning(
                        f"⚠️ [{code}] unknown context_validation key '{key}' - ignored. "
                        f"Add it to RULE_KEYS once the validator supports it."
                    )
                    continue
                existing = merged.get(key)
                if isinstance(value, list) and isinstance(existing, list):
                    merged[key] = existing + [v for v in value if v not in existing]
                else:
                    merged[key] = value

        taxonomy_only = [
            code for code, info in self.taxonomy.items()
            if isinstance(info, dict) and ((info or {}).get("context_validation") or {}) and code not in SPECIFIC_CODE_RULES
        ]
        if taxonomy_only:
            logger.info(
                f"✅ [L1-ContextAware] Activated taxonomy-declared rules for "
                f"{len(taxonomy_only)} code(s): {', '.join(sorted(taxonomy_only))}"
            )
    
    def _load_taxonomy(self, path_str: str):
        """โหลด Taxonomy จากไฟล์"""
        path = Path(path_str)
        
        # Try multiple locations
        search_paths = [
            path,
            Path(path.name),
            Path("data") / path.name,
            Path("..") / "data" / path.name,
        ]
        
        for p in search_paths:
            if p.exists():
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        self.taxonomy = json.load(f)
                    logger.info(f"✅ Loaded taxonomy from: {p}")
                    return
                except Exception as e:
                    logger.warning(f"Failed to load {p}: {e}")
        
        logger.error(f"❌ Could not load taxonomy from any location")
    
    def _build_keyword_index(self):
        """สร้าง index สำหรับค้นหา keyword เร็วขึ้น + cache lowercased keywords per code

        P3 fix: สำหรับรหัสที่มี keyword เดียวซึ่งเป็นชื่อรหัสตัวเอง (เช่น F32-F33 'ซึมเศร้ารุนแรงมีอาการจิต')
        จะสกัด keyword เพิ่มจากโครงสร้างชื่อโดยอัตโนมัติ เพื่อไม่ให้ miss gold ทั้งหมด
        กฎเชิงสถิติ ไม่ใช่ hardcode รายรหัส รองรับรหัสใหม่ในอนาคตโดยอัตโนมัติ
        """
        self.keyword_to_codes: Dict[str, List[str]] = {}
        self._lowered_keywords: Dict[str, List[str]] = {}
        self._derived_keywords: Dict[str, List[str]] = {}  # track derived vs curated

        for code, info in self.taxonomy.items():
            if not isinstance(info, dict):
                continue
            keywords = info.get("keywords", [])
            lowered = [kw.lower() for kw in keywords if kw]
            self._lowered_keywords[code] = lowered
            for kw_lower in lowered:
                if kw_lower not in self.keyword_to_codes:
                    self.keyword_to_codes[kw_lower] = []
                self.keyword_to_codes[kw_lower].append(code)

        # P3: derive keywords from name when curated keywords insufficient
        for code, info in self.taxonomy.items():
            if not isinstance(info, dict):
                continue
            curated = [kw.lower() for kw in info.get("keywords", []) if kw]
            name = (info.get("name") or "").strip()
            # trigger: keyword เดียว = ชื่อรหัสตัวเอง -> ตรวจจับไม่ได้จริง
            if len(curated) == 1 and curated[0] == name.lower():
                derived = self._derive_keywords_from_name(name, set(curated))
                if derived:
                    self._derived_keywords[code] = derived
                    self._lowered_keywords[code] = curated + derived
                    for kw_lower in derived:
                        if kw_lower not in self.keyword_to_codes:
                            self.keyword_to_codes[kw_lower] = []
                        self.keyword_to_codes[kw_lower].append(code)

    def _derive_keywords_from_name(self, name: str, existing: set) -> List[str]:
        """P3: สกัด keyword จากชื่อรหัสโดยอัตโนมัติ ใช้กฎเชิงสถิติไม่ใช่ hardcode

        เฉพาะเมื่อ curator ไม่ได้ให้ keyword จริง (มีแค่ชื่อเดียว)
        กฎ:
        - แยกตามวรรคตอน / () [] เพื่อให้ได้ส่วนย่อย
        - ตัดคำนำหน้าทางคลินิก (โรค, ภาวะ, ปัญหา)
        - ใช้ document frequency ตัดคำกว้างที่ปรากฏข้ามหมวดมาก
        - ยอมรับชื่อจำเพาะสั้น (เช่น ALS, HIV) เฉพาะเมื่อ df=1
        - dedup ให้เหลือ substring ที่ยาวสุด
        """
        if _th_word_tokenize is None:
            return []

        PREFIX = ("โรค", "ภาวะ", "ปัญหา", "กลุ่มอาการ", "การ", "ผู้", "คน", "สงสัย", "ความ")
        SPLIT = re.compile(r'[/,()\[\]]|\s+-\s+')
        # คำกว้างที่ไม่มีความจำเพาะพอต่อโรค
        STOP = {'ระดับ', 'อาการ', 'เก่า', 'อยู่', 'สมอง', 'ตับ', 'ไต', 'ปอด', 'เลือด',
                'หัก', 'ขาด', 'ติด', 'ลง', 'ตาม', 'ตัว', 'มี', 'จาก', 'ใน'}

        def variants(text):
            out = set()
            for part in SPLIT.split(text):
                s = part.strip()
                if not s:
                    continue
                out.add(s)
                changed = True
                while changed:
                    changed = False
                    for p in PREFIX:
                        if s.startswith(p) and len(s) > len(p) + 1:
                            s = s[len(p):].strip()
                            out.add(s)
                            changed = True
            return {v for v in out if v}

        # คำนวณ document frequency ของโทเคนใน taxonomy ทั้งหมด (cache ถ้ามี)
        if not hasattr(self, '_token_df'):
            df = {}
            cats_per_token = {}
            for code_k, info_k in self.taxonomy.items():
                if not isinstance(info_k, dict):
                    continue
                name_k = info_k.get("name") or ""
                try:
                    toks = [x for x in _th_word_tokenize(name_k, engine="newmm", keep_whitespace=False)
                            if x.strip() and not SPLIT.match(x)]
                except Exception:
                    toks = []
                cat = (info_k.get("category") or "").split(":")[0]
                for t in set(toks):
                    df[t] = df.get(t, 0) + 1
                    if t not in cats_per_token:
                        cats_per_token[t] = set()
                    cats_per_token[t].add(cat)
            self._token_df = df
            self._token_cats = cats_per_token

        DF_MAX = 5
        XCAT_MAX = 2
        cand = set()

        # สกัดวลีทั้งก้อนจาก variant ของชื่อ
        for v in variants(name):
            vl = v.lower()
            if vl in existing or vl in STOP:
                continue
            try:
                toks_v = [x for x in _th_word_tokenize(v, engine="newmm", keep_whitespace=False) if x.strip()]
            except Exception:
                toks_v = []
            # ยอมรับถ้ายาวพอ หรือเป็นชื่อจำเพาะสั้น (โทเคนเดียว df=1)
            if len(vl) >= 4 or (len(toks_v) <= 1 and self._token_df.get(v, 0) <= 1 and len(vl) >= 2):
                cand.add(vl)

        # สกัดโทเคนเดี่ยวที่มีความจำเพาะสูง
        try:
            toks = [x for x in _th_word_tokenize(name, engine="newmm", keep_whitespace=False)
                    if x.strip() and not SPLIT.match(x)]
        except Exception:
            toks = []
        for t in toks:
            tl = t.lower()
            if tl in existing or tl in STOP or len(tl) < 4:
                continue
            if self._token_df.get(t, 0) > DF_MAX or len(self._token_cats.get(t, set())) > XCAT_MAX:
                continue
            cand.add(tl)

        cand.discard(name.lower())

        # dedup: เก็บแต่ substring ที่ยาวสุดเมื่อมีหลายตัวที่ overlap
        final = []
        for c in sorted(cand, key=len, reverse=True):
            if not any(c in other for other in final):
                final.append(c)

        return sorted(final)

    def _boundary_follow_cues(self) -> Tuple[str, ...]:
        return tuple(sorted({
            *self._actor_lexicon(),
            *REFERENCE_TERMS,
            "ไม่", "ไม่ได้", "ไม่เคย", "ถูก", "โดน",
            "ตี", "ดุด่า", "ทำร้าย", "ทุบตี", "รังแก", "ทอดทิ้ง",
            "ดูแล", "กรีด", "ตัดเอง",
        }, key=len, reverse=True))

    def _scan_boundaries(
        self,
        text_lower: str,
        position: int,
        markers: List[str],
    ) -> Tuple[int, int]:
        left_boundaries = [0]
        right_boundaries = [len(text_lower)]
        guarded_markers = {"และ", "โดย", "ว่า", "ส่วน"}
        follow_cues = self._boundary_follow_cues()

        def marker_is_boundary(found: int, marker: str) -> bool:
            if marker not in guarded_markers:
                return True
            marker_end = found + len(marker)
            prev_window = text_lower[max(0, found - 18):found]
            next_window = text_lower[marker_end:min(len(text_lower), marker_end + 18)]
            if marker == "ว่า":
                return any(cue in prev_window for cue in ("บอก", "ระบุ", "แจ้ง", "เล่า", "ยืนยัน"))
            return any(cue in next_window for cue in follow_cues)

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
                if marker_end <= position:
                    left_boundaries.append(marker_end)
                elif found >= position:
                    right_boundaries.append(found)
                search_at = marker_end
        return max(left_boundaries), min(right_boundaries)

    def _find_keyword_occurrences(self, text_lower: str, keywords: List[str]) -> List[Dict[str, int | str]]:
        occurrences: List[Dict[str, int | str]] = []
        for keyword in keywords:
            if not keyword:
                continue
            for start in find_word_boundary_occurrences(text_lower, keyword):
                occurrences.append({
                    "keyword": keyword,
                    "start": start,
                    "end": start + len(keyword),
                })
        occurrences.sort(key=lambda item: (int(item["start"]), -(int(item["end"]) - int(item["start"]))))
        filtered: List[Dict[str, int | str]] = []
        for occurrence in occurrences:
            overlaps = any(
                int(occurrence["start"]) < int(existing["end"]) and int(existing["start"]) < int(occurrence["end"])
                for existing in filtered
            )
            if not overlaps:
                filtered.append(occurrence)
        return filtered

    def _coerce_match_spans(
        self,
        text_lower: str,
        matched_keywords: List[str],
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> List[Dict[str, int | str]]:
        if matched_spans:
            normalized: List[Dict[str, int | str]] = []
            for span in matched_spans:
                keyword = str(span.get("keyword", "") or "").lower()
                start = int(span.get("start", -1) or -1)
                end = int(span.get("end", -1) or -1)
                if not keyword or start < 0 or end <= start:
                    continue
                normalized.append({
                    "keyword": keyword,
                    "start": start,
                    "end": end,
                    "position_source": str(span.get("position_source", "") or ("user_adjusted" if span.get("user_adjusted") else "provided")),
                    "user_adjusted": bool(span.get("user_adjusted", False) or span.get("position_source") == "user_adjusted"),
                })
            if normalized:
                normalized.sort(key=lambda item: (int(item["start"]), -(int(item["end"]) - int(item["start"]))))
                return normalized
        return self._find_keyword_occurrences(text_lower, matched_keywords)
    
    def _get_category_prefix(self, code: str) -> str:
        """ดึง prefix ของ category (2 ตัวแรก)"""
        # Handle special codes like X60-X84, T74, F32
        if code.startswith(("X", "T", "F", "Z", "C", "I", "G")):
            # If we just want broad categories for F and Z:
            if code.startswith("F"): return "F"
            if code.startswith("Z"): return "Z"
            return code  # Return full code for other special ICD codes
        
        # Normal codes: 0101, 0201, etc.
        return code[:2] if len(code) >= 2 else code
    
    def _check_context_validity(
        self, 
        code: str, 
        text: str, 
        matched_keywords: List[str],
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        """
        ตรวจสอบว่า context ถูกต้องหรือไม่ โดยให้เหตุผลที่เป็นมาตรฐานวิชาการ
        
        Returns:
            (is_valid, confidence_multiplier, reason)
        """
        text_lower = text.lower()
        # Lookup taxonomy info for evidence-based reasoning
        code_info = self.taxonomy.get(code, {})
        code_name = code_info.get("name", code)
        code_category = code_info.get("category", "")
        kw_evidence = ", ".join(f"'{k}'" for k in matched_keywords[:3])

        # P4: Contextual filters — แยกความแรงตามผลที่วัดได้จาก ablation บน train/test
        #
        # ตัวที่หลักฐานชัด (ตัดทิ้ง): temporal-resolved และ third-person
        #   เพราะข้อความระบุตรงว่าปัญหาจบแล้ว หรือเป็นของคนอื่น
        # ตัวที่หลักฐานอ่อนกว่า (ลดน้ำหนัก ไม่ตัด): informational และ occupational
        #   เพราะการเอ่ยถึงสื่อ/บทบาทอาชีพในประโยคเดียวกัน ไม่ได้ตัดความเป็นไปได้
        #   ว่าผู้รับบริการมีปัญหานั้นจริงด้วย การตัดทิ้งจึงทำให้เสีย true positive
        #   มากกว่าที่ลด false positive ได้ (วัดแล้ว F1 ลดลง)
        soft_penalty = 1.0
        soft_notes: List[str] = []

        if matched_spans:
            for span in matched_spans:
                kw = str(span.get("keyword", "")).lower()
                start = int(span.get("start", -1))
                if start < 0:
                    continue

                # A later current/anaphoric clause can supersede a resolved
                # historical mention (see has_current_anaphoric_reassertion).
                # Evaluate this once per span so the exception remains narrow.
                anaphoric_current = has_current_anaphoric_reassertion(text_lower, start, kw)

                # P4.1: Temporal resolved context → ตัดทิ้ง
                if is_temporal_resolved_context(kw, text_lower, start) and not anaphoric_current:
                    return False, 0.2, f"พบ '{kw}' แต่อยู่ในบริบทอดีตที่แก้ไขแล้ว (เช่น 'เคย...แต่ปัจจุบันหายดี') ไม่ใช่ปัญหาปัจจุบัน สำหรับ {code_name} (P4.1: ป้องกัน false positive จาก temporal resolved context)"

                # P4.4: Third-person medical context → ตัดทิ้ง
                if is_third_person_medical_context(kw, text_lower, start, code) and not anaphoric_current:
                    return False, 0.2, f"พบ '{kw}' แต่อยู่ในบริบทของบุคคลที่สาม (เช่น สามี/มารดา/ญาติ) ไม่ใช่ปัญหาของผู้รับบริการเอง สำหรับ {code_name} (P4.4: ป้องกัน false positive จาก third-person medical context)"

                # P4.2: Informational context → ลดน้ำหนัก
                if is_informational_context(kw, text_lower, start):
                    soft_penalty = min(soft_penalty, 0.65)
                    soft_notes.append(f"'{kw}' อยู่ใกล้บริบทสื่อ/สารสนเทศ")

                # P4.3: Occupational context → ลดน้ำหนัก
                if is_occupational_context(kw, text_lower, start):
                    soft_penalty = min(soft_penalty, 0.65)
                    soft_notes.append(f"'{kw}' อยู่ใกล้บริบทอาชีพ/บทบาท")

        # P3: Check suffix-ambiguous keywords for co-evidence requirement
        if matched_spans:
            ambiguous_detected = []
            for span in matched_spans:
                kw = str(span.get("keyword", "")).lower()
                if kw not in SUFFIX_AMBIGUOUS_KEYWORDS:
                    continue
                start = int(span.get("start", -1))
                if start < 0:
                    continue
                # Check if this is a suffix-only match
                if is_suffix_only_match(kw, text_lower, start):
                    ambiguous_detected.append(kw)

            if ambiguous_detected:
                # Need co-evidence from other keywords of the same code
                all_keywords = code_info.get("keywords", [])
                other_keywords = [k for k in all_keywords if k not in ambiguous_detected]
                # Check if any other keyword exists in text
                has_coevidence = any(keyword_in_text(ok, text_lower) for ok in other_keywords)

                if not has_coevidence:
                    amb_str = ", ".join(f"'{k}'" for k in ambiguous_detected[:2])
                    return False, 0.2, f"พบ {amb_str} แต่เป็น suffix-match ที่มีความคลุมเครือสูง และไม่มี co-evidence จาก keyword อื่นของ {code_name} สนับสนุน (P3: ป้องกัน false positive จากการแมตช์ส่วนท้ายคำที่ไม่ตรงประเด็น)"
        
        # Step 1: Evaluate SPECIFIC_CODE_RULES and CATEGORY_CONTEXT_RULES first
        base_valid = True
        base_conf = 1.0
        base_reason = f"ตรวจพบหลักฐานเชิงประจักษ์จากคำสำคัญ {kw_evidence} ตรงกับเกณฑ์ของ {code_name}"
        rule_evaluated = False

        # 1. Check specific code rules first (hardcoded + taxonomy-declared)
        if code in self.code_rules:
            rule = self.code_rules[code]
            local_contexts = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
            
            # Check self-reference requirement
            if rule.get("requires_self_reference", False):
                rule_evaluated = True
                self_indicators = rule.get("self_indicators", [])

                # Check for self-reference indicators
                has_self = any(any(ind in context for ind in self_indicators) for context in local_contexts)

                # Check if it's about another person doing harm to others
                other_person_mentioned = self._has_other_person_mention(local_contexts)

                # For suicide/self-harm: if keywords like "ฆ่าตัวตาย", "คิดจะฆ่าตัวตาย" exist, it's valid
                # even without explicit "ตัวเอง" - the act itself implies self
                suicide_keywords = ["ฆ่าตัวตาย", "คิดจะฆ่าตัวตาย", "คิดฆ่าตัวตาย", "กรีดข้อมือ",
                                   "แขวนคอ", "กินยาเกิน", "ไม่อยากมีชีวิต", "ไม่อยากอยู่"]
                has_suicide_keyword = any(kw in text_lower for kw in suicide_keywords)

                # Check if violence is directed at others (e.g., "แม่ทำร้ายลูก", "สามีตีภรรยา")
                violence_to_others = any(pattern in text_lower for pattern in [
                    "ทำร้ายลูก", "ทำร้ายบุตร", "ทำร้ายภรรยา", "ทำร้ายสามี",
                    "ตีลูก", "ตีภรรยา", "ตีสามี", "ทุบตีลูก", "ทุบตีภรรยา"
                ])

                if violence_to_others:
                    return False, 0.3, f"พบบริบทว่าเป็นการทำร้ายบุคคลอื่น ไม่ใช่ตนเอง สำหรับ {code_name}"

                if has_suicide_keyword or has_self:
                    if not other_person_mentioned or has_suicide_keyword:
                        base_valid, base_conf, base_reason = True, 1.0, f"ตรวจพบการระบุถึงตนเอง (Self-reference) หรือคำที่บ่งบอกการทำร้ายตนเอง ซึ่งสอดคล้องกับนิยามของ {code_name}"
                    else:
                        return False, 0.3, f"พบการกล่าวถึงบุคคลอื่นในบริบทเดียวกัน ไม่ชัดเจนว่าเป็นการทำร้ายตนเอง สำหรับ {code_name}"
                else:
                    return False, 0.3, f"ไม่พบหลักฐานการอ้างถึงตนเองหรือคำที่บ่งบอกการทำร้ายตนเองตามเกณฑ์ของ {code_name}"
            
            # Check passive requirement
            if rule.get("requires_passive", False):
                rule_evaluated = True
                passive_indicators = rule.get("passive_indicators", [])
                has_passive = any(ind in text_lower for ind in passive_indicators)

                if has_passive:
                    base_valid, base_conf, base_reason = True, 1.0, f"ตรวจพบรูปแบบการถูกกระทำ (Passive voice) สอดคล้องกับเกณฑ์วินิจฉัยของ {code_name}"
                else:
                    return False, 0.4, f"ไม่พบรูปแบบการถูกกระทำ (Passive voice) ซึ่งเป็นเงื่อนไขสำคัญสำหรับรหัส {code_name}"

            # Check temporal context (อดีตที่แก้ไขแล้ว vs ปัจจุบัน)
            if rule.get("check_temporal_context", False):
                rule_evaluated = True
                temporal_result = self._check_temporal_context(code_name, text_lower, local_contexts)
                if not temporal_result[0]:
                    return temporal_result

            # Check parent-child relationship for code 0206
            if rule.get("requires_parent_child_relationship", False):
                rule_evaluated = True
                parent_child_result = self._check_parent_child_relationship(code_name, text_lower, local_contexts, rule)
                if not parent_child_result[0]:
                    return parent_child_result

            # Check spouse relationship for code 0102
            if rule.get("requires_spouse_relationship", False):
                rule_evaluated = True
                spouse_result = self._check_spouse_relationship(code_name, text_lower, local_contexts, rule)
                if not spouse_result[0]:
                    return spouse_result

            if rule.get("requires_spouse_communication_context", False):
                return self._check_spouse_communication_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_parenting_context", False):
                return self._check_parenting_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_disinterest_behavior_context", False):
                return self._check_disinterest_behavior_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_distress_context", False):
                return self._check_distress_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_financial_context", False):
                return self._check_financial_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_occupation_problem_context", False):
                return self._check_occupation_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_education_problem_context", False):
                return self._check_education_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_caregiver_burden_context", False):
                return self._check_caregiver_burden_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_external_relationship_context", False):
                return self._check_external_relationship_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_external_harm_context", False):
                return self._check_external_harm_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_romantic_context", False):
                return self._check_romantic_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_education_impairment_context", False):
                return self._check_education_impairment_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)

            if rule.get("requires_labor_rights_context", False):
                return self._check_issue_context(
                    code_name,
                    text_lower,
                    matched_keywords,
                    rule,
                    matched_spans=matched_spans,
                    positive_label="ข้อพิพาทหรือการถูกปฏิเสธสิทธิแรงงาน/ประกันสังคม",
                    neutral_label="การกล่าวถึงสิทธิแรงงานหรือประกันสังคมทั่วไป",
                )

            if rule.get("requires_healthcare_rights_context", False):
                return self._check_issue_context(
                    code_name,
                    text_lower,
                    matched_keywords,
                    rule,
                    matched_spans=matched_spans,
                    positive_label="ปัญหาการใช้สิทธิรักษาหรือการถูกปฏิเสธสิทธิจริง",
                    neutral_label="การกล่าวถึงสิทธิการรักษาทั่วไป",
                )

            if rule.get("requires_legal_issue_context", False):
                return self._check_issue_context(
                    code_name,
                    text_lower,
                    matched_keywords,
                    rule,
                    matched_spans=matched_spans,
                    positive_label="ข้อพิพาทหรือเหตุทางกฎหมายที่เป็นปัญหาจริง",
                    neutral_label="การกล่าวถึงคำว่ากฎหมายทั่วไป",
                )

            if rule.get("requires_migration_context", False):
                return self._check_migration_context(code_name, text_lower, matched_keywords, rule, matched_spans=matched_spans)
        
        # 2. Check category-level rules if specific rules didn't return early
        prefix = self._get_category_prefix(code)
        if prefix in CATEGORY_CONTEXT_RULES:
            cat_profile = CATEGORY_CONTEXT_RULES[prefix]
            required_actors = cat_profile.get("required_actors", [])
            local_contexts = self._evidence_segments(text_lower, matched_keywords, matched_spans=matched_spans)
            local_contexts.extend(self._keyword_windows(text_lower, matched_keywords, radius=48, matched_spans=matched_spans))
            
            # Check exclusions first
            if cat_profile.get("exclude_if_self", False):
                if any(self._is_self_action(context) for context in local_contexts):
                    return False, 0.1, f"บริบทระบุว่าเป็นการกระทำต่อตนเอง จึงไม่เข้าเกณฑ์ของกลุ่ม {cat_profile['category_name']}"
            
            if cat_profile.get("exclude_if_other_actor", False) and matched_spans:
                for span in matched_spans:
                    end = int(span["end"])
                    window_after = text_lower[end:end+60]
                    other_possessions = [
                        "ของพี่", "ของน้อง", "ของลูก", "ของสามี", "ของภรรยา", "ของแฟน", 
                        "ของเพื่อน", "ของแม่", "ของพ่อ", "ของปู่", "ของย่า", "ของตา", 
                        "ของยาย", "ของญาติ", "ของหลาน", "ของคนอื่น", "ของเขา", "ของเธอ"
                    ]
                    if any(marker in window_after for marker in other_possessions):
                        return False, 0.4, f"พบคำสำคัญ {kw_evidence} แต่มีบริบทระบุว่าเป็นของบุคคลอื่น ({window_after.strip()[:20]}) ไม่ใช่ของผู้รับบริการ"

            if required_actors:
                found_actors = [actor for actor in required_actors if any(actor in context for context in local_contexts)]
                if found_actors:
                    actors_str = ", ".join(f"'{a}'" for a in found_actors[:2])
                    base_valid, base_conf, base_reason = True, 1.0, f"พบบริบทบุคคลที่เกี่ยวข้องใกล้กับหลักฐานคำสำคัญ ({actors_str}) สนับสนุนการวิเคราะห์รหัส {code_name}"
                else:
                    return False, 0.4, f"พบคำสำคัญ {kw_evidence} แต่ขาดบริบทบุคคลที่เกี่ยวข้องในช่วงข้อความเดียวกันตามมาตรฐานของ {cat_profile['category_name']}"

            # Check problem evidence vs neutral mentions for the category
            if cat_profile.get("requires_problem_evidence", False) and not rule_evaluated:
                prob_res = self._evaluate_domain_problem_nature(code_name, text_lower, matched_keywords, cat_profile, self.code_rules.get(code, {}), matched_spans=matched_spans)
                if not prob_res[0]:
                    return prob_res

        # If base check declared it invalid, exit immediately
        if not base_valid:
            return False, base_conf, base_reason

        # Step 2: Apply G_polarity & Dynamic Temporal Checks ONLY to otherwise-valid candidates
        try:
            from h2l.core import calculate_sentence_polarity
            problem_obj = {
                "code": code, 
                "name": code_name, 
                "keywords": matched_keywords, 
                "severity": code_info.get("severity", 1)
            }
            polarity_res = calculate_sentence_polarity(problem_obj, text)
            g_neg = polarity_res.get("gate_neg", 1.0)
            g_sub = polarity_res.get("gate_sub", 1.0)
            
            # In family and child abuse narratives, reports often come from third-party informants (e.g., ยาย, ป้า, ครู).
            # Do not penalize if there is no negation (g_neg >= 0.8) and it is an interpersonal/family/substance category.
            is_family_or_interpersonal = code.startswith(("01", "02", "04", "05", "06", "07", "16", "T74"))
            if g_neg < 0.8 or (g_sub < 0.7 and not is_family_or_interpersonal):
                conf_mult = min(0.4, round(g_neg * g_sub, 2))
                return True, conf_mult * soft_penalty, f"พบคำสำคัญ {kw_evidence} แต่ G_polarity ตรวจพบประโยคปฏิเสธหรือเป็นของบุคคลอื่น (G_neg={g_neg}, G_sub={g_sub}) โปรดตรวจสอบ (Needs Validation)"
        except Exception as err:
            logger.debug(f"G_polarity check fallback: {err}")

        if matched_spans:
            import re
            # A historical mention is not evidence that the problem ended.
            # In particular, "มีประวัติดื่มสุรา" is often a current risk
            # factor. Only explicit past/resolution markers belong here.
            temporal_pattern = re.compile(
                r'(\d+|หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ|ร้อย)\s*(วัน|เดือน|ปี|ทศวรรษ)\s*(ก่อน|ที่แล้ว)|'
                r'(อดีต|เมื่อก่อน|เคย|หายดี|ในอดีต)'
            )
            
            for span in matched_spans:
                span_start = int(span.get("start", -1))
                if span_start < 0:
                    continue
                # Local clause boundary: do not look back across conjunctions from previous clauses
                preceding_text = text_lower[:span_start]
                clause_start = 0
                for conj in ("แต่", "และยัง", "และ", "ในขณะที่", "ขณะที่", "ส่วน", "\n", ";", ","):
                    idx = preceding_text.rfind(conj)
                    if idx != -1:
                        clause_start = max(clause_start, idx + len(conj))
                
                kw_len = len(str(span.get("keyword", "")))
                local_window = text_lower[clause_start:min(len(text_lower), span_start + kw_len + 40)]
                
                found_temp_matches = temporal_pattern.findall(local_window)
                found_temp = [m[0] or m[3] for m in found_temp_matches if m[0] or m[3]]
                
                if found_temp:
                    markers = ", ".join(set(found_temp))
                    return True, 0.4 * soft_penalty, f"พบคำสำคัญ {kw_evidence} แต่มีบริบทที่อาจเป็นอดีต ({markers}) โปรดตรวจสอบ (Needs Validation)"

        if soft_notes:
            note = "; ".join(dict.fromkeys(soft_notes))
            return True, base_conf * soft_penalty, f"{base_reason} [ลดน้ำหนัก: {note}]"

        return True, base_conf, base_reason

    def _keyword_windows(
        self,
        text_lower: str,
        matched_keywords: List[str],
        *,
        radius: int = 28,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> List[str]:
        windows: List[str] = []
        for span in self._coerce_match_spans(text_lower, matched_keywords, matched_spans):
            start = int(span["start"])
            end = int(span["end"])
            sentence_left, sentence_right = self._sentence_bounds(text_lower, start)
            clause_left, clause_right = self._clause_bounds(text_lower, start)
            left = max(sentence_left, clause_left, start - radius)
            right = min(sentence_right, clause_right, end + radius)
            windows.append(self._resolve_references_in_span(text_lower, left, right))
        return windows or [text_lower]

    def _sentence_bounds(self, text_lower: str, position: int) -> Tuple[int, int]:
        left = 0
        right = len(text_lower)
        sentence_markers = [".", "。", "!", "?", "\n", ";", "；"]
        for marker in sentence_markers:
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

    def _clause_bounds(self, text_lower: str, position: int) -> Tuple[int, int]:
        boundary_markers = [
            ",", "，", ".", "。", ";", "；", "\n", "(", ")",
            " แต่", " แล้ว", " จึง", " จน", " เพราะ", " เนื่องจาก",
            " อย่างไรก็ตาม", " ขณะเดียวกัน", " ส่วน", " อีกทั้ง", " โดย", " และ", " ว่า", "ว่า",
            "แต่", "แล้ว", "จึง", "จน", "เพราะ", "เนื่องจาก",
            "อย่างไรก็ตาม", "ขณะเดียวกัน", "ส่วน", "อีกทั้ง", "โดย", "และ",
        ]
        return self._scan_boundaries(text_lower, position, boundary_markers)

    def _evidence_segments(
        self,
        text_lower: str,
        matched_keywords: List[str],
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> List[str]:
        segments: List[str] = []
        seen: Set[Tuple[int, int]] = set()
        for span in self._coerce_match_spans(text_lower, matched_keywords, matched_spans):
            start = int(span["start"])
            bounds = self._sentence_bounds(text_lower, start)
            if bounds not in seen:
                seen.add(bounds)
                segment = self._resolve_references_in_span(text_lower, bounds[0], bounds[1]).strip()
                if segment:
                    segments.append(segment)
        return segments or [text_lower]

    def _evidence_span_records(
        self,
        text: str,
        matched_keywords: List[str],
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> List[Dict[str, Any]]:
        text_lower = text.lower()
        spans = self._coerce_match_spans(text_lower, matched_keywords, matched_spans)
        seen: Set[Tuple[str, int, int]] = set()
        records: List[Dict[str, Any]] = []
        for span in spans:
            start = int(span["start"])
            sentence_left, sentence_right = self._sentence_bounds(text_lower, start)
            clause_left, clause_right = self._clause_bounds(text_lower, start)
            for scope, left, right in (
                ("clause", clause_left, clause_right),
                ("sentence", sentence_left, sentence_right),
            ):
                key = (scope, left, right)
                if key in seen:
                    continue
                seen.add(key)
                records.append({
                    "scope": scope,
                    "start": left,
                    "end": right,
                    "text": text[max(0, left):min(len(text), right)].strip(),
                })
        return records

    def _actor_lexicon(self) -> List[str]:
        actors: Set[str] = set()
        for rule in CATEGORY_CONTEXT_RULES.values():
            actors.update(rule.get("required_actors", []))
        for rule in self.code_rules.values():
            actors.update(rule.get("external_terms", []))
            actors.update(rule.get("partner_terms", []))
        actors.update([
            "ผู้ป่วย", "ผู้รับบริการ", "เด็ก", "บุตร", "ลูก", "ลูกชาย", "ลูกสาว",
            "บิดา", "มารดา", "พ่อ", "แม่", "สามี", "ภรรยา", "แฟน", "คู่รัก",
            "พี่ชาย", "พี่สาว", "น้องชาย", "น้องสาว", "พี่", "น้อง",
            "ปู่", "ย่า", "ตา", "ยาย", "ลุง", "ป้า", "น้า", "อา", "หลาน",
            "ญาติ", "เพื่อน", "เพื่อนบ้าน", "เพื่อนร่วมงาน", "นายจ้าง", "เจ้าหนี้", "ผู้ปกครอง",
        ])
        return sorted((actor for actor in actors if actor), key=len, reverse=True)

    def _reference_clause_bounds(self, text_lower: str, position: int) -> Tuple[int, int]:
        boundary_markers = [
            ",", "，", ".", "。", ";", "；", "\n", "(", ")",
            " แต่", " แล้ว", " จึง", " จน", " เพราะ", " เนื่องจาก",
            " อย่างไรก็ตาม", " ขณะเดียวกัน", " ส่วน", " อีกทั้ง", " โดย", " และ", " ว่า", "ว่า",
            "แต่", "แล้ว", "จึง", "จน", "เพราะ", "เนื่องจาก",
            "อย่างไรก็ตาม", "ขณะเดียวกัน", "ส่วน", "อีกทั้ง", "โดย", "และ",
        ]
        return self._scan_boundaries(text_lower, position, boundary_markers)

    def _explicit_actor_mentions_before(self, text_lower: str, position: int) -> List[Dict[str, int | str]]:
        mentions: List[Dict[str, int | str]] = []
        for actor in self._actor_lexicon():
            start = text_lower.find(actor)
            while start >= 0 and start < position:
                end = start + len(actor)
                if end <= position:
                    mentions.append({"actor": actor, "start": start, "end": end})
                start = text_lower.find(actor, start + len(actor))
        mentions.sort(key=lambda item: (int(item["start"]), -(int(item["end"]) - int(item["start"]))))
        return mentions

    def _best_explicit_actor(self, text_lower: str, position: int, *, reference_term: str = "") -> str:
        candidates = self._explicit_actor_mentions_before(text_lower, position)
        if not candidates:
            return ""

        sentence_start, _sentence_end = self._sentence_bounds(text_lower, position)
        clause_start, _clause_end = self._reference_clause_bounds(text_lower, position)
        same_sentence = [item for item in candidates if sentence_start <= int(item["start"]) < position]
        same_clause = [item for item in candidates if clause_start <= int(item["start"]) < position]
        prev_sentence = [
            item for item in candidates
            if int(item["end"]) <= sentence_start and sentence_start - int(item["end"]) <= 180
        ]
        reporting_context = any(
            cue in text_lower[sentence_start:position]
            for cue in ("บอก", "ระบุ", "แจ้ง", "เล่า", "ยืนยัน", "ว่า")
        )
        sentence_subject = same_sentence[0] if same_sentence else None
        deferred_refs = {"รายนี้", "รายดังกล่าว", "รายเดิม", "คนนี้", "คนดังกล่าว", "คนเดิม"}

        best_actor = ""
        best_score = None
        for candidate in candidates:
            distance = max(0, position - int(candidate["end"]))
            score = max(0, 220 - distance)
            if candidate in same_clause:
                score += 160
            elif candidate in same_sentence:
                score += 95
            elif candidate in prev_sentence:
                score += 70
            if reference_term in deferred_refs and candidate in prev_sentence:
                score += 35
            if reporting_context and sentence_subject is not None:
                if candidate is sentence_subject:
                    score += 55
                elif len(same_sentence) > 1 and candidate is same_sentence[-1]:
                    score -= 35
            if best_score is None or score > best_score:
                best_actor = str(candidate["actor"])
                best_score = score
        return best_actor

    def _resolve_references_in_span(self, text_lower: str, start: int, end: int) -> str:
        span_text = text_lower[start:end]
        if not any(term in span_text for term in REFERENCE_TERMS):
            return span_text
        resolved = span_text
        occurrences: List[Tuple[int, int, str]] = []
        for term in sorted(REFERENCE_TERMS, key=len, reverse=True):
            local_start = span_text.find(term)
            while local_start >= 0:
                occurrences.append((start + local_start, start + local_start + len(term), term))
                local_start = span_text.find(term, local_start + len(term))
        for abs_start, abs_end, term in sorted(occurrences, key=lambda item: item[0], reverse=True):
            antecedent = self._best_explicit_actor(text_lower, abs_start, reference_term=term)
            if not antecedent:
                continue
            rel_start = abs_start - start
            rel_end = abs_end - start
            resolved = f"{resolved[:rel_start]}{antecedent}{resolved[rel_end:]}"
        return resolved

    def _cooccurs_in_window(self, windows: List[str], primary_terms: List[str], supporting_terms: List[str]) -> bool:
        return any(
            any(primary in window for primary in primary_terms)
            and any(supporting in window for supporting in supporting_terms)
            for window in windows
        )

    def _check_financial_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=36, matched_spans=matched_spans)
        segments = self._evidence_segments(text_lower, matched_keywords, matched_spans=matched_spans)
        denial_indicators = rule.get("denial_indicators", [])
        problem_indicators = rule.get("problem_indicators", [])

        if any(indicator in segment for segment in segments for indicator in denial_indicators):
            return False, 0.2, f"ข้อความปฏิเสธปัญหาการเงินโดยตรง จึงยังไม่สนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in problem_indicators):
            return True, 0.9, f"พบคำทางการเงินร่วมกับบริบทปัญหาชัดเจน เช่น หนี้/ค้างชำระ/จ่ายไม่ไหว จึงสนับสนุน {code_name}"

        return False, 0.3, f"พบเพียงคำกว้างอย่างเงิน/การเงิน แต่ยังไม่มีบริบทว่ากำลังเป็นปัญหาการเงินโดยตรงสำหรับ {code_name}"

    def _check_occupation_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=36, matched_spans=matched_spans)
        problem_indicators = rule.get("problem_indicators", [])
        neutral_indicators = rule.get("neutral_indicators", [])

        if any(indicator in window for window in windows for indicator in problem_indicators):
            return True, 0.85, f"พบบริบทการประกอบอาชีพที่เป็นปัญหาจริง เช่น ว่างงาน/ตกงาน/งานไม่มั่นคง จึงสนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in neutral_indicators):
            return False, 0.25, f"พบเพียงการเล่าข้อมูลอาชีพหรือการทำงานตามปกติ แต่ยังไม่พบว่าการประกอบอาชีพนั้นเป็นปัญหาโดยตรงสำหรับ {code_name}"

        return False, 0.3, f"ยังไม่พบบริบทว่าประเด็นด้านงานหรืออาชีพเป็นปัญหาโดยตรงสำหรับ {code_name}"

    def _check_education_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=36, matched_spans=matched_spans)
        problem_indicators = rule.get("problem_indicators", [])
        neutral_indicators = rule.get("neutral_indicators", [])

        if any(indicator in window for window in windows for indicator in problem_indicators):
            return True, 0.85, f"พบบริบทว่าการศึกษาเป็นปัญหาจริง เช่น ขาดเรียน/เรียนไม่ได้/ขาดโอกาส จึงสนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in neutral_indicators):
            return False, 0.25, f"พบเพียงการเล่าประวัติการเรียนหรือระดับการศึกษา แต่ยังไม่พบบริบทว่าการศึกษาเป็นปัญหาโดยตรงสำหรับ {code_name}"

        return False, 0.3, f"ยังไม่พบบริบทว่าประเด็นด้านการศึกษาเป็นปัญหาโดยตรงสำหรับ {code_name}"

    def _check_caregiver_burden_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        problem_indicators = rule.get("problem_indicators", [])
        neutral_indicators = rule.get("neutral_indicators", [])
        caregiving_terms = ["ดูแล", "ผู้ดูแล", "ช่วยดูแล", "เฝ้าไข้", "พาไปโรงพยาบาล", "ดูแลมารดา", "ดูแลบิดา"]

        if self._cooccurs_in_window(windows, caregiving_terms, problem_indicators):
            return True, 0.9, f"พบบริบทว่าเกิดภาระดูแลจริง เช่น ดูแลไม่ไหว/เหนื่อยดูแล/รับภาระลำพัง จึงสนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in neutral_indicators):
            return False, 0.25, f"พบเพียงการกล่าวว่ามีบทบาทดูแล แต่ยังไม่พบว่าการดูแลนั้นกลายเป็นภาระปัญหาโดยตรงสำหรับ {code_name}"

        return False, 0.3, f"ยังไม่พบบริบทภาระดูแลที่ชัดเจนพอสำหรับ {code_name}"

    def _check_external_relationship_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        external_terms = rule.get("external_terms", [])
        problem_indicators = rule.get("problem_indicators", [])
        neutral_indicators = rule.get("neutral_indicators", [])

        if self._cooccurs_in_window(windows, external_terms, problem_indicators):
            return True, 0.85, f"พบบุคคลนอกครอบครัวร่วมกับคำที่ชี้ความขัดแย้งหรืออยู่ร่วมไม่ได้ จึงสนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in neutral_indicators):
            return False, 0.25, f"พบเพียงการกล่าวถึงบุคคลนอกครอบครัว เช่น เพื่อนบ้าน/เพื่อนร่วมงาน แต่ยังไม่พบว่าความสัมพันธ์นั้นเป็นปัญหาโดยตรงสำหรับ {code_name}"

        return False, 0.3, f"ยังไม่พบบริบทความขัดแย้งกับบุคคลนอกครอบครัวที่ชัดเจนพอสำหรับ {code_name}"

    def _check_external_harm_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        external_terms = rule.get("external_terms", [])
        problem_indicators = rule.get("problem_indicators", [])
        if self._cooccurs_in_window(windows, external_terms, problem_indicators):
            return True, 0.88, f"พบบุคคลนอกครอบครัวร่วมกับพฤติกรรมคุกคาม/เอาเปรียบ/ดูหมิ่น จึงสนับสนุน {code_name}"
        return False, 0.3, f"ยังไม่พบบริบทว่าการคุกคามหรือการเอาเปรียบจากคนนอกครอบครัวเกิดขึ้นชัดเจนพอสำหรับ {code_name}"

    def _check_romantic_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=36, matched_spans=matched_spans)
        partner_terms = rule.get("partner_terms", [])
        problem_indicators = rule.get("problem_indicators", [])
        neutral_indicators = rule.get("neutral_indicators", [])

        if self._cooccurs_in_window(windows, partner_terms, problem_indicators):
            return True, 0.85, f"พบบริบทคู่รัก/ชีวิตคู่ร่วมกับสัญญาณปัญหาความรักโดยตรง จึงสนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in neutral_indicators):
            return False, 0.25, f"พบเพียงการกล่าวถึงความรักหรือคู่รักทั่วไป แต่ยังไม่พบบริบทว่าความสัมพันธ์นั้นเป็นปัญหาโดยตรงสำหรับ {code_name}"

        return False, 0.3, f"ยังไม่พบบริบทปัญหาความรักหรือชีวิตคู่ที่ชัดเจนพอสำหรับ {code_name}"

    def _check_education_impairment_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=36, matched_spans=matched_spans)
        learning_indicators = rule.get("learning_indicators", [])
        impairment_indicators = rule.get("impairment_indicators", [])
        has_local_joint_context = self._cooccurs_in_window(windows, learning_indicators, impairment_indicators)

        if has_local_joint_context:
            return True, 0.88, f"พบบริบทว่าความเจ็บป่วย/ความบกพร่องส่งผลต่อการเรียนโดยตรง จึงสนับสนุน {code_name}"

        return False, 0.25, f"พบคำที่เกี่ยวกับความบกพร่องหรืออุบัติเหตุ แต่ยังไม่พบหลักฐานว่ากระทบการเรียนโดยตรงสำหรับ {code_name}"

    def _check_issue_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
        positive_label: str,
        neutral_label: str,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        issue_indicators = rule.get("issue_indicators", [])
        neutral_indicators = rule.get("neutral_indicators", [])

        if any(indicator in window for window in windows for indicator in issue_indicators):
            return True, 0.88, f"พบ{positive_label} จึงสนับสนุน {code_name}"

        if any(indicator in window for window in windows for indicator in neutral_indicators):
            return False, 0.25, f"พบเพียง{neutral_label} แต่ยังไม่พบว่ามีข้อพิพาทหรือการถูกปฏิเสธสิทธิโดยตรงสำหรับ {code_name}"

        return False, 0.3, f"ยังไม่พบบริบทข้อพิพาทหรือการใช้สิทธิที่เป็นปัญหาชัดเจนพอสำหรับ {code_name}"

    def _check_migration_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=24, matched_spans=matched_spans)
        migration_indicators = rule.get("migration_indicators", [])
        country_terms = set(rule.get("country_terms", []))
        non_migration_contexts = rule.get("non_migration_contexts", [])

        if any(indicator in window for window in windows for indicator in migration_indicators):
            return True, 0.9, f"พบคำที่ชี้ถึงสถานะต่างชาติ/เอกสาร/การเข้าเมืองโดยตรง จึงสนับสนุน {code_name}"

        matched_country_only = all(keyword in country_terms for keyword in matched_keywords if keyword)
        if matched_country_only:
            if any(context in window for window in windows for context in non_migration_contexts):
                return False, 0.2, f"พบเพียงชื่อประเทศในบริบทที่ไม่ชี้สถานะการเข้าเมือง เช่น อาหาร/ภาษา จึงยังไม่ควรสรุปเป็น {code_name}; ควรตรวจเอกสารทะเบียน/สัญชาติ"
            return False, 0.28, f"พบเพียงชื่อประเทศหรือสัญชาติ แต่ยังไม่มีข้อเท็จจริงชัดว่ามีสถานะต่างด้าวหรือเข้าเมืองผิดกฎหมาย จึงควรระบุเป็นข้อสงสัยและตรวจเอกสารทะเบียน/สัญชาติก่อน"

        return False, 0.3, f"ยังไม่พบบริบทด้านการเข้าเมืองหรือสถานะเอกสารที่เพียงพอสำหรับ {code_name}"

    def _evaluate_domain_problem_nature(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        profile: Dict,
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        """Validate candidate against domain problem indicators vs neutral mentions."""
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        problem_indicators = rule.get("problem_indicators", profile.get("problem_indicators", []))
        neutral_indicators = rule.get("neutral_indicators", profile.get("neutral_indicators", []))

        if not problem_indicators and not neutral_indicators:
            return True, 1.0, f"ตรวจพบบริบทสอดคล้องกับ {code_name}"

        has_problem = any(ind in w for w in windows for ind in problem_indicators) or any(ind in text_lower for ind in problem_indicators)
        has_neutral = any(ind in w for w in windows for ind in neutral_indicators)

        # Check if only neutral keywords matched without any problem indicator
        matched_only_neutral = all(kw in neutral_indicators for kw in matched_keywords)

        if has_problem:
            return True, 1.0, f"ตรวจพบบริบทปัญหาที่ชัดเจนตรงตามเกณฑ์ของ {code_name}"

        if matched_only_neutral or has_neutral:
            return False, 0.25, f"พบเพียงการกล่าวถึงคำทั่วไป ({', '.join(matched_keywords[:2])}) โดยไม่มีหลักฐานบ่งชี้ภาวะปัญหาหรือข้อพิพาทโดยตรงสำหรับ {code_name}"

        return True, 0.75, f"พบบริบททั่วไปที่เกี่ยวข้องกับ {code_name}"

    def _check_distress_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        """Validate broad distress terms with intensity, stressor, or daily-life impact."""
        segments = self._evidence_segments(text_lower, matched_keywords, matched_spans=matched_spans)
        distress_terms = rule.get("distress_indicators", [])
        impact_terms = rule.get("impact_indicators", [])
        stressor_terms = rule.get("stressor_indicators", [])
        severity_terms = rule.get("severity_indicators", [])
        mild_terms = rule.get("mild_indicators", [])
        minimum_signal_count = int(rule.get("minimum_signal_count", 2))

        distress_matches = [
            term for term in distress_terms
            if term in matched_keywords or any(term in segment for segment in segments)
        ]
        impact_matches = [term for term in impact_terms if any(term in segment for segment in segments)]
        stressor_matches = [term for term in stressor_terms if any(term in segment for segment in segments)]
        severity_matches = [term for term in severity_terms if any(term in segment for segment in segments)]
        mild_matches = [term for term in mild_terms if any(term in segment for segment in segments)]

        if not distress_matches:
            return False, 0.25, f"ยังไม่พบคำบ่งชี้ความเครียดหรือความกังวลที่สอดคล้องกับ {code_name}"

        signal_count = sum(
            1 for matches in (impact_matches, stressor_matches, severity_matches)
            if matches
        )

        if mild_matches and not impact_matches and not severity_matches:
            mild_text = ", ".join(mild_matches[:2])
            return False, 0.25, f"พบคำบอกความเครียด แต่มีบริบทว่าอาการเล็กน้อยหรือยังใช้ชีวิตได้ตามปกติ ({mild_text})"

        if impact_matches:
            impact_text = ", ".join(impact_matches[:2])
            support_bits = []
            if stressor_matches:
                support_bits.append(f"เหตุเครียด: {', '.join(stressor_matches[:2])}")
            if severity_matches:
                support_bits.append(f"ความรุนแรง: {', '.join(severity_matches[:2])}")
            support_text = f" ร่วมกับ{'; '.join(support_bits)}" if support_bits else ""
            return True, 1.0, f"พบความเครียดที่มีผลต่อชีวิตประจำวัน ({impact_text}){support_text} จึงสนับสนุน {code_name}"

        if signal_count >= minimum_signal_count:
            evidence = []
            if stressor_matches:
                evidence.append(f"เหตุเครียด: {', '.join(stressor_matches[:2])}")
            if severity_matches:
                evidence.append(f"ความรุนแรง: {', '.join(severity_matches[:2])}")
            evidence_text = "; ".join(evidence)
            return True, 0.85, f"พบความเครียดพร้อมบริบทสนับสนุน ({evidence_text}) จึงควรติดตามเป็น {code_name}"

        return False, 0.35, f"พบคำว่าเครียด แต่ยังไม่พบผลกระทบต่อชีวิตประจำวันหรือเหตุเครียดชัดเจนพอสำหรับ {code_name}"

    def _check_spouse_communication_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        spouse_actors = rule.get("spouse_actors", ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "ผัว", "เมีย", "คู่รัก"])
        parent_actors = rule.get("parent_actors", ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง"])
        child_victims = rule.get("child_victims", ["ลูก", "บุตร", "เด็ก", "หลาน"])
        communication_indicators = rule.get("communication_indicators", [])
        external_actors = ["เจ้าหนี้", "เพื่อนบ้าน", "เพื่อนร่วมงาน", "นายจ้าง", "ลูกค้า", "คนอื่น"]

        spouse_in_window = [s for s in spouse_actors if any(s in w for w in windows)]
        parent_in_window = [p for p in parent_actors if any(p in w for w in windows)]
        child_in_window = [c for c in child_victims if any(c in w for w in windows)]
        comm_found = [c for c in communication_indicators if any(c in w for w in windows)]
        external_in_window = [e for e in external_actors if any(e in w for w in windows)]

        # If conflict is with external party (e.g. เจ้าหนี้), reject 0101
        if external_in_window and not spouse_in_window:
            ext_text = ", ".join(external_in_window[:2])
            return False, 0.25, f"พบการสื่อสาร/ข้อพิพาทกับบุคคลภายนอก ({ext_text}) ไม่ใช่ปัญหาความสัมพันธ์คู่สมรสสำหรับ {code_name}"

        # Specific guard: "พ่อไม่สนใจ" or "แม่ไม่สนใจ" in parent-child context without spouse
        if (parent_in_window or child_in_window) and not spouse_in_window:
            actors_text = ", ".join((parent_in_window + child_in_window)[:2])
            return False, 0.25, f"พบบริบทความสัมพันธ์พ่อแม่-ลูก ({actors_text}) ซึ่งสะท้อนประเด็นการอบรมเลี้ยงดู/การละเลยบุตร ไม่ใช่ปัญหาการสื่อสารระหว่างคู่สมรสสำหรับ {code_name}"

        if spouse_in_window and (comm_found or any(kw in text_lower for kw in matched_keywords)):
            spouse_text = ", ".join(spouse_in_window[:2])
            return True, 1.0, f"พบบริบทการสื่อสาร/ความสัมพันธ์ระหว่างคู่สมรส ({spouse_text}) ชัดเจน สอดคล้องกับ {code_name}"

        if spouse_in_window:
            return True, 0.85, f"พบบริพบคู่สมรสที่ตรงกับเกณฑ์ของ {code_name}"

        return False, 0.25, f"ไม่พบบริบทคู่สมรสในประโยคที่เกิดปัญหาการสื่อสารหรือการขัดแย้ง สำหรับ {code_name}"

    def _check_disinterest_behavior_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        disinterest_indicators = rule.get("disinterest_indicators", [])
        external_stressor_indicators = rule.get("external_stressor_indicators", [])
        generic_keywords = rule.get("generic_keywords", ["ขาดเรียน", "ไม่ได้เข้าเรียน", "ไม่ได้เรียน", "ออกจากโรงเรียน", "ขาดเรียนบ่อย"])

        has_explicit_disinterest = any(ind in text_lower for ind in disinterest_indicators)
        has_external_stressor = any(ind in text_lower for ind in external_stressor_indicators)
        is_only_generic_absenteeism = all(kw in generic_keywords for kw in matched_keywords)

        if has_explicit_disinterest:
            dis_found = [ind for ind in disinterest_indicators if ind in text_lower]
            return True, 1.0, f"พบหลักฐานเชิงประจักษ์ด้านพฤติกรรม/ทัศนคติไม่สนใจเรียน ({', '.join(dis_found[:2])}) สอดคล้องกับนิยามของ {code_name}"

        # If only generic absenteeism ("ขาดเรียนบ่อย") occurs and external stressors exist
        if is_only_generic_absenteeism and has_external_stressor:
            ext_found = [ind for ind in external_stressor_indicators if ind in text_lower]
            ext_str = ", ".join(ext_found[:2])
            return False, 0.25, f"พบการขาดเรียนร่วมกับปัจจัยกดดันภายนอก ({ext_str}) ยังไม่มีหลักฐานว่าเด็กปฏิเสธการเรียนด้วยตนเอง จึงไม่สรุปเป็น {code_name} (แนะนำประเมินความเสี่ยงด้านการศึกษา/การถูกกระทำ)"

        if is_only_generic_absenteeism:
            return True, 0.65, f"พบการขาดเรียนหรือไม่ได้เข้าเรียน แต่ยังขาดหลักฐานทัศนคติไม่สนใจเรียนโดยตรงสำหรับ {code_name}"

        return True, 0.8, f"พบคำสำคัญสอดคล้องกับ {code_name}"

    def _check_parenting_context(
        self,
        code_name: str,
        text_lower: str,
        matched_keywords: List[str],
        rule: Dict,
        *,
        matched_spans: Optional[List[Dict[str, int | str]]] = None,
    ) -> Tuple[bool, float, str]:
        windows = self._keyword_windows(text_lower, matched_keywords, radius=40, matched_spans=matched_spans)
        parent_actors = rule.get("parent_actors", ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง"])
        child_victims = rule.get("child_victims", ["ลูก", "บุตร", "เด็ก", "หลาน"])
        parenting_indicators = rule.get("parenting_indicators", [])

        parent_found = [p for p in parent_actors if any(p in w for w in windows) or p in text_lower]
        child_found = [c for c in child_victims if any(c in w for w in windows) or c in text_lower]
        problem_found = [pi for pi in parenting_indicators if any(pi in w for w in windows) or pi in text_lower]

        if (parent_found or child_found) and problem_found:
            return True, 0.9, f"พบบริบทปัญหาการอบรมเลี้ยงดูบุตรหรือการละเลยจากผู้ปกครอง ({', '.join(problem_found[:2])}) สอดคล้องกับ {code_name}"

        if parent_found or child_found:
            return True, 0.75, f"พบบริบทความสัมพันธ์พ่อแม่-ลูกที่เกี่ยวข้องกับ {code_name}"

        return False, 0.3, f"ไม่พบบริบทปัญหาการอบรมเลี้ยงดูบุตรที่ชัดเจนสำหรับ {code_name}"

    def _check_temporal_context(
        self,
        code_name: str,
        text_lower: str,
        local_contexts: List[str],
    ) -> Tuple[bool, float, str]:
        """Check if problem is in the past and resolved (not current).

        Handles:
        1. Pure past resolved: "เคยป่วยแต่หายแล้ว" → Filter out
        2. Mixed temporal: "แม่เคยป่วยแต่หายแล้ว แต่ลูกกำลังป่วย" → Check for current indicators
        3. Current: No past markers → Allow through
        """
        combined_text = " ".join(local_contexts)

        found = lambda lexicon: [m for m in lexicon if m in combined_text]

        recent_found = found(RECENT_PAST_MARKERS)
        ongoing_found = found(ONGOING_MARKERS)
        resolution_found = found(RESOLUTION_MARKERS)
        past_found = found(PAST_TIME_MARKERS)
        deictic_found = found(PRESENT_DEICTIC_MARKERS)

        # A present deictic followed by a positive-state term states resolution
        # compositionally ("ปัจจุบันแต่งงานใหม่มีความสุขดี", "ตอนนี้อยู่ปลอดภัย"),
        # instead of requiring each phrasing to be enumerated.
        deictic_positive = []
        for deictic in deictic_found:
            tail = combined_text.split(deictic, 1)[1][:_DEICTIC_WINDOW]
            for term in POSITIVE_STATE_TERMS:
                if term in tail:
                    deictic_positive.append(f"{deictic}…{term}")
                    break

        resolved_signals = resolution_found + deictic_positive

        # Case 1: recent past overrides everything unless explicitly resolved.
        # "ทำร้ายเมื่อคืนนี้" is past tense but an active problem.
        if recent_found and not resolved_signals:
            markers_text = ", ".join(recent_found[:2])
            return True, 1.0, (
                f"พบบริบทว่าเป็นเหตุการณ์ที่เพิ่งเกิด ({markers_text}) "
                f"ถือเป็นปัญหาปัจจุบันสำหรับ {code_name}"
            )

        # Case 2: explicit resolution, with no ongoing aspect to contradict it.
        if resolved_signals and not ongoing_found:
            markers_text = ", ".join(resolved_signals[:2])
            return False, 0.15, (
                f"พบบริบทว่าปัญหาคลี่คลายแล้ว ({markers_text}) "
                f"ไม่ใช่ปัญหาปัจจุบันสำหรับ {code_name}"
            )

        # Case 3: ongoing aspect present → problem persists despite past mentions.
        if ongoing_found:
            markers_text = ", ".join(ongoing_found[:2])
            return True, 1.0, (
                f"พบบริบทว่ายังเป็นปัญหาปัจจุบัน ({markers_text}) "
                f"แม้จะมีการกล่าวถึงอดีต สำหรับ {code_name}"
            )

        # Case 4: past reference with no resolution evidence → unresolved past.
        # Downweight for L2 review rather than filtering outright, so an
        # unstated outcome does not silently drop a real problem.
        if past_found:
            markers_text = ", ".join(past_found[:3])
            return True, 0.7, (
                f"พบการกล่าวถึงอดีต ({markers_text}) แต่ไม่พบหลักฐานว่าคลี่คลายแล้ว "
                f"จึงคงไว้เพื่อตรวจสอบสำหรับ {code_name}"
            )

        # Case 5: no temporal markers at all → assume current.
        return True, 1.0, (
            f"ไม่พบบริบทว่าเป็นอดีตที่แก้ไขแล้ว ถือเป็นปัญหาปัจจุบันสำหรับ {code_name}"
        )

    def _check_parent_child_relationship(
        self,
        code_name: str,
        text_lower: str,
        local_contexts: List[str],
        rule: Dict,
    ) -> Tuple[bool, float, str]:
        """Check if violence involves parent → child relationship (for code 0206)."""

        parent_actors = rule.get("parent_actors", [])
        child_victims = rule.get("child_victims", [])
        violence_indicators = rule.get("violence_indicators", [])

        # Check EACH local context window separately (not combined)
        # This handles multi-actor scenarios like "สามีทำร้ายภรรยา และภรรยาก็ทำร้ายลูกตามด้วย"
        for context in local_contexts:
            parent_found = [actor for actor in parent_actors if actor in context]
            child_found = [victim for victim in child_victims if victim in context]
            violence_found = [v for v in violence_indicators if v in context]
            spouse_found = [spouse for spouse in SPOUSE_ACTORS if spouse in context]

            # If this context window has parent-child indicators
            if parent_found and child_found:
                if violence_found:
                    parent_text = ", ".join(parent_found[:2])
                    child_text = ", ".join(child_found[:2])
                    return True, 1.0, f"พบบริบทชัดเจนว่า {parent_text} ทำร้าย {child_text} สอดคล้องกับ {code_name}"
                else:
                    return True, 0.85, f"พบความสัมพันธ์พ่อแม่-ลูก แต่ไม่ชัดเจนว่ามีการทำร้าย สำหรับ {code_name}"

        # Check combined text only if no local context matched
        combined_text = " ".join(local_contexts)
        parent_found_all = [actor for actor in parent_actors if actor in combined_text]
        child_found_all = [victim for victim in child_victims if victim in combined_text]
        spouse_found_all = [spouse for spouse in SPOUSE_ACTORS if spouse in combined_text]

        # If spouse indicators are present but no parent-child in same window, could be spouse violence
        if spouse_found_all and not parent_found_all and not child_found_all:
            spouse_text = ", ".join(spouse_found_all[:2])
            return False, 0.25, f"พบบริบทคู่สมรส ({spouse_text}) ไม่ใช่ความสัมพันธ์พ่อแม่-ลูก สำหรับ {code_name}"

        if not parent_found_all and not child_found_all:
            return False, 0.30, f"ไม่พบบริบทความสัมพันธ์พ่อแม่-ลูกที่ชัดเจน สำหรับ {code_name}"

        return True, 0.60, f"พบบริบทบางส่วนของความสัมพันธ์พ่อแม่-ลูก แต่ไม่สมบูรณ์ สำหรับ {code_name}"

    def _check_spouse_relationship(
        self,
        code_name: str,
        text_lower: str,
        local_contexts: List[str],
        rule: Dict,
    ) -> Tuple[bool, float, str]:
        """Check if violence involves spouse relationship (for code 0102)."""
        combined_text = " ".join(local_contexts)

        spouse_actors = rule.get("spouse_actors", [])
        violence_indicators = rule.get("violence_indicators", [])

        # Check for spouse indicators
        spouse_found = [spouse for spouse in spouse_actors if spouse in combined_text]
        violence_found = [v for v in violence_indicators if v in combined_text]

        # Check for parent-child indicators (conflicting)
        parent_found = [actor for actor in PARENT_CHILD_ACTORS["parent"] if actor in combined_text]
        child_found = [victim for victim in PARENT_CHILD_ACTORS["child"] if victim in combined_text]

        if (parent_found or child_found) and not spouse_found:
            relation_text = ", ".join((parent_found + child_found)[:2])
            return False, 0.25, f"พบบริบทพ่อแม่-ลูก ({relation_text}) ไม่ใช่ความสัมพันธ์คู่สมรส สำหรับ {code_name}"

        if spouse_found and violence_found:
            spouse_text = ", ".join(spouse_found[:2])
            return True, 1.0, f"พบบริบทชัดเจนว่าเกี่ยวกับคู่สมรส ({spouse_text}) และมีความรุนแรง สอดคล้องกับ {code_name}"

        if spouse_found:
            return True, 0.80, f"พบบริบทคู่สมรส แต่ไม่ชัดเจนว่ามีความรุนแรง สำหรับ {code_name}"

        return False, 0.30, f"ไม่พบบริบทความสัมพันธ์คู่สมรสที่ชัดเจน สำหรับ {code_name}"

    def _extract_actors_from_text(self, text: str) -> Dict[str, Any]:
        """Extract actors and relationships from text."""
        text_lower = text.lower()

        result = {
            "has_parent": False,
            "has_child": False,
            "has_spouse": False,
            "has_self": False,
            "has_violence": False,
            "parent_actors": [],
            "child_actors": [],
            "spouse_actors": [],
            "violence_keywords": [],
            "relationship_type": None  # "parent_child", "spouse", "self", "other", "mixed"
        }

        # Check for parent actors
        for parent in PARENT_CHILD_ACTORS["parent"]:
            if parent in text_lower:
                result["has_parent"] = True
                result["parent_actors"].append(parent)

        # Check for child victims
        for child in PARENT_CHILD_ACTORS["child"]:
            if child in text_lower:
                result["has_child"] = True
                result["child_actors"].append(child)

        # Check for spouse actors
        for spouse in SPOUSE_ACTORS:
            if spouse in text_lower:
                result["has_spouse"] = True
                result["spouse_actors"].append(spouse)

        # Check for self-reference
        for self_ref in SELF_REFERENCE_INDICATORS:
            if self_ref in text_lower:
                result["has_self"] = True
                break

        # Check for violence keywords
        for violence in VIOLENCE_KEYWORDS:
            if violence in text_lower:
                result["has_violence"] = True
                result["violence_keywords"].append(violence)

        # Determine relationship type
        if result["has_parent"] and result["has_child"]:
            result["relationship_type"] = "parent_child"
        elif result["has_spouse"]:
            if result["has_parent"] or result["has_child"]:
                result["relationship_type"] = "mixed"
            else:
                result["relationship_type"] = "spouse"
        elif result["has_self"]:
            result["relationship_type"] = "self"
        else:
            result["relationship_type"] = "other"

        return result

    def _resolve_conflicting_codes(self, problems: List[Dict], text: str) -> List[Dict]:
        """Resolve conflicting codes based on actor relationships."""
        if not problems:
            return problems

        # Extract actors once
        actors = self._extract_actors_from_text(text)

        # Get detected codes
        detected_codes = {p["code"] for p in problems}

        # Rule 1: 0102 vs 0206 conflict - verify presence of actual spouse vs parent-child violence
        if "0102" in detected_codes and "0206" in detected_codes:
            spouse_violence_indicators = ["ทำร้ายภรรยา", "ทำร้ายสามี", "ตีภรรยา", "ตีสามี", "ผัวตี", "เมียตี", "แฟนทำร้าย", "คู่สมรสทำร้าย", "ทุบตีภรรยา", "ทุบตีสามี"]
            has_explicit_spouse_violence = any(sv in text for sv in spouse_violence_indicators) or (
                actors["has_spouse"] and any(
                    any(s in text[max(0, text.find(v)-40):text.find(v)+len(v)+40] for s in SPOUSE_ACTORS)
                    for v in VIOLENCE_KEYWORDS if v in text
                )
            )

            parent_child_violence_indicators = ["ตีเด็ก", "ตีลูก", "ทำร้ายเด็ก", "ทำร้ายลูก", "ทุบตีลูก", "ทำร้ายบุตร", "ตีหลาน"]
            has_explicit_parent_child_violence = any(pv in text for pv in parent_child_violence_indicators) or (
                (actors["has_parent"] or actors["has_child"]) and any(
                    any(p in text[max(0, text.find(v)-40):text.find(v)+len(v)+40] or c in text[max(0, text.find(v)-40):text.find(v)+len(v)+40]
                        for p in PARENT_CHILD_ACTORS["parent"] for c in PARENT_CHILD_ACTORS["child"])
                    for v in VIOLENCE_KEYWORDS if v in text
                )
            )

            if has_explicit_spouse_violence and has_explicit_parent_child_violence:
                # Both exist (multi-actor scenario)
                pass
            elif has_explicit_parent_child_violence and not has_explicit_spouse_violence:
                # Only parent-child violence exists
                problems = [p for p in problems if p["code"] != "0102"]
            elif has_explicit_spouse_violence and not has_explicit_parent_child_violence:
                # Only spouse violence exists
                problems = [p for p in problems if p["code"] != "0206"]
            elif actors["relationship_type"] == "parent_child":
                problems = [p for p in problems if p["code"] != "0102"]
            elif actors["relationship_type"] == "spouse":
                problems = [p for p in problems if p["code"] != "0206"]

        # Rule 2: X60-X84 vs 0102/0206/T74 conflict
        if "X60-X84" in detected_codes:
            if actors["relationship_type"] in ["parent_child", "spouse"] and not actors["has_self"]:
                # Remove X60-X84 if violence is clearly from others
                problems = [p for p in problems if p["code"] != "X60-X84"]
            elif actors["has_self"] and any(code in detected_codes for code in ["0102", "0206", "T74"]):
                # Both self-harm and abuse can co-exist
                pass

        # Rule 3: 0102 should not exist without spouse indicators
        if "0102" in detected_codes and not actors["has_spouse"]:
            if actors["has_parent"] or actors["has_child"]:
                problems = [p for p in problems if p["code"] != "0102"]

        # Rule 4: 0206 should not exist without parent-child indicators
        if "0206" in detected_codes and not (actors["has_parent"] or actors["has_child"]):
            if actors["has_spouse"]:
                problems = [p for p in problems if p["code"] != "0206"]

        # Rule 5: 0101 (Spouse communication) should not exist in purely parent-child context without spouse
        if "0101" in detected_codes and not actors["has_spouse"]:
            if actors["has_parent"] or actors["has_child"]:
                problems = [p for p in problems if p["code"] != "0101"]

        return problems

    def _calculate_confidence(
        self,
        text_lower: str,
        matched_keywords: List[str],
        all_keywords: List[str],
        confidence_multiplier: float,
    ) -> float:
        """Calculate a differentiated confidence score from match strength.

        The old score used only the number of matched keywords, so many
        one-keyword matches landed on the exact same confidence. This keeps the
        score deterministic while adding evidence quality: keyword specificity,
        taxonomy coverage, and repeated mentions in the case text.
        """
        unique_matches = list(dict.fromkeys(matched_keywords))
        if not unique_matches:
            return 0.0

        match_count_score = min(0.24, 0.10 * len(unique_matches))
        coverage = len(unique_matches) / max(len(all_keywords), 1)
        coverage_score = min(0.10, coverage * 0.18)
        avg_keyword_length = sum(len(keyword) for keyword in unique_matches) / len(unique_matches)
        specificity_score = min(0.12, (avg_keyword_length / 24) * 0.12)
        phrase_bonus = 0.04 if any(len(keyword) >= 10 or " " in keyword for keyword in unique_matches) else 0.0
        occurrences = sum(text_lower.count(keyword) for keyword in unique_matches)
        repetition_score = min(0.06, max(0, occurrences - len(unique_matches)) * 0.03)

        raw_confidence = (
            0.50
            + match_count_score
            + coverage_score
            + specificity_score
            + phrase_bonus
            + repetition_score
        )
        final_confidence = raw_confidence * confidence_multiplier
        return round(max(0.05, min(0.95, final_confidence)), 4)
    
    def _has_other_person_mention(self, text: Any) -> bool:
        """ตรวจสอบว่ามีการกล่าวถึงบุคคลอื่นหรือไม่"""
        other_person_words = [
            "สามี", "ภรรยา", "แฟน", "พ่อ", "แม่", "ลูก", 
            "พี่", "น้อง", "เพื่อน", "คนอื่น", "ใคร" ,"เขา", "ญาติ","กิ๊ก","ชู้" , "หลาน", "ปู่ย่าตายาย", "คุณครู", "ครู", "ครูฝึก", "ครูฝึกสอน","นายจ้าง","ลูกจ้าง","เพื่อนบ้าน","เพื่อนร่วมงาน","เพื่อนสมัยเรียน"
        ]
        if isinstance(text, list):
            return any(any(word in segment for word in other_person_words) for segment in text if isinstance(segment, str))
        return any(word in str(text) for word in other_person_words)
    
    def _is_self_action(self, text: str) -> bool:
        """ตรวจสอบว่าเป็นการกระทำต่อตัวเองหรือไม่ (self-harm, not possession)"""

        # Possession patterns that should NOT be considered self-action
        possession_patterns = [
            "ของตนเอง", "ของตัวเอง", "ลูกของตน", "ลูกเลี้ยงของตนเอง",
            "บุตรของตน", "ครอบครัวของตนเอง", "พ่อแม่ของตนเอง"
        ]

        # If it's just possession, not self-harm
        if any(pattern in text for pattern in possession_patterns):
            # Check if it's ALSO self-harm (rare)
            if not any(harm in text for harm in ["ทำร้ายตัวเอง", "ฆ่าตัวตาย", "กรีดข้อมือตัวเอง"]):
                return False  # Just possession, not self-action

        # True self-action patterns (self-harm)
        self_harm_patterns = [
            "ทำร้ายตัวเอง", "ทำร้ายร่างกายตัวเอง", "ทำร้ายตนเอง",
            "ฆ่าตัวตาย", "กรีดข้อมือ", "เจ็บตัวเอง", "กรีดข้อมือตัวเอง",
            "คิดจะฆ่าตัวตาย", "คิดฆ่าตัวตาย", "ไม่อยากมีชีวิต", "ไม่อยากอยู่",
            "แขวนคอ", "กินยาเกิน"
        ]

        return any(pattern in text for pattern in self_harm_patterns)
    
    def _find_conflicting_codes(self, detected_codes: Set[str]) -> Dict[str, List[str]]:
        """หา codes ที่ conflict กัน"""
        conflicts = {}
        
        for code in detected_codes:
            if code in self.code_rules:
                conflicting = self.code_rules[code].get("conflicting_codes", [])
                overlaps = [c for c in conflicting if c in detected_codes]
                if overlaps:
                    conflicts[code] = overlaps

        return conflicts

    def _downgrade_generic_codes(
        self,
        results: List[DetectedProblem]
    ) -> List[DetectedProblem]:
        present_codes = {problem.code for problem in results}
        for problem in results:
            rule = self.code_rules.get(problem.code, {})
            preferred = list(rule.get("prefer_specific_codes", []))

            # Automatically check Category Semantic Profile fallback codes
            prefix = self._get_category_prefix(problem.code)
            profile = CATEGORY_SEMANTIC_PROFILES.get(prefix, {})
            fallback_codes = profile.get("generic_fallback_codes", [])

            if problem.code in fallback_codes:
                same_cat_specific = [
                    p.code for p in results
                    if p.code != problem.code and self._get_category_prefix(p.code) == prefix and p.code not in fallback_codes
                ]
                for sc in same_cat_specific:
                    if sc not in preferred:
                        preferred.append(sc)

            overlapping = [code for code in preferred if code in present_codes]
            if not overlapping:
                continue
            problem.context_valid = False
            problem.detection_level = "L1-NeedsValidation"
            problem.confidence = min(problem.confidence, 0.24)
            problem.reasoning = (
                f"พบรหัสเฉพาะกว่าในหมวดเดียวกันแล้ว ({', '.join(overlapping[:3])}) "
                f"จึงลดน้ำหนัก {problem.name} เพื่อหลีกเลี่ยงการสรุปซ้ำแบบรหัสอื่นๆ"
            )
            problem.validation_notes = problem.reasoning
        return results

    def _dedupe_exact_issue_codes(
        self,
        results: List[DetectedProblem],
    ) -> Tuple[List[DetectedProblem], List[DetectedProblem]]:
        kept_results = list(results)
        removed_results: List[DetectedProblem] = []

        for group in EXACT_DUPLICATE_CODE_GROUPS:
            group_codes = set(group.get("codes", []))
            present = [problem for problem in kept_results if problem.code in group_codes]
            if len(present) <= 1:
                continue

            preferred_code = group.get("preferred", "")
            chosen = next((problem for problem in present if problem.code == preferred_code), None)
            if chosen is None:
                chosen = max(present, key=lambda problem: (problem.confidence, problem.severity, problem.code))

            survivors: List[DetectedProblem] = []
            for problem in kept_results:
                if problem.code not in group_codes or problem.code == chosen.code:
                    survivors.append(problem)
                    continue

                problem.context_valid = False
                problem.detection_level = "L1-NeedsValidation"
                problem.confidence = min(problem.confidence, 0.24)
                problem.reasoning = (
                    f"พบรหัสที่สื่อประเด็นเดียวกันอยู่แล้ว ({chosen.code} {chosen.name}) "
                    f"จึงลดน้ำหนัก {problem.code} {problem.name} เพื่อหลีกเลี่ยงการสรุปซ้ำของ {group.get('label', 'ประเด็นเดียวกัน')}"
                )
                problem.validation_notes = problem.reasoning
                removed_results.append(problem)

            kept_results = survivors

        return kept_results, removed_results
    
    def detect(self, text: str) -> Tuple[List[DetectedProblem], Dict]:
        """
        ตรวจจับปัญหาพร้อม Context Validation
        
        Returns:
            (problems, metadata)
            metadata includes: conflicts, needs_l2_codes, etc.
        """
        if not text or not self.taxonomy:
            return [], {}
        
        text_lower = text.lower()
        results = []
        detected_codes = set()
        needs_l2_codes = []
        
        # Phase 1: Keyword Matching
        for code, info in self.taxonomy.items():
            # Use cached lowered keywords (optimization 7)
            lowered_kws = self._lowered_keywords.get(code, [])
            if not lowered_kws:
                continue
            
            matched = [kw for kw in lowered_kws if keyword_in_text(kw, text_lower)]
            matched_spans = self._find_keyword_occurrences(text_lower, matched)

            if matched:
                detected_codes.add(code)
                evidence_spans = self._evidence_span_records(text, matched, matched_spans=matched_spans)

                # P3: แยก keyword ที่เป็น derived (มีความจำเพาะต่ำ) vs curated
                derived_kws = set(self._derived_keywords.get(code, []))

                # แยก spans ตามประเภท keyword และตรวจว่าทับซ้อนหรือไม่
                derived_spans = [s for s in matched_spans if s['keyword'] in derived_kws]
                curated_spans = [s for s in matched_spans if s['keyword'] not in derived_kws]

                # ฟังก์ชันตรวจว่า span ทับซ้อนกัน
                def spans_overlap(s1, s2):
                    return int(s1['start']) < int(s2['end']) and int(s2['start']) < int(s1['end'])

                # กรอง derived spans ที่ไม่ทับกับ curated ใดเลย (= หลักฐานเป็นอิสระ)
                independent_derived = [
                    d for d in derived_spans
                    if not any(spans_overlap(d, c) for c in curated_spans)
                ]

                # P3: derived keywords normally require a curated anchor.  An
                # opt-in exception is safe only when every derived keyword maps
                # to this one code in the taxonomy (e.g. "ซึมเศร้า" -> F32-F33);
                # shared terms such as "มะเร็ง" remain gated.
                if independent_derived and not curated_spans:
                    exclusive = (
                        self.allow_exclusive_derived_only
                        and all(
                            len(self.keyword_to_codes.get(span["keyword"], [])) == 1
                            for span in independent_derived
                        )
                    )
                    if not exclusive:
                        # ทุก derived span ไม่มี curated มาร่วม → skip detection นี้
                        continue

                # Phase 2: Context Validation
                is_valid, conf_mult, reason = self._check_context_validity(
                    code, text, matched, matched_spans=matched_spans
                )

                # P3: ถ้ามี derived keyword อิสระร่วมกับ curated ลด confidence เล็กน้อย
                if independent_derived and curated_spans:
                    conf_mult = min(conf_mult, 0.85)
                    ind_kws = [s['keyword'] for s in independent_derived[:2]]
                    reason = f"{reason} [มี derived kw อิสระร่วม: {ind_kws}]"

                # P2: Negation Filter — ลบ keywords ที่โดนปฏิเสธออก
                surviving_keywords = []
                for kw in matched:
                    positions = [s['start'] for s in matched_spans if s['keyword'] == kw]
                    all_negated = all(is_keyword_negated(kw, text, pos) for pos in positions) if positions else False
                    if not all_negated:
                        surviving_keywords.append(kw)
                    else:
                        logger.debug(f"P2: Removed negated keyword '{kw}' from {code}")

                # ถ้าทุก keyword ถูกปฏิเสธ → skip detection นี้
                if not surviving_keywords:
                    logger.debug(f"P2: Filtered entire problem {code} — all keywords negated")
                    continue

                # คำนวณ confidence จาก keywords ที่เหลือ
                final_confidence = self._calculate_confidence(
                    text_lower=text_lower,
                    matched_keywords=surviving_keywords,
                    all_keywords=lowered_kws,
                    confidence_multiplier=conf_mult,
                )
                
                # Determine detection level
                if is_valid and conf_mult >= 0.8:
                    detection_level = "L1"
                else:
                    detection_level = "L1-NeedsValidation"
                    needs_l2_codes.append(code)
                
                results.append(DetectedProblem(
                    code=code,
                    name=info.get("name", code),
                    category=info.get("category", "General"),
                    severity=info.get("severity", 1),
                    confidence=final_confidence,
                    detection_level=detection_level,
                    reasoning=reason,
                    matched_keywords=surviving_keywords,  # ใช้ keywords ที่เหลือหลัง negation filter
                    matched_spans=[dict(span) for span in matched_spans if span['keyword'] in surviving_keywords],
                    evidence_spans=evidence_spans,
                    context_valid=is_valid,
                    validation_notes=reason if not is_valid else ""
                ))
        
        # Phase 3: Find Conflicts
        # Only codes that survived context validation can create a conflict. A
        # code already ruled out by context is not a competing interpretation,
        # so letting it stay in the set would demote every surviving code it
        # happens to be listed against.
        surviving_codes = {r.code for r in results if r.context_valid}
        conflicts = self._find_conflicting_codes(surviving_codes)

        # Mark conflicting codes for L2 validation
        for code, conflict_list in conflicts.items():
            live_conflicts = [c for c in conflict_list if c in surviving_codes]
            if not live_conflicts:
                continue
            for result in results:
                if result.code != code and result.code not in live_conflicts:
                    continue
                # A code never conflicts with itself.
                peers = [c for c in live_conflicts if c != result.code]
                if not peers:
                    continue
                if result.detection_level == "L1":
                    result.detection_level = "L1-NeedsValidation"
                    result.validation_notes = f"Conflict with: {peers}"
                    if result.code not in needs_l2_codes:
                        needs_l2_codes.append(result.code)
        
        # Sort by severity and confidence
        results.sort(key=lambda x: (x.severity, x.confidence), reverse=True)

        # Phase 3.5: downgrade broad "other" codes when a more specific sibling is present
        results = self._downgrade_generic_codes(results)

        # Phase 3.6: collapse exact duplicate codes that describe the same issue
        results, dedup_filtered_out = self._dedupe_exact_issue_codes(results)

        # Phase 3.7 (P2): Filter negated keywords (old implementation)
        results = filter_negated_keywords(results, text)

        # Phase 3.8 (P5): Enhanced negation handler
        negated_problems = []
        if _negation_available and filter_negated_problems:
            results, negated_problems = filter_negated_problems(results, text, verbose=False)

        # Phase 3.9: Co-evidence filter (P7) - DISABLED
        # P7 was ineffective:
        # - Cannot distinguish TP from FP (both have similar evidence scores)
        # - F1 dropped from 0.450 to 0.431 (-0.019)
        # - Problem: FPs are mostly wrong_granularity/third_person, not weak_evidence
        weak_evidence_problems = []
        # try:
        #     from h2l.co_evidence_filter import filter_weak_evidence
        #     results, weak_evidence_problems = filter_weak_evidence(results, text, verbose=False)
        # except ImportError:
        #     pass

        # Phase 3.10 (P8): Hierarchy deduplication (evidence-based) - DISABLED
        # P8 cannot work because taxonomy doesn't have parent codes (10, 11, 12, 13, 01, 02)
        # Only Z59, Z63 exist, but they're rarely co-detected with children
        # Result: hierarchy_filtered_count always = 0, P8 does nothing
        hierarchy_filtered = []
        # try:
        #     from h2l.hierarchy_dedup import filter_hierarchy_duplicates
        #     results, hierarchy_filtered = filter_hierarchy_duplicates(results, text, overlap_threshold=0.5, verbose=False)
        # except ImportError:
        #     pass

        # Phase 4: Pre-filter strongly invalid context matches
        # Items with context_valid=False AND very low confidence are removed at L1
        # This ensures filtering happens even when L2 is not available
        pre_filtered = []
        l1_filtered_out = []
        for r in results:
            if not r.context_valid and r.confidence < 0.3:
                logger.info(f"  🚫 L1-Filtered: [{r.code}] {r.name} (conf={r.confidence:.0%}, reason={r.reasoning})")
                l1_filtered_out.append(r)
                continue
            pre_filtered.append(r)
        results = pre_filtered

        metadata = {
            'total_detected': len(results),
            'needs_l2_validation': needs_l2_codes,
            'conflicts': conflicts,
            'has_conflicts': len(conflicts) > 0,
            'deduped_count': len(dedup_filtered_out),
            'negated_count': len(negated_problems),
            'weak_evidence_count': len(weak_evidence_problems),
            'hierarchy_filtered_count': len(hierarchy_filtered),
            'l1_filtered_out': l1_filtered_out + dedup_filtered_out + negated_problems + weak_evidence_problems + hierarchy_filtered
        }

        return results, metadata
    
    def get_taxonomy(self) -> Dict:
        return self.taxonomy


# =============================================================================
# L2 DETECTOR - LLM-based Semantic Analysis
# =============================================================================

class L2SemanticDetector:
    """
    L2 Detector ที่ใช้ LLM วิเคราะห์ความหมายเชิง semantic
    
    ใช้สำหรับ:
    1. Validate L1 candidates ที่ needs_validation
    2. ค้นหาปัญหาซ่อนเร้น (implicit)
    3. แก้ conflict ระหว่าง codes
    """
    
    # Directive 4 of the validation policy, isolated so it can be swapped.
    #
    # This is the shipped wording. §3.2 measured that L2 issues 0-3 explicit
    # rejections per run against hundreds of candidates, and this directive is
    # the obvious suspect: it tells the model to answer is_valid=true whenever it
    # is unsure. That makes the validation layer's measured benefit come almost
    # entirely from silence plus the confidence demotion (§5.1) rather than from
    # L2 ever disagreeing.
    PERMISSIVE_VALIDATION_DIRECTIVE = """4. **Be Permissive, Not Restrictive**
   - เมื่อไม่แน่ใจ: ให้ is_valid=true และระบุ reasoning ว่า "ควรทบทวน"
   - เป้าหมาย: Catch real problems > Filter uncertain ones
   - **ตัวอย่าง WRONG**: "เด็กไม่ได้กล่าวถึงการใช้สุราของตนเอง" → is_valid=false ❌
   - **ตัวอย่าง CORRECT**: "บิดาติดสุรา" → is_valid=true ✓ (ปัญหาครอบครัวที่กระทบเด็ก)"""

    # The diagnostic alternative: decide on evidence instead of defaulting to
    # true. Rules 1-3 are deliberately left untouched — family problems still
    # count, "history" still is not "resolved", explicit negation still rejects —
    # so this changes only the tie-break when the model is unsure. Anything wider
    # would confound the experiment with a different validation policy.
    BALANCED_VALIDATION_DIRECTIVE = """4. **ตัดสินตามหลักฐานในเคส**
   - ถ้าไม่มีข้อความใดในเคสรองรับรหัสนั้น: ให้ is_valid=false และระบุว่าขาดหลักฐานอะไร
   - ถ้ามีข้อความรองรับ: ให้ is_valid=true
   - เมื่อไม่แน่ใจ อย่าเอียงไปทาง true โดยอัตโนมัติ — ตัดสินจากหลักฐานที่เห็น
     แล้วบอกความไม่แน่ใจไว้ในช่อง reason
   - **ตัวอย่าง**: "บิดาติดสุรา" → is_valid=true ✓ (ปัญหาครอบครัวที่กระทบเด็ก)
   - **ตัวอย่าง**: รหัสที่ไม่มีข้อความใดในเคสรองรับเลย → is_valid=false"""

    # Thai-first prompt: small local models follow short, explicit Thai rules
    # more reliably than an English policy followed by a Thai output request.
    #
    # Held as a template because the JSON schema below contains literal braces,
    # so str.format is unusable; the directive is substituted by name.
    _SYSTEM_PROMPT_TEMPLATE = """คุณเป็นนักสังคมสงเคราะห์ผู้เชี่ยวชาญการคัดกรองปัญหาสังคมจากข้อความภาษาไทย
ตอบเป็น JSON object เท่านั้น ห้ามตอบเป็น markdown และใช้ภาษาไทยในช่องข้อความทั้งหมด

งานของคุณ:
1. ตรวจสอบรหัสที่ L1 เสนอ โดยวิเคราะห์ว่าใครทำอะไรกับใคร
2. ค้นหาปัญหาแฝง (implicit) ที่ L1 ไม่พบ และเสนอได้เฉพาะรหัสใน taxonomy ที่ให้มา
3. วิเคราะห์ผู้กระทำ ผู้ถูกกระทำ ความสัมพันธ์ และกลุ่มอายุ

หลักการสำคัญ:

1. **ปัญหาครอบครัว = ปัญหาของผู้รับบริการ**
   - ปัญหาของบิดา มารดา คู่สมรส ญาติ ถือเป็นปัจจัยเสี่ยง/ผลกระทบต่อผู้รับบริการ
   - **ห้ามตัดทิ้งเพียงเพราะ "ไม่ใช่ปัญหาของผู้รับบริการโดยตรง"**

2. **"ประวัติ" ≠ "หายแล้ว"**
   - คำว่า "ประวัติ", "เคย", "มี" = ปัญหายังมีหรือเคยมี
   - ให้ is_valid=false เฉพาะเมื่อระบุชัด: "หายแล้ว", "เลิกแล้ว", "ไม่มีแล้ว"

3. **Negation ที่ชัดเจน**
   - ถ้าปฏิเสธชัดเจน: "ไม่เคย", "ไม่ได้", "ปฏิเสธ" → is_valid=false

__VALIDATION_DIRECTIVE__

5. **Implicit Problems: อนุมานจากบริบท**
   - implicit คือปัญหาที่ต้องอนุมานจากบริบท ไม่จำเป็นต้องมี keyword ตรงตัว
   - ให้ evidence = ข้อความที่ใช้อนุมาน (exact substring จากเคส)
   - ถ้าบริบทบ่งชี้ปัญหาแต่ไม่มีคำที่ตรงตัว → เสนอ implicit ด้วย confidence 0.6-0.8

รูปแบบผลลัพธ์ (JSON เท่านั้น):
{
  "validated_codes": [
    {"code": "code_id", "is_valid": true/false, "reason": "เหตุผลเป็นภาษาไทย"}
  ],
  "implicit_problems": [
    {
      "code": "code_id",
      "name": "ชื่อปัญหาเป็นภาษาไทย",
      "category": "หมวดหมู่",
      "severity": 1-5,
      "confidence": 0.0-1.0,
      "reasoning": "เหตุผลสั้นๆ เป็นภาษาไทย",
      "evidence": "ข้อความจากเคส"
    }
  ],
  "context_analysis": {
    "primary_actor": "ผู้กระทำ",
    "target": "ผู้ถูกกระทำ",
    "relationship": "ความสัมพันธ์",
    "demographic_group": "child|teen|adult|elderly|general",
    "has_crisis": true/false
  }
}

สำคัญ: วิเคราะห์เฉพาะข้อความที่ผู้ใช้ส่งมา ห้ามคัดลอก output จากตัวอย่างอื่น"""

    @property
    def SYSTEM_PROMPT(self) -> str:
        """The validation policy, with directive 4 chosen by configuration.

        Permissive is the shipped wording and stays the default: every result in
        `output/runs/RESULTS.md` was measured with it. Setting
        `L2_VALIDATION_DIRECTIVE=balanced` swaps in the evidence-based variant,
        which exists to test whether the near-zero rejection rate in §3.2 (0-3
        explicit rejections per run) is caused by this instruction or is a
        property of the models.

        A property rather than a class constant so the switch is read per call —
        `getattr` because instances built via `__new__` (test doubles) have no
        config, and prompt construction sits inside the broad handler around the
        L2 request, where an AttributeError would surface as a fail-open.
        """
        config = getattr(self, "config", None)
        choice = getattr(config, "L2_VALIDATION_DIRECTIVE", None) or "permissive"
        directive = (
            self.BALANCED_VALIDATION_DIRECTIVE
            if str(choice).lower() == "balanced"
            else self.PERMISSIVE_VALIDATION_DIRECTIVE
        )
        return self._SYSTEM_PROMPT_TEMPLATE.replace(
            "__VALIDATION_DIRECTIVE__", directive
        )

    # L2 can only propose a code it was shown, so the allowlist decides which
    # problems are reachable at all:
    #   off       - no implicit detection; L2 only validates L1 candidates
    #   covered   - only categories L1 already raised (sibling disambiguation)
    #   discovery - also categories L1 never raised (finds what L1 cannot)
    IMPLICIT_MODES = ("off", "covered", "discovery")

    # Prompt budgets for each half of the allowlist. Covered codes carry their
    # keywords so L2 can tell siblings apart; uncovered codes are name-only,
    # which buys more breadth per token. Measured on the test split (n=101),
    # the uncovered budget trades reachability of missed gold codes against
    # prompt length: 60 -> 56% at ~1.4k tokens, 120 -> 82% at ~2.2k,
    # 202 (whole taxonomy) -> 93% at ~3.0k. 120 sits at the knee and leaves
    # headroom in an 8k context for the case text and the model's output.
    IMPLICIT_COVERED_BUDGET = 30
    IMPLICIT_UNCOVERED_BUDGET = 120

    # Class-level defaults so an instance built without __init__ (test doubles,
    # deserialisation) still has a defined policy rather than raising.
    implicit_mode = "discovery"
    require_grounded_evidence = True
    implicit_uncovered_budget = IMPLICIT_UNCOVERED_BUDGET

    def __init__(self, config=None, implicit_mode: Optional[str] = None):
        self.config = config
        self.client = None
        self.model = "claude-3-5-sonnet-20241022"  # Use Claude by default for better Thai understanding
        self.is_ready = False
        self.use_claude = True  # Default to Claude API

        mode = (
            implicit_mode
            or getattr(config, "L2_IMPLICIT_MODE", None)
            or "discovery"
        )
        if mode not in self.IMPLICIT_MODES:
            raise ValueError(
                f"implicit_mode must be one of {self.IMPLICIT_MODES}, got {mode!r}"
            )
        self.implicit_mode = mode
        self.require_grounded_evidence = bool(
            getattr(config, "L2_IMPLICIT_REQUIRE_GROUNDED_EVIDENCE", True)
        )
        self.implicit_uncovered_budget = int(
            getattr(config, "L2_IMPLICIT_UNCOVERED_BUDGET", None)
            or self.IMPLICIT_UNCOVERED_BUDGET
        )

        self._setup_llm()

    def _setup_llm(self):
        """Setup LLM client (Claude API or local Ollama)"""
        try:
            # Priority order:
            # 1. Standard Anthropic API (sk-ant- key)
            # 2. OpenRouter (OPENROUTER_API_KEY)
            # 3. MaxPlus AI (ccsk- key in ANTHROPIC_API_KEY)
            # 4. Local Ollama

            anthropic_key = os.environ.get('ANTHROPIC_API_KEY', '')
            openrouter_key = os.environ.get('OPENROUTER_API_KEY', '')

            # 1. Try standard Anthropic API (sk-ant- keys only)
            if anthropic_key and anthropic_key.startswith('sk-ant-'):
                try:
                    import anthropic
                    self.client = anthropic.Anthropic(api_key=anthropic_key)
                    self.model = "claude-3-5-sonnet-20241022"
                    self.use_claude = True
                    self.use_native_anthropic = True
                    self.is_ready = True
                    logger.info(f"✅ [L2-Semantic] Ready with Anthropic SDK: {self.model}")
                    return
                except ImportError:
                    logger.info("ℹ️ anthropic SDK not available, falling back to OpenAI SDK")

            # 1b. MaxPlus AI (ccsk- keys) - skip for now, models unavailable
            elif anthropic_key and anthropic_key.startswith('ccsk-'):
                logger.warning("⚠️ ccsk- key detected but MaxPlus AI models unavailable, falling back to local")
                pass  # Fall through to local LLM

            # 2. Setup OpenAI SDK for other endpoints
            from openai import OpenAI

            base_url = None
            api_key = None
            self.use_native_anthropic = False

            # Try OpenRouter first
            if openrouter_key:
                base_url = "https://openrouter.ai/api/v1"
                api_key = openrouter_key
                self.model = "anthropic/claude-3.5-sonnet"
                self.use_claude = True
                logger.info("ℹ️ Using OpenRouter")
            # Default to local Ollama
            else:
                base_url = "http://localhost:11434/v1"
                api_key = "ollama"
                self.model = "h2l/typhoon2-8b-instruct:latest"
                self.use_claude = False
                logger.info("ℹ️ Using local Ollama")

            # Override from config if provided
            if self.config:
                use_claude_config = getattr(self.config, 'USE_CLAUDE_L2', None)
                if use_claude_config is not None:
                    self.use_claude = use_claude_config

                if not self.use_claude:
                    base_url = getattr(self.config, 'LOCAL_LLM_BASE_URL', "http://localhost:11434/v1")
                    api_key = "ollama"
                    self.model = getattr(self.config, 'LOCAL_LLM_MODEL', "h2l/typhoon2-8b-instruct:latest")

            # Setup client. A request timeout is mandatory: a stalled local
            # inference server otherwise blocks the worker thread indefinitely,
            # and signal-based alarms cannot interrupt a blocking socket read.
            timeout = getattr(self.config, "LLM_TIMEOUT", 120.0) if self.config else 120.0
            max_retries = getattr(self.config, "LLM_MAX_RETRIES", 2) if self.config else 2
            client_options = {
                "base_url": base_url,
                "api_key": api_key,
                "timeout": float(timeout),
                "max_retries": int(max_retries),
            }
            if "openrouter.ai" in base_url:
                client_options["default_headers"] = {
                    "HTTP-Referer": "https://github.com/thesis-h2l",
                    "X-Title": "H2L Problem Detection",
                }
            self.client = OpenAI(**client_options)
            self.base_url = base_url

            self.is_ready = True
            logger.info(f"✅ [L2-Semantic] Ready with model: {self.model}")

        except ImportError:
            logger.warning("⚠️ OpenAI library not available")
            self.is_ready = False
        except Exception as e:
            logger.error(f"❌ Failed to setup L2: {e}")
            self.is_ready = False
    
    # Class-level default so an instance built without _setup_llm (test doubles)
    # still answers this without raising.
    #
    # Note there is deliberately no per-request context-window option here: the
    # OpenAI-compatible /v1 endpoint discards `options.num_ctx` silently, so the
    # window is a property of the model tag and is checked before a run starts
    # (see run_detection.check_context_window).
    base_url = ""

    def validate_and_detect(
        self,
        text: str,
        l1_candidates: List[DetectedProblem],
        needs_validation: List[str],
        conflicts: Dict[str, List[str]],
        taxonomy: Dict = None,
        model: Optional[str] = None,
    ) -> Tuple[List[DetectedProblem], List[DetectedProblem], Dict]:
        """
        Validate L1 candidates และค้นหา implicit problems
        
        Returns:
            (validated_problems, implicit_problems, context_analysis)
        """
        if not self.is_ready:
            logger.warning("⚠️ L2 not ready, returning L1 as-is")
            return l1_candidates, [], {}
        
        # Build prompt with L1 context and the allowlisted codebook. The local
        # model cannot reliably infer an ICD-like id from a Thai description
        # unless the id/name/keyword mapping is present in its context.
        l1_info = self._format_l1_context(
            l1_candidates,
            needs_validation,
            conflicts,
            taxonomy=taxonomy,
            full_text=text,
        )
        
        try:
            selected_model = model or self.model
            max_tokens = getattr(self.config, "LLM_MAX_TOKENS", 2048) if self.config else 2048
            truncated = False

            # Use native Anthropic SDK if available
            if hasattr(self, 'use_native_anthropic') and self.use_native_anthropic:
                response = self.client.messages.create(
                    model=selected_model,
                    max_tokens=max_tokens,
                    system=self.SYSTEM_PROMPT,
                    messages=[
                        {"role": "user", "content": f"Case: \"{text}\"\n\n{l1_info}"}
                    ]
                )
                response_content = response.content[0].text
                truncated = getattr(response, "stop_reason", None) == "max_tokens"
            else:
                # Use OpenAI SDK (for OpenRouter or local Ollama)
                messages = [
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": f"Case: \"{text}\"\n\n{l1_info}"},
                ]
                request_options = {
                    "model": selected_model,
                    "messages": messages,
                    "temperature": 0.3,
                    "seed": 42,
                    "max_tokens": max_tokens,
                    "response_format": {"type": "json_object"},
                }
                response = self.client.chat.completions.create(**request_options)
                response_content = response.choices[0].message.content
                truncated = self._hit_token_limit(response)

            # Debug: log raw response if parsing fails
            data = self._parse_json(response_content)
            if data is None:
                logger.debug(f"L2 raw response (failed to parse): {response_content[:500]}")

            shape_errors = self._payload_shape_errors(data)
            if shape_errors:
                # A truncated response is not a schema mistake, and telling the
                # model to "return valid JSON" cannot fix one: the JSON it wrote
                # was on track to be valid until the budget ran out mid-object.
                # Retrying at the same budget therefore fails identically. Both
                # fail-opens observed in the L1-derived run were this — 2048/2048
                # tokens, finish_reason='length' — and each burned ~90 s on a
                # retry that could not succeed, then reported the cause as
                # "malformed schema".
                #
                # So raise the ceiling for the retry instead of repeating it.
                # One case needed 2173 tokens and parses cleanly at 4096.
                retry_max_tokens = max_tokens * 2 if truncated else max_tokens
                if truncated:
                    logger.warning(
                        "L2 response hit the %d-token limit (not a schema error); "
                        "retrying with %d",
                        max_tokens,
                        retry_max_tokens,
                    )
                else:
                    logger.warning(
                        "Malformed L2 response schema (%s); retrying once with corrective instructions",
                        ", ".join(shape_errors),
                    )
                logger.debug(f"L2 raw response: {response_content[:500]}")

                if truncated:
                    # Asking a truncated response to "fix its schema" misdiagnoses
                    # it to the model as well as to the log. Ask for brevity —
                    # that is the constraint that was actually violated.
                    corrective_msg = (
                        "The previous response was cut off before it finished. "
                        "Return one complete JSON object and keep it short: give at "
                        "most one brief sentence per 'reason' and per 'evidence' "
                        "field, and do not repeat entries."
                    )
                else:
                    corrective_msg = (
                        "The previous response was malformed. Return one complete JSON object only. "
                        "validated_codes and implicit_problems must be arrays of objects; "
                        "context_analysis must be an object. Do not use prose fragments or omit fields."
                    )

                # Retry with corrective instructions
                if hasattr(self, 'use_native_anthropic') and self.use_native_anthropic:
                    response = self.client.messages.create(
                        model=selected_model,
                        max_tokens=retry_max_tokens,
                        system=self.SYSTEM_PROMPT,
                        messages=[
                            {"role": "user", "content": f"Case: \"{text}\"\n\n{l1_info}"},
                            {"role": "assistant", "content": response_content or ""},
                            {"role": "user", "content": corrective_msg}
                        ]
                    )
                    response_content = response.content[0].text
                    truncated = getattr(response, "stop_reason", None) == "max_tokens"
                else:
                    corrective_messages = messages + [
                        {"role": "assistant", "content": response_content or ""},
                        {"role": "user", "content": corrective_msg},
                    ]
                    retry_options = {
                        "model": selected_model,
                        "messages": corrective_messages,
                        "temperature": 0,
                        "seed": 43,
                        "max_tokens": retry_max_tokens,
                        "response_format": {"type": "json_object"},
                    }
                    response = self.client.chat.completions.create(**retry_options)
                    response_content = response.choices[0].message.content
                    truncated = self._hit_token_limit(response)

                data = self._parse_json(response_content)
                shape_errors = self._payload_shape_errors(data)

            if shape_errors:
                # Name the real cause. Reporting truncation as "malformed schema"
                # sent an earlier investigation after the prompt when the fix was
                # a token budget, so the distinction is carried through to the
                # per-case `l2_degraded` field and the run manifest.
                reason = (
                    f"response truncated at {retry_max_tokens} tokens"
                    if truncated
                    else f"malformed schema: {', '.join(shape_errors)}"
                )
                logger.error("L2 returned no usable verdict after retry: %s", reason)
                return (
                    self._unadjudicated_fallback(
                        l1_candidates,
                        needs_validation,
                        text,
                        reason,
                    ),
                    [],
                    {},
                )
            
            validation_data = self._dict_items(
                data.get("validated_codes", []), "validated_codes"
            )
            implicit_data = self._dict_items(
                data.get("implicit_problems", []), "implicit_problems"
            )

            # Process validation results
            validated = self._process_validation(
                l1_candidates,
                validation_data,
                validation_targets=set(needs_validation or []),
                full_text=text,
            )

            # Process implicit problems
            implicit = self._process_implicit(
                implicit_data,
                l1_candidates,
                full_text=text,
                taxonomy=taxonomy,
            )
            
            # Get context analysis
            context = data.get("context_analysis", {})
            if not isinstance(context, dict):
                logger.warning(
                    "Ignoring malformed L2 context_analysis of type %s",
                    type(context).__name__,
                )
                context = {}
            
            return validated, implicit, context
            
        except Exception as e:
            logger.error(f"❌ L2 error: {e}")
            return (
                self._unadjudicated_fallback(
                    l1_candidates,
                    needs_validation,
                    text,
                    f"{type(e).__name__}: {e}",
                ),
                [],
                {},
            )

    def _unadjudicated_fallback(
        self,
        l1_candidates: List[DetectedProblem],
        needs_validation: Optional[Sequence[str]],
        full_text: str,
        reason: str,
    ) -> List[DetectedProblem]:
        """Apply the no-verdict rule when L2 answered nothing at all.

        Returning `l1_candidates` unchanged here hands every queued candidate a
        free pass at full confidence — the same leak `_process_validation`
        closes for a single omitted code, reached through a different door. A
        timed-out or unparseable response is *less* informative than a partial
        one, so it cannot be worth more.

        Measured on two cases of an aborted L1-derived run: 6 candidates took
        this path at full confidence and all 6 were false positives.

        Routed through `_process_validation` with an empty verdict list so the
        demotion rule lives in exactly one place.
        """
        logger.warning(
            "L2 returned no usable verdict (%s); demoting %d queued candidate(s)",
            reason,
            len(set(needs_validation or [])),
        )
        self.record_degradation(reason)
        return self._process_validation(
            l1_candidates,
            [],
            validation_targets=set(needs_validation or []),
            full_text=full_text,
        )

    # Both fail-open paths recover instead of raising, which is right for the
    # caller but left the run's reliability counters lying: a manifest reported
    # `cases_failed: 0` for a run whose log carried a malformed-schema error and
    # two timeouts. Metrics were unaffected, but "0 failures out of 101 calls"
    # is a claim about reliability, and it was not true.
    #
    # So a degradation is recorded here for whoever drives the call.
    #
    # The store is thread-local because one detector instance is shared across a
    # run's worker threads, and per-*instance* rather than per-class: a single
    # class-level `threading.local()` is shared by every detector ever built, so
    # a fresh instance would inherit a previous one's status. Built lazily under
    # a lock because instances are also created via `__new__` (test doubles,
    # deserialisation) and so cannot rely on `__init__` having run.
    _degradation_init_lock = threading.Lock()

    def _degradation_store(self) -> threading.local:
        store = self.__dict__.get("_degradation")
        if store is None:
            with L2SemanticDetector._degradation_init_lock:
                store = self.__dict__.get("_degradation")
                if store is None:
                    store = threading.local()
                    self.__dict__["_degradation"] = store
        return store

    def record_degradation(self, reason: str) -> None:
        """Note that this call fell back rather than getting a real L2 verdict."""
        store = self._degradation_store()
        reasons = getattr(store, "reasons", None)
        if reasons is None:
            reasons = []
            store.reasons = reasons
        reasons.append(reason)

    def reset_degradation(self) -> None:
        """Clear the record before a call, so each case reports only its own."""
        self._degradation_store().reasons = []

    def degradation_reasons(self) -> List[str]:
        """Why L2 failed open during the calls since the last reset, if it did."""
        return list(getattr(self._degradation_store(), "reasons", []) or [])

    @staticmethod
    def _hit_token_limit(response) -> bool:
        """Whether generation stopped because it ran out of budget.

        Read defensively. Not every client or test double supplies
        `finish_reason`, and an `AttributeError` here would be caught by the
        broad handler around the call and reported as an L2 failure — turning a
        missing optional field into a fail-open, which is the exact class of bug
        this module already had two of. A missing field means "cannot tell", and
        "cannot tell" must degrade to the ordinary schema path, not to an error.
        """
        try:
            choice = response.choices[0]
        except (AttributeError, IndexError, TypeError):
            return getattr(response, "stop_reason", None) == "max_tokens"
        return getattr(choice, "finish_reason", None) == "length"

    @staticmethod
    def _payload_shape_errors(value) -> List[str]:
        """Return schema errors that require a corrective LLM retry.

        Only the two fields that carry verdicts are fatal. `context_analysis` is
        deliberately not checked: nothing downstream reads it — it is absent from
        the prediction records, and no scoring, reporting or significance code
        touches it — and `validate_and_detect` already tolerates a non-dict there
        by substituting `{}`.

        Treating it as fatal discarded whole responses over a decorative field.
        Measured on `FAMILY_001`: a retry returned complete, parseable JSON with
        nine problems and `finish_reason='stop'`, and every one was thrown away
        because `context_analysis` came back null. The candidates then took the
        no-verdict demotion as though L2 had never answered.
        """
        if not isinstance(value, dict) or not value:
            return [f"root={type(value).__name__}"]

        errors = []
        for field_name in ("validated_codes", "implicit_problems"):
            field_value = value.get(field_name)
            if not isinstance(field_value, list):
                errors.append(f"{field_name}={type(field_value).__name__}")
            elif any(not isinstance(item, dict) for item in field_value):
                errors.append(f"{field_name}=contains_non_object")
        return errors

    @staticmethod
    def _dict_items(value, field_name: str) -> List[Dict]:
        """Keep valid object entries from occasionally malformed LLM arrays."""
        if isinstance(value, dict):
            value = [value]
        if not isinstance(value, list):
            logger.warning(
                "Ignoring malformed L2 %s of type %s",
                field_name,
                type(value).__name__,
            )
            return []
        valid = [item for item in value if isinstance(item, dict)]
        dropped = len(value) - len(valid)
        if dropped:
            logger.warning(
                "Ignored %d non-object entr%s in L2 %s",
                dropped,
                "y" if dropped == 1 else "ies",
                field_name,
            )
        return valid
    
    def _format_l1_context(
        self,
        candidates: List[DetectedProblem],
        needs_validation: List[str],
        conflicts: Dict[str, List[str]],
        taxonomy: Optional[Dict] = None,
        full_text: str = "",
    ) -> str:
        """Format L1 results for LLM"""
        lines = ["📊 L1 Detection Results:"]
        
        for p in candidates:
            status = "⚠️ NEEDS_VALIDATION" if p.code in needs_validation else "✅"
            lines.append(f"  {status} [{p.code}] {p.name} (conf: {p.confidence:.0%})")
            if p.validation_notes:
                lines.append(f"      Note: {p.validation_notes}")
        
        if conflicts:
            lines.append("\n⚡ Conflicts detected:")
            for code, conflict_with in conflicts.items():
                lines.append(f"  - {code} conflicts with {conflict_with}")

        if taxonomy and self.implicit_mode != "off":
            covered_categories = {p.category for p in candidates}
            covered: List[Tuple[str, Dict]] = []
            uncovered: Dict[str, List[Tuple[str, Dict]]] = {}

            for code, info in taxonomy.items():
                if not isinstance(info, dict):
                    continue
                cat = info.get("category", "")
                if cat in covered_categories:
                    covered.append((code, info))
                elif self.implicit_mode == "discovery":
                    uncovered.setdefault(cat, []).append((code, info))

            lines.append("\n📚 Taxonomy allowlist (ใช้เลือก implicit เท่านั้น):")

            if covered:
                lines.append("\n— หมวดที่ L1 พบแล้ว (ใช้เลือกรหัสที่ตรงกว่า) —")
                for code, info in covered[: self.IMPLICIT_COVERED_BUDGET]:
                    name = str(info.get("name", "")).strip()
                    keywords = [str(k).strip() for k in info.get("keywords", []) if k]
                    keyword_text = ", ".join(keywords[:5])
                    suffix = f" | คำหลัก: {keyword_text}" if keyword_text else ""
                    lines.append(f"  {code}: {name}{suffix}")

            if uncovered:
                lines.append("\n— หมวดที่ L1 ยังไม่พบ (ต้องอนุมานจากบริบท) —")
                drawn = self._round_robin_codes(
                    uncovered, self.implicit_uncovered_budget
                )
                drawn = self._maybe_shuffle_allowlist(drawn, full_text)
                for code, info in drawn:
                    name = str(info.get("name", "")).strip()
                    lines.append(f"  {code}: {name}")

        return "\n".join(lines)

    def _maybe_shuffle_allowlist(
        self, drawn: List[Tuple[str, Dict]], full_text: str = ""
    ) -> List[Tuple[str, Dict]]:
        """Optionally reorder the allowlist, keeping its membership identical.

        A diagnostic for one specific claim. Implicit proposals land at median
        rank 1 of the ~120 codes offered, with 79% inside the top ten against
        8.3% expected under uniform choice (binomial p = 8e-158). That is
        consistent with the model reading down the list rather than reading the
        case — but it is also consistent with the round-robin draw happening to
        put the most plausible codes first, since it takes the head of every
        category.

        Shuffling separates the two. The *set* of codes offered is untouched, so
        only position changes: if position is what drives selection the chosen
        codes must move, and if content drives it they should not.

        Seeded per case (`L2_ALLOWLIST_SHUFFLE_SEED` mixed with the case text) so
        a run is reproducible and every case gets a different permutation. Off
        unless the seed is set; a run with it set is a diagnostic, not a result.
        """
        # `getattr(self, "config", ...)` rather than `self.config`: instances
        # built through `__new__` (test doubles, deserialisation) have no config
        # attribute at all, and a diagnostic switch must never be the thing that
        # raises inside prompt construction.
        config = getattr(self, "config", None)
        seed = getattr(config, "L2_ALLOWLIST_SHUFFLE_SEED", None) if config else None
        if seed is None or not drawn:
            return drawn

        import hashlib
        import random

        digest = hashlib.sha256(
            f"{seed}|{full_text}".encode("utf-8")
        ).hexdigest()
        shuffled = list(drawn)
        random.Random(int(digest[:16], 16)).shuffle(shuffled)
        return shuffled

    @staticmethod
    def _round_robin_codes(
        grouped: Dict[str, List[Tuple[str, Dict]]], budget: int
    ) -> List[Tuple[str, Dict]]:
        """Draw up to `budget` codes, cycling categories so none is starved.

        Truncating the taxonomy in dict order spends the whole budget on
        whichever categories enumerate first, which is what previously left
        most of the taxonomy unreachable by L2.
        """
        queues = [list(codes) for _, codes in sorted(grouped.items())]
        selected: List[Tuple[str, Dict]] = []
        while queues and len(selected) < budget:
            for queue in queues:
                selected.append(queue.pop(0))
                if len(selected) >= budget:
                    break
            queues = [q for q in queues if q]
        return selected
    
    # High-severity codes that must never be completely dropped
    CRISIS_SEVERITY_THRESHOLD = 4

    # Applied to a candidate that was queued for L2 adjudication but is absent
    # from the response. Silence is not endorsement: L1 had already flagged the
    # candidate as needing a second opinion, and that opinion never arrived.
    # Demoting rather than dropping routes the decision through the existing
    # final confidence filter, which keeps the few strongly-evidenced ones.
    UNADJUDICATED_CONFIDENCE_FACTOR = 0.5

    def _process_validation(
        self, 
        l1_candidates: List[DetectedProblem],
        validation_results: List[Dict],
        validation_targets: Optional[Set[str]] = None,
        full_text: str = "",
    ) -> List[DetectedProblem]:
        """Apply L2 as adjudication while preserving grounded L1 evidence.

        A small local model can incorrectly veto a valid family-risk candidate.
        L2 may lower confidence and request review, but only deterministic L1
        negation/resolution evidence is allowed to remove a grounded candidate.
        """
        validated = []
        validation_map = {v.get("code"): v for v in validation_results}
        target_codes = set(validation_targets or [])
        
        for p in l1_candidates:
            # Preserve L1-positive candidates that were not explicitly queued for
            # L2 adjudication. This prevents broad LLM invalidation from removing
            # clear lexical/context matches such as 1001/1201 in long narratives.
            if p.code not in target_codes:
                if p.context_valid:
                    validated.append(p)
                continue

            if p.code in validation_map:
                v = validation_map[p.code]
                if v.get("is_valid", True):
                    # If L1 context was invalid, don't blindly trust L2 validation
                    if not p.context_valid:
                        # L2 disagrees with L1 context analysis — keep but with reduced confidence
                        p.detection_level = "L1-Validated"
                        p.confidence = min(0.4, p.confidence)
                        p.reasoning = v.get("reason", p.reasoning)
                        p.validation_notes = f"L2 validated but L1 context invalid: {p.validation_notes}"
                        validated.append(p)
                        logger.info(f"  ⚠️ L2 validated but L1 context invalid: [{p.code}] - kept with low conf")
                    else:
                        p.detection_level = "L1-Validated"
                        p.confidence = min(0.95, p.confidence * 1.2)
                        p.reasoning = v.get("reason", p.reasoning)
                        validated.append(p)
                else:
                    # L2 is advisory for any L1 candidate that survived the
                    # deterministic context gate and can reach the final output
                    # threshold. This protects severity-3/4 family-risk codes
                    # such as 1601 even when L2 says is_valid=false.
                    hard_exclusion = self._has_hard_exclusion(p, full_text)
                    if p.context_valid and p.confidence >= 0.25 and not hard_exclusion:
                        p.detection_level = "L1-L2Disagreed"
                        p.confidence = min(p.confidence, 0.55)
                        p.reasoning = p.reasoning
                        p.validation_notes = (
                            f"L2 ไม่ยืนยัน แต่ L1 มีหลักฐานและบริบทถูกต้อง จึงคงไว้เพื่อทบทวน: "
                            f"{v.get('reason', 'ไม่ระบุเหตุผล')}"
                        )
                        validated.append(p)
                        logger.info(f"  ⚠️ Kept for review: [{p.code}] {p.name} - {v.get('reason')}")
                    else:
                        logger.info(
                            f"  ❌ Filtered deterministic exclusion: [{p.code}] "
                            f"(sev={p.severity}, ctx={p.context_valid}, hard={hard_exclusion}) - {v.get('reason')}"
                        )
            else:
                # Queued for adjudication, but absent from the L2 response.
                #
                # This path used to keep the candidate at full confidence and at
                # its original "L1-NeedsValidation" level, which reads as "L2 was
                # never consulted" — indistinguishable from the branch above for
                # non-targeted candidates. It was the widest precision leak in
                # the tier: pooled over the four L2 runs on the test split, 81
                # candidates arrived here and 6 were gold (precision 0.074,
                # against 0.457 for the L1 baseline), counted with the
                # notation-aware matcher this project scores with. An earlier
                # version of this comment said 4/0.049, which came from exact
                # string matching and so missed T74 against gold T74.1 and L89
                # against L89.3.
                #
                # Silence is not endorsement. L1 had already judged the candidate
                # too weak to stand alone; the requested second opinion never
                # came, so the doubt stands. Demote instead of dropping so the
                # decision goes through the same final confidence filter as every
                # other candidate, and mark the level so the ablation can tell
                # this pathway apart from a genuine L2 verdict.
                if not p.context_valid:
                    continue
                p.detection_level = "L1-L2Unadjudicated"
                p.confidence = p.confidence * self.UNADJUDICATED_CONFIDENCE_FACTOR
                p.validation_notes = (
                    "L2 ไม่ได้ให้คำตัดสินสำหรับรหัสนี้ทั้งที่ถูกส่งไปตรวจ "
                    f"จึงลดความเชื่อมั่นลง: {p.validation_notes or p.reasoning}"
                )
                validated.append(p)
                logger.info(
                    f"  ⚠️ No L2 verdict, confidence reduced: [{p.code}] {p.name}"
                )

        return validated

    @staticmethod
    def _has_hard_exclusion(problem: DetectedProblem, full_text: str = "") -> bool:
        """Return true only for explicit negation or resolved temporal context."""
        if not full_text:
            return not problem.context_valid

        text_lower = full_text.lower()

        # Check matched_spans first (has position info)
        for span in problem.matched_spans or []:
            keyword = str(span.get("keyword", "") or "").lower()
            start = int(span.get("start", -1))
            if start < 0 or not keyword:
                continue
            if is_keyword_negated(keyword, full_text, start):
                return True
            if is_temporal_resolved_context(keyword, text_lower, start):
                return True

        # Fallback: check matched_keywords (no position, so search for first occurrence)
        for keyword in problem.matched_keywords or []:
            keyword_lower = keyword.lower()
            start = full_text.lower().find(keyword_lower)
            if start >= 0:
                if is_keyword_negated(keyword, full_text, start):
                    return True
                if is_temporal_resolved_context(keyword, text_lower, start):
                    return True

        return not problem.context_valid

    # Shortest character run treated as topical overlap. Thai is unsegmented,
    # so relevance is measured with character n-grams rather than word tokens.
    # Measured over the gold codes L1 misses (n=101 cases): n=4 admits 73% of
    # them while admitting only 31% of randomly drawn wrong codes; n=5 trades
    # 13 points of reach for 14 points of noise, and n=3 barely discriminates.
    SOFT_ANCHOR_NGRAM = 4

    def _implicit_soft_anchor_terms(self, code: str, taxonomy: Optional[Dict]) -> List[str]:
        info = (taxonomy or {}).get(code, {})
        terms = [info.get("name", "")] + list(info.get("keywords", []))
        return [str(t) for t in terms if t]

    def _implicit_has_soft_anchor(
        self, code: str, full_text: str, taxonomy: Optional[Dict]
    ) -> bool:
        """Does the case share any character n-gram with the code's vocabulary?

        Requiring a whole taxonomy keyword rejects 94% of the problems L1
        misses, because those problems are described without ever naming them.
        Requiring nothing lets a verbatim quote about one topic justify a code
        about another. This sits between the two: the quote must at least be
        about the same subject as the code.
        """
        n = self.SOFT_ANCHOR_NGRAM
        haystack = "".join(str(full_text or "").split()).lower()
        if not haystack:
            return False
        for term in self._implicit_soft_anchor_terms(code, taxonomy):
            needle = "".join(term.split()).lower()
            for i in range(len(needle) - n + 1):
                if needle[i : i + n] in haystack:
                    return True
        return False

    def _implicit_has_taxonomy_anchor(
        self,
        code: str,
        evidence_text: str,
        full_text: str,
        taxonomy: Optional[Dict],
    ) -> bool:
        if not taxonomy or code not in taxonomy:
            return False

        info = taxonomy.get(code, {})
        keywords = [str(keyword).lower() for keyword in info.get("keywords", []) if keyword]
        if not keywords:
            return False

        evidence_lower = (evidence_text or "").lower()
        full_text_lower = (full_text or "").lower()

        return any(keyword in evidence_lower or keyword in full_text_lower for keyword in keywords)

    def _process_implicit(
        self, 
        implicit_data: List[Dict],
        l1_candidates: List[DetectedProblem],
        full_text: str = "",
        taxonomy: Dict = None
    ) -> List[DetectedProblem]:
        """Process implicit problems from LLM — only accept codes that exist in taxonomy"""
        if self.implicit_mode == "off":
            return []

        l1_codes = {p.code for p in l1_candidates}
        implicit = []

        for p in implicit_data:
            code = p.get("code", "")
            if not code or code in l1_codes:
                continue
            # Reject codes not in taxonomy (prevents LLM hallucinated codes like "02")
            if taxonomy and code not in taxonomy:
                logger.info(f"  🚫 L2-Implicit rejected: [{code}] not in taxonomy")
                continue
            evidence = str(p.get("evidence", "") or "").strip()
            has_anchor = self._implicit_has_taxonomy_anchor(
                code, evidence or p.get("reasoning", ""), full_text, taxonomy
            )
            evidence_grounded = self._evidence_is_grounded(evidence, full_text)

            # Widening the allowlist only pays off if L2 has to point at real
            # text; otherwise the extra codes are just more surface to invent on.
            if self.require_grounded_evidence and not evidence_grounded:
                logger.info(
                    f"  🚫 L2-Implicit rejected: [{code}] evidence is not a quote from the case"
                )
                continue

            # A quote proves the text exists, not that it supports this code.
            # Without a topical link the proposal is unfalsifiable, so drop it.
            if not self._implicit_has_soft_anchor(code, full_text, taxonomy):
                logger.info(
                    f"  🚫 L2-Implicit rejected: [{code}] evidence is unrelated to the code"
                )
                continue

            # No literal keyword means the mapping rests on inference alone.
            # Surface it for a human instead of asserting or discarding it,
            # capped below the confirmed threshold so it cannot pass as certain.
            review_only = not has_anchor
            # Use taxonomy name/category if available
            name = taxonomy[code].get("name", p.get("name", "")) if taxonomy and code in taxonomy else p.get("name", "")
            category = taxonomy[code].get("category", p.get("category", "Implicit")) if taxonomy and code in taxonomy else p.get("category", "Implicit")
            confidence = float(p.get("confidence", 0.75) or 0.75)
            detection_level = "L2"
            reasoning = p.get("reasoning", "LLM Inferred")
            if review_only:
                confidence = min(confidence, 0.55)
                detection_level = "L2-NeedsReview"
                reasoning = f"{reasoning} [ไม่มี taxonomy keyword ตรงตัว จึงต้องทบทวนโดยผู้เชี่ยวชาญ]"
            implicit.append(DetectedProblem(
                code=code,
                name=name,
                category=category,
                severity=int(p.get("severity", 3)),
                confidence=confidence,
                detection_level=detection_level,
                reasoning=reasoning,
                matched_keywords=[p.get("evidence", "")] if p.get("evidence") else [],
                matched_spans=[],
                evidence_spans=[],
                context_valid=True
            ))
        
        return implicit

    @staticmethod
    def _evidence_is_grounded(evidence: str, full_text: str) -> bool:
        """Check that L2 evidence is an exact (whitespace-tolerant) quote."""
        evidence_norm = re.sub(r"\s+", "", str(evidence or "").lower())
        text_norm = re.sub(r"\s+", "", str(full_text or "").lower())
        return bool(evidence_norm) and evidence_norm in text_norm
    
    def _parse_json(self, content: str) -> Optional[Dict]:
        """Parse JSON from LLM response"""
        try:
            # Try JSON block first
            match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            
            # Try raw JSON
            match = re.search(r'\{.*\}', content, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            
            return json.loads(content)
        except:
            return None


# =============================================================================
# MAIN H2L DETECTOR CLASS
# =============================================================================

class H2LDetectorV3:
    """
    H2L Detector V3 - Generic Context-Aware Detection
    
    Features:
    1. Data-Driven Context Rules (ไม่ Hardcode)
    2. Automatic Conflict Detection
    3. Two-Level Detection (L1 + L2)
    4. รองรับทุก 204+ problem codes
    """
    
    def __init__(
        self,
        config=None,
        taxonomy_path: str = "data/problem_codes.json",
        taxonomy: Dict = None,
        enable_l2: bool = True,
        allow_exclusive_derived_only: Optional[bool] = None,
        l2_implicit_mode: Optional[str] = None,
    ):
        # Derived keywords (terms inferred from a code's name rather than
        # curated) buy recall at a steep precision cost. Measured on the held-out
        # test split (n=101): enabling them moves recall +0.026 but precision
        # -0.123, so micro-F1 falls 0.465 -> 0.401 and micro-F2 0.471 -> 0.455.
        # They therefore default to off, and remain reachable per call or via
        # config for the recall-oriented operating point.
        if allow_exclusive_derived_only is None:
            allow_exclusive_derived_only = bool(
                getattr(config, "L1_ALLOW_EXCLUSIVE_DERIVED", False)
                if config is not None
                else False
            )
        self.allow_exclusive_derived_only = allow_exclusive_derived_only
        self.l1_detector = L1ContextAwareDetector(
            taxonomy_path,
            taxonomy,
            allow_exclusive_derived_only=allow_exclusive_derived_only,
        )
        
        # Initialize L2 (optional)
        self.l2_detector = None
        if enable_l2:
            self.l2_detector = L2SemanticDetector(config, implicit_mode=l2_implicit_mode)
        
        logger.info(f"✅ [H2LDetectorV3] Initialized (L2: {'enabled' if enable_l2 else 'disabled'})")

    @staticmethod
    def _should_run_l2_for_implicit(
        text: str,
        l1_results: List[DetectedProblem],
        metadata: Dict,
    ) -> bool:
        """Decide when the semantic pass should also look for implicit issues.

        Validation/conflict candidates always trigger L2. For the remaining
        cases, an empty L1 result or a long multi-clause narrative is enough to
        justify an implicit scan; short, simple explicit matches stay fast.
        """
        if metadata.get("needs_l2_validation") or metadata.get("conflicts"):
            return True
        if not str(text or "").strip():
            return False
        if not l1_results:
            return True
        if len(text) < 80:
            return False
        clause_cues = re.findall(
            r"เพราะ|จึง|ทำให้|ส่งผล|อย่างไรก็ตาม|แต่|และ|รวมทั้ง|นอกจากนี้|;|；|\n",
            text,
        )
        return len(clause_cues) >= 2
    
    def detect_problems(
        self, 
        text: str, 
        use_l2: bool = True,
        l2_model: Optional[str] = None,
    ) -> List[Dict]:
        """
        Main detection method
        
        Args:
            text: Case description
            use_l2: Whether to use L2 for validation
        
        Returns:
            List of detected problems as dicts
        """
        if not text:
            return []
        
        # Phase 1: L1 Detection with Context Validation
        l1_results, metadata = self.l1_detector.detect(text)
        
        logger.info(f"\n{'='*60}")
        logger.info(f"📋 [H2L-V3] Detection Results")
        logger.info(f"{'='*60}")
        logger.info(f"L1 Detected: {len(l1_results)} problems")
        logger.info(f"Needs Validation: {len(metadata.get('needs_l2_validation', []))} codes")
        logger.info(f"Conflicts: {metadata.get('conflicts', {})}")
        
        # Phase 2: L2 Validation (if enabled)
        l2_results = []
        context = {}
        
        if use_l2 and self.l2_detector and self.l2_detector.is_ready:
            needs_validation = metadata.get("needs_l2_validation", [])
            conflicts = metadata.get("conflicts", {})
            
            if self._should_run_l2_for_implicit(text, l1_results, metadata):
                logger.info("\n🔍 Running L2 Validation...")
                l1_results, l2_results, context = self.l2_detector.validate_and_detect(
                    text, l1_results, needs_validation, conflicts,
                    taxonomy=self.l1_detector.taxonomy,
                    model=l2_model,
                )
                logger.info(f"L2 Implicit: {len(l2_results)} problems")
        
        # Combine
        all_results = l1_results + l2_results

        # Enforce taxonomy names and categories to prevent LLM hallucination
        for p in all_results:
            if p.code in self.l1_detector.taxonomy:
                p.name = self.l1_detector.taxonomy[p.code].get("name", p.name)
                p.category = self.l1_detector.taxonomy[p.code].get("category", p.category)

        # Convert to dicts for conflict resolution
        all_dicts = [self._to_dict(p) for p in all_results]

        # Resolve conflicting codes based on actor relationships
        all_dicts = self._resolve_conflicting_codes(all_dicts, text)

        # Convert back to DetectedProblem objects
        all_results = [self._from_dict(d) for d in all_dicts]

        all_results.sort(key=lambda x: (x.severity, x.confidence), reverse=True)

        # Final quality filter: remove items with extremely low confidence
        # These are L1-flagged items that lack proper context
        FINAL_MIN_CONFIDENCE = 0.25
        final_results = [p for p in all_results if p.confidence >= FINAL_MIN_CONFIDENCE]
        filtered = [p for p in all_results if p.confidence < FINAL_MIN_CONFIDENCE]
        for p in filtered:
            logger.info(f"  🚫 Final filter: [{p.code}] {p.name} (conf={p.confidence:.0%})")
        all_results = final_results
        
        # Log final results
        logger.info(f"\n✅ Final: {len(all_results)} problems")
        for p in all_results[:5]:
            logger.info(f"  [{p.code}] {p.name} (sev:{p.severity}, conf:{p.confidence:.0%}, level:{p.detection_level})")
        logger.info(f"{'='*60}\n")
        
        return [classify_review_status_dict(self._to_dict(p)) for p in all_results]
    
    def detect_with_metadata(
        self,
        text: str,
        use_l2: bool = True,
        l2_model: Optional[str] = None,
        baseline_mode: Optional[bool] = None,
    ) -> Dict:
        """
        Detection with full metadata
        
        Returns:
            {
                "problems": [...],
                "metadata": {
                    "total": int,
                    "l1_count": int,
                    "l2_count": int,
                    "conflicts": {...},
                    "context_analysis": {...}
                }
            }
        """
        if not text:
            return {"problems": [], "metadata": {}}

        total_started = time.perf_counter()

        # L1
        l1_started = time.perf_counter()
        l1_results, l1_metadata = self.l1_detector.detect(text)
        l1_ms = round((time.perf_counter() - l1_started) * 1000, 2)

        # =====================================================================
        # BASELINE MODE (baseline_mode=True): Return raw L1 results WITHOUT filtering
        # This ensures baselines show their inherent detection capability only.
        # No L2 validation, no confidence threshold, no context pre-filtering.
        # Reasoning is simplified to keyword-match-only (no context analysis).
        # =====================================================================
        is_baseline = (baseline_mode is True) or (baseline_mode is None and not use_l2)
        if is_baseline:
            # Include L1 pre-filtered items back into results for baseline
            l1_filtered = l1_metadata.get("l1_filtered_out", [])
            # Baseline remains a lexical preview and keeps weak/contextually
            # ambiguous candidates, but a deterministic explicit negation is
            # not a positive lexical hit (e.g. "ไม่มีปัญหาทางการเงิน").
            baseline_candidates = [
                p for p in l1_filtered
                if (
                    p.detection_level != "L1-Negated"
                    and not any(
                        is_temporal_resolved_context(
                            str(span.get("keyword", "")),
                            text.lower(),
                            int(span.get("start", -1)),
                        )
                        and not has_current_anaphoric_reassertion(
                            text.lower(),
                            int(span.get("start", -1)),
                            str(span.get("keyword", "")),
                        )
                        for span in (p.matched_spans or [])
                        if isinstance(span, dict) and int(span.get("start", -1)) >= 0
                    )
                )
            ]
            all_baseline = l1_results + baseline_candidates
            all_baseline.sort(key=lambda x: (x.severity, x.confidence), reverse=True)
            
            # Enforce taxonomy names + strip context reasoning for baseline
            for p in all_baseline:
                if p.code in self.l1_detector.taxonomy:
                    p.name = self.l1_detector.taxonomy[p.code].get("name", p.name)
                    p.category = self.l1_detector.taxonomy[p.code].get("category", p.category)
                # Baseline: show only what keyword matching found
                kw_list = ", ".join(f"'{k}'" for k in (p.matched_keywords or [])[:5])
                p.reasoning = f"Keyword matching พบคำสำคัญ: {kw_list}" if kw_list else "Keyword matching"
                p.detection_level = "L1"  # Plain L1, no validation status
                p.context_valid = True    # No context judgment in baseline
                p.validation_notes = ""
            
            return {
                "problems": [classify_review_status_dict(self._to_dict(p), baseline=True) for p in all_baseline],
                "filtered_out": [],  # Baseline does NOT filter anything
                "metadata": {
                    "total": len(all_baseline),
                    "l1_count": len(all_baseline),
                    "l2_count": 0,
                    "conflicts": l1_metadata.get("conflicts", {}),
                    "needs_l2_validation": l1_metadata.get("needs_l2_validation", []),
                    "l1_filtered_out": [classify_review_status_dict(self._to_dict(p), filtered=True, baseline=True) for p in l1_metadata.get("l1_filtered_out", [])],
                    "context_analysis": {},
                    "l2_model": None,
                    "l2_attempted": False,
                    "l2_ready": bool(self.l2_detector and self.l2_detector.is_ready),
                    "timings_ms": {
                        "l1": l1_ms,
                        "l2": 0.0,
                        "total_detection": round((time.perf_counter() - total_started) * 1000, 2),
                    },
                }
            }

        # =====================================================================
        # H2L-ENHANCED MODE (use_l2=True): Full L2 validation + filtering
        # =====================================================================
        l2_results = []
        context = {}
        filtered_out = []
        l2_ms = 0.0
        l2_attempted = False
        l2_ready = bool(self.l2_detector and self.l2_detector.is_ready)

        if use_l2 and l2_ready:
            needs_validation = l1_metadata.get("needs_l2_validation", [])
            conflicts = l1_metadata.get("conflicts", {})

            if self._should_run_l2_for_implicit(text, l1_results, l1_metadata):
                # Store original L1 results before validation
                original_l1_results = l1_results.copy()

                # L2 validation
                l2_attempted = True
                l2_started = time.perf_counter()
                l1_results, l2_results, context = self.l2_detector.validate_and_detect(
                    text, l1_results, needs_validation, conflicts,
                    taxonomy=self.l1_detector.taxonomy,
                    model=l2_model,
                )
                l2_ms = round((time.perf_counter() - l2_started) * 1000, 2)

                # Find filtered problems (L1 problems that didn't pass L2 validation)
                validated_codes = {p.code for p in l1_results}

                # Create filtered_out list from original L1 that weren't validated
                for p in original_l1_results:
                    if p.code not in validated_codes:
                        filtered_out.append(self._to_dict(p))

        # If semantic L2 is unavailable or fails open, still apply the
        # deterministic L1 context gate in H2L mode. This keeps the live API from
        # behaving like baseline mode when the LLM endpoint is degraded.
        if use_l2 and (not l2_ready or (l2_attempted and not context and not l2_results)):
            fallback_kept = []
            already_filtered = {item.get("code") for item in filtered_out}
            for p in l1_results:
                if (
                    p.detection_level == "L1-NeedsValidation"
                    and not p.context_valid
                    and p.severity < L2SemanticDetector.CRISIS_SEVERITY_THRESHOLD
                ):
                    if p.code not in already_filtered:
                        p.validation_notes = p.validation_notes or p.reasoning
                        filtered_out.append(self._to_dict(p))
                        already_filtered.add(p.code)
                    continue
                fallback_kept.append(p)
            l1_results = fallback_kept

        # Combine
        all_results = l1_results + l2_results
        
        # Enforce taxonomy names and categories to prevent LLM hallucination
        for p in all_results:
            if p.code in self.l1_detector.taxonomy:
                p.name = self.l1_detector.taxonomy[p.code].get("name", p.name)
                p.category = self.l1_detector.taxonomy[p.code].get("category", p.category)

        # Convert to dicts for conflict resolution
        all_dicts = [self._to_dict(p) for p in all_results]
        resolved_dicts = self._resolve_conflicting_codes(all_dicts, text)
        resolved_codes = {d["code"] for d in resolved_dicts}
        for d in all_dicts:
            if d["code"] not in resolved_codes:
                filtered_out.append(d)
        all_results = [self._from_dict(d) for d in resolved_dicts]
                
        all_results.sort(key=lambda x: (x.severity, x.confidence), reverse=True)

        # Final quality filter (H2L mode only)
        FINAL_MIN_CONFIDENCE = 0.25
        final_results = [p for p in all_results if p.confidence >= FINAL_MIN_CONFIDENCE]
        final_filtered = [p for p in all_results if p.confidence < FINAL_MIN_CONFIDENCE]
        for p in final_filtered:
            filtered_out.append(self._to_dict(p))
        all_results = final_results

        # Also include L1-filtered items in filtered_out
        l1_filtered = l1_metadata.get("l1_filtered_out", [])
        for p in l1_filtered:
            filtered_out.append(self._to_dict(p))

        # Enforce taxonomy names/categories for filtered_out items as well
        for p_dict in filtered_out:
            code = p_dict.get("code")
            if code in self.l1_detector.taxonomy:
                p_dict["name"] = self.l1_detector.taxonomy[code].get("name", p_dict.get("name"))
                p_dict["category"] = self.l1_detector.taxonomy[code].get("category", p_dict.get("category"))

        annotated_problems = [classify_review_status_dict(self._to_dict(p)) for p in all_results]
        annotated_filtered = [classify_review_status_dict(item, filtered=True) for item in filtered_out]

        return {
            "problems": annotated_problems,
            "filtered_out": annotated_filtered,
            "metadata": {
                "total": len(all_results),
                "l1_count": len([p for p in all_results if p.detection_level.startswith("L1")]),
                "l2_count": len([p for p in all_results if p.detection_level == "L2"]),
                "conflicts": l1_metadata.get("conflicts", {}),
                "needs_l2_validation": l1_metadata.get("needs_l2_validation", []),
                "l1_filtered_out": [classify_review_status_dict(self._to_dict(p), filtered=True) for p in l1_metadata.get("l1_filtered_out", [])],
                "context_analysis": context,
                "l2_model": (l2_model or self.l2_detector.model) if l2_attempted and self.l2_detector else None,
                "l2_ready": l2_ready,
                "l2_attempted": l2_attempted,
                "l2_degraded": use_l2 and ((not l2_ready) or (l2_attempted and not context and not l2_results)),
                "timings_ms": {
                    "l1": l1_ms,
                    "l2": l2_ms,
                    "total_detection": round((time.perf_counter() - total_started) * 1000, 2),
                },
            }
        }
    
    def _to_dict(self, p: DetectedProblem) -> Dict:
        """Convert DetectedProblem to dict"""
        return {
            "code": p.code,
            "name": p.name,
            "category": p.category,
            "severity": p.severity,
            "confidence": p.confidence,
            "detection_level": p.detection_level,
            "reasoning": p.reasoning,
            "matched_keywords": p.matched_keywords,
            "matched_spans": p.matched_spans,
            "evidence_spans": p.evidence_spans,
            "context_valid": p.context_valid,
            "validation_notes": p.validation_notes,
        }

    def _from_dict(self, d: Dict) -> DetectedProblem:
        """Convert dict back to DetectedProblem"""
        return DetectedProblem(
            code=d.get("code", ""),
            name=d.get("name", ""),
            category=d.get("category", ""),
            severity=d.get("severity", 0),
            confidence=d.get("confidence", 0.0),
            detection_level=d.get("detection_level", "L1"),
            reasoning=d.get("reasoning", ""),
            matched_keywords=d.get("matched_keywords", []),
            matched_spans=d.get("matched_spans", []),
            evidence_spans=d.get("evidence_spans", []),
            context_valid=d.get("context_valid", True),
            validation_notes=d.get("validation_notes", []),
        )

    def _extract_actors_from_text(self, text: str) -> Dict[str, Any]:
        """Extract actors and relationships from text."""
        text_lower = text.lower()

        result = {
            "has_parent": False,
            "has_child": False,
            "has_spouse": False,
            "has_self": False,
            "has_violence": False,
            "parent_actors": [],
            "child_actors": [],
            "spouse_actors": [],
            "violence_keywords": [],
            "relationship_type": None  # "parent_child", "spouse", "self", "other", "mixed"
        }

        # Check for parent actors
        for parent in PARENT_CHILD_ACTORS["parent"]:
            if parent in text_lower:
                result["has_parent"] = True
                result["parent_actors"].append(parent)

        # Check for child victims
        for child in PARENT_CHILD_ACTORS["child"]:
            if child in text_lower:
                result["has_child"] = True
                result["child_actors"].append(child)

        # Check for spouse actors
        for spouse in SPOUSE_ACTORS:
            if spouse in text_lower:
                result["has_spouse"] = True
                result["spouse_actors"].append(spouse)

        # Check for self-reference
        for self_ref in SELF_REFERENCE_INDICATORS:
            if self_ref in text_lower:
                result["has_self"] = True
                break

        # Check for violence keywords
        for violence in VIOLENCE_KEYWORDS:
            if violence in text_lower:
                result["has_violence"] = True
                result["violence_keywords"].append(violence)

        # Determine relationship type
        if result["has_parent"] and result["has_child"]:
            result["relationship_type"] = "parent_child"
        elif result["has_spouse"]:
            if result["has_parent"] or result["has_child"]:
                result["relationship_type"] = "mixed"
            else:
                result["relationship_type"] = "spouse"
        elif result["has_self"]:
            result["relationship_type"] = "self"
        else:
            result["relationship_type"] = "other"

        return result

    def _resolve_conflicting_codes(self, problems: List[Dict], text: str) -> List[Dict]:
        """Resolve conflicting codes based on actor relationships."""
        if hasattr(self, "l1_detector") and self.l1_detector is not None:
            return self.l1_detector._resolve_conflicting_codes(problems, text)
        return problems

    def get_taxonomy(self) -> Dict:
        """Get taxonomy for external use"""
        return self.l1_detector.get_taxonomy()


# =============================================================================
# TESTING
# =============================================================================

def test_h2l_v3():
    """Test cases for H2L V3"""
    
    print("\n" + "="*80)
    print("🧪 H2L-Detect V3 Test Suite")
    print("="*80)
    
    # Create detector
    detector = H2LDetectorV3(
        taxonomy_path="data/problem_codes.json",
        enable_l2=False  # Test L1 only first
    )
    
    test_cases = [
        {
            "name": "Self-harm (should be X60-X84, NOT 0102/0206)",
            "text": "เด็กไม่ได้เข้าเรียน บ่นว่าไม่อยากมีชีวิตอยู่ เคยทำร้ายร่างกายตัวเอง",
            "expected_codes": ["X60-X84", "1101"],
            "should_not_have": ["0102", "0206", "T74"]
        },
        {
            "name": "Spousal violence (should be 0102)",
            "text": "หญิงถูกสามีทำร้ายร่างกาย มีรอยฟกช้ำตามตัว",
            "expected_codes": ["0102"],
            "should_not_have": ["X60-X84"]
        },
        {
            "name": "Child abuse by parent (should be 0206)",
            "text": "เด็กถูกพ่อตี แม่ไม่ยอมพาไปหาหมอ",
            "expected_codes": ["0206"],
            "should_not_have": ["0102", "X60-X84"]
        },
        {
            "name": "Financial problem (no relationship context needed)",
            "text": "ผู้ป่วยไม่มีเงินจ่ายค่ารักษา ตกงานมา 3 เดือน",
            "expected_codes": ["1001", "1204"],
            "should_not_have": []
        },
        {
            "name": "Multiple problems",
            "text": "เด็ก 8 ขวบ พ่อติดเหล้า แม่หนีไป ไม่ได้ไปโรงเรียน พูดเรื่องไม่อยากมีชีวิต",
            "expected_codes": ["0201", "1101", "X60-X84"],
            "should_not_have": []
        }
    ]
    
    for i, tc in enumerate(test_cases, 1):
        print(f"\n{'─'*60}")
        print(f"Test {i}: {tc['name']}")
        print(f"{'─'*60}")
        print(f"Input: \"{tc['text']}\"")
        
        results = detector.detect_problems(tc['text'], use_l2=False)
        detected_codes = [r['code'] for r in results]
        
        print(f"\nDetected: {detected_codes}")
        
        # Check expected
        for expected in tc['expected_codes']:
            if expected in detected_codes:
                print(f"  ✅ Found {expected}")
            else:
                print(f"  ❌ Missing {expected}")
        
        # Check should not have
        for bad in tc['should_not_have']:
            if bad in detected_codes:
                # Check confidence
                for r in results:
                    if r['code'] == bad:
                        if r['confidence'] < 0.5:
                            print(f"  ⚠️  {bad} detected but low confidence ({r['confidence']:.0%}) - needs L2")
                        else:
                            print(f"  ❌ Should NOT have {bad}")
            else:
                print(f"  ✅ Correctly excluded {bad}")
    
    print("\n" + "="*80)
    print("✅ Test Suite Complete")
    print("="*80)


# =============================================================================
# BACKWARD COMPATIBILITY
# =============================================================================

# Alias สำหรับ backward compatibility
H2LDetector = H2LDetectorV3

# Expose main detector class
__all__ = ['H2LDetector', 'H2LDetectorV3', 'L1ContextAwareDetector', 'L2SemanticDetector']


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_h2l_v3()
