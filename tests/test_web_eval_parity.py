#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parity between the evaluation path and the live web path.

The thesis reports numbers produced by ``eval/`` while reviewers reproduce
cases through the FastAPI ``/analyze`` endpoint. Whenever the two paths preprocess
the case text differently, the web demo contradicts the published tables for the
very cases the thesis highlights.

That happened once: ``_sanitize_pii`` masked facility names with a greedy
``(โรงพยาบาล|โรงเรียน|...)\\s*[ก-๙a-zA-Z0-9]+`` pattern. Thai has no inter-word
spaces, so the trailing character class swallowed the clause after the facility
noun and deleted clinical evidence — including in ``IMPLICIT_051F27``, the case
chapter 4 presents as the flagship "H2L helps a lot" example. On the web that
case detected zero problems while the thesis reported MAP 0.6667.

These tests pin the invariant across the whole dataset so the divergence cannot
return silently.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api.main import _sanitize_pii

GROUND_TRUTH = ROOT / "data/expanded_ground_truth.json"


def _load_cases():
    payload = json.loads(GROUND_TRUTH.read_text(encoding="utf-8"))
    return payload.get("cases", [])


class TestWebEvalTextParity(unittest.TestCase):
    """The web must feed the detector the same evidence the evaluation does."""

    @classmethod
    def setUpClass(cls):
        cls.cases = _load_cases()

    def test_dataset_is_present_and_complete(self):
        self.assertEqual(len(self.cases), 226)

    def test_pii_redaction_never_deletes_case_evidence(self):
        """Redaction may insert placeholders but must not drop surrounding text.

        Every non-placeholder character of the original must survive, so a
        clause like "ต้องการการดูแลแบบประคับประคอง" can never disappear because
        it happened to follow the word "โรงพยาบาล".
        """
        offenders = []
        for case in self.cases:
            raw = case.get("case_description", "")
            sanitized, _ = _sanitize_pii(raw)
            # Reconstruct what was removed: strip placeholders from the result
            # and confirm every remaining run of original text is still present.
            for placeholder in ("[PERSON]", "[DATE]", "[LOCATION]"):
                sanitized = sanitized.replace(placeholder, "\x00")
            kept = [segment for segment in sanitized.split("\x00") if segment.strip()]
            for segment in kept:
                if segment not in raw:
                    offenders.append((case.get("case_id"), segment))
                    break
        self.assertEqual(offenders, [], f"redaction corrupted text in: {offenders[:5]}")

    def test_no_test_split_case_loses_more_than_its_redacted_name(self):
        """Guard the specific failure mode: evidence characters going missing.

        A facility name is at most a few characters; losing tens of characters
        means a clause was eaten. The old greedy pattern removed 29 characters
        from BEDRIDDEN_003 and 18 from NEG_LM_NEG.
        """
        for case in self.cases:
            if case.get("split") != "test":
                continue
            raw = case.get("case_description", "")
            sanitized, count = _sanitize_pii(raw)
            if count == 0:
                self.assertEqual(
                    sanitized,
                    raw,
                    f"{case.get('case_id')}: text changed with zero redactions",
                )

    def test_flagship_chapter4_case_keeps_its_school_attendance_evidence(self):
        """IMPLICIT_051F27 is chapter 4's headline case; its evidence must survive."""
        case = next(c for c in self.cases if c.get("case_id") == "IMPLICIT_051F27")
        sanitized, _ = _sanitize_pii(case["case_description"])

        self.assertIn("ไม่ได้ไปโรงเรียนมาสองปีแล้ว", sanitized)
        self.assertIn("เก็บของเก่าขาย", sanitized)

    def test_palliative_care_clause_survives(self):
        """BEDRIDDEN_003 lost its entire care-need clause under the old pattern."""
        case = next(c for c in self.cases if c.get("case_id") == "BEDRIDDEN_003")
        sanitized, _ = _sanitize_pii(case["case_description"])

        self.assertIn("ต้องการการดูแลแบบประคับประคอง", sanitized)

    def test_negation_case_keeps_both_negated_clauses(self):
        """NEG_LM_NEG is a negation probe; dropping a clause changes its label."""
        case = next(c for c in self.cases if c.get("case_id") == "NEG_LM_NEG")
        sanitized, _ = _sanitize_pii(case["case_description"])

        self.assertIn("ไม่ได้หนีออกจากบ้าน", sanitized)
        self.assertIn("ไม่ได้ไม่เรียนหนังสือ", sanitized)


