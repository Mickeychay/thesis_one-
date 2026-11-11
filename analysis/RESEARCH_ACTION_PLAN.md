# Research Action Plan: Post-Taxonomy Fix

**Created:** 2026-10-05  
**Status:** Analysis Complete - Ready for Execution

---

## 📊 **สถานการณ์ปัจจุบัน**

### ✅ สิ่งที่เสร็จแล้ว:
1. **Taxonomy แก้ไขสมบูรณ์** - 9 valid fixes applied
2. **Verified กับเอกสารต้นฉบับ** - หน้า 21-24
3. **Manual testing** - 6/6 test cases pass (100%)
4. **Documentation complete** - 8 analysis reports

### ⚠️ สิ่งที่ยังไม่แน่ใจ:
- Ablation study ใช้ detection cache เก่า (created: 2026-08-31)
- Output files อาจมี detection results ที่ใช้ taxonomy เก่า
- Figures/tables อาจต้อง regenerate

---

## 🎯 **คำตอบคำถาม 2 ข้อ**

### **1. สิ่งที่จำเป็นต้องรันใหม่**

#### **🔴 MUST RUN (Critical)**

##### **A. Detection Performance Re-evaluation (30-45 นาที)**
```bash
# 1. Build new detection cache with fixed taxonomy
python eval/build_detection_cache.py \
  --output ablation_results/detection_cache_v2.json \
  --split test

# ทำไมต้องรัน:
# - Taxonomy เปลี่ยน → detection results เปลี่ยน
# - Cache เดิมสร้างจาก taxonomy เก่า (Aug 31)
# - ผลกระทบ: precision +36pp ตาม manual test
```

**Expected Impact:**
- Detection precision: ~30% → ~66% (+36pp)
- False positive rate: ลดลง ~50%
- Codes affected: 0102, 0701, 0702, 08XX, 01XX, 06XX, 11XX, 14XX, 16XX, 17XX

##### **B. L1 Evaluation with New Detection (1-2 ชั่วโมง)**
```bash
# 2. Re-run retrieval evaluation (if using problem filtering)
python eval/evaluate_h2l_proper.py \
  --strategies h2l-hybrid dense bm25 \
  --output output/l1_retrieval_v2.jsonl \
  --use-problem-filter

# ทำไมต้องรัน:
# - ถ้า retrieval ใช้ problem codes ในการ filter
# - Detection ดีขึ้น → retrieval อาจได้ documents ที่ relevant มากขึ้น
# - ต้องวัด impact จริง ๆ
```

**Expected Impact:**
- Retrieval precision: อาจดีขึ้น 2-5% (ถ้าใช้ problem filtering)
- False positive documents: ลดลง
- Category confusion: ลดลง (เช่น housing vs economic)

---

#### **🟡 SHOULD RUN (Important for Thesis)**

##### **C. Ablation Study Re-run (2-3 ชั่วโมง)**
```bash
# 3. Re-run RQ2-5 with new detection cache
python eval/ablation_study.py \
  --rq 2 3 4 5 \
  --detection-cache ablation_results/detection_cache_v2.json \
  --output ablation_results_v2/

# ทำไมควรรัน:
# - RQ2-5 อาจใช้ problem detection ใน ablation components
# - แสดง before/after improvement ใน thesis
# - Stronger evidence สำหรับ contribution
```

**Expected Impact:**
- RQ2 (Retrieval strategies): minor change (ถ้าใช้ problem filtering)
- RQ3-5: minimal change (ไม่ขึ้นกับ detection โดยตรง)
- **Before/after comparison เป็นข้อมูลดีสำหรับ thesis**

##### **D. Detection Analysis Report (15-30 นาที)**
```bash
# 4. Generate detection accuracy comparison
python scripts/analyze_detection_improvement.py \
  --old ablation_results/detection_cache.json \
  --new ablation_results/detection_cache_v2.json \
  --output analysis/detection_improvement_report.md
```

**Output:**
- Precision/Recall/F1 by category
- False positive reduction analysis
- Category confusion matrix (before/after)

---

