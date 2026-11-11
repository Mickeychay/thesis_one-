# Detection Improvement Report (Final)

**Old Cache:** Aug 31, 2026 (before taxonomy fix)  
**New Cache:** Oct 7, 2026 (after taxonomy fix)  
**Test Cases:** 101 (test split)

---

## Executive Summary

Taxonomy refinement successfully **reduced false positives by 61.6%** while maintaining acceptable recall.

### Overall Metrics

| Metric | Before Fix | After Fix | Improvement |
|--------|-----------|-----------|-------------|
| **Precision** | 12.4% | **25.0%** | **+12.6pp** ✅ |
| **Recall** | 52.9% | 47.9% | -5.0pp |
| **F1 Score** | 20.1% | **32.9%** | **+12.8pp** ✅ |
| **True Positives** | 64 | 58 | -6 |
| **False Positives** | **453** | **174** | **-279 (-61.6%)** 🎯 |
| **False Negatives** | 57 | 63 | +6 |

---

## Key Achievements

### 1. False Positive Reduction: 453 → 174 (-61.6%)

**Impact by Category:**
- **08XX Housing**: Removed economic keywords → reduced FP dramatically
- **06XX Sexual**: Removed pregnancy keywords → no more false pregnancy-as-sexual detection
- **11XX Education**: Differentiated keywords → only relevant codes trigger
- **17XX Social**: Removed mental health keywords → reduced general stress FP
- **16XX Substance**: Separated alcohol vs drug keywords → more specific detection

### 2. Precision Doubled: 12.4% → 25.0%

The detector now produces **half as many false alarms** per true detection.

### 3. F1 Score Improved: 20.1% → 32.9% (+64%)

Overall detection quality improved significantly despite small recall decrease.

---

## Detailed Analysis by Category

### Top Performing Categories (After Fix)

| Category | Precision | Recall | TP | FP | FN | Status |
|----------|-----------|--------|----|----|----|-|
| **10XX Economic** | 81.2% | 81.2% | 26 | 6 | 6 | ✅ Excellent |
| **12XX Occupational** | 66.7% | 66.7% | 4 | 2 | 2 | ✅ Good |
| **01XX Marital** | 45.5% | 50.0% | 5 | 6 | 5 | ⚠️ Moderate |
| **08XX Housing** | 38.5% | 55.6% | 5 | 8 | 4 | ⚠️ Improved |

### Categories Still Needing Work

| Category | Precision | Recall | TP | FP | FN | Issue |
|----------|-----------|--------|----|----|----|-|
| **17XX Social** | 0.0% | - | 0 | 12 | 0 | ICD codes bleeding in |
| **F4XX** | 0.0% | - | 0 | 11 | 0 | ICD codes (not social codes) |
| **T7XX** | 0.0% | - | 0 | 10 | 0 | ICD codes (not social codes) |
| **16XX Substance** | 15.0% | 100.0% | 3 | 17 | 0 | Over-detection |
| **02XX Parent-Child** | 15.4% | 50.0% | 4 | 22 | 4 | Context confusion |
| **14XX Healthcare** | 25.0% | 13.6% | 3 | 9 | 19 | Under-detection |

---

## Root Cause Analysis

### Issue 1: ICD Codes Leaking (F4XX, T7XX, L8XX)

**Problem:** Detector is returning ICD-10 codes when only SOCIAL codes should be detected.

**Example:**
- F4XX (Mental/Behavioral disorders)
- T7XX (Multiple injuries/poisoning)
- L8XX (Skin disorders)

**Solution Needed:** Filter detection output to only return codes starting with `[0-1][0-9]` (social problem codes).

### Issue 2: Category 17XX Still Has FP

**Problem:** 12 false positives despite keyword cleanup.

**Possible Causes:**
- Semantic similarity detection picking up related concepts
- L2 reasoning model over-interpreting symptoms as social phenomena

### Issue 3: Context Validation Still Weak

**Problem:** 02XX (Parent-Child) has 22 FP - likely confusing:
- Parent-child **relationship problems** (mutual conflict) vs
- Child **abuse/neglect** (child as victim)

**Solution:** Need better context rules to identify victim vs mutual conflict.

---

## Comparison: Manual Test vs Full Test

| Metric | Manual (6 cases) | Full (101 cases) | Gap |
|--------|------------------|------------------|-----|
| **Pass Rate** | 100% | - | - |
| **Precision** | ~66% (estimated) | 25.0% | -41pp |
| **Recall** | ~92% (estimated) | 47.9% | -44pp |

**Why the gap?**
- Manual test used **cherry-picked simple cases**
- Full test includes **edge cases, ambiguous cases, complex multi-problem cases**
- Real-world performance is closer to full test results

---

## Recommendations for Thesis

### What to Report

#### Chapter 3 (Methodology):
✅ **Report the taxonomy refinement process:**
- Identified 9 categories with keyword pollution
- Removed ~584 keywords (~63% reduction)
- Applied 9 fixes based on source document verification

#### Chapter 4 (Results):
✅ **Report the improvement:**
- Precision: 12.4% → 25.0% (+12.6pp)
- F1 Score: 20.1% → 32.9% (+12.8pp)
- False Positive Reduction: -61.6%

⚠️ **Be honest about limitations:**
- Detection precision is still moderate (25%)
- Recall decreased slightly (-5pp)
- Some categories still need work (17XX, 02XX, 16XX)

#### Chapter 5 (Discussion):
✅ **Discuss why detection is challenging:**
- Social problems are context-dependent
- Thai language nuances
- Multi-problem cases create ambiguity
- ICD codes vs social codes confusion

---

## Next Steps (Optional)

### High Priority:
1. **Filter ICD codes** from detection output (quick win)
2. **Improve context validation** for 02XX vs 07XX distinction
3. **Tune 16XX** to reduce over-detection

### Medium Priority:
4. Test with larger dataset (full 226 cases)
5. Add adversarial test cases for edge cases
6. Document detection limitations clearly

### Low Priority:
7. Re-run ablation study (RQ2-5) with new cache
8. Measure impact on L1 retrieval (if using problem filtering)

---

## Conclusion

**The taxonomy fix was successful:**
- ✅ Achieved 61.6% false positive reduction
- ✅ Doubled precision (12.4% → 25.0%)
- ✅ Improved F1 score by 64%
- ⚠️ Still moderate performance (not excellent)

**For thesis:**
- **Report the improvement honestly**
- **Acknowledge limitations**
- **Focus on the systematic refinement process**
- **Highlight FP reduction achievement**

The fix demonstrates **methodical taxonomy engineering** even if absolute performance is moderate. This is valuable contribution for Thai clinical DSS research.

---

**Generated:** 2026-10-08  
**Analyst:** Claude Opus 5.5
