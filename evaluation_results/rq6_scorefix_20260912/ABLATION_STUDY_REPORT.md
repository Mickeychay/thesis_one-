# H2L V6 Ablation Study — Full Report

**Generated**: 2026-09-12 13:46:20
**Evaluation**: Real retrieval via EvaluationRunner with ground truth cases

---

## Overview

This study systematically evaluates H2L V6 components using **real retrieval** 
(not simulated/mock data). Each experiment toggles one component while holding 
others constant, measuring impact on rank-aware metrics.

## RQ6: V6 Component Ablation

| Configuration | P@5 | R@5 | F1@5 | DCG@5 | IDCG@5 | nDCG@5 | P@10 | R@10 | F1@10 | DCG@10 | IDCG@10 | nDCG@10 | MAP | MRR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Full V6 | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| Product Feature Mode | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| w/o Adaptive Alpha | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| w/o Bayesian Prior | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| w/o IDF Specificity | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| w/o KL Penalty | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| w/o Margin Activation | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |
| w/o Negation Gate | 0.3168 ± 0.3037 | 0.3818 ± 0.3423 | 0.3129 ± 0.2665 | 2.0215 ± 2.2700 | 3.7932 ± 2.9706 | 0.3734 ± 0.3503 | 0.2653 ± 0.2418 | 0.6286 ± 0.3940 | 0.3396 ± 0.2590 | 2.6328 ± 2.6982 | 4.0826 ± 3.4171 | 0.4654 ± 0.3412 | 0.4354 ± 0.3394 | 0.4951 ± 0.4181 |

**Score/Ranking Diagnostics:**

| Configuration | rank_changed@5 | rank_changed@10 | mean_abs_score_delta | mean_detected_problems |
|---|---:|---:|---:|---:|
| w/o Bayesian Prior | 1.0% | 5.0% | 0.3472 | 5.12 |
| w/o KL Penalty | 1.0% | 5.0% | 0.2973 | 5.12 |
| Full V6 | 1.0% | 5.0% | 0.2963 | 5.12 |
| w/o Margin Activation | 2.0% | 6.9% | 0.2929 | 5.12 |
| w/o Negation Gate | 1.0% | 5.0% | 0.2619 | 5.12 |
| w/o IDF Specificity | 1.0% | 5.0% | 0.2609 | 5.12 |
| w/o Adaptive Alpha | 3.0% | 7.9% | 0.1751 | 5.12 |
| Product Feature Mode | 1.0% | 5.9% | 0.0099 | 5.12 |

Interpretation: rank-aware relevance metrics are unchanged across one-component-disabled variants in this run, although score and ordering diagnostics may still change.
Treat score-only changes as component sensitivity evidence, not causal component-level effectiveness evidence.

**Statistical Tests:**

- **nDCG@5 — nDCG@5: Full V6 vs w/o Adaptive Alpha**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — nDCG@5: Full V6 vs w/o Bayesian Prior**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — nDCG@5: Full V6 vs w/o IDF Specificity**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — nDCG@5: Full V6 vs w/o Margin Activation**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — nDCG@5: Full V6 vs w/o KL Penalty**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — nDCG@5: Full V6 vs w/o Negation Gate**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — nDCG@5: Full V6 vs Product Feature Mode**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o Adaptive Alpha**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o Bayesian Prior**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o IDF Specificity**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o Margin Activation**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o KL Penalty**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o Negation Gate**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs Product Feature Mode**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)

![RQ6](rq6_v6_component_ablation.png)

---

## Generated Files

- `rq6_results.csv`
- `rq6_significance.csv`
- `rq6_slice_summary.csv`
- `rq6_v6_component_ablation.png`
- `run.log`
- `run_metadata.json`

---

*Generated by H2L V6 Ablation Study (real evaluation pipeline)*