#!/usr/bin/env python3
"""Build Chapter 4 retrieval tables (4.6/4.7/4.8) from a real evaluation run.

Reads the per-case output of ``eval/evaluate_h2l_proper.py`` and emits paired
statistics for each (baseline, H2L) arm. Nothing here invents numbers: every
value is computed from the per-case metrics in the source artifact, and the
artifact's own provenance hashes are copied into the output so a table can
always be traced back to the run that produced it.

Pairs are matched on ``case_id`` rather than list position, because a strategy
that errors on a case would otherwise silently shift every later comparison.

Usage:
    python scripts/build_ch4_retrieval_tables.py \
        --source evaluation_results/proper_eval_latest_cases.json \
        --output evaluation_results/ch4_retrieval_tables.json
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]

# (baseline, h2l) arms. Each H2L arm wraps exactly the baseline it is paired
# with, so the difference isolates the H2L scoring layer.
PAIRS = [
    ("bm25_only", "h2l-bm25"),
    ("naive_rag", "h2l-naive_rag"),
    ("hyde", "h2l-hyde"),
    ("basic", "h2l-hybrid"),
]

REPORT_METRICS = ["nDCG@5", "nDCG@10", "nDCG@15", "MAP", "MRR", "P@5", "R@5", "F1@5", "P@15", "R@15", "F1@15"]
SIGNIFICANCE_METRICS = ["nDCG@5", "nDCG@10", "MAP", "MRR"]
TIE_ATOL = 1e-9


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm-Bonferroni step-down adjustment, preserving input order."""
    if not p_values:
        return []
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, idx in enumerate(order):
        scaled = (len(p_values) - rank) * p_values[idx]
        running = max(running, min(scaled, 1.0))
        adjusted[idx] = running
    return adjusted


def rank_biserial(deltas: np.ndarray) -> float | None:
    """Wilcoxon effect size: (W+ - W-) / (W+ + W-) over non-zero deltas."""
    nonzero = deltas[np.abs(deltas) > TIE_ATOL]
    if nonzero.size == 0:
        return None
    from scipy.stats import rankdata

    ranks = rankdata(np.abs(nonzero))
    w_pos = float(ranks[nonzero > 0].sum())
    w_neg = float(ranks[nonzero < 0].sum())
    total = w_pos + w_neg
    return None if total == 0 else (w_pos - w_neg) / total


def load_per_case(source: Path) -> tuple[dict[str, Any], dict[str, dict[str, dict]]]:
    """Return (metadata, {strategy: {case_id: metrics}}) from the run artifact."""
    with source.open(encoding="utf-8") as fh:
        payload = json.load(fh)

    metadata = payload.get("metadata", {})
    per_strategy = payload.get("per_strategy")
    if not isinstance(per_strategy, dict):
        raise SystemExit(f"{source} has no per_strategy block")

    indexed: dict[str, dict[str, dict]] = {}
    for strategy, cases in per_strategy.items():
        by_case: dict[str, dict] = {}
        for case in cases:
            case_id = case.get("case_id")
            metrics = case.get("metrics") or {}
            if not case_id:
                continue
            if case_id in by_case:
                raise SystemExit(
                    f"Duplicate case_id {case_id!r} in strategy {strategy!r}; "
                    "cannot pair unambiguously"
                )
            by_case[case_id] = metrics
        indexed[strategy] = by_case
    return metadata, indexed


def summarise_pair(
    baseline_name: str,
    h2l_name: str,
    baseline: dict[str, dict],
    h2l: dict[str, dict],
) -> dict[str, Any]:
    """Compute paired metrics for one (baseline, H2L) arm."""
    shared = sorted(set(baseline) & set(h2l))
    if not shared:
        raise SystemExit(f"No shared cases between {baseline_name} and {h2l_name}")

    result: dict[str, Any] = {
        "baseline": baseline_name,
        "h2l": h2l_name,
        "n_paired_cases": len(shared),
        "cases_only_in_baseline": sorted(set(baseline) - set(h2l)),
        "cases_only_in_h2l": sorted(set(h2l) - set(baseline)),
        "metrics": {},
        "win_tie_loss": {},
    }

    for metric in REPORT_METRICS:
        b = np.array([baseline[c].get(metric, np.nan) for c in shared], dtype=float)
        h = np.array([h2l[c].get(metric, np.nan) for c in shared], dtype=float)
        valid = ~(np.isnan(b) | np.isnan(h))
        if valid.sum() == 0:
            continue
        b, h = b[valid], h[valid]
        delta = h - b
        entry = {
            "baseline_mean": float(b.mean()),
            "h2l_mean": float(h.mean()),
            "delta_mean": float(delta.mean()),
            "n": int(valid.sum()),
        }
        if b.mean() != 0:
            entry["delta_pct"] = float(delta.mean() / b.mean() * 100.0)
        result["metrics"][metric] = entry

        wins = int((delta > TIE_ATOL).sum())
        losses = int((delta < -TIE_ATOL).sum())
        ties = int(entry["n"] - wins - losses)
        result["win_tie_loss"][metric] = {
            "win": wins,
            "tie": ties,
            "loss": losses,
            "win_rate_pct": float(wins / entry["n"] * 100.0),
        }
    return result


