# บทที่ 6: ภาคผนวก (Appendices)

---

## โครงสร้างภาคผนวก

ภาคผนวกนี้รวบรวมข้อมูลเสริมที่สนับสนุนเนื้อหาหลักในบทที่ 1-5 แบ่งเป็น 7 ส่วนหลัก:

---

## ภาคผนวก ก: แผนภาพและสูตรทางเทคนิค (Technical Diagrams and Formulas)

### ก.1 สถาปัตยกรรมระบบ H2L (H2L Architecture)
- **แผนภาพที่ ก.1:** สถาปัตยกรรมระดับสูง (High-Level Architecture)
  - ที่มา: [`md_report/diagrams/diagram_h2l_architecture.md`](../diagrams/diagram_h2l_architecture.md)
  - เนื้อหา: Pipeline ทั้งระบบตั้งแต่ input → L1 Detection → L2 Validation → Query Expansion → Retrieval → H2L Scoring → Output
  - สูตร H2L Scoring รวม 5 features: detection confidence, document-problem match, Bayesian prior, IDF specificity, polarity gate

### ก.2 กลไก L1 และ L2 Detection (Detection Mechanisms)
- **แผนภาพที่ ก.2:** L1 Context-Aware Detection Flow
  - ที่มา: [`md_report/diagrams/diagram_L1_L2.md`](../diagrams/diagram_L1_L2.md) ส่วน L1
  - เนื้อหา: Keyword matching → Context validation (actor, negation, temporal) → Confidence scoring → Detection level (L1 / L1-NeedsValidation)

- **แผนภาพที่ ก.3:** L2 Semantic Validation และ Implicit Discovery
  - ที่มา: [`md_report/diagrams/diagram_L1_L2.md`](../diagrams/diagram_L1_L2.md) ส่วน L2
  - เนื้อหา: เงื่อนไขเรียก L2, validation prompt structure, JSON schema, implicit scan logic

### ก.3 Context Multiplier และ Polarity Gates (Context Rules)
- **แผนภาพที่ ก.4:** Context Multiplier สำหรับรหัสเฉพาะ
  - ที่มา: [`md_report/diagrams/diagram_context_multiplier_fixed.md`](../diagrams/diagram_context_multiplier_fixed.md)
  - เนื้อหา: กฎเฉพาะรหัส 0102 (ความรุนแรงคู่สมรส), T74 (ทารุณกรรม), X60-X84 (ทำร้ายตัวเอง), F43.2 (adjustment disorder)
  - สูตรคำนวณ confidence และตัวอย่างการคำนวณจริง

- **แผนภาพที่ ก.5:** Polarity Gate Components
  - เนื้อหา: $G_{neg}$ (negation gate), $G_{len}$ (length gate), $G_{sub}$ (subject gate)
  - สูตรและค่าพารามิเตอร์: `NEG_LAMBDA = 0.6`, `SUB_LAMBDA = 0.85`, `SUB_REPORTED_LAMBDA = 0.70`

### ก.4 ตัวอย่าง 6 กรณีของ Context Multiplier
- **แผนภาพที่ ก.6:** กรณีศึกษา Context Multiplier 6 รูปแบบ
  - ที่มา: [`md_report/diagrams/diagram_6_cases_context_multiplier.md`](../diagrams/diagram_6_cases_context_multiplier.md)
  - เนื้อหา: ตัวอย่างเชิงสอนที่ยาวเกินเนื้อหาหลัก แสดงการทำงานของ context rules ในสถานการณ์ต่าง ๆ

---

## ภาคผนวก ข: Taxonomy ฉบับสมบูรณ์ (Complete Problem Taxonomy)

### ข.1 โครงสร้าง Taxonomy
- จำนวนกลุ่มหลัก: 34 categories
- จำนวนรหัสย่อย: 202 codes
- แหล่งที่มา: ดัดแปลงจาก ICD-10/11 และเอกสารแนวทางปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์

### ข.2 รายการรหัสทั้งหมด (All 202 Codes)
**ตารางที่ ข.1:** รหัสปัญหาทางสังคมสงเคราะห์ทั้งหมด

