#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared LLM provenance capture for evaluation artifacts.

Why this module exists
----------------------
IEEE reproducibility guidance asks that a reported measurement identify the
artifacts it was produced from, precisely enough that a third party can tell
whether their rerun is the same experiment. For this system that means the
generative model matters: `hyde` calls an LLM to write its hypothetical
document and the L2 layer calls an LLM to adjudicate codes, both resolving to
`Config.LOCAL_LLM_MODEL`. A run that records only dataset and code hashes
cannot answer "which model produced table 4.6?".

`scripts/compare_l2_models.py` already recorded that correctly via
`_ollama_model_inventory`, pinning each model by digest, parameter size and
quantization level. The retrieval evaluator did not. Rather than duplicate the
logic, the canonical implementation lives here and both call sites use it.

Recording the *digest* rather than just the tag is the part that carries
reproducibility weight: Ollama tags such as `:latest` are mutable, so a tag
alone does not identify the weights. A quantization level matters for the same
reason — the same model at Q4_K_M and Q8_0 are different systems under test.
"""

from __future__ import annotations

import json
import platform
import urllib.request
from typing import Any, Dict, Optional, Sequence
from urllib.parse import urlsplit, urlunsplit

# A probe against a local inference server should never stall a benchmark.
DEFAULT_PROBE_TIMEOUT = 3.0


def ollama_model_inventory(
    base_url: str,
    requested_models: Sequence[str],
    timeout: float = DEFAULT_PROBE_TIMEOUT,
) -> Dict[str, Any]:
    """Pin each requested model to the weights actually installed.

    Returns ``{"endpoint": url, "models": {tag: {...}}}``. On any failure the
    error is recorded rather than raised: a missing inventory must degrade the
    provenance record, not abort a run that is otherwise valid. Callers should
    treat ``error`` as "model identity unverified".
    """
    parts = urlsplit(base_url)
    tags_url = urlunsplit((parts.scheme, parts.netloc, "/api/tags", "", ""))
    try:
        with urllib.request.urlopen(tags_url, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return {"endpoint": tags_url, "error": str(exc), "models": {}}

    available = {
        str(item.get("name") or item.get("model") or ""): item
        for item in payload.get("models", [])
    }
    inventory: Dict[str, Any] = {}
    for model in requested_models:
        if not model:
            continue
        item = available.get(model, {})
        details = item.get("details", {}) if isinstance(item, dict) else {}
        inventory[model] = {
            "installed": bool(item),
            # A mutable tag does not identify weights; the digest does.
            "digest": item.get("digest"),
            "size_bytes": int(item.get("size", 0) or 0),
            "parameter_size": details.get("parameter_size"),
            "quantization_level": details.get("quantization_level"),
            "family": details.get("family"),
        }
    return {"endpoint": tags_url, "models": inventory}


def llm_provenance(config: Any, extra_models: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Describe the generative configuration a run executed under.

    ``consumers`` names which components in this pipeline actually call the
    model, so a reader of the artifact does not have to infer it from code:
    HyDE query generation and L2 adjudication both resolve to the same tag,
    which is what makes the ``hyde`` -> ``h2l-hyde`` pair a controlled
    comparison rather than a confounded one.
    """
    use_local = bool(getattr(config, "USE_LOCAL_LLM", True))
    local_model = str(getattr(config, "LOCAL_LLM_MODEL", "") or "")
    remote_model = str(getattr(config, "OPENROUTER_MODEL", "") or "")
    base_url = str(getattr(config, "LOCAL_LLM_BASE_URL", "") or "")
    effective = local_model if use_local else remote_model

    provenance: Dict[str, Any] = {
        "provider": "local_ollama" if use_local else "openrouter",
        "effective_model": effective,
        "local_llm_model": local_model,
        "openrouter_model": remote_model,
        "base_url": base_url if use_local else None,
        "llm_max_tokens": getattr(config, "LLM_MAX_TOKENS", None),
        "llm_temperature": getattr(config, "LLM_TEMPERATURE", None),
        "llm_timeout": getattr(config, "LLM_TIMEOUT", None),
        "llm_max_retries": getattr(config, "LLM_MAX_RETRIES", None),
        # Both consumers read the same tag. Stated explicitly because the
        # thesis relies on it: it is why the HyDE pair holds LLM quality fixed.
        "consumers": {
            "hyde_query_generation": effective,
            "l2_validation": effective,
        },
        "l2_validation_directive": getattr(config, "L2_VALIDATION_DIRECTIVE", "permissive"),
        "l2_implicit_mode": getattr(config, "L2_IMPLICIT_MODE", "discovery"),
    }

    if use_local and base_url:
        requested = [effective]
        for model in extra_models or ():
            if model and model not in requested:
                requested.append(str(model))
        provenance["ollama_model_inventory"] = ollama_model_inventory(base_url, requested)
    else:
        # Remote models expose no digest, so identity rests on the tag alone.
        provenance["ollama_model_inventory"] = None

    return provenance


