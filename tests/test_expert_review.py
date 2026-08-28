"""Guardrails for the expert-review packet.

The scientific value of this stage rests on two properties that are easy to
break silently, so both are pinned by tests:

* annotators must not be able to infer which arm proposed a code, and
* the scorer must refuse to produce agreement statistics from unfilled packets,
  because a simulated label set would make the validation circular.
"""

import csv
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from expert_review.build_packet import build_packet, stratified_sample  # noqa: E402
from expert_review.score_agreement import (  # noqa: E402
    cohens_kappa,
    fleiss_kappa,
    load_annotations,
    pabak,
)

PROVENANCE_FIELDS = {"in_l1", "in_h2l", "in_synthetic_gold"}


@pytest.fixture
def predictions():
    return [
        {
            "case_id": f"CASE_{i:03d}",
            "complexity": ["simple", "moderate", "complex"][i % 3],
            "category": ["child", "elder"][i % 2],
            "gold_codes": ["1001"],
            "l1_codes": ["1001", "0206"],
            "h2l_codes": ["1001", "F32"],
        }
        for i in range(12)
    ]


@pytest.fixture
def case_texts(predictions):
    return {p["case_id"]: f"เนื้อความเคส {p['case_id']}" for p in predictions}


@pytest.fixture
def taxonomy():
    return {
        "1001": {"name": "รายได้ไม่พอ", "category": "10", "keywords": ["ยากจน"]},
        "0206": {"name": "ทารุณกรรมต่อบุตร", "category": "02", "keywords": ["ทำร้าย"]},
        "F32": {"name": "ซึมเศร้า", "category": "MH", "keywords": ["เศร้า"]},
    }


@pytest.fixture
def packet(tmp_path, predictions, taxonomy, case_texts):
    build_packet(
        predictions=predictions,
        taxonomy=taxonomy,
        case_texts=case_texts,
        sample_size=6,
        seed=1,
        out_dir=tmp_path,
        annotators=["A", "B"],
    )
    return tmp_path


def read_rows(packet, annotator="A"):
    path = packet / f"annotator_{annotator}" / "part_a_verification.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class TestBlinding:
    def test_annotator_file_carries_no_provenance(self, packet):
        assert not PROVENANCE_FIELDS & set(read_rows(packet)[0])

    def test_provenance_key_is_kept_separate(self, packet):
        key = json.loads((packet / "_provenance_key.json").read_text(encoding="utf-8"))
        assert PROVENANCE_FIELDS <= set(key["rows"][0])
        assert "Do NOT share" in key["warning"]

    def test_every_annotator_sees_the_identical_item_set(self, packet):
        a = [r["annotation_id"] for r in read_rows(packet, "A")]
        b = [r["annotation_id"] for r in read_rows(packet, "B")]
        assert a == b, "agreement requires both annotators to judge the same items"

    def test_candidate_pool_is_the_union_of_both_arms_and_gold(self, packet):
        codes = {r["code"] for r in read_rows(packet)}
        assert codes == {"1001", "0206", "F32"}


class TestPacketContent:
    def test_judgement_columns_start_empty(self, packet):
        for row in read_rows(packet):
            assert row["judgement"] == ""
            assert row["confidence_1_5"] == ""

    def test_case_text_is_present_for_every_row(self, packet):
        assert all(row["case_text"].strip() for row in read_rows(packet))

    def test_missing_narrative_is_rejected(self, tmp_path, predictions, taxonomy):
        with pytest.raises(ValueError, match="no narrative text"):
            build_packet(
                predictions=predictions,
                taxonomy=taxonomy,
                case_texts={p["case_id"]: "" for p in predictions},
                sample_size=3,
                seed=1,
                out_dir=tmp_path,
                annotators=["A", "B"],
            )

    def test_free_recall_sheet_covers_every_sampled_case(self, packet):
        with (packet / "annotator_A" / "part_b_free_recall.csv").open(
            encoding="utf-8-sig", newline=""
        ) as handle:
            rows = list(csv.DictReader(handle))
        sampled = {r["case_id"] for r in read_rows(packet)}
        assert {r["case_id"] for r in rows} == sampled


class TestNoFabrication:
    def test_scorer_refuses_unfilled_packets(self, packet):
        with pytest.raises(ValueError, match="must not be simulated"):
            load_annotations(packet)

    def test_scorer_refuses_a_single_annotator(self, tmp_path, predictions, taxonomy, case_texts):
        build_packet(
            predictions=predictions,
            taxonomy=taxonomy,
            case_texts=case_texts,
            sample_size=3,
            seed=1,
            out_dir=tmp_path,
            annotators=["A", "B"],
        )
        # Fill only one packet; agreement is undefined with a single rater.
        path = tmp_path / "annotator_A" / "part_a_verification.csv"
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
            header = list(rows[0])
        for row in rows:
            row["judgement"] = "present"
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)

        # Only one annotator exists at all: agreement is undefined, not zero.
        shutil.rmtree(tmp_path / "annotator_B")
        with pytest.raises(ValueError, match="at least two are required"):
            load_annotations(tmp_path)

    def test_invalid_judgement_label_is_rejected(self, packet):
        path = packet / "annotator_A" / "part_a_verification.csv"
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
            header = list(rows[0])
        rows[0]["judgement"] = "probably"
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)

        with pytest.raises(ValueError, match="is not one of"):
            load_annotations(packet)


class TestSampling:
    def test_sample_size_is_respected(self, predictions):
        assert len(stratified_sample(predictions, 6, seed=1)) == 6

    def test_sampling_is_deterministic_for_a_given_seed(self, predictions):
        first = [c["case_id"] for c in stratified_sample(predictions, 6, seed=7)]
        second = [c["case_id"] for c in stratified_sample(predictions, 6, seed=7)]
        assert first == second

    def test_oversized_request_returns_the_whole_population(self, predictions):
        assert len(stratified_sample(predictions, 999, seed=1)) == len(predictions)

    def test_strata_are_represented(self, predictions):
        sample = stratified_sample(predictions, 6, seed=3)
        assert len({c["complexity"] for c in sample}) > 1


class TestAgreementStatistics:
    def test_perfect_agreement_gives_kappa_one(self):
        labels = ["present", "absent", "present", "uncertain"]
        kappa, observed = cohens_kappa(labels, labels)
        assert kappa == pytest.approx(1.0)
        assert observed == pytest.approx(1.0)

    def test_chance_level_agreement_gives_kappa_near_zero(self):
        a = ["present", "absent"] * 50
        b = ["present", "present", "absent", "absent"] * 25
        kappa, _ = cohens_kappa(a, b)
        assert abs(kappa) < 0.1

    def test_pabak_corrects_for_skewed_prevalence(self):
        # 95 % agreement on an almost-all-'present' set: kappa collapses, PABAK
        # stays high. Reporting both is what the protocol requires.
        a = ["present"] * 95 + ["absent"] * 5
        b = ["present"] * 100
        kappa, observed = cohens_kappa(a, b)
        assert kappa == pytest.approx(0.0, abs=1e-9)
        assert pabak(observed) == pytest.approx(0.90)

    def test_fleiss_kappa_matches_cohen_on_unanimous_ratings(self):
        rows = [["present", "present"], ["absent", "absent"], ["present", "present"]]
        assert fleiss_kappa(rows) == pytest.approx(1.0)
