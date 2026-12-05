**ตารางที่ 4.6: Retrieval Performance — H2L vs Baseline (n = 101 เคส)**

| System | nDCG@5 | nDCG@10 | nDCG@15 | MAP | MRR |
|:---|---:|---:|---:|---:|---:|
| **bm25_only** | 0.1483 | 0.1603 | 0.1804 | 0.0695 | 0.3047 |
| **h2l-bm25** | **0.3189** | **0.3176** | **0.3284** | **0.1802** | **0.5206** |
| **Δ (change)** | +115.1% | +98.1% | +82.0% | +159.5% | +70.8% |
|  |  |  |  |  |
| **naive_rag** | 0.1217 | 0.1428 | 0.1574 | 0.0761 | 0.2875 |
| **h2l-naive_rag** | **0.1605** | **0.1667** | **0.1793** | **0.0886** | **0.3278** |
| **Δ (change)** | +31.9% | +16.7% | +13.9% | +16.4% | +14.0% |
|  |  |  |  |  |
| **hyde** | 0.0154 | 0.0223 | 0.0221 | 0.0096 | 0.0291 |
| **h2l-hyde** | **0.0166** | **0.0157** | **0.0175** | **0.0078** | **0.0405** |
| **Δ (change)** | +7.8% | -29.5% | -20.9% | -19.0% | +39.3% |
|  |  |  |  |  |
| **basic** | 0.2157 | 0.2291 | 0.2430 | 0.1222 | 0.3836 |
| **h2l-hybrid** | **0.3065** | **0.3232** | **0.3370** | **0.1853** | **0.4951** |
| **Δ (change)** | +42.1% | +41.1% | +38.7% | +51.7% | +29.1% |
|  |  |  |  |  |

**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (two-sided, Holm-corrected)**

| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |
|:---|:---|---:|---:|---:|:---|
| bm25_only vs h2l-bm25 | nDCG@5 | 2.746e-09 | 3.844e-08 | +0.824 | ✓ |
| bm25_only vs h2l-bm25 | nDCG@10 | 1.238e-10 | 1.857e-09 | +0.879 | ✓ |
| bm25_only vs h2l-bm25 | MAP | 6.119e-12 | 9.791e-11 | +0.922 | ✓ |
| bm25_only vs h2l-bm25 | MRR | 1.138e-07 | 1.479e-06 | +0.800 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@5 | 0.0003037 | 0.00243 | +0.625 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@10 | 0.00549 | 0.03574 | +0.434 | ✓ |
| naive_rag vs h2l-naive_rag | MAP | 0.005106 | 0.03574 | +0.419 | ✓ |
| naive_rag vs h2l-naive_rag | MRR | 0.01255 | 0.06273 | +0.437 | ✗ |
| hyde vs h2l-hyde | nDCG@5 | 0.6121 | 1 | +0.214 | ✗ |
| hyde vs h2l-hyde | nDCG@10 | 0.9499 | 1 | -0.019 | ✗ |
| hyde vs h2l-hyde | MAP | 0.9133 | 1 | +0.029 | ✗ |
| hyde vs h2l-hyde | MRR | 0.5564 | 1 | +0.158 | ✗ |
| basic vs h2l-hybrid | nDCG@5 | 0.0001041 | 0.0009369 | +0.550 | ✓ |
| basic vs h2l-hybrid | nDCG@10 | 1.406e-06 | 1.547e-05 | +0.650 | ✓ |
| basic vs h2l-hybrid | MAP | 1.233e-07 | 1.48e-06 | +0.703 | ✓ |
| basic vs h2l-hybrid | MRR | 3.76e-05 | 0.000376 | +0.690 | ✓ |

**เกณฑ์**: Holm-corrected p < 0.05 ถือว่ามีนัยสำคัญ (family size = 16 การทดสอบ)

**ตารางที่ 4.8: Win/Tie/Loss รายเคส (nDCG@10, n = 101)**

| Baseline | H2L Win | Tie | H2L Loss | Win Rate |
|:---|---:|---:|---:|---:|
| bm25_only | 62 | 30 | 9 | 61.4% |
| naive_rag | 37 | 47 | 17 | 36.6% |
| hyde | 8 | 87 | 6 | 7.9% |
| basic | 53 | 28 | 20 | 52.5% |

> **ที่มาของตัวเลข**: `evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json` (สร้างเมื่อ 2026-12-03T02:14:53.196950+07:00, split = test, top_k = 15, problem_source = detected)
> ground truth SHA-256 `05d0937b2d90...`, taxonomy SHA-256 `581ae6ec8c40...`, corpus SHA-256 `c767a35a7663...`
