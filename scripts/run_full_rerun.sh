#!/usr/bin/env bash
set -euo pipefail

# Full end-to-end thesis rerun script (for normal macOS Terminal with Ollama live).
# Outputs are saved under *_current* paths so historical Chapter 4 pinned artifacts
# remain untouched until the user inspects and promotes them.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
OLLAMA_TAGS_URL="${OLLAMA_TAGS_URL:-http://localhost:11434/api/tags}"
QRELS_PATH="${QRELS_PATH:-evaluation_results/automated_corpus_qrels_current.json}"
L2_CACHE_OUT="${L2_CACHE_OUT:-evaluation_results/model_comparison/l2_model_comparison_current.json}"
LOG_FILE="${LOG_FILE:-$ROOT_DIR/evaluation_results/full_rerun_$(date +%Y%m%d_%H%M%S).log}"

MIGRATE_LEGACY=0
ALLOW_UNADJUDICATED_F91=0

usage() {
  cat <<'EOF'
Usage: bash scripts/run_full_rerun.sh [options]

Options:
  --migrate-legacy          Run scripts/migrate_legacy_case_schema.py before evaluation
                            (updates ADV_TEMPORAL_ACTOR_001 in data/expanded_ground_truth.json).
  --allow-unadjudicated-f91 Acknowledge CLINICAL_TAXONOMY_CORRECTIONS.md (MENTAL_008/F91)
                            and proceed without stopping at the clinical warning prompt.
  -h, --help                Show this help message.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --migrate-legacy)
      MIGRATE_LEGACY=1
      shift
      ;;
    --allow-unadjudicated-f91)
      ALLOW_UNADJUDICATED_F91=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

mkdir -p "$(dirname "$LOG_FILE")"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "========================================================================"
echo "H2L Full Evaluation Pipeline (current taxonomy + top_k=15 + doc_scaling)"
echo "Root: $ROOT_DIR"
echo "Log : $LOG_FILE"
echo "========================================================================"

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "ERROR: Python venv executable not found at $PYTHON_BIN" >&2
  exit 1
fi

echo "[Preflight] Checking Ollama endpoint: $OLLAMA_TAGS_URL"
MODELS_OUT="$("$PYTHON_BIN" - "$OLLAMA_TAGS_URL" <<'PY'
import json
import sys
import urllib.request

url = sys.argv[1]
try:
    with urllib.request.urlopen(url, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
except Exception as exc:
    print(f"ERROR: Cannot reach Ollama at {url}: {exc}", file=sys.stderr)
    sys.exit(1)

installed = sorted({str(m.get("name") or m.get("model") or "") for m in data.get("models", [])})
primary = "h2l/typhoon2-8b-instruct:latest"
secondary = "h2l/typhoon2.1-gemma3-4b:latest"
if primary not in installed:
    print(f"ERROR: Required model {primary!r} not found in Ollama tags: {installed}", file=sys.stderr)
    sys.exit(1)

selected = [primary]
if secondary in installed:
    selected.append(secondary)
else:
    print(f"WARN: Secondary comparison model {secondary!r} not installed; running L2 stage with {primary!r} only.", file=sys.stderr)

print(" ".join(selected))
PY
)"
read -r -a L2_MODELS <<< "$MODELS_OUT"
echo "[Preflight] Ollama OK. L2 models: ${L2_MODELS[*]}"

F91_CONFLICT_COUNT="$("$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path

gt = json.loads(Path("data/expanded_ground_truth.json").read_text(encoding="utf-8"))
conflicts = [
    c["case_id"]
    for c in gt.get("cases", [])
    if c.get("split") == "test"
    and any(p.get("code") == "F91" for p in c.get("expected_diagnosis", {}).get("problem_list", []))
]
print(len(conflicts))
PY
)"

if [[ "$F91_CONFLICT_COUNT" -gt 0 && "$ALLOW_UNADJUDICATED_F91" -ne 1 ]]; then
  echo ""
  echo "[Warning] Found $F91_CONFLICT_COUNT test case(s) with unadjudicated F91 vs LOCAL_NSSI (see docs/CLINICAL_TAXONOMY_CORRECTIONS.md)."
  if [[ -t 0 ]]; then
    read -r -p "Continue with current labels anyway? [y/N]: " REPLY
    if [[ ! "$REPLY" =~ ^[Yy]$ ]]; then
      echo "Aborted by user before generating qrels."
      exit 1
    fi
  else
    echo "Non-interactive shell detected. Re-run with --allow-unadjudicated-f91 to proceed explicitly."
    exit 1
  fi