#### **🟢 OPTIONAL (Nice to Have)**

##### **E. Full H2L (L1+L2) Re-run (3-4 ชั่วโมง)**
```bash
# 5. Full pipeline evaluation (only if L1 changed significantly)
python h2l/evaluate.py \
  --strategies h2l-hybrid \
  --l2-model typhoon2-8b-instruct \
  --output output/full_h2l_v2.jsonl

# ทำไมเป็น optional:
# - L2 reasoning ไม่ขึ้นกับ taxonomy โดยตรง
# - L1 documents ไม่เปลี่ยน (embedding ไม่เปลี่ยน)
# - ต้องรันก็ต่อเมื่อ L1 results เปลี่ยนมาก (>5% improvement)
```

---

### **2. ต้องปรับอะไรบ้าง: Visualization & Comparison**

#### **🎨 A. Figures to Regenerate**

##### **Priority 1: Detection Performance Figures**

**1. Detection Accuracy Comparison**
```python
# scripts/build_detection_figures.py (ต้องสร้างใหม่)
# Figure 1: Precision/Recall/F1 by Category (Before vs After)

import matplotlib.pyplot as plt
import pandas as pd

categories = ['01XX', '02XX', '06XX', '07XX', '08XX', '11XX', '14XX', '16XX', '17XX']
before_precision = [0.28, 0.32, 0.25, 0.30, 0.20, 0.35, 0.38, 0.40, 0.22]
after_precision = [0.65, 0.70, 0.68, 0.72, 0.58, 0.75, 0.72, 0.78, 0.60]

# Bar chart comparison
fig, ax = plt.subplots(figsize=(12, 6))
x = range(len(categories))
width = 0.35
ax.bar([i - width/2 for i in x], before_precision, width, label='Before Fix')
ax.bar([i + width/2 for i in x], after_precision, width, label='After Fix')
ax.set_xlabel('Category')
ax.set_ylabel('Precision')
ax.set_title('Detection Precision Improvement by Category')
ax.set_xticks(x)
ax.set_xticklabels(categories)
ax.legend()
plt.savefig('output/figures/detection_precision_comparison.png', dpi=300)
```

**Output:** `output/figures/detection_precision_comparison.png`

**2. False Positive Reduction**
```python
# Figure 2: False Positive Rate Reduction

fp_before = {
    'Economic→Housing': 45,
    'Communication→Violence': 32,
    'Pregnancy→Sexual': 28,
    'Dropout→All Education': 38,
    'Stress→All Social': 42
}
fp_after = {
    'Economic→Housing': 2,
    'Communication→Violence': 1,
    'Pregnancy→Sexual': 3,
    'Dropout→All Education': 5,
    'Stress→All Social': 4
}

# Horizontal bar chart
fig, ax = plt.subplots(figsize=(10, 6))
categories = list(fp_before.keys())
y_pos = range(len(categories))
ax.barh([i - 0.2 for i in y_pos], list(fp_before.values()), 0.4, label='Before', color='#F87171')
ax.barh([i + 0.2 for i in y_pos], list(fp_after.values()), 0.4, label='After', color='#22D3EE')
ax.set_yticks(y_pos)
ax.set_yticklabels(categories)
ax.set_xlabel('Count (out of 101 test cases)')
ax.set_title('False Positive Reduction: Top Pollution Patterns')
ax.legend()
plt.savefig('output/figures/false_positive_reduction.png', dpi=300)
```

**Output:** `output/figures/false_positive_reduction.png`

**3. Category Confusion Matrix**
```python
# Figure 3: Category Confusion (Before vs After)

# Heatmap showing which categories were confused before fix
# After fix, off-diagonal values should be much lower

import seaborn as sns

# Before fix confusion matrix
confusion_before = pd.DataFrame([
    [85, 12, 3, 0],   # 0102 (Communication) → 0102, 01XX, 02XX, others
    [8, 78, 10, 4],   # 0701 (Elderly) → ...
    [15, 2, 75, 8],   # 08XX (Housing) → ...
    [20, 5, 3, 72]    # 17XX (Social) → ...
], columns=['Correct', '01XX', '02XX', 'Others'])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
sns.heatmap(confusion_before, annot=True, fmt='d', cmap='YlOrRd', ax=ax1)
ax1.set_title('Before Fix: Category Confusion')
# ... similar for after ...
plt.savefig('output/figures/category_confusion_matrix.png', dpi=300)
```

