"""Regression tests สำหรับ abstract-head negation ใน is_keyword_negated

บั๊กเดิม: marker 'ไม่มี<head>' (ไม่มีปัญหา/ไม่มีอาการ/ไม่มีความคิด) มีหางเป็น
"หัวของ keyword เอง" หางจึงอยู่ที่/หลัง keyword_pos ซึ่งอยู่นอก context_before
(= text[pos-20:pos]) ตลอด ทำให้ 'ไม่มีปัญหา' in 'ผู้ป่วยไม่มี' เป็น False เสมอ
พอ strong marker ไม่ติด ก็ตกไปโดน lack-guard ('ไม่มี' → ambiguous lack) ดักซ้ำ
ผลคือ "ไม่มีปัญหาทางการเงิน" ถูกตีเป็น "ขาดปัญหาทางการเงิน" แล้วปล่อยผ่าน

ทางแก้: probe ข้อความที่ "คร่อม" keyword_pos แทนที่จะดูแต่ข้างหน้า
"""

import pytest

from h2l.detector import is_keyword_negated


def _negated(keyword: str, text: str) -> bool:
    """helper: หา keyword ใน text แล้วเช็ค negation ที่ตำแหน่งนั้น"""
    pos = text.find(keyword)
    assert pos >= 0, f"keyword {keyword!r} not found in {text!r}"
    return is_keyword_negated(keyword, text, pos)


# ---------------------------------------------------------------------------
# เคสที่ต้องจับได้ — marker คร่อม keyword (overlap)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("keyword,text", [
    # เคสที่รายงานมา: taxonomy เก็บ 'มีปัญหาทางการเงิน' เป็น keyword แยก
    # จึงกิน 'มี' เข้าไป เหลือ 'ไม่' โดด ๆ ข้างหน้า
    ('มีปัญหาทางการเงิน', 'ผู้ป่วยไม่มีปัญหาทางการเงิน'),
    ('ปัญหาทางการเงิน', 'ผู้ป่วยไม่มีปัญหาทางการเงิน'),
    ('ปัญหา', 'ผู้ป่วยไม่มีปัญหาทางการเงิน'),
    # head อื่นที่มีปัญหาเดียวกัน
    ('อาการซึมเศร้า', 'ผู้ป่วยไม่มีอาการซึมเศร้า'),
    ('ความคิดฆ่าตัวตาย', 'ผู้ป่วยไม่มีความคิดฆ่าตัวตาย'),
])
def test_marker_overlapping_keyword_is_negated(keyword, text):
    assert _negated(keyword, text) is True


def test_marker_preceding_keyword_is_negated():
    """marker จบก่อน keyword เริ่ม — เคยทำงานผ่าน strong_markers
    ต้องไม่ regress หลังย้าย marker ไป _ABSTRACT_NEGATION_HEADS"""
    assert _negated('การเงิน', 'ผู้ป่วยไม่มีปัญหาทางการเงิน') is True


# ---------------------------------------------------------------------------
# เคสที่ต้อง "ไม่" ถูกกรอง — lack/absence คือปัญหาจริง
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("keyword,text,note", [
    ('เงิน', 'ผู้ป่วยไม่มีเงิน', 'ขาดเงิน'),
    ('ไม่มีเงิน', 'ผู้ป่วยไม่มีเงิน', 'keyword รวม ไม่มี มาด้วย'),
    ('งาน', 'ผู้ป่วยไม่มีงาน', 'ตกงาน'),
    ('ที่อยู่', 'ผู้ป่วยไม่มีที่อยู่', 'ไร้ที่อยู่'),
])
def test_lack_of_resource_is_not_negation(keyword, text, note):
    """"ไม่มี<ทรัพยากร>" = ขาด ซึ่งเป็นปัญหาจริง ต้องคงไว้ให้ detect ได้"""
    assert _negated(keyword, text) is False, note


def test_double_negation_reasserts_problem():
    """"ไม่ใช่ว่าไม่มีปัญหา..." ยืนยันว่าปัญหามีอยู่ ต้องไม่กรอง"""
    assert _negated('ปัญหาทางการเงิน', 'ไม่ใช่ว่าไม่มีปัญหาทางการเงิน') is False


@pytest.mark.parametrize("keyword,text", [
    ('เงิน', 'นายจ้างไม่ได้จ่ายเงิน'),
    ('ประกันสังคม', 'นายจ้างไม่ได้ส่งประกันสังคม'),
])
def test_adverse_events_stay_detectable(keyword, text):
    """"ไม่ได้จ่าย/ไม่ได้ส่ง" เป็นเหตุการณ์ที่ก่อปัญหา ไม่ใช่การปฏิเสธปัญหา"""
    assert _negated(keyword, text) is False


# ---------------------------------------------------------------------------
# Control — strong marker ที่ไม่คร่อม keyword ต้องยังทำงานปกติ
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("keyword,text", [
    ('สารเสพติด', 'ผู้ป่วยไม่ได้ใช้สารเสพติด'),
    ('ฆ่าตัวตาย', 'ผู้ป่วยไม่เคยคิดฆ่าตัวตาย'),
])
def test_non_overlapping_strong_markers_still_work(keyword, text):
    assert _negated(keyword, text) is True
