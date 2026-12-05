**ตารางที่ 4.6: Retrieval Performance — H2L vs Baseline (n = 101 เคส)**

| System | nDCG@5 | nDCG@10 | nDCG@15 | MAP | MRR |
|:---|---:|---:|---:|---:|---:|
| **bm25_only** | 0.1261 | 0.1380 | 0.1546 | 0.0611 | 0.2606 |
| **h2l-bm25** | **0.2438** | **0.2738** | **0.2878** | **0.1508** | **0.3968** |
| **Δ (change)** | +93.3% | +98.4% | +86.1% | +146.9% | +52.3% |
|  |  |  |  |  |
| **naive_rag** | 0.0975 | 0.1189 | 0.1331 | 0.0622 | 0.2539 |
| **h2l-naive_rag** | **0.1388** | **0.1545** | **0.1563** | **0.0763** | **0.2937** |
| **Δ (change)** | +42.4% | +30.0% | +17.4% | +22.8% | +15.7% |
|  |  |  |  |  |
| **hyde** | 0.0124 | 0.0206 | 0.0208 | 0.0086 | 0.0302 |
| **h2l-hyde** | **0.0118** | **0.0127** | **0.0143** | **0.0073** | **0.0161** |
| **Δ (change)** | -4.5% | -38.2% | -31.4% | -15.9% | -46.5% |
|  |  |  |  |  |
| **basic** | 0.1841 | 0.1978 | 0.2113 | 0.1122 | 0.3614 |
| **h2l-hybrid** | **0.2636** | **0.2917** | **0.3103** | **0.1717** | **0.4495** |
| **Δ (change)** | +43.2% | +47.4% | +46.9% | +53.0% | +24.4% |
|  |  |  |  |  |

**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (two-sided, Holm-corrected)**

| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |
|:---|:---|---:|---:|---:|:---|
| bm25_only vs h2l-bm25 | nDCG@5 | 2.033e-07 | 2.846e-06 | +0.798 | ✓ |
| bm25_only vs h2l-bm25 | nDCG@10 | 5.946e-10 | 8.919e-09 | +0.883 | ✓ |
| bm25_only vs h2l-bm25 | MAP | 4.901e-11 | 7.841e-10 | +0.911 | ✓ |
| bm25_only vs h2l-bm25 | MRR | 9.626e-07 | 1.251e-05 | +0.773 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@5 | 0.001535 | 0.01263 | +0.582 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@10 | 0.000601 | 0.00601 | +0.537 | ✓ |
| naive_rag vs h2l-naive_rag | MAP | 0.005556 | 0.03889 | +0.422 | ✓ |
| naive_rag vs h2l-naive_rag | MRR | 0.04639 | 0.2319 | +0.337 | ✗ |
| hyde vs h2l-hyde | nDCG@5 | 0.8927 | 0.9955 | -0.067 | ✗ |
| hyde vs h2l-hyde | nDCG@10 | 0.3967 | 0.9955 | -0.257 | ✗ |
| hyde vs h2l-hyde | MAP | 0.3318 | 0.9955 | -0.268 | ✗ |
| hyde vs h2l-hyde | MRR | 0.1486 | 0.5943 | -0.399 | ✗ |
| basic vs h2l-hybrid | nDCG@5 | 0.001404 | 0.01263 | +0.482 | ✓ |
| basic vs h2l-hybrid | nDCG@10 | 1.429e-05 | 0.0001715 | +0.597 | ✓ |
| basic vs h2l-hybrid | MAP | 4.573e-05 | 0.000503 | +0.549 | ✓ |
| basic vs h2l-hybrid | MRR | 0.006948 | 0.04169 | +0.442 | ✓ |

**เกณฑ์**: Holm-corrected p < 0.05 ถือว่ามีนัยสำคัญ (family size = 16 การทดสอบ)

**ตารางที่ 4.8: Win/Tie/Loss รายเคส (nDCG@10, n = 101)**

| Baseline | H2L Win | Tie | H2L Loss | Win Rate |
|:---|---:|---:|---:|---:|
| bm25_only | 58 | 36 | 7 | 57.4% |
| naive_rag | 41 | 47 | 13 | 40.6% |
| hyde | 6 | 87 | 8 | 5.9% |
| basic | 49 | 31 | 21 | 48.5% |

> **ที่มาของตัวเลข**: `evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json` (สร้างเมื่อ 2026-12-03T07:25:01.866078, split = test, top_k = 15, problem_source = detected)
> ground truth SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...`, corpus SHA-256 `c767a35a7663...`
