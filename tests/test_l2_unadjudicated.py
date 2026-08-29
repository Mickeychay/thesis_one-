"""Guardrails for candidates L2 was asked about but never answered on.

`_process_validation` has to tell three states apart for every L1 candidate:
never queued, queued and answered, queued and *not* answered. The third state
used to fall through the same branch as the first, so a candidate L1 had
explicitly flagged as needing a second opinion was emitted at full confidence
wearing "L1-NeedsValidation" — the level that means "L2 not consulted yet".

That was the widest precision leak in the tier. Pooled over the four L2 runs on
the test split, 81 candidates took this path and 6 were gold: precision 0.074,
against 0.457 for the L1 baseline. Silence from L2 is not endorsement.

(The figure is 6/0.074 under the notation-aware matcher this project scores with.
An earlier version of this docstring said 4/0.049, which came from exact string
matching and therefore missed T74 against gold T74.1 and L89 against L89.3.)
"""

import pytest

from h2l.detector import DetectedProblem, L2SemanticDetector


def make_l2():
    """Build an L2 without LLM setup; these tests exercise pure logic only."""
    return L2SemanticDetector.__new__(L2SemanticDetector)


def candidate(code="1601", confidence=0.30, severity=4, context_valid=True):
    return DetectedProblem(
        code=code,
        name="การใช้สุราและแอลกอฮอล์",
        category="16: ปัญหาสารเสพติด",
        severity=severity,
        confidence=confidence,
        detection_level="L1-NeedsValidation",
        reasoning="พบคำสำคัญ สุรา",
        matched_keywords=["สุรา"],
        matched_spans=[{"keyword": "สุรา", "start": 0, "end": 4}],
        context_valid=context_valid,
    )


TEXT = "บิดาเลี้ยงมีประวัติดื่มสุรา"


class TestSilenceIsNotEndorsement:
    def test_unanswered_candidate_is_demoted_not_passed_through(self):
        """The regression: queued, no verdict, kept at full strength."""
        p = candidate(confidence=0.30)
        kept = make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )

        assert [item.code for item in kept] == [p.code]
        assert p.confidence < 0.30, "an unanswered candidate must lose confidence"
        assert p.detection_level == "L1-L2Unadjudicated"

    def test_level_is_distinguishable_from_never_consulted(self):
        """Reusing "L1-NeedsValidation" made the two states unreadable."""
        p = candidate()
        make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )
        assert p.detection_level != "L1-NeedsValidation"

    def test_level_is_distinguishable_from_a_real_verdict(self):
        """Must not be confused with an explicit reject, which L2 did give."""
        p = candidate()
        make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )
        assert p.detection_level not in {"L1-Validated", "L1-L2Disagreed"}

    def test_notes_say_no_verdict_arrived(self):
        p = candidate()
        make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )
        assert "ไม่ได้ให้คำตัดสิน" in p.validation_notes

    def test_demotion_can_drop_it_below_the_final_filter(self):
        """Demoting routes the call to the existing confidence filter."""
        p = candidate(confidence=0.30)
        make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )
        assert p.confidence < 0.25, "a marginal candidate should not survive"

    def test_strong_evidence_survives_the_demotion(self):
        """Not a blanket drop: a well-evidenced candidate still clears 0.25."""
        p = candidate(confidence=0.90)
        make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )
        assert p.confidence >= 0.25

    def test_context_invalid_candidate_is_removed(self):
        p = candidate(context_valid=False)
        kept = make_l2()._process_validation(
            [p], validation_results=[], validation_targets={p.code}, full_text=TEXT
        )
        assert kept == []


