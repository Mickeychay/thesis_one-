"""Score completed expert annotations: agreement, expert gold, system accuracy.

Run this only after real annotators have filled in the packets produced by
``build_packet.py``. It refuses to run on empty judgement columns rather than
silently reporting agreement over nothing.

What it produces
----------------
1. **Inter-annotator agreement** — raw agreement, Cohen's kappa (two
   annotators) or Fleiss' kappa (three or more), and PABAK. PABAK is reported
   alongside kappa because problem-code verification is heavily skewed towards
   one label, and plain kappa collapses under that skew even when annotators
   agree on almost everything.
2. **Expert gold standard** — majority vote across annotators, with ties and
   ``uncertain`` judgements listed for adjudication instead of being guessed.
3. **System accuracy against experts** — precision/recall/F1 for the L1 and
   L1+L2 arms, plus the same for the synthetic ground truth, which audits the
   benchmark itself.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.metrics import aggregate_metrics, case_metrics  # noqa: E402

VALID_JUDGEMENTS = {"present", "absent", "uncertain"}


def load_annotations(packet_dir: Path) -> Dict[str, Dict[str, str]]:
    """Map annotator id -> {annotation_id: judgement}. Raises if a packet is blank."""
    annotations: Dict[str, Dict[str, str]] = {}
    for folder in sorted(packet_dir.glob("annotator_*")):
        path = folder / "part_a_verification.csv"
        if not path.exists():
            continue
        annotator = folder.name.removeprefix("annotator_")
        judgements: Dict[str, str] = {}
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                value = (row.get("judgement") or "").strip().lower()
                if not value:
                    continue
                if value not in VALID_JUDGEMENTS:
                    raise ValueError(
                        f"{path}: judgement '{value}' for {row.get('annotation_id')} "
                        f"is not one of {sorted(VALID_JUDGEMENTS)}"
                    )
                judgements[row["annotation_id"]] = value
        if not judgements:
            raise ValueError(
                f"{path} has no completed judgements. Expert annotation is a "
                f"prerequisite for this script; it must not be simulated."
            )
        annotations[annotator] = judgements
    if len(annotations) < 2:
        raise ValueError(
            f"Found {len(annotations)} completed packet(s) under {packet_dir}; "
            "at least two are required to estimate agreement."
        )
    return annotations


def load_free_recall(packet_dir: Path) -> Dict[str, Dict[str, List[str]]]:
    """Map annotator id -> {case_id: [additional codes]}."""
    extra: Dict[str, Dict[str, List[str]]] = {}
    for folder in sorted(packet_dir.glob("annotator_*")):
        path = folder / "part_b_free_recall.csv"
        if not path.exists():
            continue
        annotator = folder.name.removeprefix("annotator_")
        per_case: Dict[str, List[str]] = defaultdict(list)
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                code = (row.get("additional_code") or "").strip()
                if code:
                    per_case[row["case_id"]].append(code)
        extra[annotator] = dict(per_case)
    return extra


def cohens_kappa(a: Sequence[str], b: Sequence[str]) -> Tuple[float, float]:
    """Return (kappa, observed agreement) for two aligned label sequences."""
    n = len(a)
    if n == 0:
        return float("nan"), float("nan")
    observed = sum(1 for x, y in zip(a, b) if x == y) / n
    labels = set(a) | set(b)
    count_a, count_b = Counter(a), Counter(b)
    expected = sum((count_a[label] / n) * (count_b[label] / n) for label in labels)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else 1.0
    return kappa, observed


def fleiss_kappa(rows: Sequence[Sequence[str]]) -> float:
    """Fleiss' kappa over items rated by the same number of annotators."""
    if not rows:
        return float("nan")
    labels = sorted({label for row in rows for label in row})
    n_raters = len(rows[0])
    if n_raters < 2 or any(len(row) != n_raters for row in rows):
        return float("nan")

    n_items = len(rows)
    counts = [[row.count(label) for label in labels] for row in rows]
    p_i = [
        (sum(c * c for c in row) - n_raters) / (n_raters * (n_raters - 1))
        for row in counts
    ]
    p_bar = sum(p_i) / n_items
    p_j = [sum(row[j] for row in counts) / (n_items * n_raters) for j in range(len(labels))]
    p_e = sum(p * p for p in p_j)
    return (p_bar - p_e) / (1 - p_e) if p_e < 1 else 1.0


def pabak(observed_agreement: float) -> float:
    """Prevalence-adjusted bias-adjusted kappa: 2 * p_o - 1."""
    return 2 * observed_agreement - 1


def build_expert_gold(
    annotations: Mapping[str, Mapping[str, str]],
    provenance: Sequence[Mapping],
    free_recall: Mapping[str, Mapping[str, Sequence[str]]],
) -> Tuple[Dict[str, List[str]], List[Dict[str, object]]]:
    """Majority-vote gold per case, plus the rows that need human adjudication."""
    by_annotation = {row["annotation_id"]: row for row in provenance}
    grouped: Dict[str, List[str]] = defaultdict(list)
    unresolved: List[Dict[str, object]] = []

    for annotation_id, meta in by_annotation.items():
        votes = [
            judgements[annotation_id]
            for judgements in annotations.values()
            if annotation_id in judgements
        ]
        if not votes:
            continue
        present = votes.count("present")
        absent = votes.count("absent")
        if present > absent:
            grouped[meta["case_id"]].append(str(meta["code"]))
        elif present == absent:
            unresolved.append(
                {
                    "annotation_id": annotation_id,
                    "case_id": meta["case_id"],
                    "code": meta["code"],
                    "votes": votes,
                    "reason": "tie" if present else "all uncertain",
                }
            )

    # Free-recall codes count only when every annotator independently proposed
    # them; a single mention is a lead for adjudication, not evidence.
    if free_recall:
        annotator_ids = list(free_recall)
        case_ids = {c for per_case in free_recall.values() for c in per_case}
        for case_id in case_ids:
            proposals = [set(free_recall[a].get(case_id, [])) for a in annotator_ids]
            unanimous = set.intersection(*proposals) if proposals else set()
            for code in sorted(unanimous):
                if code not in grouped[case_id]:
                    grouped[case_id].append(code)
            for code in sorted(set().union(*proposals) - unanimous) if proposals else []:
                unresolved.append(
                    {
                        "case_id": case_id,
                        "code": code,
                        "votes": ["free_recall_partial"],
                        "reason": "proposed by some annotators only",
                    }
                )

    return {k: sorted(set(v)) for k, v in grouped.items()}, unresolved