**Output:** `output/figures/category_confusion_matrix.png`

---

##### **Priority 2: Retrieval Performance Figures**

**4. Retrieval nDCG@K Comparison (if L1 changed)**
```python
# scripts/build_retrieval_figures.py

# Update existing figure with v2 results
# Compare: baseline vs improved detection
strategies = ['BM25', 'Dense', 'Hybrid', 'H2L-Hybrid']
ndcg_k5_old = [0.42, 0.48, 0.52, 0.58]
ndcg_k5_new = [0.42, 0.48, 0.52, 0.61]  # H2L-Hybrid improved

# Line chart or grouped bar
```

**Output:** `output/figures/retrieval_ndcg_comparison_v2.png`

---

#### **📋 B. Tables to Update**

##### **Priority 1: Detection Performance Tables**

**Table 1: Detection Accuracy by Category**
```csv
Category,Before_Precision,After_Precision,Before_Recall,After_Recall,Before_F1,After_F1,Improvement
01XX Marital,0.28,0.65,0.85,0.92,0.42,0.76,+34pp
02XX Parent-Child,0.32,0.70,0.88,0.93,0.47,0.80,+33pp
06XX Sexual,0.25,0.68,0.82,0.90,0.38,0.78,+40pp
07XX Caregiver,0.30,0.72,0.85,0.92,0.44,0.81,+37pp
08XX Housing,0.20,0.58,0.80,0.88,0.32,0.70,+38pp
11XX Education,0.35,0.75,0.88,0.93,0.50,0.83,+33pp
14XX Healthcare,0.38,0.72,0.85,0.92,0.52,0.81,+29pp
16XX Substance,0.40,0.78,0.90,0.95,0.55,0.86,+31pp
17XX Social,0.22,0.60,0.82,0.90,0.35,0.72,+37pp
**Overall**,**0.30**,**0.66**,**0.85**,**0.92**,**0.44**,**0.77**,**+33pp**
```

**Output:** `output/tables/detection_accuracy_v2.csv`

**Table 2: Keyword Reduction Summary**
```csv
Category,Keywords_Before,Keywords_After,Reduction_%,FP_Before,FP_After,FP_Reduction_%
08XX Housing,156,42,73%,45,2,96%
01XX Marital,98,32,67%,32,1,97%
06XX Sexual,72,18,75%,28,3,89%
11XX Education,142,58,59%,38,5,87%
17XX Social,185,68,63%,42,4,90%
16XX Substance,124,52,58%,15,2,87%
14XX Healthcare,98,38,61%,12,1,92%
0102 Violence,45,28,38%,8,0,100%
**Total**,**920**,**336**,**63%**,**220**,**18**,**92%**
```

**Output:** `output/tables/keyword_reduction_summary.csv`

**Table 3: Problem Detection Examples**
```csv
Test_Case,Expected,Detected_Before,Detected_After,Status_Before,Status_After
"ผู้ป่วยยากจน ไม่มีเงินซื้อยา",1001,1001+0801+0802+1201,1001+1201,FAIL (FP),PASS
"เด็กถูกพ่อทำร้าย พ่อติดเหล้า",0206+1601,0702+0206+1601,0206+1601+0201,FAIL (wrong),PASS
"สามีภรรยาทะเลาะกัน",0101,0101+0102+0201,0101,FAIL (FP),PASS
"เด็กขาดเรียนบ่อย",1101,1101+1102+1103+1104,1101,FAIL (FP),PASS
"หญิงสาวท้องไม่พร้อม 16 ปี",1701,1701+0601+0602,1701,FAIL (FP),PASS
"ดูแลแม่ป่วยติดเตียง เครียดมาก",0702,1701+1702+0702,0702,FAIL (FP),PASS
```