class TestFailOpenTakesTheSamePath:
    """L2 returning *nothing* must not be worth more than L2 omitting one code.

    The demotion rule lived only in `_process_validation`, but two paths return
    before ever reaching it: an unparseable/malformed response, and an exception
    such as a timeout. Both used to `return l1_candidates` unchanged, handing
    every queued candidate a free pass at full confidence — the same leak
    through a different door.

    Measured on two cases of an aborted L1-derived run: 6 candidates went
    through the timeout path at full confidence and all 6 were false positives.
    """

    def test_fallback_demotes_queued_candidates(self):
        p = candidate(confidence=0.50)
        kept = make_l2()._unadjudicated_fallback(
            [p], [p.code], TEXT, "Request timed out"
        )
        assert [item.code for item in kept] == [p.code]
        assert p.confidence == pytest.approx(0.25)
        assert p.detection_level == "L1-L2Unadjudicated"

    def test_fallback_leaves_unqueued_candidates_alone(self):
        """A candidate L1 was confident about never needed L2's opinion."""
        p = candidate(confidence=0.66)
        p.detection_level = "L1"
        kept = make_l2()._unadjudicated_fallback([p], [], TEXT, "timeout")
        assert [item.code for item in kept] == [p.code]
        assert p.confidence == pytest.approx(0.66)
        assert p.detection_level == "L1"

    def test_fallback_matches_the_partial_response_rule(self):
        """Both doors must apply an identical demotion, not two similar ones."""
        via_fallback = candidate(confidence=0.40)
        via_process = candidate(confidence=0.40)
        make_l2()._unadjudicated_fallback(
            [via_fallback], [via_fallback.code], TEXT, "timeout"
        )
        make_l2()._process_validation(
            [via_process],
            [],
            validation_targets={via_process.code},
            full_text=TEXT,
        )
        assert via_fallback.confidence == pytest.approx(via_process.confidence)
        assert via_fallback.detection_level == via_process.detection_level

    def test_marginal_candidates_fall_below_the_final_filter(self):
        """The 6 real confidences from the aborted run; all were false positives."""
        observed = [0.5041, 0.4971, 0.3650, 0.2960, 0.2660, 0.2900]
        cands = [candidate(code=f"X{i}", confidence=c) for i, c in enumerate(observed)]
        kept = make_l2()._unadjudicated_fallback(
            cands, [c.code for c in cands], TEXT, "Request timed out"
        )
        survivors = [p for p in kept if p.confidence >= 0.25]
        assert len(survivors) < len(observed), "a timeout must not pass all of them"


class TestOtherPathsUnchanged:
    def test_never_queued_candidate_keeps_its_confidence(self):
        """Only queued candidates are affected; L1-confident ones are not."""
        p = candidate(confidence=0.66)
        p.detection_level = "L1"
        kept = make_l2()._process_validation(
            [p], validation_results=[], validation_targets=set(), full_text=TEXT
        )
        assert [item.code for item in kept] == [p.code]
        assert p.confidence == pytest.approx(0.66)
        assert p.detection_level == "L1"

    def test_endorsed_candidate_is_still_promoted(self):
        p = candidate(confidence=0.50)
        make_l2()._process_validation(
            [p],
            [{"code": p.code, "is_valid": True, "reason": "มีหลักฐาน"}],
            validation_targets={p.code},
            full_text=TEXT,
        )
        assert p.detection_level == "L1-Validated"
        assert p.confidence > 0.50

    def test_explicit_rejection_still_takes_the_disagreed_path(self):
        p = candidate(confidence=0.312)
        make_l2()._process_validation(
            [p],
            [{"code": p.code, "is_valid": False, "reason": "เป็นปัญหาของบุคคลอื่น"}],
            validation_targets={p.code},
            full_text=TEXT,
        )
        assert p.detection_level == "L1-L2Disagreed"

    def test_a_verdict_for_one_code_does_not_endorse_its_neighbour(self):
        """Both queued, only one answered: they must diverge."""
        answered = candidate(code="1601", confidence=0.40)
        silent = candidate(code="0102", confidence=0.40)
        make_l2()._process_validation(
            [answered, silent],
            [{"code": "1601", "is_valid": True, "reason": "มีหลักฐาน"}],
            validation_targets={"1601", "0102"},
            full_text=TEXT,
        )
        assert answered.detection_level == "L1-Validated"
        assert silent.detection_level == "L1-L2Unadjudicated"
        assert silent.confidence < answered.confidence
