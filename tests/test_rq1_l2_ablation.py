"""Guards for RQ1's L2 ablation.

RQ1 previously varied H2LConfigV3.L1_WEIGHT_BETA (0.3 vs 1.0) to represent
"L2 on vs off". That parameter is never read by any scoring function, so both
arms ran the identical pipeline and produced byte-identical metrics on all 95
test cases — a false null result. These tests pin the corrected behaviour:
L2 is ablated at detection time via use_l2, and the failure modes that
previously went unnoticed now raise or log an error.
"""

import json
import hashlib
import logging
from pathlib import Path

import pandas as pd
import pytest

from eval.ablation_study import AblationRunner, RQ1_L2Filtering


MODEL = "h2l/typhoon2-8b-instruct:latest"


class FakeDetector:
    """Records the use_l2 value it was called with."""

    def __init__(self):
        self.calls = []

    def detect_problems(self, case_text, use_l2=True):
        self.calls.append(use_l2)
        # L2 validation filters candidates, so the L1-only arm returns more.
        if use_l2:
            return [{"code": "1001", "confidence": 0.9}]
        return [
            {"code": "1001", "confidence": 0.9},
            {"code": "9999", "confidence": 0.4},
        ]


def write_ground_truth(tmp_path, case_ids):
    path = tmp_path / "ground_truth.json"
    path.write_text(
        json.dumps({
            "metadata": {"test_cases": len(case_ids)},
            "cases": [
                {
                    "case_id": case_id,
                    "split": "test",
                    "case_description": f"description for {case_id}",
                    "expected_diagnosis": {"problem_list": [{"code": "1001"}]},
                }
                for case_id in case_ids
            ],
        }),
        encoding="utf-8",
    )
    return path


def write_cache(tmp_path, case_ids):
    path = tmp_path / "matrix.json"
    path.write_text(
        json.dumps({
            "metadata": {
                "created_at": "2026-08-08T00:00:00+07:00",
                "models": [MODEL],
                "repeats": 3,
                "test_cases": len(case_ids),
                "top_k": 15,
                "retrieval_strategies": ["h2l-hybrid"],
            },
            "per_case": {
                MODEL: [
                    {
                        "case_id": case_id,
                        "repeat": 1,
                        "expected_codes": ["1001"],
                        "detected_problems": [{"code": "1001"}],
                    }
                    for case_id in case_ids
                ],
            },
        }),
        encoding="utf-8",
    )
    return path


def test_rq1_refuses_to_run_against_a_detected_problems_cache(tmp_path):
    """The cache holds one fixed L2-validated list, so both arms would match."""
    ground_truth = write_ground_truth(tmp_path, ["CASE_1"])
    cache = write_cache(tmp_path, ["CASE_1"])
    runner = AblationRunner(
        ground_truth_path=str(ground_truth),
        split="test",
        detected_problems_cache_path=str(cache),
    )

    with pytest.raises(ValueError, match="cannot run against a detected-problems cache"):
        RQ1_L2Filtering().run(runner)


def test_l1_only_condition_refuses_to_serve_cached_l2_problems(tmp_path):
    ground_truth = write_ground_truth(tmp_path, ["CASE_1"])
    cache = write_cache(tmp_path, ["CASE_1"])
    runner = AblationRunner(
        ground_truth_path=str(ground_truth),
        split="test",
        detected_problems_cache_path=str(cache),
    )
    case = {"case_id": "CASE_1", "case_description": "x"}

    with pytest.raises(ValueError, match="both arms would be identical"):
        runner.detected_problems_for_case(case, runner=None, use_l2=False)


def test_use_l2_reaches_the_detector(tmp_path):
    """Without this wiring the two RQ1 arms are the same pipeline run twice."""
    from eval.run_benchmark import EvaluationRunner

    detector = FakeDetector()
    runner = EvaluationRunner.__new__(EvaluationRunner)
    runner._ensure_detector = lambda: detector

    on = runner.detect_problems("case text", use_l2=True)
    off = runner.detect_problems("case text", use_l2=False)

    assert detector.calls == [True, False]
    assert len(on) == 1
    assert len(off) == 2


def test_detect_problems_defaults_to_using_l2():
    from eval.run_benchmark import EvaluationRunner

    detector = FakeDetector()
    runner = EvaluationRunner.__new__(EvaluationRunner)
    runner._ensure_detector = lambda: detector

    runner.detect_problems("case text")

    assert detector.calls == [True]