def add_significance(pairs: list[dict[str, Any]], indexed) -> None:
    """Attach Wilcoxon results, Holm-corrected across the whole pair × metric family.

    The correction family spans every comparison reported in the chapter, not
    each metric separately: reporting four arms × four metrics as sixteen
    independent tests would understate the multiple-comparison burden.
    """
    tests: list[tuple[dict, str, float]] = []
    for pair in pairs:
        base = indexed[pair["baseline"]]
        h2l = indexed[pair["h2l"]]
        shared = sorted(set(base) & set(h2l))
        pair["significance"] = {}
        for metric in SIGNIFICANCE_METRICS:
            b = np.array([base[c].get(metric, np.nan) for c in shared], dtype=float)
            h = np.array([h2l[c].get(metric, np.nan) for c in shared], dtype=float)
            valid = ~(np.isnan(b) | np.isnan(h))
            delta = (h - b)[valid]
            entry: dict[str, Any] = {
                "n": int(valid.sum()),
                "n_nonzero_deltas": int((np.abs(delta) > TIE_ATOL).sum()),
                "effect_size_rank_biserial": rank_biserial(delta),
            }
            if entry["n_nonzero_deltas"] == 0:
                # Wilcoxon is undefined with no non-zero differences; record the
                # degenerate case instead of emitting a misleading p-value.
                entry["raw_p"] = None
                entry["note"] = "all paired differences are zero; test undefined"
                pair["significance"][metric] = entry
                continue
            statistic, raw_p = wilcoxon(
                delta, alternative="two-sided", zero_method="wilcox"
            )
            entry["wilcoxon_statistic"] = float(statistic)
            entry["raw_p"] = float(raw_p)
            pair["significance"][metric] = entry
            tests.append((entry, metric, float(raw_p)))

    adjusted = holm_adjust([t[2] for t in tests])
    for (entry, _metric, _raw), holm_p in zip(tests, adjusted):
        entry["holm_p"] = float(holm_p)
        entry["holm_family_size"] = len(tests)
        entry["significant_at_0.05"] = bool(holm_p < 0.05)


