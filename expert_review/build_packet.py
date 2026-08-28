"""Build a blinded annotation packet for expert review.

This is the human-in-the-loop half of the evaluation and it deliberately
produces **empty judgement columns**. Nothing in this repository may fill them
in: the whole point of the exercise is that the labels come from qualified
social workers, not from the system under test or from a language model.

Design decisions that make the resulting labels usable as evidence
------------------------------------------------------------------

*Blinding.* Each row shows one candidate problem code against one case. Rows are
shuffled within a case and carry no indication of provenance, so an annotator
cannot tell whether a code came from L1, from L1+L2, or from the existing
synthetic ground truth. Arm attribution is kept in a separate key file that the
annotators never see.

*Candidate pool.* The pool is the union of L1's output, L1+L2's output and the
synthetic gold list. Including the gold codes means the exercise simultaneously
audits the synthetic ground truth itself — if experts reject codes the synthetic
data asserts, that is a finding about the benchmark, not just about the system.

*Free recall.* Verification alone can never surface a problem that every arm
missed, so a second worksheet asks the annotator to list any further codes they
consider present. Recall against experts is only estimable with that section.

*Stratification.* Cases are sampled without replacement, stratified by
complexity and category, so the subsample mirrors the split it is drawn from.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_SAMPLE_SIZE = 30
DEFAULT_SEED = 20260828

VERIFICATION_HEADER = [
    "annotation_id",
    "case_id",
    "case_text",
    "code",
    "code_name",
    "code_category",
    "code_indicators",
    "judgement",       # expert fills: present | absent | uncertain
    "confidence_1_5",  # expert fills
    "notes",           # expert fills
]

FREE_RECALL_HEADER = [
    "case_id",
    "case_text",
    "additional_code",   # expert fills
    "additional_reason", # expert fills
    "confidence_1_5",    # expert fills
]


def stratified_sample(
    cases: Sequence[Mapping],
    size: int,
    seed: int,
    strata_keys: Sequence[str] = ("complexity", "category"),
) -> List[Mapping]:
    """Proportional allocation across strata, with a deterministic seed.

    Largest-remainder allocation keeps the stratum proportions as close to the
    source split as an integer sample allows; leftovers go to the largest strata.
    """
    if size >= len(cases):
        return list(cases)

    rng = random.Random(seed)
    buckets: Dict[tuple, List[Mapping]] = defaultdict(list)
    for case in cases:
        buckets[tuple(str(case.get(k) or "") for k in strata_keys)].append(case)

    total = len(cases)
    exact = {key: size * len(rows) / total for key, rows in buckets.items()}
    allocation = {key: int(value) for key, value in exact.items()}

    remainder = size - sum(allocation.values())
    by_fraction = sorted(
        exact, key=lambda k: (exact[k] - allocation[k], len(buckets[k])), reverse=True
    )
    for key in by_fraction[:remainder]:
        allocation[key] += 1

    sample: List[Mapping] = []
    for key, rows in buckets.items():
        take = min(allocation.get(key, 0), len(rows))
        if take:
            sample.extend(rng.sample(rows, take))

    rng.shuffle(sample)
    return sample


def _indicator_summary(entry: Mapping, limit: int = 8) -> str:
    keywords = entry.get("keywords") or []
    if not isinstance(keywords, list):
        return ""
    shown = [str(k) for k in keywords[:limit]]
    suffix = f" (+{len(keywords) - limit} more)" if len(keywords) > limit else ""
    return ", ".join(shown) + suffix


def load_case_texts(ground_truth: Path) -> Dict[str, str]:
    """Case id -> narrative. Predictions reference cases; they do not copy them."""
    payload = json.loads(ground_truth.read_text(encoding="utf-8"))
    cases = payload["cases"] if isinstance(payload, dict) else payload
    return {
        str(c.get("case_id")): str(c.get("case_description") or "")
        for c in cases
        if c.get("case_id")
    }


def build_packet(
    predictions: Sequence[Mapping],
    taxonomy: Mapping[str, Mapping],
    case_texts: Mapping[str, str],
    sample_size: int,
    seed: int,
    out_dir: Path,
    annotators: Sequence[str],
) -> Dict[str, object]:
    missing_text = [
        str(p.get("case_id"))
        for p in predictions
        if not (case_texts.get(str(p.get("case_id"))) or "").strip()
    ]
    if missing_text:
        raise ValueError(
            f"{len(missing_text)} case(s) have no narrative text "
            f"(e.g. {missing_text[:5]}). Annotators cannot judge a case they "
            f"cannot read — check that --ground-truth matches these predictions."
        )

    sample = stratified_sample(predictions, sample_size, seed)
    rng = random.Random(seed + 1)

    verification_rows: List[Dict[str, str]] = []
    free_recall_rows: List[Dict[str, str]] = []
    key_rows: List[Dict[str, object]] = []

    for case in sample:
        case_id = str(case.get("case_id", ""))
        text = case_texts[case_id]

        gold = [str(c) for c in case.get("gold_codes", [])]
        l1 = [str(c) for c in case.get("l1_codes", [])]
        h2l = [str(c) for c in case.get("h2l_codes", [])]
        candidates = sorted({*gold, *l1, *h2l})
        rng.shuffle(candidates)

        for position, code in enumerate(candidates, 1):
            entry = taxonomy.get(code, {})
            annotation_id = f"{case_id}::{position:02d}"
            verification_rows.append(
                {
                    "annotation_id": annotation_id,
                    "case_id": case_id,
                    "case_text": text,
                    "code": code,
                    "code_name": str(entry.get("name", "")),
                    "code_category": str(entry.get("category", "")),
                    "code_indicators": _indicator_summary(entry),
                    "judgement": "",
                    "confidence_1_5": "",
                    "notes": "",
                }
            )
            # Provenance stays out of the annotator-facing file.
            key_rows.append(
                {
                    "annotation_id": annotation_id,
                    "case_id": case_id,
                    "code": code,
                    "in_synthetic_gold": code in gold,
                    "in_l1": code in l1,
                    "in_h2l": code in h2l,
                }
            )

        free_recall_rows.append(
            {
                "case_id": case_id,
                "case_text": text,
                "additional_code": "",
                "additional_reason": "",
                "confidence_1_5": "",
            }
        )

    out_dir.mkdir(parents=True, exist_ok=True)

    def write_csv(path: Path, header: Sequence[str], rows: Iterable[Mapping]) -> None:
        # utf-8-sig so Excel on Windows renders Thai correctly.
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(header))
            writer.writeheader()
            writer.writerows(rows)

    written: List[str] = []
    for annotator in annotators:
        folder = out_dir / f"annotator_{annotator}"
        folder.mkdir(parents=True, exist_ok=True)
        write_csv(folder / "part_a_verification.csv", VERIFICATION_HEADER, verification_rows)
        write_csv(folder / "part_b_free_recall.csv", FREE_RECALL_HEADER, free_recall_rows)
        written.append(str(folder))

    key_path = out_dir / "_provenance_key.json"
    key_path.write_text(
        json.dumps(
            {
                "warning": "Do NOT share with annotators — reveals arm provenance.",
                "rows": key_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "sample_size": len(sample),
        "population_size": len(predictions),
        "cases": [str(c.get("case_id")) for c in sample],
        "verification_rows": len(verification_rows),
        "judgements_per_annotator": len(verification_rows),
        "annotators": list(annotators),
        "packets": written,
        "provenance_key": str(key_path),
        "labels_status": "EMPTY — to be completed independently by qualified experts",
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "predictions", type=Path, help="prediction JSONL from h2l.run_detection"
    )
    parser.add_argument("--taxonomy", type=Path, default=ROOT / "data" / "problem_codes.json")
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=ROOT / "data" / "expanded_ground_truth.json",
        help="source of the case narratives shown to annotators",
    )
    parser.add_argument("--out-dir", type=Path, default=ROOT / "expert_review" / "packet")
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--annotators",
        nargs="+",
        default=["A", "B"],
        help="identifiers for the independent annotators (>=2 required for IAA)",
    )
    args = parser.parse_args(argv)

    if len(args.annotators) < 2:
        parser.error("at least two annotators are required to estimate agreement")

    predictions = [
        json.loads(line)
        for line in args.predictions.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    taxonomy = json.loads(args.taxonomy.read_text(encoding="utf-8"))

    manifest = build_packet(
        predictions=predictions,
        taxonomy=taxonomy,
        case_texts=load_case_texts(args.ground_truth),
        sample_size=args.sample_size,
        seed=args.seed,
        out_dir=args.out_dir,
        annotators=args.annotators,
    )

    print(
        f"Annotation packet built\n"
        f"  cases sampled     : {manifest['sample_size']} of {manifest['population_size']}\n"
        f"  judgements each   : {manifest['judgements_per_annotator']}\n"
        f"  annotators        : {', '.join(manifest['annotators'])}\n"
        f"  packets           : {args.out_dir}\n"
        f"  provenance key    : {manifest['provenance_key']} (keep private)\n\n"
        f"Judgement columns are intentionally empty. Hand each folder to one "
        f"expert, collect the completed CSVs, then run expert_review/score_agreement.py."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
