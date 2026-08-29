"""Guardrails for the LaTeX tables that go into the manuscript.

A table is a claim. These tests pin the two properties that make the claims
checkable rather than the cosmetics of the output:

1. Numbers come from the run artefacts unchanged, so a table can never disagree
   with the JSON it was built from.
2. Distinctions the results depend on survive rendering — a median is labelled a
   median, and a p-value that did not survive the family-wise correction cannot
   be mistaken for a finding.

Both matter because the earlier version of the configuration table reported a
mean latency of 42.88 s/case for a run whose median was 24.05: the mean was
inflated by host memory pressure, and the table invited the reader to attribute
that to model size.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.report import collect as collect_config  # noqa: E402
from h2l.report import render_latex as render_config_latex  # noqa: E402
from h2l.tables import (  # noqa: E402
    collect_ablation,
    collect_breakdown,
    collect_significance,
    parse_spec,
    render_ablation_latex,
    render_breakdown_latex,
    render_significance_latex,
)


def write_evaluation(tmp_path, name="run_evaluation.json", **overrides):
    payload = {
        "metadata": {"model": "test-model:latest", "split": "test"},
        "arms": {
            "l1": {
                "overall": {
                    "cases": 101,
                    "micro_precision": 0.4573,
                    "micro_recall": 0.4740,
                    "micro_f1": 0.4655,
                    "micro_f2": 0.4705,
                    "macro_f1": 0.4123,
                    "tp": 91,
                    "fp": 108,
                    "fn": 101,
                },
                # Tier sizes and the zero on implicit_reasoning are the real ones:
                # that tier scores 0.0000 on every run measured, which the
                # corpus-level micro-F1 hides because it is 5 of 101 cases.
                "by_complexity": {
                    "simple": {"cases": 35, "micro_f1": 0.5133},
                    "moderate": {"cases": 42, "micro_f1": 0.4971},
                    "complex": {"cases": 19, "micro_f1": 0.4176},
                    "implicit_reasoning": {"cases": 5, "micro_f1": 0.0},
                },
            },
            "h2l": {
                "overall": {
                    "cases": 101,
                    "micro_precision": 0.4020,
                    "micro_recall": 0.5100,
                    "micro_f1": 0.4500,
                    "micro_f2": 0.4840,
                    "macro_f1": 0.4220,
                    "tp": 98,
                    "fp": 146,
                    "fn": 94,
                },
                "by_complexity": {
                    "simple": {"cases": 35, "micro_f1": 0.4885},
                    "moderate": {"cases": 42, "micro_f1": 0.4821},
                    "complex": {"cases": 19, "micro_f1": 0.3958},
                    "implicit_reasoning": {"cases": 5, "micro_f1": 0.0},
                },
            },
        },
        "runtime": {
            "l1_mean_seconds": 0.012,
            # The real contrast from the Typhoon run: a mean dragged up by eight
            # slow cases against a median that describes the other 93.
            "h2l_mean_seconds": 42.88,
            "h2l_median_seconds": 24.05,
            "h2l_p95_seconds": 244.51,
            "l2_failures": 0,
            "l2_degraded": 0,
        },
        "l2_ablation": {
            "l1_only": {
                "label": "L1 alone",
                "micro_f1": 0.4655,
                "micro_f2": 0.4705,
                "delta_micro_f1_vs_l1": 0.0,
            },
            "validation_only": {
                "label": "validation",
                "micro_f1": 0.4817,
                "micro_f2": 0.4802,
                "delta_micro_f1_vs_l1": 0.0162,
            },
            "full": {
                "label": "full",
                "micro_f1": 0.4495,
                "micro_f2": 0.4842,
                "delta_micro_f1_vs_l1": -0.0159,
            },
        },
    }
    payload.update(overrides)
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def write_significance(tmp_path, name="sig.json", significant=True):
    payload = {
        "baseline": "L1 strict",
        "treatment": "L1 + L2 validation",
        "alpha": 0.05,
        "correction": "holm-bonferroni",
        "tests": [
            {
                "name": "paired_bootstrap",
                "metric": "micro_precision",
                "observed_difference": 0.0269,
                "ci_low": 0.0058,
                "ci_high": 0.0528,
                "p_value": 0.008,
                "p_adjusted": 0.0320,
                "significant": significant,
                "n": 101,
            },
            {
                "name": "paired_bootstrap",
                "metric": "micro_f1",
                "observed_difference": 0.0162,
                "ci_low": 0.0038,
                "ci_high": 0.0322,
                "p_value": 0.006,
                "p_adjusted": 0.0300,
                "significant": significant,
                "n": 101,
            },
            {
                # Must be ignored: a different test on a different scale.
                "name": "wilcoxon_signed_rank",
                "metric": "per_case_f1",
                "observed_difference": 0.0179,
                "ci_low": None,
                "ci_high": None,
                "p_value": 0.028,
                "p_adjusted": 0.0831,
                "significant": False,
                "n": 101,
            },
        ],
    }
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class TestLatencyIsReportedAsMedian:
    """The mean invited a memory artefact to be read as a model property."""

    def test_l2_arm_uses_the_median(self, tmp_path):
        path = write_evaluation(tmp_path)
        rows = collect_config([f"H2L={path}:h2l"])
        assert rows[0]["seconds_per_case"] == pytest.approx(24.05)

    def test_l2_arm_does_not_use_the_mean(self, tmp_path):
        """The regression: 42.88 came from 8 of 101 cases under memory pressure."""
        path = write_evaluation(tmp_path)
        rows = collect_config([f"H2L={path}:h2l"])
        assert rows[0]["seconds_per_case"] != pytest.approx(42.88)

    def test_l1_arm_uses_its_mean(self, tmp_path):
        """L1 makes no network call, so it has no tail to guard against."""
        path = write_evaluation(tmp_path)
        rows = collect_config([f"L1={path}:l1"])
        assert rows[0]["seconds_per_case"] == pytest.approx(0.012)

    def test_older_evaluations_without_a_median_fall_back(self, tmp_path):
        """Artefacts predating the median field must still produce a table."""
        path = write_evaluation(
            tmp_path,
            runtime={"l1_mean_seconds": 0.012, "h2l_mean_seconds": 14.36},
        )
        rows = collect_config([f"H2L={path}:h2l"])
        assert rows[0]["seconds_per_case"] == pytest.approx(14.36)

    def test_the_column_says_it_is_a_median(self, tmp_path):
        """An unlabelled number would be read as a mean by default."""
        path = write_evaluation(tmp_path)
        rows = collect_config([f"H2L={path}:h2l"])
        latex = render_config_latex(rows, "caption", "tab:x")
        assert "Med." in latex


class TestReliabilityTravelsWithLatency:
    """A latency figure means little without knowing whether L2 answered."""

    def test_degradation_count_is_carried_into_the_row(self, tmp_path):
        path = write_evaluation(
            tmp_path,
            runtime={
                "l1_mean_seconds": 0.012,
                "h2l_median_seconds": 20.4,
                "l2_failures": 0,
                "l2_degraded": 3,
            },
        )
        rows = collect_config([f"H2L={path}:h2l"])
        assert rows[0]["l2_degraded"] == 3
        assert rows[0]["l2_failures"] == 0

    def test_missing_field_reads_as_zero(self, tmp_path):
        path = write_evaluation(
            tmp_path, runtime={"l1_mean_seconds": 0.012, "h2l_median_seconds": 20.4}
        )
        assert collect_config([f"H2L={path}:h2l"])[0]["l2_degraded"] == 0


class TestConfigTableNumbersComeFromTheArtefact:
    def test_metrics_are_copied_not_recomputed(self, tmp_path):
        path = write_evaluation(tmp_path)
        row = collect_config([f"H2L={path}:h2l"])[0]
        assert row["micro_f1"] == pytest.approx(0.4500)
        assert (row["tp"], row["fp"], row["fn"]) == (98, 146, 94)

    def test_best_value_per_metric_is_bolded(self, tmp_path):
        path = write_evaluation(tmp_path)
        rows = collect_config([f"L1={path}:l1", f"H2L={path}:h2l"])
        latex = render_config_latex(rows, "caption", "tab:x")
        # L1 has the better precision (0.4573), H2L the better recall (0.5100).
        assert r"\textbf{0.457}" in latex
        assert r"\textbf{0.510}" in latex

    def test_fp_is_bolded_when_lowest_not_highest(self, tmp_path):
        """FP and FN are better small; bolding the max would invert the claim."""
        path = write_evaluation(tmp_path)
        rows = collect_config([f"L1={path}:l1", f"H2L={path}:h2l"])
        latex = render_config_latex(rows, "caption", "tab:x")
        assert r"\textbf{108}" in latex
        assert r"\textbf{146}" not in latex


class TestAblationTable:
    def test_rows_are_collected_per_model(self, tmp_path):
        a = write_evaluation(tmp_path, "a_evaluation.json")
        b = write_evaluation(tmp_path, "b_evaluation.json")
        rows = collect_ablation([f"Typhoon 8B={a}", f"Gemma 4B={b}"])
        assert {r["model"] for r in rows} == {"Typhoon 8B", "Gemma 4B"}
        assert len(rows) == 6

    def test_deltas_are_copied_from_the_artefact(self, tmp_path):
        path = write_evaluation(tmp_path)
        rows = collect_ablation([f"Typhoon 8B={path}"])
        by_variant = {r["variant"]: r for r in rows}
        assert by_variant["validation_only"]["delta_f1"] == pytest.approx(0.0162)
        assert by_variant["full"]["delta_f1"] == pytest.approx(-0.0159)

    def test_baseline_row_shows_no_delta(self, tmp_path):
        """A "+0.0000" against itself reads as a measured null, which it is not."""
        path = write_evaluation(tmp_path)
        rows = collect_ablation([f"Typhoon 8B={path}"])
        latex = render_ablation_latex(rows, "caption", "tab:x")
        baseline = [ln for ln in latex.splitlines() if "L1 alone" in ln][0]
        assert "---" in baseline
        assert "+0.0000" not in baseline

    def test_a_run_without_an_ablation_block_is_rejected(self, tmp_path):
        path = write_evaluation(tmp_path, l2_ablation={})
        with pytest.raises(ValueError, match="no 'l2_ablation' block"):
            collect_ablation([f"Typhoon 8B={path}"])

    def test_each_model_is_labelled_in_the_output(self, tmp_path):
        a = write_evaluation(tmp_path, "a_evaluation.json")
        b = write_evaluation(tmp_path, "b_evaluation.json")
        rows = collect_ablation([f"Typhoon 8B={a}", f"Gemma 4B={b}"])
        latex = render_ablation_latex(rows, "caption", "tab:x")
        assert r"\textit{Typhoon 8B}" in latex
        assert r"\textit{Gemma 4B}" in latex


class TestSignificanceTable:
    def test_only_the_bootstrap_tests_are_taken(self, tmp_path):
        """Wilcoxon is on a per-case scale; mixing them would compare unlike Δ."""
        path = write_significance(tmp_path)
        rows = collect_significance([f"+ validation={path}"])
        assert {r["metric"] for r in rows} == {"micro_precision", "micro_f1"}

    def test_adjusted_p_is_reported_not_the_raw_one(self, tmp_path):
        path = write_significance(tmp_path)
        rows = collect_significance([f"+ validation={path}"])
        assert rows[0]["p_adjusted"] == pytest.approx(0.0320)
        assert rows[0]["p_adjusted"] != pytest.approx(0.008)

    def test_confidence_interval_is_rendered(self, tmp_path):
        """Without the CI, "no difference" and "underpowered" print the same p."""
        path = write_significance(tmp_path)
        rows = collect_significance([f"+ validation={path}"])
        latex = render_significance_latex(rows, "caption", "tab:x")
        assert "[+0.0058, +0.0528]" in latex

    def test_significant_and_null_rows_are_marked_differently(self, tmp_path):
        yes = write_significance(tmp_path, "yes.json", significant=True)
        no = write_significance(tmp_path, "no.json", significant=False)
        rows = collect_significance([f"A={yes}", f"B={no}"])
        latex = render_significance_latex(rows, "caption", "tab:x")
        assert r"$\checkmark$" in latex
        assert r"$\times$" in latex

    def test_a_small_p_that_failed_correction_is_not_bolded(self, tmp_path):
        """Bolding p would let an uncorrected value read as a finding."""
        path = write_significance(tmp_path, significant=False)
        rows = collect_significance([f"+ validation={path}"])
        latex = render_significance_latex(rows, "caption", "tab:x")
        assert r"\textbf{0.0320}" not in latex


class TestDifficultyBreakdownTable:
    """The only table where the implicit_reasoning failure is visible.

    That tier scores micro-F1 0.0000 on every run and arm measured, but it is 5
    of 101 cases, so the corpus-level numbers absorb it without a trace. These
    tests pin the properties that keep it visible.
    """

    def test_baseline_is_collected_once_not_per_run(self, tmp_path):
        """L1 makes no LLM call, so repeating it per run would imply four arms."""
        a = write_evaluation(tmp_path, "a_evaluation.json")
        b = write_evaluation(tmp_path, "b_evaluation.json")
        data = collect_breakdown([f"run A={a}", f"run B={b}"])
        assert set(data["baseline"]) == {
            "simple",
            "moderate",
            "complex",
            "implicit_reasoning",
        }
        assert len(data["runs"]) == 2

    def test_tier_sizes_come_from_the_artefact(self, tmp_path):
        path = write_evaluation(tmp_path)
        data = collect_breakdown([f"run={path}"])
        assert data["baseline"]["implicit_reasoning"]["cases"] == 5
        assert data["baseline"]["simple"]["cases"] == 35

    def test_rows_follow_difficulty_order_not_alphabetical(self, tmp_path):
        """The decline is the point; "complex" sorts before "simple"."""
        path = write_evaluation(tmp_path)
        latex = render_breakdown_latex(
            collect_breakdown([f"run={path}"]), "caption", "tab:x"
        )
        body = [ln for ln in latex.splitlines() if " & " in ln and "Difficulty" not in ln]
        order = [ln.split(" & ")[0].strip() for ln in body]
        assert order == ["simple", "moderate", "complex", "implicit reasoning"]

    def test_an_all_zero_tier_is_marked(self, tmp_path):
        """A tier that is zero everywhere is a capability gap, not a low score."""
        path = write_evaluation(tmp_path)
        latex = render_breakdown_latex(
            collect_breakdown([f"run={path}"]), "caption", "tab:x"
        )
        zero_row = [ln for ln in latex.splitlines() if "implicit reasoning" in ln][0]
        assert r"\textbf{0.0000}" in zero_row

    def test_a_nonzero_tier_is_not_marked(self, tmp_path):
        path = write_evaluation(tmp_path)
        latex = render_breakdown_latex(
            collect_breakdown([f"run={path}"]), "caption", "tab:x"
        )
        simple_row = [
            ln for ln in latex.splitlines() if ln.startswith("simple &")
        ][0]
        assert r"\textbf" not in simple_row

    def test_underscores_in_a_tier_name_do_not_break_latex(self, tmp_path):
        """`implicit_reasoning` would fail to compile with a bare underscore."""
        path = write_evaluation(tmp_path)
        latex = render_breakdown_latex(
            collect_breakdown([f"run={path}"]), "caption", "tab:x"
        )
        body = "\n".join(
            ln for ln in latex.splitlines() if ln.endswith(r"\\") and "&" in ln
        )
        assert "implicit_reasoning" not in body

    def test_a_run_without_the_breakdown_is_rejected(self, tmp_path):
        path = write_evaluation(
            tmp_path,
            arms={"h2l": {"overall": {"cases": 101, "micro_f1": 0.45}}},
        )
        with pytest.raises(ValueError, match="no by_complexity"):
            collect_breakdown([f"run={path}"])


class TestSpecParsing:
    def test_label_and_path_are_split_at_the_last_equals(self):
        label, path = parse_spec("H2L = L1 + L2=output/runs/x_evaluation.json")
        assert label == "H2L = L1 + L2"
        assert path == Path("output/runs/x_evaluation.json")

    @pytest.mark.parametrize("spec", ["no-equals.json", "=only-path.json", "label="])
    def test_malformed_specs_are_rejected(self, spec):
        with pytest.raises(ValueError):
            parse_spec(spec)

    def test_latex_specials_in_a_label_are_escaped(self, tmp_path):
        """An unescaped & or _ makes the table fail to compile, not look wrong."""
        path = write_evaluation(tmp_path)
        rows = collect_ablation([f"L1 & L2_v2={path}"])
        latex = render_ablation_latex(rows, "caption", "tab:x")
        assert r"L1 \& L2\_v2" in latex