def render_markdown(payload: dict[str, Any]) -> str:
    """Render tables 4.6-4.8 as Thai-language markdown for the chapter."""
    meta = payload["source_metadata"]
    pairs = payload["pairs"]
    n = pairs[0]["n_paired_cases"] if pairs else 0
    lines: list[str] = []

    has_ndcg15 = bool(pairs) and all("nDCG@15" in pair["metrics"] for pair in pairs)
    cols = ["nDCG@5", "nDCG@10", *(["nDCG@15"] if has_ndcg15 else []), "MAP", "MRR"]
    lines.append(f"**ตารางที่ 4.6: Retrieval Performance — H2L vs Baseline (n = {n} เคส)**")
    lines.append("")
    lines.append("| System | " + " | ".join(cols) + " |")
    lines.append("|:---|" + "---:|" * len(cols))
    for pair in pairs:
        m = pair["metrics"]
        lines.append(
            f"| **{pair['baseline']}** | "
            + " | ".join(f"{m[c]['baseline_mean']:.4f}" for c in cols)
            + " |"
        )
        lines.append(
            f"| **{pair['h2l']}** | "
            + " | ".join(f"**{m[c]['h2l_mean']:.4f}**" for c in cols)
            + " |"
        )
        deltas = []
        for c in cols:
            pct = m[c].get("delta_pct")
            deltas.append("—" if pct is None else f"{pct:+.1f}%")
        lines.append("| **Δ (change)** | " + " | ".join(deltas) + " |")
        lines.append("| " + " | ".join("" for _ in cols) + " |")

    lines.append("")
    lines.append(
        "**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (two-sided, Holm-corrected)**"
    )
    lines.append("")
    lines.append(
        "| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |"
    )
    lines.append("|:---|:---|---:|---:|---:|:---|")
    for pair in pairs:
        for metric, s in pair["significance"].items():
            if s.get("raw_p") is None:
                lines.append(
                    f"| {pair['baseline']} vs {pair['h2l']} | {metric} | — | — | — | "
                    "ไม่นิยาม (ผลต่างเป็นศูนย์ทุกเคส) |"
                )
                continue
            eff = s.get("effect_size_rank_biserial")
            mark = "✓" if s.get("significant_at_0.05") else "✗"
            lines.append(
                f"| {pair['baseline']} vs {pair['h2l']} | {metric} | "
                f"{s['raw_p']:.4g} | {s['holm_p']:.4g} | "
                f"{'—' if eff is None else f'{eff:+.3f}'} | {mark} |"
            )
    family = next(
        (
            s["holm_family_size"]
            for p in pairs
            for s in p["significance"].values()
            if "holm_family_size" in s
        ),
        0,
    )
    lines.append("")
    lines.append(
        f"**เกณฑ์**: Holm-corrected p < 0.05 ถือว่ามีนัยสำคัญ "
        f"(family size = {family} การทดสอบ)"
    )

    lines.append("")
    lines.append(f"**ตารางที่ 4.8: Win/Tie/Loss รายเคส (nDCG@10, n = {n})**")
    lines.append("")
    lines.append("| Baseline | H2L Win | Tie | H2L Loss | Win Rate |")
    lines.append("|:---|---:|---:|---:|---:|")
    for pair in pairs:
        wtl = pair["win_tie_loss"].get("nDCG@10")
        if not wtl:
            continue
        lines.append(
            f"| {pair['baseline']} | {wtl['win']} | {wtl['tie']} | "
            f"{wtl['loss']} | {wtl['win_rate_pct']:.1f}% |"
        )

    lines.append("")
    lines.append(
        f"> **ที่มาของตัวเลข**: `{payload['source_path']}` "
        f"(สร้างเมื่อ {meta.get('timestamp', 'n/a')}, split = {meta.get('split')}, "
        f"top_k = {meta.get('top_k')}, problem_source = {meta.get('problem_source')})\n"
        f"> ground truth SHA-256 `{str(meta.get('ground_truth_sha256'))[:12]}...`, "
        f"taxonomy SHA-256 `{str(meta.get('taxonomy_sha256'))[:12]}...`, "
        f"corpus SHA-256 `{str(meta.get('corpus_sha256'))[:12]}...`"
    )
    return "\n".join(lines)


def rel_to_root(path: Path) -> str:
    """Display a path relative to the repo root when it lives inside it."""
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return str(resolved)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "evaluation_results" / "proper_eval_latest_cases.json",
        help="Per-case artifact from eval/evaluate_h2l_proper.py",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "evaluation_results" / "ch4_retrieval_tables.json",
    )
    parser.add_argument(
        "--markdown",
        type=Path,
        default=ROOT / "evaluation_results" / "ch4_retrieval_tables.md",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Report only the pairs whose both arms finished, instead of failing",
    )
    args = parser.parse_args()

    if not args.source.exists():
        raise SystemExit(f"Source artifact not found: {args.source}")

    metadata, indexed = load_per_case(args.source)

    available = []
    missing = []
    for baseline, h2l in PAIRS:
        if baseline in indexed and h2l in indexed:
            available.append((baseline, h2l))
        else:
            missing.append((baseline, h2l))

    if missing and not args.allow_partial:
        raise SystemExit(
            "Incomplete run — missing strategies for pairs: "
            + ", ".join(f"{b}/{h}" for b, h in missing)
            + ". Re-run with --allow-partial to report only finished pairs."
        )

    pairs = [
        summarise_pair(b, h, indexed[b], indexed[h]) for b, h in available
    ]
    add_significance(pairs, indexed)

    payload = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "source_path": rel_to_root(args.source),
        "source_metadata": metadata,
        "pairs_reported": [f"{b}/{h}" for b, h in available],
        "pairs_missing": [f"{b}/{h}" for b, h in missing],
        "significance_metrics": SIGNIFICANCE_METRICS,
        "pairs": pairs,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    args.markdown.write_text(render_markdown(payload) + "\n", encoding="utf-8")

    print(f"Wrote {rel_to_root(args.output)}")
    print(f"Wrote {rel_to_root(args.markdown)}")
    if missing:
        print("WARNING: partial run, pairs omitted: "
              + ", ".join(f"{b}/{h}" for b, h in missing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
