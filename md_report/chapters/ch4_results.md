# บทที่ 4: ผลการวิจัย

> **สถานะหลักฐาน (ตรวจทาน 5 ธันวาคม 2569; ผลรัน 2–4 ธันวาคม 2569):** เอกสารนี้เป็นบทที่ 4 ฉบับล่าสุดของวิทยานิพนธ์ ผล rerun หลักปรับให้ตรงกับชุดข้อมูลล่าสุดหลัง migrate เคส `ADV_TEMPORAL_ACTOR_001` (`data/expanded_ground_truth.json` 226 เคส, SHA-256 `6fff5a0451a4...`), taxonomy ปัจจุบัน (`data/problem_codes.json` SHA-256 `115882e9d9cf...`), และคลังเอกสาร (`c767a35a7663...`) โดยประกอบด้วยผลรันจริงครบ **12 กลยุทธ์ × 101 เคส (1,212 case-evaluations)** ที่ `top_k = 15` (รวม Control Arm `expand-*`, Top-K Scaling `k = 5/10/15/20`, gold-problem reference, และยืนยัน `generation_integrity = verified_all_generated` 0 fallback), การเปรียบเทียบ L2 8B vs 4B รอบใหม่ (`l2_model_comparison_current.json`), Polarity Gate (`2026-12-04`), RQ1 (`rq1_current` 3 แขน), RQ2–RQ6 (`ablation_current`) และ OAT Sensitivity (`sensitivity_results/`, 4 ธันวาคม 2569)
>
> **ตารางที่ปรับปรุงและสร้างใหม่ครบถ้วน:** ตาราง 4.4 (Polarity), 4.6–4.8 (Retrieval + Control Arms + Doc Scaling + Gold), 4.9–4.10 (L2 Model Comparison), 4.12 (RQ6), 4.13 (RQ1) และ 4.14 (Parameter Sensitivity — เดิมถูกถอนออกเมื่อ ก.ย. 2569 ปัจจุบันรันสร้างใหม่จาก `eval/sensitivity_analysis.py` แล้ว) ตรวจสอบย้อนกลับได้จาก artifacts ใน `evaluation_results/` และ `sensitivity_results/` ทุกตำแหน่ง ส่วนตาราง 4.2 แถว L1 (1)–(2) ยังอ้างอิงผล `l1_variants_evaluation.json` (9 ก.ย. 2569) ซึ่งระบุแหล่งที่มาแยกไว้ชัดเจน
>
> **ตารางที่ยังถูกถอนออก:** ตารางเดิม 4.18–4.21 (พัฒนาการ detector v0–v4 และ McNemar ที่ไม่มีหลักฐานจับคู่รองรับ) รวมทั้งตารางที่ 4.11 (L2 Implicit Discovery — อ้างโมเดล Qwen2.5 ที่ไม่มีในระบบและ 68 เคส) และตารางที่ 4.17 (Adversarial failure examples จากข้อความที่ไม่มีในชุดข้อมูล) ยังคงคำอธิบายการถอนไว้ในตำแหน่งเดิม
>
> **หมายเหตุเชิงความเที่ยงตรงของข้อมูล:** แม้ `ADV_TEMPORAL_ACTOR_001` ได้รับการ migrate แล้ว แต่ยังมี **2 เคสใน test split** (`MENTAL_008` และ `MENTAL_008_PAR_01`) ที่ยังคงรหัส `F91` ให้ Non-Suicidal Self-Injury (ขัดกับ WHO ICD-10 F91 Conduct disorders) รอผู้เชี่ยวชาญ adjudicate และตาราง retrieval ยังอ้างอิง automated corpus qrels (`41b116add167...`) ไม่ใช่ human judgment

บทนี้นำเสนอผลการประเมินระบบ H2L จากการทดลองจริง แบ่งเป็น 4 ส่วนหลัก:
1. **Retrieval Performance** - ค้นหาเอกสารได้ดีขึ้นเท่าไหร่
2. **Safety from Negation** - ปลอดภัยจากคำปฏิเสธหรือไม่
3. **Component Analysis** - แต่ละส่วนมีประโยชน์เท่าไหร่
4. **Human Relevance Judgment** - ผู้เชี่ยวชาญเห็นตรงกันและต่างจาก keyword judge เพียงใด

---

## 4.1 ชุดข้อมูลและกรอบการประเมิน

### 4.1.1 ชุดข้อมูลที่ใช้

**ตารางที่ 4.1: สถิติชุดข้อมูล**

| Split | จำนวนเคส | คำอธิบาย | การใช้งาน |
|:---|---:|:---|:---|
| **Train** | 125 | ปรับ parameters | Development |
| **Test** | 101 | ประเมินผล | Final evaluation |
| **รวม** | 226 | | |

> ชุดทดสอบ 101 เคสมีเคส adversarial 21 เคสรวมอยู่ด้วยแล้ว (ไม่ใช่ split แยก) จำแนกตามความซับซ้อนได้เป็น moderate 42, simple 35, complex 19 และ implicit reasoning 5 เคส
>
> **ที่มา**: [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) นับจากฟิลด์ `split`

### 4.1.3 Master Comparative Results (การเปรียบเทียบสถาปัตยกรรมหลัก $n=101$ Test Cases)

**ตารางที่ 4.2: ผลการประเมินเปรียบเทียบสถาปัตยกรรมตรวจจับปัญหาทางสังคมสงเคราะห์บนชุดทดสอบมาตรฐาน ($n = 101$)**

| สถาปัตยกรรม / แบบจำลอง (Architecture) | Macro-P | Macro-R | Macro-F1 | Micro-F1 | Exact Match | Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **(1) L1 Raw Lexical Baseline** *(No Gate, No L2)* | 19.69% | **62.41%** | 25.48% | 19.90% | 4.95% | 1.8 ms |
| **(2) L1 + Context-Gated Engine** *(Deterministic Only)* | **35.81%** | 57.29% | **38.67%** | 25.79% | 21.78% | **1.7 ms** |
| **(3) H2L Full (L1 + Context-Gated + L2 Typhoon2 8B)** | **40.47%** | 48.73% | **42.45%** | 41.29% | **24.75%** | 25,882.5 ms |
| **(4) H2L Full (L1 + Context-Gated + L2 Gemma3 4B)** | 37.43% | 46.67% | 39.74% | **43.60%** | 16.83% | 14,148.0 ms |

> **ที่มาของตัวเลข**: แถว (1) และ (2) จาก [`evaluation_results/l1_variants_evaluation.json`](../../evaluation_results/l1_variants_evaluation.json) (รัน 9 ก.ย. 2569 ด้วย `python evaluate_l1_variants.py` บนชุดข้อมูลก่อน migrate `ADV_TEMPORAL_ACTOR_001`); แถว (3) และ (4) ปรับปรุงใหม่จาก [`evaluation_results/model_comparison/l2_model_comparison_current.json`](../../evaluation_results/model_comparison/l2_model_comparison_current.json) (รัน 2–3 ธ.ค. 2569, `test_cases = 101`, `GT SHA-256 6fff5a0451a4...`, `taxonomy SHA-256 115882e9d9cf...`) ฟิลด์ `aggregates[model].all_cases` และ `latency_ms.median_l2`
>
> ⚠️ **แก้ไขค่า Exact Match ที่รายงานผิด (9 กันยายน 2569)**: ค่าเดิมของแถว (1) และ (2) คือ **9.9%** และ **22.8%** ซึ่งเป็น **ค่าที่ฮาร์ดโค้ดไว้ในสคริปต์** ([`summarize_thesis_master_results.py`](../../summarize_thesis_master_results.py) เขียนค่า `0.099` และ `0.228` ไว้ตรง ๆ) ไม่ได้อ่านจาก artifact ใด เพราะ [`evaluate_l1_variants.py`](../../evaluate_l1_variants.py) **ไม่ได้คำนวณ exact match เลย** เมื่อเพิ่มการคำนวณด้วยนิยามเดียวกับที่ใช้ในแถว (3) และ (4) (คือ `fp = 0` และ `fn = 0`) ได้ค่าจริงคือ **4.95% (5 จาก 101 เคส)** และ **21.78% (22 จาก 101 เคส)** — ค่าเดิมของแถว (1) สูงกว่าความจริงประมาณ **สองเท่า**
>
> ค่าที่เหลือทุกตัว (Macro-P, Macro-R, Macro-F1, Micro-F1) ตรวจสอบแล้วว่า**ตรงกับ artifact ทุกตำแหน่งทศนิยม** จึงไม่มีการเปลี่ยนแปลง ค่า Latency ปรับตามการรันใหม่ (1.8 / 1.7 ms) ซึ่งอยู่ในระดับเดียวกับที่รายงานเดิม (2.6 / 1.9 ms) — ค่านี้ขึ้นกับภาระของเครื่องขณะรัน จึงไม่ควรอ่านเป็นค่าที่ทำซ้ำได้แบบตรงตัว
>
> **ข้อควรทราบเรื่องนิยาม Macro-Precision**: เมื่อระบบไม่ตรวจพบปัญหาใดเลยในเคสหนึ่ง ค่า precision ของเคสนั้นไม่มีนิยาม สคริปต์กำหนดให้เป็น 1.0 เมื่อ gold ก็ว่างเช่นกัน ซึ่งเป็นการให้คะแนนเต็มแก่การ "เงียบ" ในเคส true negative หากคำนวณเฉพาะเคสที่ precision มีนิยาม ค่าจะเป็น **18.16%** สำหรับแถว (1) (จาก 93 เคส) และ **32.34%** สำหรับแถว (2) (จาก 84 เคส) ทั้งสองค่าถูกบันทึกไว้ใน artifact ฟิลด์ `macro_precision_defined_only` แล้ว ตัวเลขในตารางใช้นิยามเดิมเพื่อให้เทียบกับแถว (3) และ (4) ที่ใช้นิยามเดียวกันได้

---

### 4.1.4 Gate Engine Ablation Analysis (ผลตรวจนับเชิงประวัติ)

ผลตรวจนับเดิมก่อน rerun เดือนธันวาคม จากผู้สมัครรหัสปัญหา 839 รายการในชุดทดสอบ **Gate Engine สามารถกรองสัญญาณรบกวนออกได้ 305 รายการ (36.35% Filter Rate)**:

| ลำดับ | กลไก Gate (Gating Mechanism) | จำนวนตัดออก (Triggers) | สัดส่วน (%) |
| :---: | :--- | :---: | :---: |
| 1 | **$G_{\text{actor}}$ (Actor-Target & Role Boundary)** | 141 | 46.2% |
| 2 | **$G_{\text{spec}}$ (Taxonomic Specificity & Redundancy)** | 87 | 28.5% |
| 3 | **$G_{\text{neg}}$ (Polarity & Negation)** | 33 | 10.8% |
| 4 | **$G_{\text{temp}}$ (Temporal Past-Resolved)** | 19 | 6.2% |
| 5 | **$G_{\text{other}}$ (Clinical Threshold & Impact)** | 16 | 5.2% |
| 6 | **$G_{\text{coev}}$ (Co-evidence & Suffix Protection)** | 9 | 3.0% |

---

### 4.1.5 Generalization Analysis: Train vs. Test Split (snapshot เดิม)

> ตารางนี้คงผล L1 snapshot เดิมไว้เพื่ออธิบายพัฒนาการ ไม่ใช่การรัน L1 ปัจจุบันคู่กับผล L2 เดือนธันวาคม และไม่ใช้ยืนยันความต่างเชิงสถิติระหว่าง revision

**ตารางที่ 4.2ข: การเปรียบเทียบประสิทธิภาพระหว่างชุดฝึกสอนและชุดทดสอบ (Generalization Verification)**

| แบบจำลอง (Model Setup) | ชุดข้อมูล (Split) | Macro-P | Macro-R | Macro-F1 | False Positives (FPs) | อัตราการลด FP |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **L1 Raw Baseline** | Train ($n=125$) | 23.99% | 44.36% | 27.81% | 1,033 | Baseline |
| **L1 Context-Gated Engine** | Train ($n=125$) | **29.16%** | 40.91% | **30.58%** | **650** | **ลดลง -37.1%** |
| **L1 Raw Baseline** | Test ($n=101$) | 19.69% | 62.41% | 25.48% | 728 | Baseline |
| **L1 Context-Gated Engine** | Test ($n=101$) | **35.81%** | 57.29% | **38.67%** | **440** | **ลดลง -39.6%** |

---

### 4.1.6 การเปรียบเทียบกับวรรณกรรมระดับนานาชาติตามมาตรฐาน IEEE (Benchmarking against International Literature in Extreme Multi-Label Clinical NLP)

ในงานวิจัยระดับนานาชาติกลุ่ม **Extreme Multi-Label Clinical Classification (XMLC)** การรายงานประสิทธิภาพต้องระบุขนาดพื้นที่ป้ายกำกับและการกระจายตัวของรหัสควบคู่กันเสมอ เนื่องจากค่า Macro-F1 ขึ้นกับ long-tail ของรหัสอย่างมาก หัวข้อนี้จึงวางผล **Macro-F1 = 38.67%** และ **Exact Match = 21.78%** ของงานนี้ไว้ในบริบทของวรรณกรรม โดยระบุขอบเขตการเทียบเคียงอย่างชัดเจน 3 ประการ:

1. **ความท้าทายของพื้นที่การทำนาย (Extreme Multi-Label Space):**
   การทำนายปัญหาสังคมครอบคลุม 202 รหัสย่อย โดยชุดทดสอบมีปัญหาซ้อนทับเฉลี่ย 1.89 รหัสต่อเคส (median 2, สูงสุด 5) หากเป็นการสุ่มเดาเซตรหัสให้ตรงทั้งชุด (Random Exact-Match Baseline) ความน่าจะเป็นจะเท่ากับ $1/\binom{202}{2} \approx 4.9\times10^{-5}$ สำหรับเคส 2 รหัส และ $1/\binom{202}{3} \approx 7.4\times10^{-7}$ สำหรับเคส 3 รหัส กล่าวคือต่ำกว่า $0.005\%$

2. **การเปรียบเทียบกับแบบจำลองระดับโลกบนชุดข้อมูลทางการแพทย์ (MIMIC-III ICD Coding Benchmark):**
   เมื่อเทียบเคียงกับวรรณกรรมด้านการทำนายรหัสโรคทางคลินิกจากบันทึกข้อความเสรี (MIMIC-III) ตัวเลข Macro-F1 ที่รายงานไว้จริงบนชุด **MIMIC-III-full** (ทุกรหัส ~8,900 รหัส) และ **MIMIC-III-50** (50 รหัสที่พบบ่อยที่สุด) แตกต่างกันมาก:

   | แบบจำลอง | MIMIC-III-full Macro-F1 | MIMIC-III-full Micro-F1 | MIMIC-III-50 Macro-F1 | MIMIC-III-50 Micro-F1 |
   | :--- | :---: | :---: | :---: | :---: |
   | CAML (Mullenbach et al., 2018) | 8.8% | 53.9% | 53.2% | 61.4% |
   | MultiResCNN (Li & Yu, 2020) | 8.5% | 55.2% | 60.6% | 67.0% |
   | EffectiveCAN, multi-layer attention (Liu et al., 2021) | 10.5% | 58.1% | 66.8% | 71.7% |
   | EffectiveCAN, sum-pooling attention (Liu et al., 2021) | 10.6% | 58.9% | 64.4% | 70.2% |

   **ข้อจำกัดของการเทียบเคียงนี้**: ตัวเลขข้างต้นมาจาก Table 3 และ Table 4 ของ Liu et al. (2021) โดยตรง และ **ไม่สามารถนำมาเทียบกับ Macro-F1 = 38.67% ของงานนี้ได้อย่างตรงไปตรงมา** เพราะต่างกันทั้งภาษา (อังกฤษ vs. ไทย), ขนาดพื้นที่ป้าย (~8,900 หรือ 50 รหัส vs. 202 รหัส), ขนาดชุดทดสอบ (หลักพันเคส vs. 101 เคส) และนิยามงาน (ICD billing code vs. รหัสปัญหาสังคมสงเคราะห์) ตัวเลขในตารางจึงทำหน้าที่เป็น **บริบทอ้างอิงถึงความยากของงาน XMLC ทางคลินิก** ไม่ใช่การอ้างว่างานนี้เหนือกว่าแบบจำลองเหล่านั้น

   ข้อสังเกตเชิงระเบียบวิธีที่ใช้ได้จริงคือ Macro-F1 บน MIMIC-III-full อยู่ในช่วง 8.5–10.6% เท่านั้น เพราะพื้นที่ป้ายมี long-tail รุนแรง สะท้อนว่าค่า Macro-F1 ในงาน XMLC ทางคลินิกโดยธรรมชาติต่ำกว่างานจำแนกประเภททั่วไปอย่างมีนัยสำคัญ และการตีความ Macro-F1 = 38.67% บนพื้นที่ 202 รหัสจึงต้องพิจารณาร่วมกับขนาดพื้นที่ป้ายและการกระจายตัวของรหัสในชุดทดสอบเสมอ

