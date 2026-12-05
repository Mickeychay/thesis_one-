#!/usr/bin/env python3
"""Build 30-test Wilcoxon signed-rank + Holm-Bonferroni JSON for RQ1 ablation CSV."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.derive_latest_retrieval_metrics import holm_adjust

METRICS = ["P@5", "R@5", "F1@5", "nDCG@5", "nDCG@10", "P@10", "R@10", "F1@10", "MAP", "MRR"]
PAIRS = [
    ("No detection", "L1-only detection"),
    ("No detection", "L1+L2 detection"),
    ("L1-only detection", "L1+L2 detection"),
]


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def build_rq1_pairwise_stats(csv_path: Path, output_path: Path) -> dict[str, Any]:
    """Compute two-sided paired Wilcoxon tests with 30-test Holm adjustment."""
    df = pd.read_csv(csv_path)
    pivots = {variant: df[df["variant"] == variant].set_index("case_id") for variant in ("No detection", "L1-only detection", "L1+L2 detection")}
    rows: list[dict[str, Any]] = []
    raw_p_values: list[float] = []

    for ref, cmp in PAIRS:
        df1 = pivots[ref]
        df2 = pivots[cmp]
        for metric in METRICS:
            s1, s2 = df1[metric], df2[metric]
            common = s1.index.intersection(s2.index)
            diff = s1.loc[common].to_numpy(dtype=float) - s2.loc[common].to_numpy(dtype=float)
            nonzero = int(np.count_nonzero(np.abs(diff) > 1e-15))
            if np.allclose(diff, 0.0, equal_nan=True) or nonzero == 0:
                statistic, p_value = 0.0, 1.0
            else:
                res = wilcoxon(diff, zero_method="wilcox", alternative="two-sided", method="auto")
                statistic, p_value = float(res.statistic), float(res.pvalue)
            raw_p_values.append(p_value)
            rows.append({
                "pair": f"{ref} vs {cmp}",
                "reference": ref,
                "comparison": cmp,
                "metric": metric,
                "n_pairs": int(len(common)),
                "n_nonzero": nonzero,
                "mean_diff": float(np.mean(diff)),
                "median_diff": float(np.median(diff)),
                "statistic": statistic,
                "p_value": p_value,
            })

    for row, p_holm in zip(rows, holm_adjust(raw_p_values)):
        row["p_holm"] = float(p_holm)
        row["significant_holm"] = bool(p_holm < 0.05)

    payload: dict[str, Any] = {
        "method": "Wilcoxon signed-rank, two-sided, paired by case_id",
        "correction": "Holm-Bonferroni",
        "family_tests": len(rows),
        "artifact": _display_path(csv_path),
        "results": rows,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "evaluation_results/rq1_current/rq1_results.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json")
    args = parser.parse_args()
    payload = build_rq1_pairwise_stats(args.csv, args.output)
    print(f"Wrote {_display_path(args.output)} ({payload['family_tests']} tests)")


if __name__ == "__main__":
    main()
