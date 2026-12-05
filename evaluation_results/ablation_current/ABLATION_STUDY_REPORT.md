# H2L V6 Ablation Study — Full Report

**Generated**: 2026-12-04 08:39:09
**Evaluation**: Real retrieval via EvaluationRunner with ground truth cases

---

## Overview

This study systematically evaluates H2L V6 components using **real retrieval** 
(not simulated/mock data). Each experiment toggles one component while holding 
others constant, measuring impact on rank-aware metrics.

## RQ2: α Parameter Sensitivity

| Configuration | P@5 | R@5 | F1@5 | nDCG@5 | P@10 | R@10 | F1@10 | nDCG@10 | MAP | MRR |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2168 ± 0.2250 | 0.2588 ± 0.2781 | 0.1884 ± 0.1642 | 0.2912 ± 0.2809 | 0.1717 ± 0.2102 | 0.4495 ± 0.4150 |
| 0.01 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2168 ± 0.2250 | 0.2588 ± 0.2781 | 0.1884 ± 0.1642 | 0.2912 ± 0.2809 | 0.1717 ± 0.2102 | 0.4495 ± 0.4150 |
| 0.25 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2168 ± 0.2250 | 0.2588 ± 0.2781 | 0.1884 ± 0.1642 | 0.2912 ± 0.2809 | 0.1717 ± 0.2102 | 0.4495 ± 0.4150 |
| 0.5 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |
| 0.75 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |
| 1.0 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |
| 1.5 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |
| 2.0 | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2168 ± 0.2250 | 0.2588 ± 0.2781 | 0.1884 ± 0.1642 | 0.2912 ± 0.2808 | 0.1716 ± 0.2101 | 0.4495 ± 0.4150 |

**Statistical Tests:**

- **nDCG@5 — 0.0 vs 0.01**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.0 vs 0.25**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.0 vs 0.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.0 vs 0.75**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.0 vs 1.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.0 vs 1.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.0 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.01 vs 0.25**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.01 vs 0.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.01 vs 0.75**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.01 vs 1.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.01 vs 1.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.01 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.25 vs 0.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.25 vs 0.75**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.25 vs 1.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.25 vs 1.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.25 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.5 vs 0.75**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.5 vs 1.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.5 vs 1.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.5 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.75 vs 1.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.75 vs 1.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 0.75 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 1.0 vs 1.5**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 1.0 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@5 — 1.5 vs 2.0**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)

![RQ2](rq2_alpha_sensitivity.png)

---

## RQ3: Matching Methods

| Configuration | P@5 | R@5 | F1@5 | nDCG@5 | P@10 | R@10 | F1@10 | nDCG@10 | MAP | MRR |
|---|---|---|---|---|---|---|---|---|---|---|
| Keyword (Graded) | 0.2475 ± 0.2671 | 0.1691 ± 0.2352 | 0.1619 ± 0.1711 | 0.2670 ± 0.2972 | 0.2188 ± 0.2283 | 0.2598 ± 0.2784 | 0.1897 ± 0.1655 | 0.2932 ± 0.2829 | 0.1739 ± 0.2134 | 0.4518 ± 0.4138 |
| Keyword (Hard) | 0.2495 ± 0.2674 | 0.1694 ± 0.2351 | 0.1623 ± 0.1709 | 0.2675 ± 0.2970 | 0.2208 ± 0.2299 | 0.2604 ± 0.2781 | 0.1905 ± 0.1654 | 0.2962 ± 0.2837 | 0.1762 ± 0.2163 | 0.4521 ± 0.4136 |
| Semantic (Soft) | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |

**Statistical Tests:**