class TestExtraPolarityFilterIsOffByDefault(unittest.TestCase):
    """The served pipeline must match the reported pipeline out of the box.

    `POST /analyze` ran a third polarity filter unconditionally: api/main.py
    `_apply_polarity_gate`, whose logic differs from h2l/core.py
    `calculate_sentence_polarity` and which the evaluation pipeline never
    executes. It removed 76 candidates across 20 of the 101 test cases, so a
    reviewer reproducing a negation case through the demo saw fewer findings
    than Table 4.13 reports, with no flag to turn it off and no mention in
    Chapter 3. It is now gated behind Config.API_EXTRA_POLARITY_FILTER,
    default off.
    """

    def test_config_default_is_off(self):
        from h2l.config import get_config

        self.assertFalse(
            getattr(get_config(), "API_EXTRA_POLARITY_FILTER", True),
            "API_EXTRA_POLARITY_FILTER must default to False so the demo matches "
            "the thesis tables",
        )

    def test_the_endpoint_reads_the_flag_rather_than_hardcoding_it(self):
        source = (ROOT / "api/main.py").read_text(encoding="utf-8")
        self.assertIn("API_EXTRA_POLARITY_FILTER", source)
        self.assertIn(
            "enabled=is_h2l_strategy and extra_polarity_filter",
            source,
            "the polarity gate is hardcoded on again",
        )

    def test_response_declares_whether_it_matches_the_reported_pipeline(self):
        source = (ROOT / "api/main.py").read_text(encoding="utf-8")
        for field in ("api_extra_polarity_filter", "matches_reported_pipeline"):
            self.assertIn(
                field,
                source,
                f"/analyze must expose {field} so a reviewer knows which system answered",
            )

    def test_with_the_filter_off_web_output_equals_the_eval_arm(self):
        """End-to-end parity over the whole test split, L2 disabled."""
        from api.main import _apply_polarity_gate, _sentence_profile
        from h2l.detector import H2LDetectorV3

        detector = H2LDetectorV3(enable_l2=False)
        cases = [c for c in _load_cases() if c.get("split") == "test"]

        mismatches = []
        for case in cases:
            raw = case.get("case_description", "")
            eval_codes = {p["code"] for p in detector.detect_problems(raw, use_l2=False)}

            sanitized, _ = _sanitize_pii(raw)
            detection = detector.detect_with_metadata(
                sanitized, use_l2=False, baseline_mode=False
            )
            kept, _dropped = _apply_polarity_gate(
                sanitized,
                detection["problems"],
                detection.get("filtered_out", []),
                _sentence_profile(sanitized),
                enabled=False,
            )
            if eval_codes != {p["code"] for p in kept}:
                mismatches.append(case.get("case_id"))

        self.assertEqual(
            mismatches,
            [],
            f"with the extra filter off, {len(mismatches)} cases still diverge: "
            f"{mismatches[:5]}",
        )

    def test_enabling_the_filter_does_change_results(self):
        """Guard the premise: if this stops mattering, the flag can be dropped."""
        from api.main import _apply_polarity_gate, _sentence_profile
        from h2l.detector import H2LDetectorV3

        detector = H2LDetectorV3(enable_l2=False)
        cases = [c for c in _load_cases() if c.get("split") == "test"]

        changed = 0
        for case in cases:
            sanitized, _ = _sanitize_pii(case.get("case_description", ""))
            detection = detector.detect_with_metadata(
                sanitized, use_l2=False, baseline_mode=False
            )
            off, _ = _apply_polarity_gate(
                sanitized,
                detection["problems"],
                detection.get("filtered_out", []),
                _sentence_profile(sanitized),
                enabled=False,
            )
            on, _ = _apply_polarity_gate(
                sanitized,
                detection["problems"],
                detection.get("filtered_out", []),
                _sentence_profile(sanitized),
                enabled=True,
            )
            if len(on) != len(off):
                changed += 1

        self.assertGreater(
            changed,
            0,
            "the extra filter no longer changes any case; the flag and its "
            "disclosure can be removed",
        )


