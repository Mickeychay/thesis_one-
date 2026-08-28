"""Guardrails for the implicit-detection allowlist.

L2 can only ever propose a code it was shown in the prompt, so a silently
narrowed allowlist caps recall with no error and no failing test. These cover
the failure that shipped once already: the allowlist was built from the
categories L1 had raised plus a hardcoded list of category names that matched
nothing in the taxonomy, leaving 79% of the gold codes L1 misses unreachable.
"""

import pytest

from h2l.detector import DetectedProblem, L2SemanticDetector


TAXONOMY = {
    "0101": {"name": "ปัญหาความสัมพันธ์ในคู่สมรส", "category": "ครอบครัว", "keywords": ["ทะเลาะ"]},
    "0102": {"name": "ความรุนแรงในครอบครัว", "category": "ครอบครัว", "keywords": ["ตี"]},
    "0301": {"name": "ว่างงาน", "category": "เศรษฐกิจ", "keywords": ["ตกงาน"]},
    "0302": {"name": "หนี้สิน", "category": "เศรษฐกิจ", "keywords": ["หนี้"]},
    "0701": {"name": "ภาระดูแลผู้สูงอายุ", "category": "ผู้สูงอายุ", "keywords": []},
    "1405": {"name": "ขาดผู้ดูแล", "category": "สุขภาพ", "keywords": []},
}


def make_l2(mode="discovery", uncovered_budget=120, grounded=True):
    """Build an L2 without the LLM setup; these tests only exercise pure logic."""
    l2 = L2SemanticDetector.__new__(L2SemanticDetector)
    l2.implicit_mode = mode
    l2.require_grounded_evidence = grounded
    l2.implicit_uncovered_budget = uncovered_budget
    return l2


def candidate(code):
    info = TAXONOMY[code]
    return DetectedProblem(
        code=code,
        name=info["name"],
        category=info["category"],
        severity=3,
        confidence=0.9,
        detection_level="L1",
        reasoning="",
        matched_keywords=[],
        matched_spans=[],
        evidence_spans=[],
        context_valid=True,
    )


def codes_shown(prompt):
    return {code for code in TAXONOMY if f"  {code}: " in prompt}


class TestAllowlistReach:
    def test_discovery_reaches_categories_l1_never_raised(self):
        """The regression that shipped: uncovered categories must be proposable."""
        prompt = make_l2("discovery")._format_l1_context(
            [candidate("0101")], [], {}, TAXONOMY
        )
        shown = codes_shown(prompt)
        assert "0701" in shown, "code in an L1-untouched category must be reachable"
        assert "1405" in shown
        assert "0301" in shown

    def test_covered_mode_stays_inside_raised_categories(self):
        """Documents the narrow behaviour so a mode mix-up is visible."""
        prompt = make_l2("covered")._format_l1_context(
            [candidate("0101")], [], {}, TAXONOMY
        )
        shown = codes_shown(prompt)
        assert shown == {"0101", "0102"}

    def test_off_mode_emits_no_allowlist(self):
        prompt = make_l2("off")._format_l1_context(
            [candidate("0101")], [], {}, TAXONOMY
        )
        assert codes_shown(prompt) == set()
        assert "allowlist" not in prompt

    def test_uncovered_budget_spreads_across_categories(self):
        """Dict-order truncation would spend a small budget on one category."""
        selected = L2SemanticDetector._round_robin_codes(
            {
                "เศรษฐกิจ": [("0301", {}), ("0302", {})],
                "ผู้สูงอายุ": [("0701", {})],
                "สุขภาพ": [("1405", {})],
            },
            budget=3,
        )
        categories_hit = {"0301": "a", "0302": "a", "0701": "b", "1405": "c"}
        assert len({categories_hit[code] for code, _ in selected}) == 3

    def test_round_robin_never_exceeds_budget_or_repeats(self):
        selected = L2SemanticDetector._round_robin_codes(
            {"a": [("1", {}), ("2", {})], "b": [("3", {})]}, budget=10
        )
        codes = [code for code, _ in selected]
        assert sorted(codes) == ["1", "2", "3"]

    def test_covered_codes_carry_keywords_for_disambiguation(self):
        prompt = make_l2("discovery")._format_l1_context(
            [candidate("0101")], [], {}, TAXONOMY
        )
        assert "ทะเลาะ" in prompt, "sibling disambiguation needs keywords"


class TestImplicitAcceptance:
    def test_ungrounded_evidence_is_rejected(self):
        """A wider allowlist is only safe if L2 must quote the case."""
        accepted = make_l2(grounded=True)._process_implicit(
            [{"code": "0701", "evidence": "ผู้ป่วยน่าจะมีภาระ", "confidence": 0.9}],
            [],
            full_text="ลูกสาวต้องลาออกจากงานมาดูแลแม่",
            taxonomy=TAXONOMY,
        )
        assert accepted == []

    def test_quoted_evidence_is_accepted(self):
        accepted = make_l2(grounded=True)._process_implicit(
            [{"code": "0701", "evidence": "ลาออกจากงานมาดูแลแม่", "confidence": 0.9}],
            [],
            full_text="ลูกสาวต้องลาออกจากงานมาดูแลแม่",
            taxonomy=TAXONOMY,
        )
        assert [p.code for p in accepted] == ["0701"]

    def test_off_mode_accepts_nothing(self):
        accepted = make_l2("off")._process_implicit(
            [{"code": "0701", "evidence": "ลาออกจากงานมาดูแลแม่", "confidence": 0.9}],
            [],
            full_text="ลูกสาวต้องลาออกจากงานมาดูแลแม่",
            taxonomy=TAXONOMY,
        )
        assert accepted == []

    def test_codes_outside_taxonomy_are_rejected(self):
        accepted = make_l2()._process_implicit(
            [{"code": "9999", "evidence": "ลาออกจากงาน", "confidence": 0.9}],
            [],
            full_text="ลูกสาวต้องลาออกจากงานมาดูแลแม่",
            taxonomy=TAXONOMY,
        )
        assert accepted == []


def test_unknown_mode_is_rejected_at_construction():
    with pytest.raises(ValueError, match="implicit_mode"):
        L2SemanticDetector(config=None, implicit_mode="everything")