- **nDCG@5 — nDCG@5: Semantic (Soft) vs Keyword (Graded)**: Wilcoxon, raw p=0.0661, Holm p=0.1982 (❌ not significant), Cohen's d=-0.127 (negligible), 95% CI: (-0.008555274779036774, 0.0018084579513799283)
- **nDCG@5 — nDCG@5: Semantic (Soft) vs Keyword (Hard)**: Wilcoxon, raw p=0.0962, Holm p=0.1982 (❌ not significant), Cohen's d=-0.140 (negligible), 95% CI: (-0.009361581880770863, 0.001550735263663599)
- **nDCG@5 — nDCG@5: Keyword (Graded) vs Keyword (Hard)**: Wilcoxon, raw p=0.2026, Holm p=0.2026 (❌ not significant), Cohen's d=-0.048 (negligible), 95% CI: (-0.002698207260008825, 0.0016341774705584075)
- **nDCG@10 — nDCG@10: Semantic (Soft) vs Keyword (Graded)**: Wilcoxon, raw p=0.0230, Holm p=0.0230 (✅ significant), Cohen's d=-0.179 (negligible), 95% CI: (-0.0032212875904576365, 0.00013450227193546513)
- **nDCG@10 — nDCG@10: Semantic (Soft) vs Keyword (Hard)**: Wilcoxon, raw p=0.0008, Holm p=0.0025 (✅ significant), Cohen's d=-0.312 (small), 95% CI: (-0.007460753930446758, -0.0017265354066031981)
- **nDCG@10 — nDCG@10: Keyword (Graded) vs Keyword (Hard)**: Wilcoxon, raw p=0.0021, Holm p=0.0042 (✅ significant), Cohen's d=-0.275 (small), 95% CI: (-0.0052131816100311834, -0.0008873224084966023)

![RQ3](rq3_matching_method.png)

---

## RQ4: Prior Calculation

| Configuration | P@5 | R@5 | F1@5 | nDCG@5 | P@10 | R@10 | F1@10 | nDCG@10 | MAP | MRR |
|---|---|---|---|---|---|---|---|---|---|---|
| Severity Prior (oracle-stratified eval only) | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |
| Uniform Prior (oracle-stratified eval only) | 0.2436 ± 0.2692 | 0.1665 ± 0.2359 | 0.1587 ± 0.1716 | 0.2636 ± 0.2995 | 0.2178 ± 0.2260 | 0.2596 ± 0.2784 | 0.1893 ± 0.1654 | 0.2917 ± 0.2812 | 0.1717 ± 0.2103 | 0.4495 ± 0.4150 |

**Statistical Tests:**

- **nDCG@5 — Severity Prior (oracle-stratified eval only) vs Uniform Prior (oracle-stratified eval only)**: No difference, p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)

![RQ4](rq4_prior_calculation.png)

---

## RQ5: H2L Filter Toggle

| Configuration | P@5 | R@5 | F1@5 | nDCG@5 | P@10 | R@10 | F1@10 | nDCG@10 | MAP | MRR |
|---|---|---|---|---|---|---|---|---|---|---|
| basic | 0.2168 ± 0.2514 | 0.1405 ± 0.2194 | 0.1366 ± 0.1618 | 0.2239 ± 0.2802 | 0.1932 ± 0.2139 | 0.2259 ± 0.2715 | 0.1638 ± 0.1544 | 0.2447 ± 0.2624 | 0.1420 ± 0.1967 | 0.4055 ± 0.4020 |
| bm25_only | 0.1921 ± 0.2393 | 0.1256 ± 0.2160 | 0.1207 ± 0.1556 | 0.1849 ± 0.2501 | 0.1658 ± 0.1984 | 0.1850 ± 0.2433 | 0.1406 ± 0.1499 | 0.2059 ± 0.2389 | 0.1059 ± 0.1607 | 0.3287 ± 0.3766 |
| hyde | 0.0119 ± 0.0620 | 0.0153 ± 0.1074 | 0.0099 ± 0.0584 | 0.0121 ± 0.0682 | 0.0149 ± 0.0597 | 0.0269 ± 0.1438 | 0.0132 ± 0.0545 | 0.0167 ± 0.0763 | 0.0080 ± 0.0431 | 0.0231 ± 0.0889 |
| naive_rag | 0.1376 ± 0.2070 | 0.0775 ± 0.1742 | 0.0752 ± 0.1147 | 0.1181 ± 0.1950 | 0.1267 ± 0.1651 | 0.1346 ± 0.2144 | 0.1001 ± 0.1099 | 0.1367 ± 0.1870 | 0.0693 ± 0.1361 | 0.2738 ± 0.3512 |

