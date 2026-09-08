**ตารางที่ 4.6: Retrieval Performance — H2L vs Baseline (n = 101 เคส)**

| System | nDCG@5 | nDCG@10 | MAP | MRR |
|:---|---:|---:|---:|---:|
| **bm25_only** | 0.2008 | 0.2759 | 0.2513 | 0.3047 |
| **h2l-bm25** | **0.3141** | **0.3961** | **0.3681** | **0.4110** |
| **Δ (change)** | +56.5% | +43.6% | +46.5% | +34.9% |
| | | | | |
| **naive_rag** | 0.1883 | 0.2717 | 0.2411 | 0.2875 |
| **h2l-naive_rag** | **0.2237** | **0.2966** | **0.2702** | **0.3138** |
| **Δ (change)** | +18.8% | +9.1% | +12.1% | +9.1% |
| | | | | |
| **hyde** | 0.0200 | 0.0399 | 0.0278 | 0.0291 |
| **h2l-hyde** | **0.0182** | **0.0323** | **0.0210** | **0.0211** |
| **Δ (change)** | -8.9% | -19.0% | -24.2% | -27.3% |
| | | | | |
| **basic** | 0.2885 | 0.3790 | 0.3351 | 0.3836 |
| **h2l-hybrid** | **0.3734** | **0.4654** | **0.4354** | **0.4951** |
| **Δ (change)** | +29.4% | +22.8% | +30.0% | +29.1% |
| | | | | |

**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (two-sided, Holm-corrected)**

| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |
|:---|:---|---:|---:|---:|:---|
| bm25_only vs h2l-bm25 | nDCG@5 | 1.656e-05 | 0.0002153 | +0.619 | ✓ |
| bm25_only vs h2l-bm25 | nDCG@10 | 3.326e-06 | 4.656e-05 | +0.639 | ✓ |
| bm25_only vs h2l-bm25 | MAP | 2.662e-08 | 4.259e-07 | +0.745 | ✓ |
| bm25_only vs h2l-bm25 | MRR | 0.0004749 | 0.004749 | +0.527 | ✓ |
| naive_rag vs h2l-naive_rag | nDCG@5 | 0.03459 | 0.2421 | +0.374 | ✗ |
| naive_rag vs h2l-naive_rag | nDCG@10 | 0.1033 | 0.5166 | +0.257 | ✗ |
| naive_rag vs h2l-naive_rag | MAP | 0.01588 | 0.1271 | +0.361 | ✗ |
| naive_rag vs h2l-naive_rag | MRR | 0.05464 | 0.3278 | +0.340 | ✗ |
| hyde vs h2l-hyde | nDCG@5 | 0.7532 | 1 | -0.143 | ✗ |
| hyde vs h2l-hyde | nDCG@10 | 0.7534 | 1 | -0.095 | ✗ |
| hyde vs h2l-hyde | MAP | 0.4589 | 1 | -0.199 | ✗ |
| hyde vs h2l-hyde | MRR | 0.5274 | 1 | -0.170 | ✗ |
| basic vs h2l-hybrid | nDCG@5 | 0.004407 | 0.03967 | +0.397 | ✓ |
| basic vs h2l-hybrid | nDCG@10 | 0.0003205 | 0.003525 | +0.485 | ✓ |
| basic vs h2l-hybrid | MAP | 2.81e-06 | 4.216e-05 | +0.627 | ✓ |
| basic vs h2l-hybrid | MRR | 3.76e-05 | 0.0004512 | +0.690 | ✓ |

**เกณฑ์**: Holm-corrected p < 0.05 ถือว่ามีนัยสำคัญ (family size = 16 การทดสอบ)

**ตารางที่ 4.8: Win/Tie/Loss รายเคส (nDCG@10, n = 101)**

| Baseline | H2L Win | Tie | H2L Loss | Win Rate |
|:---|---:|---:|---:|---:|
| bm25_only | 53 | 31 | 17 | 52.5% |
| naive_rag | 34 | 48 | 19 | 33.7% |
| hyde | 6 | 87 | 8 | 5.9% |
| basic | 48 | 28 | 25 | 47.5% |

> **ที่มาของตัวเลข**: `evaluation_results/proper_eval_latest_cases.json` (สร้างเมื่อ 2026-09-07T05:41:02.874741, split = test, top_k = 15, problem_source = detected)
> ground truth SHA-256 `05d0937b2d90...`, taxonomy SHA-256 `581ae6ec8c40...`, corpus SHA-256 `c767a35a7663...`
