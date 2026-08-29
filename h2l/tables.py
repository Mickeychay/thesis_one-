"""Emit the ablation and significance tables in IEEE-ready LaTeX.

`h2l.report` covers the configuration comparison. The two tables here carry the
argument that L2's two jobs must be read apart — validation versus implicit
proposal — and how much of each survives a corrected significance test.

Both read the artefacts a run already produced, so a table can never disagree
with the JSON it came from:

    python3 -m h2l.tables \\
        --ablation "Typhoon 8B=output/runs/fix_strict_typhoon8b_evaluation.json" \\
        --ablation "Gemma 4B=output/runs/fix_strict_gemma4b_evaluation.json" \\
        --significance "Typhoon: + validation=output/runs/sig_fix_l1_vs_validation.json"

Tables use booktabs rules (\\toprule etc.), so the manuscript needs
\\usepackage{booktabs} — standard in IEEEtran templates.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Which metrics a significance table reports, and in which order. Precision and
# recall come before F1 because the interesting finding in this system is that
# the two L2 pathways move them in opposite directions, which a lone F1 hides.
SIGNIFICANCE_METRICS: Tuple[Tuple[str, str], ...] = (
    ("micro_precision", "micro-P"),
    ("micro_recall", "micro-R"),
    ("micro_f1", "micro-F1"),
)

# Shown as-is in the ablation table. Suppressed variants are named by what they
# remove, since that is the claim each row supports.
ABLATION_LABELS: Dict[str, str] = {
    "l1_only": "L1 alone (L2 not consulted)",
    "validation_only": "+ L2 validation",
    "validation_rejections_honoured": "+ L2 validation, rejections honoured",
    "validation_unadjudicated_dropped": "+ L2 validation, unadjudicated dropped",
    "full": "+ L2 implicit problems (as shipped)",
}

# Difficulty tiers in increasing order, which is also the order they degrade in.
# Listed explicitly rather than sorted alphabetically because the point of the
# table is the monotone decline, and "complex" sorts before "simple".
#
# `implicit_reasoning` is last and matters most: it scores exactly 0.0000 on
# every run and arm measured so far, which the corpus-level micro-F1 hides
# because the tier is 5 of 101 cases. A breakdown table is the only place that
# failure is visible, so it is worth generating even at n=5.
COMPLEXITY_ORDER: Tuple[str, ...] = (
    "simple",
    "moderate",
    "complex",
    "implicit_reasoning",
)


def parse_spec(spec: str) -> Tuple[str, Path]:
    """Parse ``label=path/to/file.json``, splitting at the last ``=``."""
    if "=" not in spec:
        raise ValueError(f"missing 'label=' in {spec!r}")
    label, _, path_text = spec.rpartition("=")
    if not label.strip() or not path_text.strip():
        raise ValueError(f"{spec!r} must be label=path/to/file.json")
    return label.strip(), Path(path_text.strip())


def _tex(text: str) -> str:
    """Escape the LaTeX specials that appear in these labels."""
    for char in ("\\", "&", "%", "$", "#", "_", "{", "}"):
        text = text.replace(char, rf"\{char}")
    return text


def collect_ablation(specs: Sequence[str]) -> List[Dict[str, object]]:
    """One row per (model, variant), read from each run's evaluation JSON."""
    rows: List[Dict[str, object]] = []
    for spec in specs:
        label, path = parse_spec(spec)
        evaluation = json.loads(path.read_text(encoding="utf-8"))
        ablation = evaluation.get("l2_ablation") or {}
        if not ablation:
            raise ValueError(f"{path} has no 'l2_ablation' block")
        for key, values in ablation.items():
            rows.append(
                {
                    "model": label,
                    "variant": key,
                    "variant_label": ABLATION_LABELS.get(key, key),
                    "micro_f1": float(values["micro_f1"]),
                    "micro_f2": float(values["micro_f2"]),
                    "delta_f1": float(values["delta_micro_f1_vs_l1"]),
                }
            )
    return rows


def render_ablation_latex(
    rows: Sequence[Dict[str, object]], caption: str, label: str
) -> str:
    """Group variants under each model, so the two are read side by side.

    Rows stay in the order `L2_ABLATION_VARIANTS` declares them, which walks from
    "L2 never consulted" to "everything L2 proposed", so the reader moves along
    one axis rather than jumping between arms.
    """
    models: List[str] = []
    for row in rows:
        if row["model"] not in models:
            models.append(str(row["model"]))

    body: List[str] = []
    for index, model in enumerate(models):
        if index:
            body.append(r"\midrule")
        body.append(rf"\multicolumn{{4}}{{l}}{{\textit{{{_tex(model)}}}}} \\")
        for row in [r for r in rows if r["model"] == model]:
            delta = row["delta_f1"]
            delta_text = "---" if row["variant"] == "l1_only" else f"{delta:+.4f}"
            body.append(
                " & ".join(
                    [
                        rf"\quad {_tex(str(row['variant_label']))}",
                        f"{row['micro_f1']:.4f}",
                        f"{row['micro_f2']:.4f}",
                        delta_text,
                    ]
                )
                + r" \\"
            )

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            rf"\caption{{{caption}}}",
            rf"\label{{{label}}}",
            r"\begin{tabular}{lrrr}",
            r"\toprule",
            r"Variant & micro-F1 & micro-F2 & $\Delta$ F1 \\",
            r"\midrule",
            *body,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def collect_breakdown(specs: Sequence[str]) -> Dict[str, object]:
    """Per-difficulty micro-F1 for the L1 baseline and each L2 configuration.

    The L1 arm is identical across runs of the same L1 configuration — it makes
    no LLM call — so it is collected once from the first spec and reported as a
    single baseline column rather than repeated per run.
    """
    runs: List[Dict[str, object]] = []
    baseline: Dict[str, Dict[str, float]] = {}
    for spec in specs:
        label, path = parse_spec(spec)
        evaluation = json.loads(path.read_text(encoding="utf-8"))
        arms = evaluation.get("arms") or {}
        h2l = (arms.get("h2l") or {}).get("by_complexity")
        if not h2l:
            raise ValueError(f"{path} has no by_complexity breakdown")
        if not baseline:
            for tier, values in ((arms.get("l1") or {}).get("by_complexity") or {}).items():
                baseline[tier] = {
                    "cases": int(values["cases"]),
                    "micro_f1": float(values["micro_f1"]),
                }
        runs.append(
            {
                "label": label,
                "tiers": {
                    tier: float(values["micro_f1"]) for tier, values in h2l.items()
                },
            }
        )
    return {"baseline": baseline, "runs": runs}


def render_breakdown_latex(
    data: Dict[str, object], caption: str, label: str
) -> str:
    """One row per difficulty tier, one column per configuration.

    Rows follow `COMPLEXITY_ORDER` so the decline reads top to bottom, and any
    tier scoring 0.0000 everywhere is marked — that is the finding the
    corpus-level numbers conceal.
    """
    baseline: Dict[str, Dict[str, float]] = data["baseline"]  # type: ignore[assignment]
    runs: List[Dict[str, object]] = data["runs"]  # type: ignore[assignment]

    tiers = [t for t in COMPLEXITY_ORDER if t in baseline]
    tiers += [t for t in sorted(baseline) if t not in COMPLEXITY_ORDER]

    columns = "lr" + "r" * (len(runs) + 1)
    head = " & ".join(
        ["Difficulty", "$n$", "L1 only", *[_tex(str(r["label"])) for r in runs]]
    )

    body: List[str] = []
    for tier in tiers:
        cells = [_tex(tier.replace("_", " ")), str(baseline[tier]["cases"])]
        values = [baseline[tier]["micro_f1"]]
        values += [float(r["tiers"].get(tier, 0.0)) for r in runs]  # type: ignore[union-attr]
        # A tier that is zero everywhere is a capability gap, not a weak score.
        all_zero = all(v == 0.0 for v in values)
        for value in values:
            text = f"{value:.4f}"
            cells.append(rf"\textbf{{{text}}}" if all_zero else text)
        row = " & ".join(cells) + r" \\"
        body.append(row)

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            rf"\caption{{{caption}}}",
            rf"\label{{{label}}}",
            rf"\begin{{tabular}}{{{columns}}}",
            r"\toprule",
            head + r" \\",
            r"\midrule",
            *body,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def render_breakdown_console(data: Dict[str, object]) -> str:
    baseline: Dict[str, Dict[str, float]] = data["baseline"]  # type: ignore[assignment]
    runs: List[Dict[str, object]] = data["runs"]  # type: ignore[assignment]
    tiers = [t for t in COMPLEXITY_ORDER if t in baseline]
    tiers += [t for t in sorted(baseline) if t not in COMPLEXITY_ORDER]

    width = max(len(t) for t in tiers) + 2
    header = f"{'difficulty':<{width}}{'n':>4}{'L1':>9}" + "".join(
        f"{str(r['label'])[:14]:>15}" for r in runs
    )
    lines = [header, "-" * len(header)]
    zero_tiers: List[str] = []
    for tier in tiers:
        values = [baseline[tier]["micro_f1"]]
        values += [float(r["tiers"].get(tier, 0.0)) for r in runs]  # type: ignore[union-attr]
        if all(v == 0.0 for v in values):
            zero_tiers.append(tier)
        cells = f"{baseline[tier]['cases']:>4}{values[0]:>9.4f}" + "".join(
            f"{v:>15.4f}" for v in values[1:]
        )
        lines.append(f"{tier:<{width}}{cells}")
    for tier in zero_tiers:
        lines.append(
            f"\n  ⚠️  '{tier}' scores 0.0000 in every arm "
            f"(n={baseline[tier]['cases']}) — a capability gap the corpus-level "
            f"metrics hide"
        )
    return "\n".join(lines)