def score_against_expert(
    expert_gold: Mapping[str, Sequence[str]],
    predictions: Sequence[Mapping],
    field: str,
) -> Dict[str, object]:
    records = []
    for case in predictions:
        case_id = str(case.get("case_id"))
        if case_id not in expert_gold:
            continue
        metrics = case_metrics(expert_gold[case_id], case.get(field, []))
        metrics["case_id"] = case_id
        records.append(metrics)
    return aggregate_metrics(records)


def analyse(packet_dir: Path, predictions_path: Path) -> Dict[str, object]:
    annotations = load_annotations(packet_dir)
    free_recall = load_free_recall(packet_dir)
    provenance = json.loads((packet_dir / "_provenance_key.json").read_text(encoding="utf-8"))["rows"]
    predictions = [
        json.loads(line)
        for line in predictions_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    shared = sorted(set.intersection(*(set(v) for v in annotations.values())))
    if not shared:
        raise ValueError("Annotators share no completed annotation ids")

    annotator_ids = sorted(annotations)
    aligned = {a: [annotations[a][i] for i in shared] for a in annotator_ids}

    pairwise = []
    for x, y in combinations(annotator_ids, 2):
        kappa, observed = cohens_kappa(aligned[x], aligned[y])
        pairwise.append(
            {
                "annotators": [x, y],
                "cohens_kappa": kappa,
                "observed_agreement": observed,
                "pabak": pabak(observed),
                "n_items": len(shared),
            }
        )

    overall_fleiss = (
        fleiss_kappa([[aligned[a][i] for a in annotator_ids] for i in range(len(shared))])
        if len(annotator_ids) > 2
        else None
    )

    expert_gold, unresolved = build_expert_gold(annotations, provenance, free_recall)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "packet": str(packet_dir),
        "annotators": annotator_ids,
        "items_scored": len(shared),
        "agreement": {
            "pairwise": pairwise,
            "fleiss_kappa": overall_fleiss,
            "label_distribution": {
                a: dict(Counter(aligned[a])) for a in annotator_ids
            },
        },
        "expert_gold": {
            "cases": len(expert_gold),
            "codes_total": sum(len(v) for v in expert_gold.values()),
            "unresolved_requiring_adjudication": unresolved,
            "by_case": expert_gold,
        },
        "system_vs_expert": {
            "l1": score_against_expert(expert_gold, predictions, "l1_codes"),
            "h2l": score_against_expert(expert_gold, predictions, "h2l_codes"),
            "synthetic_ground_truth": score_against_expert(
                expert_gold, predictions, "gold_codes"
            ),
        },
    }


def render(analysis: Mapping[str, object]) -> str:
    lines = ["=" * 78, "Expert review results", "=" * 78]
    lines.append(f"annotators: {', '.join(analysis['annotators'])}")
    lines.append(f"items scored: {analysis['items_scored']}")
    lines.append("")
    lines.append("Inter-annotator agreement")
    for pair in analysis["agreement"]["pairwise"]:
        lines.append(
            f"  {' vs '.join(pair['annotators']):<12}"
            f"kappa={pair['cohens_kappa']:.3f}  "
            f"raw={pair['observed_agreement']:.3f}  "
            f"PABAK={pair['pabak']:.3f}"
        )
    if analysis["agreement"]["fleiss_kappa"] is not None:
        lines.append(f"  Fleiss' kappa (all): {analysis['agreement']['fleiss_kappa']:.3f}")

    gold = analysis["expert_gold"]
    lines.append("")
    lines.append(
        f"Expert gold: {gold['codes_total']} codes across {gold['cases']} cases  "
        f"({len(gold['unresolved_requiring_adjudication'])} item(s) need adjudication)"
    )
    lines.append("")
    lines.append(f"{'source':<26}{'P':>9}{'R':>9}{'F1':>9}{'TP':>7}{'FP':>7}{'FN':>7}")
    lines.append("-" * 74)
    for label, key in (
        ("L1 only", "l1"),
        ("L1+L2 (H2L)", "h2l"),
        ("synthetic ground truth", "synthetic_ground_truth"),
    ):
        m = analysis["system_vs_expert"][key]
        if not m.get("cases"):
            continue
        lines.append(
            f"{label:<26}{m['micro_precision']:>9.3f}{m['micro_recall']:>9.3f}"
            f"{m['micro_f1']:>9.3f}{m['tp']:>7}{m['fp']:>7}{m['fn']:>7}"
        )
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("packet", type=Path, help="directory produced by build_packet.py")
    parser.add_argument("predictions", type=Path, help="prediction JSONL used to build it")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    analysis = analyse(args.packet, args.predictions)
    print(render(analysis))

    output = args.output or args.packet / "expert_review_results.json"
    output.write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nresults written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