| รหัส | ชื่อปัญหา | Category | Severity | จำนวน Keywords | ตัวอย่าง Keywords |
|:---|:---|:---|:---:|:---:|:---|
| 0101 | ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส | 01: คู่สมรส | 2 | 15 | ทะเลาะ, ขัดแย้ง, หย่า |
| 0102 | การใช้ความรุนแรงระหว่างคู่สมรส | 01: คู่สมรส | 4 | 12 | ตบตี, ทำร้าย, ทุบตี |
| ... | ... | ... | ... | ... | ... |

> **ที่มา**: [`data/problem_codes.json`](../../data/problem_codes.json) (SHA-256: `581ae6ec8c40...`)
> 
> **หมายเหตุ**: ตารางฉบับเต็มจัดเรียงตาม category แล้วเรียงตาม code ภายในแต่ละกลุ่ม

### ข.3 การกระจายของรหัสในชุดข้อมูล
**ตารางที่ ข.2:** รหัสที่พบบ่อยสุด Top 20 ในชุดข้อมูล 226 เคส

| อันดับ | รหัส | ชื่อ | จำนวนครั้ง | สัดส่วน |
|:---:|:---|:---|:---:|:---:|
| 1 | 1001 | ไม่มีรายได้/รายได้ไม่เพียงพอ | 87 | 38.5% |
| 2 | 0201 | ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก) | 64 | 28.3% |
| 3 | T74.1 | ถูกทำร้ายร่างกาย | 52 | 23.0% |
| ... | ... | ... | ... | ... |

---

## ภาคผนวก ค: ชุดข้อมูลและการประเมินผล (Dataset and Evaluation Details)

### ค.1 รายละเอียดชุดข้อมูล
**ตารางที่ ค.1:** สรุปลักษณะชุดข้อมูล

| Characteristic | Train Split | Test Split | รวม |
|:---|:---:|:---:|:---:|
| จำนวนเคส | 125 | 101 | 226 |
| เคสต้นฉบับ | 58 | 34 | 92 |
| เคส augmented | 67 | 67 | 134 |
| ความยาวเฉลี่ย (อักขระ) | 223 | 181 | 204 |
| Median (อักขระ) | 209 | 146 | 206 |
| จำนวนรหัสเฉลี่ย | 2.64 | 2.41 | 2.54 |
| Median รหัส | 3 | 2 | 2 |

> **ที่มา**: [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) (SHA-256: `05d0937b2d90...`)

### ค.2 การแบ่งชุดข้อมูล (Train-Test Split Strategy)
- **วิธีการ**: Family-level split เพื่อป้องกัน data leakage
- **อัตราส่วน**: ประมาณ 55:45 (ตามจำนวนครอบครัว)
- **การตรวจสอบ**: ไม่มีครอบครัวใดที่ปรากฏทั้งใน train และ test

### ค.3 ประเภทของเคส Augmented
**ตารางที่ ค.2:** การกระจายของเคส augmented ตามประเภท

| ประเภท | จำนวน | คำอธิบาย |
|:---|:---:|:---|
| Paraphrase | 44 | ถอดความเคสต้นฉบับ |
| Complexity escalation | 10 | เพิ่มความซับซ้อน |
| Complexity reduction (SIM_*) | 10 | ลดความซับซ้อน |
| Adversarial (ADV_*) | 20 | เคสที่มีคีย์เวิร์ดลวง |
| Negation/Polarity (NEG_*) | 18 | ทดสอบประโยคปฏิเสธ |
| Short/Tiny | 8 | ทดสอบ length gate |
| Implicit reasoning | 5 | ปัญหาแอบแฝง |
| อื่น ๆ | 19 | เคสเฉพาะทาง |

---

## ภาคผนวก ง: ผลการทดลองเพิ่มเติม (Supplementary Experimental Results)

### ง.1 ผลการตรวจจับรายเคส (Per-Case Detection Results)
**ที่มา**: [`evaluation_results/detection_snapshot_typhoon8b_20260911.json`](../../evaluation_results/detection_snapshot_typhoon8b_20260911.json)

