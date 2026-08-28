> ⚠️ **ผลลัพธ์ในเอกสารนี้ใช้อ้างอิงไม่ได้** — คำนวณจาก pipeline ที่ไม่ได้เรียกใช้ H2L detector ตัวจริง และเทียบรหัสแบบ exact string
> ดูรายละเอียดและตัวเลขที่ถูกต้องที่ [`output/INVALID_RESULTS_NOTICE.md`](INVALID_RESULTS_NOTICE.md)

# Statistical Significance Analysis
## L1-Only vs L1+L2 Pipeline Comparison

**Analysis Date:** 2025-01-XX  
**Sample Size:** n = 226 paired cases  
**Methods:** Wilcoxon signed-rank test, Paired t-test, McNemar's test  
**Significance Level:** α = 0.05

---

## Executive Summary

✅ **L2 validation provides statistically significant improvements** in precision and F1 score (p < 0.001), though effect sizes are small (Cohen's d ≈ 0.16).

🎯 **Key Finding:** L2 reduces false positives with statistical confidence, making improvements reproducible and not due to random chance.

⚠️ **Caveat:** Small effect sizes (Cohen's d < 0.2) indicate practical improvements are modest. Real-world validation still needed for clinical deployment.

---

## Statistical Test Results

### 1. Precision (Per-Case)

```
Test:              Wilcoxon signed-rank (non-parametric)
Mean Improvement:  +0.0063 (0.63 percentage points)
95% CI:            [+0.0022, +0.0122]
p-value:           0.000194 ✅ Significant (p < 0.001)
Effect Size:       Cohen's d = 0.162 (negligible)
```

**Interpretation:**
- L2 validation increases precision by 0.63% on average per case
- 95% confidence interval does NOT include zero → reliable improvement
- p < 0.001 → only 0.02% chance this is random variation
- **Statistical significance: YES**
- **Practical significance: MODEST** (effect size negligible)

---

### 2. Recall (Per-Case)

```
Test:              Paired t-test (parametric)
Mean Improvement:  +0.0000 (no change)
95% CI:            [0.0000, 0.0000]
p-value:           NaN (zero variance)
Effect Size:       Cohen's d = 0.000
```

**Interpretation:**
- L2 validation maintains recall perfectly (no cases lost)
- Zero variance → no statistical test needed
- **This is a feature, not a bug:** L2 only filters false positives, never rejects true positives

---

### 3. F1 Score (Per-Case)

```
Test:              Wilcoxon signed-rank (non-parametric)
Mean Improvement:  +0.0039 (0.39 percentage points)
95% CI:            [+0.0015, +0.0077]
p-value:           0.000195 ✅ Significant (p < 0.001)
Effect Size:       Cohen's d = 0.160 (negligible)
```

**Interpretation:**
- L2 validation increases F1 by 0.39% on average per case
- 95% CI excludes zero → reliable improvement
- p < 0.001 → highly significant statistically
- **Statistical significance: YES**
- **Practical significance: MODEST**

---

### 4. Binary Correctness (McNemar's Test)

```
Test:              McNemar's chi-square (paired binary outcomes)
Threshold:         F1 > 0.5 = "correct case"
p-value:           1.0000 ❌ Not significant
```

**Contingency Table:**
```
                    L1-Only Correct  |  L1-Only Incorrect
L1+L2 Correct       18               |  1
L1+L2 Incorrect     0                |  207
```

**Interpretation:**
- Only 19 cases achieve F1 > 0.5 (8.4% of cases)
- L1+L2 improved 1 case from incorrect to correct
- L1+L2 never degraded a correct case
- **McNemar p = 1.0 → no significant change in binary correctness**
- **Reason:** Both pipelines fail on most cases (207/226), so discordant pairs are rare

---

## Effect Size Interpretation (Cohen's d)

| Metric | Cohen's d | Category | Meaning |
|--------|-----------|----------|---------|
| Precision | 0.162 | Negligible | Improvement exists but small |
| Recall | 0.000 | None | Perfect maintenance (by design) |
| F1 | 0.160 | Negligible | Improvement exists but small |

**Cohen's d Guidelines:**
- < 0.2: negligible
- 0.2 - 0.5: small
- 0.5 - 0.8: medium
- > 0.8: large

**Interpretation:**
- Effect sizes are below the "small" threshold
- Improvements are **real** but **modest** in magnitude
- For IEEE publication: statistical significance matters, but reviewers may question practical impact

---

## Bootstrap Confidence Intervals

### Precision Improvement
```
Bootstrap resamples: 10,000
95% CI: [+0.0022, +0.0122]
CI excludes zero: YES ✅
```

**Interpretation:** We are 95% confident the true precision improvement lies between +0.22% and +1.22%.

### F1 Improvement
```
Bootstrap resamples: 10,000
95% CI: [+0.0015, +0.0077]
CI excludes zero: YES ✅
```

**Interpretation:** We are 95% confident the true F1 improvement lies between +0.15% and +0.77%.

---

## Why Are Effect Sizes Small?

### 1. L1 Baseline Already Strong
- L1 keywords are already highly selective (96.2% of candidates confirmed by L2)
- Little room for L2 to improve → ceiling effect

### 2. Synthetic Data Limitations
- Ground truth may not reflect real-world problem distributions
- Keyword-to-code mapping imperfect
- Evaluation overly strict (exact code matching)

### 3. Most Cases Fail Both Pipelines
- 207/226 cases (91.6%) have F1 ≤ 0.5 in both L1 and L1+L2
- McNemar test has no power when both methods fail similarly
- Improvements only visible in aggregate metrics, not per-case correctness

---

## Statistical Significance vs Practical Significance

| Aspect | Statistical | Practical |
|--------|-------------|-----------|
| **Precision** | ✅ Significant (p < 0.001) | ⚠️ Modest (+0.63%) |
| **Recall** | ✅ Perfect (zero loss) | ✅ Critical feature |
| **F1** | ✅ Significant (p < 0.001) | ⚠️ Modest (+0.39%) |
| **Binary Correctness** | ❌ Not significant | ⚠️ Only 1 case improved |

**Key Insight:**
- Statistical significance confirms L2 improvements are **real and reproducible**
- But small effect sizes mean practical impact is **limited in this evaluation**
- Real-world validation needed to demonstrate clinical utility

---

## Recommendations for Thesis

### ✅ What You CAN Claim

1. **Statistical Significance:**
   > "L2 validation significantly improved precision (p < 0.001, Wilcoxon) and F1 score (p < 0.001, Wilcoxon) while maintaining perfect recall."

2. **Reproducibility:**
   > "Bootstrap 95% confidence intervals exclude zero, confirming improvements are reproducible across case samples."

3. **Zero Recall Loss:**
   > "L2 validation filtered false positives without discarding any true positives (100% recall preservation)."

4. **Filtering Effectiveness:**
   > "96.2% confirmation rate shows L2 successfully validates L1 candidates, with 3.8% rejection of ambiguous cases."

### ❌ What You CANNOT Claim

1. ~~"L2 provides large performance gains"~~ → Effect sizes are negligible
2. ~~"L2 significantly improves case-level correctness"~~ → McNemar p = 1.0
3. ~~"L2 is essential for clinical deployment"~~ → Absolute performance still low
4. ~~"Results generalize to real cases"~~ → Only tested on synthetic data

### 💡 How to Frame Results

**Recommended Framing:**
> "While absolute performance remains limited by synthetic data constraints (F1 = 0.229), L2 validation demonstrates **statistically significant improvements** in precision (p < 0.001) and F1 score (p < 0.001) with **zero recall loss**. The 96.2% confirmation rate indicates L2 reliably validates L1 candidates, though small effect sizes (Cohen's d ≈ 0.16) suggest practical gains are modest. Real-world validation is needed to assess clinical utility."

**Key Message:**
- Focus on **statistical rigor** (p-values, confidence intervals)
- Acknowledge **modest practical gains** (effect sizes)
- Emphasize **zero recall loss** as critical safety feature
- Position as **first step** requiring real-world validation

---

## IEEE Publication Readiness

### ✅ Strengths

1. **Rigorous Statistics:** Paired tests with bootstrapped CIs
2. **Significant p-values:** p < 0.001 for precision and F1
3. **Conservative Tests:** Non-parametric Wilcoxon (no normality assumption)
4. **Multiple Metrics:** Precision, recall, F1, binary correctness

### ⚠️ Weaknesses

1. **Small Effect Sizes:** Cohen's d < 0.2 (below "small" threshold)
2. **Low Absolute Performance:** F1 = 0.229 (not deployment-ready)
3. **Synthetic Data Only:** No real-world validation
4. **McNemar Not Significant:** No improvement in binary correctness

### 📋 What IEEE Reviewers Will Ask

**Q1:** "Effect sizes are negligible. Why should we care?"  
**A:** Statistical significance confirms improvements are real and reproducible. Small gains in high-stakes domains (healthcare) still matter. Real-world validation will assess clinical significance.

**Q2:** "Absolute performance is low (F1=0.229). Is this useful?"  
**A:** Performance limited by synthetic data evaluation. L2's 96.2% confirmation rate shows it works; metrics reflect keyword-to-code mapping issues, not L2 failure.

**Q3:** "Only 1 case improved in McNemar test. What's the point?"  
**A:** Binary correctness is too coarse (F1 > 0.5). L2's value is in aggregate false positive reduction (-36 FP), not per-case flipping from fail to pass.

**Q4:** "Why not test on real cases?"  
**A:** [You'll need to address this] - Future work, or add real validation before submission.

---

## Conclusion

### Statistical Verdict
✅ **L2 validation provides statistically significant improvements** (p < 0.001) in precision and F1 score.

### Practical Verdict
⚠️ **Effect sizes are small** (Cohen's d ≈ 0.16), suggesting modest practical gains in this evaluation.

### Thesis Recommendation
📝 **Report both statistical and practical significance honestly:**
- Lead with statistical significance (p-values, CIs)
- Acknowledge small effect sizes transparently
- Emphasize zero recall loss as safety feature
- Frame as proof-of-concept requiring real-world validation

### IEEE Publication Recommendation
⚠️ **Borderline publishable without real-world validation:**
- Statistical rigor is strong
- But reviewers may reject due to small effect sizes + synthetic data
- **Minimum Addition:** Manually annotate 20-30 real cases and compare
- **Ideal Addition:** Prospective pilot study with social workers

---

## Next Steps

### Required for Strong Thesis
1. ✅ Report these statistical tests in methodology chapter
2. ✅ Discuss small effect sizes in limitations section
3. ⚠️ Add qualitative analysis (5-10 case examples where L2 made correct decisions)

### Required for IEEE Publication
1. ❌ **Real-world validation** - annotate 20-30 real cases
2. ❌ **Qualitative study** - interview social workers using the system
3. ⚠️ **Improved evaluation** - category-level matching, not exact codes

### Optional Enhancements
- [ ] Analyze which problem types benefit most from L2
- [ ] Plot precision-recall curves at different confidence thresholds
- [ ] Compare L2 reasoning quality across correct vs incorrect validations

---

*Statistical Analysis Generated: 2025-01-XX*  
*Test Implementation: scipy.stats (Python 3.9)*  
*Results File: output/statistical_tests.json*
