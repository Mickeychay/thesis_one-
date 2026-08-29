"""Guardrails for counting the calls where L2 failed open.

Both fail-open paths inside L2 — an unparseable response and an exception such as
a timeout — recover and return rather than raising. That is right for the caller,
but it left every reliability counter reporting success: one manifest recorded
`cases_failed: 0` for a run whose log carried a malformed-schema error and two
timeouts. The metrics were unaffected, yet "0 failures in 101 calls" is a claim
about reliability, and it was false.

So a fail-open is now recorded and surfaced separately from a raised error. The
distinction is the point: `l2_error` means the call blew up, `l2_degraded` means
it answered with nothing usable. Collapsing them would lose which happened, and
counting neither is how this went unnoticed.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.detector import DetectedProblem, L2SemanticDetector  # noqa: E402
from h2l.evaluate import runtime_stats  # noqa: E402
from h2l.run_detection import _Progress  # noqa: E402

TEXT = "บิดาเลี้ยงมีประวัติดื่มสุรา"


def make_l2():
    """Build an L2 without LLM setup; these tests exercise pure logic only."""
    l2 = L2SemanticDetector.__new__(L2SemanticDetector)
    l2.reset_degradation()
    return l2


def candidate(code="1601", confidence=0.30):
    return DetectedProblem(
        code=code,
        name="การใช้สุราและแอลกอฮอล์",
        category="16: ปัญหาสารเสพติด",
        severity=4,
        confidence=confidence,
        detection_level="L1-NeedsValidation",
        reasoning="พบคำสำคัญ สุรา",
        matched_keywords=["สุรา"],
        matched_spans=[{"keyword": "สุรา", "start": 0, "end": 4}],
        context_valid=True,
    )


class TestFailOpenIsRecorded:
    def test_fallback_records_a_degradation(self):
        """The regression: this path used to leave every counter at zero."""
        l2 = make_l2()
        l2._unadjudicated_fallback([candidate()], ["1601"], TEXT, "Request timed out")
        assert len(l2.degradation_reasons()) == 1

    def test_the_reason_is_kept_not_just_the_count(self):
        """A timeout and a malformed payload need different follow-up."""
        l2 = make_l2()
        l2._unadjudicated_fallback([candidate()], ["1601"], TEXT, "Request timed out")
        assert "timed out" in l2.degradation_reasons()[0]

    def test_a_normal_verdict_records_nothing(self):
        l2 = make_l2()
        p = candidate()
        l2._process_validation(
            [p],
            [{"code": p.code, "is_valid": True, "reason": "มีหลักฐาน"}],
            validation_targets={p.code},
            full_text=TEXT,
        )
        assert l2.degradation_reasons() == []

    def test_a_partial_response_is_not_a_fail_open(self):
        """L2 answering but skipping one code is handled, not degraded."""
        l2 = make_l2()
        l2._process_validation(
            [candidate()], [], validation_targets={"1601"}, full_text=TEXT
        )
        assert l2.degradation_reasons() == []

    def test_reset_scopes_the_record_to_one_case(self):
        """Without a reset, one bad case would mark every later case degraded."""
        l2 = make_l2()
        l2._unadjudicated_fallback([candidate()], ["1601"], TEXT, "timeout")
        l2.reset_degradation()
        assert l2.degradation_reasons() == []

    def test_repeated_fail_opens_accumulate(self):
        l2 = make_l2()
        l2._unadjudicated_fallback([candidate()], ["1601"], TEXT, "timeout")
        l2._unadjudicated_fallback([candidate()], ["1601"], TEXT, "malformed schema")
        assert len(l2.degradation_reasons()) == 2

    def test_an_instance_that_never_failed_reports_cleanly(self):
        """Must not raise just because nothing was ever recorded."""
        fresh = L2SemanticDetector.__new__(L2SemanticDetector)
        assert fresh.degradation_reasons() == []


class TestProgressCountsThemApart:
    def test_a_degraded_case_is_not_counted_as_failed(self):
        """It still produced a usable paired observation."""
        progress = _Progress(total=1)
        progress.tick(ok=True, degraded=True)
        assert (progress.failed, progress.degraded) == (0, 1)

    def test_a_raised_error_is_still_counted_as_failed(self):
        progress = _Progress(total=1)
        progress.tick(ok=False)
        assert (progress.failed, progress.degraded) == (1, 0)

    def test_a_clean_case_counts_as_neither(self):
        progress = _Progress(total=1)
        progress.tick(ok=True)
        assert (progress.failed, progress.degraded) == (0, 0)

    def test_both_can_happen_to_one_case(self):
        progress = _Progress(total=1)
        progress.tick(ok=False, degraded=True)
        assert (progress.failed, progress.degraded) == (1, 1)


class TestMemoryFloorIsTracked:
    """The startup memory check is one snapshot, and a long run outlives it.

    Observed on a 101-case run: 6.7 GiB free at startup, 1.8 GiB partway
    through, per-case latency moving ~26 s to ~68 s and back. A manifest holding
    only the startup figure vouches for conditions that stopped holding — the
    same class of error as hashing the detector after the run instead of before.
    """

    @pytest.fixture
    def fake_memory(self, monkeypatch):
        """Drive `psutil.virtual_memory().available` from a scripted sequence."""
        import psutil

        def set_readings(values):
            remaining = list(values)

            class FakeVM:
                def __init__(self, available):
                    self.available = available

            def virtual_memory():
                return FakeVM(remaining.pop(0) if remaining else values[-1])

            monkeypatch.setattr(psutil, "virtual_memory", virtual_memory)

        return set_readings

    def test_no_reading_before_the_first_case(self):
        """Startup is recorded separately; this field describes the run itself."""
        assert _Progress(total=3).memory_floor_bytes is None

    def test_the_lowest_reading_is_kept(self, fake_memory):
        fake_memory([8 << 30, 2 << 30, 6 << 30])
        progress = _Progress(total=3)
        for _ in range(3):
            progress.tick(ok=True)
        assert progress.memory_floor_bytes == 2 << 30

    def test_a_later_recovery_does_not_erase_the_dip(self, fake_memory):
        """The dip is the fact worth reporting, not the final state."""
        fake_memory([7 << 30, 1 << 30, 7 << 30, 7 << 30])
        progress = _Progress(total=4)
        for _ in range(4):
            progress.tick(ok=True)
        assert progress.memory_floor_bytes == 1 << 30

    def test_a_steady_run_reports_its_steady_value(self, fake_memory):
        fake_memory([5 << 30])
        progress = _Progress(total=2)
        progress.tick(ok=True)
        progress.tick(ok=True)
        assert progress.memory_floor_bytes == 5 << 30

    def test_missing_psutil_is_not_an_error(self, monkeypatch):
        """Memory tracking is diagnostic; its absence must not end a run."""
        import builtins

        real_import = builtins.__import__

        def no_psutil(name, *args, **kwargs):
            if name == "psutil":
                raise ImportError("no psutil")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", no_psutil)
        progress = _Progress(total=1)
        progress.tick(ok=True)
        assert progress.memory_floor_bytes is None
        assert progress.done == 1


class TestEvaluationReportsThem:
    def test_degraded_cases_are_counted(self):
        records = [
            {"l1_seconds": 0.01, "h2l_seconds": 9.0, "l2_degraded": ["timeout"]},
            {"l1_seconds": 0.01, "h2l_seconds": 8.0, "l2_degraded": None},
        ]
        stats = runtime_stats(records)
        assert stats["l2_degraded"] == 1
        assert stats["l2_degraded_rate"] == pytest.approx(0.5)

    def test_a_degraded_case_is_not_also_a_failure(self):
        records = [{"l1_seconds": 0.01, "h2l_seconds": 9.0, "l2_degraded": ["timeout"]}]
        stats = runtime_stats(records)
        assert stats["l2_failures"] == 0
        assert stats["l2_degraded"] == 1

    def test_older_prediction_files_without_the_field_report_zero(self):
        """Runs recorded before this field existed must still evaluate."""
        records = [{"l1_seconds": 0.01, "h2l_seconds": 9.0, "l2_error": None}]
        assert runtime_stats(records)["l2_degraded"] == 0