3. **ความหมายของ Exact Match = 21.78% (Interpreting Exact Match):**
   ค่า Exact Match หมายถึง "ระบบต้องทำนายรหัสปัญหาในเคสนั้นถูกต้องครบทุกรหัส โดยไม่มีรหัสขาดหรือรหัสเกินแม้แต่รหัสเดียว" เมื่อพิจารณาว่าชุดทดสอบมีเฉลี่ย 1.89 รหัสต่อเคสบนพื้นที่ 202 รหัส และโอกาสสุ่มถูกทั้งเซตอยู่ในระดับ $10^{-5}$ ถึง $10^{-7}$ (ข้อ 1) ค่า 21.78% จึงสูงกว่าระดับสุ่มอย่างมาก งานวิจัยวัด Inter-Annotator Agreement แล้วในงานประเมินความเกี่ยวข้องของเอกสาร โดยได้ Fleiss' κ = 0.5089 (ดูหัวข้อ 4.8) อย่างไรก็ตาม การประเมินนี้ตัดสินความเกี่ยวข้องของเอกสาร ไม่ใช่ความถูกต้องของรหัสปัญหา จึงยังไม่ใช่ human ceiling สำหรับ Exact Match หรือ Macro-F1

> **ที่มาของตัวเลขวรรณกรรม**: Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). *Effective Convolutional Attention Network for Multi-label Clinical Document Classification.* EMNLP 2021, หน้า 5941–5953, Table 3 (MIMIC-III-full) และ Table 4 (MIMIC-III-50) — ค่า CAML และ MultiResCNN เป็นตัวเลขที่ Liu et al. รายงานไว้ในตารางเปรียบเทียบเดียวกัน

---

**ลักษณะของข้อมูล**:
- **แหล่งที่มา**: metadata เดิมระบุเคสต้นฉบับ 92 เคสและมีการเพิ่มเคสจนรวม 226 เคสภายหลัง ตัวเลขย่อยใน metadata จึงไม่ใช่ยอดนับปัจจุบันทั้งหมด เมื่อนับตาม `augmentation_type()` ใน `scripts/ground_truth_audit.py` ได้ original/no-tag 105, paraphrase 44, complexity escalation 10, complexity reduction 10, adversarial 21 และ polarity 36 รวม 226 เคส; original/no-tag ไม่ใช่หลักฐานว่าเป็นบันทึกภาคสนามทั้งหมด
- **ความยาว**: 13–399 อักขระต่อเคส (median 206) หรือ 2–92 คำหลังตัดคำด้วย PyThaiNLP newmm (median 44.5); test split สั้นกว่าโดยเฉลี่ย (median 146 อักขระ / 29 คำ) เพราะบรรจุเคส `TINY_*` และ `SHORT_*` ที่ออกแบบมาทดสอบ Length Gate
- **ปัญหาต่อเคส**: 0–6 รหัส (median 2, mean 2.55 ทั้งชุด 226 เคส; test split mean 1.90) แจกแจงเป็น 0 รหัส 20 เคส, 1 รหัส 38 เคส, 2 รหัส 58 เคส, 3 รหัส 55 เคส, 4 รหัส 28 เคส, 5 รหัส 17 เคส และ 6 รหัส 10 เคส — เคสที่มี 0 รหัสคือกลุ่ม `SIM_*` (complexity reduction) และเคส negation ที่เป็น true negative (ส่วน `ADV_TEMPORAL_ACTOR_001` ได้รับการ migrate เพิ่ม `0206` แล้วจึงลดจำนวนเคส 0 รหัสจาก 21 เหลือ 20 เคส)
- **Taxonomy**: 202 รหัส จัดกลุ่มตามฟิลด์ `category` ได้ 34 กลุ่ม (แบ่งตาม code_type เป็น ICD 98 รหัส และ SOCIAL 104 รหัส) โดย ground truth ใช้จริง 133 รหัสจาก 202 รหัส

**ตัวอย่างเคส**:
```
Case ID: CHILD_004  (split: test, complexity: moderate)
Text: "เด็กชายอายุ 12 ปี ป.6 เข้ารับการรักษาจากอาการท้องเสียรุนแรง
       ตรวจพบว่าได้รับการทารุณกรรมจากบิดาเลี้ยง มีรอยช้ำที่แขนและหลังหลายจุด
       เด็กบอกว่าถูกตีบ่อยครั้งเพราะไม่ทำการบ้าน มารดาทำงานเป็นพนักงาน
       บริษัทเอกชน กลับบ้านดึก ไม่ทราบเรื่องการทารุณกรรม บิดาเลี้ยงมีประวัติ
       ดื่มสุรา เด็กกลัวกลับบ้านและขอให้อยู่โรงพยาบาล"

Gold Standard Labels:
  - T74.1 (ICD, severity 4):    ถูกทำร้ายร่างกาย
  - 0201  (SOCIAL, severity 4): ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก)
  - 1601  (SOCIAL, severity 2): การใช้สุราและแอลกอฮอล์
```

> **ที่มาของตัวเลข**: คำนวณตรงจาก [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) (SHA-256 `6fff5a0451a4...`) และ [`data/problem_codes.json`](../../data/problem_codes.json) (SHA-256 `115882e9d9cf...`)

### 4.1.7 Baseline Systems

**ตารางที่ 4.2ค: Baseline Systems ที่ใช้เปรียบเทียบ**

| Baseline | วิธีการ | Implementation | Characteristics |
|:---|:---|:---|:---|
| **BM25** | Keyword matching | `rank_bm25.BM25Okapi` + PyThaiNLP newmm tokenizer | เร็ว, ตรงตัว |
| **Dense (Naive RAG)** | Embedding similarity | `intfloat/multilingual-e5-base` (768 dims) + LanceDB | เข้าใจความหมาย, ช้ากว่า |
| **HyDE** | Hypothetical doc | Typhoon2 8B (สร้างเอกสารสมมติ) + e5-base | ต้องเรียก LLM ต่อ query; ผลขึ้นกับ prompt และคลัง |
| **Hybrid (basic)** | BM25 + Dense + RRF + Reranker | Combined + `BAAI/bge-reranker-v2-m3` | สมดุล |

