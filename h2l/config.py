#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration Module
--------------------
จัดการ configuration สำหรับ RAG Bot
"""

import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

def _as_bool(s: str, default=False):
    """Convert string to boolean"""
    if s is None:
        return default
    return str(s).lower() in {"1", "true", "yes", "y", "on"}


def _as_csv_list(value: str, default):
    raw_values = str(value or "").split(",") if value else list(default)
    return tuple(dict.fromkeys(item.strip() for item in raw_values if item and item.strip()))


def _normalize_model_tag(model: str) -> str:
    """Match Ollama's reported model IDs, which always carry an explicit tag.

    ``/v1/models`` returns ``h2l/typhoon2-8b-instruct:latest``, so a bare name
    from the environment would never match the installed-model set and every
    L2 request would be rejected as unavailable.
    """
    name = str(model or "").strip()
    if not name or ":" in name.rsplit("/", 1)[-1]:
        return name
    return f"{name}:latest"

def _default_device() -> str:
    """Pick a safe default device for local Mac and Linux/cloud runtimes."""
    explicit_device = os.getenv("DEVICE")
    if explicit_device:
        return explicit_device

    try:
        import torch

        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass

    return "cpu"

def _looks_like_cloud_runtime() -> bool:
    """Detect common hosted runtimes where loading large ML models can kill the process."""
    cloud_markers = [
        "DYNO",
        "FLY_APP_NAME",
        "K_SERVICE",
        "RAILWAY_ENVIRONMENT",
        "RENDER",
        "SPACE_ID",
        "VERCEL",
    ]
    return any(os.getenv(marker) for marker in cloud_markers)

class Config:
    """Main configuration class"""
    
    # =========================================================================
    # API Keys
    # =========================================================================
    OCR_TYPHOON_API_KEY = os.getenv("OCR_TYPHOON_API_KEY")
    LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
    LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
    PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")

    # =========================================================================
    # Vector Database Configuration
    # =========================================================================
    DB_TYPE = os.getenv("VECTOR_BACKEND", "lancedb")
    DB_PATH_BASE = Path(f"data/vector_db_{DB_TYPE}")
    DB_PATH = str(DB_PATH_BASE / ("faiss.index" if DB_TYPE == "faiss" else "social_work_docs"))
    METADATA_STORE = str(DB_PATH_BASE / "metadata.json")

    # =========================================================================
    # Embedding & Reranking Models
    # =========================================================================
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
    RERANK_MODEL = os.getenv("RERANK_MODEL", "BAAI/bge-reranker-v2-m3")
    DEVICE = _default_device()

    # Cross-encoder reranking cost. Measured on this corpus (896 chunks, mean 482
    # chars) the reranker is 97.6% of end-to-end retrieval latency: ~19.9 s of a
    # ~20.3 s request, because bge-reranker-v2-m3 is a 568M-parameter model and
    # h2l/retriever.py forces it onto CPU when DEVICE is mps (MPS deadlocks in
    # loops). Dense search is ~473 ms and BM25 ~8 ms by comparison, and every
    # non-retrieval stage of /analyze together is 4.4 ms.
    #
    # Both defaults below reproduce the previously hardcoded behaviour exactly
    # (max_length 8192 was the model default; batch_size 32 was the literal in
    # Reranker.rerank), so reported figures are unaffected. KEEP THEM AS THEY ARE
    # WHEN REPRODUCING ANY TABLE — measurement on 360 real query-document pairs
    # from the test split shows that BOTH knobs can change the ranking:
    #
    #   max_length=1024  truncates 3 of 360 pairs (0.8%); the longest real pair
    #                    needs 1216 tokens, so 1024 is NOT lossless here.
    #   batch_size=8     changes top-15 order in 1 of 12 queries on its own, with
    #                    max |Δscore| = 1.4e-07. The scores are equal to
    #                    floating-point noise; the flip is a near-tie being broken
    #                    the other way, not a semantic difference. It is still an
    #                    order change, and nDCG moves if the tied documents hold
    #                    different relevance grades.
    #
    # Together they give ~1.7x. That is a legitimate deployment trade-off — a
    # tie-break reordering is not a quality regression — but a run using them is
    # not bit-comparable with Chapter 4, so it must not be used to regenerate a
    # reported table. The reproducible way to cut this latency is to stop pinning
    # the reranker to CPU (i.e. run on CUDA), which needs the affected tables
    # re-run and re-reported.
    RERANK_MAX_LENGTH = int(os.getenv("RERANK_MAX_LENGTH", "8192"))
    RERANK_BATCH_SIZE = int(os.getenv("RERANK_BATCH_SIZE", "32"))

    SAFE_START = _as_bool(os.getenv("H2L_SAFE_START"), default=_looks_like_cloud_runtime())
    ENABLE_DENSE_RUNTIME = _as_bool(os.getenv("ENABLE_DENSE_RUNTIME"), default=not SAFE_START)

    # =========================================================================
    # LLM Configuration
    # =========================================================================
    USE_LOCAL_LLM = _as_bool(os.getenv("USE_LOCAL_LLM", "true"), default=True)
    LOCAL_LLM_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1")
    LOCAL_LLM_MODEL = _normalize_model_tag(
        os.getenv("LOCAL_LLM_MODEL", "h2l/typhoon2-8b-instruct:latest")
    )
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    L2_MODEL_OPTIONS = _as_csv_list(
        os.getenv("L2_MODEL_OPTIONS"),
        (
            [
                LOCAL_LLM_MODEL,
                "h2l/typhoon2-8b-instruct:latest",
                "h2l/typhoon2.1-gemma3-4b:latest",
            ]
            if USE_LOCAL_LLM
            else [OPENROUTER_MODEL]
        ),
    )
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2048"))
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    # Wall-clock ceiling for a single L2 request. Without it a stalled local
    # inference server blocks the calling thread forever.
    # Derived keywords are inferred from a code's name rather than curated.
    # They raise recall slightly and cost far more precision (see
    # H2LDetectorV3.__init__), so they are opt-in.
    L1_ALLOW_EXCLUSIVE_DERIVED = _as_bool(
        os.getenv("L1_ALLOW_EXCLUSIVE_DERIVED", "false"), default=False
    )
    LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "120"))
    LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))

    # =========================================================================
    # API-layer safety filter (deployment only — NOT part of the evaluated system)
    # =========================================================================
    # `POST /analyze` used to run a third polarity filter unconditionally:
    # api/main.py `_apply_polarity_gate`, whose logic is separate from
    # h2l/core.py `calculate_sentence_polarity` and which the evaluation
    # pipeline never executes. It removed 76 candidates across 20 of the 101
    # test cases, so the demo showed fewer findings than the thesis tables
    # reported, with no flag to turn it off and no mention in Chapter 3.
    #
    # Default False so the served system matches the reported system. Operators
    # who want the extra negation filter can opt in; it does improve micro-F1
    # (0.2400 -> 0.2589, cutting 73 false positives at the cost of 3 true
    # positives), but a run with it enabled is not comparable to Chapter 4.
    API_EXTRA_POLARITY_FILTER = _as_bool(
        os.getenv("API_EXTRA_POLARITY_FILTER", "false"), default=False
    )

    # Minimum context window an L2 model must declare before a run may start.
    #
    # This is a *precondition to check*, not a value that can be sent. Ollama's
    # OpenAI-compatible /v1/chat/completions endpoint silently discards
    # `options.num_ctx` from the request body (measured: identical request to
    # /api/chat yields a runner at 8192, to /v1 yields 4096), so the window can
    # only be fixed in the model's own Modelfile — `PARAMETER num_ctx`.
    #
    # It matters because a discovery-mode L2 prompt measures 3.6-3.9k tokens.
    # Against the 4096 default, prompt plus generation overflows the window and
    # llama-server re-processes the entire prompt on every request: 995 such
    # events in one aborted Gemma 4B run, whose generation also collapsed to
    # 4.75 tok/s under the accompanying memory pressure. That run read as
    # 231 s/case; the same prompt against a 8192-token runner takes 6.7 s.
    #
    # Sized for a 3.9k prompt plus the 2048-token generation cap, with headroom,
    # and left a power of two because llama.cpp pads to one regardless.
    LLM_NUM_CTX = int(os.getenv("LLM_NUM_CTX", "8192"))

    # Which taxonomy codes L2 may propose as implicit problems. L2 cannot
    # propose a code it was never shown, so this bounds what the tier can find:
    #   off       - validation only, no implicit detection
    #   covered   - only categories L1 already raised
    #   discovery - also categories L1 never raised
    L2_IMPLICIT_MODE = os.getenv("L2_IMPLICIT_MODE", "discovery")
    # Require each implicit code to quote the case verbatim. Guards the wider
    # discovery allowlist against unevidenced proposals.
    L2_IMPLICIT_REQUIRE_GROUNDED_EVIDENCE = _as_bool(
        os.getenv("L2_IMPLICIT_REQUIRE_GROUNDED_EVIDENCE", "true"), default=True
    )
    # How many codes from L1-untouched categories to show in discovery mode.
    L2_IMPLICIT_UNCOVERED_BUDGET = int(os.getenv("L2_IMPLICIT_UNCOVERED_BUDGET", "120"))

    # Which wording of validation directive 4 the L2 prompt carries.
    #
    #   permissive - shipped wording: "when unsure, answer is_valid=true"
    #   balanced   - decide on evidence; do not default to true when unsure
    #
    # `permissive` is the default and every number in output/runs/RESULTS.md was
    # measured with it. The alternative exists to test one specific question:
    # §3.2 found L2 issues only 0-3 explicit rejections per run against hundreds
    # of candidates, which makes the validation layer's measured gain come from
    # silence plus the confidence demotion (§5.1) rather than from L2 ever
    # disagreeing. If that is caused by this instruction, `balanced` should raise
    # the rejection count; if it is a property of 4B-8B models, it should not.
    #
    # Rules 1-3 are identical in both, so only the unsure tie-break changes.
    L2_VALIDATION_DIRECTIVE = os.getenv("L2_VALIDATION_DIRECTIVE", "permissive")

    # Diagnostic only: reorder the discovery allowlist without changing which
    # codes it contains.
    #
    # Implicit proposals land at median rank 1 of the ~120 codes offered, with
    # 79% in the top ten against 8.3% expected under uniform choice
    # (binomial p = 8e-158). That fits a model reading down the list instead of
    # reading the case — but it also fits the round-robin draw happening to put
    # the most plausible codes first, since it takes the head of every category.
    #
    # Shuffling separates the two. Membership is identical, so only position
    # changes: if position drives selection the chosen codes must move; if
    # content drives it they should not.
    #
    # Unset means no shuffling, which is the shipped behaviour. A run with this
    # set is a diagnostic and its metrics are not comparable to the main results.
    L2_ALLOWLIST_SHUFFLE_SEED = (
        int(os.environ["L2_ALLOWLIST_SHUFFLE_SEED"])
        if os.getenv("L2_ALLOWLIST_SHUFFLE_SEED")
        else None
    )

    # =========================================================================
    # Retrieval Strategy Configuration
    # =========================================================================
    RETRIEVAL_STRATEGY = os.getenv("RETRIEVAL_STRATEGY", "orchestrator")
    USE_RERANK = _as_bool(os.getenv("USE_RERANK"), default=not SAFE_START)
    TOP_K = int(os.getenv("TOP_K", "10"))
    BM25_K = int(os.getenv("BM25_K", "25"))
    FUSION_K = int(os.getenv("FUSION_K", "30"))
    RRF_K = int(os.getenv("RRF_K", "60"))
    # Number of retrieval hops. INERT since 2026-09-09: the only code that read it
    # was the multi-hop path reachable through the `h2l-full` strategy, which was
    # removed because it had never been evaluated (see H2LUnifiedRetriever's
    # docstring and docs/REPRODUCING_RESULTS.md §2.1). It was already advertised
    # as 2 in the runtime config while every reported strategy ran single-hop, so
    # the value never described an executed run.
    #
    # Retained only because scripts/compare_l2_models.py snapshots it into a
    # provenance record, and dropping the attribute would break that writer for
    # older artifacts. Do NOT cite it as an active parameter.
    MAX_HOPS = int(os.getenv("MAX_HOPS", "2"))   # DECLARED BUT UNUSED — see note
    
    # =========================================================================
    # Chunking Configuration
    # =========================================================================
    class ChunkingConfig:
        MIN_CHUNK_LENGTH = int(os.getenv("MIN_CHUNK_LENGTH", "100"))
        MAX_CHUNK_LENGTH = int(os.getenv("MAX_CHUNK_LENGTH", "2000"))
        MIN_THAI_RATIO = float(os.getenv("MIN_THAI_RATIO", "0.6"))
        OVERLAP = int(os.getenv("OVERLAP", "300"))
        STRATEGY = os.getenv("CHUNKING_STRATEGY", "hybrid")
        SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))
        MIN_SENTENCES_PER_CHUNK = int(os.getenv("MIN_SENTENCES_PER_CHUNK", "3"))
        MAX_SENTENCES_PER_CHUNK = int(os.getenv("MAX_SENTENCES_PER_CHUNK", "20"))
        
    # =========================================================================
    # H2L-Detect Configuration
    # =========================================================================
    # Auto-resolve: prefer root-level problem_codes.json, fallback to data/
    _DEFAULT_PROBLEM_DB = "data/problem_codes.json" if os.path.exists("data/problem_codes.json") else "data/problem_codes.json"
    PROBLEM_DB_PATH = os.getenv("PROBLEM_DB_PATH", _DEFAULT_PROBLEM_DB)
    ENABLE_L2_DETECTION = _as_bool(os.getenv("ENABLE_L2_DETECTION", "true"), default=True)
    L2_SIMILARITY_THRESHOLD = float(os.getenv("L2_SIMILARITY_THRESHOLD", "0.7"))
    L2_TOP_K = int(os.getenv("L2_TOP_K", "5"))
    
    # =========================================================================
    # Adaptive (HCA-RAG) Configuration
    # =========================================================================
    ADAPTIVE_K = int(os.getenv("ADAPTIVE_K", "10"))
    ADAPTIVE_T_CRITICAL = float(os.getenv("ADAPTIVE_T_CRITICAL", "1.96"))
    INNER_K = int(os.getenv("INNER_K", "3"))
    OUTER_K = int(os.getenv("OUTER_K", "5"))

    # =========================================================================
    # Dynamic Retrieval Configuration
    # =========================================================================
    class DynamicRetrievalConfig:
        SIMPLE_K = int(os.getenv("SIMPLE_K", "5"))
        SPECIFIC_K = int(os.getenv("SPECIFIC_K", "7"))
        NORMAL_K = int(os.getenv("NORMAL_K", "10"))
        COMPLEX_K = int(os.getenv("COMPLEX_K", "15"))

    class RAGConfig:
        MAX_CONTEXT_DOCS = 5
        MIN_SIMILARITY_SCORE = 0.3
        PROBLEM_DETECTION_THRESHOLD = 0.5

    @property
    def parsing(self):
        class ParsingConfig:
            min_chunk_length = self.ChunkingConfig.MIN_CHUNK_LENGTH
            max_chunk_length = self.ChunkingConfig.MAX_CHUNK_LENGTH
            min_thai_ratio = self.ChunkingConfig.MIN_THAI_RATIO
            overlap = self.ChunkingConfig.OVERLAP
        return ParsingConfig()
        
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))
    DEBUG = _as_bool(os.getenv("DEBUG", "false"), default=False)
    ENABLE_LOG_BODY = _as_bool(os.getenv("ENABLE_LOG_BODY", "true"), default=True)
    GROUND_TRUTH_PATH = os.getenv("GROUND_TRUTH_PATH", "data/expanded_ground_truth.json")
    USE_GROUND_TRUTH_IN_PRODUCTION = _as_bool(os.getenv("USE_GROUND_TRUTH_IN_PRODUCTION", "false"), default=False)
    SEED = int(os.getenv("SEED", "42"))

    # =========================================================================
    # Research Integrity Guardrails
    # =========================================================================
    # Disabled by default so demo/synthetic/oracle paths cannot be mistaken for
    # empirical system outputs in thesis experiments.
    ALLOW_DEMO_DATA = _as_bool(os.getenv("ALLOW_DEMO_DATA", "false"), default=False)
    ALLOW_SYNTHETIC_STATS = _as_bool(os.getenv("ALLOW_SYNTHETIC_STATS", "false"), default=False)
    ALLOW_GROUND_TRUTH_INDEX = _as_bool(os.getenv("ALLOW_GROUND_TRUTH_INDEX", "false"), default=False)

    @classmethod
    def validate_app_config(cls):
        missing = []
        if not cls.LINE_CHANNEL_ACCESS_TOKEN: missing.append("LINE_CHANNEL_ACCESS_TOKEN")
        if not cls.LINE_CHANNEL_SECRET: missing.append("LINE_CHANNEL_SECRET")
        
        if cls.USE_LOCAL_LLM:
            if not cls.LOCAL_LLM_BASE_URL: missing.append("LOCAL_LLM_BASE_URL")
            if not cls.LOCAL_LLM_MODEL: missing.append("LOCAL_LLM_MODEL")
            print(f"🖥️  Config Mode: LOCAL LLM ({cls.LOCAL_LLM_MODEL})")
        else:
            if not cls.OPENROUTER_API_KEY: missing.append("OPENROUTER_API_KEY")
            if not cls.OPENROUTER_MODEL: missing.append("OPENROUTER_MODEL")
            print(f"☁️  Config Mode: OPENROUTER ({cls.OPENROUTER_MODEL})")
        
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
        
        cls._print_config_summary()
        return True

    @classmethod
    def _print_config_summary(cls):
        print("\n" + "="*70 + "\n⚙️  CONFIGURATION SUMMARY\n" + "="*70)
        llm_info = cls.get_llm_info()
        print(f"LLM Mode:           {llm_info['mode'].upper()}")
        print(f"LLM Model:          {llm_info['model']}")
        print(f"LLM Endpoint:       {llm_info['endpoint']}")
        if llm_info['mode'] == 'local':
            print(f"Device:             {llm_info['device']}")
        print(f"\nRetrieval Strategy: {cls.RETRIEVAL_STRATEGY.upper()}")
        print(f"Vector Backend:     {cls.DB_TYPE.upper()}")
        print(f"H2L Detection:      {cls.ENABLE_L2_DETECTION}")
        print("="*70 + "\n")

    @classmethod
    def get_llm_info(cls):
        if cls.USE_LOCAL_LLM:
            return {"mode": "local", "model": cls.LOCAL_LLM_MODEL, "endpoint": cls.LOCAL_LLM_BASE_URL, "device": cls.DEVICE}
        else:
            return {"mode": "cloud", "model": cls.OPENROUTER_MODEL, "endpoint": "https://openrouter.ai/api/v1"}
            
_config_instance = None

def get_config():
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance
