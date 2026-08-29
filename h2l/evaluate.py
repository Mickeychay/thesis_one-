"""Score H2L predictions against ground truth and contrast the L1 / L1+L2 arms.

Consumes the JSONL produced by :mod:`h2l.run_detection` and emits one
evaluation JSON containing per-case records (the input to the paired
significance tests), corpus aggregates, subgroup breakdowns, and an audit of
what L2 actually changed.

All matching goes through :mod:`h2l.metrics`, so precision/recall here are
notation-aware and one-to-one.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.metrics import aggregate_metrics, case_metrics, match_codes  # noqa: E402

ARMS = {"l1": "l1_codes", "h2l": "h2l_codes"}


@dataclass(frozen=True)
class ArmScores:
    name: str
    per_case: List[Dict[str, object]]
    overall: Dict[str, object]


def load_predictions(path: Path) -> List[Dict]:
    records = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no} is not valid JSON: {exc}") from exc
    if not records:
        raise ValueError(f"{path} contains no prediction records")
    # Deterministic order so paired arrays line up across arms and reruns.
    records.sort(key=lambda r: r.get("case_id", ""))
    return records


def score_arm(records: Sequence[Mapping], arm: str) -> ArmScores:
    field = ARMS[arm]
    per_case = []
    for record in records:
        metrics = case_metrics(record.get("gold_codes", []), record.get(field, []))
        metrics["case_id"] = record.get("case_id")
        metrics["complexity"] = record.get("complexity")
        metrics["category"] = record.get("category")
        per_case.append(metrics)
    return ArmScores(name=arm, per_case=per_case, overall=aggregate_metrics(per_case))


def breakdown(per_case: Sequence[Mapping], key: str) -> Dict[str, Dict[str, object]]:
    groups: Dict[str, List[Mapping]] = defaultdict(list)
    for record in per_case:
        groups[str(record.get(key) or "unspecified")].append(record)
    return {name: aggregate_metrics(rows) for name, rows in sorted(groups.items())}


# Every detection_level L2 can stamp on an implicit proposal. Suppressing the
# implicit pathway means excluding all of them; naming one and forgetting the
# other silently turns a "validation only" arm back into a full-L2 arm. That
# shipped once: "L2-NeedsReview" (the ungrounded-anchor variant of an implicit
# proposal) was omitted here, which reported the validation delta on the
# discovery run as -0.0226 when validation alone was +0.0027.
IMPLICIT_LEVELS = frozenset({"L2", "L2-NeedsReview"})

# L2 performs two separable jobs — validating L1 candidates and proposing
# implicit problems — and the headline F1 conflates them. Each variant below
# suppresses one pathway, so their contributions can be read off independently.
# All of them are recomputed from a single run: no extra LLM calls are needed,
# because every emitted problem already carries the detection_level that says
# which pathway produced it.
L2_ABLATION_VARIANTS: Dict[str, Tuple[str, frozenset]] = {
    "l1_only": ("L1 alone (L2 never consulted)", frozenset()),
    "validation_only": (
        "L1 + L2 validation, rejections overridden (as shipped)",
        IMPLICIT_LEVELS,
    ),
    "validation_rejections_honoured": (
        "L1 + L2 validation, rejections honoured",
        IMPLICIT_LEVELS | {"L1-L2Disagreed"},
    ),
    # A candidate L1 queued for adjudication that L2 never answered on. The
    # detector demotes these rather than dropping them, so this variant reads
    # off what that residue still contributes.
    "validation_unadjudicated_dropped": (
        "L1 + L2 validation, unadjudicated candidates dropped",
        IMPLICIT_LEVELS | {"L1-L2Unadjudicated", "L1-NeedsValidation"},
    ),
    "full": ("L1 + L2 validation + implicit problems (as shipped)", frozenset()),
}


def l2_ablation(records: Sequence[Mapping]) -> Dict[str, object]:
    """Attribute the L2 delta to validation versus implicit generation."""
    results: Dict[str, object] = {}
    for key, (label, excluded_levels) in L2_ABLATION_VARIANTS.items():
        rows = []
        for record in records:
            if key == "l1_only":
                codes = record.get("l1_codes", [])
            elif key == "full":
                codes = record.get("h2l_codes", [])
            else:
                codes = [
                    p["code"]
                    for p in record.get("h2l_problems", [])
                    if p.get("detection_level") not in excluded_levels and p.get("code")
                ]
            rows.append(case_metrics(record.get("gold_codes", []), codes))
        results[key] = {"label": label, **aggregate_metrics(rows)}

    baseline = results["l1_only"]["micro_f1"]
    for key, value in results.items():
        value["delta_micro_f1_vs_l1"] = value["micro_f1"] - baseline
    return results


def audit_l2_edits(records: Sequence[Mapping]) -> Dict[str, object]:
    """Classify every code L2 added or removed as helpful, harmful, or neutral.

    A removal is *correct* when the dropped code had no gold counterpart; an
    addition is *correct* when it matches a gold code that L1 had missed. This
    separates L2's two jobs — filtering false positives and recovering implicit
    problems — which the headline F1 conflates.
    """
    added_correct = added_wrong = removed_correct = removed_wrong = 0
    cases_touched = 0
    examples: List[Dict[str, object]] = []

    for record in records:
        gold = [str(c) for c in record.get("gold_codes", [])]
        l1 = [str(c) for c in record.get("l1_codes", [])]
        h2l = [str(c) for c in record.get("h2l_codes", [])]
        added = sorted(set(h2l) - set(l1))
        removed = sorted(set(l1) - set(h2l))
        if not added and not removed:
            continue
        cases_touched += 1

        # A code "hits gold" if it can be matched against the gold set on its own.
        def hits_gold(code: str) -> bool:
            return match_codes(gold, [code]).tp > 0

        # Only credit an addition when L1 had not already covered that gold code.
        l1_matched_gold = {g for g, _ in match_codes(gold, l1).matched}

        for code in added:
            result = match_codes(gold, [code])
            new_gold = {g for g, _ in result.matched} - l1_matched_gold
            if new_gold:
                added_correct += 1
            else:
                added_wrong += 1
        for code in removed:
            if hits_gold(code):
                removed_wrong += 1
            else:
                removed_correct += 1

        if len(examples) < 20:
            examples.append(
                {
                    "case_id": record.get("case_id"),
                    "gold": gold,
                    "added": added,
                    "removed": removed,
                }
            )

    total_edits = added_correct + added_wrong + removed_correct + removed_wrong
    return {
        "cases_touched": cases_touched,
        "additions_total": added_correct + added_wrong,
        "additions_correct": added_correct,
        "additions_spurious": added_wrong,
        "removals_total": removed_correct + removed_wrong,
        "removals_correct": removed_correct,
        "removals_harmful": removed_wrong,
        "edit_precision": (
            (added_correct + removed_correct) / total_edits if total_edits else 0.0
        ),
        "examples": examples,
    }


def runtime_stats(records: Sequence[Mapping]) -> Dict[str, object]:
    l1 = sorted(float(r.get("l1_seconds") or 0.0) for r in records)
    h2l = sorted(float(r.get("h2l_seconds") or 0.0) for r in records)
    failures = sum(1 for r in records if r.get("l2_error"))
    # A fail-open recovers without raising, so it leaves `l2_error` empty and was
    # invisible here. Reporting only `l2_failures` let a run whose log held a
    # malformed response and two timeouts print "L2 failures 0" — the metrics
    # were right, the reliability line was not. Older prediction files predate
    # the field and simply report zero.
    degraded = sum(1 for r in records if r.get("l2_degraded"))

    def pct(values: Sequence[float], q: float) -> float:
        if not values:
            return 0.0
        idx = min(len(values) - 1, max(0, round((len(values) - 1) * q)))
        return values[idx]

    return {
        "l1_mean_seconds": sum(l1) / len(l1) if l1 else 0.0,
        "h2l_mean_seconds": sum(h2l) / len(h2l) if h2l else 0.0,
        "h2l_median_seconds": pct(h2l, 0.5),
        "h2l_p95_seconds": pct(h2l, 0.95),
        "l2_failures": failures,
        "l2_failure_rate": failures / len(records) if records else 0.0,
        "l2_degraded": degraded,
        "l2_degraded_rate": degraded / len(records) if records else 0.0,
    }


def _fmt_row(label: str, m: Mapping[str, object]) -> str:
    return (
        f"{label:<12}"
        f"{m['micro_precision']:>9.3f}{m['micro_recall']:>9.3f}{m['micro_f1']:>9.3f}"
        f"{m['micro_f2']:>9.3f}{m['macro_f1']:>10.3f}"
        f"{m['tp']:>7}{m['fp']:>7}{m['fn']:>7}"
    )


def render_report(evaluation: Mapping[str, object]) -> str:
    lines: List[str] = []
    meta = evaluation["metadata"]
    lines.append("=" * 87)
    lines.append(f"H2L evaluation — split={meta['split']}  model={meta['model']}")
    lines.append(f"cases={meta['cases']}  gold problems={meta['gold_problems']}")
    lines.append("=" * 87)
    lines.append(
        f"{'arm':<12}{'micro-P':>9}{'micro-R':>9}{'micro-F1':>9}{'micro-F2':>9}"
        f"{'macro-F1':>10}{'TP':>7}{'FP':>7}{'FN':>7}"
    )
    lines.append("-" * 87)
    for arm in ("l1", "h2l"):
        lines.append(_fmt_row(arm.upper(), evaluation["arms"][arm]["overall"]))

    l1o = evaluation["arms"]["l1"]["overall"]
    h2lo = evaluation["arms"]["h2l"]["overall"]
    lines.append("-" * 87)
    lines.append(
        f"{'Δ (H2L-L1)':<12}"
        f"{h2lo['micro_precision'] - l1o['micro_precision']:>+9.3f}"
        f"{h2lo['micro_recall'] - l1o['micro_recall']:>+9.3f}"
        f"{h2lo['micro_f1'] - l1o['micro_f1']:>+9.3f}"
        f"{h2lo['micro_f2'] - l1o['micro_f2']:>+9.3f}"
        f"{h2lo['macro_f1'] - l1o['macro_f1']:>+10.3f}"
        f"{h2lo['tp'] - l1o['tp']:>+7}{h2lo['fp'] - l1o['fp']:>+7}"
        f"{h2lo['fn'] - l1o['fn']:>+7}"
    )

    audit = evaluation["l2_audit"]
    lines.append("")
    lines.append(f"L2 edits — {audit['cases_touched']} of {meta['cases']} cases modified")
    lines.append(
        f"  additions: {audit['additions_total']:>4}  "
        f"({audit['additions_correct']} recovered a missed gold code, "
        f"{audit['additions_spurious']} spurious)"
    )
    lines.append(
        f"  removals:  {audit['removals_total']:>4}  "
        f"({audit['removals_correct']} dropped a false positive, "
        f"{audit['removals_harmful']} dropped a true positive)"
    )
    lines.append(f"  edit precision: {audit['edit_precision']:.3f}")

    ablation = evaluation.get("l2_ablation") or {}
    if ablation:
        lines.append("")
        lines.append("L2 ablation — which pathway moves the number")
        width = max(len(v["label"]) for v in ablation.values()) + 2
        lines.append(
            f"  {'variant':<{width}}{'micro-F1':>9}{'micro-F2':>9}{'Δ F1':>9}"
        )
        for value in ablation.values():
            lines.append(
                f"  {value['label']:<{width}}{value['micro_f1']:>9.3f}"
                f"{value['micro_f2']:>9.3f}{value['delta_micro_f1_vs_l1']:>+9.3f}"
            )

    rt = evaluation["runtime"]
    lines.append("")
    lines.append(
        f"Latency — L1 {rt['l1_mean_seconds'] * 1000:.0f} ms/case, "
        f"H2L {rt['h2l_mean_seconds']:.1f} s/case "
        f"(median {rt['h2l_median_seconds']:.1f}s, p95 {rt['h2l_p95_seconds']:.1f}s), "
        f"L2 failures {rt['l2_failures']}, "
        f"failed open {rt.get('l2_degraded', 0)}"
    )
    return "\n".join(lines)


def evaluate(predictions: Path, manifest: Optional[Path] = None) -> Dict[str, object]:
    records = load_predictions(predictions)

    manifest_path = manifest or predictions.with_suffix(".manifest.json")
    run_meta: Dict[str, object] = {}
    if manifest_path.exists():
        run_meta = json.loads(manifest_path.read_text(encoding="utf-8"))

    arms = {arm: score_arm(records, arm) for arm in ARMS}
    gold_problems = sum(len(r.get("gold_codes", [])) for r in records)

    return {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "predictions": str(predictions),
            "split": run_meta.get("split", records[0].get("split")),
            "model": run_meta.get("model", "unknown"),
            "cases": len(records),
            "gold_problems": gold_problems,
            "run_manifest": run_meta or None,
        },
        "arms": {
            arm: {
                "overall": scores.overall,
                "per_case": scores.per_case,
                "by_complexity": breakdown(scores.per_case, "complexity"),
                "by_category": breakdown(scores.per_case, "category"),
            }
            for arm, scores in arms.items()
        },
        "l2_audit": audit_l2_edits(records),
        "l2_ablation": l2_ablation(records),
        "runtime": runtime_stats(records),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    evaluation = evaluate(args.predictions, args.manifest)
    print(render_report(evaluation))

    output = args.output or args.predictions.with_name(
        args.predictions.stem + "_evaluation.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nevaluation written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
