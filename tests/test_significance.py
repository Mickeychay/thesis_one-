"""Tests for h2l.significance — paired tests and arm resolution.

Two properties matter here. Arms must resolve to exactly the same code sets the
scores table reports, or a "significant" result would describe a different
system than the table does. And the tests must degenerate honestly when there is
nothing to test, rather than emitting NaN or a p-value backed by a handful of
discordant pairs without saying so.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.evaluate import l2_ablation  # noqa: E402
from h2l.metrics import case_metrics  # noqa: E402
from h2l.significance import (  # noqa: E402
    ABLATION_ARMS,
    ARM_CHOICES,
    TestResult as StatResult,
    _load_arm,
    analyse,
    holm_bonferroni,
    mcnemar_gold_recovery,
    paired_bootstrap,
    wilcoxon_per_case,
)


def record(case_id, gold, l1, problems):
    return {
        "case_id": case_id,
        "gold_codes": gold,
        "l1_codes": l1,
        "h2l_codes": [p["code"] for p in problems],
        "h2l_problems": problems,
    }


@pytest.fixture
def predictions_file(tmp_path):
    rows = [
        record(
            "C1",
            gold=["1001"],
            l1=["1001", "0206"],
            problems=[
                {"code": "1001", "detection_level": "L1-Validated"},
                {"code": "0206", "detection_level": "L1-L2Disagreed"},
                {"code": "F32", "detection_level": "L2"},
            ],
        ),
        record(
            "C2",
            gold=["0101"],
            l1=["0101"],
            problems=[{"code": "0101", "detection_level": "L1"}],
        ),
    ]
    path = tmp_path / "predictions.jsonl"
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8"
    )
    return path


class TestArmResolution:
    def test_stored_and_ablation_arms_are_both_available(self):
        assert {"l1", "h2l"} <= set(ARM_CHOICES)
        assert {"validation_only", "validation_rejections_honoured"} <= set(ARM_CHOICES)

    def test_unknown_arm_is_rejected(self, predictions_file):
        with pytest.raises(ValueError, match="must be"):
            _load_arm(f"{predictions_file}:not_an_arm")

    def test_missing_arm_suffix_is_rejected(self, predictions_file):
        with pytest.raises(ValueError):
            _load_arm(str(predictions_file))

    def test_label_may_contain_an_equals_sign(self, predictions_file):
        label, _, _ = _load_arm(f"H2L = L1 + L2={predictions_file}:h2l")
        assert label == "H2L = L1 + L2"

    def test_label_defaults_to_stem_and_arm(self, predictions_file):
        label, _, _ = _load_arm(f"{predictions_file}:l1")
        assert label == "predictions:l1"

    def test_ablation_arm_matches_the_scores_table(self, predictions_file):
        """A significance arm and its ablation row must be the same codes.

        If these diverge, a significant result would be reported for a
        configuration that never appears in the results table.
        """
        rows = [
            json.loads(line)
            for line in predictions_file.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        ablation = l2_ablation(rows)

        for arm in ABLATION_ARMS:
            _, records, field = _load_arm(f"{predictions_file}:{arm}")
            scored = [
                case_metrics(r.get("gold_codes", []), r.get(field, [])) for r in records
            ]
            assert sum(m["tp"] for m in scored) == ablation[arm]["tp"], arm
            assert sum(m["fp"] for m in scored) == ablation[arm]["fp"], arm


class TestPairedTests:
    def test_bootstrap_ci_excludes_zero_for_a_clear_difference(self):
        worse = [case_metrics(["a"], ["z"]) for _ in range(40)]
        better = [case_metrics(["a"], ["a"]) for _ in range(40)]
        results = {r.metric: r for r in paired_bootstrap(worse, better, resamples=2000)}
        assert results["micro_f1"].observed_difference > 0
        assert results["micro_f1"].ci_low > 0

    def test_bootstrap_is_deterministic_for_a_fixed_seed(self):
        a = [case_metrics(["x"], ["x"]) for _ in range(10)]
        b = [case_metrics(["x"], ["y"]) for _ in range(10)]
        first = paired_bootstrap(a, b, resamples=500, seed=7)
        second = paired_bootstrap(a, b, resamples=500, seed=7)
        assert [r.p_value for r in first] == [r.p_value for r in second]

    def test_bootstrap_p_is_never_exactly_zero(self):
        """A finite resample count cannot justify p = 0."""
        a = [case_metrics(["x"], ["z"]) for _ in range(30)]
        b = [case_metrics(["x"], ["x"]) for _ in range(30)]
        for result in paired_bootstrap(a, b, resamples=1000):
            assert result.p_value > 0

    def test_wilcoxon_reports_identical_arms_without_erroring(self):
        rows = [case_metrics(["a"], ["a"]) for _ in range(10)]
        result = wilcoxon_per_case(rows, rows)
        assert result.p_value == 1.0
        assert result.n_informative == 0
        assert "identical" in result.note

    def test_wilcoxon_reports_the_discordant_pair_count(self):
        """A p-value driven by 2 of 20 pairs must not read as n = 20."""
        base = [case_metrics(["a"], ["a"]) for _ in range(18)]
        base += [case_metrics(["a"], ["z"]), case_metrics(["a"], ["z"])]
        treat = [case_metrics(["a"], ["a"]) for _ in range(20)]
        result = wilcoxon_per_case(base, treat)
        assert result.n == 20
        assert result.n_informative == 2

    def test_mcnemar_counts_only_discordant_gold_codes(self):
        rows = [
            record(
                "C1",
                ["a", "b"],
                ["a"],
                [
                    {"code": "a", "detection_level": "L1"},
                    {"code": "b", "detection_level": "L2"},
                ],
            )
        ]
        result = mcnemar_gold_recovery(rows)
        assert result.detail["recovered_by_both"] == 1
        assert result.detail["recovered_by_h2l_only"] == 1
        assert result.n_informative == 1

    def test_mcnemar_with_no_change_reports_p_one(self):
        rows = [record("C1", ["a"], ["a"], [{"code": "a", "detection_level": "L1"}])]
        result = mcnemar_gold_recovery(rows)
        assert result.p_value == 1.0
        assert "no gold code changed status" in result.note


class TestMultiplicityCorrection:
    def test_holm_is_monotone_and_scales_the_smallest_p_most(self):
        results = [
            StatResult(name="t", metric=f"m{i}", observed_difference=0.0, p_value=p)
            for i, p in enumerate([0.01, 0.02, 0.04])
        ]
        holm_bonferroni(results)
        adjusted = [r.p_adjusted for r in results]
        assert adjusted == sorted(adjusted)
        assert adjusted[0] == pytest.approx(0.03)  # 3 * 0.01

    def test_holm_never_exceeds_one(self):
        results = [
            StatResult(name="t", metric=f"m{i}", observed_difference=0.0, p_value=0.9)
            for i in range(4)
        ]
        holm_bonferroni(results)
        assert all(r.p_adjusted <= 1.0 for r in results)

    def test_step_down_keeps_both_when_holm_rejects_both(self):
        """Holm is step-down, not plain Bonferroni.

        Sorted p = [0.02, 0.03]: 0.02 < 0.05/2 rejects the first, which unlocks
        the second at 0.05/1. Monotonicity then raises the second adjusted value
        to the first's, so both end at 0.04 and both stay significant.
        """
        results = [
            StatResult(name="t", metric="a", observed_difference=0.0, p_value=0.02),
            StatResult(name="t", metric="b", observed_difference=0.0, p_value=0.03),
        ]
        holm_bonferroni(results)
        assert [r.p_adjusted for r in results] == [pytest.approx(0.04)] * 2
        assert all(r.significant for r in results)

    def test_a_large_p_is_not_rescued_by_a_small_one(self):
        results = [
            StatResult(name="t", metric="a", observed_difference=0.0, p_value=0.001),
            StatResult(name="t", metric="b", observed_difference=0.0, p_value=0.60),
        ]
        holm_bonferroni(results)
        assert results[0].significant is True
        assert results[1].significant is False


class TestPairing:
    def test_misaligned_case_ids_are_refused(self):
        a = [record("C1", ["x"], ["x"], [])]
        b = [record("C2", ["x"], ["x"], [])]
        with pytest.raises(ValueError, match="not aligned case-for-case"):
            analyse(a, b, "l1_codes", "l1_codes", "A", "B")

    def test_input_order_does_not_affect_the_result(self):
        rows = [record("C1", ["x"], ["x"], []), record("C2", ["y"], ["z"], [])]
        forward = analyse(rows, rows, "l1_codes", "l1_codes", "A", "B")
        backward = analyse(
            list(reversed(rows)), list(reversed(rows)), "l1_codes", "l1_codes", "A", "B"
        )
        assert forward["n_cases"] == backward["n_cases"] == 2
        assert [t["metric"] for t in forward["tests"]] == [
            t["metric"] for t in backward["tests"]
        ]
