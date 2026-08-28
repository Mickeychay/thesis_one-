"""Regression tests for structural polarity and temporal reference rules."""

from pathlib import Path

from h2l.detector import H2LDetectorV3


ROOT = Path(__file__).resolve().parents[1]


def _codes(text: str, *, derived_evidence: bool = False) -> set[str]:
    """Codes detected by L1. ``derived_evidence`` is stated per test rather than
    inherited from the default, since it materially changes what L1 will match."""
    detector = H2LDetectorV3(
        taxonomy_path=str(ROOT / "data" / "problem_codes.json"),
        enable_l2=False,
        allow_exclusive_derived_only=derived_evidence,
    )
    result = detector.detect_with_metadata(text, use_l2=False)
    return {problem["code"] for problem in result["problems"]}


def test_counterfactual_lack_preserves_request_for_help_evidence():
    codes = _codes("ถ้ามีเงินพอก็คงไม่ต้องมาขอความช่วยเหลือ")

    assert "0901" in codes


def test_affirmative_double_negation_preserves_problem_statement():
    codes = _codes("ไม่ใช่ว่าไม่มีปัญหาทางการเงิน แต่ก็ไม่ถึงกับล้มละลาย")

    assert "0901" in codes


def test_plain_financial_denial_stays_filtered():
    codes = _codes("ผู้รับบริการไม่มีปัญหาทางการเงินและชำระค่าใช้จ่ายได้ตามปกติ")

    assert "0901" not in codes


def test_current_anaphoric_reassertion_allows_exclusive_derived_evidence():
    codes = _codes(
        "คุณแม่เคยป่วยเป็นโรคซึมเศร้าแต่หายแล้ว "
        "แต่ปัจจุบันลูกสาวกำลังป่วยเป็นโรคเดียวกัน",
        derived_evidence=True,
    )

    assert "F32-F33" in codes


def test_resolved_third_person_history_without_current_reassertion_stays_filtered():
    codes = _codes(
        "คุณแม่เคยป่วยเป็นโรคซึมเศร้าแต่หายแล้ว "
        "แต่ปัจจุบันลูกสาวเรียนตามปกติ",
        derived_evidence=True,
    )

    assert "F32-F33" not in codes
