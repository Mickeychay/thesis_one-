import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from h2l.detector import L1ContextAwareDetector


TAXONOMY = str(Path(__file__).resolve().parents[1] / "data" / "problem_codes.json")


def test_exclusive_derived_keyword_can_stand_alone():
    text = "ผู้รับบริการมีอาการซึมเศร้า"

    without_p5 = L1ContextAwareDetector(
        taxonomy_path=TAXONOMY,
        allow_exclusive_derived_only=False,
    )
    with_p5 = L1ContextAwareDetector(
        taxonomy_path=TAXONOMY,
        allow_exclusive_derived_only=True,
    )

    before, _ = without_p5.detect(text)
    after, _ = with_p5.detect(text)

    assert "F32-F33" not in {problem.code for problem in before}
    assert "F32-F33" in {problem.code for problem in after}


def test_shared_derived_keyword_still_requires_curated_evidence():
    detector = L1ContextAwareDetector(
        taxonomy_path=TAXONOMY,
        allow_exclusive_derived_only=True,
    )

    problems, _ = detector.detect("ผู้รับบริการมีอาการมะเร็ง")

    # "มะเร็ง" is shared by multiple taxonomy entries; P5 must not make it
    # a standalone trigger for the more specific derived-only cancer codes.
    codes = {problem.code for problem in problems}
    assert "C18-C20" not in codes
    assert "C34" not in codes
    assert "C50" not in codes