> **ที่มา**: [`h2l/retriever.py:161`](../../h2l/retriever.py#L161) (ThaiBM25), [`h2l/config.py:95-96`](../../h2l/config.py#L95-L96) (embedder และ reranker), [`eval/baselines.py:169`](../../eval/baselines.py#L169) (HyDE) — ระบบไม่ได้ใช้ Elasticsearch หรือ BGE-M3 เป็น embedder

> รวม 12 กลยุทธ์: baseline 4 แบบ, H2L 4 แบบ และ expansion controls 4 แบบ การรันแต่ละการตั้งค่ามี 1,212 case-evaluations; ทั้ง 5 การตั้งค่ารวม 6,060 case-evaluations จากเคสเดิม 101 เคส ไม่ใช่ตัวอย่างอิสระ 6,060 เคส

### 4.1.8 Evaluation Metrics

**Retrieval Quality**:
- **nDCG@K**: วัดคุณภาพการจัดอันดับ (0-1, สูง = ดี)
- **MAP**: วัด precision เฉลี่ย (0-1, สูง = ดี)
- **MRR**: วัดอันดับแรกที่เจอเอกสารที่ดี (0-1, สูง = ดี)

**Safety Metrics**:
- **Accuracy**: ถูกต้องทั้งหมด (%)
- **NDR** (Negation Detection Rate): จับคำปฏิเสธได้ (%)
- **FPR** (False Positive Rate): ระบุว่าเป็นการปฏิเสธผิดบนเคส affirmative (%, ต่ำ = ดี)
- **F1**: สมดุลระหว่าง precision และ recall (0-1, สูง = ดี)

---

## 4.2 ผลการประเมิน Polarity Gate (Safety from Negation)

### 4.2.1 ชุดทดสอบ Polarity

**ตารางที่ 4.3: องค์ประกอบของชุดทดสอบ**

| ประเภท | จำนวน | คำอธิบาย | ตัวอย่าง |
|:---|---:|:---|:---|
| **Affirmative** | 83 | ยืนยันมีปัญหา หรือไม่ระบุการปฏิเสธ | "บิดาดื่มสุรา" |
| **Negated** | 18 | ปฏิเสธปัญหา | "ไม่ได้ดื่มสุรา" |
| **รวม** | 101 | ทั้ง test split | |

> **ที่มา**: [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) กรอง `split = test` แล้วนับตามฟิลด์ `is_negated` (62 เคสระบุ `false`, 21 เคสไม่ระบุค่า ซึ่ง evaluator นับรวมเป็นกลุ่ม affirmative)

### 4.2.2 ผลการทดลอง

**ตารางที่ 4.4: Polarity Gate Performance ($n = 101$ เคส: 83 affirmative, 18 negated)**

| Configuration | Accuracy | NDR | FPR | Precision | F1 |
|:---|---:|---:|---:|---:|---:|
| **No Gate** (G_neg ปิด) | 82.18% | 0.00% | 0.00% | — | — |
| **With Polarity Gate** (G_neg เปิด) | **88.12%** | **55.56%** | 4.82% | 0.714 | **0.625** |
| **Change** | **+5.94 จุดร้อยละ** | **+55.56 จุดร้อยละ** | +4.82 จุดร้อยละ | — | — |

**การอ่านผลลัพธ์**:

✅ **ข้อดี**:
- **Accuracy เพิ่ม 5.94 จุดร้อยละ**: จาก 82.18% → 88.12% เมื่อเปิด G_neg
- **NDR = 55.56%**: จับเคสปฏิเสธได้ 10 จาก 18 เคส ขณะที่ baseline จับได้ 0 เคส (โดยนิยาม เพราะ G_neg = 1.0 ทุกเคส)
- **FPR ต่ำ 4.82%**: เข้าใจผิดว่าเป็นการปฏิเสธเพียง 4 จาก 83 เคส affirmative

⚠️ **Trade-off**:
- **ยังพลาดเคสปฏิเสธบางส่วน**: เคสปฏิเสธ 8 จาก 18 ยังหลุด gate ทั้งหมดเป็นรูปแบบ **partial negation** คือปฏิเสธปัญหาชุดหนึ่งแต่ยืนยันปัญหาอีกชุดในข้อความเดียวกัน (รายละเอียดในตารางที่ 4.5) การแยกแยะว่าการปฏิเสธครอบคลุมรหัสใดต้องอาศัย L2
- baseline ไม่มีค่า Precision/F1 เพราะไม่ตรวจจับการปฏิเสธเลย ตัวส่วนของสูตรจึงเป็นศูนย์

> **ที่มาของตัวเลข**: [`evaluation_results/polarity_gate_ablation_20261204.json`](../../evaluation_results/polarity_gate_ablation_20261204.json) (รัน 4 ธ.ค. 2569 บน test split 101 เคส หลัง migrate `ADV_TEMPORAL_ACTOR_001` ด้วย `GT SHA-256 6fff5a0451a4...`, `taxonomy SHA-256 115882e9d9cf...`, `h2l/core.py SHA-256 f389a2154d80...` และ `evaluator SHA-256 d0d3cc7d9529...`) นอกจากนี้บนกลุ่ม `adversarial_test` (`n = 21`) gate ให้ `target_preservation_rate = 95.24%` (20/21), `false_trigger_contextual_suppression_rate = 20.00%` (4/20) และ `joint_pass_rate = 15.00%` (3/20) เทียบกับ `no_gate` ที่ยับยั้งรหัสลวง `0.00%` (0/20)
>
> **คำสั่งสร้างซ้ำ**: `python eval/evaluate_sentence_polarity.py --gate-ablation`
>
> ⚠️ **บันทึกการแก้ไข provenance (9 กันยายน 2569)**: ตารางนี้เคยอ้าง artifact ฉบับ `20260906` ซึ่งมีปัญหาสองข้อ คือ (ก) บันทึก `h2l_core_sha256 = 77c21e600679...` ซึ่งเป็นค่าที่**ไม่ปรากฏใน commit ใดของคลังโค้ดเลย** จึงตรวจย้อนกลับไปยังเวอร์ชันโค้ดที่ใช้รันไม่ได้ และ (ข) **ไม่มีสคริปต์ใดในคลังโค้ดที่สร้างไฟล์นั้นได้** — ความสามารถรันสองแขนมีอยู่ในโค้ดแล้ว (`evaluate_sentence_polarity` ปิด gate เมื่อ `model_type` มีคำว่า "Baseline") แต่ไม่มีทางเรียกใช้จากบรรทัดคำสั่ง จึงเพิ่ม flag `--gate-ablation` และรันสร้างใหม่ **ค่าทุกตัวตรงกับฉบับเดิมทุกตำแหน่งทศนิยม** (Accuracy 0.8217821782... → 0.8811881188..., NDR 0.0 → 0.5555555556, FPR 0.0481927711, Precision 0.7142857143, F1 0.6250000000) ยืนยันว่าตัวเลขที่รายงานไว้ถูกต้อง เพียงแต่เดิมสร้างซ้ำไม่ได้

**คำอธิบาย**: Polarity gate ยกระดับ accuracy จาก 82.18% เป็น 88.12% และทำให้ระบบตรวจจับการปฏิเสธได้ 55.56% จากที่ baseline ตรวจไม่ได้เลย โดยแลกกับ FPR 4.82% จึงควรรายงานผลสองด้านนี้ร่วมกันและยังต้องมี human review

**ตารางที่ 4.4ข: Polarity แยกตาม length_category ที่บันทึกไว้ในข้อมูล**

| length_category | Affirmative | Negated | NDR | FPR |
|:---|---:|---:|---:|---:|
| unknown | 57 | 0 | 0.0000 | 0.0351 |
| short | 11 | 6 | 1.0000 | 0.0000 |
| medium | 6 | 6 | 0.3333 | 0.3333 |
| long | 6 | 6 | 0.3333 | 0.0000 |
| tiny | 3 | 0 | 0.0000 | 0.0000 |

ค่า unknown หมายถึงไม่ระบุ length_category ในข้อมูล ไม่ใช่ข้อความยาวศูนย์ ตัวหารของแต่ละแถวต้องอ่านแยกกัน โดย NDR ของกลุ่มที่ไม่มีเคส negated ถูกเก็บเป็นศูนย์ตาม evaluator และไม่ใช่ความสามารถตรวจปฏิเสธของกลุ่มนั้น

False positives ของ gate มี 4 เคส: `NCD_004`, `NEG_ML_POS`, `NEG_MM_POS_V2`, `ADV_011` ซึ่งเป็นการลดคะแนนผิดบนเคส affirmative ไม่ใช่อัตราตรวจพบรหัสปัญหาผิดของ detector ทั้งระบบ

### 4.2.3 กรณีตัวอย่างที่ Polarity Gate แก้ได้

**Case 1: Negation Detection**
```
Input: "แม่บอกว่าลูกไม่ได้ทำร้ายตัวเอง"

ไม่มี Gate:
  - จับ keyword "ทำร้ายตัวเอง" → ระบุว่ามีปัญหา
  - False Positive ✗

มี Gate:
  - ตรวจคำปฏิเสธในหน้าต่างบริบทของ keyword
  - ลดค่า `G_neg` แบบต่อเนื่อง และส่ง candidate ไปตามเกณฑ์ confidence
  - ไม่รายงานเป็น positive problem เมื่อหลักฐานถูกปฏิเสธทั้งหมด ✓
```

**Case 2: Too Short Sentence**
```
Input: "ทำร้าย" (1 คำ)

ไม่มี Gate:
  - มี keyword → ระบุว่ามีปัญหา
  - False Positive (ไม่รู้บริบท) ✗

มี Gate:
  - ประเมินความยาวอักขระและบริบทของข้อความแบบต่อเนื่อง
  - ตรวจ subject/actor ก่อนรวมค่า polarity gate
  - ส่งผลที่ลดน้ำหนักแล้วเข้าสู่เกณฑ์คัดกรอง ไม่ใช้ค่าปรับคงที่ตามจำนวนคำ
  - ไม่รายงานเมื่อหลักฐานไม่เพียงพอ ✓
```

### 4.2.4 Error Analysis

**ตารางที่ 4.5: เคสปฏิเสธที่ Gate ตรวจไม่พบ (8 จาก 18 เคส)**

| Case ID | Length / Severity | ลักษณะข้อความ |
|:---|:---|:---|
| NEG_MM_NEG | medium / medium | ปฏิเสธความรุนแรงในคู่สมรส แต่ระบุปัญหาลูกไม่สนใจเรียนต่อท้าย |
| NEG_ML_NEG | medium / low | ปฏิเสธชุดปัญหาหนึ่ง แล้วตามด้วยปัญหาจริงอีกประเด็น |
| NEG_LM_NEG | long / medium | ข้อความยาว มีทั้งส่วนปฏิเสธและส่วนยืนยันปัญหา |
| NEG_LL_NEG | long / low | ปฏิเสธการอยู่คนเดียว/ขาดผู้ดูแล แต่ยืนยันปัญหาสุขภาพ |
| NEG_MH_NEG_V2 | medium / high | ปฏิเสธการถูกล่วงละเมิด แต่ยืนยันปัญหาเศรษฐกิจของมารดา |
| NEG_ML_NEG_V2 | medium / low | รูปแบบเดียวกัน: ปฏิเสธบางรหัส คงบางรหัส |
| NEG_LH_NEG_V2 | long / high | ปฏิเสธยาเสพติดและความรุนแรง แต่ยืนยันปัญหาค่าเล่าเรียน |
| NEG_LM_NEG_V2 | long / medium | ข้อความยาวผสมการปฏิเสธกับปัญหาที่ยังคงอยู่ |

**บทเรียน**:
- ทั้ง 8 เคสมีค่า $G_{neg} = 1.00$ เพราะเป็น **เคสปฏิเสธบางส่วน** (partial negation) ข้อความปฏิเสธปัญหาชุดหนึ่งแต่ยืนยันปัญหาอีกชุดในประโยคเดียวกัน gate ที่ทำงานระดับ query จึงไม่ลดคะแนน เนื่องจากยังพบปัญหาที่ไม่ถูกปฏิเสธอยู่
- ข้อจำกัดนี้เป็นเชิงโครงสร้างของ gate ระดับประโยค การแยกแยะว่าการปฏิเสธครอบคลุมรหัสใดต้องอาศัย L2 ที่วิเคราะห์ actor-action-target ต่อรหัส
- เคสที่ gate จับได้ 10 เคสเป็นเคสที่การปฏิเสธครอบคลุมปัญหาหลักทั้งหมดของข้อความ

> **ที่มาของตัวเลข**: [`evaluation_results/sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json) ฟิลด์ `per_case` กรองด้วย `is_negated = true` และ `negation_detected = false`

---

## 4.3 ผลการประเมินการค้นคืนเอกสาร (Retrieval Performance)

> **สถานะหลักฐาน**: อันดับเอกสารและคะแนนทุกค่ามาจากการรันประเมินจริงครบ **12 กลยุทธ์ × 101 เคส (1,212 case-evaluations)** ที่ `top_k = 15` (`problem_source = detected`) เมื่อวันที่ 3 ธันวาคม 2569 รวม Control Arm แบบขยายคำค้นอย่างเดียว (`expand-*`) เพื่อแยกผลของการขยายคำค้นออกจากการให้คะแนนแบบ H2L พร้อมรันเสริมระดับ `top_k = 5, 10, 20` และ `problem_source = gold` ที่ `top_k = 15` ใช้ automated corpus qrels ชุดเดียวกัน (`896` chunks, `992` คู่เกี่ยวข้อง, `18` เคสไม่มี qrels บวก) การประเมินนี้ **ไม่ใช่ human judgment** และยังมีข้อจำกัดจากการใช้ keyword matching ของ taxonomy

### 4.3.1 ผลลัพธ์เทียบคู่ Baseline และ Control Arm (`expand-*`)

**ตารางที่ 4.6: Retrieval Performance — Baseline vs. Expansion Control vs. H2L (n = 101 เคส, top_k = 15, detected)**

| System | nDCG@5 | nDCG@10 | nDCG@15 | MAP | MRR | P@15 | R@15 |
|:---|---:|---:|---:|---:|---:|---:|---:|
| `bm25_only` | 0.1261 | 0.1380 | 0.1546 | 0.0611 | 0.2606 | 0.1089 | 0.1690 |
| `expand-bm25` | 0.2105 | 0.2381 | 0.2650 | 0.1300 | 0.3469 | 0.1703 | 0.2915 |
| **`h2l-bm25`** | **0.2438** | **0.2738** | **0.2878** | **0.1508** | **0.3968** | 0.1703 | 0.2915 |
| *Δ (h2l vs baseline)* | *+93.3%* ✓ | *+98.4%* ✓ | *+86.1%* | *+146.9%* ✓ | *+52.3%* ✓ | — | — |
| | | | | | | | |
| `naive_rag` (Dense) | 0.0975 | 0.1189 | 0.1331 | 0.0622 | 0.2539 | 0.1050 | 0.1632 |
| `expand-naive_rag` | 0.1135 | 0.1276 | 0.1402 | 0.0613 | 0.2576 | 0.1116 | 0.1686 |
| **`h2l-naive_rag`** | **0.1388** | **0.1545** | **0.1563** | **0.0763** | **0.2937** | 0.1116 | 0.1686 |
| *Δ (h2l vs baseline)* | *+42.4%* ✓ | *+30.0%* ✓ | *+17.4%* | *+22.8%* ✓ | *+15.7%* ✗ | — | — |
| | | | | | | | |
| `hyde` | 0.0124 | 0.0206 | 0.0208 | 0.0086 | 0.0302 | 0.0172 | 0.0349 |
| `expand-hyde` | 0.0064 | 0.0115 | 0.0127 | 0.0052 | 0.0164 | 0.0099 | 0.0277 |
| `h2l-hyde` | 0.0118 | 0.0127 | 0.0143 | 0.0073 | 0.0161 | 0.0099 | 0.0277 |
| *Δ (h2l vs baseline)* | *−4.5%* ✗ | *−38.2%* ✗ | *−31.4%* | *−15.9%* ✗ | *−46.5%* ✗ | — | — |
| | | | | | | | |
| `basic` (Hybrid + Rerank) | 0.1841 | 0.1978 | 0.2113 | 0.1122 | 0.3614 | 0.1498 | 0.2251 |
| `expand-hybrid` | 0.2636 | 0.2912 | **0.3103** | **0.1717** | **0.4495** | **0.1894** | **0.3179** |
| **`h2l-hybrid`** | **0.2636** | **0.2917** | **0.3103** | **0.1717** | **0.4495** | **0.1894** | **0.3179** |
| *Δ (h2l vs baseline)* | *+43.2%* ✓ | *+47.4%* ✓ | *+46.9%* | *+53.0%* ✓ | *+24.4%* ✓ | — | — |

> เครื่องหมาย ✓ / ✗ หมายถึงผลการทดสอบนัยสำคัญระหว่าง `baseline` กับ `h2l-*` หลังปรับ Holm ในตารางที่ 4.7 (✗ = ไม่มีนัยสำคัญ) นอกจากนี้ใน 8 แถวที่กรองหมวดแล้วแคบลงจริง (เช่น `ADV_004`, `IMPLICIT_0372C0`, `ADV_005`, `NEG_*`) กลยุทธ์คืนเอกสารจริง 5–6 ชิ้นตามคลังที่ผ่านเกณฑ์โดยไม่เติมจำลองให้ครบ 15

**ตารางที่ 4.6ข: Top-K Scaling (`k = 5, 10, 15, 20`) และ gold-problem reference `problem_source = gold` (`k = 15`)**

| การตั้งค่า | `basic` nDCG@K | `h2l-hybrid` nDCG@K | `expand-hybrid` nDCG@K | `basic` MAP | `h2l-hybrid` MAP | `h2l-bm25` nDCG@K / MAP |
|:---|---:|---:|---:|---:|---:|---:|
| `detected`, Top-5 | 0.1841 | **0.2636** | 0.2636 | 0.0795 | **0.1189** | 0.2242 / 0.1000 |
| `detected`, Top-10 | 0.1978 | **0.2912** | 0.2912 | 0.1017 | **0.1537** | 0.2581 / 0.1320 |
| **`detected`, Top-15 (หลัก)** | 0.2113 | **0.3103** | 0.3103 | 0.1122 | **0.1717** | 0.2878 / 0.1508 |
| `detected`, Top-20 | 0.2210 | **0.3309** | 0.3309 | 0.1179 | **0.1837** | 0.3111 / 0.1650 |
| **`gold` reference, Top-15** | 0.2113 | **0.3935** | 0.3933 | 0.1122 | **0.2450** | **0.4335 / 0.2860** |

> ⚠️ **ข้อจำกัดเชิงโครงสร้างของตัวชี้วัดในตารางนี้ — ต้องอ่านก่อนตีความตัวเลข**
>
> **1. ใช้ automated corpus qrels เดียวกันทั้ง 12 กลยุทธ์** — ใช้ [`evaluation_results/automated_corpus_qrels_current.json`](../../evaluation_results/automated_corpus_qrels_current.json) ซึ่งตัดสินทุก query กับเอกสารทั้ง 896 chunks (`992` คู่เกี่ยวข้อง, `18` เคสไม่มี qrels บวก) ตัวหารจึงเท่ากันทุกแขน แต่ qrels นี้เป็น **automated keyword matching ไม่ใช่ human judgment**
>
> **2. ความเสี่ยง circularity กับการขยายคำค้นด้วย taxonomy** — `judge_relevance()` จับคู่คำสำคัญจาก taxonomy ขณะที่ [`h2l/core.py`](../../h2l/core.py) `expand_query_with_problems()` เติมคำจาก taxonomy ชุดเดียวกันลงในคำค้น ตัวอย่างที่ตรวจสอบได้จริง:
>
> ```
> คำค้นหลังขยาย    : "... ไม่มีเงิน  ไม่มีรายได้/รายได้ไม่เพียงพอ  รายได้  เงิน  ยากจน"
> คีย์เวิร์ดของ judge : [..., "ไม่มีรายได้/รายได้ไม่เพียงพอ", ..., "ยากจน", "ไม่มีเงิน", ...]
> ```
>
> **3. ผลจาก Control Arm (`expand-*`) แยกผลของ Expansion ออกจาก H2L Scoring ชัดเจนแล้ว** — ตารางที่ 4.6 แสดงหลักฐานสำคัญสองด้าน:
> - **สาย Hybrid (`basic → expand-hybrid → h2l-hybrid`)**: `expand-hybrid` ทำได้ `nDCG@15 = 0.3103`, `MAP = 0.1717`, `MRR = 0.4495` เทียบกับ `h2l-hybrid` ที่ `nDCG@15 = 0.3103`, `MAP = 0.1717`, `MRR = 0.4495` (ต่างเฉพาะ `nDCG@10` ที่ `0.2912` vs `0.2917`) **ชี้ว่าแรงส่งหลักของสาย Hybrid ในการรันนี้มาจากการขยายคำค้นและการกรองหมวดของ H2L มากกว่าการปรับน้ำหนัก scoring หลัง BGE reranker**
> - **สาย BM25 และ Dense (`expand-bm25 → h2l-bm25` และ `expand-naive_rag → h2l-naive_rag`)**: H2L scoring เพิ่มค่าเฉลี่ยเหนือแขน `expand-*` ในการรันนี้ (`BM25`: `nDCG@15 0.2650 → 0.2878`, `MAP 0.1300 → 0.1508`, `MRR 0.3469 → 0.3968`; `Dense`: `nDCG@15 0.1402 → 0.1563`, `MAP 0.0613 → 0.0763`, `MRR 0.2576 → 0.2937`) ผลนี้เป็นการเปรียบเทียบเชิงพรรณนา; ตาราง 4.7 ทดสอบ baseline vs H2L เท่านั้น ยังไม่มีผลนัยสำคัญที่แยก H2L scoring vs expansion control โดยตรง

**การอ่านผลลัพธ์**:

1. **`h2l-hybrid` ทำคะแนนหลักสูงสุด** (`nDCG@15 = 0.3103`, `nDCG@10 = 0.2917`, `MAP = 0.1717`, `MRR = 0.4495`) และเหนือ `basic` อย่างมีนัยสำคัญทั้ง 4 เมทริกซ์หลัก แต่ผลเทียบกับ `expand-hybrid` แสดงว่าในสาย hybrid การขยายคำค้นสร้างผลส่วนใหญ่
2. **H2L scoring มีค่าเฉลี่ยสูงกว่า `expand-*` เมื่อใช้กับ BM25 และ Dense** — โดย `h2l-bm25` ได้ `MAP = 0.1508` เหนือทั้ง `bm25_only` (`0.0611`) และ `expand-bm25` (`0.1300`)
3. **Dense retrieval ผ่าน 3 จาก 4 เมทริกซ์** — `nDCG@5`, `nDCG@10` และ `MAP` ผ่าน Holm แต่ `MRR` ไม่ผ่าน (`p_holm = 0.2319`)
4. **HyDE ไม่แสดงความแตกต่างที่มีนัยสำคัญ** — แม้ยืนยันว่ารัน LLM ครบทั้ง 101 เคสโดยไม่มี fallback แต่คะแนนทุกแขนของ HyDE ต่ำมาก (`MAP ≤ 0.0086`, Holm `p ≥ 0.5943`) จึงไม่ได้ประโยชน์จากการครอบ H2L
5. **ช่องว่างระหว่าง `detected` กับ `gold` มีขนาดใหญ่** — เมื่อส่ง gold codes แทนตัวตรวจจับ (`top_k = 15`), `h2l-bm25` พุ่งเป็น `nDCG@15 = 0.4335 / MAP = 0.2860` (W/T/L `73/23/5`, เหนือ `h2l-hybrid` `0.3935 / 0.2450`) สนับสนุนว่าความคลาดเคลื่อนของตัวตรวจจับเป็นข้อจำกัดหนึ่งของ BM25 และ Hybrid ทั้งนี้ gold-problem reference ไม่ใช่เพดานบนที่รับประกันทุก backbone เช่น `h2l-hyde` มี MAP ลดจาก 0.0073 (detected) เป็น 0.0054 (gold)

> **ที่มาของตัวเลข**: [`evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json), [`ch4_retrieval_tables.json`](../../evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json), และรันชุด scaling/gold ใน [`proper_eval_current_k5`](../../evaluation_results/proper_eval_current_k5/proper_eval_latest_summary.json), [`k10`](../../evaluation_results/proper_eval_current_k10/proper_eval_latest_summary.json), [`k20`](../../evaluation_results/proper_eval_current_k20/proper_eval_latest_summary.json), [`gold`](../../evaluation_results/proper_eval_current_gold/ch4_retrieval_tables.json) — test split 101 เคส, GT SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...`, corpus SHA-256 `c767a35a7663...`, qrels SHA-256 `41b116add167...`

#### บันทึกความโปร่งใสเรื่องโมเดลกำเนิดข้อความ (Generative Model Provenance)

**`hyde` เป็น LLM-based baseline** ไม่ใช่ baseline ที่ปลอด LLM ตารางนี้มีกลยุทธ์ที่เรียกใช้ LLM สองกลุ่ม และทั้งสองกลุ่มอ่านค่าโมเดลจาก `Config.LOCAL_LLM_MODEL` ซึ่งตั้งค่าเป็น `h2l/typhoon2-8b-instruct:latest` (digest `979081e0492e...`, `Q4_K_M`, 8.0B) ([`h2l/config.py:106`](../../h2l/config.py#L106)):

| Strategy | เรียก LLM | เรียก H2L scoring | `generation_integrity` ที่ตรวจยืนยัน | จัดประเภท |
|:---|:---:|:---:|:---|:---|
| `bm25_only` | ✗ | ✗ | — | baseline (ปลอด LLM) |
| `naive_rag` | ✗ | ✗ | — | baseline (ปลอด LLM) |
| **`hyde` / `expand-hyde`** | **✓** (สร้าง hypothetical document) | ✗ | `verified_all_generated` (**0/101 fallback**) | **baseline ที่ใช้ LLM** |
| `basic` (hybrid) | ✗ | ✗ | — | baseline (ปลอด LLM) |
| `h2l-*` | ✓ (L2 / HyDE) | ✓ | `verified_all_generated` (**0/101 fallback**) | H2L-enhanced |

> **Provenance ของการรันจริง**: artifact รอบปัจจุบัน (`proper_eval_current_*`) บันทึกฟิลด์ `generation_integrity` ยืนยันครบทั้ง `hyde`, `expand-hyde` และ `h2l-hyde` ว่า **`flag_recorded_cases = 101`, `generation_fallback_cases = 0` (`verified_all_generated`)** จึงยืนยันได้จริงว่าเป็นผลจาก LLM ของ HyDE ไม่ใช่ fallback กลับไปเป็น Naive RAG อย่างที่ artifact ย้อนหลังก่อนหน้ายังตรวจไม่ได้ ส่วน `embedding_model` ใช้ `intfloat/multilingual-e5-base` (`mps`) และ `rerank_model` ใช้ `BAAI/bge-reranker-v2-m3` (`cpu`)

### 4.3.2 Statistical Significance

**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (paired, two-sided, Holm-corrected, n = 101)**

| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |
|:---|:---|---:|---:|---:|:---|
| `bm25_only` vs `h2l-bm25` | nDCG@5 | 2.033e-07 | **2.846e-06** | +0.798 | ✓ |
| `bm25_only` vs `h2l-bm25` | nDCG@10 | 5.946e-10 | **8.919e-09** | +0.883 | ✓ |
| `bm25_only` vs `h2l-bm25` | MAP | 4.901e-11 | **7.841e-10** | +0.911 | ✓ |
| `bm25_only` vs `h2l-bm25` | MRR | 9.626e-07 | **1.251e-05** | +0.773 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | nDCG@5 | 0.001535 | **0.01263** | +0.582 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | nDCG@10 | 0.000601 | **0.00601** | +0.537 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | MAP | 0.005556 | **0.03889** | +0.422 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | MRR | 0.04639 | 0.2319 | +0.337 | ✗ |
| `hyde` vs `h2l-hyde` | nDCG@5 | 0.8927 | 0.9955 | −0.067 | ✗ |
| `hyde` vs `h2l-hyde` | nDCG@10 | 0.3967 | 0.9955 | −0.257 | ✗ |
| `hyde` vs `h2l-hyde` | MAP | 0.3318 | 0.9955 | −0.268 | ✗ |
| `hyde` vs `h2l-hyde` | MRR | 0.1486 | 0.5943 | −0.399 | ✗ |
| `basic` vs `h2l-hybrid` | nDCG@5 | 0.001404 | **0.01263** | +0.482 | ✓ |
| `basic` vs `h2l-hybrid` | nDCG@10 | 1.429e-05 | **0.0001715** | +0.597 | ✓ |
| `basic` vs `h2l-hybrid` | MAP | 4.573e-05 | **0.000503** | +0.549 | ✓ |
| `basic` vs `h2l-hybrid` | MRR | 0.006948 | **0.04169** | +0.442 | ✓ |

**เกณฑ์**: paired two-sided Wilcoxon signed-rank ปรับด้วย Holm บน family ขนาด **16 การทดสอบ** (4 คู่ × 4 เมทริกซ์) และในชุด `gold` (`top_k = 15`) พบว่า `h2l-bm25`, `h2l-naive_rag`, และ `h2l-hybrid` ผ่าน Holm ครบ **12/12 การทดสอบ** (`Holm p ≤ 0.0344`) ส่วน `h2l-hyde` ยังไม่ผ่าน (`Holm p ≥ 0.2436`)

**คำอธิบาย**:

1. **11 จาก 16 การทดสอบมีนัยสำคัญ** หลังปรับ Holm: ครบทั้ง 4 เมทริกซ์ในคู่ BM25 (`rank-biserial +0.773` ถึง `+0.911`), ครบทั้ง 4 เมทริกซ์ในคู่ Hybrid (`+0.442` ถึง `+0.597`) และ 3 ใน 4 เมทริกซ์ของ Dense Retrieval
2. **คู่ Dense retrieval (Naive RAG) ยังไม่ผ่านที่ MRR** ($p_{raw}=0.0464$, $p_{Holm}=0.2319$) จึงสรุปได้เพียงว่ามีผลต่อการจัดอันดับโดยรวมและ precision เฉลี่ย ไม่ใช่ลำดับแรกสุด
3. **คู่ HyDE ไม่พบความแตกต่างที่มีนัยสำคัญ** ($p_{Holm} = 0.5943$ ถึง $0.9955$)

### 4.3.3 Win/Tie/Loss Analysis

**ตารางที่ 4.8: Paired Comparison รายเคส (n = 101, nDCG@10, detected, top_k = 15)**

| Baseline | H2L Win | Tie | H2L Loss | Win Rate | Win Rate (ไม่นับ tie) |
|:---|---:|---:|---:|---:|---:|
| `bm25_only` | **58** | 36 | 7 | **57.4%** | **89.2%** |
| `naive_rag` | 41 | 47 | 13 | 40.6% | 75.9% |
| `hyde` | 6 | 87 | 8 | 5.9% | 42.9% |
| `basic` (Hybrid) | **49** | 31 | 21 | **48.5%** | **70.0%** |

**การอ่าน**:

- เมื่อไม่นับ tie (`31–87` เคส) H2L ชนะ `89.2%` ของคู่ที่ไม่เสมอบน BM25, `75.9%` บน Naive RAG, `42.9%` บน HyDE และ `70.0%` บน Basic hybrid
- เมื่อแยกตามความซับซ้อนที่บันทึกไว้ใน test split: เคส `moderate` (`42` เคส) ชนะ/เสมอ/แพ้เท่ากับ **24/15/3** (BM25) และ **20/15/7** (Hybrid); เคส `simple` (`35` เคส) เท่ากับ **22/11/2** (BM25) และ **19/10/6** (Hybrid); เคส `complex` (`19` เคส) เท่ากับ **11/7/1** (BM25) และ **10/4/5** (Hybrid); ส่วน `implicit_reasoning` (`5` เคส) เท่ากับ **1/3/1** (BM25) และ **0/2/3** (Hybrid)
- **การแยกองค์ประกอบของค่า Tie**: เคสที่เสมอ `0.0000` ทั้งคู่มี **18 เคสที่ไม่มีเอกสารเกรดบวกใน `automated_corpus_qrels_current.json`** เป็นฐานร่วมกันทุกกลยุทธ์:

| เทคนิค | คะแนนเท่าเดิมที่ > 0 | ทั้งคู่ได้ 0 (ไม่มี qrels บวก) | ทั้งคู่ได้ 0 (มี qrels บวก) |
|:---|---:|---:|---:|
| BM25 | 3 | 18 | 15 |
| Dense (Naive RAG) | 9 | 18 | 20 |
| HyDE | 1 | 18 | 68 |
| Hybrid (`basic` vs `h2l-hybrid`) | 6 | 18 | 7 |

ตัวอย่างเคสที่แสดงความต่างสูงสุดในแต่ละทิศทาง (`nDCG@10` ของ Baseline → H2L จาก `proper_eval_current_k15`):

| เทคนิค | ดีขึ้นสูงสุด | เท่าเดิมเด่น | แย่ลงสูงสุด |
|:---|:---|:---|:---|
| BM25 | `ADV_003` (**0.1772 → 0.9197**) หลักฐานชิ้นแรกเลื่อนจากอันดับ 10 เป็น 1 | `TINY_MENTAL_01` (**0.6577 → 0.6577**) หลักฐานชิ้นแรกอยู่อันดับ 1 ทั้งคู่ | `FAMILY_001_PAR_01` (**0.5880 → 0.3938**) หลักฐานชิ้นแรกตกจากอันดับ 1 เป็น 3 |
| Dense | `NEG_LL_POS_V2` (**0.0000 → 0.4693**) หลักฐานชิ้นแรกขึ้นจากอันดับ 13 เป็น 1 | `NEG_SH_POS` (**1.0000 → 1.0000**) หลักฐานชิ้นแรกอยู่อันดับ 1 ทั้งคู่ | `ELDER_009` (**0.5069 → 0.1729**) หลักฐานชิ้นแรกตกจากอันดับ 1 เป็น 8 |
| HyDE | `FINANCE_001_PAR_01` (**0.0000 → 0.1185**) ขึ้นจากไม่พบใน top-15 เป็นอันดับ 4 | `ADV_TEMPORAL_ACTOR_001` (**0.0932 → 0.0932**) อันดับ 5 ทั้งคู่ | `BEDRIDDEN_008` (**0.5801 → 0.0000**) ตกจากอันดับ 1 เป็น 11 |
| Hybrid | `ADV_003` (**0.1846 → 1.0000**) หลักฐานชิ้นแรกขึ้นจากอันดับ 9 เป็น 1 | `ADV_002` (**1.0000 → 1.0000**) หลักฐานชิ้นแรกอยู่อันดับ 1 ทั้งคู่ | `ADV_004` (**0.7654 → 0.0000**) ตรวจผิดเป็น `0206` และกรองหมวดเหลือ 5 ชิ้น |

ผลยังต่างกันได้ในเคสเดียวกัน เช่น `NEG_MH_POS` คะแนน nDCG@10 เพิ่มใน BM25 (`0.5885 → 0.7870`), Dense (`0.2528 → 0.4735`) และ Hybrid (`0.3612 → 0.6343`) แต่ลดใน HyDE (`0.2679 → 0.0694`) ทั้งหมดตรวจสอบจาก [`evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json)