def summarize_generation_fallbacks(per_strategy: Dict[str, Any]) -> Dict[str, Any]:
    """Report whether LLM-dependent strategies ran their generative step.

    HyDE degrades silently: when the LLM is unreachable it retrieves with the
    raw query, which is Naive RAG, not HyDE. A run that does not record this
    cannot support the claim that its HyDE column measures HyDE. This walks the
    per-case rows and counts the flag so the artifact answers the question.

    Returns ``{strategy: {cases, generation_fallback_cases, ..., integrity}}``
    where ``integrity`` is ``"verified_all_generated"``,
    ``"degraded_some_fallback"``, or ``"unverified_flag_absent"``.
    """
    summary: Dict[str, Any] = {}
    for strategy, rows in (per_strategy or {}).items():
        if not isinstance(rows, list):
            continue
        flags = [
            row.get("hyde_generation_fallback")
            for row in rows
            if isinstance(row, dict) and "hyde_generation_fallback" in row
        ]
        if not flags:
            # Only meaningful for strategies that have a generative step.
            if "hyde" in strategy:
                summary[strategy] = {
                    "cases": len(rows),
                    "flag_recorded_cases": 0,
                    "generation_fallback_cases": None,
                    "integrity": "unverified_flag_absent",
                }
            continue
        fallback_count = sum(1 for flag in flags if flag)
        summary[strategy] = {
            "cases": len(rows),
            "flag_recorded_cases": len(flags),
            "generation_fallback_cases": fallback_count,
            "integrity": (
                "verified_all_generated" if fallback_count == 0 else "degraded_some_fallback"
            ),
        }
    return summary


# Libraries whose version can change a reported number. requirements.txt pins
# only lower bounds and there is no lockfile, so the resolved versions are part
# of the experiment description: a reranker or BM25 implementation that changes
# its tie-breaking or normalisation shifts rankings without any code edit here.
NUMERICS_AFFECTING_PACKAGES = (
    "torch",
    "sentence-transformers",
    "transformers",
    "rank-bm25",
    "lancedb",
    "numpy",
    "scipy",
    "scikit-learn",
)


def library_versions(packages: Sequence[str] = NUMERICS_AFFECTING_PACKAGES) -> Dict[str, Any]:
    """Resolve the installed version of each numerics-affecting dependency.

    Recorded rather than asserted: the point is that a rerun can tell whether it
    is running the same stack, not to forbid upgrades. A package that is absent
    is reported as None instead of raising, because not every entry point needs
    every dependency.
    """
    try:
        from importlib.metadata import PackageNotFoundError, version
    except ImportError:  # pragma: no cover - Python < 3.8
        return {"error": "importlib.metadata unavailable"}

    resolved: Dict[str, Any] = {}
    for package in packages:
        try:
            resolved[package] = version(package)
        except PackageNotFoundError:
            resolved[package] = None
        except Exception as exc:  # pragma: no cover - defensive
            resolved[package] = f"error: {exc}"
    return resolved


def compute_environment(config: Any) -> Dict[str, Any]:
    """Describe the hardware/software the ranking was actually computed on.

    Two details here are load-bearing and were previously unrecorded:

    * ``rerank_device`` — h2l/retriever.py forces the CrossEncoder onto CPU when
      DEVICE is ``mps``, to avoid Metal driver deadlocks. So the embedder and the
      reranker can run on different devices in the same run, and a CUDA rerun is
      not bit-comparable with the reported one.
    * ``libraries`` — see NUMERICS_AFFECTING_PACKAGES.
    """
    device = str(getattr(config, "DEVICE", "") or "")
    # Mirror the rule in h2l/retriever.py Reranker.__init__ rather than guessing.
    rerank_device = "cpu" if device == "mps" else device

    environment: Dict[str, Any] = {
        "embedding_device": device or None,
        "rerank_device": rerank_device or None,
        "devices_differ": bool(device) and rerank_device != device,
        "platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python": platform.python_version(),
        "libraries": library_versions(),
    }

    try:
        import torch

        environment["torch_backends"] = {
            "cuda_available": bool(torch.cuda.is_available()),
            "mps_available": bool(
                getattr(getattr(torch.backends, "mps", None), "is_available", lambda: False)()
            ),
        }
    except Exception:
        environment["torch_backends"] = None

    return environment
