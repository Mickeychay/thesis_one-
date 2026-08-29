"""Guardrails for the context-window precondition on an L2 run.

A discovery-mode L2 prompt measures 3.6-3.9k tokens. Against Ollama's own
default window (4096 observed) the prompt plus its generation overflows, and
llama-server then re-evaluates the entire prompt on every request: 995 such
events were logged in one aborted Gemma 4B run, whose generation had also
collapsed to 4.75 tok/s under the accompanying memory pressure. That run read as
231 s/case. The same prompt against an 8192-token runner takes 6.7 s.

The window cannot be set per request. Ollama's OpenAI-compatible
/v1/chat/completions silently discards `options.num_ctx` from the request body —
an identical request to /api/chat yields a runner at 8192, to /v1 yields 4096 —
so it is a property of the model tag's Modelfile, and the only useful moment to
check it is before the run starts.

These tests stub the HTTP lookup: the point is the decision, not the transport.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l import run_detection  # noqa: E402
from h2l.run_detection import RunConfig, check_context_window  # noqa: E402

MODEL = "h2l/typhoon-gemma3-4b-templatefix-v2:latest"


@pytest.fixture
def declared(monkeypatch):
    """Control what the model tag appears to declare."""

    def set_value(value):
        monkeypatch.setattr(
            run_detection, "declared_num_ctx", lambda *a, **k: value
        )

    return set_value


class TestRunIsBlockedWhenThePromptWouldNotFit:
    def test_missing_num_ctx_is_refused(self, declared):
        """The exact state of the 4B tag that cost a 6.5-hour run."""
        declared(None)
        with pytest.raises(RuntimeError, match="declares no num_ctx"):
            check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)

    def test_window_below_requirement_is_refused(self, declared):
        declared(4096)
        with pytest.raises(RuntimeError, match="num_ctx=4096"):
            check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)

    def test_the_error_names_the_remedy(self, declared):
        """A refusal that does not say how to fix it just moves the dead end."""
        declared(None)
        with pytest.raises(RuntimeError) as excinfo:
            check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)
        message = str(excinfo.value)
        assert "PARAMETER num_ctx" in message
        assert "ollama create" in message

    def test_the_error_explains_why_v1_cannot_carry_the_option(self, declared):
        """Otherwise the obvious next move is to retry via the request body."""
        declared(None)
        with pytest.raises(RuntimeError, match="ignores options.num_ctx"):
            check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)


class TestRunProceedsWhenItFits:
    def test_exactly_the_requirement_passes(self, declared):
        declared(8192)
        check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)

    def test_a_larger_window_passes(self, declared):
        declared(32768)
        check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)


class TestChecksThatWouldNotApply:
    def test_l1_only_run_skips_the_check(self, monkeypatch):
        """No L2 call means no prompt to overflow; must not require a server."""

        def fail(*a, **k):
            raise AssertionError("must not probe the server on an L1-only run")

        monkeypatch.setattr(run_detection, "declared_num_ctx", fail)
        check_context_window(RunConfig(enable_l2=False), None)

    def test_no_model_skips_the_check(self, monkeypatch):
        monkeypatch.setattr(
            run_detection,
            "declared_num_ctx",
            lambda *a, **k: pytest.fail("must not probe without a model"),
        )
        check_context_window(RunConfig(enable_l2=True), None)

    def test_zero_requirement_is_an_explicit_opt_out(self, declared, monkeypatch):
        """Measuring the degraded path on purpose has to stay possible."""
        from h2l.config import get_config

        declared(None)
        monkeypatch.setattr(get_config(), "LLM_NUM_CTX", 0, raising=False)
        check_context_window(RunConfig(model=MODEL, enable_l2=True), MODEL)


class TestDeclaredNumCtxParsing:
    """The lookup reads Ollama's `parameters` block, which is plain text."""

    @pytest.fixture
    def show_payload(self, monkeypatch):
        def set_payload(parameters):
            import json as json_module

            class FakeResponse:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    return False

                def read(self):
                    return json_module.dumps({"parameters": parameters}).encode()

            monkeypatch.setattr(
                "urllib.request.urlopen", lambda *a, **k: FakeResponse()
            )

        return set_payload

    def test_reads_the_declared_value(self, show_payload):
        show_payload('temperature 0.2\nnum_ctx 8192\nstop "<end_of_turn>"')
        assert run_detection.declared_num_ctx("http://x/v1", MODEL) == 8192

    def test_absent_parameter_reads_as_none(self, show_payload):
        """The 4B tag declared only stop and temperature."""
        show_payload('stop "<end_of_turn>"\ntemperature 0.2')
        assert run_detection.declared_num_ctx("http://x/v1", MODEL) is None

    def test_empty_parameters_read_as_none(self, show_payload):
        show_payload("")
        assert run_detection.declared_num_ctx("http://x/v1", MODEL) is None

    def test_unreachable_server_reads_as_none_not_a_crash(self, monkeypatch):
        """A probe failure must not be the thing that ends the run."""

        def boom(*a, **k):
            raise OSError("connection refused")

        monkeypatch.setattr("urllib.request.urlopen", boom)
        assert run_detection.declared_num_ctx("http://x/v1", MODEL) is None
