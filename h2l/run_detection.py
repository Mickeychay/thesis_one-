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
    started: float = field(default_factory=time.perf_counter)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def tick(self, ok: bool) -> None:
        with self._lock:
            self.done += 1
            if not ok:
                self.failed += 1
            done, failed = self.done, self.failed
        if done % 10 == 0 or done == self.total:
            elapsed = time.perf_counter() - self.started
            rate = done / elapsed if elapsed else 0.0
            remaining = (self.total - done) / rate if rate else 0.0
            print(
                f"  {done}/{self.total} cases  ({elapsed / 60:.1f} min elapsed, "
                f"~{remaining / 60:.1f} min left, {failed} failed)",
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
    t1 = time.perf_counter()
    if not enable_l2:
        # L1-only run: the second arm mirrors the first so the record shape and
        # every downstream consumer stay identical.
        h2l_problems = l1_problems
    else:
        try:
            h2l_problems = detector.detect_problems(text, use_l2=True, l2_model=model)
        except Exception as exc:  # noqa: BLE001 - one bad case must not kill the run
            # Fail closed to the L1 arm so the case still contributes a paired
            # observation; the error is recorded rather than silently swallowed.
            h2l_problems = l1_problems
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("L2 failed on %s: %s", case_id, error)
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
    }


def run(config: RunConfig) -> Dict:
    cases = load_cases(config.ground_truth, config.split, config.limit)
    config.output.parent.mkdir(parents=True, exist_ok=True)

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

    print(
        f"Cases: {len(pending)} pending of {len(cases)} "
        f"(split={config.split or 'all'})\n"
        f"Model: {model or 'L1-only (L2 disabled)'}  "
        f"derived-keywords: {config.derived_keywords}\n"
        f"Workers: {config.workers}  Timeout: {config.timeout}s",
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
                progress.tick(ok=record["l2_error"] is None)

    elapsed = time.perf_counter() - started
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "git_revision": _git_revision(),
        "ground_truth": str(config.ground_truth),
        "ground_truth_sha256": _sha256(config.ground_truth),
        "taxonomy": str(config.taxonomy),
        "taxonomy_sha256": _sha256(config.taxonomy),
        "detector_sha256": _sha256(ROOT / "h2l" / "detector.py"),
        "split": config.split,
        "model": model,
        "l2_enabled": config.enable_l2,
        "l2_implicit_mode": config.l2_implicit_mode,
        "derived_keywords": config.derived_keywords,
        "workers": config.workers,
        "timeout_seconds": config.timeout,
        "cases_total": len(cases),
        "cases_run": progress.done,
        "cases_failed": progress.failed,
        "wall_seconds": round(elapsed, 2),
        "predictions": str(config.output),
    }
    manifest = config.output.with_suffix(".manifest.json")
    manifest.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"\nDone in {elapsed / 60:.1f} min  "
        f"({progress.done - progress.failed} ok, {progress.failed} L2 failures)\n"
        f"  predictions: {config.output}\n  manifest:    {manifest}",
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
    for noisy in ("h2l.detector", "httpx", "openai"):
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
