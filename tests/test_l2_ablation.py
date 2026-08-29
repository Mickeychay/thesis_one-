"""Tests for the L2 ablation in h2l.evaluate.

L2 does two separable jobs — validating L1 candidates and proposing implicit
problems — and the headline F1 hides which one moved the number. The ablation
recovers that attribution from a single run by reading each problem's
``detection_level``, so these tests pin the mapping between level and variant.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.evaluate import (  # noqa: E402
    IMPLICIT_LEVELS,
    L2_ABLATION_VARIANTS,
    l2_ablation,
)


def record(case_id, gold, l1, problems):
    return {
        "case_id": case_id,
        "gold_codes": gold,
        "l1_codes": l1,
        "h2l_codes": [p["code"] for p in problems],
        "h2l_problems": problems,
    }


class TestVariantSelection:
    def test_implicit_problems_are_excluded_from_validation_only(self):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    {"code": "0206", "detection_level": "L2"},  # spurious implicit
                ],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_only"]["micro_f1"] == pytest.approx(1.0)
        assert result["full"]["micro_f1"] < 1.0
        assert result["full"]["delta_micro_f1_vs_l1"] < 0

    def test_honouring_rejections_drops_disagreed_candidates(self):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001", "0206"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    # L2 said invalid but the pipeline kept it
                    {"code": "0206", "detection_level": "L1-L2Disagreed"},
                ],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_only"]["micro_precision"] == pytest.approx(0.5)
        assert result["validation_rejections_honoured"]["micro_precision"] == pytest.approx(1.0)

    def test_honouring_rejections_can_also_lose_a_true_positive(self):
        """L2 is not always right: the variant must reflect that honestly."""
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[{"code": "1001", "detection_level": "L1-L2Disagreed"}],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_only"]["micro_recall"] == pytest.approx(1.0)
        assert result["validation_rejections_honoured"]["micro_recall"] == pytest.approx(0.0)

    def test_l1_only_variant_ignores_every_l2_effect(self):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[{"code": "0206", "detection_level": "L2"}],
            )
        ]
        result = l2_ablation(rows)
        assert result["l1_only"]["micro_f1"] == pytest.approx(1.0)
        assert result["l1_only"]["delta_micro_f1_vs_l1"] == pytest.approx(0.0)


class TestImplicitPathwayIsFullySuppressed:
    """L2 stamps implicit proposals with more than one level.

    Naming one and forgetting the other turns a "validation only" arm back into
    a full-L2 arm without any error. That shipped: "L2-NeedsReview" was missing
    from the exclusion set, which reported the validation delta on the discovery
    run as -0.0226 when validation alone was +0.0027.
    """

    @pytest.mark.parametrize("implicit_level", sorted(IMPLICIT_LEVELS))
    def test_every_implicit_level_is_excluded_from_validation_only(self, implicit_level):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    {"code": "0206", "detection_level": implicit_level},
                ],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_only"]["micro_f1"] == pytest.approx(1.0), (
            f"{implicit_level} leaked into the validation-only arm"
        )

    @pytest.mark.parametrize("implicit_level", sorted(IMPLICIT_LEVELS))
    def test_every_implicit_level_is_excluded_when_honouring_rejections(
        self, implicit_level
    ):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    {"code": "0206", "detection_level": implicit_level},
                ],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_rejections_honoured"]["micro_f1"] == pytest.approx(1.0)

    def test_implicit_levels_still_count_in_the_full_arm(self):
        """The full arm reports the system as shipped, implicit included."""
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    {"code": "0206", "detection_level": "L2-NeedsReview"},
                ],
            )
        ]
        assert l2_ablation(rows)["full"]["micro_precision"] == pytest.approx(0.5)


class TestUnadjudicatedVariant:
    """A candidate L2 was asked about but never answered on.

    The detector demotes these rather than dropping them, so the arm that
    suppresses them has to be readable separately.
    """

    @pytest.mark.parametrize(
        "level", ["L1-L2Unadjudicated", "L1-NeedsValidation"]
    )
    def test_unadjudicated_residue_can_be_suppressed(self, level):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001", "0206"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    {"code": "0206", "detection_level": level},
                ],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_only"]["micro_precision"] == pytest.approx(0.5)
        assert result["validation_unadjudicated_dropped"][
            "micro_precision"
        ] == pytest.approx(1.0)

    def test_suppressing_it_can_also_lose_a_true_positive(self):
        """L1 is not always wrong when L2 stays silent; report it honestly."""
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[{"code": "1001", "detection_level": "L1-L2Unadjudicated"}],
            )
        ]
        result = l2_ablation(rows)
        assert result["validation_only"]["micro_recall"] == pytest.approx(1.0)
        assert result["validation_unadjudicated_dropped"][
            "micro_recall"
        ] == pytest.approx(0.0)


class TestAblationShape:
    def test_every_declared_variant_is_reported(self):
        rows = [record("C1", ["1001"], ["1001"], [{"code": "1001", "detection_level": "L1"}])]
        assert set(l2_ablation(rows)) == set(L2_ABLATION_VARIANTS)

    def test_each_variant_carries_a_human_readable_label(self):
        rows = [record("C1", ["1001"], ["1001"], [{"code": "1001", "detection_level": "L1"}])]
        for value in l2_ablation(rows).values():
            assert value["label"] and isinstance(value["label"], str)

    def test_delta_is_measured_against_the_l1_only_variant(self):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[
                    {"code": "1001", "detection_level": "L1-Validated"},
                    {"code": "0206", "detection_level": "L2"},
                ],
            )
        ]
        result = l2_ablation(rows)
        baseline = result["l1_only"]["micro_f1"]
        for value in result.values():
            assert value["delta_micro_f1_vs_l1"] == pytest.approx(
                value["micro_f1"] - baseline
            )

    def test_problems_without_a_code_are_skipped(self):
        rows = [
            record(
                "C1",
                gold=["1001"],
                l1=["1001"],
                problems=[
                    {"code": "1001", "detection_level": "L1"},
                    {"code": None, "detection_level": "L1"},
                ],
            )
        ]
        assert l2_ablation(rows)["validation_only"]["micro_f1"] == pytest.approx(1.0)
