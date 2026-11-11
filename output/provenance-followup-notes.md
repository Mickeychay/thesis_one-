# Evaluation provenance follow-up

API edits select the coherent methodology-approved pair:

- `evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_summary.json`
- `evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json`

This contains 12 recorded strategy arms × 101 test cases. It recomputes metrics from recorded rankings against shared automated corpus qrels. It is not a fresh retrieval run and is not human-judged. The qrels hash matches its original file; taxonomy hash is stale; ground-truth hash matches. The `_repro` pair has the same scores but omits source input/code hashes, so the documented pair has stronger provenance. Root aliases and all historical files remain intact.

Frontend contract (visualize_page owns ALL frontend): `data.relevance_provenance` exposes:

- `artifact_kind`: `rescored_recorded_rankings` or `evaluation_run`
- `judgment_method`, `judgment_label`, `independent_human_review` (unknown = null)
- `qrels_path`, `qrels_sha256`, `qrels_actual_sha256`, `qrels_hash_match`
- `evaluation_unit`, `relevant_threshold`, `judgment_scale`, `num_queries`, `num_corpus_chunks`
- `judged_pairs`, `pool_size`, `coverage_note` (only if recorded; this artifact does not use the human pooled sample)
- `denominator_sources`, `source_artifacts`, `source_hash_matches`, `source_artifacts_hash_match`, `strategy_source_mapping`, `note`
- `ground_truth_code_conflicts`: case ID, code, recorded/current labels and adjudication status; no case narratives
- `code_hash_matches`, `recorded_code_hashes_match`: compare recorded evaluator/baseline/core/detector/retriever hashes with current code; freshness and warnings mark code mismatches

Current recorded values: `judgment_method=automated_keyword_matching`, `judgment_label=automated_corpus_qrels_not_human_judgment`, `evaluation_unit=chunk`, `relevant_threshold=1`, `num_queries=101`, `num_corpus_chunks=896`, `denominator_sources=[corpus_qrels]`. The sampled `corpus_qrels_human.json` is a different source covering 100/5497 pooled pairs and is not used by these metrics. Do not call this derived corpus result human-judged or clinical validation.

Precision formula remains `relevant top-k / min(k, returned_count)`: the derived metrics script uses the same `compute_all_metrics()` as the legacy evaluator. `data.metric_contract.precision_denominator` now reports this explicitly. MAP, Recall, F1 and IDCG use shared corpus qrels rather than `retrieved_only`.

`data.warnings` now exposes automated judge/circularity, historical rescoring, stale taxonomy/ground truth/source hashes, and the legacy F91/NSSI conflict affecting 2 test cases. Freshness retains historical status.

Root decision: do not rerun current quality against unadjudicated legacy gold. An L1 current runtime audit is appropriate and distinct from this historical quality benchmark. Standard runner detection snapshot minimum is `metadata.ground_truth_sha256`, `metadata.taxonomy_sha256`, `metadata.case_id_count` and `detections[case_id]` lists. Save detection mode (L1 only) in the audit metadata; standard runner final metadata preserves only snapshot path/hash, not detection mode. Do not overwrite historical benchmark or claim clinical quality from the runtime audit.

Independent read-only verification recalculated AP, RR, Precision, Recall, F1 and nDCG@3/5/10 from the saved chunk IDs and shared qrels for all 1,212 case/system observations, plus aggregate means/counts: 17,136 measurements checked, **0 mismatches**. Source ranking artifact hashes and qrels hash match. Current detector/retriever code hashes differ, and this is explicitly surfaced as historical.

API complete in `api/main.py`; no more API edits planned. Exact companions only: unknown/missing/mismatched case bundles cannot fall back to root latest files. Candidate completeness requires matching case cohorts, repeat count, MAP sample count, complete status and all expected systems. Paired diagnostics join by case/repeat identity. A partial newer audit cannot replace the complete matrix. Content fingerprint catches changed scores even if metadata is reused. Missing statistical significance remains null.

The endpoint method call took 2.253 seconds on a direct local read before the final extra validation checks; root will verify the served API after restart. Final targeted verification: `python -m pytest tests/test_visualization_api.py tests/test_evaluation_summary_artifacts.py -q` passed **18 tests in 8.28 seconds**. `python -m py_compile api/main.py` passed. No dependencies added and no historical artifacts overwritten.