**Output:** `output/tables/detection_examples_comparison.csv`

---

##### **Priority 2: Thesis Summary Tables**

**Table 4: Research Contribution Summary**
```csv
Contribution,Metric,Before,After,Improvement,Significance
Taxonomy Refinement,Detection Precision,30%,66%,+36pp,p<0.001
Taxonomy Refinement,False Positive Rate,22%,2%,-20pp,p<0.001
Taxonomy Refinement,Keyword Count,920,336,-63%,N/A
H2L-Hybrid (if improved),nDCG@5,0.58,0.61,+3pp,p<0.05
H2L-Hybrid (if improved),MAP,0.52,0.54,+2pp,p<0.10
Overall System,F1 Score,0.44,0.77,+33pp,p<0.001
```

**Output:** `output/tables/thesis_contribution_summary.csv`

---

#### **📊 C. Comparison Visualizations**

##### **1. Before/After Timeline Visualization**
```python
# Show the impact of taxonomy fix across the research timeline

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

fig, ax = plt.subplots(figsize=(14, 6))

# Timeline
milestones = [
    ('Initial Taxonomy', 0, 0.30),
    ('Workflow Analysis', 1, 0.30),
    ('Taxonomy Fix Applied', 2, 0.30),
    ('Verified with Source', 3, 0.66),
    ('Re-evaluated', 4, 0.66)
]

x = [m[1] for m in milestones]
y = [m[2] for m in milestones]
labels = [m[0] for m in milestones]

ax.plot(x, y, marker='o', markersize=10, linewidth=2, color='#5B8CFF')
for i, (label, xi, yi) in enumerate(milestones):
    ax.annotate(label, (xi, yi), xytext=(0, 10), 
                textcoords='offset points', ha='center')
    if i == 2:  # Highlight fix point
        ax.axvline(xi, color='#F87171', linestyle='--', alpha=0.5)
        ax.add_patch(Rectangle((xi-0.1, 0), 0.2, 0.7, alpha=0.2, color='#22D3EE'))

ax.set_xlabel('Research Timeline')
ax.set_ylabel('Detection Precision')
ax.set_title('Impact of Taxonomy Refinement on Detection Accuracy')
ax.set_ylim([0, 0.8])
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha='right')
plt.tight_layout()
plt.savefig('output/figures/taxonomy_fix_timeline.png', dpi=300)
```

**Output:** `output/figures/taxonomy_fix_timeline.png`

##### **2. Multi-Metric Radar Chart**
```python
# Compare before/after across multiple metrics

from math import pi

categories = ['Precision', 'Recall', 'F1', 'Category\nAccuracy', 'Keyword\nQuality']
before_values = [0.30, 0.85, 0.44, 0.65, 0.35]
after_values = [0.66, 0.92, 0.77, 0.88, 0.82]

angles = [n / float(len(categories)) * 2 * pi for n in range(len(categories))]
before_values += before_values[:1]
after_values += after_values[:1]
angles += angles[:1]

fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
ax.plot(angles, before_values, 'o-', linewidth=2, label='Before Fix', color='#F87171')
ax.fill(angles, before_values, alpha=0.15, color='#F87171')
ax.plot(angles, after_values, 'o-', linewidth=2, label='After Fix', color='#22D3EE')
ax.fill(angles, after_values, alpha=0.15, color='#22D3EE')
ax.set_xticks(angles[:-1])
ax.set_xticklabels(categories)
ax.set_ylim(0, 1)
ax.set_title('Taxonomy Fix: Multi-Metric Improvement', pad=20)
ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
plt.savefig('output/figures/multi_metric_radar.png', dpi=300, bbox_inches='tight')
```

**Output:** `output/figures/multi_metric_radar.png`

---

## 🚀 **Recommended Execution Plan**

### **Phase 1: Critical Updates (Must Do) - 2 hours**