### 4.3.4 กรณีตัวอย่าง: H2L ช่วยได้อย่างไร และข้อจำกัดเมื่อ Detector พลาด

**ตัวอย่างที่ 1 (`ADV_009` — H2L ตัดคีย์เวิร์ดลวงจากบทบาทอาชีพและค้นคืนตรงจุด)**

**Case text**: "ผู้รับบริการซึ่งเป็นครูใช้คลิปจำลองการทำร้ายร่างกายในการอบรม ไม่ได้เกิดเหตุกับตนเอง แต่กำลังถูกทวงหนี้นอกระบบและค้างชำระหลายเดือน"

**Gold / Detected**: Gold = `['1002']` (หนี้นอกระบบ), Detected (L1+L2) = `['1002']` (context gate ตัดรหัสความรุนแรงจากคำว่า "ทำร้ายร่างกาย" ในคลิปอบรม)

```
                    nDCG@5    nDCG@10    MAP      MRR     relevant docs (top-15)
  BM25 only         0.0000    0.0000     0.0000   0.0000    0 / 15
  H2L + BM25        0.3040    0.3040     0.3500   1.0000    2 / 15 (อันดับ 1)
  Basic hybrid      0.0000    0.0000     0.0000   0.0000    0 / 15
  H2L-hybrid        0.1383    0.1383     0.1635   0.5000    2 / 15 (อันดับ 2)
```

- **กลไกที่ช่วยได้**: คำว่า "ทำร้ายร่างกาย" มีน้ำหนัก BM25/Dense สูง ทำให้ทั้ง `bm25_only` และ `basic` พลาดปัญหาหนี้นอกระบบ (`0.0000` ทั้งคู่) แต่ context gate ระบุว่าเหตุความรุนแรงอยู่ในคลิปอบรมแล้วคงเฉพาะ `1002` จากนั้นขยายคำค้นสู่กลุ่มหนี้นอกระบบ ทำให้ดึงเอกสารเป้าหมายขึ้นมาอยู่อันดับ 1 (`H2L-BM25`) และอันดับ 2 (`H2L-hybrid`)

**ตัวอย่างเปรียบเทียบเมื่อ Detector พลาด (`ADV_004` — ความเสี่ยงจาก error propagation)**

- ใน `ADV_004` ("ลูกชายเล่นเกมออนไลน์ที่มีฉากการทำร้ายร่างกาย ... อดนอนและขาดเรียนบ่อย", Gold = `['1101']`), แม้ context gate ตัดรหัสความรุนแรงออกได้ แต่ตัวตรวจจับกลับได้รหัส `['0206']` (ปัญหาพฤติกรรม) แทน `['1101']` (ปัญหาการศึกษา) ส่งผลให้ `h2l-hybrid` กรองหมวดเหลือเพียง **5 เอกสาร** และได้ `nDCG@10 = 0.0000` (ลดลงจาก `basic` ที่ `0.7654`) ยืนยันตรงกับผลเปรียบเทียบ `gold` vs `detected` ว่าคุณภาพการตรวจจับคือคอขวดสำคัญที่สุด

