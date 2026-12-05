**ตารางที่ 4.6: Retrieval Performance — H2L vs Baseline (n = 101 เคส)**

| System | nDCG@5 | nDCG@10 | nDCG@15 | MAP | MRR |
|:---|---:|---:|---:|---:|---:|
| **bm25_only** | 0.1261 | 0.1380 | 0.1546 | 0.0611 | 0.2606 |
| **h2l-bm25** | **0.4154** | **0.4209** | **0.4335** | **0.2860** | **0.5947** |
| **Δ (change)** | +229.5% | +205.1% | +180.4% | +368.3% | +128.2% |
|  |  |  |  |  |
| **naive_rag** | 0.0975 | 0.1189 | 0.1331 | 0.0622 | 0.2539 |
| **h2l-naive_rag** | **0.1480** | **0.1636** | **0.1763** | **0.0948** | **0.3135** |
| **Δ (change)** | +51.8% | +37.6% | +32.5% | +52.4% | +23.5% |
|  |  |  |  |  |
| **hyde** | 0.0124 | 0.0206 | 0.0208 | 0.0086 | 0.0302 |
| **h2l-hyde** | **0.0092** | **0.0115** | **0.0128** | **0.0054** | **0.0257** |
| **Δ (change)** | -25.7% | -44.1% | -38.7% | -37.8% | -14.9% |
|  |  |  |  |  |
| **basic** | 0.1841 | 0.1978 | 0.2113 | 0.1122 | 0.3614 |
| **h2l-hybrid** | **0.3590** | **0.3758** | **0.3935** | **0.2450** | **0.5347** |
| **Δ (change)** | +95.0% | +90.0% | +86.2% | +118.3% | +47.9% |
|  |  |  |  |  |

**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (two-sided, Holm-corrected)**

| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |
|:---|:---|---:|---:|---:|:---|
| bm25_only vs h2l-bm25 | nDCG@5 | 2.966e-12 | 4.153e-11 | +0.953 | ✓ |
| bm25_only vs h2l-bm25 | nDCG@10 | 2.586e-13 | 3.879e-12 | +0.953 | ✓ |
| bm25_only vs h2l-bm25 | MAP | 2.509e-14 | 4.014e-13 | +0.981 | ✓ |
| bm25_only vs h2l-bm25 | MRR | 5.39e-11 | 7.008e-10 | +0.941 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@5 | 0.001533 | 0.009197 | +0.568 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@10 | 0.000278 | 0.001946 | +0.554 | ✓ |
| naive_rag vs h2l-naive_rag | MAP | 1.342e-06 | 1.208e-05 | +0.700 | ✓ |
| naive_rag vs h2l-naive_rag | MRR | 0.006888 | 0.03444 | +0.443 | ✓ |
| hyde vs h2l-hyde | nDCG@5 | 0.4838 | 0.9677 | -0.278 | ✗ |
| hyde vs h2l-hyde | nDCG@10 | 0.06089 | 0.2436 | -0.550 | ✗ |
| hyde vs h2l-hyde | MAP | 0.09662 | 0.2899 | -0.424 | ✗ |
| hyde vs h2l-hyde | MRR | 0.7779 | 0.9677 | -0.074 | ✗ |
| basic vs h2l-hybrid | nDCG@5 | 2.167e-08 | 2.167e-07 | +0.764 | ✓ |
| basic vs h2l-hybrid | nDCG@10 | 1.054e-09 | 1.159e-08 | +0.816 | ✓ |
| basic vs h2l-hybrid | MAP | 1.788e-10 | 2.146e-09 | +0.842 | ✓ |
| basic vs h2l-hybrid | MRR | 1.212e-05 | 9.696e-05 | +0.683 | ✓ |

**เกณฑ์**: Holm-corrected p < 0.05 ถือว่ามีนัยสำคัญ (family size = 16 การทดสอบ)

**ตารางที่ 4.8: Win/Tie/Loss รายเคส (nDCG@10, n = 101)**

| Baseline | H2L Win | Tie | H2L Loss | Win Rate |
|:---|---:|---:|---:|---:|
| bm25_only | 73 | 23 | 5 | 72.3% |
| naive_rag | 45 | 44 | 12 | 44.6% |
| hyde | 6 | 86 | 9 | 5.9% |
| basic | 60 | 27 | 14 | 59.4% |

> **ที่มาของตัวเลข**: `evaluation_results/proper_eval_current_gold/proper_eval_latest_cases.json` (สร้างเมื่อ 2026-12-03T19:15:21.984201, split = test, top_k = 15, problem_source = gold)
> ground truth SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...`, corpus SHA-256 `c767a35a7663...`
