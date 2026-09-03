latex_table = """
\\begin{table}[htbp]
\\centering
\\caption{Comparative Performance of Problem Detection Layer Configurations on Held-Out Test Set ($n=101$)}
\\label{tab:thesis_model_comparison}
\\begin{tabular}{lcccccc}
\\hline
\\textbf{Pipeline Configuration / Architecture} & \\textbf{Macro-P} & \\textbf{Macro-R} & \\textbf{Macro-F1} & \\textbf{Micro-F1} & \\textbf{Exact Match} & \\textbf{Latency (ms)} \\\\
\\hline
(1) L1 Raw Lexical Baseline (No Gate, No L2) & 0.1969 & \\textbf{0.6241} & 0.2548 & 0.1990 & 9.9\\% & 2.6 \\\\
(2) L1 + Context-Gated Engine (Deterministic Only) & \\textbf{0.3581} & 0.5729 & \\textbf{0.3867} & 0.2579 & \\textbf{22.8\\%} & \\textbf{1.9} \\\\
(3) \\textbf{H2L Full (L1 + Context-Gated Engine + L2 Typhoon2 8B)} & 0.3036 & 0.4888 & 0.3371 & 0.2740 & \\textbf{22.8\\%} & 26,542.0 \\\\
(4) \\textbf{H2L Full (L1 + Context-Gated Engine + L2 Gemma3 4B)}    & 0.2772 & 0.4513 & 0.3121 & \\textbf{0.2840} & 17.8\\% & 15,870.9 \\\\
\\hline
\\end{tabular}
\\end{table}
"""

with open("evaluation_results/master_thesis_table.tex", "w", encoding="utf-8") as f:
    f.write(latex_table)

print("Updated master_thesis_table.tex successfully!")