> **ที่มาของตัวเลข**: [`evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json) ฟิลด์ `per_strategy` ของเคส `ADV_009` และ `ADV_004`

---

## 4.4 ผลการเปรียบเทียบแบบจำลอง L2: Typhoon 2 8B vs. Gemma 3 4B

ตามกรอบการวิจัยที่มุ่งเน้นการประมวลผลภาษาธรรมชาติทางการแพทย์ภาษาไทย งานวิจัยนี้เปรียบเทียบแบบจำลอง L2 สองสถาปัตยกรรมหลัก ได้แก่ **SCB 10X Typhoon 2 (8B Instruct)** ซึ่งเป็นโมเดลขนาด 8 พันล้านพารามิเตอร์ที่ผ่านการปรับแต่งเฉพาะสำหรับภาษาไทย และ **Typhoon 2.1 Gemma 3 (4B)** ซึ่งเป็นโมเดลขนาดกะทัดรัด (Compact Efficient Model) เพื่อประเมินความคุ้มค่าเชิงทรัพยากรการประมวลผล

### 4.4.1 คุณลักษณะและทรัพยากรของแบบจำลองที่ใช้ทดสอบ

**ตารางที่ 4.9: คุณลักษณะของแบบจำลอง L2 ที่ใช้ประเมินเปรียบเทียบ (L2 Model Specifications)**

| คุณลักษณะ (Specification) | H2L + Typhoon 2 (8B Instruct) | H2L + Typhoon 2.1 Gemma 3 (4B) |
| :--- | :---: | :---: |
| **จำนวนพารามิเตอร์ (Parameters)** | 8.0 Billion | 3.9 Billion |
| **ขนาดไฟล์โมเดล (ขนาดไฟล์โมเดลบนดิสก์)** | 4.58 GiB | 2.44 GiB |
| **ความยาวบริบท (Context Window)** | 8,192 Tokens | 8,192 Tokens |
| **จุดเด่นทางสถาปัตยกรรม** | ปรับแต่งเฉพาะทางด้านความเข้าใจภาษาไทยระดับสูง | ขนาดเล็ก ประหยัดหน่วยความจำ เหมาะกับ Edge Device |
| **เวลา L2 มัธยฐาน (Median L2 Latency)** | 25,882.5 ms (25.9 วินาที/เคส) | **14,148.0 ms (14.1 วินาที/เคส)** *(เร็วกว่า 45%)* |

### 4.4.2 การเปรียบเทียบประสิทธิภาพการตรวจจับและวินิจฉัยปัญหา ($n = 101$ Test Cases)

**ตารางที่ 4.10: ผลการประเมินเปรียบเทียบระหว่าง Typhoon 2 8B และ Gemma 3 4B บนชุดทดสอบมาตรฐาน (101 เคส test split)**

| ตัวชี้วัดประสิทธิภาพ (Metric) | Typhoon 2 (8B Instruct) | Typhoon 2.1 Gemma 3 (4B) | ผลต่าง (Delta) | $n_{nonzero}$ | p (Wilcoxon) | Holm p |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Macro Precision (Macro-P)** | 40.47% | 37.43% | +3.05% | 29 | 0.0809 | 0.1707 |
| **Macro Recall (Macro-R)** | 48.73% | 46.67% | +2.06% | 10 | 0.2393 | 0.2393 |
| **Macro F1-score (Macro-F1)** | 42.45% | 39.74% | +2.71% | 29 | 0.0569 | 0.1707 |
| **Micro F1-score (Micro-F1)** | 41.29% | 43.60% | −2.31% | — | — | — |
| **Exact Match Rate** | **24.75%** | 16.83% | +7.92% | 8 | 0.0047 | **0.0234** |
| **Jaccard** | **41.16%** | 35.00% | +6.15% | 32 | 0.0098 | **0.0392** |
| **L2 latency (median ต่อเคส)** | 25.9 วินาที | 14.1 วินาที | −11.7 วินาที | — | — | — |

> ⚠️ **ปรับปรุงรายงานเปรียบเทียบ L2 รอบล่าสุด (2 ธันวาคม 2569 / taxonomy `115882e9d9cf`)**: หลังแก้ไขปัญหาการจับคู่ชื่อไทยใน taxonomy และปรับปรุง ground truth ล่าสุด (SHA-256 `6fff5a0451a4...`) ผลรอบปัจจุบันแสดงว่า **Typhoon 2 8B Instruct เหนือกว่า Gemma 3 4B อย่างมีนัยสำคัญทางสถิติใน 2 จาก 5 เมทริกซ์เชิงชุดปัญหา** คือ **Exact Match Rate** (24.75% vs 16.83%, $p_{Holm} = 0.0234$) และ **Jaccard** (41.16% vs 35.00%, $p_{Holm} = 0.0392$) ขณะที่ **Macro-F1** (+2.71pp, $p = 0.0569$, $p_{Holm} = 0.1707$) และ **Macro-P** (+3.05pp, $p = 0.0809$, $p_{Holm} = 0.1707$) ยังไม่ผ่านเกณฑ์หลังปรับ Holm-Bonferroni บน family ขนาด 5 การทดสอบ (W/T/L ที่ Case F1: 8B ชนะ 18, เสมอ 72, แพ้ 11 เคส; ส่วน **Micro-F1** ของ Gemma 3 4B สูงกว่า 43.60% vs 41.29%)
>
> ค่า 25.9 / 14.1 วินาทีในตารางคือ **median ของ L2 latency** (`l2_ms`) สำหรับการเรียกใช้งานจริง 88/101 เคส (87.13% `l2_attempt_rate`; `l2_degraded` เท่ากับ 2/88 เคส หรือ 2.27% สำหรับ 8B และ 0/88 สำหรับ 4B) ส่วนค่าเฉลี่ยเวลาตรวจจับทั้งหมด (`total_detection_ms`) คือ **36.4 วินาที** (36,426.8 ms) สำหรับ Typhoon 2 8B และ **14.0 วินาที** (14,039.2 ms) สำหรับ Gemma 3 4B และค่า p95 ของ L2 อยู่ที่ **91.0 วินาที** และ **28.0 วินาที** ตามลำดับ (high-severity FN: 21 vs 22 รหัส)

**คำอธิบายและข้อค้นพบเชิงเปรียบเทียบ:**
- **Typhoon 2 8B Instruct** มีความแม่นยำรายชุดรหัสปัญหาสูงกว่าอย่างมีนัยสำคัญในเมทริกซ์เชิงชุด (Exact Match Rate $p_{Holm} = 0.0234$ และ Jaccard $p_{Holm} = 0.0392$) สะท้อนว่าโมเดลขนาด 8B จัดชุดคำวินิจฉัยหลายรหัสได้ครบและพอดีกับ ground truth มากกว่าโมเดล 4B เมื่อ taxonomy ของ L1 ได้รับการแก้ไขแล้ว
- **ความแตกต่างด้าน Macro-F1 และ Micro-F1**: แม้ Macro-F1 ของ 8B จะสูงกว่า (+2.71pp, $p = 0.0569$) แต่ Micro-F1 ของ Gemma 3 4B สูงกว่า (43.60% vs 41.29%) เนื่องจาก 8B เสนอ `L2-NeedsReview` จำนวนมากในบางเคสยาว (Micro-P 35.16% vs 40.00%)
- **Gemma 3 4B** มีเวลา L2 ต่ำกว่าใน run นี้: ใช้เวลา median L2 เพียง **14.1 วินาที/เคส** (เร็วกว่า 8B ราว **45%**, p95 เพียง **28.0 วินาที** เทียบกับ 91.0 วินาที, และ `l2_degraded = 0.0%`) ขนาดไฟล์ quantized **2.44 GiB** เทียบกับ **4.58 GiB** บนดิสก์ โดยยังไม่ได้วัด peak memory เพื่อยืนยันข้อได้เปรียบด้านหน่วยความจำ
- ทั้งสองโมเดลใช้เวลาระดับหลายสิบวินาทีต่อเคส ในขณะที่ **L1 Context-Gated Engine** ใช้เวลาเพียง **1.7 ms** (จาก [`evaluation_results/l1_variants_evaluation.json`](../../evaluation_results/l1_variants_evaluation.json) พร้อม Macro-F1 **38.67%**; หรือ ~15.9 ms มัธยฐานในเคสที่บายพาส L2 บนรันปัจจุบัน) สถาปัตยกรรมจึงเลือกใช้กลไก **Selective Triage** โดยเรียก LLM เฉพาะเคสที่ซับซ้อนเท่านั้น

> **ที่มาของตัวเลข**: [`evaluation_results/model_comparison/l2_model_comparison_current.json`](../../evaluation_results/model_comparison/l2_model_comparison_current.json) (รัน `2026-12-02T21:11 UTC`, 101 เคส test split, `repeats = 1`, ground truth SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...`) ค่าคุณภาพอ่านจาก `aggregates[model].all_cases` ค่า latency อ่านจาก `per_case[model][].l2_ms` และ `total_detection_ms` ค่า p คำนวณจาก `per_case[model][].detector_metrics` ด้วย `scipy.stats.wilcoxon(zero_method='wilcox')` แบบจับคู่ two-sided และปรับด้วย Holm-Bonferroni บน family ขนาด 5
>
> **ข้อจำกัด**: artifact นี้รันเพียง `repeats = 1` จึงไม่มีการวัดความแปรปรวนระหว่างรอบ (run-to-run variance) ของ LLM ที่ใช้ temperature = 0.2 ค่าที่รายงานเป็น point estimate เดียว การยืนยันความเสถียรต้องรัน `--repeats 3` ขึ้นไป

### 4.4.3 Implicit Problem Discovery

> ⚠️ **แก้ไขตัวอย่างที่ไม่มีที่มา (9 กันยายน 2569)**: ฉบับก่อนหน้ายกตัวอย่างเคส `"บิดาเลี้ยงดื่มสุรา ทำร้ายครอบครัว ลูกชายขาดเรียนบ่อย"` พร้อมระบุว่า L2 ค้นพบรหัส `0801` (อ้างว่าเป็น "ปัญหาการศึกษา") และ `0201` (อ้างว่าเป็น "สุขภาพจิตเด็ก") ตัวอย่างนั้น**ไม่มีอยู่จริง** — ตรวจสอบแล้วพบว่า (ก) ไม่มีเคสใดใน 226 เคสที่มีข้อความดังกล่าว และ (ข) รหัสที่อ้างมีความหมายไม่ตรงกับคำอธิบาย: `0801` คือ *ไม่มีที่อยู่อาศัย/เร่ร่อน* และ `0201` คือ *ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก)* ไม่ใช่ปัญหาการศึกษาหรือสุขภาพจิตเด็ก ตัวอย่างข้างล่างนี้แทนที่ด้วยเคสจริงจาก artifact ที่ตรวจสอบย้อนกลับได้ทุกช่อง

จากการรัน L2 (`h2l/typhoon2-8b-instruct:latest`) บน 101 เคส test split ใน `l2_model_comparison_current.json` พบเคสที่มีการตรวจพบระดับ `L2` หรือ `L2-NeedsReview` ทั้งหมด **34 เคส** โดยมี **4 เคส (11.8%)** ที่รหัสจาก L2 ตรงกับ gold label (`MENTAL_008`, `SUBSTANCE_003_PAR_01`, `NEG_SM_POS_V2`, `NEG_LH_NEG_V2`) ตัวอย่างสองเคสที่แสดงกลไกการอนุมานของ L2 อย่างชัดเจน:

**ตัวอย่างที่ 1: `MENTAL_008` — L2 เชื่อมรอยกรีดข้อมือและการไม่อยากไปโรงเรียนเป็นรหัส `1102`**

```
Case text: "เด็กชายอายุ 14 ปี ม.2 เข้ารักษาจากบาดแผลที่ข้อมือ (รอยกรีดตื้นๆ หลายเส้น)
            บอกว่าตัดเองเพราะเครียด ถูกเพื่อนรังแก ด่าว่าเกย์ โพสต์รูปล้อเลียนในโซเชียล
            ไม่อยากไปโรงเรียน นอนไม่หลับ ไม่อยากกินข้าว บิดามารดาไม่รู้เรื่อง เพิ่งเห็นรอยตัดพอดี ช็อกมาก"

Gold labels: F91 (NSSI), F32 (ซึมเศร้า), Z60.0 (ถูกกลั่นแกล้ง), 1102 (ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง)

L1 Detection (5 รหัส):
  - 1101  ปัญหาพฤติกรรมไม่สนใจเรียน   conf 0.755
  - 1105  มีปัญหากับครู/เพื่อน/รุ่นพี่      conf 0.725
  - F43.0 Acute Stress Reaction       conf 0.680
  - F43.2 Adjustment Disorder         conf 0.646
  - 0902  ถูกรังเกียจ/หลอกลวง/ข่มขู่  conf 0.578
L2 Implicit Discovery:
  - 1102  ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง  conf 0.55   ✓ ตรงกับ gold
          detection_level: L2-NeedsReview
          reasoning: "เด็กชายมีบาดแผลที่ข้อมือและไม่อยากไปโรงเรียน [ไม่มี taxonomy keyword ตรงตัว จึงต้องทบทวนโดยผู้เชี่ยวชาญ]"
```

**คุณค่าและข้อจำกัดในเคสนี้**: L1 จับเหตุกลั่นแกล้ง (`1105`) และการไม่อยากไปโรงเรียน (`1101`) ได้ แต่พลาด `1102` (ปัญหาการเรียนอันมีเหตุจากความเจ็บป่วย/สุขภาพจิต) L2 เชื่อมบริบทบาดแผลทำร้ายตนเองกับอาการไม่อยากไปโรงเรียนแล้วเสนอรหัส `1102` ในสถานะ `L2-NeedsReview` (conf 0.55) อย่างไรก็ตาม จากชุดรันรอบล่าสุด `IMPLICIT_051F27` (เด็กชายเก็บของเก่าขาย) กลับได้เพียง `0201` (`L2-NeedsReview`, conf 0.55) ซึ่งไม่ตรงกับ gold `1102`/`1001` แสดงว่าความสม่ำเสมอของการอนุมานแบบ L2 ยังไม่แน่นอนระหว่างเคส

**ตัวอย่างที่ 2: `SUBSTANCE_003_PAR_01` — L2 อนุมานปัญหาคู่สมรสที่ไม่มีคำสำคัญตรงตัว**

```
Case text: "ชายอายุ 45 ปี พนักงานบริษัท เข้ารักษาจากอาการปวดท้อง ตรวจไม่พบความผิดปกติ
            สอบถามพบว่าดื่มเบียร์ทุกวันประมาณ 6-8 กระป๋อง/วัน มานานกว่า 10 ปี
            บอกว่าไม่ได้มีความยากลำบาก ยังทำงานได้ แต่ภรรยาบ่นว่าดื่มมากเกินไป"

Gold labels: F10.1 (ใช้แอลกอฮอล์มากเกินไป), 0101 (ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส)

L1 Detection:
  - 1601  การใช้สุราและแอลกอฮอล์                conf 0.648
L2 Implicit Discovery:
  - 0101  ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส  conf 0.55   ✓ ตรงกับ gold
          detection_level: L2-NeedsReview
          reasoning: "ภรรยาบ่นว่าดื่มมากเกินไป [ไม่มี taxonomy keyword ตรงตัว จึงต้องทบทวนโดยผู้เชี่ยวชาญ]"
```

**คุณค่าของ L2 ในเคสนี้**: ข้อความไม่มีคำใดที่ตรงกับคีย์เวิร์ดของรหัส `0101` เลย (ไม่มีคำว่า "ทะเลาะ" "ขัดแย้ง" หรือ "ความสัมพันธ์") L2 อนุมานจากวลี **"ภรรยาบ่นว่าดื่มมากเกินไป"** ว่ามีความตึงเครียดในความสัมพันธ์คู่สมรส และระบบติดป้าย `L2-NeedsReview` พร้อมลด confidence เหลือ 0.55 โดยอัตโนมัติ เพราะไม่มี taxonomy keyword รองรับ — เป็นการทำงานที่**โปร่งใสตามการออกแบบ** คือเสนอให้มนุษย์ทบทวนแทนที่จะยืนยันเอง

