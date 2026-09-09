#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Decide whether the reranker can move from CPU to MPS without changing results.

Why this exists
---------------
Profiling the /analyze path showed the cross-encoder reranker is 97.6% of
retrieval latency: ~19.9 s of a ~20.3 s request. `h2l/retriever.py` pins it to
CPU when DEVICE is `mps`, with the comment "avoid MPS Metal driver deadlocks in
loops". A 25-iteration soak on torch 2.8.0 did not deadlock and ran ~3x faster,
so the pin may be obsolete — but "faster" is only usable if the ranking is
unchanged, because every nDCG/MAP figure in Chapter 4 depends on document order.

This script answers one question: **if the reranker runs on a different device,
does any reported number change?**

Design notes
------------
*One model in memory at a time.* The first version of this script held both
rerankers at once — two copies of a 568M-parameter model, ~4.6 GB. On a Mac's
unified memory that filled swap (19.9 of 20.5 GB) and the run fell into
thrashing: the process sat at 11% CPU waiting on disk and took 3.5 hours to
reach 50 of 101 cases. Candidate pools are now built once, then each device
scores every case in its own pass with the other model unloaded, which halves
peak memory. Same comparison, without the paging.

*Checkpointed.* Each phase is written to disk as it completes, so stopping the
run — or hitting memory pressure again — does not discard finished work. Re-run
the same command to resume.

*Same candidate pool for both arms.* Both devices score an identical document
set, so a difference is attributable to the device and not to candidate
selection. Relevance judging and metric computation use the project's own
`judge_relevance` and `compute_all_metrics`, so the output is comparable with the
reported tables rather than a re-derivation.

*The model is built directly, not through `Reranker`.* That class re-applies the
CPU pin for `device == "mps"`, which is the thing under test.

Interpreting the outcome
------------------------
  identical
      Moving is free. No table needs regenerating; switch the default and let
      eval/provenance.py record the device.

  metrics_unchanged_ties_reordered
      Order differs but only among documents sharing a relevance grade, so every
      reported metric is unchanged. Safe to switch, but say "metrics unchanged"
      rather than "bit-identical".

  metrics_changed
      Reported numbers move. Then it is a choice between keeping the reference
      device for table generation (recording that the demo differs) or re-running
      and re-reporting every affected table.

Usage
-----
    # Full check over the test split; resumes if interrupted
    python scripts/verify_reranker_device_parity.py

    # Quick smoke run
    python scripts/verify_reranker_device_parity.py --max-cases 8

    # After moving to an NVIDIA box
    python scripts/verify_reranker_device_parity.py --devices cpu cuda

    # Check the tuning knobs instead of the device
    python scripts/verify_reranker_device_parity.py --devices cpu cpu \
        --max-length-b 1024 --batch-size-b 8

    # Start over rather than resuming
    python scripts/verify_reranker_device_parity.py --fresh

Close other memory-heavy applications first. Roughly 25 s/case on CPU and
8 s/case on MPS, so a full 101-case run is about an hour when not swapping.
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

K_VALUES = [5, 10]
TRACKED_METRICS = (
    [f"nDCG@{k}" for k in K_VALUES] + [f"P@{k}" for k in K_VALUES] + ["MAP", "MRR"]
)


def _arm_signature(device: str, max_length: int, batch_size: int) -> str:
    """Identity of one arm, so a checkpoint cannot be reused across settings."""
    return f"{device}|max_length={max_length}|batch_size={batch_size}"


def _device_availability() -> Dict[str, bool]:
    try:
        import torch
    except ImportError:
        return {"cpu": True, "mps": False, "cuda": False}
    mps = getattr(torch.backends, "mps", None)
    return {
        "cpu": True,
        "mps": bool(mps and mps.is_available()),
        "cuda": bool(torch.cuda.is_available()),
    }


def _release_device_memory(device: str) -> None:
    """Drop the model's memory before loading the next one.

    Without this the second model is allocated while the first is still resident,
    which is what caused the swap thrashing this script now avoids.
    """
    gc.collect()
    try:
        import torch

        if device == "mps" and hasattr(torch, "mps"):
            torch.mps.empty_cache()
        elif device == "cuda":
            torch.cuda.empty_cache()
    except Exception:
        pass


