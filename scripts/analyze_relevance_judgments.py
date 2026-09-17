#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Turn returned judgment sheets into qrels, and report how much to trust them.

Run this once all three annotators have returned their sheets.

What it produces
----------------
1. Agreement statistics, so a reader can judge how reliable the labels are:
     - Fleiss' kappa across all three raters (the correct statistic for >=3)
     - pairwise Cohen's kappa, which exposes an outlier rater that a single
       group figure would hide
     - intra-annotator consistency from the deliberately repeated rows
     - agreement between the humans and the existing keyword judge, which is the
       number that says whether judge_relevance() was wrong and where
2. Consensus labels by the pre-registered rule: majority vote, median on a
   three-way split. No person adjudicates a contested pair.
3. A qrels file the evaluator can consume via --qrels-path.

Why the weighting matters
-------------------------
The 100-pair sample was stratified (45/28/27 across keyword grades 0/1/2) because 90.4% of
the pool is grade 0 and a uniform draw would have said almost nothing about the
boundary. Raw sample agreement therefore over-represents the rare strata. Both
figures are reported: unweighted (what the annotators actually saw) and
weight-corrected (what it implies for the 5,497-pair pool). Reporting only one
would misstate the result in one direction or the other.

Pairwise Cohen's kappa uses linear weights: on an ordered 0/1/2 scale, confusing
0 with 2 is a worse error than confusing 1 with 2. Fleiss' kappa is the standard
unweighted multi-rater statistic because this implementation receives category
counts rather than an ordered distance matrix.

Coverage limit
--------------
Human labels cover 100 of 5,497 pairs (1.8%). This script emits qrels for exactly
those pairs and records the coverage in the metadata; it does not extrapolate.
Filling the rest is a separate step, and whatever fills it must be reported as
such rather than folded in silently.

Usage
-----
    # after placing the returned sheets in the same directory
    python scripts/analyze_relevance_judgments.py

    # if the annotators renamed their files
    python scripts/analyze_relevance_judgments.py \
        --sheet A=path/to/A_done.csv --sheet B=... --sheet C=...
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

JUDGMENT_DIR = ROOT / "human_evaluation" / "relevance_judgment"
REF_COLUMN = "รหัสอ้างอิง"
SCORE_COLUMN = "คะแนนของคุณ (0/1/2)"
NOTE_COLUMN = "หมายเหตุ (ไม่บังคับ)"
VALID_GRADES = {0, 1, 2}


def _sha256_file(path: Path) -> str:
    """Digest a file the same way the evaluator does, for its cache check."""
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_sheet(path: Path) -> Tuple[Dict[str, List[int]], List[str]]:
    """Return {pair_ref: [grades...]} plus problems found while reading.

    A pair can appear more than once: the repeated rows are how intra-annotator
    consistency is measured, so duplicates are collected rather than overwritten.
    """
    grades: Dict[str, List[int]] = {}
    problems: List[str] = []

    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if REF_COLUMN not in (reader.fieldnames or []):
            raise SystemExit(
                f"{path.name}: missing column {REF_COLUMN!r}. "
                "Was the file saved as CSV with its header intact?"
            )
        for line_number, row in enumerate(reader, start=2):
            ref = (row.get(REF_COLUMN) or "").strip()
            raw = (row.get(SCORE_COLUMN) or "").strip()
            if not ref:
                continue
            if not raw:
                problems.append(f"line {line_number} ({ref}): no score given")
                continue
            try:
                grade = int(float(raw))
            except ValueError:
                problems.append(f"line {line_number} ({ref}): score {raw!r} is not a number")
                continue
            if grade not in VALID_GRADES:
                problems.append(f"line {line_number} ({ref}): score {grade} is not 0, 1 or 2")
                continue
            grades.setdefault(ref, []).append(grade)

    return grades, problems


def _linear_weighted_kappa(a: List[int], b: List[int]) -> Optional[float]:
    """Cohen's kappa with linear weights, for an ordered 0/1/2 scale."""
    try:
        from sklearn.metrics import cohen_kappa_score
    except ImportError:
        return None
    if not a:
        return None
    if len(set(a)) == 1 and len(set(b)) == 1 and a[0] == b[0]:
        # Both raters used a single identical category: kappa is undefined
        # (no variance to explain), and returning 0.0 would read as "no
        # agreement" when in fact they agreed on everything.
        return None
    return float(cohen_kappa_score(a, b, weights="linear"))


def _fleiss_kappa(rows: List[List[int]]) -> Optional[float]:
    """Fleiss' kappa over per-item category counts."""
    try:
        import numpy as np
        from statsmodels.stats.inter_rater import fleiss_kappa as _fk
    except ImportError:
        return None
    if not rows:
        return None
    matrix = np.array(rows, dtype=float)
    # An all-identical matrix gives a 0/0 in the formula; treat as undefined
    # rather than reporting a spurious number.
    if matrix.shape[0] < 2:
        return None
    try:
        value = float(_fk(matrix))
    except Exception:
        return None
    return None if value != value else value  # filter NaN


