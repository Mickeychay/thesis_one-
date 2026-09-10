#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dataset schema consistency, and the two bugs that came from breaking it.

One case, ADV_TEMPORAL_ACTOR_001, was added with an older field layout than the
other 225. Two distinct failures followed, which is why this is a test and not
just a fixed file:

1. Its gold codes are invisible. It carries `problem_list` at the top level, while
   all eight evaluation entry points read `expected_diagnosis.problem_list`. It
   sits in the test split, so every reported metric was computed with one of its
   101 cases contributing no relevant codes — a case where nothing can count as
   correct.

2. `split_ground_truth.py` cannot run. Its `category` is `['02']` (a list) where
   the others are strings, and the split bins cases by category, so the script
   raised `TypeError: unhashable type: 'list'` — meaning the train/test split that
   every chapter-4 table depends on could not be regenerated or audited.

These tests assert the invariants rather than the fix, so a case added later with
the same shape fails here instead of quietly skewing a table.
"""

import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

GROUND_TRUTH = ROOT / "data" / "expanded_ground_truth.json"

# ADV_TEMPORAL_ACTOR_001 is knowingly still on the legacy layout: migrating it
# changes one test case's gold set from empty to ['0206'], which shifts every
# metric over the test split (+1 of 191 gold codes, 0.52%). The migration is
# scripted and dry-run-verified but deliberately not applied yet, so it lands
# together with the benchmark re-run rather than leaving the committed artifacts
# describing a dataset that no longer exists.
KNOWN_LEGACY_CASES = {"ADV_TEMPORAL_ACTOR_001"}


@pytest.fixture(scope="module")
def cases():
    return json.loads(GROUND_TRUTH.read_text(encoding="utf-8"))["cases"]


def test_category_is_a_string_everywhere_except_known_legacy(cases):
    """A list-valued category breaks split_ground_truth.py's binning."""
    offenders = {
        case["case_id"]
        for case in cases
        if not isinstance(case.get("category"), str)
    }
    assert offenders <= KNOWN_LEGACY_CASES, (
        "these cases have a non-string category, which makes "
        f"split_ground_truth.py raise TypeError: {sorted(offenders - KNOWN_LEGACY_CASES)}"
    )


def test_gold_codes_are_reachable_where_the_evaluators_look(cases):
    """No case may hide gold codes outside expected_diagnosis.problem_list.

    Every evaluator reads that path, so a case holding codes anywhere else
    contributes zero relevant documents and cannot be retrieved correctly.

    This is narrower than "expected_diagnosis must exist". Three cases lack the
    field, but only one is a defect:

      NEG_LH_NEG, NEG_LM_NEG  true negatives (is_negated=True, no gold codes
                              anywhere). A missing block and an empty
                              problem_list score identically, so nothing is lost —
                              compare NEG_SM_NEG, which spells the same intent as
                              problem_list: [].
      ADV_TEMPORAL_ACTOR_001  holds problem_list: ['0206'] at the top level. That
                              code is real and invisible to every evaluator.

    So the invariant is about codes going missing, not about field presence.
    """
    hiding = {
        case["case_id"]
        for case in cases
        if "expected_diagnosis" not in case and (case.get("problem_list") or case.get("expected_problems"))
    }
    assert hiding <= KNOWN_LEGACY_CASES, (
        "these cases keep gold codes outside expected_diagnosis.problem_list, so "
        "every evaluator scores them as having no correct answer: "
        f"{sorted(hiding - KNOWN_LEGACY_CASES)}"
    )


