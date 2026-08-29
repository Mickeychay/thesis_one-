"""Guardrails for a truncated L2 response.

Both fail-opens in the L1-derived run were the same thing: generation hit the
2048-token ceiling, `finish_reason` came back `'length'`, and the JSON stopped
mid-object. The detector called that a malformed schema and retried at the *same*
ceiling, which cannot succeed — so each case burned ~90 s on a doomed retry and
then reported the wrong cause. One of them needed 2173 tokens and parses cleanly
at 4096.

Three separate mistakes are pinned here:

1. a truncated response must be retried with more room, not the same room
2. the model must be told it was cut off, not that its schema was wrong
3. the recorded reason must say truncation, because "malformed schema" sends the
   next person after the prompt when the fix is a token budget

Plus the defensive read: `finish_reason` is optional, and letting a missing
attribute raise would convert it into a fail-open via the broad handler around
the call — the very failure mode this module already had twice.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.detector import DetectedProblem, L2SemanticDetector  # noqa: E402

TEXT = "บิดาเลี้ยงมีประวัติดื่มสุรา"

VALID_PAYLOAD = {
    "validated_codes": [],
    "implicit_problems": [],
    "context_analysis": {"demographic_group": "general"},
}


def response(content, finish_reason="stop"):
    """A minimal OpenAI-shaped response."""
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content),
                finish_reason=finish_reason,
            )
        ]
    )


class ScriptedCompletions:
    """Returns queued responses and records the kwargs it was called with."""

    def __init__(self, *responses):
        self.queue = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(dict(kwargs))
        return self.queue.pop(0) if self.queue else self.queue[-1]


def make_l2(completions, max_tokens=2048):
    l2 = L2SemanticDetector.__new__(L2SemanticDetector)
    l2.config = SimpleNamespace(LLM_MAX_TOKENS=max_tokens)
    l2.client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    l2.model = "test-model:latest"
    l2.is_ready = True
    l2.use_claude = False
    l2.use_native_anthropic = False
    l2.implicit_mode = "off"
    l2.require_grounded_evidence = False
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


class TestTruncationIsRetriedWithMoreRoom:
    def test_retry_doubles_the_budget(self):
        """The regression: retrying at 2048 after 2048 cannot ever succeed."""
        completions = ScriptedCompletions(
            response('{"validated_codes": [{"code": "16', finish_reason="length"),
            response(json.dumps(VALID_PAYLOAD)),
        )
        l2 = make_l2(completions, max_tokens=2048)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        assert [c["max_tokens"] for c in completions.calls] == [2048, 4096]

    def test_a_schema_error_keeps_the_original_budget(self):
        """Only truncation justifies more room; a real schema error does not."""
        completions = ScriptedCompletions(
            response(json.dumps({"validated_codes": "not-a-list"})),
            response(json.dumps(VALID_PAYLOAD)),
        )
        l2 = make_l2(completions, max_tokens=2048)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        assert [c["max_tokens"] for c in completions.calls] == [2048, 2048]

    def test_the_model_is_told_it_was_cut_off_not_malformed(self):
        completions = ScriptedCompletions(
            response('{"validated_codes": [{"code": "16', finish_reason="length"),
            response(json.dumps(VALID_PAYLOAD)),
        )
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        corrective = completions.calls[1]["messages"][-1]["content"]
        assert "cut off" in corrective
        assert "malformed" not in corrective

    def test_a_schema_error_still_gets_the_schema_message(self):
        completions = ScriptedCompletions(
            response(json.dumps({"validated_codes": "not-a-list"})),
            response(json.dumps(VALID_PAYLOAD)),
        )
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        corrective = completions.calls[1]["messages"][-1]["content"]
        assert "malformed" in corrective

    def test_a_recovered_retry_is_not_recorded_as_degraded(self):
        """`FAMILY_001` recovers at 4096; it must not count as a fail-open."""
        completions = ScriptedCompletions(
            response('{"validated_codes": [{"code": "16', finish_reason="length"),
            response(json.dumps(VALID_PAYLOAD)),
        )
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        assert l2.degradation_reasons() == []


class TestTheRecordedReasonNamesTruncation:
    def test_still_truncated_after_retry_says_so(self):
        """Saying "malformed schema" sent an investigation after the prompt."""
        completions = ScriptedCompletions(
            response('{"validated_codes": [{"code": "16', finish_reason="length"),
            response('{"validated_codes": [{"code": "16', finish_reason="length"),
        )
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        reasons = l2.degradation_reasons()
        assert len(reasons) == 1
        assert "truncated" in reasons[0]
        assert "4096" in reasons[0], "the reason should name the budget it hit"

    def test_a_genuine_schema_failure_still_says_schema(self):
        payload = json.dumps({"validated_codes": "not-a-list"})
        completions = ScriptedCompletions(response(payload), response(payload))
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        reasons = l2.degradation_reasons()
        assert len(reasons) == 1
        assert "malformed schema" in reasons[0]
        assert "truncated" not in reasons[0]


class TestTokenLimitDetectionIsDefensive:
    """A missing optional field must not become a fail-open."""

    def test_finish_reason_length_is_detected(self):
        assert L2SemanticDetector._hit_token_limit(response("x", "length")) is True

    def test_finish_reason_stop_is_not(self):
        assert L2SemanticDetector._hit_token_limit(response("x", "stop")) is False

    def test_a_missing_finish_reason_reads_as_not_truncated(self):
        """Test doubles omit it; raising here would be caught as an L2 error."""
        bare = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="x"))]
        )
        assert L2SemanticDetector._hit_token_limit(bare) is False

    def test_no_choices_falls_back_to_the_anthropic_field(self):
        anthropic_style = SimpleNamespace(stop_reason="max_tokens")
        assert L2SemanticDetector._hit_token_limit(anthropic_style) is True

    def test_a_response_with_nothing_useful_is_not_an_error(self):
        assert L2SemanticDetector._hit_token_limit(SimpleNamespace()) is False

    def test_a_double_without_finish_reason_still_completes_a_call(self):
        """The failure this caused: AttributeError swallowed into a fail-open."""
        bare = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=json.dumps(VALID_PAYLOAD))
                )
            ]
        )
        completions = ScriptedCompletions(bare)
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        assert l2.degradation_reasons() == []


class TestContextAnalysisIsNotFatal:
    """Nothing downstream reads it, so it cannot be allowed to void a verdict.

    Measured on `FAMILY_001`: a retry came back complete and parseable with nine
    problems and `finish_reason='stop'`, and all nine were discarded because
    `context_analysis` was null.
    """

    @pytest.mark.parametrize("value", [None, "prose", 42, []])
    def test_a_bad_context_analysis_does_not_void_the_response(self, value):
        payload = {
            "validated_codes": [
                {"code": "1601", "is_valid": True, "reason": "มีหลักฐาน"}
            ],
            "implicit_problems": [],
            "context_analysis": value,
        }
        completions = ScriptedCompletions(response(json.dumps(payload)))
        l2 = make_l2(completions)
        p = candidate()
        l2.validate_and_detect(TEXT, [p], ["1601"], {})

        assert len(completions.calls) == 1, "must not trigger a corrective retry"
        assert l2.degradation_reasons() == []
        assert p.detection_level == "L1-Validated", "the verdict must be applied"

    def test_a_missing_context_analysis_is_also_fine(self):
        payload = {"validated_codes": [], "implicit_problems": []}
        completions = ScriptedCompletions(response(json.dumps(payload)))
        l2 = make_l2(completions)
        l2.validate_and_detect(TEXT, [candidate()], ["1601"], {})

        assert len(completions.calls) == 1
        assert l2.degradation_reasons() == []

    @pytest.mark.parametrize(
        "payload",
        [
            {"implicit_problems": []},
            {"validated_codes": []},
            {"validated_codes": "x", "implicit_problems": []},
            {"validated_codes": [], "implicit_problems": ["not-an-object"]},
        ],
    )
    def test_the_verdict_fields_are_still_fatal(self, payload):
        """Relaxing context_analysis must not relax what carries the verdicts."""
        assert L2SemanticDetector._payload_shape_errors(payload)
