# ⚠️ ประกาศ: ผลลัพธ์ชุดเดิมใช้อ้างอิงไม่ได้

**วันที่ตรวจพบ:** 2026-08-28
**สถานะ:** ไฟล์ที่ระบุด้านล่าง **ห้ามนำไปใช้ในวิทยานิพนธ์หรือบทความ**

---

## สาเหตุ

ผลชุดเดิม (`final_l1_l2.jsonl`, `evaluation_results.json` และเอกสารที่อนุมานจาก
ทั้งสองไฟล์นี้) ผลิตโดย `h2l/optimized_pipeline.py` ซึ่งมีข้อบกพร่อง 2 จุดที่
ทำให้ตัวเลขต่ำกว่าความเป็นจริงอย่างมีนัยสำคัญ

### บั๊กที่ 1 — ไม่ได้เรียกใช้ H2L detector ตัวจริง

คลาส `OptimizedL1Detector` ใน `optimized_pipeline.py` เป็นการเขียน keyword
matching ขึ้นมาใหม่ประมาณ 100 บรรทัด **ไม่ใช่** `L1ContextAwareDetector`
(~1,500 บรรทัด) ที่เป็นสาระของงานวิจัย จึงทิ้งกลไกทั้งหมดนี้ไป:

- การตรวจจับการปฏิเสธ (`is_keyword_negated`, `filter_negated_keywords`)
- การกรองบริบทเวลา (`is_temporal_resolved_context`)
- การระบุผู้กระทำ/ผู้ถูกกระทำ (`_extract_actors_from_text`)
- การกรองบริบทเชิงข้อมูล/อาชีพ/บุคคลที่สาม
- การแก้รหัสที่ขัดแย้งกัน (`_resolve_conflicting_codes`)
- Thai word-boundary matching

นอกจากนี้ยังข้าม orchestrator `H2LDetectorV3` ทั้งตัว จึงไม่มี smart L2 gating,
ไม่มี anti-hallucination name enforcement และไม่มี final confidence filter

### บั๊กที่ 2 — ใช้การเทียบรหัสแบบ exact string

`evaluate_l1l2_results.py` เทียบรหัสด้วย `set` ธรรมดา ทำให้การทำนาย `F32.1`
เมื่อเฉลย `F32` ถูกนับเป็น **false positive 1 + false negative 1** ทั้งที่
เป็นรหัสเดียวกันในเชิงลำดับชั้น ICD ฟังก์ชัน `codes_refer_to_same_problem`
ที่มีอยู่แล้วในโครงการไม่ถูกเรียกใช้

### ผลกระทบเชิงตัวเลข (test split, n=101)

| การตั้งค่า | P | R | F1 | FP |
|---|---|---|---|---|
| naive re-impl + exact match (**ที่รายงานไปเดิม**) | 0.174 | 0.476 | **0.255** | **432** |
| REAL H2L L1 + notation-aware (**ที่ถูกต้อง**) | 0.449 | 0.482 | **0.465** | **113** |

การเขียนใหม่แบบง่ายสร้าง false positive มากกว่าตัวจริง **3.8 เท่า**

> หมายเหตุ: ตัวเลข F1 = 0.229 ที่ปรากฏในเอกสารเดิม คำนวณบน **226 เคส
> (train + test รวมกัน)** ซึ่งไม่ควรใช้รายงานผลอยู่แล้ว ค่าบน test split
> ล้วนของการตั้งค่าเดิมคือ 0.255

---

## รายการไฟล์ที่ใช้ไม่ได้

### ข้อมูลผลลัพธ์
- `output/final_l1_l2.jsonl`
- `output/final_l1_only.jsonl`
- `output/final_results_l1_l2.jsonl`
- `output/final_results_l1_only.jsonl`
- `output/optimized_test.jsonl`
- `output/evaluation_results.json`
- `output/statistical_tests.json`
- `output/qualitative_case_studies.json`

### ตารางและรูป
- `output/table1_performance_comparison.csv`
- `output/table2_statistical_tests.csv`
- `output/table3_case_studies.csv`
- `output/latex_tables/*.tex`
- `output/figures/figure1_performance_comparison.*`
- `output/figures/figure2_confusion_matrices.*`
- `output/figures/figure3_precision_recall_dist.*`
- `output/figures/figure4_l2_impact.*`

### เอกสารสรุป
- `output/EVALUATION_ANALYSIS.md`
- `output/FINAL_RESULTS_SUMMARY.md`
- `output/STATISTICAL_SIGNIFICANCE_REPORT.md`
- `output/THESIS_COMPLETE.md`
- `output/THESIS_SUMMARY.md`
- `output/thai_results_summary.md`
- `output/ieee_results_summary.txt`
- `IMPLEMENTATION_SUMMARY.md`
- `NEXT_STEPS.md`
- `FINAL_DECISION.md`

### โค้ดที่เป็นต้นเหตุ
- `h2l/optimized_pipeline.py` (คลาส `OptimizedL1Detector`, `OptimizedL2Detector`)
- `h2l/evaluate_l1l2_results.py`
- `h2l/statistical_tests.py`
- `h2l/generate_ieee_results.py`
- `h2l/run_final_production.py`
- `h2l/qualitative_analysis.py`
- `h2l/enhanced_l2_validation.py`
- `h2l/test_l2_integration.py`, `h2l/test_optimized_l2.py`,
  `h2l/compare_models.py`, `h2l/test_llama_vs_typhoon.py`

---

## ใช้อะไรแทน

| เดิม | ใหม่ |
|---|---|
| `optimized_pipeline.py` | `h2l/run_detection.py` (ห่อ `H2LDetectorV3` ตัวจริง) |
| `evaluate_l1l2_results.py` | `h2l/evaluate.py` |
| การเทียบรหัสแบบ exact | `h2l/metrics.py` (notation-aware, maximum matching) |
| `statistical_tests.py` | `h2l/significance.py` (bootstrap + Wilcoxon + McNemar + Holm) |
| — | `expert_review/` (การตรวจสอบโดยผู้เชี่ยวชาญจริง) |

ผลชุดใหม่อยู่ใน `output/runs/`

---

## ไฟล์เดิมยังไม่ถูกลบ

ทั้งหมดยังอยู่ครบเพื่อการตรวจสอบย้อนหลัง หากต้องการลบ ให้ตัดสินใจเองหลัง
ยืนยันว่าไม่มีส่วนใดถูกอ้างอิงในร่างวิทยานิพนธ์แล้ว