def _consensus(grades: List[int]) -> Tuple[int, str]:
    """Pre-registered aggregation: majority vote, median on a three-way split."""
    counts = Counter(grades)
    top_count = max(counts.values())
    winners = sorted(g for g, c in counts.items() if c == top_count)
    if top_count >= 2 and len(winners) == 1:
        return winners[0], "majority"
    if len(set(grades)) == len(grades) and len(grades) >= 3:
        return int(statistics.median(grades)), "median_three_way_split"
    # Even split among an even number of raters: median is still the
    # pre-registered fallback and involves no human decision.
    return int(statistics.median(sorted(grades))), "median_tie"


def _agreement_rate(pairs: List[Tuple[int, int]]) -> Optional[float]:
    if not pairs:
        return None
    return sum(1 for x, y in pairs if x == y) / len(pairs)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analyse returned relevance-judgment sheets and build qrels"
    )
    parser.add_argument(
        "--sheet",
        action="append",
        default=[],
        metavar="LABEL=PATH",
        help="override a sheet path, e.g. A=~/Downloads/A_done.csv (repeatable)",
    )
    parser.add_argument("--judgment-dir", default=str(JUDGMENT_DIR))
    parser.add_argument(
        "--qrels-out",
        default=str(ROOT / "evaluation_results" / "corpus_qrels_human.json"),
    )
    parser.add_argument(
        "--report-out",
        default=str(ROOT / "evaluation_results" / "relevance_judgment_agreement.json"),
    )
    args = parser.parse_args()

    judgment_dir = Path(args.judgment_dir)
    manifest_path = judgment_dir / "_sample_manifest.json"
    if not manifest_path.exists():
        raise SystemExit(
            f"missing {manifest_path}. Run scripts/build_relevance_judgment_sheet.py first."
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    annotators = manifest["annotators"]

    overrides = {}
    for item in args.sheet:
        if "=" not in item:
            raise SystemExit(f"--sheet expects LABEL=PATH, got {item!r}")
        label, path = item.split("=", 1)
        overrides[label.strip()] = Path(path.strip()).expanduser()

    # ── Read every returned sheet ────────────────────────────────────────────
    per_annotator: Dict[str, Dict[str, List[int]]] = {}
    missing: List[str] = []
    for label in annotators:
        path = overrides.get(label, judgment_dir / f"judgment_sheet_{label}.csv")
        if not path.exists():
            missing.append(f"{label}: {path}")
            continue
        grades, problems = _read_sheet(path)
        scored = sum(len(v) for v in grades.values())
        if scored == 0:
            missing.append(f"{label}: {path.name} has no scores filled in yet")
            continue
        per_annotator[label] = grades
        print(f"sheet {label}: {len(grades)} pairs, {scored} scores from {path.name}")
        for problem in problems[:5]:
            print(f"    ! {problem}")
        if len(problems) > 5:
            print(f"    ! ...and {len(problems) - 5} more issues")

    if missing:
        print()
        print("cannot proceed — these sheets are not ready:")
        for item in missing:
            print(f"  {item}")
        print()
        print("All annotators must return their sheet before agreement can be computed.")
        return 1

    # ── Intra-annotator consistency from the repeated rows ───────────────────
    consistency = {}
    for label, grades in per_annotator.items():
        repeated = {ref: g for ref, g in grades.items() if len(g) > 1}
        consistent = sum(1 for g in repeated.values() if len(set(g)) == 1)
        consistency[label] = {
            "repeated_pairs": len(repeated),
            "self_consistent": consistent,
            "rate": round(consistent / len(repeated), 4) if repeated else None,
        }

    # First judgment per pair is the one used downstream, so a repeat cannot
    # give one annotator extra weight.
    first: Dict[str, Dict[str, int]] = {
        label: {ref: g[0] for ref, g in grades.items()}
        for label, grades in per_annotator.items()
    }

    common = sorted(set.intersection(*(set(d) for d in first.values())))
    print()
    print(f"pairs judged by all {len(annotators)} annotators: {len(common)}")
    if not common:
        raise SystemExit("no pair was judged by everyone; cannot compute agreement")

    # ── Agreement ────────────────────────────────────────────────────────────
    pairwise = {}
    for i, first_label in enumerate(annotators):
        for second_label in annotators[i + 1:]:
            x = [first[first_label][ref] for ref in common]
            y = [first[second_label][ref] for ref in common]
            pairwise[f"{first_label}-{second_label}"] = {
                "cohen_kappa_linear": (
                    round(k, 4) if (k := _linear_weighted_kappa(x, y)) is not None else None
                ),
                "raw_agreement": round(_agreement_rate(list(zip(x, y))), 4),
            }

    counts_matrix = []
    for ref in common:
        counter = Counter(first[label][ref] for label in annotators)
        counts_matrix.append([counter.get(g, 0) for g in (0, 1, 2)])
    fleiss = _fleiss_kappa(counts_matrix)

    # ── Consensus labels ─────────────────────────────────────────────────────
    consensus: Dict[str, Dict[str, Any]] = {}
    for ref in common:
        grades = [first[label][ref] for label in annotators]
        label_value, rule = _consensus(grades)
        consensus[ref] = {"grade": label_value, "rule": rule, "votes": grades}

    rules_used = Counter(v["rule"] for v in consensus.values())
    unanimous = sum(1 for ref in common if len(set(first[l][ref] for l in annotators)) == 1)

    # ── Humans versus the existing keyword judge ──────────────────────────────
    hidden = manifest.get("hidden_reference", {})
    # Key name must match what build_relevance_judgment_sheet.py writes.
    weights = {
        int(grade): stratum["weight_per_sampled_pair"]
        for grade, stratum in manifest.get("stratum_weights", {}).items()
    }

    machine_vs_human = []
    by_stratum: Dict[int, List[Tuple[int, int]]] = {}
    for ref in common:
        entry = hidden.get(ref)
        if not entry:
            continue
        machine = int(entry["keyword_grade"])
        human = consensus[ref]["grade"]
        machine_vs_human.append((machine, human))
        by_stratum.setdefault(machine, []).append((machine, human))

    stratum_rates = {
        str(g): {
            "pairs": len(v),
            "agreement": round(_agreement_rate(v), 4),
            "weight": weights.get(g),
        }
        for g, v in sorted(by_stratum.items())
    }
    # Weight-corrected pool estimate: each stratum's agreement counts in
    # proportion to its share of the 5,497-pair pool, not of the sample.
    weighted_num = sum(
        (stratum_rates[str(g)]["agreement"] or 0) * len(v) * (weights.get(g) or 1)
        for g, v in by_stratum.items()
    )
    weighted_den = sum(len(v) * (weights.get(g) or 1) for g, v in by_stratum.items())

    report = {
        "metadata": {
            "annotators": annotators,
            "pairs_judged_by_all": len(common),
            "pool_size": manifest.get("pool_size"),
            "coverage_fraction": (
                round(len(common) / manifest["pool_size"], 4)
                if manifest.get("pool_size") else None
            ),
            "aggregation": manifest.get("label_aggregation"),
            "kappa_weights": {
                "fleiss": "unweighted",
                "cohen_pairwise": "linear (ordered 0/1/2 scale)",
            },
        },
        "inter_annotator": {
            "fleiss_kappa": round(fleiss, 4) if fleiss is not None else None,
            "pairwise": pairwise,
            "unanimous_pairs": unanimous,
            "unanimous_rate": round(unanimous / len(common), 4),
        },
        "intra_annotator": consistency,
        "consensus": {
            "rules_used": dict(rules_used),
            "distribution": dict(Counter(v["grade"] for v in consensus.values())),
        },
        "human_vs_keyword_judge": {
            "pairs_compared": len(machine_vs_human),
            "raw_agreement": (
                round(_agreement_rate(machine_vs_human), 4) if machine_vs_human else None
            ),
            "cohen_kappa_linear": (
                round(k, 4)
                if (
                    k := _linear_weighted_kappa(
                        [m for m, _ in machine_vs_human], [h for _, h in machine_vs_human]
                    )
                ) is not None
                else None
            ),
            "per_stratum": stratum_rates,
            "pool_weighted_agreement": (
                round(weighted_num / weighted_den, 4) if weighted_den else None
            ),
            "note": (
                "Disagreement here is the point of the exercise: it quantifies how "
                "far the keyword judge — which shares its dictionary with the query "
                "expander — departs from professional judgement."
            ),
        },
    }

    Path(args.report_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report_out).write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # ── qrels for the evaluator ───────────────────────────────────────────────
    qrels: Dict[str, Dict[str, int]] = {}
    for ref, entry in consensus.items():
        if entry["grade"] <= 0:
            continue  # only non-zero grades are stored; a miss implies 0
        case_id, chunk_id = ref.split("::", 1)
        qrels.setdefault(case_id, {})[chunk_id] = entry["grade"]

    # The evaluator's cache check (_build_or_load_corpus_qrels) accepts a qrels
    # file only when ground_truth_sha256, taxonomy_sha256 and num_queries all
    # match the run. If any is wrong it silently discards this file and rebuilds
    # qrels with judge_relevance() — the keyword judge these labels exist to
    # replace — so the whole annotation effort would be thrown away without a
    # warning. Compute the hashes here rather than reading them from the
    # manifest, which does not carry them, and set num_queries to the case count
    # the evaluator will pass in, not the number of cases that happen to have a
    # non-zero label.
    ground_truth_path = ROOT / "data/expanded_ground_truth.json"
    taxonomy_path = ROOT / "data/problem_codes.json"
    total_cases = len(
        [
            case
            for case in json.loads(ground_truth_path.read_text(encoding="utf-8"))["cases"]
            if case.get("split") == "test"
        ]
    )

    qrels_payload = {
        "metadata": {
            "version": "1.0",
            "evaluation_unit": "chunk",
            "relevant_threshold": 1,
            "judgment_method": "human_expert_consensus",
            "judgment_scale": {
                "0": "not_relevant",
                "1": "partially_relevant",
                "2": "highly_relevant",
            },
            # The question the annotators were actually asked, recorded here so a
            # reader of the artifact knows what the labels mean without going back
            # to the instructions. Deliberately problem-relevance, not
            # actionability: this system detects social problems in case text and
            # retrieves reference documents about them — it does not produce care
            # plans, so labels asking "could I act on this?" would measure a
            # capability the thesis does not claim. Under this criterion a bare
            # code definition scores 2 when it names the case's problem precisely.
            "judgment_criterion": (
                "Is this document about a problem that appears in this case? "
                "Judged on problem-relevance, NOT on whether the document "
                "prescribes an action."
            ),
            "annotators": annotators,
            "annotator_qualification": "social workers",
            "aggregation": manifest.get("label_aggregation"),
            "fleiss_kappa": report["inter_annotator"]["fleiss_kappa"],
            # Required by the evaluator's cache check — see note above.
            "num_queries": total_cases,
            "ground_truth_sha256": _sha256_file(ground_truth_path),
            "taxonomy_sha256": _sha256_file(taxonomy_path),
            # Descriptive, not part of the cache check.
            "queries_with_relevant_chunk": len(qrels),
            "judged_pairs": len(common),
            "pool_size": manifest.get("pool_size"),
            "coverage_note": (
                f"Covers {len(common)} of {manifest.get('pool_size')} pooled pairs "
                "(stratified sample). Pairs outside this set carry NO human "
                "judgement — do not treat a missing entry here as a judged 0 when "
                "reporting coverage."
            ),
            "sampling": {
                "stratum_plan": manifest.get("stratum_plan"),
                "stratum_weights": manifest.get("stratum_weights"),
                "random_seed": manifest.get("random_seed"),
            },
        },
        "qrels": qrels,
    }
    Path(args.qrels_out).write_text(
        json.dumps(qrels_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # ── Summary ──────────────────────────────────────────────────────────────
    print()
    print("=" * 72)
    print("INTER-ANNOTATOR AGREEMENT")
    fk = report["inter_annotator"]["fleiss_kappa"]
    print(f"  Fleiss' kappa            : {fk if fk is not None else 'n/a'}")
    for pair, stats in pairwise.items():
        print(
            f"  Cohen's kappa {pair:8s}  : {stats['cohen_kappa_linear']}"
            f"   (raw agreement {stats['raw_agreement']})"
        )
    print(
        f"  unanimous on             : {unanimous}/{len(common)} pairs "
        f"({report['inter_annotator']['unanimous_rate']:.1%})"
    )
    print()
    print("SELF-CONSISTENCY (from the repeated rows)")
    for label, stats in consistency.items():
        print(
            f"  {label}: {stats['self_consistent']}/{stats['repeated_pairs']} "
            f"consistent (rate {stats['rate']})"
        )
    print()
    print("CONSENSUS LABELS")
    for rule, n in rules_used.items():
        print(f"  {rule:24s} {n}")
    print(f"  grade distribution       : {report['consensus']['distribution']}")
    print()
    print("HUMAN CONSENSUS vs KEYWORD JUDGE")
    mvh = report["human_vs_keyword_judge"]
    print(f"  raw agreement            : {mvh['raw_agreement']}")
    print(f"  Cohen's kappa (linear)   : {mvh['cohen_kappa_linear']}")
    print(f"  pool-weighted agreement  : {mvh['pool_weighted_agreement']}")
    for stratum, stats in mvh["per_stratum"].items():
        print(
            f"    keyword grade {stratum}: agreement {stats['agreement']} "
            f"on {stats['pairs']} pairs (pool weight x{stats['weight']})"
        )
    print()
    print(f"report written to : {args.report_out}")
    print(f"qrels written to  : {args.qrels_out}")
    print(f"  {len(qrels)} queries with at least one relevant chunk")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
