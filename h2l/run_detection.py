"""Run the H2L detector over a ground-truth split and record predictions.

Design notes
------------
* **No detection logic lives here.** The cascade, its context filters and its
  conflict resolution are :class:`h2l.detector.H2LDetectorV3`'s job. This module
  only schedules work, enforces deadlines and persists results.

* **Both arms are produced in one pass.** Every case yields an L1-only
  prediction and an L1+L2 prediction from the same detector instance, so the
  downstream comparison is genuinely paired. L1 costs ~2 ms per case, so
  re-running it inside the L2 arm is cheaper than orchestrating two runs.

* **Parallelism is sized for the bottleneck.** L2 is a blocking HTTP call to a
  local inference server, so threads (not processes) are the right tool; the
  detector holds no mutable per-call state, so a single instance is shared.

* **Output is a resumable JSONL stream.** Each line is flushed as it completes,
  so an interrupted run is restarted with ``--resume`` instead of from scratch.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.metrics import expected_codes  # noqa: E402

logger = logging.getLogger(__name__)

DEFAULT_GROUND_TRUTH = ROOT / "data" / "expanded_ground_truth.json"
DEFAULT_TAXONOMY = ROOT / "data" / "problem_codes.json"


@dataclass
class RunConfig:
    ground_truth: Path = DEFAULT_GROUND_TRUTH
    taxonomy: Path = DEFAULT_TAXONOMY
    output: Path = ROOT / "output" / "predictions.jsonl"
    split: Optional[str] = "test"
    model: Optional[str] = None
    workers: int = 4
    timeout: float = 120.0
    max_retries: int = 1
    limit: Optional[int] = None
    # "strict" uses curated keywords only and is the better measured operating
    # point (micro-F1 0.465 vs 0.401). "exclusive" additionally admits derived
    # keywords owned by a single code, trading precision for a little recall.
    derived_keywords: str = "strict"
    enable_l2: bool = True
    # Which taxonomy codes L2 may propose as implicit problems. "discovery"
    # also shows categories L1 never raised, which is the only way L2 can
    # reach a problem L1 has no keyword for.
    l2_implicit_mode: str = "discovery"
    resume: bool = False


@dataclass
class _Progress:
    """Thread-safe completion counter with throttled logging."""

    total: int
    done: int = 0
    failed: int = 0
    # Cases where L2 recovered internally rather than raising. Counted apart from
    # `failed` because the case still yielded a usable paired observation, but
    # its L2 verdicts are partly or wholly missing — a reliability fact that
    # `failed` alone reported as zero.
    degraded: int = 0
    # Lowest free-RAM reading seen while the run was in progress.
    #
    # The startup check is a single snapshot, and a long run can fall far below
    # it: one 101-case run began at 6.7 GiB free and reached 1.8 GiB partway
    # through, with per-case latency going from ~26 s to ~68 s and back. A
    # manifest carrying only the startup value would vouch for conditions that
    # had stopped holding, which is the same class of error as hashing the
    # detector after the run instead of before it.
    #
    # None when psutil is unavailable.
    memory_floor_bytes: Optional[int] = None
    started: float = field(default_factory=time.perf_counter)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def _sample_memory_locked(self) -> None:
        """Record free RAM if it is the lowest seen. Caller holds the lock."""
        try:
            import psutil
        except ImportError:
            return
        available = int(psutil.virtual_memory().available)
        if self.memory_floor_bytes is None or available < self.memory_floor_bytes:
            self.memory_floor_bytes = available

    def tick(self, ok: bool, degraded: bool = False) -> None:
        with self._lock:
            self.done += 1
            if not ok:
                self.failed += 1
            if degraded:
                self.degraded += 1
            self._sample_memory_locked()
            done, failed, soft = self.done, self.failed, self.degraded
        if done % 10 == 0 or done == self.total:
            elapsed = time.perf_counter() - self.started
            rate = done / elapsed if elapsed else 0.0
            remaining = (self.total - done) / rate if rate else 0.0
            print(
                f"  {done}/{self.total} cases  ({elapsed / 60:.1f} min elapsed, "
                f"~{remaining / 60:.1f} min left, {failed} failed, "
                f"{soft} degraded)",
                flush=True,
            )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _git_revision() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return "unknown"


def _shuffle_seed() -> Optional[int]:
    """The allowlist shuffle seed for this run, or None when not shuffling.

    Read from the app config rather than the environment so it reflects whatever
    the detector actually used.
    """
    from h2l.config import get_config

    return getattr(get_config(), "L2_ALLOWLIST_SHUFFLE_SEED", None)


def _validation_directive() -> str:
    """Which wording of validation directive 4 the L2 prompt carries."""
    from h2l.config import get_config

    return getattr(get_config(), "L2_VALIDATION_DIRECTIVE", "permissive")


def declared_num_ctx(base_url: str, model: str, timeout: float = 15.0) -> Optional[int]:
    """Read `num_ctx` from a model's Modelfile parameters, or None if unset.

    Only the Modelfile can fix the context window for a run driven through the
    OpenAI SDK: Ollama's /v1/chat/completions discards `options.num_ctx` from the
    request body without erroring. So this reads what the tag itself declares.
    """
    import urllib.error
    import urllib.request

    root = base_url.rstrip("/")
    for suffix in ("/v1", "/api"):
        if root.endswith(suffix):
            root = root[: -len(suffix)]
    request = urllib.request.Request(
        f"{root}/api/show",
        data=json.dumps({"model": model}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
    except (urllib.error.URLError, OSError, json.JSONDecodeError, TimeoutError) as exc:
        logger.warning("Could not read num_ctx for %s: %s", model, exc)
        return None

    for line in str(payload.get("parameters") or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "num_ctx":
            try:
                return int(parts[1])
            except ValueError:
                return None
    return None


def check_context_window(config: "RunConfig", model: Optional[str]) -> None:
    """Refuse to start a run whose model would re-process every prompt.

    A discovery-mode L2 prompt is 3.6-3.9k tokens. Against Ollama's 4096 default
    the prompt plus its generation overflows the window and llama-server
    re-evaluates prompt chunks it should have been able to reuse: 92 such events
    across 5 cases with the 4096 tag, against 4 with the 8192 tag.

    Measured cost, same 5 cases on an otherwise idle machine: 20.4 s/case at
    4096 versus 17.7 s/case at 8192 — a real 1.15x, and no more than that. An
    earlier version of this docstring claimed ~20x by attributing an aborted
    run's 231 s/case to this cause; that run was starved of memory, which
    `check_memory_headroom` covers. Two independent problems, one symptom.
    """
    if not config.enable_l2 or not model:
        return

    from h2l.config import get_config

    app_config = get_config()
    required = int(getattr(app_config, "LLM_NUM_CTX", 8192))
    if required <= 0:
        # Deliberate opt-out, e.g. measuring the degraded path on purpose.
        print("Context window check skipped (LLM_NUM_CTX=0)", flush=True)
        return

    base_url = getattr(app_config, "LOCAL_LLM_BASE_URL", "http://localhost:11434/v1")
    declared = declared_num_ctx(base_url, model)

    if declared is None:
        raise RuntimeError(
            f"Model {model!r} declares no num_ctx, so the inference server will "
            f"use its own default (4096 observed), below the ~3.9k-token prompt "
            f"plus generation. Measured cost: 20.4 vs 17.7 s/case (1.15x).\n"
            f"  Ollama's /v1 endpoint ignores options.num_ctx, so this can only "
            f"be fixed on the model. For the Gemma 4B base tag, the Modelfile is\n"
            f"  already in the repository:\n"
            f"    ollama create h2l/typhoon-gemma3-4b-ctx8k:latest \\\n"
            f"        -f models/typhoon-gemma3-4b-ctx8k.Modelfile\n"
            f"  For any other model, write the equivalent two lines:\n"
            f"    FROM {model}\n"
            f"    PARAMETER num_ctx {required}\n"
            f"  Then rerun with --model <new-tag>. Override this check with "
            f"LLM_NUM_CTX=0 if you intend to measure the degraded path."
        )
    if declared < required:
        raise RuntimeError(
            f"Model {model!r} declares num_ctx={declared}, below the {required} "
            f"needed for a ~3.9k-token prompt plus generation. Prompt chunks will "
            f"be re-processed that could have been reused. Rebuild the tag with "
            f"PARAMETER num_ctx {required}, or set LLM_NUM_CTX to accept this."
        )
    print(f"Context window: {model} declares num_ctx={declared} (need {required}) ✓", flush=True)


def model_size_bytes(base_url: str, model: str, timeout: float = 15.0) -> Optional[int]:
    """On-disk size of a model tag, or None if it cannot be read."""
    import urllib.error
    import urllib.request

    root = base_url.rstrip("/")
    for suffix in ("/v1", "/api"):
        if root.endswith(suffix):
            root = root[: -len(suffix)]
    try:
        with urllib.request.urlopen(f"{root}/api/tags", timeout=timeout) as response:
            payload = json.load(response)
    except (urllib.error.URLError, OSError, json.JSONDecodeError, TimeoutError) as exc:
        logger.warning("Could not read model size for %s: %s", model, exc)
        return None

    for entry in payload.get("models") or []:
        if entry.get("name") == model:
            size = entry.get("size")
            return int(size) if isinstance(size, (int, float)) else None
    return None


def check_memory_headroom(config: "RunConfig", model: Optional[str]) -> None:
    """Warn when there is not enough free RAM to hold the model comfortably.

    This is the cause that actually cost a run. An aborted Gemma 4B attempt came
    out at ~231 s/case; the same tag on the same machine, idle, runs 20.4 s/case.
    The difference was memory: the scheduler logged
    `model predicted to exceed available memory, evicting` with
    `system_free="2.1 GiB"` and `system_limited=true`, and generation throughput
    collapsed from ~40 tok/s to 4.75 tok/s — a ~12x slowdown that no output
    metric records.

    A warning rather than a refusal, because free memory is a moving target: it
    can recover before the first case or degrade after the last check, and a hard
    stop on a transient reading would be worse than a slow run. The point is that
    the run's log says which regime it was in, so a latency number can never
    again be read as a property of the model when it was a property of the
    machine.
    """
    if not config.enable_l2 or not model:
        return

    try:
        import psutil
    except ImportError:
        logger.info("psutil unavailable; skipping the memory headroom check")
        return

    from h2l.config import get_config

    base_url = getattr(
        get_config(), "LOCAL_LLM_BASE_URL", "http://localhost:11434/v1"
    )
    size = model_size_bytes(base_url, model)
    available = psutil.virtual_memory().available
    gib = float(1 << 30)

    if size is None:
        print(f"Memory: {available / gib:.1f} GiB free (model size unknown)", flush=True)
        return

    # Weights plus KV cache, activations and the server process. The multiplier is
    # deliberately loose: the aborted run needed 3.1 GiB predicted for a 2.4 GiB
    # tag, and being wrong in the safe direction only costs a warning.
    needed = size * 1.3
    if available < needed:
        print(
            f"⚠️  Memory: {available / gib:.1f} GiB free, ~{needed / gib:.1f} GiB "
            f"wanted for {model} ({size / gib:.1f} GiB on disk).\n"
            f"    Latency measured under this condition is a property of the "
            f"machine, not the model: a prior run at 2.1 GiB free took "
            f"231 s/case against 20.4 s/case idle (generation 4.75 vs ~40 tok/s).\n"
            f"    Close other applications before measuring, or treat the timings "
            f"from this run as unusable.",
            flush=True,
        )
    else:
        print(
            f"Memory: {available / gib:.1f} GiB free, "
            f"~{needed / gib:.1f} GiB wanted for {model} ✓",
            flush=True,
        )


def load_cases(path: Path, split: Optional[str], limit: Optional[int] = None) -> List[Dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload["cases"] if isinstance(payload, dict) else payload
    if split:
        missing = [c.get("case_id", "?") for c in cases if "split" not in c]
        if missing:
            raise ValueError(
                f"{len(missing)} case(s) have no 'split' field (e.g. {missing[:5]}); "
                "cannot honour --split"
            )
        cases = [c for c in cases if c.get("split") == split]
    return cases[:limit] if limit else cases


def _already_done(output: Path) -> set:
    """Case ids present in a previous run, tolerating a truncated final line."""
    if not output.exists():
        return set()
    seen = set()
    with output.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                seen.add(json.loads(line)["case_id"])
            except (json.JSONDecodeError, KeyError):
                continue
    return seen


def _build_detector(config: RunConfig):
    """Instantiate the production cascade with deadlines applied."""
    from h2l.config import get_config
    from h2l.detector import H2LDetectorV3

    app_config = get_config()
    app_config.LLM_TIMEOUT = config.timeout
    app_config.LLM_MAX_RETRIES = config.max_retries
    if config.model:
        app_config.LOCAL_LLM_MODEL = config.model

    detector = H2LDetectorV3(
        config=app_config,
        taxonomy_path=str(config.taxonomy),
        enable_l2=config.enable_l2,
        allow_exclusive_derived_only=(config.derived_keywords == "exclusive"),
        l2_implicit_mode=config.l2_implicit_mode,
    )
    if config.model and detector.l2_detector is not None:
        detector.l2_detector.model = config.model
    return detector


def _detect_case(
    detector, case: Dict, model: Optional[str], enable_l2: bool = True
) -> Dict:
    """Produce the paired L1-only / L1+L2 record for a single case."""
    case_id = case.get("case_id", "")
    text = case.get("case_description", "") or ""

    t0 = time.perf_counter()
    l1_problems = detector.detect_problems(text, use_l2=False)
    l1_seconds = time.perf_counter() - t0

    error = None
    degraded: List[str] = []
    l2 = getattr(detector, "l2_detector", None)
    t1 = time.perf_counter()
    if not enable_l2:
        # L1-only run: the second arm mirrors the first so the record shape and
        # every downstream consumer stay identical.
        h2l_problems = l1_problems
    else:
        if l2 is not None:
            l2.reset_degradation()
        try:
            h2l_problems = detector.detect_problems(text, use_l2=True, l2_model=model)
        except Exception as exc:  # noqa: BLE001 - one bad case must not kill the run
            # Fail closed to the L1 arm so the case still contributes a paired
            # observation; the error is recorded rather than silently swallowed.
            h2l_problems = l1_problems
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("L2 failed on %s: %s", case_id, error)
        # A fail-open inside L2 recovers without raising, so it never reaches the
        # handler above. Left unrecorded it made a run whose log held a malformed
        # response and two timeouts report `cases_failed: 0` — the metrics were
        # right, the reliability claim was not.
        if l2 is not None:
            degraded = l2.degradation_reasons()
            if degraded:
                logger.warning(
                    "L2 failed open on %s (%d time(s)): %s",
                    case_id,
                    len(degraded),
                    "; ".join(degraded),
                )
    h2l_seconds = time.perf_counter() - t1

    def summarise(problems: Sequence[Dict]) -> List[Dict]:
        return [
            {
                "code": p.get("code"),
                "name": p.get("name"),
                "severity": p.get("severity"),
                "confidence": p.get("confidence"),
                "detection_level": p.get("detection_level"),
                "reasoning": p.get("reasoning"),
            }
            for p in problems
        ]

    l1_codes = [p.get("code") for p in l1_problems if p.get("code")]
    h2l_codes = [p.get("code") for p in h2l_problems if p.get("code")]

    return {
        "case_id": case_id,
        "split": case.get("split"),
        "complexity": case.get("complexity"),
        "category": case.get("category"),
        "gold_codes": expected_codes(case),
        "l1_codes": l1_codes,
        "h2l_codes": h2l_codes,
        "l2_added": sorted(set(h2l_codes) - set(l1_codes)),
        "l2_removed": sorted(set(l1_codes) - set(h2l_codes)),
        "l1_problems": summarise(l1_problems),
        "h2l_problems": summarise(h2l_problems),
        "l1_seconds": round(l1_seconds, 4),
        "h2l_seconds": round(h2l_seconds, 4),
        "l2_error": error,
        # L2 recovered internally instead of raising: the case still produced a
        # usable record, but its L2 verdicts are partly or wholly absent. Kept
        # separate from `l2_error` (which means the call raised) so a reader can
        # tell "no answer" from "no call".
        "l2_degraded": degraded or None,
    }


def run(config: RunConfig) -> Dict:
    cases = load_cases(config.ground_truth, config.split, config.limit)
    config.output.parent.mkdir(parents=True, exist_ok=True)

    # Hash the detector NOW, not when the manifest is written. Python compiles a
    # module once at import, so editing detector.py during a run cannot change
    # what the run does — but hashing it at the end records a version that never
    # executed. That happened: a 24-minute run was stamped with a sha whose code
    # was written 9 minutes before the run finished. The metrics were unaffected
    # and the label was still wrong, which is the kind of provenance error that
    # is invisible afterwards and impossible to correct from the artefact alone.
    detector_sha = _sha256(ROOT / "h2l" / "detector.py")

    # Recorded because latency is only interpretable alongside it. An aborted run
    # at 2.1 GiB free measured 231 s/case where an idle machine measures 20.4;
    # without this field in the artefact, that number reads as a property of the
    # model. Sampled at the start, when the decision to trust the run is made.
    memory_available_bytes: Optional[int] = None
    try:
        import psutil

        memory_available_bytes = int(psutil.virtual_memory().available)
    except ImportError:
        pass

    done = _already_done(config.output) if config.resume else set()
    if done:
        print(f"Resuming: {len(done)} case(s) already recorded", flush=True)
    pending = [c for c in cases if c.get("case_id") not in done]

    detector = _build_detector(config)
    l2 = detector.l2_detector
    if config.enable_l2 and (l2 is None or not l2.is_ready):
        raise RuntimeError(
            "L2 detector is not ready. Check that the local inference server is "
            "reachable and that the requested model is pulled."
        )
    model = (config.model or (l2.model if l2 else None)) if config.enable_l2 else None

    # Two preconditions that both surface as "this model is slow" and neither of
    # which any output metric records. The context window is a hard stop (it is a
    # static property of the tag); memory is a warning (it moves).
    check_context_window(config, model)
    check_memory_headroom(config, model)

    print(
        f"Cases: {len(pending)} pending of {len(cases)} "
        f"(split={config.split or 'all'})\n"
        f"Model: {model or 'L1-only (L2 disabled)'}  "
        f"derived-keywords: {config.derived_keywords}\n"
        f"Workers: {config.workers}  Timeout: {config.timeout}s",
        flush=True,
    )

    # Announce a shuffled allowlist loudly. The manifest records the seed, but
    # someone watching the run needs to know its metrics are a diagnostic and are
    # not comparable to the headline configurations.
    shuffle_seed = _shuffle_seed()
    if shuffle_seed is not None:
        print(
            f"⚠️  DIAGNOSTIC RUN: discovery allowlist reordered "
            f"(seed {shuffle_seed}).\n"
            f"    Same codes, different order — tests whether L2 selects by "
            f"position rather than content.\n"
            f"    Metrics from this run are NOT comparable to the main results.",
            flush=True,
        )

    directive = _validation_directive()
    if str(directive).lower() != "permissive":
        print(
            f"⚠️  DIAGNOSTIC RUN: validation directive = {directive!r} "
            f"(shipped wording is 'permissive').\n"
            f"    The L2 prompt differs from the one every published number was "
            f"measured with.\n"
            f"    Metrics from this run are NOT comparable to the main results.",
            flush=True,
        )

    progress = _Progress(total=len(pending))
    write_lock = threading.Lock()
    started = time.perf_counter()

    mode = "a" if (config.resume and config.output.exists()) else "w"
    with config.output.open(mode, encoding="utf-8") as sink:
        with ThreadPoolExecutor(max_workers=config.workers) as pool:
            futures = {
                pool.submit(_detect_case, detector, case, model, config.enable_l2): case
                for case in pending
            }
            for future in as_completed(futures):
                case = futures[future]
                try:
                    record = future.result()
                except Exception as exc:  # noqa: BLE001
                    logger.error("Case %s crashed: %s", case.get("case_id"), exc)
                    progress.tick(ok=False)
                    continue
                with write_lock:
                    sink.write(json.dumps(record, ensure_ascii=False) + "\n")
                    sink.flush()
                progress.tick(
                    ok=record["l2_error"] is None,
                    degraded=bool(record.get("l2_degraded")),
                )

    elapsed = time.perf_counter() - started
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "git_revision": _git_revision(),
        "ground_truth": str(config.ground_truth),
        "ground_truth_sha256": _sha256(config.ground_truth),
        "taxonomy": str(config.taxonomy),
        "taxonomy_sha256": _sha256(config.taxonomy),
        "detector_sha256": detector_sha,
        "split": config.split,
        "model": model,
        "l2_enabled": config.enable_l2,
        "l2_implicit_mode": config.l2_implicit_mode,
        # Non-null means the discovery allowlist was reordered for this run: a
        # diagnostic for the position-selection finding, not a headline result.
        # Recorded so such a run can never be mistaken for a comparable one.
        "l2_allowlist_shuffle_seed": _shuffle_seed(),
        # Which wording of validation directive 4 the prompt carried. Anything
        # other than "permissive" means the prompt differed from the one every
        # published number was measured with, so the run is a diagnostic.
        "l2_validation_directive": _validation_directive(),
        "derived_keywords": config.derived_keywords,
        "workers": config.workers,
        "timeout_seconds": config.timeout,
        "cases_total": len(cases),
        "cases_run": progress.done,
        "cases_failed": progress.failed,
        # Cases where L2 failed open: it recovered without raising, so the case
        # is not "failed", but its verdicts are partly or wholly missing. Kept
        # distinct because a run reporting `cases_failed: 0` while its log held
        # a malformed response and two timeouts was making a reliability claim
        # that was not true.
        "cases_l2_degraded": progress.degraded,
        # Free RAM at the start of the run. Latency is not interpretable without
        # it: the same model tag measured 231 s/case at 2.1 GiB free and
        # 20.4 s/case idle. A timing without this field cannot be told apart from
        # a property of the model.
        "memory_available_bytes": memory_available_bytes,
        # ...and the lowest reading seen while the run was in progress, because
        # the value above is a single snapshot that a long run can outlive. One
        # 101-case run started at 6.7 GiB and reached 1.8 GiB partway through,
        # its per-case latency moving ~26 s -> ~68 s -> ~25 s. Reporting only the
        # startup figure would vouch for conditions that had stopped holding.
        "memory_floor_bytes": progress.memory_floor_bytes,
        "wall_seconds": round(elapsed, 2),
        "predictions": str(config.output),
    }
    manifest = config.output.with_suffix(".manifest.json")
    manifest.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"\nDone in {elapsed / 60:.1f} min  "
        f"({progress.done - progress.failed} ok, {progress.failed} L2 failures, "
        f"{progress.degraded} degraded)\n"
        f"  predictions: {config.output}\n  manifest:    {manifest}",
        flush=True,
    )

    # Say so at the end, not only at the start: the run may have begun with room
    # to spare and lost it. Whoever reads the timings needs to know that before
    # quoting them, and the completion summary is what gets read.
    floor = progress.memory_floor_bytes
    if floor is not None and memory_available_bytes is not None:
        gib = float(1 << 30)
        if floor < memory_available_bytes * 0.5:
            print(
                f"  ⚠️  free RAM fell from {memory_available_bytes / gib:.1f} GiB "
                f"at start to {floor / gib:.1f} GiB during the run.\n"
                f"      Metrics are unaffected, but per-case timings from this run "
                f"describe the machine as much as the model.",
                flush=True,
            )

    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ground-truth", type=Path, default=DEFAULT_GROUND_TRUTH)
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--output", type=Path, default=RunConfig.output)
    parser.add_argument(
        "--split",
        default="test",
        help="ground-truth split to run; pass 'all' to disable filtering",
    )
    parser.add_argument("--model", default=None, help="override the L2 model id")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--max-retries", type=int, default=1)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--derived-keywords",
        choices=("strict", "exclusive"),
        default="strict",
        help=(
            "strict = curated evidence only (default; best measured F1/F2); "
            "exclusive = also admit single-owner derived keywords (higher recall)"
        ),
    )
    parser.add_argument(
        "--no-l2", action="store_true", help="run the L1 stage only"
    )
    parser.add_argument(
        "--l2-implicit-mode",
        choices=("off", "covered", "discovery"),
        default="discovery",
        help=(
            "which codes L2 may propose as implicit problems: "
            "off = validation only; covered = categories L1 already raised; "
            "discovery = also categories L1 never raised (default)"
        ),
    )
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    # httpx and openai log every request, which drowns a 101-case run. The
    # detector does not: its per-candidate commentary is at INFO, and the handful
    # of WARNINGs it emits are all diagnostic — a corrective retry, a truncated
    # response, a field being ignored.
    #
    # It used to be silenced to ERROR alongside them, which hid exactly the lines
    # that explain a degraded case. The L1-derived run's log contains no record
    # of the two retries it performed, so "2 degraded" arrived with no visible
    # cause and the reason had to be reconstructed by re-running the cases.
    logging.getLogger("h2l.detector").setLevel(logging.WARNING)
    for noisy in ("httpx", "openai"):
        logging.getLogger(noisy).setLevel(logging.ERROR)

    # Local inference only: a stray cloud key would silently change the system
    # under test and invalidate the run's provenance.
    os.environ.pop("ANTHROPIC_API_KEY", None)
    os.environ.pop("OPENROUTER_API_KEY", None)

    run(
        RunConfig(
            ground_truth=args.ground_truth,
            taxonomy=args.taxonomy,
            output=args.output,
            split=None if args.split == "all" else args.split,
            model=args.model,
            workers=args.workers,
            timeout=args.timeout,
            max_retries=args.max_retries,
            limit=args.limit,
            derived_keywords=args.derived_keywords,
            enable_l2=not args.no_l2,
            l2_implicit_mode=args.l2_implicit_mode,
            resume=args.resume,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