def _candidate_pool(retriever, query: str, fusion_k: int) -> List[Any]:
    """Reproduce HybridRetriever's pre-rerank pool for one query.

    Mirrors h2l/retriever.py HybridRetriever.retrieve up to (but not including)
    reranking, so both arms score an identical candidate set.
    """
    from h2l.retriever import _rrf_fusion

    bm25_k = retriever.config.BM25_K
    dense_hits = (
        retriever.dense_retriever.search(query, top_k=bm25_k)
        if retriever.dense_retriever
        else []
    )
    bm25_hits = (
        retriever.lexical_retriever.search(query, top_k=bm25_k)
        if retriever.lexical_retriever
        else []
    )

    if dense_hits and bm25_hits:
        fused = _rrf_fusion(dense_hits, bm25_hits, k=fusion_k, rrf_k=retriever.config.RRF_K)
    elif bm25_hits:
        fused = bm25_hits[:fusion_k]
    else:
        fused = dense_hits[:fusion_k]

    return [retriever.doc_map[doc_id] for doc_id, _ in fused if doc_id in retriever.doc_map]


def _score_all_cases(
    *,
    model_name: str,
    device: str,
    max_length: int,
    batch_size: int,
    work: List[Dict[str, Any]],
    label: str,
) -> Tuple[Dict[str, List[List[float]]], float]:
    """Score every case on one device, then release the model.

    Returns {case_id: [[doc_id, score], ...]} plus the total scoring seconds.
    """
    from sentence_transformers import CrossEncoder

    print(f"[{label}] loading reranker on {device} ...", flush=True)
    model = CrossEncoder(model_name, device=device, trust_remote_code=True)
    model.max_length = max_length
    model.model.eval()

    scores_by_case: Dict[str, List[List[float]]] = {}
    elapsed = 0.0
    try:
        for index, item in enumerate(work, start=1):
            pairs = [(item["query"], text) for text in item["texts"]]
            started = time.perf_counter()
            scores = model.predict(pairs, batch_size=batch_size, convert_to_numpy=True)
            elapsed += time.perf_counter() - started
            scores_by_case[item["case_id"]] = [
                [int(doc_id), float(score)] for doc_id, score in zip(item["doc_ids"], scores)
            ]
            if index % 10 == 0 or index == len(work):
                rate = elapsed / index
                remaining = rate * (len(work) - index)
                print(
                    f"[{label}] {index}/{len(work)}  {elapsed:.0f}s elapsed  "
                    f"~{remaining / 60:.0f} min remaining",
                    flush=True,
                )
    finally:
        del model
        _release_device_memory(device)
        print(f"[{label}] model released", flush=True)

    return scores_by_case, elapsed