def test_test_split_cases_without_gold_codes_are_genuine_true_negatives(cases):
    """In the test split, a case with no gold codes must be a negation case.

    Otherwise an unlabelled case is indistinguishable from a deliberate true
    negative, and both silently depress recall in the reported metrics.

    Scoped to the test split on purpose. Ten train-split cases also carry no gold
    codes — the `*_SIM_01` family, produced by `complexity_reduction`
    augmentation, which trims a case to its opening clause ("เด็กชายอายุ 9 ปี",
    16 characters) to probe behaviour on thin input. Their parents keep the full
    text and labels, e.g. CHILD_002_SIM_01 vs CHILD_002 with six gold codes. They
    are development material and contribute to no reported figure, so requiring an
    is_negated flag on them would be wrong.
    """
    suspicious = []
    for case in cases:
        if case["case_id"] in KNOWN_LEGACY_CASES:
            continue
        if case.get("split") != "test":
            continue
        standard = (case.get("expected_diagnosis") or {}).get("problem_list")
        legacy = case.get("problem_list")
        if standard or legacy:
            continue
        if not case.get("is_negated"):
            suspicious.append(case["case_id"])
    assert suspicious == [], (
        "these test-split cases carry no gold codes and are not marked "
        f"is_negated, so it is unclear whether that is intended: {suspicious}"
    )


def test_augmented_cases_stay_out_of_the_test_split(cases):
    """Augmented variants must not leak into the split the thesis reports on.

    The `*_SIM_01` cases are deliberately degraded (text trimmed to a single
    clause) and unlabelled. Scoring them would depress recall for reasons that
    have nothing to do with the system.
    """
    leaked = [
        case["case_id"]
        for case in cases
        if "_SIM_" in case["case_id"] and case.get("split") == "test"
    ]
    assert leaked == [], (
        f"complexity-reduction variants appear in the test split: {leaked}"
    )


def test_legacy_cases_do_not_silently_lose_their_gold_codes(cases):
    """A legacy case must still hold its codes somewhere, so the migration has
    something to move. If this fails the data is lost, not just misplaced.
    """
    by_id = {case["case_id"]: case for case in cases}
    for case_id in KNOWN_LEGACY_CASES:
        if case_id not in by_id:
            continue  # removed from the dataset entirely; nothing to protect
        case = by_id[case_id]
        legacy_codes = case.get("problem_list") or []
        standard = (case.get("expected_diagnosis") or {}).get("problem_list") or []
        assert legacy_codes or standard, (
            f"{case_id} has no gold codes in either layout — the migration would "
            "have nothing to recover"
        )


def test_the_known_legacy_case_is_a_single_documented_exception(cases):
    """Keep the allow-list honest: it must not quietly grow."""
    assert len(KNOWN_LEGACY_CASES) == 1, (
        "more than one case is exempted from the schema invariants; each "
        "exemption needs its own justification"
    )
    ids = {case["case_id"] for case in cases}
    stale = KNOWN_LEGACY_CASES - ids
    assert not stale, (
        f"KNOWN_LEGACY_CASES names cases that no longer exist: {sorted(stale)}. "
        "If the migration ran, remove them from the allow-list so the invariants "
        "apply to the whole dataset."
    )


def test_split_ground_truth_points_at_the_real_dataset():
    """Its default was 'expanded_ground_truth.json', which does not exist at the
    repo root, so the script failed with FileNotFoundError before doing anything.
    """
    source = (ROOT / "split_ground_truth.py").read_text(encoding="utf-8")
    assert 'default="data/expanded_ground_truth.json"' in source, (
        "split_ground_truth.py's --ground-truth default does not point at data/"
    )


def test_expected_diagnosis_entries_carry_a_code(cases):
    """Downstream readers index p['code'] directly; a missing key would raise
    mid-run rather than at load time.
    """
    offenders = []
    for case in cases:
        for problem in (case.get("expected_diagnosis") or {}).get("problem_list", []):
            if not problem.get("code"):
                offenders.append(case["case_id"])
                break
    assert offenders == [], f"gold entries without a code in: {offenders}"


def test_split_labels_are_the_expected_two(cases):
    """A stray split value would silently shrink whichever set the evaluator asks
    for, changing n without any error.
    """
    counts = Counter(case.get("split") for case in cases)
    assert set(counts) == {"train", "test"}, f"unexpected split labels: {dict(counts)}"
    assert counts["test"] == 101, f"test split is {counts['test']}, expected 101"
    assert counts["train"] == 125, f"train split is {counts['train']}, expected 125"