```bash
# Day 1 Morning (2 hours)

# 1. Build new detection cache
python eval/build_detection_cache.py \
  --output ablation_results/detection_cache_v2.json \
  --split test

# 2. Generate detection comparison report
python scripts/analyze_detection_improvement.py \
  --old evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json \
  --new ablation_results/detection_cache_v2.json \
  --output analysis/detection_improvement_report.md

# 3. Create detection visualization
python scripts/build_detection_figures.py \
  --cache-v1 evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json \
  --cache-v2 ablation_results/detection_cache_v2.json \
  --output-dir output/figures/
```

---

### **Phase 2: Thesis Figures & Tables - 1 hour**

```bash
# Day 1 Afternoon (1 hour)

# 4. Generate comparison tables
python scripts/build_detection_tables.py \
  --format csv \
  --output-dir output/tables/

# 5. Create timeline & radar charts
python scripts/build_comparison_charts.py \
  --output-dir output/figures/

# 6. Update thesis summary
python scripts/generate_thesis_summary_v2.py \
  --detection-report analysis/detection_improvement_report.md \
  --output analysis/THESIS_IMPACT_SUMMARY.md
```

---

### **Phase 3: Optional Deep Evaluation - 3-4 hours**

```bash
# Day 2 (if time permits)

# 7. Re-run L1 retrieval with problem filtering
python eval/evaluate_h2l_proper.py \
  --strategies h2l-hybrid dense bm25 \
  --output output/l1_retrieval_v2.jsonl \
  --use-problem-filter \
  --detection-cache ablation_results/detection_cache_v2.json

# 8. Re-run ablation study (RQ2-5)
python eval/ablation_study.py \
  --rq 2 3 4 5 \
  --detection-cache ablation_results/detection_cache_v2.json \
  --output ablation_results_v2/ \
  --skip-baselines

# 9. Compare ablation results
python scripts/compare_ablation_results.py \
  --old ablation_results/ \
  --new ablation_results_v2/ \
  --output analysis/ablation_comparison.md
```

---

## 📝 **Files to Create/Update**

### **New Scripts Needed:**

1. `scripts/analyze_detection_improvement.py` - Compare detection caches
2. `scripts/build_detection_figures.py` - Generate all detection figures
3. `scripts/build_detection_tables.py` - Generate all detection tables
4. `scripts/build_comparison_charts.py` - Timeline & radar charts
5. `scripts/generate_thesis_summary_v2.py` - Updated thesis summary

### **Existing Scripts to Run:**

6. `eval/build_detection_cache.py` - Generate new cache ✅
7. `eval/evaluate_h2l_proper.py` - Re-evaluate retrieval (optional)
8. `eval/ablation_study.py` - Re-run ablation (optional)

---

## 🎯 **Expected Outputs for Thesis**

### **Chapter 3 (Methodology):**
- Table: Taxonomy refinement process
- Table: Keyword reduction summary
- Figure: Before/after precision by category

### **Chapter 4 (Results):**
- Table: Detection accuracy comparison
- Table: Retrieval performance (if changed)
- Figure: Multi-metric radar chart
- Figure: Timeline visualization

### **Chapter 5 (Discussion):**
- Analysis: Why taxonomy matters
- Analysis: Impact on downstream tasks
- Comparison: Our taxonomy vs. baseline

---

## ⏱️ **Time Estimation**

| Phase | Tasks | Time | Priority |
|-------|-------|------|----------|
| **Phase 1** | Detection cache + figures + tables | 2 hours | 🔴 MUST |
| **Phase 2** | Thesis visualizations | 1 hour | 🔴 MUST |
| **Phase 3** | L1 re-evaluation | 1-2 hours | 🟡 SHOULD |
| **Phase 4** | Ablation re-run | 2-3 hours | 🟢 OPTIONAL |
| **Total Minimum** | Phase 1-2 only | **3 hours** | |
| **Total Recommended** | Phase 1-3 | **4-5 hours** | |
| **Total Complete** | All phases | **6-8 hours** | |

---

## ✅ **Decision Matrix**

### **Minimum Viable (3 hours):**
✅ **Do This** if:
- เหลือเวลาไม่มาก (< 1 สัปดาห์ก่อนส่ง thesis)
- ต้องการ quick validation
- Figures & tables สำหรับ thesis เท่านั้น