def collect_significance(specs: Sequence[str]) -> List[Dict[str, object]]:
    """One row per (comparison, metric), read from each significance JSON."""
    rows: List[Dict[str, object]] = []
    for spec in specs:
        label, path = parse_spec(spec)
        analysis = json.loads(path.read_text(encoding="utf-8"))
        by_metric = {
            test["metric"]: test
            for test in analysis.get("tests", [])
            if test.get("name") == "paired_bootstrap"
        }
        for metric, metric_label in SIGNIFICANCE_METRICS:
            test = by_metric.get(metric)
            if test is None:
                continue
            rows.append(
                {
                    "comparison": label,
                    "metric": metric,
                    "metric_label": metric_label,
                    "delta": float(test["observed_difference"]),
                    "ci_low": float(test["ci_low"]),
                    "ci_high": float(test["ci_high"]),
                    "p_adjusted": float(test["p_adjusted"]),
                    "significant": bool(test["significant"]),
                    "n": int(test["n"]),
                }
            )
    return rows


def render_significance_latex(
    rows: Sequence[Dict[str, object]], caption: str, label: str
) -> str:
    """Report Δ with its CI and the Holm-adjusted p, never p alone.

    The CI is what makes a null result readable: "no difference" and "underpowered
    to tell" print the same p, and only the interval separates them. Significance
    is marked with a symbol rather than by bolding the p, so a small p that did
    not survive the family-wise correction cannot be mistaken for a finding.
    """
    comparisons: List[str] = []
    for row in rows:
        if row["comparison"] not in comparisons:
            comparisons.append(str(row["comparison"]))

    body: List[str] = []
    for index, comparison in enumerate(comparisons):
        if index:
            body.append(r"\midrule")
        body.append(rf"\multicolumn{{4}}{{l}}{{\textit{{{_tex(comparison)}}}}} \\")
        for row in [r for r in rows if r["comparison"] == comparison]:
            mark = r"$\checkmark$" if row["significant"] else r"$\times$"
            body.append(
                " & ".join(
                    [
                        rf"\quad {_tex(str(row['metric_label']))}",
                        f"{row['delta']:+.4f}",
                        f"[{row['ci_low']:+.4f}, {row['ci_high']:+.4f}]",
                        f"{row['p_adjusted']:.4f} {mark}",
                    ]
                )
                + r" \\"
            )

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            rf"\caption{{{caption}}}",
            rf"\label{{{label}}}",
            r"\begin{tabular}{lrrr}",
            r"\toprule",
            r"Metric & $\Delta$ & 95\% CI & $p_{\text{Holm}}$ \\",
            r"\midrule",
            *body,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def render_ablation_console(rows: Sequence[Dict[str, object]]) -> str:
    width = max(len(str(r["variant_label"])) for r in rows) + 4
    lines = [f"{'variant':<{width}}{'micro-F1':>10}{'micro-F2':>10}{'Δ F1':>10}"]
    lines.append("-" * (width + 30))
    current = None
    for row in rows:
        if row["model"] != current:
            current = row["model"]
            lines.append(f"{current}")
        delta = "—" if row["variant"] == "l1_only" else f"{row['delta_f1']:+.4f}"
        lines.append(
            f"  {str(row['variant_label']):<{width - 2}}"
            f"{row['micro_f1']:>10.4f}{row['micro_f2']:>10.4f}{delta:>10}"
        )
    return "\n".join(lines)


