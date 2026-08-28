"""Paired significance testing for the L1 vs L1+L2 comparison.

Three complementary tests, because no single one answers the whole question:

``bootstrap``
    Case-level resampling of the **corpus (micro) metrics**. Micro-F1 is a ratio
    of pooled counts, not a mean of per-case scores, so a test that averages
    per-case values does not apply to it. This is the primary analysis.

``wilcoxon``
    Signed-rank test on **per-case F1**, the case-level (macro) view. Reports
    the number of discordant pairs, since a tiny p-value driven by a handful of
    non-zero differences is a much weaker claim than the sample size suggests.

``mcnemar``
    Exact paired binary test on **gold-code recovery**: for every gold code,
    did each arm find it? This isolates recall changes from precision changes.

Every p-value is reported both raw and Holm–Bonferroni adjusted within its
family, so the multiplicity of metrics tested is accounted for.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.evaluate import L2_ABLATION_VARIANTS  # noqa: E402
from h2l.metrics import case_metrics, match_codes  # noqa: E402

BOOTSTRAP_RESAMPLES = 10_000
RANDOM_SEED = 20260828
ALPHA = 0.05


@dataclass
class TestResult:
    name: str
    metric: str
    observed_difference: float
    p_value: Optional[float]
    effect_size: Optional[float] = None
    effect_size_name: str = ""
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    n: int = 0
    n_informative: int = 0
    p_adjusted: Optional[float] = None
    significant: Optional[bool] = None
    note: str = ""
    detail: Dict[str, object] = field(default_factory=dict)


def _micro_f1(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def _counts_array(per_case: Sequence[Mapping[str, object]]) -> np.ndarray:
    """(n, 3) array of per-case tp/fp/fn so resampling is a plain row selection."""
    return np.asarray(
        [[int(r["tp"]), int(r["fp"]), int(r["fn"])] for r in per_case], dtype=np.int64
    )


def paired_bootstrap(
    l1_per_case: Sequence[Mapping[str, object]],
    h2l_per_case: Sequence[Mapping[str, object]],
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = RANDOM_SEED,
) -> List[TestResult]:
    """Bootstrap the corpus-metric differences by resampling cases with replacement.

    Both arms are indexed by the *same* resampled case ids on every iteration,
    which preserves the pairing and removes between-case variance from the
    comparison.
    """
    a = _counts_array(l1_per_case)
    b = _counts_array(h2l_per_case)
    n = len(a)
    if n == 0:
        return []

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(resamples, n))

    # Sum tp/fp/fn over each resample for both arms at once.
    a_sums = a[idx].sum(axis=1)  # (resamples, 3)
    b_sums = b[idx].sum(axis=1)

    def micro(sums: np.ndarray) -> np.ndarray:
        tp, fp, fn = sums[:, 0], sums[:, 1], sums[:, 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            precision = np.where(tp + fp > 0, tp / (tp + fp), 0.0)
            recall = np.where(tp + fn > 0, tp / (tp + fn), 0.0)
            denom = precision + recall
            f1 = np.where(denom > 0, 2 * precision * recall / denom, 0.0)
        return np.stack([precision, recall, f1], axis=1)

    boot_diff = micro(b_sums) - micro(a_sums)
    observed = np.asarray(_micro_f1(*b.sum(axis=0))) - np.asarray(_micro_f1(*a.sum(axis=0)))

    results = []
    for i, metric in enumerate(("micro_precision", "micro_recall", "micro_f1")):
        column = boot_diff[:, i]
        low, high = np.percentile(column, [2.5, 97.5])
        # Two-sided percentile-bootstrap p, with the +1 correction so a p of
        # exactly zero is never reported from a finite number of resamples.
        n_le = int(np.sum(column <= 0))
        n_ge = int(np.sum(column >= 0))
        p = min(1.0, 2 * min((n_le + 1) / (resamples + 1), (n_ge + 1) / (resamples + 1)))
        results.append(
            TestResult(
                name="paired_bootstrap",
                metric=metric,
                observed_difference=float(observed[i]),
                p_value=float(p),
                ci_low=float(low),
                ci_high=float(high),
                n=n,
                n_informative=n,
                detail={"resamples": resamples, "seed": seed},
                note=(
                    "95% CI excludes zero"
                    if (low > 0 or high < 0)
                    else "95% CI includes zero"
                ),
            )
        )
    return results


def wilcoxon_per_case(
    l1_per_case: Sequence[Mapping[str, object]],
    h2l_per_case: Sequence[Mapping[str, object]],
    metric: str = "f1",
) -> TestResult:
    """Signed-rank test on per-case scores, with matched-pairs rank-biserial r."""
    a = np.asarray([float(r[metric]) for r in l1_per_case])
    b = np.asarray([float(r[metric]) for r in h2l_per_case])
    diff = b - a
    nonzero = diff[diff != 0]

    base = TestResult(
        name="wilcoxon_signed_rank",
        metric=f"per_case_{metric}",
        observed_difference=float(diff.mean()) if diff.size else 0.0,
        p_value=None,
        n=int(diff.size),
        n_informative=int(nonzero.size),
        effect_size_name="rank_biserial",
    )

    if nonzero.size == 0:
        base.note = (
            "identical in every case — the arms produced the same per-case score, "
            "so no test is applicable"
        )
        base.p_value = 1.0
        base.effect_size = 0.0
        return base

    statistic, p_value = stats.wilcoxon(b, a, zero_method="wilcox", alternative="two-sided")

    # Matched-pairs rank-biserial correlation: (W+ - W-) / (W+ + W-).
    ranks = stats.rankdata(np.abs(nonzero))
    w_plus = float(ranks[nonzero > 0].sum())
    w_minus = float(ranks[nonzero < 0].sum())
    total = w_plus + w_minus
    base.effect_size = float((w_plus - w_minus) / total) if total else 0.0
    base.p_value = float(p_value)
    base.detail = {
        "statistic": float(statistic),
        "improved_cases": int((diff > 0).sum()),
        "worsened_cases": int((diff < 0).sum()),
        "unchanged_cases": int((diff == 0).sum()),
    }
    base.note = (
        f"only {nonzero.size} of {diff.size} cases differ between arms; "
        "the effective sample size for this test is the discordant pairs"
    )
    return base


def mcnemar_gold_recovery(
    records: Sequence[Mapping],
    baseline_field: str = "l1_codes",
    treatment_field: str = "h2l_codes",
) -> TestResult:
    """Exact McNemar test over individual gold codes: recovered by which arm?"""
    both = l1_only = h2l_only = neither = 0
    for record in records:
        gold = [str(c) for c in record.get("gold_codes", [])]
        if not gold:
            continue
        l1_hit = {g for g, _ in match_codes(gold, record.get(baseline_field, [])).matched}
        h2l_hit = {g for g, _ in match_codes(gold, record.get(treatment_field, [])).matched}
        for code in gold:
            in_l1, in_h2l = code in l1_hit, code in h2l_hit
            if in_l1 and in_h2l:
                both += 1
            elif in_l1:
                l1_only += 1
            elif in_h2l:
                h2l_only += 1
            else:
                neither += 1

    discordant = l1_only + h2l_only
    total = both + l1_only + h2l_only + neither
    result = TestResult(
        name="mcnemar_exact",
        metric="gold_code_recovery",
        observed_difference=float(h2l_only - l1_only),
        p_value=None,
        n=total,
        n_informative=discordant,
        effect_size_name="odds_ratio",
        detail={
            "recovered_by_both": both,
            "recovered_by_l1_only": l1_only,
            "recovered_by_h2l_only": h2l_only,
            "recovered_by_neither": neither,
        },
    )
    if discordant == 0:
        result.p_value = 1.0
        result.note = "no gold code changed status between arms"
        return result

    # Exact binomial on the discordant pairs is McNemar's exact test.
    test = stats.binomtest(h2l_only, discordant, 0.5, alternative="two-sided")
    result.p_value = float(test.pvalue)
    result.effect_size = float(h2l_only / l1_only) if l1_only else float("inf")
    result.note = (
        f"{h2l_only} gold code(s) recovered only by the treatment arm vs "
        f"{l1_only} only by the baseline, "
        f"out of {total} gold codes"
    )
    return result


def holm_bonferroni(results: Sequence[TestResult], alpha: float = ALPHA) -> None:
    """Annotate results in place with Holm-adjusted p-values and decisions."""
    testable = [r for r in results if r.p_value is not None]
    order = sorted(range(len(testable)), key=lambda i: testable[i].p_value)
    m = len(testable)
    running_max = 0.0
    for rank, i in enumerate(order):
        adjusted = min(1.0, (m - rank) * testable[i].p_value)
        # Holm adjusted p-values must be monotone non-decreasing.
        running_max = max(running_max, adjusted)
        testable[i].p_adjusted = running_max
        testable[i].significant = running_max < alpha


def analyse(
    baseline_records: Sequence[Mapping],
    treatment_records: Sequence[Mapping],
    baseline_field: str,
    treatment_field: str,
    baseline_label: str,
    treatment_label: str,
) -> Dict[str, object]:
    """Compare two arms case-for-case.

    The arms may come from one prediction file (L1 vs L1+L2 of the same run) or
    from two files (different configurations scored on the same split). Either
    way the case ids must line up exactly, otherwise the comparison is not
    paired and none of these tests are valid.
    """
    baseline = sorted(baseline_records, key=lambda r: r.get("case_id", ""))
    treatment = sorted(treatment_records, key=lambda r: r.get("case_id", ""))

    baseline_ids = [r.get("case_id") for r in baseline]
    treatment_ids = [r.get("case_id") for r in treatment]
    if baseline_ids != treatment_ids:
        missing = set(baseline_ids) ^ set(treatment_ids)
        raise ValueError(
            "Arms are not aligned case-for-case; cannot run paired tests. "
            f"{len(missing)} case id(s) differ, e.g. {sorted(missing)[:5]}"
        )

    baseline_cases = [
        case_metrics(r.get("gold_codes", []), r.get(baseline_field, [])) for r in baseline
    ]
    treatment_cases = [
        case_metrics(r.get("gold_codes", []), r.get(treatment_field, []))
        for r in treatment
    ]

    # McNemar needs both arms' codes on one record.
    merged = [
        {
            "case_id": b.get("case_id"),
            "gold_codes": b.get("gold_codes", []),
            "_baseline": b.get(baseline_field, []),
            "_treatment": t.get(treatment_field, []),
        }
        for b, t in zip(baseline, treatment)
    ]

    results: List[TestResult] = []
    results.extend(paired_bootstrap(baseline_cases, treatment_cases))
    results.append(wilcoxon_per_case(baseline_cases, treatment_cases, "f1"))
    results.append(mcnemar_gold_recovery(merged, "_baseline", "_treatment"))
    holm_bonferroni(results)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "alpha": ALPHA,
        "correction": "holm-bonferroni",
        "baseline": baseline_label,
        "treatment": treatment_label,
        "n_cases": len(baseline),
        "tests": [asdict(r) for r in results],
    }


def render(analysis: Mapping[str, object]) -> str:
    lines = ["=" * 84]
    lines.append(
        f"Paired significance — {analysis['treatment']} vs {analysis['baseline']}\n"
        f"n={analysis['n_cases']} cases, alpha={analysis['alpha']}, "
        f"correction={analysis['correction']}"
    )
    lines.append("=" * 84)
    lines.append(
        f"{'test':<22}{'metric':<20}{'Δ':>9}{'95% CI':>20}{'p':>10}{'p_holm':>10}  sig"
    )
    lines.append("-" * 84)
    for test in analysis["tests"]:
        ci = (
            f"[{test['ci_low']:+.4f},{test['ci_high']:+.4f}]"
            if test["ci_low"] is not None
            else "-"
        )
        p = f"{test['p_value']:.5f}" if test["p_value"] is not None else "-"
        pa = f"{test['p_adjusted']:.5f}" if test["p_adjusted"] is not None else "-"
        sig = "yes" if test["significant"] else "no"
        lines.append(
            f"{test['name']:<22}{test['metric']:<20}"
            f"{test['observed_difference']:>+9.4f}{ci:>20}{p:>10}{pa:>10}  {sig}"
        )
    lines.append("")
    for test in analysis["tests"]:
        if test["note"]:
            lines.append(f"  · {test['metric']}: {test['note']}")
        if test["effect_size"] is not None:
            lines.append(
                f"    {test['effect_size_name']} = {test['effect_size']:.4f}"
                f"  (informative n = {test['n_informative']})"
            )
    return "\n".join(lines)


# Stored arms map straight onto a field; ablation arms are derived on load from
# each problem's detection_level. The variant definitions are imported from
# h2l.evaluate so a variant means exactly the same thing in the scores table and
# in the significance test — otherwise the two could silently disagree.
ARM_FIELDS = {"l1": "l1_codes", "h2l": "h2l_codes"}
ABLATION_ARMS = {
    key: levels
    for key, (_, levels) in L2_ABLATION_VARIANTS.items()
    if key not in {"l1_only", "full"}
}
ARM_CHOICES = sorted({*ARM_FIELDS, *ABLATION_ARMS})


def _materialise_ablation_arm(records: Sequence[Mapping], arm: str) -> str:
    """Write an ablation variant's codes onto each record and return its field.

    ``analyse`` reads one field name per arm, so deriving the variant here keeps
    the statistics layer unaware of how any given arm was constructed.
    """
    excluded = ABLATION_ARMS[arm]
    field = f"_arm_{arm}"
    for record in records:
        record[field] = [
            p["code"]
            for p in record.get("h2l_problems", [])
            if p.get("detection_level") not in excluded and p.get("code")
        ]
    return field


def _load_arm(spec: str) -> tuple:
    """Parse ``label=path/to/predictions.jsonl:arm`` into its parts."""
    if "=" in spec:
        label, _, remainder = spec.rpartition("=")
    else:
        label, remainder = "", spec
    path_text, _, arm = remainder.rpartition(":")
    if not path_text or arm not in ARM_CHOICES:
        raise ValueError(
            f"{spec!r} must be [label=]path/to/predictions.jsonl:ARM "
            f"where ARM is one of {ARM_CHOICES} (got {arm!r})"
        )
    path = Path(path_text)
    records = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    field = (
        ARM_FIELDS[arm]
        if arm in ARM_FIELDS
        else _materialise_ablation_arm(records, arm)
    )
    return (label or f"{path.stem}:{arm}", records, field)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--baseline",
        required=True,
        help="[label=]predictions.jsonl:ARM — the reference arm",
    )
    parser.add_argument(
        "--treatment",
        required=True,
        help="[label=]predictions.jsonl:ARM — the arm being tested",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    base_label, base_records, base_field = _load_arm(args.baseline)
    treat_label, treat_records, treat_field = _load_arm(args.treatment)

    analysis = analyse(
        baseline_records=base_records,
        treatment_records=treat_records,
        baseline_field=base_field,
        treatment_field=treat_field,
        baseline_label=base_label,
        treatment_label=treat_label,
    )
    print(render(analysis))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nsignificance written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