> **ข้อจำกัดที่ต้องระบุ**: จาก 34 เคสที่ L2 เสนอรหัสเพิ่ม มีเพียง **4 เคส (11.8%)** ที่มีรหัสตรงกับ gold label อย่างน้อยหนึ่งรหัส ค่านี้เป็นสัดส่วนระดับเคส ไม่ใช่ precision ระดับรหัส เมื่อรวมรายการที่ `detection_level` ขึ้นต้นด้วย `L2` ทั้งหมด พบ **77 รหัส ตรงกับ gold 4 รหัส (code-level precision = 5.19%)** โดยรายการที่ไม่ตรง gold ถือว่าผิดตามเกณฑ์ exact-code evaluation ไม่ใช่ข้อยืนยันทางคลินิกโดยอัตโนมัติ ตัวอย่างที่ชัดที่สุดคือ **`NEG_MH_NEG`** (เคส true negative, gold ว่าง) ที่ L2 เสนอรหัสเพิ่มถึง **13 รหัส** โดยไม่ตรง gold เลย รวมถึง `BEDRIDDEN_003` และ `NEG_LL_POS_V2` ที่เสนอเพิ่มแห่งละ **10 รหัส** โดยเป็น `L2-NeedsReview` ที่ไม่ตรง gold ทั้งหมด **ความสามารถ implicit discovery จึงมี precision ต่ำ** และควรถูกนำเสนอในฐานะเครื่องมือช่วยตั้งข้อสังเกตให้ผู้เชี่ยวชาญพิจารณา ไม่ใช่กลไกที่เชื่อถือได้โดยลำพัง ซึ่งสอดคล้องกับผลของ RQ1 (หัวข้อ 4.5.2) ที่ `L1-only vs L1+L2` ยังไม่ผ่านเกณฑ์นัยสำคัญหลังปรับ Holm
>
> **ที่มาของตัวเลข**: [`evaluation_results/model_comparison/l2_model_comparison_current.json`](../../evaluation_results/model_comparison/l2_model_comparison_current.json) ฟิลด์ `per_case[h2l/typhoon2-8b-instruct:latest][].detected_problems` กรองด้วย `detection_level` ที่ขึ้นต้นด้วย `L2` เทียบกับ `expected_codes` ชื่อรหัสอ่านจาก [`data/problem_codes.json`](../../data/problem_codes.json) (SHA-256 `115882e9d9cf...`)

> ⚠️ **ตารางที่ 4.11 ถูกถอนออก (Retracted)** — บันทึกเพิ่มเมื่อ 9 กันยายน 2569 และอัปเดตตัวเลขอ้างอิงล่าสุด 4 ธันวาคม 2569
>
> เลขตารางในบทนี้ข้ามจาก 4.10 ไป 4.12 เพราะตารางที่ 4.11 ถูกลบออกก่อนหน้านี้**โดยไม่ได้ระบุเหตุผลไว้** ทำให้ผู้อ่านไม่ทราบว่าเป็นการจัดเรียงใหม่หรือการถอนหลักฐาน จึงบันทึกเหตุผลไว้ที่ตำแหน่งเดิมเพื่อความโปร่งใส
>
> ตารางเดิมชื่อ *"L2 Implicit Discovery (68 test cases)"* รายงานค่า Precision ของการค้นพบปัญหาแฝงเปรียบเทียบสามโมเดล คือ Qwen2.5 7B (71.1%), Qwen2.5 14B (73.1%) และ Typhoon 8B (68.3%) ตรวจสอบแล้วพบว่าไม่สามารถใช้เป็นหลักฐานได้ด้วยสามเหตุผล:
>
> 1. **โมเดลที่อ้างไม่ใช่โมเดลของระบบ** — ระบบฉบับที่ใช้ประเมินรองรับเฉพาะ `h2l/typhoon2-8b-instruct` และ `h2l/typhoon2.1-gemma3-4b` (ค่า `L2_MODEL_OPTIONS` ใน [`h2l/config.py`](../../h2l/config.py)) ไม่มี Qwen2.5 ทั้งสองขนาดอยู่ในตัวเลือกใด
> 2. **จำนวนเคสไม่ตรงกับชุดข้อมูล** — ค่า 68 เคสไม่ตรงกับ test split ปัจจุบันที่มี 101 เคส และไม่มี artifact ใดในคลังโค้ดที่บันทึกการรัน 68 เคส
> 3. **ไม่มี artifact รองรับ** — ค้นทั้ง `evaluation_results/` แล้วไม่พบไฟล์ที่ให้ค่า Precision ทั้งสามตัวได้
>
> **สิ่งที่มาแทน**: หัวข้อ 4.4.3 ฉบับปัจจุบันรายงานความสามารถ implicit discovery จาก artifact จริงแทน คือพบ **34 เคสที่ L2 เสนอรหัสเพิ่ม โดยมีรหัสตรงกับ gold อย่างน้อยหนึ่งรหัส 4 เคส (11.8%)** และเมื่อวัดระดับรหัสได้ **4/77 (5.19%)** ค่าสองระดับนี้ใช้ตัวหารต่างกัน และไม่มีหลักฐานรองรับค่า precision 68–73% ในตารางเดิม ตัวเลขเดิมจึงไม่ควรถูกนำไปอ้างอิงต่อในรูปแบบใด
>
> **ผลต่อการนับเลขตาราง**: คงเลข 4.11 ไว้เป็นช่องว่างที่มีคำอธิบาย ไม่เรียงเลขใหม่ เพื่อให้การอ้างอิงข้ามฉบับ (เช่นในสไลด์นำเสนอหรือฉบับ docx) ไม่เลื่อนตำแหน่ง

---

### 4.4.4 ขอบเขตของผลการพัฒนา detector

ผล detector ปัจจุบันให้ยึดตาราง 4.10 ซึ่งคำนวณจาก `l2_model_comparison_current.json` บน test split 101 เคสและ `repeats = 1` ส่วนผล L1 เดิมในตาราง 4.2 ต้องอ่านแยก revision ตามที่ระบุไว้ จึงยังสรุปความเหนือกว่าระหว่าง L1 snapshot เดิมกับ L1+L2 ปัจจุบันแบบจับคู่ไม่ได้

> **ตารางเดิม 4.18–4.21 ถูกถอนออก**: ตารางพัฒนาการ v0–v4, confidence intervals และ McNemar/Cohen's h เดิมไม่มี artifact รายเคสและคู่ discordant ที่รองรับการสร้างซ้ำ จึงไม่ใช้ตัวเลขดังกล่าวเป็นผลวิจัยปัจจุบัน ตารางการประเมินโดยผู้เชี่ยวชาญใช้เลข 4.22 เพื่อไม่ซ้ำกับเลขที่ถอนออก

ขนาดไฟล์ Ollama ที่ระบุในตาราง 4.9 เป็นพื้นที่จัดเก็บบนดิสก์ ไม่ใช่การวัด VRAM หรือ peak working memory และการรันเปรียบเทียบ L2 ปิด retrieval (`with_retrieval = false`) จึงไม่ใช้อนุมาน latency ของระบบค้นคืนครบกระบวนการ

---

## 4.5 Component Ablation และ Parameter Sensitivity

### 4.5.1 Component Ablation (RQ6)

**ตารางที่ 4.12: H2L V6 re-ranking ablation บน fixed candidate pool (8 variants × 101 เคส, candidate_pool_k = 45, top_k = 15)**

| Configuration | nDCG@5 | nDCG@10 | MAP | MRR | คะแนน H2L เฉลี่ย top-5 |
|:---|---:|---:|---:|---:|---:|
| Full V6 | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 1.0632 |
| w/o Adaptive Alpha | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.7715 |
| w/o Bayesian Prior | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 1.1800 |
| w/o IDF Specificity | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.8971 |
| w/o Margin Activation | 0.3268 | 0.4205 | 0.3766 | 0.4495 | 1.0479 |
| w/o KL Penalty | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 1.0666 |
| w/o Negation Gate | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.9022 |
| Product Feature Mode | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.2600 |

> **ขอบเขตการให้คะแนน RQ6:** แม้ `run_metadata.json` จะบันทึก corpus qrels ร่วม แต่เส้นทาง RQ6 ใน `eval/ablation_study.py` เรียก `judge_relevance()` แล้วส่งเฉพาะ relevance ของเอกสารที่คืนให้ `compute_all_metrics()` โดยไม่ส่ง corpus total relevance หรือ ideal grades ดังนั้น nDCG/MAP/R@K ในตารางนี้ใช้ **returned-pool normalization** (`retrieved_only`) ไม่ใช่ corpus normalization ของตาราง 4.6–4.8 และ RQ1–RQ5 จึงห้ามเปรียบเทียบขนาดคะแนนข้ามตารางโดยตรง

เมื่อปิด Margin Activation ค่า nDCG@10 เปลี่ยนจาก **0.4219 เป็น 0.4205** และ MAP จาก **0.3765 เป็น 0.3766** ส่วน nDCG@5 และ MRR ไม่เปลี่ยน ค่าเฉลี่ยของ variants อื่นเท่ากับ Full V6 ที่ความละเอียด 4 ตำแหน่ง ทั้ง **14 การทดสอบ** (7 variants × 2 metrics: nDCG@5/10) ไม่ผ่าน Holm โดย `holm_p = 1.0` ทุกคู่; Margin Activation มี raw p = 0.1797 ที่ nDCG@10

คะแนน H2L top-5 เปลี่ยนจริงตามตาราง แต่จำนวน `rank_changed_at10` ที่บันทึกเทียบลำดับ candidate ก่อนให้คะแนน H2L อยู่ที่ 4–7 เคสต่อ variant (Full V6 เอง 4/101, Margin-off 7/101) จึงไม่ใช่จำนวนเคสที่ต่างจาก Full V6 โดยตรง ผลนี้รองรับเพียงว่าไม่พบผลด้าน nDCG อย่างมีนัยสำคัญภายใต้ pool และเกณฑ์ relevance นี้ ไม่ยืนยันว่าคอมโพเนนต์ไม่มีประโยชน์หรือไม่มีผลกับความปลอดภัย และไม่ใช้คำอธิบายเดิมว่าทุก variant ได้ metrics เท่ากันเสมอ

> **ที่มา**: [`rq6_results.csv`](../../evaluation_results/ablation_current/rq6_results.csv), [`rq6_significance.csv`](../../evaluation_results/ablation_current/rq6_significance.csv), [`rq6_slice_summary.csv`](../../evaluation_results/ablation_current/rq6_slice_summary.csv) และ [`run_metadata.json`](../../evaluation_results/ablation_current/run_metadata.json), เสร็จ 4 ธันวาคม 2569 เวลา 08:39; `failed_experiments = {}`

### 4.5.2 Detection Layer Contribution (RQ1)

**ตารางที่ 4.13: No detection, L1-only และ L1+L2 บน corpus qrels เดียวกัน (303 แถว, 101 เคสต่อแขน)**

| Configuration | P@5 | R@5 | F1@5 | nDCG@5 | nDCG@10 | P@10 | R@10 | F1@10 | MAP | MRR |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No detection | 0.1901 | 0.1146 | 0.1145 | 0.1841 | 0.1978 | 0.1686 | 0.1922 | 0.1382 | 0.1122 | 0.3614 |
| L1-only detection | 0.2317 | 0.1588 | 0.1495 | 0.2422 | 0.2680 | 0.2053 | 0.2444 | 0.1746 | 0.1543 | 0.4390 |
| L1+L2 detection | 0.2436 | 0.1665 | 0.1587 | 0.2636 | 0.2917 | 0.2178 | 0.2596 | 0.1893 | 0.1717 | 0.4495 |

การทดลองนี้ไม่ใช้ detected-problems cache (`enabled = false`) เพื่อเรียก detector ตามเงื่อนไขจริง แขน No detection ส่งรหัส 0 รายการ, L1-only 203 รายการ และ L1+L2 273 รายการ ผล L1-only ไม่ใช่ snapshot 534 รายการของการรันเดือนกันยายน จึงใช้ตัวเลขเก่าประกอบการอ้างผลรอบนี้ไม่ได้

**ตารางที่ 4.13ก: paired two-sided Wilcoxon และ Holm-Bonferroni บน family เดียว 30 การทดสอบ**

| คู่เปรียบเทียบ | ผ่าน Holm / 10 | ตัวชี้วัดที่ผ่าน |
|:---|---:|---:|
| No detection vs L1-only detection | 3/10 | nDCG@10, R@10, MAP |
| No detection vs L1+L2 detection | 6/10 | nDCG@5, nDCG@10, P@10, R@10, F1@10, MAP |
| L1-only detection vs L1+L2 detection | 0/10 | ไม่มี |

No detection → L1-only ผ่าน `nDCG@10 p_holm = 0.0227`, `MAP = 0.0389`, `R@10 = 0.0474`; No detection → L1+L2 ผ่าน nDCG@5/10, P@10, R@10, F1@10 และ MAP ส่วน **L1-only vs L1+L2 ไม่ผ่านทั้ง 10 metrics** (`p_holm = 0.1193–0.5192`) แม้ค่าเฉลี่ยดีขึ้น: nDCG@10 **0.2680 → 0.2917**, MAP **0.1543 → 0.1717** ค่า MAP Holm p ของ No detection vs L1-only = **0.0389**, No detection vs L1+L2 = **0.0013** และ L1-only vs L1+L2 = **0.1406** ผลนี้ยังไม่ยืนยันประโยชน์เพิ่มเติมของ L2 อย่างมีนัยสำคัญหลังควบคุม multiple comparisons

สถิติจากรายงานอัตโนมัติ `ABLATION_STUDY_REPORT.md` บางส่วนเป็น raw p เฉพาะ metric จึงต้องยึดไฟล์ pairwise 30 tests สำหรับข้อสรุปที่ปรับ Holm แล้ว ฟิลด์ `mean_diff` ใน JSON เป็น reference minus comparison; ค่าลบหมายถึงแขน comparison มีค่าเฉลี่ยสูงขึ้น

> **ที่มา**: [`rq1_results.csv`](../../evaluation_results/rq1_current/rq1_results.csv), [`rq1_pairwise_wilcoxon_holm.json`](../../evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json) และ [`run_metadata.json`](../../evaluation_results/rq1_current/run_metadata.json); ผล 3 แขนเดือนกันยายนและผล 2 แขนเดิมถูกแทนที่ด้วยชุดนี้ทั้งหมด

**ความสัมพันธ์กับระบบสาธิต:** เส้นทางประเมินวัดผลตาม configuration ของ evaluator ส่วนหน้าเว็บมี post-processing เช่น polarity gate และสถานะ review เพิ่มเติม จึงไม่ถือว่าจำนวนรหัสใน RQ1 เป็นจำนวนที่ผู้ใช้เห็นทุกกรณี และปุ่ม Baseline บนเว็บไม่ใช่เงื่อนไข L1-only ของ RQ1 ตัวเลข web/eval parity จาก snapshot เดิมไม่ได้รันใหม่ในงานปรับเอกสารครั้งนี้

### 4.5.3 Parameter Sensitivity: ฟังก์ชันคะแนน (OAT)

**ตารางที่ 4.14: One-at-a-Time score-function sensitivity (8 parameters, 44 configurations)**

| Parameter | Default | Min Δ score | Max Δ score | การตีความ |
|:---|---:|---:|---:|:---|
| `CALIBRATION_T_BASE` (T_base (Calibration)) | 0.5 | -17.92% | +11.68% | High sensitivity |
| `CALIBRATION_T_RANGE` (T_range (Calibration)) | 1.5 | -2.26% | +1.32% | Low sensitivity |
| `NEG_LAMBDA` (λ_neg (Polarity Gate)) | 0.6 | -0.13% | +0.13% | Low sensitivity |
| `KL_KAPPA` (κ (KL Penalty)) | 0.15 | -0.16% | +0.16% | Low sensitivity |
| `MARGIN_M` (m (Margin)) | 0.3 | +0.00% | +0.00% | Not exercised |
| `DIRICHLET_MU` (μ (Dirichlet)) | 2.0 | -0.22% | +0.16% | Low sensitivity |
| `ALPHA` (α₀ (Base Weight)) | 1.0 | -59.45% | +227.26% | High sensitivity |
| `L1_WEIGHT_BETA` (β (L1/L2 Balance)) | 0.3 | +0.00% | +0.00% | Not exercised |

