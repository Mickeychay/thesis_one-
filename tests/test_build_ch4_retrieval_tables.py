"""Tests for the Chapter 4 retrieval table builder.

The builder feeds numbers straight into the thesis, so the properties that
matter are: pairs are matched by case_id (not position), Holm correction spans
the whole reported family, and a degenerate all-ties comparison is reported as
undefined instead of receiving a fabricated p-value.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_ch4_retrieval_tables.py"

sys.path.insert(0, str(ROOT))

from scripts.build_ch4_retrieval_tables import (  # noqa: E402
    holm_adjust,
    load_per_case,
    rank_biserial,
    summarise_pair,
)


def _case(case_id, ndcg5, ndcg10, mp, mrr):
    return {
        "case_id": case_id,
        "metrics": {
            "nDCG@5": ndcg5,
            "nDCG@10": ndcg10,
            "MAP": mp,
            "MRR": mrr,
            "P@5": 0.0,
            "R@5": 0.0,
            "F1@5": 0.0,
        },
    }


def test_holm_adjust_is_monotone_and_order_preserving():
    raw = [0.04, 0.01, 0.03]
    adjusted = holm_adjust(raw)
    # smallest raw p is scaled by the family size
    assert adjusted[1] == pytest.approx(0.03)
    # step-down enforces monotonicity in raw-p order
    assert adjusted[1] <= adjusted[2] <= adjusted[0]
    assert len(adjusted) == len(raw)


def test_holm_adjust_clamps_at_one():
    assert all(p <= 1.0 for p in holm_adjust([0.6, 0.7, 0.9]))


def test_holm_adjust_empty():
    assert holm_adjust([]) == []


def test_rank_biserial_all_positive_is_plus_one():
    import numpy as np

    assert rank_biserial(np.array([0.1, 0.2, 0.3])) == pytest.approx(1.0)


def test_rank_biserial_all_ties_is_none():
    import numpy as np

    assert rank_biserial(np.array([0.0, 0.0])) is None


def test_pairs_match_on_case_id_not_position(tmp_path):
    """A strategy that skipped a case must not shift the comparison."""
    payload = {
        "metadata": {"split": "test"},
        "per_strategy": {
            "bm25_only": [
                _case("A", 0.1, 0.1, 0.1, 0.1),
                _case("B", 0.2, 0.2, 0.2, 0.2),
                _case("C", 0.3, 0.3, 0.3, 0.3),
            ],
            # 'B' is missing and the order differs from the baseline list
            "h2l-bm25": [
                _case("C", 0.6, 0.6, 0.6, 0.6),
                _case("A", 0.4, 0.4, 0.4, 0.4),
            ],
        },
    }
    src = tmp_path / "cases.json"
    src.write_text(json.dumps(payload), encoding="utf-8")

    _meta, indexed = load_per_case(src)
    result = summarise_pair("bm25_only", "h2l-bm25", indexed["bm25_only"], indexed["h2l-bm25"])

    assert result["n_paired_cases"] == 2
    assert result["cases_only_in_baseline"] == ["B"]
    # A: 0.1 -> 0.4, C: 0.3 -> 0.6, so the paired means are 0.2 and 0.5
    assert result["metrics"]["MAP"]["baseline_mean"] == pytest.approx(0.2)
    assert result["metrics"]["MAP"]["h2l_mean"] == pytest.approx(0.5)
    assert result["win_tie_loss"]["MAP"]["win"] == 2
    assert result["win_tie_loss"]["MAP"]["loss"] == 0


def test_duplicate_case_id_is_rejected(tmp_path):
    payload = {
        "metadata": {},
        "per_strategy": {
            "bm25_only": [_case("A", 0.1, 0.1, 0.1, 0.1), _case("A", 0.2, 0.2, 0.2, 0.2)],
            "h2l-bm25": [_case("A", 0.3, 0.3, 0.3, 0.3)],
        },
    }
    src = tmp_path / "dupe.json"
    src.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SystemExit, match="Duplicate case_id"):
        load_per_case(src)


def test_all_ties_reports_undefined_instead_of_a_p_value(tmp_path):
    """Identical rankings must not be dressed up as a statistical result."""
    identical = [_case("A", 0.5, 0.5, 0.5, 0.5), _case("B", 0.6, 0.6, 0.6, 0.6)]
    payload = {
        "metadata": {},
        "per_strategy": {
            "bm25_only": identical,
            "h2l-bm25": [dict(c) for c in identical],
        },
    }
    src = tmp_path / "ties.json"
    src.write_text(json.dumps(payload), encoding="utf-8")

    from scripts.build_ch4_retrieval_tables import add_significance

    _meta, indexed = load_per_case(src)
    pairs = [summarise_pair("bm25_only", "h2l-bm25", indexed["bm25_only"], indexed["h2l-bm25"])]
    add_significance(pairs, indexed)

    for metric_result in pairs[0]["significance"].values():
        assert metric_result["raw_p"] is None
        assert "undefined" in metric_result["note"]
        assert "holm_p" not in metric_result


def test_partial_run_fails_loudly_without_allow_partial(tmp_path):
    """Silently dropping unfinished arms would misrepresent the run."""
    payload = {
        "metadata": {},
        "per_strategy": {
            "bm25_only": [_case("A", 0.1, 0.1, 0.1, 0.1)],
            "h2l-bm25": [_case("A", 0.2, 0.2, 0.2, 0.2)],
        },
    }
    src = tmp_path / "partial.json"
    src.write_text(json.dumps(payload), encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable, str(SCRIPT),
            "--source", str(src),
            "--output", str(tmp_path / "o.json"),
            "--markdown", str(tmp_path / "o.md"),
        ],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert "Incomplete run" in (proc.stderr + proc.stdout)


def test_markdown_output_records_provenance(tmp_path):
    payload = {
        "metadata": {
            "split": "test",
            "top_k": 15,
            "problem_source": "detected",
            "ground_truth_sha256": "abc123def456789",
            "taxonomy_sha256": "fed987cba654321",
            "corpus_sha256": "0f0f0f0f0f0f0f0",
        },
        "per_strategy": {
            "bm25_only": [_case("A", 0.1, 0.1, 0.1, 0.1), _case("B", 0.2, 0.2, 0.2, 0.2)],
            "h2l-bm25": [_case("A", 0.3, 0.3, 0.3, 0.3), _case("B", 0.15, 0.15, 0.15, 0.15)],
        },
    }
    src = tmp_path / "prov.json"
    src.write_text(json.dumps(payload), encoding="utf-8")
    md = tmp_path / "out.md"

    proc = subprocess.run(
        [
            sys.executable, str(SCRIPT),
            "--source", str(src),
            "--output", str(tmp_path / "out.json"),
            "--markdown", str(md),
            "--allow-partial",
        ],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    text = md.read_text(encoding="utf-8")
    # every table must be traceable to the run that produced it
    assert "abc123def456" in text
    assert "fed987cba654" in text
    assert "ที่มาของตัวเลข" in text
    assert "ตารางที่ 4.6" in text and "ตารางที่ 4.7" in text and "ตารางที่ 4.8" in text


def test_build_ch4_retrieval_tables_includes_at15_when_present(tmp_path):
    h2l = _case("C1", 0.50, 0.60, 0.45, 0.80)
    h2l["metrics"].update({"nDCG@15": 0.65, "P@15": 0.30, "R@15": 0.70, "F1@15": 0.42})
    base = _case("C1", 0.30, 0.40, 0.25, 0.50)
    base["metrics"].update({"nDCG@15": 0.44, "P@15": 0.20, "R@15": 0.45, "F1@15": 0.28})

    payload = {
        "metadata": {"split": "test", "top_k": 15, "problem_source": "detected"},
        "per_strategy": {"basic": [base], "h2l-hybrid": [h2l]},
    }
    src = tmp_path / "at15.json"
    src.write_text(json.dumps(payload), encoding="utf-8")

    _meta, indexed = load_per_case(src)
    pair = summarise_pair("basic", "h2l-hybrid", indexed["basic"], indexed["h2l-hybrid"])
    for metric in ("nDCG@15", "P@15", "R@15", "F1@15"):
        assert metric in pair["metrics"]
        assert pair["metrics"][metric]["h2l_mean"] > pair["metrics"][metric]["baseline_mean"]

    out_json = tmp_path / "tables_at15.json"
    out_md = tmp_path / "tables_at15.md"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--source",
            str(src),
            "--output",
            str(out_json),
            "--markdown",
            str(out_md),
            "--allow-partial",
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert "nDCG@15" in out_md.read_text(encoding="utf-8")