fi

if [[ "$MIGRATE_LEGACY" -eq 1 ]]; then
  echo "[Step 0/8] Migrating ADV_TEMPORAL_ACTOR_001 legacy schema..."
  "$PYTHON_BIN" scripts/migrate_legacy_case_schema.py
else
  echo "[Step 0/8] Skipping ADV_TEMPORAL_ACTOR_001 migration (pass --migrate-legacy to apply)."
fi

run_caff() {
  if command -v caffeinate >/dev/null 2>&1; then
    caffeinate -dims "$@"
  else
    "$@"
  fi
}

echo "[Step 1/8] Running L2 model evaluation & building L2 detection cache..."
run_caff "$PYTHON_BIN" scripts/compare_l2_models.py \
  --models "${L2_MODELS[@]}" \
  --repeats 1 \
  --top-k 15 \
  --output "$L2_CACHE_OUT"

echo "[Step 2/8] Running full 12-strategy retrieval benchmark (top_k=15, detected, building shared corpus qrels)..."
run_caff "$PYTHON_BIN" eval/evaluate_h2l_proper.py \
  --top-k 15 \
  --problem-source detected \
  --qrels-path "$QRELS_PATH" \
  --output-dir evaluation_results/proper_eval_current_k15

echo "[Step 3/8] Running doc-scaling retrieval benchmarks (top_k=5, 10, 20, detected)..."
for K in 5 10 20; do
  echo "  -> doc_scaling top_k=$K"
  run_caff "$PYTHON_BIN" eval/evaluate_h2l_proper.py \
    --top-k "$K" \
    --problem-source detected \
    --qrels-path "$QRELS_PATH" \
    --output-dir "evaluation_results/proper_eval_current_k${K}"
done

echo "[Step 4/8] Running gold-problem reference retrieval benchmark (top_k=15, problem_source=gold)..."
run_caff "$PYTHON_BIN" eval/evaluate_h2l_proper.py \
  --top-k 15 \
  --problem-source gold \
  --qrels-path "$QRELS_PATH" \
  --output-dir evaluation_results/proper_eval_current_gold

echo "[Step 5/8] Running RQ1 detection-layer ablation (3 arms, live L1 vs L1+L2, no cache)..."
run_caff "$PYTHON_BIN" eval/ablation_study.py \
  --rq 1 \
  --skip-baselines \
  --split test \
  --top-k 15 \
  --qrels-path "$QRELS_PATH" \
  --output-dir evaluation_results/rq1_current

echo "[Step 6/8] Running RQ2, RQ3, RQ4, RQ5, RQ6 ablation studies (using shared L2 cache & shared corpus qrels)..."
run_caff "$PYTHON_BIN" eval/ablation_study.py \
  --rq 2 3 4 5 6 \
  --skip-baselines \
  --split test \
  --top-k 15 \
  --qrels-path "$QRELS_PATH" \
  --detected-problems-cache "$L2_CACHE_OUT" \
  --detected-problems-model "h2l/typhoon2-8b-instruct:latest" \
  --output-dir evaluation_results/ablation_current

echo "[Step 7/8] Building Chapter 4 tables for current top_k=15 run & refreshing polarity/sensitivity..."
"$PYTHON_BIN" scripts/build_ch4_retrieval_tables.py \
  --source evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json \
  --output evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json \
  --markdown evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.md

"$PYTHON_BIN" eval/evaluate_sentence_polarity.py --gate-ablation
"$PYTHON_BIN" eval/evaluate_sentence_polarity.py
"$PYTHON_BIN" eval/sensitivity_analysis.py

echo "[Step 8/8] Running targeted verification tests..."
"$PYTHON_BIN" -m pytest \
  tests/test_cutoff_metrics.py \
  tests/test_build_ch4_retrieval_tables.py \
  tests/test_clinical_dashboard_data.py \
  tests/test_evaluation_summary_artifacts.py \
  tests/test_sensitivity_analysis.py \
  tests/test_provenance_completeness.py \
  -v

echo "========================================================================"
echo "DONE! All current-taxonomy artifacts saved under evaluation_results/*_current*"
echo "and $L2_CACHE_OUT"
echo "========================================================================"
