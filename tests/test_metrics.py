"""Tests for h2l.metrics — the single source of truth for detection scoring."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from h2l.metrics import (  # noqa: E402
    aggregate_metrics,
    case_metrics,
    expected_codes,
    fbeta,
    match_codes,
)


class TestNotationAwareMatching:
    def test_exact_codes_match(self):
        result = match_codes(["1001", "1002"], ["1002", "1001"])
        assert (result.tp, result.fp, result.fn) == (2, 0, 0)

    def test_child_code_matches_parent_gold(self):
        result = match_codes(["F32"], ["F32.1"])
        assert (result.tp, result.fp, result.fn) == (1, 0, 0)

    def test_code_inside_icd_range_matches(self):
        result = match_codes(["X60-X84"], ["X60"])
        assert (result.tp, result.fp, result.fn) == (1, 0, 0)

    def test_unrelated_codes_do_not_match(self):
        result = match_codes(["1001"], ["0206"])
        assert (result.tp, result.fp, result.fn) == (0, 1, 1)

    def test_one_prediction_claims_at_most_one_gold(self):
        """A parent code must not be credited for every child it subsumes."""
        result = match_codes(["T74", "T74.1", "T74.2"], ["T74"])
        assert result.tp == 1
        assert result.fn == 2
        assert result.fp == 0

    def test_exact_pair_is_never_sacrificed_to_a_looser_one(self):
        """F32 is compatible with both golds, but F32.1 has an exact partner."""
        result = match_codes(["F32", "F32.1"], ["F32.1", "F32"])
        assert (result.tp, result.fp, result.fn) == (2, 0, 0)

    def test_maximum_matching_beats_greedy_ordering(self):
        """Greedy pairing on sorted order would waste F32 on F32.1 and score 1 TP."""
        result = match_codes(["F32", "F33"], ["F32.1", "F32"])
        assert result.tp == 1, "F33 has no compatible prediction"
        assert result.fn == 1
        assert result.fp == 1

    def test_matching_is_symmetric_under_input_order(self):
        a = match_codes(["F32", "F32.1", "1001"], ["1001", "F32", "F32.1"])
        b = match_codes(["1001", "F32.1", "F32"], ["F32.1", "1001", "F32"])
        assert (a.tp, a.fp, a.fn) == (b.tp, b.fp, b.fn)

    def test_duplicate_inputs_are_collapsed(self):
        result = match_codes(["1001", "1001"], ["1001", "1001"])
        assert (result.tp, result.fp, result.fn) == (1, 0, 0)

    def test_blank_codes_are_ignored(self):
        result = match_codes(["1001", "", None], ["1001"])
        assert (result.tp, result.fp, result.fn) == (1, 0, 0)


class TestCaseMetrics:
    def test_perfect_prediction(self):
        m = case_metrics(["1001"], ["1001"])
        assert m["precision"] == m["recall"] == m["f1"] == 1.0
        assert m["exact_match"] == 1.0

    def test_empty_gold_and_empty_prediction_is_a_perfect_call(self):
        m = case_metrics([], [])
        assert m["exact_match"] == 1.0
        assert m["jaccard"] == 1.0
        assert (m["tp"], m["fp"], m["fn"]) == (0, 0, 0)

    def test_empty_gold_with_prediction_is_all_false_positive(self):
        m = case_metrics([], ["1001"])
        assert (m["tp"], m["fp"], m["fn"]) == (0, 1, 0)
        assert m["precision"] == 0.0
        assert m["exact_match"] == 0.0

    def test_missed_and_spurious_are_reported(self):
        m = case_metrics(["1001", "1002"], ["1002", "0101"])
        assert m["missed"] == ["1001"]
        assert m["spurious"] == ["0101"]

    def test_f1_is_harmonic_mean(self):
        m = case_metrics(["a", "b", "c", "d"], ["a", "b", "x"])
        assert m["precision"] == pytest.approx(2 / 3)
        assert m["recall"] == pytest.approx(0.5)
        assert m["f1"] == pytest.approx(2 * (2 / 3) * 0.5 / ((2 / 3) + 0.5))


class TestAggregation:
    def test_micro_pools_counts_while_macro_averages_cases(self):
        many = [f"c{i}" for i in range(10)]
        records = [
            case_metrics(many, many),    # 10 TP in one case, F1 = 1.0
            case_metrics(["b"], ["z"]),  # 0 TP in one case, F1 = 0.0
        ]
        agg = aggregate_metrics(records)
        # The problem-rich perfect case dominates micro but not macro, which
        # weights the two cases equally.
        assert agg["micro_f1"] == pytest.approx(10 / 11)
        assert agg["macro_f1"] == pytest.approx(0.5)
        assert agg["micro_f1"] > agg["macro_f1"]

    def test_empty_input_is_handled(self):
        assert aggregate_metrics([]) == {"cases": 0}

    def test_totals_are_consistent(self):
        records = [case_metrics(["a", "b"], ["a"]), case_metrics(["c"], ["c", "d"])]
        agg = aggregate_metrics(records)
        assert agg["gold_total"] == agg["tp"] + agg["fn"] == 3
        assert agg["predicted_total"] == agg["tp"] + agg["fp"] == 3


class TestExpectedCodes:
    def test_reads_expected_diagnosis_problem_list(self):
        case = {"expected_diagnosis": {"problem_list": [{"code": "1001"}, {"code": "F32"}]}}
        assert expected_codes(case) == ["1001", "F32"]

    def test_falls_back_to_flat_problem_list(self):
        assert expected_codes({"problem_list": [{"code": "1001"}]}) == ["1001"]

    def test_deduplicates_preserving_order(self):
        case = {"problem_list": [{"code": "b"}, {"code": "a"}, {"code": "b"}]}
        assert expected_codes(case) == ["b", "a"]

    def test_missing_diagnosis_yields_empty_list(self):
        assert expected_codes({"case_id": "X"}) == []


def test_agrees_with_the_established_compare_l2_models_implementation():
    """Guard against silent divergence from the numbers already in the thesis.

    ``scripts/compare_l2_models._set_metrics`` produced the published L1
    baseline. The new module must reproduce it, except where maximum matching
    is legitimately more generous than that greedy implementation.
    """
    compare = pytest.importorskip("compare_l2_models")

    fixtures = [
        (["F32"], ["F32.1"]),
        (["X60-X84"], ["X60"]),
        (["F32", "F32.1"], ["F32"]),
        (["1001", "1002"], ["1002", "1001"]),
        ([], []),
        ([], ["0101"]),
        (["0101"], []),
        (["T74", "T74.1", "T74.2"], ["T74"]),
        (["1001", "0206", "F32"], ["1001", "X60"]),
    ]
    for gold, predicted in fixtures:
        new = case_metrics(gold, predicted)
        old = compare._set_metrics(gold, predicted)
        assert new["tp"] >= old["tp"], (gold, predicted)
        assert (new["tp"], new["fp"], new["fn"]) == (old["tp"], old["fp"], old["fn"]), (
            gold,
            predicted,
        )


class TestFBeta:
    def test_beta_one_equals_f1(self):
        assert fbeta(0.4, 0.6, beta=1.0) == pytest.approx(2 * 0.4 * 0.6 / 1.0)

    def test_beta_two_weights_recall_more(self):
        """Same P/R pair, swapped: F2 prefers the higher-recall system."""
        high_recall = fbeta(0.3, 0.7, beta=2.0)
        high_precision = fbeta(0.7, 0.3, beta=2.0)
        assert high_recall > high_precision

    def test_zero_denominator_is_zero_not_an_error(self):
        assert fbeta(0.0, 0.0, beta=2.0) == 0.0

    def test_matches_the_closed_form(self):
        p, r = 0.457, 0.474
        assert fbeta(p, r, 2.0) == pytest.approx(5 * p * r / (4 * p + r))

    def test_aggregate_exposes_both_micro_and_macro_f2(self):
        agg = aggregate_metrics([case_metrics(["a", "b"], ["a"])])
        assert "micro_f2" in agg and "macro_f2" in agg
        assert agg["micro_f2"] == pytest.approx(fbeta(1.0, 0.5, 2.0))