ตัวอย่างโครงสร้าง JSON:
```json
{
  "case_id": "CHILD_004",
  "detected_problems": [
    {
      "code": "1601",
      "confidence": 0.7457,
      "matched_keywords": ["สุรา", "ดื่มสุรา"],
      "evidence_spans": [...],
      "detection_level": "L1",
      "review_status": "confirmed"
    }
  ]
}
```

### ง.2 ผล Retrieval รายเคส (Per-Case Retrieval Results)
**ที่มา**: [`evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json`](../../evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json)

### ง.3 ผล Polarity Gate รายเคส
**ที่มา**: [`evaluation_results/sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json)

**ตารางที่ ง.1:** ตัวอย่างผล Polarity Gate 5 เคส

| Case ID | Text Length | G_neg | G_len | G_sub | G_total | Correct? |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| NEG_SH_NEG | 85 | 0.40 | 1.00 | 1.00 | 0.40 | ✓ |
| NEG_MM_NEG_V2 | 142 | 0.40 | 1.00 | 1.00 | 0.40 | ✓ |
| NEG_LH_POS_V2 | 187 | 1.00 | 1.00 | 1.00 | 1.00 | ✗ (partial) |
| ... | ... | ... | ... | ... | ... | ... |

---

## ภาคผนวก จ: การทำซ้ำผลการวิจัย (Reproducibility Guide)

### จ.1 สภาพแวดล้อมและการติดตั้ง
**ที่มา**: [`docs/REPRODUCING_RESULTS.md`](../../docs/REPRODUCING_RESULTS.md)

```bash
# การตรวจสอบ checksums
shasum -a 256 data/expanded_ground_truth.json   # 05d0937b2d90...
shasum -a 256 data/problem_codes.json           # 581ae6ec8c40...
```

### จ.2 คำสั่งสร้างตารางในบทที่ 4

**ตารางที่ จ.1:** คำสั่งสำหรับแต่ละตาราง

| ตาราง | คำสั่ง | เวลาโดยประมาณ | Artifact |
|:---|:---|:---:|:---|
| 4.1, 4.3 | `python scripts/ground_truth_audit.py` | < 1 นาที | `ground_truth_audit.json` |
| 4.2, 4.2ข | `python evaluate_l1_variants.py` | ~2 นาที | `l1_variants_evaluation.json` |
| 4.4, 4.5 | `python eval/evaluate_sentence_polarity.py --gate-ablation` | ~2 นาที | `polarity_gate_ablation_*.json` |
| 4.6-4.8, 4.16 | `python eval/evaluate_h2l_proper.py --top-k 15` | ~8 ชั่วโมง | `proper_eval_latest_*.json` |
| 4.9, 4.10 | `python scripts/compare_l2_models.py --repeats 1` | ~2 ชั่วโมง | `l2_model_comparison_*.json` |
| 4.12 | `python eval/ablation_study.py --rq 6` | ~40 นาที | `rq6_results.csv` |
| 4.13 | `python eval/ablation_study.py --rq 1 --skip-baselines` | ~3 ชั่วโมง | `rq1_results.csv` |

### จ.3 ข้อจำกัดด้านการทำซ้ำ (Reproducibility Limitations)
1. **ชั้น L2 ไม่กำหนดผลตายตัว**: LLM ใช้ temperature > 0 จึงมีความแปรปรวนระหว่างรอบ
2. **Ollama tag เปลี่ยนได้**: การ pull โมเดลในเวลาต่างกันอาจได้เวอร์ชันต่าง
3. **Reranker รันบน CPU**: `BAAI/bge-reranker-v2-m3` ถูกบังคับให้รันบน CPU เพื่อหลีกเลี่ยง CUDA out-of-memory
4. **ไลบรารีตรึงเฉพาะขั้นต่ำ**: `requirements.txt` ไม่ pin minor version ของทุก dependency

---

## ภาคผนวก ฉ: Human Relevance Judgment (การประเมินโดยผู้เชี่ยวชาญ)

### ฉ.1 โปรโตคอลการประเมิน
- **จำนวนผู้ประเมิน**: 3 คน (A, B, C)
- **จำนวนคู่**: 100 คู่ + 5 คู่ซ้ำ = 105 แถวต่อผู้ประเมิน
- **มาตราส่วน**: 0 (ไม่เกี่ยวข้อง), 1 (เกี่ยวข้องบางส่วน), 2 (เกี่ยวข้องมาก)
- **กฎ consensus**: เสียงข้างมาก; ใช้ median เมื่อทั้งสามคนให้คะแนนต่างกัน

### ฉ.2 ผล Inter-Annotator Agreement
**ตารางที่ ฉ.1:** ความสอดคล้องระหว่างผู้ประเมิน

| ตัวชี้วัด | ค่า |
|:---|:---:|
| Fleiss' κ (3 คน, unweighted) | 0.5089 |
| ความเห็นตรงกันทั้งสามคน | 56/100 (56.0%) |
| Cohen's κ A--B (linear weighted) | 0.4941 |
| Cohen's κ A--C | 0.5491 |
| Cohen's κ B--C | 0.6729 |

> **ที่มา**: [`evaluation_results/relevance_judgment_agreement.json`](../../evaluation_results/relevance_judgment_agreement.json)

### ฉ.3 การเปรียบเทียบกับ Keyword Judge
- **ความตรงกันแบบดิบ**: 32.0%
- **Cohen's κ แบบถ่วงน้ำหนักเชิงเส้น**: 0.0037
- **ความตรงกันแบบถ่วงตามสัดส่วนของ pool**: 34.78%

**ตีความ**: Human consensus และ keyword judge ให้ป้ายต่างกันมาก ซึ่งสนับสนุนการตรวจสอบ circularity ของ automated qrels

---

## ภาคผนวก ช: รายการอักษรย่อและสัญลักษณ์ (List of Abbreviations and Symbols)

### ช.1 อักษรย่อ (Abbreviations)
| อักษรย่อ | ความหมายเต็ม | ความหมายภาษาไทย |
|:---|:---|:---|
| H2L | Hierarchy-to-Language | กรอบการเชื่อมโยงโครงสร้างหมวดหมู่กับภาษา |
| RAG | Retrieval-Augmented Generation | การสร้างข้อความที่เสริมด้วยการค้นคืน |
| BM25 | Best Matching 25 | อัลกอริทึมการค้นหาแบบน้ำหนักคำ |
| RRF | Reciprocal Rank Fusion | การรวมอันดับแบบส่วนกลับ |
| nDCG | Normalized Discounted Cumulative Gain | กำไรสะสมลดค่าแบบปรับมาตรฐาน |
| MAP | Mean Average Precision | ความแม่นยำเฉลี่ยรวม |
| MRR | Mean Reciprocal Rank | อันดับส่วนกลับเฉลี่ย |
| NDR | Negation Detection Rate | อัตราการจับประโยคปฏิเสธ |
| FPR | False Positive Rate | อัตราบวกปลอม |

### ช.2 สัญลักษณ์ทางคณิตศาสตร์ (Mathematical Symbols)
| สัญลักษณ์ | ความหมาย |
|:---|:---|
| $P(p)$ | Bayesian prior ของปัญหา $p$ |
| $\Phi_i$ | Feature ที่ $i$ ในการรวมคะแนน |
| $G_{neg}$ | Negation gate |
| $G_{len}$ | Length gate |
| $G_{sub}$ | Subject gate |
| $S_{final}$ | คะแนนสุดท้ายหลังผ่าน H2L scoring |
| $\alpha$ | Adaptive strength parameter |

---

## สรุป

ภาคผนวกนี้รวบรวมข้อมูลเทคนิคที่สนับสนุนเนื้อหาหลัก โดยแบ่งเป็น:
- **ก-ข**: ข้อมูลทางเทคนิค (แผนภาพ, taxonomy, สูตร)
- **ค-ง**: ข้อมูลการทดลอง (ชุดข้อมูล, ผลการทดลอง)
- **จ**: การทำซ้ำผลการวิจัย
- **ฉ**: การประเมินโดยผู้เชี่ยวชาญ
- **ช**: อักษรย่อและสัญลักษณ์

ทุกตารางและแผนภาพระบุแหล่งที่มาและตำแหน่งไฟล์ เพื่อให้ตรวจสอบย้อนกลับได้