![RQ5](rq5_filter_toggle.png)

---

## RQ6: V6 Component Ablation

| Configuration | P@5 | R@5 | F1@5 | DCG@5 | IDCG@5 | nDCG@5 | P@10 | R@10 | F1@10 | DCG@10 | IDCG@10 | nDCG@10 | MAP | MRR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Full V6 | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |
| Product Feature Mode | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |
| w/o Adaptive Alpha | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |
| w/o Bayesian Prior | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |
| w/o IDF Specificity | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |
| w/o KL Penalty | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |
| w/o Margin Activation | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3211 ± 3.0099 | 0.3268 ± 0.3396 | 0.2168 ± 0.2254 | 0.5937 ± 0.4133 | 0.2843 ± 0.2476 | 2.1903 ± 2.5698 | 3.5526 ± 3.4243 | 0.4205 ± 0.3378 | 0.3766 ± 0.3299 | 0.4495 ± 0.4150 |
| w/o Negation Gate | 0.2436 ± 0.2692 | 0.3491 ± 0.3595 | 0.2506 ± 0.2398 | 1.6063 ± 2.0983 | 3.3037 ± 3.0029 | 0.3268 ± 0.3396 | 0.2178 ± 0.2260 | 0.5986 ± 0.4151 | 0.2858 ± 0.2484 | 2.1931 ± 2.5706 | 3.5352 ± 3.4193 | 0.4219 ± 0.3372 | 0.3765 ± 0.3300 | 0.4495 ± 0.4150 |

**Score/Ranking Diagnostics:**

| Configuration | rank_changed@5 | rank_changed@10 | mean_abs_score_delta | mean_detected_problems |
|---|---:|---:|---:|---:|
| w/o Bayesian Prior | 1.0% | 5.0% | 0.2308 | 2.70 |
| w/o KL Penalty | 1.0% | 4.0% | 0.2040 | 2.70 |
| Full V6 | 1.0% | 4.0% | 0.2032 | 2.70 |
| w/o Margin Activation | 3.0% | 6.9% | 0.1992 | 2.70 |
| w/o Negation Gate | 1.0% | 5.0% | 0.1643 | 2.70 |
| w/o IDF Specificity | 1.0% | 5.0% | 0.1630 | 2.70 |
| w/o Adaptive Alpha | 1.0% | 5.0% | 0.1328 | 2.70 |
| Product Feature Mode | 1.0% | 4.0% | 0.0120 | 2.70 |

Interpretation: at least one one-component-disabled variant changes a rank-aware relevance metric in this run. Statistical tests below determine whether those paired changes survive multiplicity correction.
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
- **nDCG@10 — nDCG@10: Full V6 vs w/o Margin Activation**: Wilcoxon, raw p=0.1797, Holm p=1.0000 (❌ not significant), Cohen's d=0.126 (negligible), 95% CI: (-0.0007484162722280285, 0.003509090099411881)
- **nDCG@10 — nDCG@10: Full V6 vs w/o KL Penalty**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs w/o Negation Gate**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)
- **nDCG@10 — nDCG@10: Full V6 vs Product Feature Mode**: No difference, raw p=1.0000, Holm p=1.0000 (❌ not significant), Cohen's d=0.000 (negligible), 95% CI: (0.0, 0.0)

![RQ6](rq6_v6_component_ablation.png)

---

## Generated Files

- `rq2_alpha_sensitivity.png`
- `rq2_results.csv`
- `rq3_arm_summary.csv`
- `rq3_matching_method.png`
- `rq3_ranking_changes.csv`
- `rq3_results.csv`
- `rq3_significance.csv`
- `rq4_prior_calculation.png`
- `rq4_results.csv`
- `rq5_filter_toggle.png`
- `rq5_results.csv`
- `rq6_results.csv`
- `rq6_significance.csv`
- `rq6_slice_summary.csv`
- `rq6_v6_component_ablation.png`
- `run_metadata.json`

---

*Generated by H2L V6 Ablation Study (real evaluation pipeline)*