import hashlib
import json
from pathlib import Path

from scripts.build_chapter4_evidence import EVIDENCE_SCOPE


ROOT = Path(__file__).resolve().parents[1]
ACTIVE_CHAPTER5_FILES = (
    ROOT / "md_report/THESIS_FULL_MASTER.md",
    ROOT / "md_report/chapters/ch5_conclusion.md",
    ROOT / "md_report/thesis_full_ch5_conclusion.md",
)
HISTORICAL_CHAPTER4_FILES = (
    ROOT / "md_report/chapters/ch4_results.md",
    ROOT / "md_report/thesis_full_ch4_results.md",
    ROOT / "md_report/thesis_ch4_verified_20260807.md",
)


def test_active_chapter5_claims_match_two_sided_single_run_evidence():
    """Chapter 5 must not carry retracted or untraceable retrieval claims.

    The frozen-matrix figures this test previously pinned (Holm p = 0.0676 /
    0.0379 and MAP 0.2472 / MRR 0.2781 / nDCG@10 0.2763) could not be traced to
    any artifact in the repository, so they were retracted on 2026-09-07 and
    replaced with the BM25 -> H2L-BM25 pair measured on the current taxonomy.
    """
    stale_claims = (
        "Holm p = 0.034",
        "Holm p = 0.019",
        "p >= 0.541",
        "p ≥ 0.541",
        "บนการรันประมวลผลซ้ำ 3 รอบ",
        "98.2%",
        "Production-Ready",
        # Retracted frozen-matrix figures with no source artifact
        "MAP = 0.2472",
        "MRR = 0.2781",
        "nDCG@10 = 0.2763",
        "Holm p = 0.0676",
        "Holm p = 0.3113",
        "Accuracy = 89.00%",
    )

    for path in ACTIVE_CHAPTER5_FILES:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for claim in stale_claims:
            assert claim not in text, f"{path} still carries retracted claim {claim!r}"


def test_chapter5_reports_verified_full_benchmark():
    """Chapter 5 must report the completed 8-strategy run, including its negative findings.

    The benchmark finished all 8 strategies x 101 cases on 2026-09-07. This guards
    both that the winning numbers are present and that the two honest caveats are
    not quietly dropped: H2L does not significantly help dense-only retrieval, and
    over-detection hurts when there is no cross-encoder reranker.
    """
    text = (ROOT / "md_report/chapters/ch5_conclusion.md").read_text(encoding="utf-8")

    # h2l-hybrid is the best system; BM25 pair is the largest proportional gain
    for value in ("0.4354", "0.4654", "0.4951", "0.3734"):
        assert value in text, f"missing h2l-hybrid value {value}"
    for value in ("0.2513", "0.3681", "0.2759", "0.3961"):
        assert value in text, f"missing BM25-pair value {value}"

    # provenance must point at the completed run, not the mid-run checkpoint
    assert "proper_eval_latest_cases.json" in text
    assert "05d0937b2d90" in text

    # negative / limiting findings must survive
    assert "0.127" in text, "Naive RAG pair failing Holm correction must be stated"
    assert "−0.0258" in text or "-0.0258" in text, "prior-dilution finding must be stated"
    assert "+0.0672" in text, "reranker compensation finding must be stated"


def test_master_uses_current_polarity_strata_and_runtime_adversarial_metrics():
    text = (ROOT / "md_report/THESIS_FULL_MASTER.md").read_text(encoding="utf-8")

    assert "| unknown | 56 | 0 | 0.0000 | 0.0357 |" in text
    assert "| H2L-hybrid | 0.0500 | 0.0500 | 0.0574 | 0.0574 |" in text
    assert "การเปรียบเทียบรูปแบบ window หลายค่าที่เคยจัดทำ" in text


def test_current_ground_truth_audit_matches_226_case_dataset():
    audit_path = ROOT / "evaluation_results/ground_truth_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))

    assert audit["total_cases"] == 226
    assert audit["split_counts"] == {"train": 125, "test": 101}
    assert audit["augmentation_counts"]["original"] == 105
    assert audit["cross_split_families"] == []
    assert audit["exact_duplicates"] == []
    assert audit["near_duplicates"] == []

    digest = hashlib.sha256(audit_path.read_bytes()).hexdigest()[:12]
    master = (ROOT / "md_report/THESIS_FULL_MASTER.md").read_text(encoding="utf-8")
    assert f"| Ground-truth audit | evaluation_results/ground_truth_audit.json | {digest} |" in master


def test_chapter4_states_its_evidence_status_and_provenance():
    """ch4_results.md is the working chapter 4 again as of 2026-09-07.

    It was previously banner-marked as historical secondary evidence because its
    numbers came from a different taxonomy revision. Those numbers have since
    been rebuilt from current artifacts (or retracted where no artifact existed),
    so what this guards now is that the chapter states its provenance and that
    the retracted tables stay labelled as retracted rather than quietly returning.
    """
    ch4 = ROOT / "md_report/chapters/ch4_results.md"
    text = ch4.read_text(encoding="utf-8")

    # provenance of the current dataset and taxonomy must be stated up front
    assert "581ae6ec8c40" in text
    assert "05d0937b2d90" in text

    # every table that failed verification must remain marked as retracted
    for table in ("4.12", "4.13", "4.14", "4.17"):
        assert f"ตารางที่ {table} ถูกถอนออก" in text, f"table {table} lost its retraction notice"

    # fabricated case IDs must not come back
    for fake in ("TEST_042", "TEST_067", "TEST_019"):
        assert fake not in text, f"{fake} does not exist in the dataset"

    # the retracted ablation percentages must not be restated as findings
    for claim in ("-14.2%", "-9.3%", "30/68 cases"):
        assert claim not in text, f"retracted ablation claim {claim!r} is back"


def test_archived_evidence_scope_is_declared():
    """The builder still targets the archived 95-case protocol; keep that visible."""
    assert EVIDENCE_SCOPE == "archived_historical_95_case"
    for path in HISTORICAL_CHAPTER4_FILES:
        # thesis_full_ch4_results.md was deleted in commit 88e116ab
        # ("remove outdated draft chapters"); skip files that no longer exist.
        if path.name == "ch4_results.md" or not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        assert "หลักฐานรองเชิงประวัติ" in text, path