def test_use_l2_reaches_the_detector_in_the_runner_ablation_actually_imports(tmp_path):
    """There are two EvaluationRunner classes; ablation_study uses the other one.

    ``eval/ablation_study.py`` imports EvaluationRunner from
    ``evaluate_h2l_proper`` (with ``eval/`` on sys.path), not ``run_benchmark``.
    That wrapper did not accept or forward ``use_l2``, so every RQ needing an
    L1-only arm died with ``TypeError: ... unexpected keyword argument
    'use_l2'`` — while the tests above kept passing, because they exercise the
    other module entirely.
    """
    from eval.evaluate_h2l_proper import EvaluationRunner

    detector = FakeDetector()
    runner = EvaluationRunner.__new__(EvaluationRunner)
    runner._ensure_detector = lambda: detector

    on = runner.detect_problems("case text", use_l2=True)
    off = runner.detect_problems("case text", use_l2=False)
    runner.detect_problems("case text")  # default must be L2-on

    assert detector.calls == [True, False, True]
    assert len(on) == 1
    assert len(off) == 2


def test_both_evaluation_runners_accept_use_l2():
    """Keep the two runner wrappers from drifting apart on this parameter again."""
    import inspect

    from eval.run_benchmark import EvaluationRunner as BenchmarkRunner
    from eval.evaluate_h2l_proper import EvaluationRunner as ProperRunner

    for cls in (BenchmarkRunner, ProperRunner):
        params = inspect.signature(cls.detect_problems).parameters
        assert "use_l2" in params, f"{cls.__module__}.{cls.__name__} dropped use_l2"
        assert params["use_l2"].default is True, (
            f"{cls.__module__}.{cls.__name__} must default to running L2"
        )


def test_manipulation_check_errors_when_both_arms_detect_the_same_problems(caplog):
    """This is the exact shape of the false null result RQ1 produced before."""
    df = pd.DataFrame([
        {"variant": "L1+L2 detection", "case_id": "C1", "n_problems": 3},
        {"variant": "L1-only detection", "case_id": "C1", "n_problems": 3},
        {"variant": "L1+L2 detection", "case_id": "C2", "n_problems": 2},
        {"variant": "L1-only detection", "case_id": "C2", "n_problems": 2},
    ])

    with caplog.at_level(logging.ERROR):
        RQ1_L2Filtering._manipulation_check(df)

    assert "manipulation check FAILED" in caplog.text


def test_manipulation_check_passes_when_the_arms_differ(caplog):
    df = pd.DataFrame([
        {"variant": "L1+L2 detection", "case_id": "C1", "n_problems": 1},
        {"variant": "L1-only detection", "case_id": "C1", "n_problems": 2},
        {"variant": "L1+L2 detection", "case_id": "C2", "n_problems": 2},
        {"variant": "L1-only detection", "case_id": "C2", "n_problems": 2},
    ])

    with caplog.at_level(logging.ERROR):
        RQ1_L2Filtering._manipulation_check(df)

    assert "manipulation check FAILED" not in caplog.text


def test_beta_is_not_used_as_an_l2_switch_anywhere_in_rq1():
    """Regression guard: β has no implementation, so it cannot ablate L2."""
    import inspect

    source = inspect.getsource(RQ1_L2Filtering)
    run_body = inspect.getsource(RQ1_L2Filtering.run)

    assert "use_l2" in run_body
    # β may only appear in the explanatory docstring, never in executed code.
    assert "L1_WEIGHT_BETA" not in run_body
    assert "L1_WEIGHT_BETA" in source  # the warning note is retained


def test_rq1_has_a_retrieval_only_floor_arm():
    """RQ1 must be able to answer "does detection help at all?", not only
    "does L2 help L1?".

    With just the L1-only and L1+L2 arms, the experiment cannot separate the
    detection layer's contribution from the backbone's. Chapter 4's baseline-vs-H2L
    tables do not settle it either, because that contrast also changes the query
    (H2L expands it). The floor arm holds backbone, query and scoring config fixed
    and varies only what the detector supplies.
    """
    conditions = RQ1_L2Filtering.CONDITIONS

    assert len(conditions) == 3, f"RQ1 should have three arms, found {list(conditions)}"

    # Exactly one arm runs with detection off.
    floors = [name for name, (_, enabled) in conditions.items() if not enabled]
    assert len(floors) == 1, f"expected exactly one floor arm, found {floors}"

    # The two detection arms differ only in use_l2.
    detection = {
        name: use_l2 for name, (use_l2, enabled) in conditions.items() if enabled
    }
    assert sorted(detection.values()) == [False, True], (
        f"the detection arms must differ in use_l2, got {detection}"
    )

    # Floor first, so the reported table reads as a nested ablation.
    assert list(conditions)[0] == floors[0], (
        "the floor arm should come first so results read floor -> +L1 -> +L2"
    )


