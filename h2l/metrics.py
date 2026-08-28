"""Canonical set-based detection metrics for H2L problem detection.

Two properties matter for defensible numbers and both are easy to get wrong:

1. **Notation-aware matching.** The taxonomy mixes ICD ranges (``X60-X84``),
   parent codes (``F32``) and children (``F32.1``). Plain string equality scores
   a correct ``F32.1`` against a gold ``F32`` as one false positive *and* one
   false negative. :func:`match_codes` treats hierarchically equivalent codes as
   a match via :func:`h2l.detector.codes_refer_to_same_problem`.

2. **One-to-one matching.** A single predicted range must not claim credit for
   several gold codes it happens to subsume. Matching is therefore a maximum
   bipartite matching, not a per-code lookup — greedy pairing can undercount
   true positives when a prediction is compatible with more than one gold code.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Sequence, Set, Tuple

from h2l.detector import codes_refer_to_same_problem

__all__ = [
    "MatchResult",
    "match_codes",
    "case_metrics",
    "fbeta",
    "aggregate_metrics",
    "expected_codes",
]


@dataclass(frozen=True)
class MatchResult:
    """Outcome of aligning one case's predicted codes against gold codes."""

    matched: Tuple[Tuple[str, str], ...]
    unmatched_gold: Tuple[str, ...]
    unmatched_pred: Tuple[str, ...]

    @property
    def tp(self) -> int:
        return len(self.matched)

    @property
    def fn(self) -> int:
        return len(self.unmatched_gold)

    @property
    def fp(self) -> int:
        return len(self.unmatched_pred)


def _compatible(gold: str, pred: str) -> bool:
    return gold == pred or codes_refer_to_same_problem(gold, pred)


def match_codes(gold: Iterable[str], predicted: Iterable[str]) -> MatchResult:
    """Align predicted codes to gold codes, one-to-one, notation-aware.

    Exact string matches are locked in first so that an available literal pair is
    never sacrificed to a looser hierarchical one. The remainder is solved as a
    maximum bipartite matching (Kuhn's augmenting-path algorithm); case-level
    code counts are small, so the cubic worst case is irrelevant here.
    """
    gold_set = {str(c) for c in gold if c}
    pred_set = {str(c) for c in predicted if c}

    exact = sorted(gold_set & pred_set)
    matched: List[Tuple[str, str]] = [(c, c) for c in exact]

    free_gold = sorted(gold_set - set(exact))
    free_pred = sorted(pred_set - set(exact))

    # adjacency: gold index -> compatible free-prediction indices
    adjacency: List[List[int]] = [
        [j for j, p in enumerate(free_pred) if _compatible(g, p)] for g in free_gold
    ]

    pred_to_gold: Dict[int, int] = {}

    def augment(g_idx: int, seen: Set[int]) -> bool:
        for p_idx in adjacency[g_idx]:
            if p_idx in seen:
                continue
            seen.add(p_idx)
            incumbent = pred_to_gold.get(p_idx)
            if incumbent is None or augment(incumbent, seen):
                pred_to_gold[p_idx] = g_idx
                return True
        return False

    for g_idx in range(len(free_gold)):
        augment(g_idx, set())

    claimed_gold = set()
    for p_idx, g_idx in pred_to_gold.items():
        matched.append((free_gold[g_idx], free_pred[p_idx]))
        claimed_gold.add(g_idx)

    unmatched_gold = tuple(
        g for i, g in enumerate(free_gold) if i not in claimed_gold
    )
    unmatched_pred = tuple(
        p for j, p in enumerate(free_pred) if j not in pred_to_gold
    )

    return MatchResult(
        matched=tuple(sorted(matched)),
        unmatched_gold=unmatched_gold,
        unmatched_pred=unmatched_pred,
    )


def _prf(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def fbeta(precision: float, recall: float, beta: float = 1.0) -> float:
    """F-measure with recall weighted ``beta`` times as heavily as precision.

    Screening instruments are conventionally tuned with ``beta = 2``: a missed
    problem costs far more than a flagged one a practitioner can dismiss in
    seconds. Reporting F2 alongside F1 makes that priority explicit instead of
    leaving it as an unstated assumption behind a single headline number.
    """
    b2 = beta * beta
    denominator = b2 * precision + recall
    return (1 + b2) * precision * recall / denominator if denominator else 0.0


def case_metrics(gold: Iterable[str], predicted: Iterable[str]) -> Dict[str, object]:
    """Per-case counts and scores. Used both for reporting and paired tests."""
    result = match_codes(gold, predicted)
    precision, recall, f1 = _prf(result.tp, result.fp, result.fn)
    denominator = result.tp + result.fp + result.fn
    return {
        "tp": result.tp,
        "fp": result.fp,
        "fn": result.fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "f2": fbeta(precision, recall, beta=2.0),
        # An empty gold set matched by an empty prediction is a perfect call,
        # so Jaccard is defined as 1.0 rather than 0/0.
        "jaccard": result.tp / denominator if denominator else 1.0,
        "exact_match": float(result.fp == 0 and result.fn == 0),
        "matched": [list(pair) for pair in result.matched],
        "missed": list(result.unmatched_gold),
        "spurious": list(result.unmatched_pred),
    }


def aggregate_metrics(records: Sequence[Mapping[str, object]]) -> Dict[str, object]:
    """Corpus-level summary.

    Reports both averaging schemes because they answer different questions:
    micro weights every problem equally (overall workload accuracy), macro
    weights every case equally (per-client experience, and the quantity the
    paired significance tests operate on).
    """
    if not records:
        return {"cases": 0}

    tp = sum(int(r["tp"]) for r in records)
    fp = sum(int(r["fp"]) for r in records)
    fn = sum(int(r["fn"]) for r in records)
    micro_p, micro_r, micro_f1 = _prf(tp, fp, fn)

    n = len(records)
    macro_p = sum(float(r["precision"]) for r in records) / n
    macro_r = sum(float(r["recall"]) for r in records) / n
    macro_f1 = sum(float(r["f1"]) for r in records) / n
    macro_f2 = sum(float(r.get("f2", 0.0)) for r in records) / n

    return {
        "cases": n,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "gold_total": tp + fn,
        "predicted_total": tp + fp,
        "micro_precision": micro_p,
        "micro_recall": micro_r,
        "micro_f1": micro_f1,
        "micro_f2": fbeta(micro_p, micro_r, beta=2.0),
        "macro_precision": macro_p,
        "macro_recall": macro_r,
        "macro_f1": macro_f1,
        "macro_f2": macro_f2,
        "mean_jaccard": sum(float(r["jaccard"]) for r in records) / n,
        "exact_match_rate": sum(float(r["exact_match"]) for r in records) / n,
    }


def expected_codes(case: Mapping[str, object]) -> List[str]:
    """Gold codes for a ground-truth case, order-preserving and de-duplicated."""
    diagnosis = case.get("expected_diagnosis") or {}
    problems = diagnosis.get("problem_list") if isinstance(diagnosis, Mapping) else None
    if problems is None:
        problems = case.get("problem_list", [])
    codes: List[str] = []
    for item in problems or []:
        code = item.get("code") if isinstance(item, Mapping) else item
        if code:
            codes.append(str(code))
    return list(dict.fromkeys(codes))
