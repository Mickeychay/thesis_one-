#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Migrate ADV_TEMPORAL_ACTOR_001 onto the schema the other 225 cases use.

The problem
-----------
One case in data/expanded_ground_truth.json was added with an older field layout.
It carries `problem_list` / `expected_problems` at the top level, where every
other case carries `expected_diagnosis.problem_list`. All eight evaluation
entry points read the latter:

    eval/evaluate_h2l_proper.py, eval/ablation_study.py, eval/baselines.py,
    eval/run_benchmark.py, eval/sensitivity_analysis.py,
    eval/evaluate_sentence_polarity.py, eval/expert_validation.py,
    run_thesis_comparative_benchmark.py

so for this case they all see an empty gold set. It sits in the test split, which
means every reported metric has been computed with one of its 101 cases silently
contributing zero relevant codes — a case that cannot be retrieved correctly
because nothing counts as correct.

Its `category` is also `['02']` (a list) where the other 225 are strings. That is
what makes split_ground_truth.py raise `TypeError: unhashable type: 'list'`, so
the train/test split every chapter-4 table depends on could not be regenerated.

What this does
--------------
Rewrites that one case into the standard layout, preserving its content exactly:

    problem_list + expected_problems  ->  expected_diagnosis.problem_list
    slice                             ->  evaluation_slice
    augmentation_type                 ->  augmentation.type
    category: ['02']                  ->  category: 'adversarial_l2_test'
    false_positives_to_avoid          ->  kept, and also recorded as
                                          augmentation.false_trigger_code

`category` is set to the value its sibling adversarial cases use rather than
`'02'`, because the field holds a case-type label ('adversarial_l2_test'), not a
taxonomy code — `['02']` looks like a problem-code fragment that landed in the
wrong field.

Deliberately conservative
-------------------------
Nothing is invented. Severity, evidence and rationale come from the case's own
`expected_problems` block. Fields the other cases have but this one lacks
(`relevant_keywords`, `is_negated`, `polarity_type`) are left absent rather than
guessed: a wrong keyword list would feed the relevance judge, and a wrong
`is_negated` flag would misclassify the case in the polarity slice.

Consequence for reported numbers
--------------------------------
This changes the gold set of one test case from empty to `['0206']`, so every
metric computed over the test split shifts slightly. Reported tables must be
regenerated, and until they are, the affected numbers are the pre-migration ones.
That is recorded in docs/REPRODUCING_RESULTS.md.

Usage
-----
    python scripts/migrate_legacy_case_schema.py --dry-run   # show the rewrite
    python scripts/migrate_legacy_case_schema.py             # apply it
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
GROUND_TRUTH = ROOT / "data" / "expanded_ground_truth.json"

# The single case known to use the legacy layout. Named explicitly rather than
# detected by shape, so this script cannot quietly rewrite something else.
TARGET_CASE_ID = "ADV_TEMPORAL_ACTOR_001"

# The case-type label its sibling adversarial cases carry.
SIBLING_CATEGORY = "adversarial_l2_test"


def _find_case(cases: List[Dict[str, Any]], case_id: str) -> Dict[str, Any]:
    for case in cases:
        if case.get("case_id") == case_id:
            return case
    raise SystemExit(f"{case_id} not found in {GROUND_TRUTH}")


def _needs_migration(case: Dict[str, Any]) -> bool:
    return "expected_diagnosis" not in case or isinstance(case.get("category"), list)


def _build_problem_list(case: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Convert legacy expected_problems into the standard problem_list shape.

    Field names follow what the other 225 cases use, so downstream readers
    (`p['code']`, `p['severity']`) work without special-casing.
    """
    codes = case.get("problem_list") or []
    details = case.get("expected_problems") or {}
    problems = []
    for code in codes:
        info = details.get(code, {})
        entry: Dict[str, Any] = {"code": code}
        # Only carry fields the source actually has — no defaults invented.
        if "name" in info:
            entry["category"] = info["name"]
        if "severity" in info:
            entry["severity"] = info["severity"]
        if "code_type" in info:
            entry["code_type"] = info["code_type"]
        if "evidence" in info:
            entry["details"] = info["evidence"]
        if "rationale" in info:
            entry["rationale"] = info["rationale"]
        if "confidence" in info:
            entry["confidence"] = info["confidence"]
        problems.append(entry)
    return problems


def migrate(case: Dict[str, Any]) -> Dict[str, Any]:
    """Return the rewritten case. Does not mutate the input."""
    updated = dict(case)

    problem_list = _build_problem_list(case)
    updated["expected_diagnosis"] = {"problem_list": problem_list}

    # category holds a case-type label, not a taxonomy code.
    if isinstance(updated.get("category"), list):
        updated["category"] = SIBLING_CATEGORY

    if "slice" in updated and "evaluation_slice" not in updated:
        updated["evaluation_slice"] = updated["slice"]

    augmentation: Dict[str, Any] = dict(updated.get("augmentation") or {})
    if updated.get("augmentation_type") and "type" not in augmentation:
        augmentation["type"] = updated["augmentation_type"]
    false_triggers = updated.get("false_positives_to_avoid")
    if false_triggers and "false_trigger_code" not in augmentation:
        # Other adversarial cases store a single code string here; the legacy
        # field is a {code: reason} mapping, so take the code(s) and keep the
        # reasons where they already live rather than shoving a dict into a
        # field that downstream readers expect to be a string.
        if isinstance(false_triggers, dict):
            codes = sorted(false_triggers)
            augmentation["false_trigger_code"] = codes[0] if len(codes) == 1 else codes
        elif isinstance(false_triggers, list):
            augmentation["false_trigger_code"] = (
                false_triggers[0] if len(false_triggers) == 1 else false_triggers
            )
        else:
            augmentation["false_trigger_code"] = false_triggers
    if augmentation:
        updated["augmentation"] = augmentation

    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ground-truth", default=str(GROUND_TRUTH))
    parser.add_argument("--case-id", default=TARGET_CASE_ID)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the rewrite without touching the file",
    )
    args = parser.parse_args()

    path = Path(args.ground_truth)
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload["cases"]
    case = _find_case(cases, args.case_id)

    if not _needs_migration(case):
        print(f"{args.case_id} already uses the standard schema; nothing to do.")
        return 0

    updated = migrate(case)

    print(f"=== {args.case_id} ===")
    print(f"  split                : {updated.get('split')}")
    print(f"  category             : {case.get('category')!r} -> {updated.get('category')!r}")
    print(f"  evaluation_slice     : {updated.get('evaluation_slice')!r}")
    print(f"  augmentation         : {updated.get('augmentation')}")
    gold_before = (case.get("expected_diagnosis") or {}).get("problem_list", [])
    gold_after = updated["expected_diagnosis"]["problem_list"]
    print(f"  gold codes visible   : {[p.get('code') for p in gold_before]} "
          f"-> {[p.get('code') for p in gold_after]}")
    for problem in gold_after:
        print(f"    {problem['code']}: {json.dumps(problem, ensure_ascii=False)[:150]}")

    if args.dry_run:
        print("\n--dry-run: no file written.")
        return 0

    backup = path.with_suffix(path.suffix + ".pre_schema_migration")
    if not backup.exists():
        shutil.copy2(path, backup)
        print(f"\nbackup written to {backup.name}")

    for index, existing in enumerate(cases):
        if existing.get("case_id") == args.case_id:
            cases[index] = updated
            break

    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{path} updated.")
    print(
        "\nThis changes one test case's gold set from empty to "
        f"{[p.get('code') for p in gold_after]}, so every metric over the test "
        "split shifts. Regenerate the reported tables before citing them."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
