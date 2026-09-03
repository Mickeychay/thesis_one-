#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IEEE Standard Regression Test Suite for Thai Social Work Domain Rules
====================================================================
Tests context-aware rules for:
1. 1101 (Disinterest vs Absenteeism due to external crisis/violence)
2. 0101 (Marital communication vs 0202 Parental neglect)
3. 0206 (Child abuse vs 0102 Spousal violence)
4. F32 (Temporal remission handling)
5. Multi-problem complex social crisis pipeline integration
"""

import pytest
from h2l.detector import H2LDetectorV3, L1ContextAwareDetector


@pytest.fixture(scope="module")
def detector():
    return H2LDetectorV3(enable_l2=False)


@pytest.fixture(scope="module")
def l1_detector(detector):
    return detector.l1_detector


def test_absenteeism_with_violence_does_not_infer_1101(detector, l1_detector):
    text = "เด็กถูกแม่ตีและทำร้ายร่างกายเป็นประจำทำให้ขาดเรียนบ่อย"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "0206" in codes, "Child physical abuse (0206) must be detected"
    assert "1101" not in codes, "1101 (disinterest) must NOT be inferred from absenteeism caused by abuse"

    # Also check H2L hybrid output
    h2l_res = detector.detect_with_metadata(text, use_l2=True)
    h2l_codes = {p["code"] for p in h2l_res["problems"]}
    assert "0206" in h2l_codes
    assert "1101" not in h2l_codes


def test_absenteeism_with_poverty_does_not_infer_1101(detector, l1_detector):
    text = "ครอบครัวยากจนไม่มีเงินจ่ายค่าเทอมทำให้เด็กไม่ได้เข้าเรียน"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "1101" not in codes, "1101 must not fire when absenteeism is due to financial distress"


def test_explicit_disinterest_triggers_1101(detector, l1_detector):
    text = "เด็กติดเกม ไม่อยากเรียน และหนีเรียนเป็นประจำ"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "1101" in codes, "1101 must be detected when explicit behavioral disinterest/truancy is present"


def test_parental_neglect_does_not_trigger_0101(detector, l1_detector):
    text = "พ่อไม่สนใจและปล่อยปละละเลยลูก ไม่ยอมดูแล"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "0202" in codes, "Parental neglect (0202) must be detected"
    assert "0101" not in codes, "Marital communication (0101) must NOT fire for parent-child lack of care"


def test_marital_communication_triggers_0101(detector, l1_detector):
    text = "สามีภรรยาไม่สนใจกันและไม่พูดคุยกันมาหลายเดือน"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "0101" in codes, "0101 must be detected for spousal communication conflict"
    assert "0202" not in codes, "0202 must not fire for spousal relationship"


def test_parent_beating_child_triggers_0206_not_0102(detector, l1_detector):
    text = "มารดายังมีการทำร้ายร่างกายโดยการตีเด็กอยู่"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "0206" in codes, "0206 must be detected for mother beating child"
    assert "0102" not in codes, "0102 (spousal violence) must NOT be detected when violence is against child"


def test_spousal_violence_triggers_0102_not_0206(detector, l1_detector):
    text = "สามีเมาเหล้าแล้วทำร้ายร่างกายภรรยาเป็นประจำ"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "0102" in codes, "0102 must be detected for husband beating wife"
    assert "0206" not in codes, "0206 must not fire for spouse violence"


def test_past_depression_remission_is_filtered(detector, l1_detector):
    text = "มารดาเคยป่วยเป็นโรคซึมเศร้าแต่ปัจจุบันหายแล้ว"
    results, meta = l1_detector.detect(text)
    codes = {r.code for r in results if r.context_valid}
    assert "F32" not in codes, "Past depression in remission (หายแล้ว) must be filtered out"


def test_complex_social_crisis_case(detector):
    """
    Comprehensive benchmark for multi-problem clinical narrative:
    - Primary High-Risk Problem: 0206 (Child physical abuse)
    - Co-occurring Problem: 0202 (Parental neglect / lack of attention)
    - Disallowed / False Positives: 0101 (Spouse comm), 0102 (Spouse violence), 1101 (Disinterest), F32 (Past depression)
    """
    narrative = (
        "ยายแจ้งว่ามารดาเคยป่วยเป็นโรคซึมเศร้าแต่ปัจจุบันหายแล้ว "
        "และยังมีการทำร้ายร่างกายโดยการตีเด็กอยู่ "
        "พ่อไม่สนใจและติดสุราสารเสพติด "
        "เด็กขาดเรียนบ่อย"
    )

    res = detector.detect_with_metadata(narrative, use_l2=True)
    detected = {p["code"] for p in res["problems"]}
    filtered = {p["code"] for p in res["filtered_out"]}

    # 1. Primary problems
    assert "0206" in detected, "0206 (Child physical abuse) must be detected as active problem"
    assert "0202" in detected, "0202 (Parental upbringing/neglect) must be detected from 'พ่อไม่สนใจ'"

    # 2. Prevented / Filtered false positives
    assert "0101" not in detected, "0101 must NOT be detected"
    assert "0102" not in detected, "0102 must NOT be detected as active problem"
    assert "1101" not in detected, "1101 must NOT be detected as active problem"
    assert "F32" not in detected, "F32 must NOT be detected as active problem"

    # 3. Verified in filtered_out list
    assert "0102" in filtered, "0102 must be documented in filtered_out"
    assert "1101" in filtered, "1101 must be documented in filtered_out"