def render_significance_console(rows: Sequence[Dict[str, object]]) -> str:
    lines = [f"{'metric':<14}{'Δ':>10}{'95% CI':>26}{'p_Holm':>10}  sig"]
    lines.append("-" * 66)
    current = None
    for row in rows:
        if row["comparison"] != current:
            current = row["comparison"]
            lines.append(f"{current}  (n={row['n']})")
        interval = f"[{row['ci_low']:+.4f}, {row['ci_high']:+.4f}]"
        mark = "yes" if row["significant"] else "no"
        lines.append(
            f"  {str(row['metric_label']):<12}{row['delta']:>+10.4f}"
            f"{interval:>26}{row['p_adjusted']:>10.4f}  {mark}"
        )
    return "\n".join(lines)


DEFAULT_ABLATION_CAPTION = (
    "Contribution of each L2 pathway, recomputed from a single run per model "
    "(test split, $n=101$). Every emitted problem carries the detection level "
    "that produced it, so each variant is obtained by suppressing levels rather "
    "than by re-running inference."
)

DEFAULT_SIGNIFICANCE_CAPTION = (
    "Paired bootstrap (10{,}000 resamples) against the L1-only baseline, with "
    "Holm--Bonferroni correction across the metric family. "
    "$\\checkmark$ marks $p_{\\text{Holm}}<0.05$."
)

DEFAULT_BREAKDOWN_CAPTION = (
    "micro-F1 by case difficulty (test split, $n=101$). The "
    "\\texttt{implicit\\_reasoning} tier scores zero for every configuration, a "
    "failure the corpus-level metrics conceal because it is 5 of 101 cases. "
    "Rows in bold are zero throughout."
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--ablation",
        action="append",
        default=[],
        metavar="LABEL=EVALUATION.json",
        help="a run's evaluation JSON, contributing its l2_ablation block",
    )
    parser.add_argument(
        "--significance",
        action="append",
        default=[],
        metavar="LABEL=SIGNIFICANCE.json",
        help="a significance JSON produced by h2l.significance",
    )
    parser.add_argument(
        "--breakdown",
        action="append",
        default=[],
        metavar="LABEL=EVALUATION.json",
        help="a run's evaluation JSON, contributing its by_complexity breakdown",
    )
    parser.add_argument("--out-dir", type=Path, default=ROOT / "output" / "runs")
    parser.add_argument("--ablation-basename", default="l2_ablation")
    parser.add_argument("--significance-basename", default="l2_significance")
    parser.add_argument("--breakdown-basename", default="difficulty_breakdown")
    parser.add_argument("--ablation-caption", default=DEFAULT_ABLATION_CAPTION)
    parser.add_argument("--significance-caption", default=DEFAULT_SIGNIFICANCE_CAPTION)
    parser.add_argument("--breakdown-caption", default=DEFAULT_BREAKDOWN_CAPTION)
    parser.add_argument("--ablation-label", default="tab:l2-ablation")
    parser.add_argument("--significance-label", default="tab:l2-significance")
    parser.add_argument("--breakdown-label", default="tab:difficulty-breakdown")
    args = parser.parse_args(argv)

    if not args.ablation and not args.significance and not args.breakdown:
        parser.error(
            "pass at least one --ablation, --significance or --breakdown spec"
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []

    if args.ablation:
        rows = collect_ablation(args.ablation)
        print(render_ablation_console(rows))
        print()
        path = args.out_dir / f"{args.ablation_basename}.tex"
        path.write_text(
            render_ablation_latex(rows, args.ablation_caption, args.ablation_label),
            encoding="utf-8",
        )
        written.append(path)

    if args.significance:
        rows = collect_significance(args.significance)
        print(render_significance_console(rows))
        print()
        path = args.out_dir / f"{args.significance_basename}.tex"
        path.write_text(
            render_significance_latex(
                rows, args.significance_caption, args.significance_label
            ),
            encoding="utf-8",
        )
        written.append(path)

    if args.breakdown:
        data = collect_breakdown(args.breakdown)
        print(render_breakdown_console(data))
        print()
        path = args.out_dir / f"{args.breakdown_basename}.tex"
        path.write_text(
            render_breakdown_latex(
                data, args.breakdown_caption, args.breakdown_label
            ),
            encoding="utf-8",
        )
        written.append(path)

    for path in written:
        print(f"latex: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