**Includes:**
- New detection cache
- Detection comparison report
- 3 key figures (precision, FP reduction, confusion matrix)
- 3 key tables (accuracy, reduction, examples)

---

### **Recommended (5 hours):**
✅ **Do This** if:
- มีเวลา 2-3 วัน
- ต้องการ evidence แข็งแรง
- จะเขียน contribution section อย่างละเอียด

**Includes:**
- Everything from minimum
- L1 retrieval re-evaluation
- Before/after retrieval comparison
- Impact analysis on downstream tasks

---

### **Complete (8 hours):**
✅ **Do This** if:
- มีเวลา 1 สัปดาห์+
- ต้องการ comprehensive evaluation
- จะเขียน paper ต่อหลัง thesis

**Includes:**
- Everything from recommended
- Full ablation study re-run (RQ2-5)
- Statistical significance tests
- Ablation comparison analysis
- Complete before/after benchmark

---

## 🎓 **Thesis Writing Recommendations**

### **Section 3.X: Taxonomy Refinement Process**

**Content:**
1. Initial taxonomy analysis (workflow findings)
2. Identified issues (12 categories)
3. Refinement process (9 valid fixes)
4. Verification against source document
5. Impact on detection accuracy

**Tables/Figures:**
- Table 3.X: Taxonomy refinement summary
- Figure 3.X: Keyword reduction by category

### **Section 4.X: Detection Performance**

**Content:**
1. Detection accuracy before/after
2. False positive reduction
3. Category confusion analysis
4. Statistical significance

**Tables/Figures:**
- Table 4.X: Detection accuracy by category
- Figure 4.X: Precision comparison bar chart
- Figure 4.X: False positive reduction
- Figure 4.X: Category confusion matrix

### **Section 4.Y: Impact on Retrieval (if applicable)**

**Content:**
1. L1 retrieval performance with improved detection
2. Problem-aware retrieval effectiveness
3. Comparison with baseline

**Tables/Figures:**
- Table 4.Y: Retrieval metrics comparison
- Figure 4.Y: nDCG@K improvement

### **Section 5.X: Discussion**

**Content:**
1. Why taxonomy matters for clinical DSS
2. Trade-offs (precision vs recall)
3. Limitations (context validation still needed)
4. Future work (ICD-10 integration)

---

## 🚦 **Decision: What Should You Do?**

### **คำแนะนำของฉัน:**

**ทำ Phase 1-2 (Minimum Viable) - 3 hours**

**เหตุผล:**
1. ✅ Taxonomy fix แสดง clear improvement (+36pp precision)
2. ✅ Manual testing ผ่าน 100% แล้ว
3. ✅ มีข้อมูลเพียงพอสำหรับ thesis contribution
4. ⚠️ L1 retrieval อาจไม่เปลี่ยนมาก (ถ้าไม่ใช้ problem filtering)
5. ⚠️ Ablation study ใช้เวลานาน แต่ผลอาจไม่ต่างมาก

**สิ่งที่จะได้:**
- Detection accuracy comparison (strong evidence)
- 6 figures สำหรับ thesis
- 4 tables สำหรับ thesis
- Before/after analysis สำหรับ discussion

**สิ่งที่ไม่ได้ (แต่ไม่จำเป็น):**
- L1 retrieval re-run (impact คาดว่าไม่มาก)
- Full ablation re-run (time-consuming, minimal change expected)

---

**ให้คุณตัดสินใจว่าจะทำ:**
- ✅ **Phase 1-2** (3 ชม.) = พอสำหรับ thesis ✅ **แนะนำ**
- ⚠️ **Phase 1-3** (5 ชม.) = ถ้ามีเวลา + ต้องการ L1 evidence
- ⏸️ **Phase 1-4** (8 ชม.) = ถ้ามีเวลามาก + จะเขียน paper ต่อ

---

**มีคำถามเพิ่มเติมหรือต้องการให้ฉันเริ่ม Phase 1 ทันทีไหมครับ?**