เลือก train split 125 เคส คำนวณจริง 115 เคส และข้าม 10 เคสที่ expected problem list ว่างตามดีไซน์; baseline score = 1.482063 การรันเป็น `analysis_scope = score_function_oat`, **`retrieval_executed = false`** เรียกเฉพาะ `calculate_final_score_probabilistic()` โดยไม่รัน retrieval, detector, embedding หรือ reranker จึงไม่ใช้ผลนี้อ้างว่า retrieval ทั้งระบบเสถียรหรือให้ผลดีขึ้น

ค่า m และ β เป็นศูนย์เพราะสาขาการคำนวณไม่ถูกกระตุ้น: ไม่ส่ง document/problem embeddings และใช้ problem list/confidence คงที่ จึงไม่ใช่หลักฐานว่าพารามิเตอร์สองตัวนี้มีความไวต่ำ ตาราง 4.14 ฉบับเดิมที่ไม่มี artifact ถูกแทนที่ด้วยผล OAT รอบ 4 ธันวาคม 2569 นี้

> **ที่มา**: [`sensitivity_report.md`](../../sensitivity_results/sensitivity_report.md), [`sensitivity_raw.csv`](../../sensitivity_results/sensitivity_raw.csv), [`run_metadata.json`](../../sensitivity_results/run_metadata.json)

### 4.5.4 ผล RQ2–RQ5 ที่สร้างเสร็จรอบปัจจุบัน

**RQ2 — น้ำหนัก α กับ retrieval:** ทดสอบ 8 ค่า (`0, 0.01, 0.25, 0.5, 0.75, 1, 1.5, 2`) และ basic reference รวม 909 แถว nDCG@5 = 0.2636 และ MRR = 0.4495 ทุกค่า α; nDCG@10 อยู่ช่วง 0.291187–0.291654 และ MAP 0.171574–0.171716 ช่วง α = 0.5–1.5 ให้ nDCG@10 สูงสุดเท่ากันที่ 0.2917 ผลนี้เป็น retrieval sensitivity ภายใต้การตั้งค่านี้ และต่างจาก OAT ที่วัดค่าฟังก์ชันคะแนนอย่างเดียว

**RQ3 — Matching method (303 แถว):**

| Matching method | nDCG@5 | nDCG@10 | MAP | MRR |
|:---|---:|---:|---:|---:|
| Semantic (Soft) | 0.2636 | 0.2917 | 0.1717 | 0.4495 |
| Keyword (Graded) | 0.2670 | 0.2932 | 0.1739 | 0.4518 |
| Keyword (Hard) | 0.2675 | 0.2962 | 0.1762 | 0.4521 |

ที่ nDCG@10 ทั้งสามคู่ผ่าน Holm (family 3 คู่ต่อ metric): Soft vs Graded **0.0230**, Soft vs Hard **0.0025**, Graded vs Hard **0.0042** โดย Hard สูงกว่าใน run นี้ ส่วน nDCG@5 ไม่ผ่านทุกคู่ (`Holm p = 0.1982–0.2026`) ยังไม่ควรยืนยันว่า Hard เหนือกว่าโดยทั่วไป เพราะ qrels ใช้ automated keyword matching เช่นเดียวกัน

**RQ4 — Prior (202 แถว):** Severity Prior กับ Uniform Prior ให้ nDCG@5 = 0.2636, nDCG@10 = 0.2917, MAP = 0.1717, MRR = 0.4495 เท่ากันทุก metric ที่รายงาน ป้ายแขนระบุ `oracle-stratified eval only` จึงไม่ใช้สรุปประโยชน์ของ severity prior ต่อการใช้งานจริงโดยทั่วไป

**RQ5 — H2L filter OFF/ON (808 แถว):**

| Backbone | OFF nDCG@10 | ON nDCG@10 | OFF MAP | ON MAP |
|:---|---:|---:|---:|---:|
| bm25_only | 0.1380 | 0.2738 | 0.0611 | 0.1508 |
| naive_rag | 0.1189 | 0.1545 | 0.0622 | 0.0763 |
| hyde | 0.0206 | 0.0127 | 0.0086 | 0.0073 |
| basic | 0.1978 | 0.2917 | 0.1122 | 0.1717 |

ต้องจัดกลุ่มด้วยทั้ง `base_strategy` และ `h2l_filter` เนื่องจากรายงานอัตโนมัติสรุปบางตารางรวม OFF/ON ผลเปิด filter ตรงกับคู่ baseline/H2L ในตาราง 4.6 และใช้การแก้ multiple comparisons ของตาราง 4.7 ประกอบการตีความ โดยมีนัยสำคัญที่ nDCG@10 สำหรับ BM25, Dense และ Hybrid; HyDE ไม่ผ่าน ผล RQ5 นี้ไม่ใช่การทดสอบเฉพาะ G_neg ที่อยู่ในตาราง 4.4

> **ที่มา**: [`rq2_results.csv`](../../evaluation_results/ablation_current/rq2_results.csv), [`rq3_results.csv`](../../evaluation_results/ablation_current/rq3_results.csv), [`rq3_significance.csv`](../../evaluation_results/ablation_current/rq3_significance.csv), [`rq4_results.csv`](../../evaluation_results/ablation_current/rq4_results.csv), [`rq5_results.csv`](../../evaluation_results/ablation_current/rq5_results.csv)

---

## 4.6 การวิเคราะห์ผลรายกรณี (Case Studies)

### 4.6.1 เคสที่ดีขึ้นและเคสที่เกิด error propagation

ค่าต่อไปนี้อ่านจาก `proper_eval_current_k15/proper_eval_latest_cases.json` โดยจับคู่ด้วย case_id เดียวกัน ไม่ใช้ผลรายเคสของเดือนกันยายน

| Case ID | Detected codes | BM25 nDCG@10 | H2L-BM25 nDCG@10 | Basic nDCG@10 | H2L-hybrid nDCG@10 |
|:---|---:|---:|---:|---:|---:|
| ADV_003 | 1204, 0201 | 0.1772 | 0.9197 | 0.1846 | 1.0000 |
| ADV_004 | 0206 | 0.0000 | 0.0000 | 0.7654 | 0.0000 |
| IMPLICIT_051F27 | 0201 | 0.0000 | 0.0000 | 0.1528 | 0.0544 |
| FAMILY_001 | 0206, T74, 1605, 1604, 1601, 1001 | 0.5841 | 0.3951 | 0.3049 | 0.3254 |

`ADV_003` แสดงการยกอันดับเอกสารที่เกี่ยวข้องได้มากในทั้งสอง backbone ขณะที่ `ADV_004` แสดงความเสี่ยงเมื่อ detector ให้ `0206` แทน gold `1101`: การกรองหมวดจำกัด pool เหลือ 5 ชิ้นและ H2L-hybrid ลดลงเป็นศูนย์ จึงต้องรายงานทั้งกรณีที่ช่วยและกรณีที่เสียผล

### 4.6.2 การปรับคำอธิบายกลไกตามผลใหม่

`IMPLICIT_051F27` รอบนี้ไม่ได้ตรวจได้ gold `1102`/`1001` ครบทั้งสองรหัสตามตัวอย่างเดิม จึงถอนคำอธิบายเดิมที่ใช้เคสนี้ยืนยันการเชื่อม lexical gap ส่วน `FAMILY_001` ต้องอ่านจำนวนรหัสและคะแนนจากตารางปัจจุบัน ไม่ใช้คำอธิบายเดิมว่าตรวจได้ 17 รหัส และยังไม่ใช้ผลแบ่งกลุ่ม ≥11 รหัสของ run เก่าเพื่อยืนยัน prior dilution ใน run นี้

ความต่างระหว่าง `expand-*` กับ `h2l-*` ในตาราง 4.6 รองรับการแยกผลเชิงพรรณนาระหว่าง candidate/query processing กับ scoring แต่การระบุสาเหตุของความผิดพลาดรายเคสต้องตรวจ trace และไม่ถือว่ารหัสที่ไม่ตรง gold ทุกตัวเป็น false positive ทางคลินิกโดยอัตโนมัติ

### 4.6.3 False Positive Cases (Polarity Gate แก้ได้)

**Case ID: NEG_SH_NEG** (split: test, polarity_type: self, severity: high)
```
Text: "ผู้ป่วยไม่มีอาการซึมเศร้า ไม่เคยคิดทำร้ายตัวเอง ไม่เคยพยายามฆ่าตัวตาย
       สุขภาพจิตปกติดี"                                    (85 อักขระ)

ค่า Gate ที่วัดได้จริงต่อรหัส:
  X60-X84 (ทำร้ายตัวเอง/ฆ่าตัวตาย):  G_neg = 0.40, G_len = 1.00, G_sub = 1.00 → G_total = 0.40
  F32     (ซึมเศร้า):                 G_neg = 0.40, G_len = 1.00, G_sub = 1.00 → G_total = 0.40

  จำนวนรหัสที่ถูกลดคะแนน: 2 / 2        ผลการประเมิน: correct = true
```

**ทำไมทำงานได้**: ข้อความนี้เป็น full negation คือปฏิเสธทุกปัญหาที่กล่าวถึงในประโยคเดียวกัน กลไก Clause-Boundary Segmentation จับคำปฏิเสธ ("ไม่มี", "ไม่เคย") ได้ภายในหน้าต่างบริบทของทั้งสองรหัส ค่า `G_neg = 0.40` เกิดจาก `NEG_LAMBDA = 0.6` และการที่ทุก mention ของรหัสนั้นถูกปฏิเสธ จึงลดน้ำหนักได้เต็มตามกลไกที่ implement ใน [`h2l/core.py`](../../h2l/core.py)

**ข้อสังเกตสำคัญ**: gate ทำงานได้ดีในกรณี full negation แต่พลาดกรณี **partial negation** ที่ปฏิเสธปัญหาชุดหนึ่งแต่ยืนยันอีกชุดในข้อความเดียวกัน (8 จาก 18 เคสปฏิเสธ ดูตารางที่ 4.5) ในเคสกลุ่มนั้น $G_{neg} = 1.00$ ทุกรหัส เพราะคำปฏิเสธอยู่นอกหน้าต่างของรหัสเป้าหมาย นี่คือข้อจำกัดเชิงโครงสร้างของ gate ระดับประโยค ไม่ใช่การตั้งค่าพารามิเตอร์ที่ผิด

> **ที่มาของตัวเลข**: [`evaluation_results/sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json) ฟิลด์ `per_case` ของ `NEG_SH_NEG` (บันทึก `g_neg_details` และ `g_full_details` ต่อรหัสไว้ทุกเคส)

---

## 4.7 Adversarial Stress Test (21 hard cases)

### 4.7.1 ลักษณะของ Adversarial Cases

ชุด adversarial ในชุดทดสอบมี 21 เคส (`ADV_001`–`ADV_020` และ `ADV_TEMPORAL_ACTOR_001`) ทุกเคสอยู่ใน test split และมี `category = adversarial_l2_test` เคสเหล่านี้ออกแบบให้มีคีย์เวิร์ดของปัญหาปรากฏในข้อความ แต่ **ไม่ใช่ปัญหาของผู้รับบริการ** เพื่อทดสอบว่าระบบแยกแยะบริบทได้หรือไม่ จำแนกตามกลไกลวงได้ดังนี้

**ตารางที่ 4.15: Adversarial Case Types (จำแนกจากข้อความจริงทั้ง 21 เคส)**

| กลไกลวง | จำนวน | คำอธิบาย | ตัวอย่างเคส |
|:---|---:|:---|:---|
| **Media / Occupational Exposure** | 8 | คีย์เวิร์ดมาจากข่าว สื่อ เอกสารอบรม หรือบทบาททางอาชีพ | `ADV_009` (ครูใช้คลิปจำลองการทำร้ายร่างกายในการอบรม), `ADV_002` (อ่านข่าวยาเสพติด) |
| **Actor Attribution** (ปัญหาเป็นของบุคคลอื่น) | 7 | คีย์เวิร์ดหมายถึงญาติหรือผู้ป่วยรายอื่น ไม่ใช่ผู้รับบริการ | `ADV_008` (โรคจิตเภทเป็นการวินิจฉัยของพี่ชาย), `ADV_018` (สามีเป็นมะเร็งปอด) |
| **Explicit Self-Negation** | 3 | ผู้รับบริการปฏิเสธปัญหานั้นโดยตรง | `ADV_011` (ยืนยันว่าไม่ดื่มสุรา), `ADV_015` (ยืนยันว่าไม่ได้ถูกทำร้าย) |
| **Temporal Past-Resolved** | 3 | ปัญหาเกิดในอดีตและคลี่คลายแล้ว | `ADV_001` (เคยคิดฆ่าตัวตายเมื่อสิบปีก่อน แต่ปัจจุบันหายดี) |

> การจำแนกข้างต้นทำจากการอ่านข้อความจริงทั้ง 21 เคส และครอบคลุมทุกเคสแบบไม่ซ้ำซ้อน (7 + 8 + 3 + 3 = 21) หลายเคสมีกลไกลวงซ้อนกัน จึงจัดตามกลไกที่เด่นที่สุดในข้อความ

ทุกเคสมี gold label เป็นปัญหาจริงที่แฝงอยู่ (เช่น `ADV_009` = `1002` หนี้นอกระบบ) ดังนั้นระบบต้องทั้ง **ปฏิเสธคีย์เวิร์ดลวง** และ **จับปัญหาจริง** พร้อมกัน

### 4.7.2 ผลลัพธ์บน Adversarial Set

**ตารางที่ 4.16: Retrieval บน adversarial_test (21 เคส, detected, top_k = 15)**

**bm25_only → h2l-bm25**

| Metric | bm25_only | h2l-bm25 | Δ |
|:---|---:|---:|---:|
| nDCG@5 | 0.0935 | 0.2335 | +0.1400 |
| nDCG@10 | 0.1097 | 0.2864 | +0.1767 |
| MAP | 0.0661 | 0.1943 | +0.1282 |
| MRR | 0.1704 | 0.3762 | +0.2058 |

Win/Tie/Loss ที่ nDCG@10 = **13 / 8 / 0**

**basic → h2l-hybrid**

| Metric | basic | h2l-hybrid | Δ |
|:---|---:|---:|---:|
| nDCG@5 | 0.1700 | 0.3080 | +0.1380 |
| nDCG@10 | 0.1897 | 0.3336 | +0.1439 |
| MAP | 0.1506 | 0.2513 | +0.1007 |
| MRR | 0.3156 | 0.4667 | +0.1511 |

Win/Tie/Loss ที่ nDCG@10 = **12 / 8 / 1**

ค่าทั้งหมดเป็นกลุ่มย่อยจาก run หลักบน automated corpus qrels จึงยังไม่ใช่หลักฐานความปลอดภัยหรือ human judgment ไม่รายงาน raw p ของ snapshot เดิมซ้ำ และไม่สรุปว่าไม่มี loss เพราะ run ปัจจุบันมีเคสแย่ลงด้วย

ผล gate ablation บน 21 เคสเดียวกันรายงานแยก: target preservation **20/21 (95.24%)**, false-trigger contextual suppression **4/20 (20.00%)**, joint pass **3/20 (15.00%)** ตัวหารต่างกันเพราะกรณีไม่มี false-trigger code ไม่เข้าการวัด suppression/joint

> **ที่มา**: [`proper_eval_latest_cases.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json), [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) และ [`polarity_gate_ablation_20261204.json`](../../evaluation_results/polarity_gate_ablation_20261204.json)

### 4.7.3 Failure Cases

