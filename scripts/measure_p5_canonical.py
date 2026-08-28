#!/usr/bin/env python3
"""Measure P5 with the repository's notation-aware code matcher.

P5 is intentionally evaluated as an A/B option.  It remains disabled by
default until the canonical F1 is no worse than the P5-off configuration.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Iterable, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from h2l.detector import L1ContextAwareDetector  # noqa: E402
from scripts.compare_l2_models import _set_metrics  # noqa: E402


def _gold_codes(case: dict) -> list[str]:
    expected = case.get("expected_diagnosis") or {}
    problem_list = expected.get("problem_list") or case.get("problem_list") or []
    codes = [item.get("code") if isinstance(item, dict) else item for item in problem_list]
    return list(dict.fromkeys(str(code) for code in codes if code))


def _test_cases() -> Iterable[dict]:
    payload = json.loads((ROOT / "data/expanded_ground_truth.json").read_text(encoding="utf-8"))
    cases = payload.get("cases", payload) if isinstance(payload, dict) else payload
    return (case for case in cases if case.get("split") == "test")


def measure(allow_exclusive_derived_only: bool) -> dict[str, float | int]:
    detector = L1ContextAwareDetector(
        taxonomy_path=str(ROOT / "data/problem_codes.json"),
        allow_exclusive_derived_only=allow_exclusive_derived_only,
    )
    tp = fp = fn = 0
    for case in _test_cases():
        problems, _ = detector.detect(case.get("case_description", ""))
        result = _set_metrics(_gold_codes(case), [problem.code for problem in problems])
        tp += result["tp"]
        fp += result["fp"]
        fn += result["fn"]

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def main() -> int:
    logging.disable(logging.CRITICAL)
    off = measure(False)
    on = measure(True)
    print("P5 OFF (derived-only evidence rejected):", off)
    print("P5 ON  (exclusive derived-only evidence):", on)
    print(f"canonical F1 delta (ON - OFF): {on['f1'] - off['f1']:+.4f}")
    print("VERDICT:", "KEEP P5" if on["f1"] >= off["f1"] else "DROP P5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
