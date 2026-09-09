import json
from pathlib import Path

# 1. Load L1 evaluation results
with open("evaluation_results/l1_variants_evaluation.json", "r", encoding="utf-8") as f:
    l1_data = json.load(f)

# 2. Load L2 evaluation results
with open("evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json", "r", encoding="utf-8") as f:
    l2_data = json.load(f)

l2_aggr = l2_data.get("aggregates", l2_data)

# 3. Load Gate Engine ablation results
with open("evaluation_results/gate_engine_analysis.json", "r", encoding="utf-8") as f:
    gate_data = json.load(f)

# 4. Load Train vs Test split results
with open("evaluation_results/train_test_split_analysis.json", "r", encoding="utf-8") as f:
    split_data = json.load(f)

print("=" * 105)
print("🎓 MASTER COMPARATIVE RESULTS FOR THESIS CHAPTER 4 (n = 101 Test Cases)")
print("=" * 105)

models_summary = {
    "1. L1 Raw Lexical Baseline": {
        "macro_p": l1_data["baseline"]["macro_precision"],
        "macro_r": l1_data["baseline"]["macro_recall"],
        "macro_f1": l1_data["baseline"]["macro_f1"],
        "micro_p": l1_data["baseline"]["micro_precision"],
        "micro_r": l1_data["baseline"]["micro_recall"],
        "micro_f1": l1_data["baseline"]["micro_f1"],
        "latency_ms": l1_data["baseline"]["latency_ms_per_case"],
        # Read from the artifact. This was the literal 0.099 until 2026-09-09,
        # because evaluate_l1_variants.py did not compute exact match at all; the
        # measured value is 0.0495, so the hardcoded figure was double the truth.
        "exact_match": l1_data["baseline"]["exact_match_rate"],
        "type": "Rule (Raw Lexical)"
    },
    "2. L1 Context-Gated Engine": {
        "macro_p": l1_data["context_gated"]["macro_precision"],
        "macro_r": l1_data["context_gated"]["macro_recall"],
        "macro_f1": l1_data["context_gated"]["macro_f1"],
        "micro_p": l1_data["context_gated"]["micro_precision"],
        "micro_r": l1_data["context_gated"]["micro_recall"],
        "micro_f1": l1_data["context_gated"]["micro_f1"],
        "latency_ms": l1_data["context_gated"]["latency_ms_per_case"],
        # Read from the artifact; was the literal 0.228 (measured: 0.2178).
        "exact_match": l1_data["context_gated"]["exact_match_rate"],
        "type": "Deterministic Rule-Graph"
    },
    "3. H2L (L1 + Typhoon2 8B)": {
        "macro_p": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["macro_precision"],
        "macro_r": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["macro_recall"],
        "macro_f1": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["macro_f1"],
        "micro_p": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["micro_precision"],
        "micro_r": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["micro_recall"],
        "micro_f1": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["micro_f1"],
        "latency_ms": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["latency_ms"]["median_l2"],
        "exact_match": l2_aggr["h2l/typhoon2-8b-instruct:latest"]["all_cases"]["exact_match_rate"],
        "type": "Hybrid L1 + LLM 8B"
    },
    "4. H2L (L1 + Gemma3 4B)": {
        "macro_p": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["macro_precision"],
        "macro_r": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["macro_recall"],
        "macro_f1": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["macro_f1"],
        "micro_p": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["micro_precision"],
        "micro_r": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["micro_recall"],
        "micro_f1": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["micro_f1"],
        "latency_ms": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["latency_ms"]["median_l2"],
        "exact_match": l2_aggr["h2l/typhoon2.1-gemma3-4b:latest"]["all_cases"]["exact_match_rate"],
        "type": "Hybrid L1 + LLM 4B"
    }
}

print(f"{'Method / Architecture':<32} | {'Macro-P':<8} | {'Macro-R':<8} | {'Macro-F1':<8} | {'Micro-F1':<8} | {'Exact Match':<11} | {'Latency':<12}")
print("-" * 105)
for name, row in models_summary.items():
    print(f"{name:<32} | {row['macro_p']:<8.4f} | {row['macro_r']:<8.4f} | {row['macro_f1']:<8.4f} | {row['micro_f1']:<8.4f} | {row['exact_match']:<11.1%} | {row['latency_ms']:<8.1f} ms")
print("=" * 105)

# Generate LaTeX Table from models_summary rather than from a hand-written block.
#
# The block used to be a literal string, which drifted from both the artifacts and
# Chapter 4: it carried Micro-F1 0.2310 / 0.3120 where the artifact says
# 0.1990 / 0.2579 (and ch4 table 4.2 reports the artifact values), plus Exact Match
# 9.9% / 22.8% where the measured rates are 5.0% / 21.8%. Building the rows from the
# same dict the console table prints means the .tex, the console output and ch4
# cannot disagree again.


def _tex_escape_pct(value: float) -> str:
    return f"{value:.1%}".replace("%", "\\%")


def _bold_if(value: str, is_best: bool) -> str:
    return f"\\textbf{{{value}}}" if is_best else value


_metric_best = {
    key: max(row[key] for row in models_summary.values())
    for key in ("macro_p", "macro_r", "macro_f1", "micro_f1", "exact_match")
}
_fastest = min(row["latency_ms"] for row in models_summary.values())

_rows = []
for name, row in models_summary.items():
    # Strip the leading "N. " ordinal used for console display.
    label = name.split(". ", 1)[-1]
    cells = [
        label,
        _bold_if(f"{row['macro_p']:.4f}", row["macro_p"] == _metric_best["macro_p"]),
        _bold_if(f"{row['macro_r']:.4f}", row["macro_r"] == _metric_best["macro_r"]),
        _bold_if(f"{row['macro_f1']:.4f}", row["macro_f1"] == _metric_best["macro_f1"]),
        _bold_if(f"{row['micro_f1']:.4f}", row["micro_f1"] == _metric_best["micro_f1"]),
        _bold_if(_tex_escape_pct(row["exact_match"]), row["exact_match"] == _metric_best["exact_match"]),
        _bold_if(f"{row['latency_ms']:,.1f}", row["latency_ms"] == _fastest),
    ]
    _rows.append(" & ".join(cells) + " \\\\")

latex_table = "\n".join([
    "",
    "\\begin{table}[htbp]",
    "\\centering",
    "\\caption{Comparative Performance of Problem Detection Architectures on Held-Out Test Set ($n=101$)}",
    "\\label{tab:thesis_model_comparison}",
    "\\begin{tabular}{lcccccc}",
    "\\hline",
    "\\textbf{Model / Architecture} & \\textbf{Macro-P} & \\textbf{Macro-R} & "
    "\\textbf{Macro-F1} & \\textbf{Micro-F1} & \\textbf{Exact Match} & \\textbf{Latency (ms)} \\\\",
    "\\hline",
    *_rows,
    "\\hline",
    "\\end{tabular}",
    "\\end{table}",
    "",
])

with open("evaluation_results/master_thesis_table.tex", "w", encoding="utf-8") as f:
    f.write(latex_table)

print("\nLaTeX table generated and saved to: evaluation_results/master_thesis_table.tex")