def _load_checkpoint(path: Path, signature: Dict[str, Any]) -> Dict[str, Any]:
    """Reuse a checkpoint only when it describes the same experiment."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if payload.get("signature") != signature:
        print("checkpoint describes a different configuration; starting fresh")
        return {}
    return payload


def _save_checkpoint(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check whether moving the reranker between devices changes results"
    )
    parser.add_argument(
        "--devices",
        nargs=2,
        default=["cpu", "mps"],
        metavar=("REFERENCE", "CANDIDATE"),
        help="reference device (the one that produced the reported tables) and the "
             "candidate device (default: cpu mps)",
    )
    parser.add_argument("--max-cases", type=int, default=None,
                        help="limit the number of test cases (default: all)")
    parser.add_argument("--top-k", type=int, default=15,
                        help="ranked documents retained (default: 15, as reported)")
    parser.add_argument("--max-length-a", type=int, default=None,
                        help="reference max_length (default: Config.RERANK_MAX_LENGTH)")
    parser.add_argument("--batch-size-a", type=int, default=None,
                        help="reference batch_size (default: Config.RERANK_BATCH_SIZE)")
    parser.add_argument("--max-length-b", type=int, default=None,
                        help="candidate max_length (default: same as reference)")
    parser.add_argument("--batch-size-b", type=int, default=None,
                        help="candidate batch_size (default: same as reference)")
    parser.add_argument("--ground-truth", default="data/expanded_ground_truth.json")
    parser.add_argument("--output", default="evaluation_results/reranker_device_parity.json")
    parser.add_argument("--checkpoint", default=None,
                        help="checkpoint path (default: <output>.checkpoint)")
    parser.add_argument("--fresh", action="store_true",
                        help="ignore any existing checkpoint and start over")
    args = parser.parse_args()

    reference_device, candidate_device = args.devices

    availability = _device_availability()
    for device in (reference_device, candidate_device):
        if not availability.get(device, False):
            print(
                f"device {device!r} is not available on this machine "
                f"(available: {[d for d, ok in availability.items() if ok]})",
                file=sys.stderr,
            )
            return 2

    from evaluate_h2l_proper import (
        EvaluationRunner,
        build_relevance_keywords,
        compute_all_metrics,
        judge_relevance,
        load_test_cases_from_ground_truth,
    )
    from h2l.config import get_config

    config = get_config()
    runner = EvaluationRunner()
    retriever = runner._get_retriever("basic")  # hybrid: BM25 + dense + RRF + rerank
    if retriever.reranker is None:
        print("USE_RERANK is off, so there is nothing to compare", file=sys.stderr)
        return 2

    max_length_a = args.max_length_a or config.RERANK_MAX_LENGTH
    batch_size_a = args.batch_size_a or config.RERANK_BATCH_SIZE
    max_length_b = args.max_length_b or max_length_a
    batch_size_b = args.batch_size_b or batch_size_a

    arm_a = _arm_signature(reference_device, max_length_a, batch_size_a)
    arm_b = _arm_signature(candidate_device, max_length_b, batch_size_b)
    if arm_a == arm_b:
        print("both arms are identical; nothing to compare", file=sys.stderr)
        return 2

    cases = load_test_cases_from_ground_truth(args.ground_truth)
    if args.max_cases:
        cases = cases[: args.max_cases]

    signature = {
        "arm_a": arm_a,
        "arm_b": arm_b,
        "top_k": args.top_k,
        "cases": len(cases),
        "ground_truth": args.ground_truth,
        "reranker_model": config.RERANK_MODEL,
        "fusion_k": config.FUSION_K,
        "bm25_k": config.BM25_K,
    }

    checkpoint_path = Path(args.checkpoint or (args.output + ".checkpoint"))
    state = {} if args.fresh else _load_checkpoint(checkpoint_path, signature)
    state.setdefault("signature", signature)
    state.setdefault("scores", {})
    state.setdefault("timings", {})

    print(f"reference : {arm_a}")
    print(f"candidate : {arm_b}")
    print(f"cases     : {len(cases)}   top_k: {args.top_k}")
    if state["scores"]:
        print(f"resuming  : already have {sorted(state['scores'])}")

    # ── Phase 1: candidate pools (cheap; dense + BM25 only) ──────────────────
    print("\n[pools] building candidate pools ...", flush=True)
    work: List[Dict[str, Any]] = []
    pool_started = time.perf_counter()
    for case in cases:
        query = case.get("case_description", "")
        if not query:
            continue
        pool = _candidate_pool(retriever, query, config.FUSION_K)
        if not pool:
            continue
        expected = (case.get("expected_diagnosis") or {}).get("problem_list", [])
        work.append(
            {
                "case_id": case.get("case_id"),
                "query": query,
                "expected": expected,
                "keywords": build_relevance_keywords(expected, runner.taxonomy),
                "doc_ids": [getattr(doc, "id", None) for doc in pool],
                "texts": [getattr(doc, "text", "") for doc in pool],
            }
        )
    print(
        f"[pools] {len(work)} cases ready in {time.perf_counter() - pool_started:.0f}s",
        flush=True,
    )

    # ── Phase 2 & 3: score each arm separately, one model resident at a time ──
    arms = (
        (arm_a, reference_device, max_length_a, batch_size_a, "arm A"),
        (arm_b, candidate_device, max_length_b, batch_size_b, "arm B"),
    )
    for signature_key, device, max_length, batch_size, label in arms:
        if signature_key in state["scores"]:
            print(f"[{label}] already scored; skipping")
            continue
        scores, elapsed = _score_all_cases(
            model_name=config.RERANK_MODEL,
            device=device,
            max_length=max_length,
            batch_size=batch_size,
            work=work,
            label=label,
        )
        state["scores"][signature_key] = scores
        state["timings"][signature_key] = round(elapsed, 2)
        _save_checkpoint(checkpoint_path, state)
        print(f"[{label}] checkpoint saved", flush=True)

    # ── Phase 4: compare ─────────────────────────────────────────────────────
    scores_a = state["scores"][arm_a]
    scores_b = state["scores"][arm_b]
    doc_text = {item["case_id"]: dict(zip(item["doc_ids"], item["texts"])) for item in work}

    def rank(entries: List[List[float]]) -> List[Tuple[int, float]]:
        ordered = sorted(entries, key=lambda pair: pair[1], reverse=True)
        return [(int(doc_id), float(score)) for doc_id, score in ordered[: args.top_k]]

    per_case: List[Dict[str, Any]] = []
    order_flips = grade_flips = metric_flips = 0
    worst_score_delta = worst_metric_delta = 0.0

    for item in work:
        case_id = item["case_id"]
        if case_id not in scores_a or case_id not in scores_b:
            continue
        ranked_a = rank(scores_a[case_id])
        ranked_b = rank(scores_b[case_id])
        texts = doc_text[case_id]

        grades_a = [
            judge_relevance(texts.get(doc_id, ""), item["keywords"], item["expected"])
            for doc_id, _ in ranked_a
        ]
        grades_b = [
            judge_relevance(texts.get(doc_id, ""), item["keywords"], item["expected"])
            for doc_id, _ in ranked_b
        ]
        metrics_a = compute_all_metrics(grades_a, k_values=list(K_VALUES))
        metrics_b = compute_all_metrics(grades_b, k_values=list(K_VALUES))

        ids_a = [doc_id for doc_id, _ in ranked_a]
        ids_b = [doc_id for doc_id, _ in ranked_b]
        score_delta = max(
            (abs(a - b) for (_, a), (_, b) in zip(ranked_a, ranked_b)), default=0.0
        )
        worst_score_delta = max(worst_score_delta, score_delta)

        deltas = {
            metric: float(metrics_b.get(metric, 0.0)) - float(metrics_a.get(metric, 0.0))
            for metric in TRACKED_METRICS
        }
        case_metric_delta = max((abs(value) for value in deltas.values()), default=0.0)
        worst_metric_delta = max(worst_metric_delta, case_metric_delta)

        order_changed = ids_a != ids_b
        grades_changed = grades_a != grades_b
        metrics_changed = case_metric_delta > 1e-12
        order_flips += int(order_changed)
        grade_flips += int(grades_changed)
        metric_flips += int(metrics_changed)

        if order_changed or metrics_changed:
            per_case.append(
                {
                    "case_id": case_id,
                    "order_changed": order_changed,
                    # Order can change without metrics changing, when the swapped
                    # documents share a relevance grade. That distinction is the
                    # whole point of this script.
                    "grades_changed": grades_changed,
                    "metrics_changed": metrics_changed,
                    "max_score_delta": score_delta,
                    "metric_deltas": {m: d for m, d in deltas.items() if abs(d) > 1e-12},
                    "reference_ids": ids_a,
                    "candidate_ids": ids_b,
                }
            )

    evaluated = len([i for i in work if i["case_id"] in scores_a and i["case_id"] in scores_b])
    time_a = state["timings"].get(arm_a)
    time_b = state["timings"].get(arm_b)

    if metric_flips == 0 and order_flips == 0:
        verdict = "identical"
        guidance = (
            f"{candidate_device} produces bit-identical rankings across {evaluated} "
            "cases. Switching is free: no table needs regenerating."
        )
    elif metric_flips == 0:
        verdict = "metrics_unchanged_ties_reordered"
        guidance = (
            f"{candidate_device} reorders {order_flips} of {evaluated} cases, but only "
            "among documents sharing a relevance grade, so every reported metric is "
            "unchanged. Safe to switch; state it as 'metrics unchanged' rather than "
            "'bit-identical'."
        )
    else:
        verdict = "metrics_changed"
        guidance = (
            f"{candidate_device} changes reported metrics in {metric_flips} of "
            f"{evaluated} cases (worst delta {worst_metric_delta:.3e}). Either keep "
            f"{reference_device} for table generation and record that the demo uses a "
            "different device, or re-run and re-report every affected table."
        )

    report = {
        "reference": {
            "device": reference_device,
            "max_length": max_length_a,
            "batch_size": batch_size_a,
            "scoring_seconds": time_a,
        },
        "candidate": {
            "device": candidate_device,
            "max_length": max_length_b,
            "batch_size": batch_size_b,
            "scoring_seconds": time_b,
        },
        "speedup": round(time_a / time_b, 3) if (time_a and time_b) else None,
        "cases_evaluated": evaluated,
        "cases_requested": len(cases),
        "top_k": args.top_k,
        "order_flips": order_flips,
        "grade_flips": grade_flips,
        "metric_flips": metric_flips,
        "max_score_delta": worst_score_delta,
        "max_metric_delta": worst_metric_delta,
        "tracked_metrics": TRACKED_METRICS,
        "verdict": verdict,
        "guidance": guidance,
        "differing_cases": per_case,
        "reranker_model": config.RERANK_MODEL,
        "candidate_pool_size": config.FUSION_K,
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print()
    print("=" * 72)
    print(f"cases evaluated   : {evaluated} / {len(cases)}")
    print(f"order flips       : {order_flips}")
    print(f"grade flips       : {grade_flips}")
    print(f"metric flips      : {metric_flips}")
    print(f"max score delta   : {worst_score_delta:.3e}")
    print(f"max metric delta  : {worst_metric_delta:.3e}")
    if time_a:
        print(f"scoring {reference_device:>4s}      : {time_a:.1f}s")
    if time_b:
        print(f"scoring {candidate_device:>4s}      : {time_b:.1f}s"
              + (f"   speedup={time_a / time_b:.2f}x" if time_a else ""))
    print(f"verdict           : {verdict}")
    print()
    print(guidance)
    print(f"report written to : {output}")
    print("=" * 72)

    # Non-zero exit when metrics move, so this can gate a change.
    return 1 if metric_flips else 0


if __name__ == "__main__":
    raise SystemExit(main())