def test_corpus_qrels_are_loaded_with_case_and_chunk_provenance(tmp_path):
    """RQ1 must use one corpus-level denominator when qrels are supplied."""
    ground_truth = write_ground_truth(tmp_path, ["CASE_1"])
    taxonomy = Path("data/problem_codes.json")
    sha256 = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    qrels = tmp_path / "qrels.json"
    qrels.write_text(
        json.dumps({
            "metadata": {
                "ground_truth_sha256": sha256(ground_truth),
                "taxonomy_sha256": sha256(taxonomy),
                "num_queries": 1,
                "num_corpus_chunks": 2,
                "judgment_method": "automated_keyword_matching",
                "evaluation_unit": "chunk",
                "relevant_threshold": 1,
            },
            "qrels": {"CASE_1": {"chunk_a": 2, "chunk_b": 1}},
        }),
        encoding="utf-8",
    )

    runner = AblationRunner(
        ground_truth_path=str(ground_truth),
        split="test",
        qrels_path=str(qrels),
    )

    loaded = runner._load_corpus_qrels()
    assert loaded == {"CASE_1": {"chunk_a": 2, "chunk_b": 1}}
    provenance = runner.corpus_qrels_provenance()
    assert provenance["enabled"] is True
    assert provenance["judgment_method"] == "automated_keyword_matching"
    assert provenance["num_corpus_chunks"] == 2


def test_corpus_qrels_reject_stale_ground_truth(tmp_path):
    ground_truth = write_ground_truth(tmp_path, ["CASE_1"])
    taxonomy = Path("data/problem_codes.json")
    qrels = tmp_path / "qrels.json"
    qrels.write_text(
        json.dumps({
            "metadata": {
                "ground_truth_sha256": "stale",
                "taxonomy_sha256": hashlib.sha256(taxonomy.read_bytes()).hexdigest(),
            },
            "qrels": {"CASE_1": {}},
        }),
        encoding="utf-8",
    )
    runner = AblationRunner(
        ground_truth_path=str(ground_truth), split="test", qrels_path=str(qrels)
    )

    with pytest.raises(ValueError, match="ground-truth hash"):
        runner._load_corpus_qrels()


def test_evaluate_strategy_accepts_detection_enabled():
    """The floor arm depends on this parameter reaching the runner."""
    import inspect

    signature = inspect.signature(AblationRunner.evaluate_strategy)
    assert "detection_enabled" in signature.parameters
    # Default True so every existing caller keeps its behaviour.
    assert signature.parameters["detection_enabled"].default is True

    # And it must actually gate detection, not just be accepted and ignored.
    body = inspect.getsource(AblationRunner.evaluate_strategy)
    assert "and detection_enabled" in body, (
        "detection_enabled is in the signature but does not gate detection"
    )


def test_manipulation_check_flags_a_floor_arm_that_received_problems(caplog):
    """A floor arm that still gets problems is not a floor, and its numbers
    would look like a finding about detection when they are nothing of the kind.
    """
    df = pd.DataFrame([
        {"variant": "No detection", "detection_enabled": False, "case_id": "C1",
         "n_problems": 4},
        {"variant": "L1-only detection", "detection_enabled": True, "case_id": "C1",
         "n_problems": 3},
        {"variant": "L1+L2 detection", "detection_enabled": True, "case_id": "C1",
         "n_problems": 2},
    ])

    with caplog.at_level(logging.ERROR):
        RQ1_L2Filtering._manipulation_check(df)

    assert "not a retrieval floor" in caplog.text


def test_manipulation_check_accepts_a_clean_three_arm_run(caplog):
    df = pd.DataFrame([
        {"variant": "No detection", "detection_enabled": False, "case_id": "C1",
         "n_problems": 0},
        {"variant": "L1-only detection", "detection_enabled": True, "case_id": "C1",
         "n_problems": 3},
        {"variant": "L1+L2 detection", "detection_enabled": True, "case_id": "C1",
         "n_problems": 2},
    ])

    with caplog.at_level(logging.ERROR):
        RQ1_L2Filtering._manipulation_check(df)

    assert "FAILED" not in caplog.text


def test_floor_arm_is_excluded_from_the_l2_switch_check():
    """The L2 check compares the detection arms only.

    Including the floor arm would make the check pass automatically — the floor
    always reports 0 problems, so counts would always "differ" and a dead L2
    switch would go unreported.
    """
    import inspect

    body = inspect.getsource(RQ1_L2Filtering._manipulation_check)
    assert "detection_arms" in body
    assert "df['detection_enabled'].astype(bool)" in body