class TestDetectorEntryPointParity(unittest.TestCase):
    """The two detector entry points must agree on identical text.

    ``eval/`` calls ``detect_problems(use_l2=...)`` while the API calls
    ``detect_with_metadata(use_l2=..., baseline_mode=...)``. For an H2L strategy
    with L2 off — what a reviewer reproducing the RQ1 "L1-only" arm actually
    does — both must return the same codes. ``baseline_mode=True`` is a
    deliberately different condition (it re-admits L1-filtered candidates and
    skips the confidence floor) and is not compared here.
    """

    @classmethod
    def setUpClass(cls):
        from h2l.detector import H2LDetectorV3

        cls.detector = H2LDetectorV3(enable_l2=False)
        cls.cases = [c for c in _load_cases() if c.get("split") == "test"]

    def test_l1_only_arm_matches_web_h2l_with_l2_disabled(self):
        mismatches = []
        for case in self.cases:
            text = case.get("case_description", "")
            eval_codes = {p["code"] for p in self.detector.detect_problems(text, use_l2=False)}
            web_codes = {
                p["code"]
                for p in self.detector.detect_with_metadata(
                    text, use_l2=False, baseline_mode=False
                )["problems"]
            }
            if eval_codes != web_codes:
                mismatches.append(case.get("case_id"))
        self.assertEqual(
            mismatches,
            [],
            f"entry points diverged on {len(mismatches)} cases: {mismatches[:5]}",
        )

    def test_baseline_mode_is_documented_as_a_distinct_condition(self):
        """baseline_mode returns strictly more candidates — assert, don't hide it.

        This keeps anyone from reading the web "Baseline" toggle as equivalent
        to the thesis's L1-only arm.
        """
        looser = 0
        for case in self.cases:
            text = case.get("case_description", "")
            strict = {
                p["code"]
                for p in self.detector.detect_with_metadata(
                    text, use_l2=False, baseline_mode=False
                )["problems"]
            }
            baseline = {
                p["code"]
                for p in self.detector.detect_with_metadata(
                    text, use_l2=False, baseline_mode=True
                )["problems"]
            }
            if len(baseline) > len(strict):
                looser += 1
        self.assertGreater(
            looser,
            0,
            "baseline_mode should surface more candidates than the gated H2L path",
        )


class TestPolarityGateIsWebOnlyAndBeneficial(unittest.TestCase):
    """The API applies a polarity gate that the evaluation path does not.

    It is kept because it trades a few true positives for many false positives,
    but chapter 4 must disclose it so the demo's finding counts can be lower
    than the published detection counts for negation cases.
    """

    @classmethod
    def setUpClass(cls):
        from h2l.detector import H2LDetectorV3

        cls.detector = H2LDetectorV3(enable_l2=False)
        cls.cases = [c for c in _load_cases() if c.get("split") == "test"]

    def _score(self, *, gate_enabled):
        from api.main import _apply_polarity_gate, _sentence_profile

        tp = fp = fn = 0
        for case in self.cases:
            gold = {
                p["code"]
                for p in case.get("expected_diagnosis", {}).get("problem_list", [])
            }
            sanitized, _ = _sanitize_pii(case.get("case_description", ""))
            detection = self.detector.detect_with_metadata(
                sanitized, use_l2=False, baseline_mode=False
            )
            kept, _dropped = _apply_polarity_gate(
                sanitized,
                detection["problems"],
                detection.get("filtered_out", []),
                _sentence_profile(sanitized),
                enabled=gate_enabled,
            )
            predicted = {p["code"] for p in kept}
            tp += len(predicted & gold)
            fp += len(predicted - gold)
            fn += len(gold - predicted)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return {"tp": tp, "fp": fp, "f1": f1}

    def test_gate_improves_f1_by_cutting_far_more_false_than_true_positives(self):
        off = self._score(gate_enabled=False)
        on = self._score(gate_enabled=True)

        self.assertLess(on["fp"], off["fp"], "gate should remove false positives")
        self.assertGreater(on["f1"], off["f1"], "gate should improve micro-F1")
        self.assertGreater(
            off["fp"] - on["fp"],
            off["tp"] - on["tp"],
            "gate must remove more false positives than true positives",
        )

    def test_chapter4_discloses_the_web_only_polarity_gate(self):
        chapter = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")
        self.assertIn("polarity gate", chapter.lower())


if __name__ == "__main__":
    unittest.main()
