"""Live taxonomy must not assign an unrelated diagnosis to reported behavior."""

import json
from pathlib import Path

import pytest

from h2l.detector import H2LDetectorV3
from h2l.problem_categories import get_problem_code_categories


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def detector():
    return H2LDetectorV3(
        taxonomy_path=str(ROOT / "data" / "problem_codes.json"),
        enable_l2=False,
        allow_exclusive_derived_only=True,
    )


def _findings(detector, text):
    result = detector.detect_with_metadata(text, use_l2=False, baseline_mode=False)
    return {finding["code"]: finding for finding in result["problems"]}


@pytest.mark.parametrize("text", [
    "ผู้รับบริการมีพฤติกรรม NSSI ขีดแขนทำให้เจ็บตัวเอง",
    "ผู้รับบริการทำร้ายตัวเองโดยยังไม่ได้ประเมินเจตนา",
])
def test_reported_self_injury_is_a_local_safety_concept_not_conduct_disorder(detector, text):
    findings = _findings(detector, text)
    assert "LOCAL_NSSI" in findings
    assert "F91" not in findings
    concept = detector.get_taxonomy()["LOCAL_NSSI"]
    assert concept["coding_system"] == "local"
    assert "ประเมินเจตนา" in concept["name"]
    assert "self_harm" in get_problem_code_categories("LOCAL_NSSI")


@pytest.mark.parametrize("text", ["แพทย์บันทึกรหัส F91", "ผู้รับบริการได้รับการวินิจฉัย conduct disorder"])
def test_conduct_disorder_or_its_code_keeps_its_correct_icd_meaning(detector, text):
    findings = _findings(detector, text)
    assert "F91" in findings
    assert "LOCAL_NSSI" not in findings
    assert "Conduct" in findings["F91"]["name"]
    assert "self_harm" not in get_problem_code_categories("F91")


@pytest.mark.parametrize("text", [
    "ผู้รับบริการรายงานว่าใช้ยาบ้า",
    "ผู้รับบริการรายงานว่าเสพเมทแอมเฟตามีน",
])
def test_plain_stimulant_use_does_not_establish_harmful_use_or_dependence(detector, text):
    findings = _findings(detector, text)
    assert "LOCAL_STIMULANT_USE" in findings
    assert not {"F15.1", "F15.2", "F14.2"}.intersection(findings)


def test_explicit_yaba_dependence_does_not_assign_cocaine_code(detector):
    findings = _findings(detector, "ผู้รับบริการติดยาเสพติด (ยาบ้า)")
    assert "F15.2" in findings
    assert "F14.2" not in findings


def test_explicit_harmful_stimulant_use_has_separate_candidate(detector):
    findings = _findings(detector, "แพทย์ระบุการใช้เมทแอมเฟตามีนแบบเป็นอันตราย")
    assert "F15.1" in findings
    assert "F15.2" not in findings


def test_explicit_cocaine_dependence_has_cocaine_candidate(detector):
    findings = _findings(detector, "ผู้รับบริการมีภาวะพึ่งพาโคเคน")
    assert "F14.2" in findings
    assert "F15.2" not in findings


def test_depression_group_label_does_not_infer_severity_or_psychosis(detector):
    finding = _findings(detector, "ผู้รับบริการมีอาการซึมเศร้า")["F32-F33"]
    assert "รุนแรง" not in finding["name"]
    assert "มีอาการจิต" not in finding["name"]
    assert detector.get_taxonomy()["F32-F33"]["coding_system"] == "WHO_ICD10_range"


def test_negated_reported_behaviors_do_not_trigger_local_concepts(detector):
    findings = _findings(detector, "ผู้รับบริการไม่ได้ใช้ยาบ้าและไม่ได้ทำร้ายตัวเอง")
    assert not {"LOCAL_NSSI", "LOCAL_STIMULANT_USE"}.intersection(findings)


@pytest.mark.parametrize("text", [
    "ผู้รับบริการกรีดข้อมือตัวเองวันนี้",
    "ผู้รับบริการตัดข้อมือตนเองเพื่อระบายความรู้สึก",
    "ผู้รับบริการกรีดแขนตัวเองโดยยังไม่ได้ประเมินเจตนา",
])
def test_explicit_self_inflicted_cuts_trigger_local_safety_concept(detector, text):
    assert "LOCAL_NSSI" in _findings(detector, text)


@pytest.mark.parametrize("text", [
    "ผู้รับบริการไม่ได้กรีดข้อมือตัวเอง",
    "ผู้รับบริการเคยกรีดแขนตัวเองแต่ปัจจุบันเลิกแล้ว",
    "ผู้รับบริการตัดผมเองเพราะเครียด",
    "ผู้รับบริการถูกคนอื่นใช้มีดบาดแขน",
])
def test_negated_resolved_ambiguous_or_assault_cuts_are_not_current_self_injury(detector, text):
    assert "LOCAL_NSSI" not in _findings(detector, text)


def test_mental_self_care_instrument_is_distinct_from_caregiver_burden():
    tools = json.loads((ROOT / "data" / "assessment_tools.json").read_text())
    mental_self_care = tools["M.S.C.A."]
    assert "Zarit" not in mental_self_care["name"]
    assert "การดูแลสุขภาพจิตตนเอง" in mental_self_care["description"]
    assert "0701" not in mental_self_care["use_for"]
    assert tools["ZBI"]["name"] == "Zarit Burden Interview"
    assert "0701" in tools["ZBI"]["use_for"]