Final requested review fix: `_latest_statistical_summary()` now checks p-value against `None` explicitly. Recorded `p=0` is significant; absent p-value/significance remains null; a recorded `p=0.5` is not significant. The regression test failed before the fix (`p=0` wrongly false) and passed in the final suite. API edits are finalized; backend restart and frontend verification can proceed.

## Performance follow-up (finalized; restart needed)

The reported browser retry timeout was reproduced as avoidable repeated artifact work. Before optimization the three served concurrent routes measured `/evaluation/artifacts` **18.966s**, `/evaluation-summary` **17.064s**, `/thesis/status` **17.409s** (all HTTP 200). Root separately observed standalone served artifacts **13.289s** and browser retries over 30s. Standalone cProfile measured artifacts **3.543s**, 137 JSON decodes, 40 paired-case reads, and 148 SHA calls.

After optimization standalone identical cProfile measured artifacts **0.475s** first call and **0.302s** second call. JSON decodes fell **137 → 13** and physical versioned byte reads totaled 25; full paired data/provenance output and race checks remain intact. A cold direct concurrent ThreadPoolExecutor run returned artifacts **1.198s**, summary **1.115s**, thesis **1.126s**, completing all three in **1.200s**. Served after-restart timings remain for root to measure.

Mechanism: `_evaluation_artifact_read_scope()` is a nested ContextVar scope around `_evaluation_summary()` and `/evaluation/artifacts`. It reuses decoded JSON only within the current request, releases it on completion, and never shares mutable case records across requests. Each access stats the file; the version includes device, inode, byte size, nanosecond mtime and ctime. Changes—including same-size overwrites with restored mtime, atomic replacement, deletion or recreation—invalidate the snapshot immediately. Stable reads verify descriptor and path identity before accepting bytes; raced files are rejected and retried on the next access. Failed reads/parses never cache successful old scores.

Cross-request cache is limited to **128 SHA digests**, keyed by absolute path and this complete stat signature; it contains no narratives/decoded case JSON and has no time-based stale window. `_compact_proper_run()` now obtains paired source paths without deriving unused raw metric vectors. `_proper_doc_scaling_runs()` uses the same validated summary candidate reader as other selectors.

No server restart was performed by provenance_data. `api/main.py` edits are finalized. After root restarted the server, a served concurrent run returned **HTTP 200** for all three routes: artifacts **1.080s**, summary **0.897s**, thesis **0.937s**, all finished in **1.080s** (previously 18.966/17.064/17.409s). The combined targeted suite `python -m pytest tests/test_evaluation_artifact_cache.py tests/test_visualization_api.py tests/test_evaluation_summary_artifacts.py -q` passed **35 tests in 1.99s**, and py_compile passed. Performance correctness tests are in `tests/test_evaluation_artifact_cache.py` (17 passing; physical read counts, no timing thresholds); prior evaluation/visualization tests also passed after the optimization. See `output/provenance-cache-test-notes.md` for cache tests.

## Final snapshot-integrity follow-up (API edits finalized; restart again)

Resolved the remaining same-metadata companion race. Request scopes now record the first-observed stat signature of every decoded JSON **and every hashed source/code/qrels file**. The decorator validates every recorded version just before returning `_evaluation_summary()` or `/evaluation/artifacts`; changes or deletion cause HTTP **409** with reload guidance. JSON can still refresh on every access (the 17 low-level cache tests retain their behavior), but a response cannot silently mix versions. This also detects a changed companion between the raw-diagnostic read and subsequent paired-case read, or a replacement after per-case data was gathered.

`proper_eval.cases_sha256` records the exact paired companion hash. `/evaluation/artifacts` compares it against the companion it reads and rejects same-metadata replacements/deletions. A selected summary deleted before the endpoint read now fails its content fingerprint rather than bypassing the check merely because the file is absent. Final record guards include all inputs used for freshness/provenance and are not restricted to metadata.

The new `tests/test_evaluation_artifact_snapshot.py` has 7 deterministic race regressions. Disabling only the new end-of-request guard in a temporary Python process reproduces the prior defect: the 3 late summary/cases/qrels replacement tests fail because no 409 is raised. No source files were reverted for that red run. With the real guard active all 7 pass, together with prior tests: **42 passing** in the combined targeted suite. `python -m py_compile api/main.py` passed. Direct artifacts still return **1,212 rows**, measuring **0.328s** then **0.294s**. Root must restart again to serve these final API edits; provenance_data did not restart the server.