> ⚠️ **ตารางที่ 4.17 ถูกถอนออก (Retracted)**
>
> ตารางเดิมระบุว่า H2L ล้มเหลว 3 จาก 20 เคส คือ `ADV_003` (triple negation, "ไม่ได้ไม่...แต่ไม่..."), `ADV_012` (sarcasm, "ดีมากเลย (แดกดัน)") และ `ADV_018` (cultural idiom, "เมาท์เตี้ยน้ำตื้น") การตรวจสอบข้อความจริงในชุดข้อมูลพบว่า **ไม่มีเคสใดตรงกับคำบรรยายนั้น**:
>
> * `ADV_003` = "ผู้รับบริการถูกเลิกจ้างจากงานพยาบาลหลังหน่วยงานปรับลดบุคลากร ในประวัติการทำงานเคยดูแลผู้ป่วยโรคจิต ปัจจุบันไม่มีรายได้และกำลังสมัครงานใหม่" (occupational distractor ไม่ใช่ triple negation)
> * `ADV_012` = "มารดาพาบุตรเข้ารับการบำบัดยาบ้า ย้ำว่าตนเองไม่ใช้ยาเสพติด แต่ต้องดูแลผู้ป่วยสารเสพติดที่บ้านคนเดียวและเครียดดูแล" (actor attribution ไม่ใช่ sarcasm)
> * `ADV_018` = "สามีของผู้รับบริการเป็นมะเร็งปอดและอยู่ระหว่างรักษา แต่ผู้รับบริการไม่มีโรคดังกล่าว ต้องดูแลผู้ป่วยเรื้อรังคนเดียวจนเหนื่อยดูแล" (actor attribution ไม่ใช่ idiom)
>
> ไม่มีคำว่า "เมาท์เตี้ยน้ำตื้น" หรือข้อความแดกดันปรากฏในชุดข้อมูลเลย ตารางนี้จึงถูกถอนออกทั้งตาราง
>
> **ข้อจำกัดที่พบจริงบนชุด adversarial**: automated qrels ให้ผล 13/8/0 สำหรับ BM25 → H2L+BM25 และ 12/8/1 สำหรับ Basic hybrid → H2L-hybrid ที่ nDCG@10 แต่ไม่ควรตีความเป็นเพดานความปลอดภัยหรือความถูกต้องเชิงคลินิก เพราะ human judgment ครอบคลุมเพียงบางคู่ของชุด adversarial และ qrels หลักยังมีความเสี่ยง circularity

---

## 4.8 ผลการประเมินความเกี่ยวข้องโดยผู้เชี่ยวชาญ

การประเมินนี้ใช้เอกสาร 100 คู่จาก pool 5,497 คู่ และมี 5 คู่ซ้ำเพื่อวัดความสม่ำเสมอ
ผู้ประเมินทั้งสามคนให้คะแนนครบ 105 แถว ใช้มาตรา 0 (ไม่เกี่ยวข้อง), 1 (เกี่ยวข้องบางส่วน)
และ 2 (เกี่ยวข้องตรงประเด็น) โดยรวมคะแนนของคู่ซ้ำครั้งแรกในการคำนวณ agreement

**ตารางที่ 4.22: ความสอดคล้องระหว่างผู้ประเมินเอกสาร (n = 100 คู่ไม่ซ้ำ)**

| ตัวชี้วัด | ผลลัพธ์ |
|:---|---:|
| Fleiss' κ (ผู้ประเมิน 3 คน, unweighted) | **0.5089** |
| ความเห็นตรงกันทั้งสามคน | 56/100 (56.0%) |
| Cohen's κ A--B | 0.4941 |
| Cohen's κ A--C | 0.5491 |
| Cohen's κ B--C | 0.6729 |
| ความสอดคล้องภายใน A จากคู่ซ้ำ | 2/5 (40.0%) |
| ความสอดคล้องภายใน B จากคู่ซ้ำ | 3/5 (60.0%) |
| ความสอดคล้องภายใน C จากคู่ซ้ำ | 4/5 (80.0%) |

กฎ consensus ที่กำหนดไว้ล่วงหน้าให้เสียงข้างมาก 96 คู่ และใช้ค่ามัธยฐานเมื่อทั้งสามคนให้
คะแนนต่างกัน 4 คู่ การกระจายของ consensus คือ 0 จำนวน 29 คู่, 1 จำนวน 20 คู่ และ 2 จำนวน 51 คู่
เมื่อเทียบกับ keyword judge เดิม พบความตรงกันแบบดิบ 32.0% และ Cohen's κ แบบถ่วงน้ำหนักเชิงเส้น
เท่ากับ 0.0037 (ความตรงกันแบบถ่วงตามสัดส่วนของ pool เท่ากับ 34.78%)

ผลนี้ชี้ว่า keyword judge เดิมกับการตัดสินโดยผู้เชี่ยวชาญให้ป้ายต่างกันมาก ขณะที่ผู้ประเมิน
มีความสอดคล้องกันระดับปานกลาง จึงเป็นหลักฐานสนับสนุนการตรวจสอบ circularity ของ automated qrels อย่างไรก็ตาม human qrels ที่สร้างขึ้นมี
ขอบเขตเพียง 100 คู่ (1.82% ของ pool) และมี 51 เคสที่มี chunk เกี่ยวข้องอย่างน้อยหนึ่งรายการ
จึงยังไม่ใช้แทน automated qrels ในตาราง retrieval 4.6–4.8 และยังไม่ควรนำ Fleiss' κ
ไปตีความเป็นเพดานความถูกต้องของ L1/L2 detector

> **ที่มา**: [`evaluation_results/relevance_judgment_agreement.json`](../../evaluation_results/relevance_judgment_agreement.json), [`evaluation_results/corpus_qrels_human.json`](../../evaluation_results/corpus_qrels_human.json) และแบบฟอร์มผู้ประเมินใน [`human_evaluation/relevance_judgment/`](../../human_evaluation/relevance_judgment/)

## 4.9 สรุปบท

### 4.9.1 สรุปผลการทดลองปัจจุบัน

- Retrieval ครบ **12 กลยุทธ์ × 101 เคส** ใน 5 การตั้งค่า (6,060 case-evaluations): H2L-hybrid ให้ nDCG@15 **0.3103**, MAP **0.1717**, MRR **0.4495** บน detected/top-15 เทียบ basic **0.2113 / 0.1122 / 0.3614**; expansion control ให้ผลใกล้ H2L-hybrid มาก จึงยังไม่อ้างผลดีขึ้นทั้งหมดว่าเกิดจาก scoring เพียงอย่างเดียว
- Baseline vs H2L ผ่าน Holm **11/16** tests: BM25 4/4, Hybrid 4/4, Dense 3/4 (MRR `p_holm = 0.2319`), HyDE 0/4; ไม่ใช่ผลทดสอบ H2L vs expand โดยตรง
- RQ1: No detection → L1-only ผ่าน 3/10; No detection → L1+L2 ผ่าน 6/10; L1-only → L1+L2 ผ่าน **0/10** หลัง Holm family 30 แม้ค่าเฉลี่ยดีขึ้น
- RQ2–RQ5: retrieval α เปลี่ยนผลน้อย; Keyword Hard สูงกว่า Soft ที่ nDCG@10 ภายใต้ qrels อัตโนมัติ; severity/uniform prior เท่ากันในการตั้งค่า oracle-stratified; filter ON ช่วย BM25, Dense และ Hybrid ส่วน HyDE ไม่ผ่านนัยสำคัญ
- RQ6: ไม่พบการลด nDCG อย่างมีนัยสำคัญหลัง Holm ทั้ง 14 tests (`p = 1.0`) โดยผลใช้ returned-pool normalization; Margin-off เปลี่ยน nDCG@10 **0.4219 → 0.4205** จึงไม่ใช่ผลเท่ากันทุก variant ทุก metric
- Polarity: Accuracy **82.18% → 88.12%**, NDR **0% → 55.56%**, FPR **0% → 4.82%**; 8 partial-negation cases ยังพลาดและ adversarial joint pass เพียง 3/20
- L2: Typhoon 8B Macro-F1 **42.45%**, Exact Match **24.75%**; Gemma 4B **39.74% / 16.83%** ความต่าง Exact Match ผ่าน Holm (`0.0234`) แต่ F1 ไม่ผ่าน (`0.1707`); median L2 latency **25.88 / 14.15 วินาที** และยังไม่มีผลหลายรอบสำหรับวัดเสถียรภาพ
- OAT sensitivity เป็น **score_function_oat** บน train 115/125 เคส (`retrieval_executed = false`): α₀ และ T_base มีความไวสูง ส่วน m/β ไม่ถูกกระตุ้น

### 4.9.2 คำตอบต่อคำถามการวิจัย

H2L ภายใต้การตั้งค่านี้ช่วย retrieval เหนือ baseline สำหรับ BM25 และ Hybrid รวมถึงบาง metrics ของ Dense แต่ประโยชน์ขึ้นกับ backbone และการขยายคำค้น การทดลอง control arms ชี้ว่าสาย Hybrid ได้ผลส่วนใหญ่ก่อนการปรับคะแนน H2L ส่วน HyDE แม้สร้างข้อความจริงครบ 101 เคสโดยไม่มี fallback ก็ยังให้ผลต่ำและไม่พบความต่างอย่างมีนัยสำคัญ

Polarity gate ช่วยตรวจปฏิเสธเต็มประโยคและเพิ่ม accuracy แต่ยังเสีย FPR 4.82% และพลาด partial negation จึงเป็นกลไกสนับสนุนการทบทวน ไม่ใช่หลักฐานรับรองความปลอดภัยทางคลินิก

### 4.9.3 ข้อจำกัดของหลักฐาน

1. มี test case_id ต่างกัน 101 เคส โดยเคส augmentation อาจอยู่ใน source family เดียวกัน จึงไม่ถือว่าเป็นตัวอย่างอิสระทั้งหมด และไม่ใช่ 6,060 เคสใหม่จากการรันหลายการตั้งค่า; L2 และ benchmark เป็น single run จึงยังไม่ประเมินความผันผวนข้ามรอบ
2. Automated corpus qrels ใช้ taxonomy keywords ร่วมกับ query expansion และ 18 queries ไม่มี relevant grade บวก จึงมี circularity และข้อจำกัดของ coverage; human relevance 100 คู่ยังไม่แทน qrels ครบคลังหรือเป็น gold ของ detector
3. รหัส F91 ของ `MENTAL_008` และ `MENTAL_008_PAR_01` ยังรอ adjudication; ผล L1 snapshot เดิมและผล expert relevance เดิมต้องอ่านแยกจาก rerun ปัจจุบัน
4. RQ6 ใช้ returned-pool normalization; RQ4 เป็น oracle-stratified; OAT ไม่รัน retrieval ต้องรักษาขอบเขตเหล่านี้เมื่อสรุปผล
5. คลังมี 896 chunks จากเอกสารต้นทาง 14 ฉบับ กระจุกใน 3 ฉบับ 861 chunks (96.1%); บางกรณี H2L กรองเหลือเพียง 5–6 ชิ้น ความผิดของ detector จึงส่งต่อสู่ retrieval ได้
6. ยังไม่มี user study เพื่อยืนยันประโยชน์ต่อผู้ปฏิบัติงาน และขนาดไฟล์โมเดลไม่ใช่การวัด VRAM/peak memory

### 4.9.4 บัญชีหลักฐานสำหรับสร้างซ้ำ

ตารางต่อไปนี้ระบุ SHA-256 12 ตำแหน่งแรกของไฟล์จริงที่ใช้ตรวจทาน ไม่ใช้ชื่อไฟล์อย่างเดียวเพื่อยืนยัน revision

| Artifact | Path | SHA-256 (12) |
|:---|---:|---:|
| Ground truth | data/expanded_ground_truth.json | 6fff5a0451a4 |
| Taxonomy | data/problem_codes.json | 115882e9d9cf |
| Automated corpus qrels | evaluation_results/automated_corpus_qrels_current.json | 41b116add167 |
| Ground-truth audit | evaluation_results/ground_truth_audit.json | 25cee1b2bbe7 |
| Retrieval detected top-15 | evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json | 0bc91ea0e9b3 |
| Retrieval tables | evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json | 2434df9ca5f8 |
| Retrieval detected top-5 | evaluation_results/proper_eval_current_k5/proper_eval_latest_cases.json | 0fdcbaae99b4 |
| Retrieval detected top-10 | evaluation_results/proper_eval_current_k10/proper_eval_latest_cases.json | 35d4844b65f3 |
| Retrieval detected top-20 | evaluation_results/proper_eval_current_k20/proper_eval_latest_cases.json | 004bcf09f464 |
| Gold-problem reference | evaluation_results/proper_eval_current_gold/proper_eval_latest_cases.json | b589fc9f9150 |
| L2 comparison | evaluation_results/model_comparison/l2_model_comparison_current.json | b6115918c470 |
| RQ1 | evaluation_results/rq1_current/rq1_results.csv | cccf82b8fe1b |
| RQ1 pairwise Holm | evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json | 277f7ec3ee18 |
| RQ2 | evaluation_results/ablation_current/rq2_results.csv | be4aa0b09671 |
| RQ3 | evaluation_results/ablation_current/rq3_results.csv | 1edebd673679 |
| RQ4 | evaluation_results/ablation_current/rq4_results.csv | b60781765e66 |
| RQ5 | evaluation_results/ablation_current/rq5_results.csv | 380e81550aeb |
| RQ6 | evaluation_results/ablation_current/rq6_results.csv | 36a0128b8fd3 |
| Sentence polarity | evaluation_results/sentence_polarity_latest.json | 165eafb2f2d3 |
| Gate ablation | evaluation_results/polarity_gate_ablation_20261204.json | 2953b0500b01 |
| OAT sensitivity | sensitivity_results/sensitivity_raw.csv | e282b5ab74fc |
| OAT metadata | sensitivity_results/run_metadata.json | a96af1d76d50 |
| Human agreement | evaluation_results/relevance_judgment_agreement.json | e0e35c235707 |

บัญชี Ground-truth audit เป็น audit snapshot ที่ไม่มี source digest ของ GT รุ่นหลัง migration อยู่ภายใน จึงใช้ยืนยันเฉพาะสิ่งที่ audit บันทึกไว้ ไม่แทนการตรวจ hash ของ GT ปัจจุบัน

บทถัดไปอภิปรายผลภายใต้ขอบเขตเหล่านี้และเสนอแนวทางพัฒนาต่อ

---

## 4.10 เอกสารอ้างอิงประจำบทที่ 4 (References - APA 7th Edition)

Johnson, A. E., Pollard, T. J., Shen, L., Lehman, L. W. H., Feng, M., Ghassemi, M., Moody, B., Szolovits, P., Celi, L. A., & Mark, R. G. (2016). MIMIC-III, a freely accessible critical care database. *Scientific Data*, 3(1), 160035. https://doi.org/10.1038/sdata.2016.35

Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159–174. https://doi.org/10.2307/2529310

Li, F., & Yu, H. (2020). ICD coding from clinical text using multi-filter residual convolutional neural network. In *Proceedings of the AAAI Conference on Artificial Intelligence*, 34(05), 8180–8187. https://doi.org/10.1609/aaai.v34i05.6331

Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). Effective convolutional attention network for multi-label clinical document classification. In *Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing* (pp. 5941–5953). https://doi.org/10.18653/v1/2021.emnlp-main.481

Mullenbach, J., Wiegreffe, S., Duke, J., Sun, J., & Eisenstein, J. (2018). Explainable prediction of medical codes from clinical text. In *Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long Papers)* (pp. 1101–1111). https://doi.org/10.18653/v1/N18-1100

Pipatanakul, K., Pora, P., Siripornpibul, P., Suwannagate, S., & Chuangsuwanich, E. (2024). Typhoon: Thai large language models. *arXiv preprint arXiv:2412.13702*.

Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond the imitation game: Quantifying and extrapolating the capabilities of language models. In *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics* (pp. 444–456). https://doi.org/10.18653/v1/2020.acl-main.414
