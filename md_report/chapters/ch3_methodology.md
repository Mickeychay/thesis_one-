# บทที่ 3: วิธีดำเนินการวิจัยและการออกแบบระบบ H2L

การวิจัยนี้พัฒนาระบบ **H2L (Hierarchical Two-Level approach)** สำหรับตรวจจับปัญหาสังคมและค้นหาเอกสารที่เกี่ยวข้อง โดยเชื่อมโยงการตรวจจับปัญหา การตรวจสอบบริบท และการค้นคืนเอกสารเข้าไว้ในกระบวนการเดียว

---

## 3.1 โครงสร้างของบท

บทนี้แบ่งเป็น 3 ส่วนหลัก:

### ส่วนที่ 1: กรอบและภาพรวม (§3.1–3.3)
- โครงสร้างของบท
- วิธีดำเนินการวิจัย
- ภาพรวมสถาปัตยกรรมระบบ

### ส่วนที่ 2: กลไกของระบบ (§3.4–3.11)
เรียงตามลำดับการไหลของข้อมูลจริง:
1. เตรียมเอกสาร (§3.4)
2. ออกแบบ taxonomy (§3.5)
3. L1 Detection (§3.6)
4. L2 Validation (§3.7)
5. Retrieval Pipeline (§3.8)
6. H2L Scoring (§3.9)
7. Polarity Gates (§3.10)
8. ตัวอย่างผลลัพธ์ (§3.11)

### ส่วนที่ 3: การประเมินผลและสรุป (§3.12–3.13)
- วิธีการประเมินผล
- สรุปบท

**ตารางที่ 3.1: โครงสร้างบทที่ 3 และความเชื่อมโยงกับขั้นตอนการวิจัย**

| หัวข้อ | สาระสำคัญ | ขั้นตอนการวิจัย |
|:---|:---|:---|
| §3.1 โครงสร้างของบท | ภาพรวมและแนวทางการอ่าน | แนวทาง |
| §3.2 วิธีดำเนินการวิจัย | หลักคิดและกระบวนการ 6 ขั้นตอน | กรอบระเบียบวิธี |
| §3.3 ภาพรวมสถาปัตยกรรม | Pipeline, flow diagram, logic tree | ภาพรวมระบบ |
| §3.4 เตรียมข้อมูลเอกสาร | ทำความสะอาด, chunking, indexing | ขั้นตอนที่ 1 |
| §3.5 ออกแบบ taxonomy | โครงสร้างรหัสปัญหา, keywords, กฎ | ขั้นตอนที่ 2 |
| §3.6 L1 Detection | จับคำสำคัญ + context validation | ขั้นตอนที่ 3 (ส่วนแรก) |
| §3.7 L2 Validation | ตรวจสอบเชิงความหมาย + implicit detection | ขั้นตอนที่ 3 (ส่วนที่สอง) |
| §3.8 Retrieval Pipeline | Query expansion, dual-path, RRF | ขั้นตอนที่ 4 |
| §3.9 H2L Scoring | ปรับคะแนนด้วย problem features | ขั้นตอนที่ 5 (ส่วนแรก) |
| §3.10 Polarity Gates | กรองประโยคปฏิเสธและคลุมเครือ | ขั้นตอนที่ 5 (ส่วนที่สอง) |
| §3.11 ตัวอย่างผลลัพธ์ | ตัวอย่างจากการรันจริง | ตัวอย่างประกอบ |
| §3.12 การประเมินผล | ชุดข้อมูล, metrics, baselines, ablation | ขั้นตอนที่ 6 |
| §3.13 สรุปบท | สรุปพารามิเตอร์และค่าที่ใช้ | สรุป |

**ตารางที่ 3.1ก: ตำแหน่งแนะนำสำหรับแผนภาพใน `md_report/diagrams/`**

| ไฟล์แผนภาพ | ตำแหน่งในเนื้อหาหลัก | วิธีใช้ในเล่ม |
|:---|:---|:---|
| `diagram_h2l_architecture.md` | บทที่ 3 §3.3.1 หลังย่อหน้าอธิบาย Modular Pipeline | ภาพสถาปัตยกรรมหลัก ตั้งแต่ input ถึงผลลัพธ์ |
| `diagram_L1_L2.md` (ภาพ L1) | บทที่ 3 §3.6 หลัง §3.6.4 | เส้นทาง keyword, context gate และการส่งต่อ |
| `diagram_L1_L2.md` (ภาพ L2) | บทที่ 3 §3.7.1 หลังเงื่อนไขเรียก L2 | selective validation, safety net และ implicit scan |
| `diagram_context_multiplier_fixed.md` (ภาพรวมและกฎเฉพาะรหัส) | บทที่ 3 §3.6.2 | การดูบริบทและกฎของ 0102, T74, X60-X84 และ F43.2 |
| `diagram_context_multiplier_fixed.md` (สูตรคะแนนและตัวอย่าง) | บทที่ 3 §3.6.3–§3.6.4 | confidence calculation และ detection level |
| `diagram_context_multiplier_fixed.md` (ภาพหลัง L1) | บทที่ 3 §3.7.1 | fallback, L2 review และเกณฑ์ confidence สุดท้าย |
| `diagram_6_cases_context_multiplier.md` (overview) | บทที่ 3 §3.6.5 ก่อนกรณีรายข้อ | เปรียบเทียบทั้งหกกรณีในภาพเดียว |
| `diagram_6_cases_context_multiplier.md` (รายละเอียดทั้งหมด) | ภาคผนวก ก | เก็บตัวอย่างเชิงสอนที่ยาวเกินเนื้อหาหลัก |

ไฟล์ [`md_report/diagrams/PLACEMENT.md`](../diagrams/PLACEMENT.md) ระบุจุดแทรกและเหตุผลของแต่ละส่วนย่อยแบบเต็ม
เพื่อให้การจัดหน้า DOCX/LaTeX ใช้ตำแหน่งเดียวกัน

---

## 3.2 วิธีดำเนินการวิจัย

การวิจัยนี้แบ่งเป็น **6 ขั้นตอนหลัก**:

### ขั้นตอนที่ 1: การเตรียมข้อมูลและสร้าง Knowledge Base

**วัตถุประสงค์**: สร้างฐานเอกสารที่พร้อมค้นหาและฐานความรู้รหัสปัญหา

**กิจกรรม**:
1. รวบรวมเอกสารจากแหล่งข้อมูลที่เชื่อถือได้ (WHO, กระทรวงสาธารณสุข, วิชาการ)
2. ทำความสะอาดข้อความ (ลบตัวอักษรพิเศษ, normalize spaces)
3. แบ่งข้อความด้วย recursive chunking (สูงสุด 2,000 อักขระ, overlap 300 อักขระ)
4. สร้างดัชนี BM25 และ embeddings
5. ออกแบบ taxonomy 34 กลุ่มปัญหา, 202 รหัสย่อย

**ผลลัพธ์**:
- เอกสารต้นทาง 14 ฉบับ แตกเป็น 896 chunks พร้อมค้นหา
- Taxonomy พร้อม keywords และกฎเชิงบริบท

### ขั้นตอนที่ 2: พัฒนา L1 Context-Aware Detection

**วัตถุประสงค์**: สร้างกลไกตรวจจับปัญหาเบื้องต้นที่เข้าใจบริบท

**กิจกรรม**:
1. ใช้รายการ keywords ที่กำหนดไว้ใน taxonomy และตรวจสอบการแมตช์ตามขอบเขตคำ
2. สร้างกฎ actor/context validation
3. ออกแบบสูตรคำนวณ confidence
4. ประเมินกับชุด test 101 เคส โดยแยกผล L1/L2 ใน artifact

**ตัวอย่างกฎ**: ตรวจ actor และบริบทใกล้ keyword ก่อนส่ง candidate ต่อ
โดยค่าความเชื่อมั่นคำนวณจากฟังก์ชันใน `h2l/detector.py` และไม่ใช้ค่าคงที่
แทนผลของกฎทุกกรณี

**ผลลัพธ์**:
- L1 detector ที่จับ keyword + validate context
- Confidence score 0.05–0.95

### ขั้นตอนที่ 3: พัฒนา L2 Semantic Validation

**วัตถุประสงค์**: ตรวจสอบกรณีที่ L1 ไม่แน่ใจด้วย LLM

**กิจกรรม**:
1. เลือก LLM เฉพาะทางภาษาไทย (Typhoon 2 8B Instruct และ Gemma 3 4B, 8192 context)
2. ออกแบบ prompt สำหรับ validation
3. สร้าง JSON schema สำหรับ output
4. ประเมินกับชุด test 101 เคส; ใน artifact เปรียบเทียบโมเดลมี 90 เคสที่เรียก L2

**Validation Logic (ภาพรวม)**:
```
L1 candidate / conflict / implicit-scan condition
    ↓ เข้าเกณฑ์
Send to L2:
  "ตรวจสอบว่า '{problem}' ปรากฏในบริบทนี้จริงหรือไม่:
   {case_text}
   
   ตอบเป็น JSON:
   {
     'is_valid': true/false,
     'confidence': 0.0-1.0,
     'reasoning': 'เหตุผล...'
   }"
   
L2 Response:
  - is_valid=True → Keep, confidence ↑
  - is_valid=False → Remove หรือ confidence ↓
```

**ผลลัพธ์**:
- L2 validator สำหรับ candidate ที่ต้องทบทวน
- implicit problem discovery ภายใต้ allowlist ของ taxonomy และ evidence grounding

### ขั้นตอนที่ 4: สร้าง Retrieval Pipeline

**วัตถุประสงค์**: ค้นหาเอกสารที่เกี่ยวข้องด้วย baseline หลายแบบ

**กิจกรรม**:
1. สร้างดัชนี BM25 ด้วย `rank_bm25.BM25Okapi` ร่วมกับ PyThaiNLP newmm tokenizer
2. สร้าง `intfloat/multilingual-e5-base` embeddings (Dense, 768 มิติ) จัดเก็บใน LanceDB
3. พัฒนา HyDE generator
4. รวมผลด้วย RRF (Reciprocal Rank Fusion) และจัดอันดับใหม่ด้วย `BAAI/bge-reranker-v2-m3`

**Pipeline Flow**:
```
Query: "ปัญหาครอบครัว"
    ↓
Detected Problems: [1001, T74, Z61.0]
    ↓
Query Expansion: เพิ่มชื่อปัญหาและ keywords สูงสุดตาม `expand_query_with_problems()`
    ↓
    ├─→ BM25 → candidate สูงสุด 25
    ├─→ Dense → candidate สูงสุด 25
    └─→ HyDE → candidate ตามค่า top-k ของ baseline
    ↓
RRF Fusion → candidate สูงสุด 30
    ↓
Rerank → Top 15
```

**ผลลัพธ์**:
- 4 baseline strategies และแขน H2L ที่เกี่ยวข้อง
- Top-15 documents ต่อ query จาก artifact ที่รันครบ

### ขั้นตอนที่ 5: พัฒนา H2L Scoring + Polarity Gates

**วัตถุประสงค์**: ปรับคะแนนเอกสารด้วย problem features และกรองประโยคปฏิเสธ

ดำเนินการเป็นลำดับดังนี้:
1. รับคะแนนฐานจาก retrieval และ reranker
2. สร้างรายการปัญหาที่ตรวจพบพร้อม confidence, severity และหลักฐาน
3. ประเมินฟีเจอร์ 5 กลุ่ม ได้แก่ detection confidence, document-problem match, Bayesian prior, IDF specificity และ polarity gate
4. รวมฟีเจอร์ด้วยน้ำหนัก 0.35, 0.30, 0.15, 0.10 และ 0.10 ตามลำดับในรูปแบบ log-linear
5. ปรับความแรงของการให้คะแนนตามจำนวนปัญหาและ confidence เฉลี่ย แล้วคูณด้วย relevance prior ของเคส
6. จัดอันดับเอกสารด้วยคะแนนสุดท้าย และเก็บ breakdown ไว้ตรวจสอบย้อนกลับ
7. ใช้ polarity gate ที่รวมผลการปฏิเสธ ความยาวข้อความ และประธานของปัญหา ก่อนส่งค่ากลับเข้าสู่ scoring

รายละเอียดสมการเต็ม ค่ากลาง และตัวอย่างการแทนค่าจัดเก็บไว้ใน
[`md_report/diagrams/diagram_h2l_architecture.md`](../diagrams/diagram_h2l_architecture.md)
และ [`md_report/diagrams/diagram_context_multiplier_fixed.md`](../diagrams/diagram_context_multiplier_fixed.md)
สำหรับการอ้างอิงในภาคผนวก

**ผลลัพธ์**:
- H2L scoring layer พร้อม 5 features ที่มีน้ำหนักกำหนดใน `FEATURE_WEIGHTS`
- Polarity gate ยก Accuracy จาก 82.18% เป็น 88.12% และยก NDR จาก 0% เป็น 55.56% โดยมีต้นทุน FPR 4.82% (ผลจริงในบทที่ 4 ตารางที่ 4.4 — สร้างซ้ำได้ด้วย `python eval/evaluate_sentence_polarity.py --gate-ablation`)

### ขั้นตอนที่ 6: ประเมินผลและวิเคราะห์

**วัตถุประสงค์**: ประเมินประสิทธิภาพและเปรียบเทียบกับ baseline

**กิจกรรม**:
1. แบ่งข้อมูล 226 เคส → train 125, test 101
2. รัน 4 baselines (BM25, Dense, HyDE, Hybrid)
3. รัน H2L บน 4 baselines
4. คำนวณ nDCG@15, MAP@15, MRR
5. ทดสอบ polarity gate แยกต่างหาก
6. Ablation study (ปิด component ทีละตัว)
7. เตรียม human relevance judgment 100 คู่ + 5 คู่ซ้ำ สำหรับผู้ประเมิน 3 คน

**ผลลัพธ์**:
- ตาราง paired comparison
- สถิติ Wilcoxon signed-rank test
- Cohen's kappa สำหรับ inter-rater reliability

---

## 3.2.3 การปรับปรุง Taxonomy และกลไกการตรวจจับปัญหา

การพัฒนาระบบตรวจจับปัญหาทางสังคมสงเคราะห์จากข้อความภาษาไทยเป็นกระบวนการที่ต้องอาศัยการปรับปรุงอย่างเป็นระบบ (Systematic Refinement) โดยเฉพาะอย่างยิ่งในบริบทที่ยังไม่มีมาตรฐาน taxonomy ที่ได้รับการตรวจสอบอย่างเข้มงวดสำหรับภาษาไทย งานวิจัยนี้ดำเนินการปรับปรุงระบบตรวจจับผ่าน **3 ขั้นตอนหลัก** โดยแต่ละขั้นตอนมุ่งแก้ไขปัญหาเฉพาะที่ค้นพบจากการวิเคราะห์ผลการทดลองในขั้นตอนก่อนหน้า

### 3.2.3.1 สภาวะเริ่มต้น (Baseline Detection, v0)

ระบบตรวจจับเริ่มต้น (v0) ที่พัฒนาเมื่อวันที่ 31 สิงหาคม 2569 ใช้ taxonomy ที่ดัดแปลงจาก ICD-10 และเอกสารแนวทางปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์ โดยประกอบด้วย 34 กลุ่มปัญหาหลักและ 202 รหัสย่อย การทดลองเบื้องต้นบนชุดทดสอบ 101 กรณีศึกษาพบว่าระบบมีประสิทธิภาพต่ำกว่าที่ยอมรับได้สำหรับการนำไปใช้งานจริง:

**ผลการทดลองเบื้องต้น (v0, $n = 101$):**
- Precision: 12.4%
- Recall: 52.9%
- F1 Score: 0.201
- False Positives: 453 รายการ
- อัตราการเกิด False Alarm: 7.08 รายการต่อ 1 True Positive

การวิเคราะห์รายละเอียดพบสาเหตุหลัก 3 ประการ:

1. **Keyword Pollution (ปัญหาคำสำคัญซ้ำซ้อน):** พบว่า taxonomy มีคำสำคัญที่ไม่จำเพาะเจาะจงประมาณ 584 คำ ซึ่งกระจายอยู่ใน 9 หมวดหมู่ ตัวอย่างเช่น หมวด 08XX (ที่อยู่อาศัย) มีคำสำคัญทางเศรษฐกิจปะปน เช่น "แพง", "หนี้สิน" ทำให้ตรวจจับปัญหาเศรษฐกิจเป็นปัญหาที่อยู่อาศัยโดยผิด

2. **ICD Code Leakage (การรั่วไหลของรหัส ICD):** ระบบ L2 semantic validation ใช้ LLM ในการตรวจสอบความถูกต้อง แต่พบว่า LLM มีแนวโน้มสร้างรหัส ICD-10 ทางการแพทย์ (เช่น F4XX สำหรับโรคทางจิตเวช, T7XX สำหรับการบาดเจ็บ) แทนรหัสปัญหาทางสังคม ทำให้เกิด false positive จำนวนมากถึง 340 รายการ (คิดเป็น 75% ของ false positive ทั้งหมด)

3. **Context Confusion (ความสับสนด้านบริบท):** ระบบยังไม่สามารถแยกแยะบริบทได้ดีพอ โดยเฉพาะในกรณีที่คำสำคัญเดียวกันสามารถหมายถึงปัญหาที่แตกต่างกันตามบริบท เช่น การแยกระหว่างปัญหาความสัมพันธ์ระหว่างพ่อแม่-ลูก (02XX) กับปัญหาภาระของผู้ดูแล (07XX)

### 3.2.3.2 ขั้นตอนที่ 1: การปรับปรุง Taxonomy (v0 → v1)

**วันที่ดำเนินการ:** 7 ตุลาคม 2569

**วิธีการ:** ทีมวิจัยดำเนินการตรวจสอบคำสำคัญทั้งหมดในแต่ละหมวดหมู่เทียบกับเอกสารอ้างอิงอย่างเป็นทางการ ได้แก่ มาตรฐานการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์ของกระทรวงสาธารณสุข (พ.ศ. 2563) และคู่มือการใช้รหัส ICD-10 หน้า 21-24 (World Health Organization, 2019) กระบวนการปรับปรุงครอบคลุม **9 หมวดหมู่** ที่มีปัญหาชัดเจน:

**การแก้ไขที่สำคัญ:**
- **08XX (ที่อยู่อาศัย):** ลบคำสำคัญทางเศรษฐกิจออก เหลือเฉพาะคำเกี่ยวกับที่พักอาศัย
- **06XX (ปัญหาทางเพศ):** ลบคำเกี่ยวกับการตั้งครรภ์ออก เก็บเฉพาะคำเกี่ยวกับการล่วงละเมิด
- **17XX (ปัญหาทางสังคม):** ลบคำทางจิตเวชออก (เช่น "ซึมเศร้า", "วิตกกังวล")
- **16XX (สารเสพติด):** แยกคำสำคัญสำหรับสุรา ยาเสพติด บุหรี่ และยาระงับประสาท
- **14XX (สุขภาพ):** แยกคำ "ปัญหาสุขภาพ" กับ "อุปสรรคในการเข้าถึงบริการสุขภาพ"

**ผลลัพธ์ของ v1:**
- จำนวนคำสำคัญลดลง: ~584 คำ (ลดลง ~63% ใน 9 หมวดหมู่)
- Precision: 25.0% (+12.6 จุดเปอร์เซ็นต์, เพิ่มขึ้น 101%)
- False Positives: 174 รายการ (ลดลง 279 รายการ, -61.6%)
- Statistical Significance: p < 0.001 (McNemar's test)

### 3.2.3.3 ขั้นตอนที่ 2: การกรอง ICD Code (v1 → v2)

**วันที่ดำเนินการ:** 8 ตุลาคม 2569

**วิธีการ:** หลังจากการปรับปรุง taxonomy แล้ว ทีมวิจัยพบว่ายังคงมีรหัส ICD-10 ทางการแพทย์ปนอยู่ในผลลัพธ์ การวิเคราะห์พบว่ารหัสปัญหาทางสังคมในมาตรฐาน ICD-10 ใช้ช่วงรหัส **01XX-19XX** เท่านั้น ดังนั้นจึงใช้วิธีการกรองเชิงโครงสร้าง (Structural Filtering) โดยอนุญาตเฉพาะรหัสที่อยู่ในช่วงดังกล่าว

**กฎการกรอง:**
```
ให้ผ่าน: รหัสที่ match pattern [0-1][0-9]XX
        ตัวอย่าง: 01XX, 02XX, ..., 19XX

ไม่ให้ผ่าน: รหัสที่ไม่ match pattern
           ตัวอย่าง: F4XX, T7XX, L8XX, G8XX
```

**ผลลัพธ์ของ v2:**
- Precision: 33.9% (+8.9 จุดเปอร์เซ็นต์จาก v1, +35%)
- Recall: 30.4% (ลดลง 17.5 จุดเปอร์เซ็นต์จาก v1)
- False Positives: 113 รายการ (ลดลง 61 รายการ, -35.1%)
- รหัส ICD ที่กรองออกได้: F4XX (11 FP), T7XX (10 FP), L8XX และอื่น ๆ รวม ~61 FP

**การแลกเปลี่ยนระหว่าง Precision และ Recall:**
การกรองที่เข้มงวดส่งผลให้ recall ลดลง 17.5 จุดเปอร์เซ็นต์ อย่างไรก็ตาม ทีมวิจัยถือว่าการแลกเปลี่ยนนี้เหมาะสมสำหรับระบบช่วยตัดสินใจทางคลินิก เพราะ false positive (การเตือนผิด) สร้างภาระ alert fatigue ให้กับผู้ปฏิบัติงาน ในขณะที่ false negative (การพลาดปัญหา) สามารถชดเชยได้ด้วยการทบทวนของแพทย์และนักสังคมสงเคราะห์

### 3.2.3.4 ขั้นตอนที่ 3: Context Validation Rules (v2 → v4)

**วันที่ดำเนินการ:** 8 ตุลาคม 2569 (ดำเนินการในวันเดียวกับ v2)

**วิธีการ:** หลังจากกรอง ICD code แล้ว ทีมวิจัยวิเคราะห์ false positive ที่เหลืออยู่ 113 รายการและพบว่าส่วนใหญ่เกิดจากความสับสนด้านบริบท (Context Confusion) ในหมวดหมู่ที่ต้องการการตีความเชิงความหมาย จึงพัฒนา **Enhanced Context Validation Rules** สำหรับ 3 หมวดหมู่ที่มี false positive สูงสุด:

**กฎ 1: การแยก 02XX (ปัญหาพ่อแม่-ลูก) กับ 07XX (ภาระผู้ดูแล)**

ปัญหา: ระบบตรวจจับปัญหาความสัมพันธ์ในครอบครัวเป็น 02XX ทั้งหมด แม้บางกรณีเป็นภาระของผู้ดูแลผู้สูงอายุ (ควรเป็น 07XX)

กฎที่เพิ่ม:
```
IF คำสำคัญ 02XX detected:
  ตรวจสอบบริบท:
    - มีคำว่า "เด็ก", "ลูก", "บุตร" → 02XX
    - มีคำว่า "ผู้สูงอายุ", "พิการ", "ดูแล" → 07XX
    - มีคำบ่งชี้ความรุนแรง/การทารุณ → 02XX
    - มีคำบ่งชี้ความเครียดของผู้ดูแล → 07XX
```

ผลลัพธ์: false positive ของ 02XX ลดลงจาก 22 เป็น 12 รายการ (-45.5%)

**กฎ 2: การกรองบริบททางการแพทย์สำหรับ 16XX (สารเสพติด)**

ปัญหา: ระบบตรวจจับการกล่าวถึงยา/สารเคมีใด ๆ เป็นปัญหาสารเสพติด แม้จะเป็นบริบททางการแพทย์

กฎที่เพิ่ม:
```
IF คำสำคัญ 16XX detected:
  ตรวจสอบบริบท:
    - มีคำว่า "รักษา", "ยา", "โรงพยาบาล" → REJECT (บริบททางการแพทย์)
    - มีคำว่า "ติด", "เสพ", "ผิดกฎหมาย" → KEEP (บริบทการใช้สารเสพติด)
    - มีคำว่า "อาหารเสริม", "วิตามิน" → REJECT (บริบทโภชนาการ)
```

ผลลัพธ์: false positive ของ 16XX ลดลงจาก 17 เป็น 15 รายการ (-11.8%)

**กฎ 3: การแยกโรคกับอุปสรรคสำหรับ 14XX (สุขภาพ)**

ปัญหา: ระบบตรวจจับการกล่าวถึงโรคใด ๆ เป็นปัญหาสุขภาพ แม้ว่าปัญหาจริงควรเป็น "อุปสรรคในการเข้าถึงบริการ"

กฎที่เพิ่ม:
```
IF คำสำคัญ 14XX detected:
  ตรวจสอบบริบท:
    - มีคำว่า "ไม่มีเงิน", "ไม่สามารถเข้าถึง", "ไกลโรงพยาบาล" → KEEP
    - มีเฉพาะชื่อโรค/อาการโดยไม่มีคำบ่งชี้อุปสรรค → REJECT
```

ผลลัพธ์: false positive ของ 14XX ลดลงจาก 9 เป็น 3 รายการ (-66.7%)

**ผลรวมของ v4:**
- Precision: 41.7% (+7.8 จุดเปอร์เซ็นต์จาก v2)
- Recall: 40.8% (+10.5 จุดเปอร์เซ็นต์จาก v2) ← **การปรับปรุงพร้อมกัน**
- F1 Score: 0.413 (+9.3 จุดเปอร์เซ็นต์จาก v2)
- False Positives: 109 รายการ (-4 รายการจาก v2)
- True Positives: 78 รายการ (+20 รายการจาก v2)

**จุดสำคัญ:** v4 เป็นเวอร์ชันเดียวที่สามารถปรับปรุงทั้ง precision และ recall พร้อมกัน ซึ่งตรงข้ามกับ precision-recall tradeoff ทั่วไป การวิเคราะห์พบว่าการลด false positive จากบริบทที่ผิดช่วยให้ LLM สามารถ "เห็น" true positive ที่ถูกบดบังได้ชัดเจนขึ้น

### 3.2.3.5 สรุปความสำเร็จของกระบวนการปรับปรุง

**ตารางที่ 3.3: สรุปผลการปรับปรุงระบบตรวจจับปัญหา (Systematic Detection Refinement)**

| Version | วันที่ | การปรับปรุง | Precision | Recall | F1 | FP | การเปลี่ยนแปลง |
|:--------|:-------|:-----------|----------:|-------:|----:|---:|:----------------|
| v0      | 31 ส.ค. 69 | Baseline | 12.4% | 52.9% | 0.201 | 453 | - |
| v1      | 7 ต.ค. 69 | Taxonomy refinement | 25.0% | 47.9% | 0.329 | 174 | Precision +101% |
| v2      | 8 ต.ค. 69 | ICD code filtering | 33.9% | 30.4% | 0.320 | 113 | Precision +35% |
| v4      | 8 ต.ค. 69 | Context validation | 41.7% | 40.8% | 0.413 | 109 | Precision +23%, Recall +34% |
| **รวม (v0 → v4)** | - | - | **+29.3pp** | **-12.1pp** | **+0.212** | **-344** | **Precision +236%** |

**ข้อค้นพบสำคัญ:**
1. **ประสิทธิผลของการปรับปรุงเป็นลำดับขั้น:** แต่ละขั้นตอนแก้ไขปัญหาเฉพาะและวัดผลได้ชัดเจน
2. **การยืนยันด้วยสถิติ:** การปรับปรุงทุกขั้นมีนัยสำคัญทางสถิติ (McNemar's test, p < 0.001)
3. **การแลกเปลี่ยนที่เหมาะสม:** v2 แลกเปลี่ยน recall เพื่อ precision ซึ่งเหมาะกับระบบคลินิก แต่ v4 สามารถปรับปรุงทั้งสองค่าพร้อมกัน
4. **ความสามารถในการตรวจสอบซ้ำ:** ทุกขั้นตอนบันทึกไว้ใน version control และมี artifact ที่ตรวจสอบย้อนกลับได้

กระบวนการนี้แสดงให้เห็นถึงความสำคัญของ **systematic taxonomy engineering** สำหรับการพัฒนาระบบ NLP ทางการแพทย์ในภาษาไทย และเป็นกรอบแนวทางที่สามารถนำไปประยุกต์ใช้กับโดเมนอื่น ๆ ที่มีลักษณะคล้ายคลึงกันได้

---

## 3.3 ภาพรวมสถาปัตยกรรมระบบ

### 3.3.1 สถาปัตยกรรมแบบ Modular Pipeline

ระบบ H2L ประกอบด้วย 5 โมดูลหลัก:

```
[1. Problem Detection]
    ↓
[2. Semantic Validation]
    ↓
[3. Query Expansion]
    ↓
[4. Multi-Path Retrieval]
    ↓
[5. H2L Scoring & Ranking]
```

**ภาพที่ 3.1: ภาพรวม H2L Pipeline**

```mermaid
flowchart LR
    A[Case Text] --> B[L1 Detection]
    B --> C{context multiplier >= 0.80?}
    C -->|Yes| D[Accepted]
    C -->|No| E[L2 Validation]
    E --> F{L2 verdict?}
    F -->|Valid| D
    F -->|Invalid/none| G[Review or safety decision]
    G --> H[Problem Set when retained]
    D --> H[Problem Set]
    H --> I[Query Expansion]
    I --> J[Dual-Path Retrieval]
    J --> K[RRF Fusion]
    K --> L[H2L Scoring + Polarity Features]
    L --> M[Top-K Results]
```

**ภาพที่ 3.1ก: สัญญาข้อมูลระหว่างโมดูล**

```mermaid
flowchart TB
    Q[ข้อความเคส q] --> L1[L1 detector]
    TAX[(Taxonomy 202 codes)] --> L1
    L1 --> C[Candidate objects]
    C -->|code, confidence, spans, context_valid| T{ต้องทบทวนหรือไม่}
    T -->|ไม่ต้อง| P[Problem set]
    T -->|ต้องทบทวน| L2[L2 semantic validator]
    L2 -->|validated / rejected / unadjudicated| P
    P --> E[Expanded query q']
    E --> R[Retrieval results]
    R --> S[Scored results]
    S --> O[Top-15 documents + score breakdown]
```

แผนภาพนี้แสดง data contract ระหว่างโมดูล: ตัวตรวจจับส่งรหัสพร้อมหลักฐานและสถานะการทบทวน, retrieval ส่งรายการเอกสารพร้อมคะแนนฐาน และ H2L เพิ่ม `h2l_breakdown` เพื่อให้ตรวจสอบคะแนนรายเอกสารได้

### 3.3.2 Data Flow ตัวอย่าง

**Input:**
```
"บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว 
 แม่ไม่มีเงินจ่ายค่าเช่าบ้าน"
```

**Step 1: L1 Detection**
```
ค้น keyword ตาม taxonomy แล้วตรวจ actor, negation, temporal context และกฎเฉพาะรหัส
ผลลัพธ์เป็น candidates พร้อม confidence และ evidence spans
```

**Step 2: L2 Validation**
```
เรียกตามเงื่อนไข validation/conflict/implicit scan ที่อธิบายในหัวข้อ 3.7
```

**Step 3: Query Expansion**
```
เพิ่มชื่อปัญหาและ keyword ของรหัสที่ผ่าน detection ลงใน query ตาม strategy
```

**Step 4: Retrieval**
```
รัน BM25, dense, HyDE หรือ hybrid ตาม strategy แล้วรวม/จัดอันดับผลตาม pipeline
```

**Step 5: H2L Scoring**
```
Doc: "ผลกระทบของแอลกอฮอล์ต่อครอบครัว"
  - อ่าน `S_rerank`, ฟีเจอร์ `Φ_i` และ `S_final` จาก `h2l_breakdown`
  - คำนวณคะแนนด้วยสูตร log-linear ในหัวข้อ 3.9
  - ใช้ `G_neg × G_len × G_sub` เป็น polarity gate ต่อปัญหา
```

**Output:**
```
Top-3 Documents:
  1. เรียงตาม `S_final` ที่บันทึกใน `h2l_breakdown`
  2. แสดงเอกสารอันดับถัดไปตามค่าเดียวกัน
  3. ตัวเลขจริงต้องอ้างจาก evaluation artifact ของรอบนั้น
```

### 3.3.3 Model Logic Tree

**ภาพที่ 3.2: ต้นไม้การตัดสินใจของ H2L**

```mermaid
flowchart TD
    A[Case Text] --> B[Context Cues Check]
    B --> C{พบ keyword?}
    C -->|ไม่| Z[No Problem]
    C -->|ใช่| D[Context Validation]
    D --> E{context_valid && multiplier >= 0.80?}
    E -->|ใช่| F[Accepted by L1]
    E -->|ไม่| G[L1-NeedsValidation]
    G --> H{use_l2 && ambiguous?}
    H -->|ไม่| I[Keep/Filter by threshold]
    H -->|ใช่| J[L2 Validation]
    J --> K{L2 valid?}
    K -->|valid| L[Keep + adjust conf]
    K -->|invalid| M{severity≥4 && context_valid && conf≥0.50?}
    M -->|ใช่| N[Safety Net Keep]
    M -->|ไม่| O[Filtered Out]
    F --> P[Problem Set]
    I --> P
    L --> P
    N --> P
    P --> Q[Retrieval]
    Q --> R[H2L Scoring (รวม Polarity Gates)]
    R --> S[Top-K Results]
```

**อธิบาย Decision Points:**

1. **พบ keyword?** — มีคำใน keyword list หรือไม่
2. **context_valid && multiplier >= 0.80?** — บริบทถูกต้องและผ่านเกณฑ์ context rule
3. **use_l2 && ambiguous?** — เปิดใช้ L2 และมีความกำกวม
4. **L2 valid?** — L2 ยืนยันว่าเป็นปัญหาจริง
5. **severity≥4 และ context_valid และ conf≥0.50?** — เงื่อนไข safety net เมื่อ L2 ไม่ยืนยัน

**ภาพที่ 3.3: ลำดับการตัดสินของ L1**

```mermaid
flowchart TD
    A[ข้อความเคส] --> B[ค้น keyword ตามขอบเขตคำ]
    B --> C{พบ keyword หรือไม่}
    C -->|ไม่พบ| Z[ไม่มี L1 candidate]
    C -->|พบ| D[สร้าง matched_spans]
    D --> E[ตรวจ actor/target, negation, temporal และกฎรหัส]
    E --> F{context_valid และ multiplier ≥ 0.80?}
    F -->|ใช่| G[L1]
    F -->|ไม่ใช่| H[L1-NeedsValidation]
    G --> I[คำนวณ confidence และ clamp 0.05–0.95]
    H --> I
    I --> J[ส่งต่อ L2 ตามเงื่อนไข]
```

จุดสำคัญคือ confidence ไม่ได้ถูกกำหนดจากคำสำคัญเพียงคำเดียว แต่รวมจำนวนคำที่ไม่ซ้ำ ความครอบคลุมของ taxonomy ความจำเพาะของ phrase การปรากฏซ้ำ และ `confidence_multiplier` จาก context rules แล้วจึง clamp ช่วงสุดท้าย

---

## 3.4 การเตรียมข้อมูลเอกสารและการสร้างฐานข้อมูล

### 3.4.1 แหล่งข้อมูลเอกสาร

**ตารางที่ 3.2: แหล่งที่มาของเอกสาร**

| แหล่งข้อมูลในคลังจริง | จำนวนเอกสาร | จำนวน chunks | ตัวอย่าง |
|:---|---:|:---|:---|
| คู่มือปฏิบัติงาน/แนวทาง/กฎหมาย/ระเบียบ | **14** | **896** | เอกสารสังคมสงเคราะห์ทางการแพทย์และกฎหมายที่เกี่ยวข้อง |

### 3.4.2 การทำความสะอาดข้อความ

**ขั้นตอน**:
1. **Remove special characters**: ลบอักขระพิเศษ `#`, `@`, `$`, ...
2. **Normalize whitespace**: เว้นวรรคเดียว ไม่เว้นซ้ำ
3. **Fix encoding**: แก้ไข UTF-8 errors
4. **Remove headers/footers**: ลบหัวกระดาษ เลขหน้า
5. **Preserve structure**: เก็บหัวข้อ ย่อหน้า รายการ

**ตัวอย่าง**:

```python
# Before
"การดูแลผู้ติดสุรา\n\n\n\n   มีหลายวิธี   ดังนี้ ###\n  1. "

# After
"การดูแลผู้ติดสุรา\n\nมีหลายวิธี ดังนี้\n1. "
```

### 3.4.3 การแบ่ง Chunks

**พารามิเตอร์ที่ใช้จริง**:
- **Minimum chunk length**: 100 อักขระ
- **Maximum chunk length**: 2,000 อักขระ
- **Overlap**: 300 อักขระ
- **Boundary**: recursive split ตามย่อหน้าและช่องว่าง

**ตัวอย่าง**:

```
เอกสาร: "การดูแลผู้ติดสุรา"

Chunk 1: ไม่เกิน 2,000 อักขระ
  "... การตรวจประเมินเบื้องต้น
   ควรดูที่ประวัติการดื่ม..."

Chunk 2: เริ่มย้อนกลับ 300 อักขระจากจุดแบ่ง
  "... ควรดูที่ประวัติการดื่ม     ← overlap
   ขั้นตอนการบำบัด..."

Chunk 3: recursive split ต่อจนหมดเอกสาร
  "... ขั้นตอนการบำบัด           ← overlap
   การติดตามผล..."

```

**เหตุผลของ overlap**:
- ป้องกันข้อมูลถูกตัดครึ่ง
- เมื่อค้นหาข้อมูลที่อยู่บริเวณขอบ chunk จะได้บริบทต่อเนื่องบางส่วน

### 3.4.4 การสร้างดัชนีและ Embeddings

**BM25 Index (rank_bm25 + PyThaiNLP)**:
```python
from rank_bm25 import BM25Okapi
from pythainlp.tokenize import word_tokenize

# ตัดคำภาษาไทยด้วย newmm ก่อนสร้างดัชนี
# (ภาษาไทยไม่มีช่องว่างระหว่างคำ จึงต้องตัดคำก่อน BM25 จะทำงานได้)
tokenized_corpus = [
    word_tokenize(doc['content'], engine='newmm') for doc in all_docs
]

index = BM25Okapi(tokenized_corpus)

# ค้นหา
scores = index.get_scores(word_tokenize(query, engine='newmm'))
```

**Dense Embeddings (multilingual-e5-base)**:
```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('intfloat/multilingual-e5-base')

# สร้าง embeddings
for chunk in chunks:
    embedding = model.encode(chunk['content'])  # 768 dims
    chunk['embedding'] = embedding.tolist()

# เก็บใน vector database (LanceDB)
import lancedb
db = lancedb.connect('data/vector_db_lancedb')
table = db.create_table('social_work_docs', data=records)  # vector: 768 dims
```

> **หมายเหตุ**: ระบบใช้ `intfloat/multilingual-e5-base` (768 มิติ) เป็น embedder และ `BAAI/bge-reranker-v2-m3` เป็น cross-encoder reranker ตามที่กำหนดใน [`h2l/config.py:95-96`](../../h2l/config.py#L95-L96) โดยจัดเก็บใน LanceDB (ตาราง `social_work_docs`, schema `vector: fixed_size_list<float>[768]`) โมดูล retriever รองรับ FAISS และ ChromaDB เป็นทางเลือกด้วย แต่ค่าเริ่มต้นที่ใช้ในการทดลองทั้งหมดคือ LanceDB

**ผลลัพธ์**:
- 896 chunks พร้อมค้นหา (ความยาว 13–566 คำต่อ chunk, median 44 คำ)
- BM25 index + Dense embeddings (`intfloat/multilingual-e5-base`) จัดเก็บใน LanceDB

> **ที่มา**: นับจาก [`data/vector_db_lancedb/metadata.json`](../../data/vector_db_lancedb/metadata.json) (896 รายการ, 14 ค่า `source_document`) โดย backend ที่ใช้จริงกำหนดไว้ที่ `VECTOR_BACKEND=lancedb` ใน [`h2l/config.py`](../../h2l/config.py)

---

## 3.5 การออกแบบฐานความรู้รหัสปัญหา (Problem Taxonomy)

### 3.5.1 โครงสร้าง Taxonomy

ระบบใช้ **34 กลุ่มปัญหาหลัก** และ **202 รหัสย่อย** ดัดแปลงจาก ICD-10/11:

**ตารางที่ 3.3: ตัวอย่างโครงสร้าง Taxonomy**

| กลุ่มหลัก | รหัสย่อย | ชื่อปัญหา | Severity | Keywords (ตัวอย่าง) |
|:---|:---|:---|:---|:---|
| **01: ปัญหาคู่สมรสและการครองเรือน** |
| | 0101 | ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส | 2 | "ทะเลาะ", "ขัดแย้ง", "ทำร้ายร่างกาย" |
| | 0102 | การใช้ความรุนแรงระหว่างคู่สมรส | 4 | "ตบตี", "สามีทำร้าย", "ทำร้ายภรรยา" |
| **02: ปัญหาระหว่างบิดา มารดา บุตร** |
| | 0201 | ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก) | 3 | "ติดสุรา", "หนีเรียน", "ก้าวร้าว" |
| | 0202 | ปัญหาการอบรมเลี้ยงดูบุตร | 3 | "ขาดการดูแล", "ทอดทิ้ง", "ไม่มีคนดูแล" |
| **10: ปัญหาการเงิน** |
| | 1001 | ไม่มีรายได้/รายได้ไม่เพียงพอ | 3 | "ไม่มีรายได้", "ยากจน", "ไม่มีเงิน" |
| | 1002 | มีหนี้สิน | 3 | "มีหนี้", "ค้างชำระ", "หนี้นอกระบบ" |
| **16: ปัญหาสารเสพติด** |
| | 1601 | การใช้สุราและแอลกอฮอล์ | 4 | "ดื่มสุรา", "ติดเหล้า", "เมาสุรา" |
| | 1602 | การใช้สารเสพติด | 4 | "ยาบ้า", "กัญชา", "ยาเสพติด" |
| **T74: กลุ่มอาการจากการถูกทารุณกรรม** |
| | T74.0 | ถูกละเลย/ทอดทิ้ง | 4 | "ถูกละเลย/ทอดทิ้ง" |
| | T74.1 | ถูกทำร้ายร่างกาย | 4 | "ถูกทำร้ายร่างกาย" |

**Severity Scale**: 1 (ต่ำ) → 5 (สูงสุด, ต้องแทรกแซงทันที)

### 3.5.2 Keywords และ Context Rules

**ตัวอย่างจาก `data/problem_codes.json`: 1601 การใช้สุราและแอลกอฮอล์**

```python
{
  "code": "1601",
  "name": "การใช้สุราและแอลกอฮอล์",
  "category": "16: ปัญหาสารเสพติด",
  "severity": 4,
  "keywords": [
    "สุรา",
    "แอลกอฮอล์",
    "เหล้า",
    "เบียร์",
    "ดื่มสุรา",
    "ดื่มเหล้า",
    "ติดสุรา",
    "ติดเหล้า",
    "เมาสุรา"
  ],
  "context_validation": {
    "check_temporal_context": true
  }
}
```

**Context Validation Logic**: โค้ดจริงตรวจ actor, subject/target, negation,
temporal context และกฎเฉพาะรหัสใน `h2l/detector.py` ก่อนคำนวณ confidence
จึงไม่ใช้ค่า 0.95/0.30 แบบตายตัวตามตัวอย่างเดิม

---

## 3.6 กลไกการตรวจจับปัญหาระดับ L1

L1 Detection ทำงาน 3 ขั้นตอน:
1. **Keyword Matching**: จับคำสำคัญ
2. **Context Validation**: ตรวจสอบบริบท
3. **Confidence Scoring**: คำนวณความเชื่อมั่น

### 3.6.1 Keyword Matching

**อัลกอริทึมเชิงแนวคิด** (implementation จริงใช้ `keyword_in_text()` และเก็บทุก span ที่ผ่านขอบเขตคำ):
```python
def detect_keywords(text, taxonomy):
    candidates = []
    
    for problem_code in taxonomy:
        keywords = taxonomy[problem_code]['keywords']
        
        for keyword in keywords:
            if keyword_in_text(keyword, text):
                # พบ keyword
                candidates.append({
                    'code': problem_code,
                    'keyword': keyword,
                    'positions': find_word_boundary_occurrences(text, keyword)
                })
    
    return candidates
```

**ตัวอย่าง**:
```
Text: "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว"

Matches:
  - "ดื่มสุรา" → 1601 (แอลกอฮอล์)
  - "ทำร้าย" → T74 (ความรุนแรง)
```

### 3.6.2 Context Validation

**Actor Detection**:
```python
def find_actors(sentence, actor_cues):
    """หาประธานของปัญหา"""
    actors = []
    words = sentence.split()
    
    for i, word in enumerate(words):
        if word in actor_cues:
            # เช็ค 3 คำข้างหน้า + 5 คำข้างหลัง
            context_window = words[max(0, i-3):i+6]
            actors.append({
                'actor': word,
                'context': ' '.join(context_window)
            })
    
    return actors
```

ตัวอย่างนี้เป็น pseudocode เพื่ออธิบายแนวคิดของการหา actor ไม่ใช่ฟังก์ชันที่ใช้ตัดสินผลโดยตรง
โค้ดจริงรวม context rules ระดับรหัสและหมวดหมู่, evidence spans, negation,
temporal และ subject/target ใน `h2l/detector.py`

**ตัวอย่าง**:
```
Sentence: "บิดาเลี้ยงดื่มสุรา"
           ^^^^^^^
           actor cue

find_actors() returns:
[{
  'actor': 'บิดาเลี้ยง',
  'context': 'บิดาเลี้ยง ดื่มสุรา'
}]

→ context_valid = True (มี actor ชัดเจน)
```

**Negation Detection**: โค้ดจริงใช้ตำแหน่ง span ของ keyword, หน้าต่างย้อนกลับ
แบบ adaptive และ clause boundaries ใน `h2l/detector.py`/`h2l/core.py`
จึงไม่ใช้การประมาณตำแหน่งด้วยการหารจำนวนอักขระเป็นจำนวนคำ

### 3.6.3 Confidence Scoring

หลังจากที่ระบบตรวจสอบการจับคู่คำสำคัญและคัดกรองบริบทแวดล้อมแล้ว ระบบจะคำนวณค่าความเชื่อมั่น (Confidence Score) เพื่อสะท้อนว่าปัญหาที่ตรวจพบมีหลักฐานเชิงประจักษ์ชัดเจนเพียงใด จุดเด่นของระบบ H2L คือ **ไม่ใช้ค่าความเชื่อมั่นคงที่จากการนับจำนวนคำสำคัญเพียงอย่างเดียว** แต่ประมวลผลผ่าน **5 ขั้นตอนต่อเนื่อง** ตามฟังก์ชัน `_calculate_confidence()` ใน `h2l/detector.py`:

#### **ขั้นตอนที่ 1: การรวบรวมหลักฐานเบื้องต้น (Evidence Collection)**

ระบบรวบรวมคำสำคัญที่ตรวจพบในข้อความเคสที่ผ่านการกรองคำปฏิเสธแล้ว มาจัดทำเป็นเซตของคำสำคัญที่ไม่ซ้ำกัน ($M$) โดยคำสำคัญแต่ละคำจะถูกนับเป็นหลักฐานตั้งต้นเพียงครั้งเดียวแม้จะปรากฏซ้ำหลายจุด โดยให้คะแนนคำละ 0.10 และจำกัดเพดานสูงสุดไว้ที่ 0.24:

$$\text{Score}_{\text{count}} = \min\big(0.24,\; 0.10 \times |M|\big)$$

โดยที่ $|M|$ คือจำนวนคำสำคัญที่ไม่ซ้ำกันในเซต $M$

#### **ขั้นตอนที่ 2: การประเมินคุณภาพของหลักฐาน (Evidence Quality Assessment)**

เพื่อให้คะแนนสามารถแยกแยะความแตกต่างระหว่าง "คำทั่วไป" กับ "คำเฉพาะทาง" ระบบจึงประเมินคุณภาพของหลักฐานคำศัพท์ที่พบเพิ่มเติมใน **4 ปัจจัย**:

| ปัจจัย | คำอธิบาย | สมการ | เพดาน |
|:---|:---|:---|:---:|
| **Coverage** | สัดส่วนคำที่พบเทียบกับคลัง taxonomy | $\text{Score}_{\text{cov}} = \min\left(0.10,\; \dfrac{\|M\|}{\max(\|K\|, 1)} \times 0.18\right)$ | 0.10 |
| **Specificity** | ความจำเพาะจากความยาวเฉลี่ย | $\text{Score}_{\text{spec}} = \min\left(0.12,\; \dfrac{\bar{L}_M}{24} \times 0.12\right)$ | 0.12 |
| **Phrase Quality** | โบนัสสำหรับวลียาวหรือคำประสม | $\text{Bonus}_{\text{phrase}} = \begin{cases} 0.04, & \text{มีคำ} \ge 10 \text{ chars หรือช่องว่าง} \\ 0.00, & \text{อื่น ๆ} \end{cases}$ | 0.04 |
| **Frequency** | ความถี่การกล่าวซ้ำ | $\text{Score}_{\text{rep}} = \min\big(0.06,\; \max(0, C_{\text{occ}} - \|M\|) \times 0.03\big)$ | 0.06 |

โดยที่:
- $|K|$ = จำนวนคำสำคัญทั้งหมดของรหัสนั้นในคลัง taxonomy
- $\bar{L}_M$ = ความยาวตัวอักษรเฉลี่ยของคำที่พบ
- $C_{\text{occ}}$ = จำนวนครั้งรวมที่คำสำคัญปรากฏในข้อความ

**Evidence Score รวม**:
$$\text{Evidence Score} = \text{Score}_{\text{count}} + \text{Score}_{\text{cov}} + \text{Score}_{\text{spec}} + \text{Bonus}_{\text{phrase}} + \text{Score}_{\text{rep}}$$

#### **ขั้นตอนที่ 3: การคำนวณความเชื่อมั่นพื้นฐาน (Base Confidence)**

ระบบนำคะแนนหลักฐานรวมมารวมเข้ากับค่าความเชื่อมั่นตั้งต้นของตัวตรวจจับ:

$$\text{Conf}_{\text{raw}} = 0.50 + \text{Evidence Score}$$

#### **ขั้นตอนที่ 4: การปรับค่าด้วยตัวคูณกฎบริบท (Context Adjustment)**

ค่าความเชื่อมั่นพื้นฐานจะถูกปรับน้ำหนักด้วยตัวคูณความเชื่อมั่นเชิงบริบท ($M_{\text{ctx}}$):

$$\text{Conf}_{\text{adjusted}} = \text{Conf}_{\text{raw}} \times M_{\text{ctx}}$$

โดย $M_{\text{ctx}}$ สะท้อนความสอดคล้องของบริบท:
- **$M_{\text{ctx}} = 0.80$–$1.00$**: บริบทสอดคล้องหรือผ่านเกณฑ์ → สถานะ **L1**
- **$M_{\text{ctx}} < 0.80$**: บริบทไม่ชัดเจน (เช่น P4.2/P4.3 ใช้ $\times 0.65$) → สถานะ **L1-NeedsValidation**
- **$M_{\text{ctx}} = 0.10$–$0.40$**: บริบทขัดแย้ง → มักถูกกรองออก

#### **ขั้นตอนที่ 5: การจำกัดขอบเขตและกำหนดระดับ (Clamp & Level Assignment)**

จำกัดคะแนนให้อยู่ในช่วง $[0.05, 0.95]$ เพื่อป้องกันค่าสุดโต่ง:

$$\text{Conf}_{\text{final}} = \max\Big(0.05,\; \min\big(0.95,\; \text{Conf}_{\text{adjusted}}\big)\Big)$$

จากนั้นกำหนด **Detection Level** ตามเกณฑ์:
- **L1**: $M_{\text{ctx}} \ge 0.80$ และบริบทสอดคล้อง → Candidate ที่มีความเชื่อมั่นเพียงพอ
- **L1-NeedsValidation**: $M_{\text{ctx}} < 0.80$ หรือมี conflicts → ส่งต่อให้ L2 ตรวจสอบ
- **L1-Negated/Filtered**: ถูกปฏิเสธหรือ confidence ต่ำมาก → กรองออก

**ตัวอย่างการคำนวณจริง** (พร้อมข้อความเคสเต็ม, keywords ที่พบ, และการคำนวณทีละขั้นตอน) 
ดูได้จาก [`confidence_calculation_examples.md`](../../confidence_calculation_examples.md)

รายละเอียดสูตรเพิ่มเติมและแผนภาพประกอบดูได้จาก
[`diagram_context_multiplier_fixed.md`](../diagrams/diagram_context_multiplier_fixed.md)

### 3.6.4 L1 Detection Levels

ผล candidate ใช้สถานะจาก pipeline จริง:

| Level | Confidence | ความหมาย | การจัดการ |
|:---|---:|:---|:---|
| **L1** | context ผ่าน | candidate จากชั้น lexical/context | อาจส่ง L2 ตามเงื่อนไข |
| **L1-NeedsValidation** | context ยังไม่ชัด | ต้องตรวจหรือมี conflict | ส่งให้ L2 |
| **L1-Negated / filtered** | ถูกปฏิเสธหรือไม่ผ่านกฎ | ไม่ใช่ positive candidate | กรองออก |

ตัวอย่างผลแต่ละเคสควรอ่านจาก detection snapshot เพราะ context rules อาจทำให้
candidate เดียวกันอยู่ในสถานะ `L1`, `L1-NeedsValidation`, `L1-L2Disagreed`
หรือ `L1-L2Unadjudicated` ตามหลักฐานและผล L2 จริง

---

### 3.6.5 ตัวอย่างผลการตรวจจับจากเคสจริงหลายรูปแบบ

ตารางต่อไปนี้อ่านจาก `detection_snapshot_typhoon8b_20260911.json` โดยตรง
เพื่อแสดงความแตกต่างระหว่างเคสที่ตรวจพบปัญหาชัดเจน เคสที่ตรวจพบมากเกินไป
และเคสที่ไม่มี candidate จาก L1:

| เคส | ผลที่ตรวจพบจริง | ค่าความเชื่อมั่น/สถานะที่ควรสังเกต | การตีความ |
|:---|:---|:---|:---|
| `CHILD_004` | `1601`, `0206`, `T74` (3 รหัส) | 0.7457 (L1), 0.5960 (L1-Validated), 0.2537 (L1-L2Unadjudicated) | มีหลักฐานสุราและการถูกทำร้าย แต่สองรหัสหลังยังต้องทบทวน |
| `FAMILY_001` | 17 รหัส | สูงสุด `0206` = 0.8108 (L1) | keyword กว้างทำให้เกิด prior dilution แม้เคสมี gold 4 รหัส |
| `MENTAL_006` | `F50.0` (1 รหัส) | 0.9317 (L1) | explicit phrase “Anorexia Nervosa” และบริบทสอดคล้อง |
| `ADV_003` | `1204` (1 รหัส) | 0.6580 (L1) | ตรวจพบปัญหาการประกอบอาชีพจากข้อความเลิกจ้าง ไม่ใช่คำอธิบาย adversarial เดิมที่ถูกถอน |
| `NEG_SH_NEG` | ไม่ส่ง candidate จาก L1 | `G_neg=0.40` สำหรับ `X60-X84` และ `F32` | คำสำคัญอยู่ในประโยคปฏิเสธ จึงไม่สร้าง positive problem |

ตัวอย่าง `CHILD_004` แสดงการไหลของข้อมูลแบบครบถ้วน: L1 เก็บ `matched_keywords`
และ `evidence_spans`, กำหนด `review_status`, แล้วส่งชุดปัญหาไป query expansion
ส่วน `NEG_SH_NEG` แสดงกรณีที่ polarity analysis ยังตรวจพบรูปแบบคำ แต่ gate ลดน้ำหนัก
และผลลัพธ์สุดท้ายไม่มีปัญหาบวก ทั้งสองกรณีจึงไม่ควรสรุปจากจำนวน keyword เพียงอย่างเดียว

> **ที่มา**: [`evaluation_results/detection_snapshot_typhoon8b_20260911.json`](../../evaluation_results/detection_snapshot_typhoon8b_20260911.json)
> และ [`evaluation_results/sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json)

## 3.7 กลไก L2 Validation และ Implicit Problem Detection

L2 ใช้ Open-Source Local LLM ที่เชี่ยวชาญภาษาไทย (SCB 10X Typhoon 2 8B Instruct หรือ Typhoon 2.1 Gemma 3 4B) ตรวจสอบ 2 กรณี:
1. **Validation**: ตรวจสอบ candidates ที่ L1 ไม่แน่ใจ
2. **Discovery**: หาปัญหาแฝงที่ L1 พลาด

### 3.7.1 เมื่อไหร่ที่เรียก L2

**เงื่อนไขที่ใช้จริง**: เรียก L2 เมื่อมี candidate ที่ต้อง validation หรือมี conflict;
ถ้าไม่มีผล L1 ระบบเรียก implicit scan และ narrative ที่ยาว/มี clause cues ตั้งแต่สองจุด
ก็เรียก implicit scan ได้ ส่วนข้อความสั้นที่มี explicit L1 match จะไม่ถูกส่งไป L2 โดยอัตโนมัติ

### 3.7.2 L2 Prompt Design

**Validation Prompt (โครงสร้างย่อจาก prompt จริง)**:
```
คุณเป็นนักสังคมสงเคราะห์ที่มีประสบการณ์ งานของคุณคือ
ตรวจสอบว่าปัญหาต่อไปนี้ปรากฏในบริบทจริงหรือไม่

ปัญหาที่ต้องตรวจสอบ: {problem_name} (รหัส: {code})

บริบท:
"""
{case_text}
"""

Candidates ที่ L1 ตรวจจับได้:
{candidates_json}

คำถาม:
1. ปัญหา "{problem_name}" ปรากฏในบริบทจริงหรือไม่?
2. ถ้าใช่ บุคคลใดเป็นผู้มีปัญหา?
3. หลักฐานอะไรสนับสนุนการตรวจสอบรหัสนี้?

ตอบเป็น JSON object:
{
  "validated_codes": [
    {
      "code": "...",
      "is_valid": true/false,
      "reason": "..."
    }
  ],
  "implicit_problems": [],
  "context_analysis": {}
}
```

**Discovery Prompt** (สำหรับหาปัญหาแฝง; ต้องอยู่ใน taxonomy และมีหลักฐานจากเคส):
```
นอกจากปัญหาที่ L1 ตรวจจับได้แล้ว มีปัญหาอื่นแฝงอยู่ในบริบทนี้หรือไม่?

พิจารณา:
- ปัญหาที่ไม่ได้พูดตรง ๆ แต่สืบเนื่องมาจากสถานการณ์
- ปัญหาของบุคคลอื่นในครอบครัว
- ผลกระทบระยะยาวที่อาจเกิดขึ้น

ตอบเป็น JSON:
{
  "implicit_problems": [
    {
      "code": "...",
      "name": "...",
      "confidence": 0.0-1.0,
      "reasoning": "...",
      "affected_person": "..."
    }
  ]
}
```

### 3.7.3 การเก็บผล L2

ผล L2 ที่ใช้ในงานถูกเก็บพร้อม `detection_level`, `review_status`, `validation_notes`
และหลักฐานจากข้อความจริง ระบบไม่ยกระดับรหัสที่อยู่นอก taxonomy และไม่ถือเหตุผลที่ไม่มี
evidence quote เป็นผลยืนยัน การเปรียบเทียบโมเดลที่รันแล้วอยู่ใน
[`evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json`](../../evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json)
ส่วนผลรายเคสที่ใช้เป็น snapshot อยู่ในไฟล์ที่อ้างในหัวข้อ 3.11

เมื่อ L2 ไม่ให้ verdict ระบบลด confidence และทำเครื่องหมาย `L1-L2Unadjudicated`
เพื่อให้ผ่านการทบทวนภายหลัง; เมื่อ L2 ไม่ยืนยันแต่ L1 มีหลักฐานและบริบทถูกต้อง
ระบบอาจคง candidate ไว้ด้วยสถานะ `L1-L2Disagreed` ตามกฎความปลอดภัยที่ implement จริง

---

## 3.8 Retrieval Pipeline และการจัดอันดับเอกสาร

### 3.8.1 Query Expansion

**Input**: Original query + Detected problems

การขยายคำค้นใช้ `expand_query_with_problems()` โดยพิจารณาปัญหาสูงสุด 3 รายการ
และ keywords สูงสุด 3 รายการต่อปัญหา

**Process**:
```python
def expand_query(original_query, detected_problems):
    # เริ่มจาก original
    expanded_terms = [original_query]
    
    # เพิ่มชื่อปัญหา
    for problem in sorted(detected_problems, key=lambda p: p.get("severity", 1), reverse=True)[:3]:
        expanded_terms.append(problem.name)
    
    # เพิ่ม keywords
    for problem in sorted(detected_problems, key=lambda p: p.get("severity", 1), reverse=True)[:3]:
        expanded_terms.extend(problem.keywords[:3])  # top 3
    
    # รวมเป็น query string (implementation จริงคงลำดับและตัดคำซ้ำ)
    expanded_query = ' '.join(expanded_terms)
    return expanded_query
```

**ตัวอย่าง**:
```
Original: "ปัญหาครอบครัว"

Detected Problems:
  - 1601 (การใช้สุราและแอลกอฮอล์)
  - T74 (ความรุนแรงในครอบครัว)
  - 1001 (ปัญหาเศรษฐกิจ)

Expanded:
"ปัญหาครอบครัว การใช้แอลกอฮอล์ แอลกอฮอล์ ดื่มสุรา ติดเหล้า 
 ความรุนแรงในครอบครัว ทำร้าย ทุบตี ทารุณกรรม 
 ปัญหาเศรษฐกิจ เงิน หนี้สิน รายได้"
```

### 3.8.2 Dual-Path Retrieval

ระบบรองรับหลายเส้นทางการค้นหา โดยแขน Hybrid ใช้ BM25 และ dense พร้อม RRF:

**Path 1: Lexical (BM25)**
```python
# ThaiBM25 (rank_bm25.BM25Okapi + newmm tokenizer)
bm25_results = bm25.search(expanded_query, top_k=25)
# -> List[Tuple[doc_id, score]]
```

**Path 2: Semantic (Dense)**
```python
# Encode query แล้วค้นใน LanceDB (cosine similarity บนเวกเตอร์ที่ normalize แล้ว)
query_embedding = model.encode(expanded_query, normalize_embeddings=True)

dense_results = dense_index.search(expanded_query, top_k=25)
# -> List[Tuple[doc_id, score]]
```

**Path 3 (Optional): HyDE**
```python
# Generate hypothetical document
hypo_doc = llm.generate(
    f"เขียนเอกสารที่ตอบคำถาม: {original_query}"
)

# Embed hypothetical doc (not query)
hypo_embedding = model.encode(hypo_doc)

# Search
hyde_results = dense_index.search(hypo_doc, top_k=15)
```

### 3.8.3 Reciprocal Rank Fusion (RRF)

รวมผลจากหลาย retrievers เป็นขั้นตอนดังนี้:

1. รวบรวมอันดับของเอกสารจาก BM25, Dense และเส้นทางที่เปิดใช้
2. ให้ contribution ตามอันดับของเอกสารในแต่ละเส้นทาง โดยใช้ `RRF k = 60`
3. รวม contribution ของเอกสารเดียวกันและเรียงจากคะแนนรวมสูงไปต่ำ
4. เก็บ candidate สูงสุด 30 รายการก่อนส่งให้ reranker

อันดับจริงและคะแนนจริงขึ้นกับ query และ artifact ของแต่ละ strategy
จึงไม่ใส่ตัวอย่างเอกสารหรือคะแนนสมมติในบทวิธี

**Hybrid Retrieval** = BM25 + Dense + RRF

**ผลลัพธ์**: ในแขน Hybrid ระบบรวม candidate สูงสุด 30 รายการ แล้ว rerank เหลือ
Top-15; แขน baseline เดี่ยวใช้ `top_k=15` ตามการประเมิน

**ภาพที่ 3.5: การรวมผลและการจัดอันดับ**

```mermaid
flowchart LR
    Q[Expanded query q'] --> B[BM25 top-25]
    Q --> D[Dense top-25]
    B --> R[RRF, k=60]
    D --> R
    R --> C[Candidate สูงสุด 30]
    C --> X[Cross-encoder reranker]
    X --> T[Top-15]
    T --> H[H2L score per document]
    H --> O[เรียงตาม S_final]
```

เอกสารที่ปรากฏในหลายเส้นทางจะสะสม contribution จากทุกอันดับ ส่วนเอกสารที่ไม่ปรากฏ
ในเส้นทางใดจะไม่มี contribution จากเส้นทางนั้น

---

## 3.9 กรอบการให้คะแนน H2L

H2L scoring ใช้การรวมคะแนนแบบ **log-linear** ตามฟังก์ชัน
`calculate_final_score_probabilistic()` ใน [`h2l/core.py`](../../h2l/core.py)
โดยนำคะแนน reranker มาปรับด้วยหลักฐานของปัญหาที่ตรวจพบและ relevance prior ของเคส
ระบบที่ใช้ในการทดลองไม่ใช้สูตร additive หรือ polarity penalty แบบแบ่งระดับที่เคยปรากฏ
ในฉบับก่อนหน้า

กระบวนการคำนวณมีลำดับดังนี้:

1. รับคะแนน `S_rerank` และรายการปัญหาจาก L1/L2
2. สร้าง prior ของปัญหาและคำนวณค่า adaptive strength จากจำนวนปัญหา confidence เฉลี่ย
   entropy และ KL penalty
3. คำนวณฟีเจอร์ต่อปัญหา 5 กลุ่ม ได้แก่ detection confidence, document-problem match,
   Bayesian prior, document specificity และ polarity gate
4. รวมฟีเจอร์ด้วยน้ำหนัก `0.35 / 0.30 / 0.15 / 0.10 / 0.10` ตามลำดับ และถ่วงด้วย
   co-occurrence เมื่อมีปัญหาหลายรหัสร่วมกัน
5. เฉลี่ย contribution ของปัญหาทั้งหมดเพื่อสร้าง log-linear boost แล้วคูณ relevance prior
6. บันทึกค่าระหว่างทางใน `h2l_breakdown` และใช้คะแนนสุดท้ายจัดอันดับเอกสาร

ฟีเจอร์ที่เป็นต่อเอกสารโดยตรงคือ document-problem match ส่วน prior, IDF, polarity
และตัวปรับ regularization เป็นค่าต่อปัญหาที่ช่วยปรับน้ำหนักของเคสเดียวกัน การแยกบทบาทนี้
ทำให้การตีความผลการจัดอันดับในบทที่ 4 ตรวจสอบย้อนกลับได้

ค่าที่ประกาศไว้แต่ไม่ได้อ่านระหว่างการรัน เช่น `L1_WEIGHT_BETA`, `EPSILON`,
`PROBLEM_RELEVANCE_WEIGHT` และ `IDF_CORPUS_SIZE` ไม่นำมาอธิบายเป็นพารามิเตอร์ของการทดลอง

### 3.9.1 Detection Confidence

ระบบนำ confidence จาก detector ซึ่งผ่านการปรับผลจาก L2 แล้วมาปรับเทียบตาม severity
ก่อนรวมกับฟีเจอร์อื่น ปัญหาที่มี severity สูงจะได้รับการขยายอิทธิพลของหลักฐานมากขึ้น
ส่วนปัญหาที่มี severity ต่ำจะถูกปรับให้นุ่มลง รายละเอียดการแปลงค่าและช่วงค่าดูได้จาก
`calculate_detection_probability()` และแผนภาพ H2L ในภาคผนวก

### 3.9.2 การคำนวณความคล้ายเอกสาร-ปัญหา

ระบบคำนวณค่า document-problem match เป็นขั้นตอนดังนี้:

1. เลือก `MATCHING_MODE` ของการทดลอง
2. โหมด `soft` รวมสัญญาณ semantic และ keyword แล้วใช้ margin activation เมื่อมี embedding
3. โหมด `keyword_soft` ใช้สัดส่วน keyword และโหมด `hard` ใช้การพบหรือไม่พบ keyword
4. ส่งค่า match ต่อเอกสารเข้าสู่การรวมฟีเจอร์ของ H2L

ค่า margin และสมการของแต่ละโหมดเก็บไว้ในไดอะแกรมและโค้ดต้นฉบับเพื่อให้ตรวจสอบซ้ำได้
โดยไม่ใส่ตัวอย่างเลขคำนวณซ้ำในเนื้อหาหลัก

### 3.9.3 โครงสร้าง breakdown ที่บันทึกจากการรัน

ระบบบันทึก `h2l_breakdown` ต่อเอกสารเพื่อให้ตรวจสอบย้อนกลับได้ โดยประกอบด้วย
คะแนน reranker, ค่า adaptive strength, prior และ regularization, ค่า feature ต่อรหัสปัญหา,
ค่า boost และคะแนนสุดท้าย `S_final` ค่าที่รายงานในบทที่ 4 จึงต้องอ่านจาก artifact ของ
การรันรอบนั้นโดยตรง

severity มีบทบาทเฉพาะในการปรับเทียบ confidence และสร้าง prior แบบปรับเรียบ ส่วน
specificity ใช้เป็น IDF และเป็นฟีเจอร์แยกจากการปรับ severity

### 3.9.4 ตัวอย่างการคำนวณจากเคสจริง `CHILD_004`

ตัวอย่าง `CHILD_004` ใช้ snapshot machine output และ automated qrels เพื่อแสดงลำดับ
การทำงานจริง: detector ส่ง candidate พร้อม evidence และ confidence, query expansion
เติมชื่อปัญหาและ keyword, retrieval สร้าง candidate pool, จากนั้น H2L คำนวณ feature ต่อ
รหัสและจัดอันดับเอกสารด้วย `S_final` ผลตัวเลขรายเอกสารให้อ่านจาก artifact ที่อ้างถึงใน
หัวข้อ 3.11 และ [`retrieval_qrels_cases.json`](../../evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json)
ไม่คำนวณซ้ำในเนื้อหาหลัก

### 3.9.5 ตัวอย่างผลของการตรวจจับมากเกินไป `FAMILY_001`

เคสนี้มี gold labels 4 รหัส แต่ snapshot ตรวจได้ 17 รหัส การส่งรหัสทั้งหมดเข้าสู่ prior
ทำให้ prior กระจายและลดอิทธิพลของรหัสที่เกี่ยวข้องจริง ขั้นตอนนี้ใช้เป็นตัวอย่าง failure
mode ของวิธีการ และตัวเลขผลลัพธ์ต้องอ้างจาก automated qrels ไม่ใช่ human relevance judgment

### 3.9.6 ตัวอย่างการคำนวณ metric จากผลการจัดอันดับจริง

การประเมินระดับผลลัพธ์ทำตามลำดับ: สร้าง relevance grades จาก qrels, คำนวณ metric
ของแต่ละอันดับ, เปรียบเทียบ baseline กับ H2L และตรวจสอบผลกับ artifact เดียวกัน กรณี
`FAMILY_001` แสดงว่าการเพิ่ม scoring ไม่ได้ทำให้ดีขึ้นทุกเคสเมื่อ detector ส่งรหัสเกินจริง
จึงรายงานเป็น failure mode แยกจากข้อสรุปของ human qrels

> **ที่มา**: [`evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json`](../../evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json)

## 3.10 Contextual Polarity Gates

Polarity gate เป็นขั้นตอนปรับน้ำหนักต่อปัญหาก่อนส่งค่าเข้าสู่ H2L scoring โดยรวมผลจาก
การปฏิเสธ ความยาวข้อความ และประธานของปัญหาเป็นค่าเดียว รายละเอียดสมการเต็มอยู่ใน
[`diagram_h2l_architecture.md`](../diagrams/diagram_h2l_architecture.md)

### 3.10.1 Negation gate

1. ระบุ span ของ keyword หรือชื่อปัญหา
2. ตรวจคำปฏิเสธย้อนหลังภายในขอบเขต clause ที่เกี่ยวข้อง
3. ใช้หน้าต่างแบบปรับตามข้อความในโหมด `balanced` (20–32 อักขระ)
4. แปลงสัดส่วนหลักฐานที่ถูกปฏิเสธเป็น `G_neg` ด้วย `NEG_LAMBDA = 0.6`
5. ใช้หน้าต่างสำรอง 30 อักขระเมื่อปิด adaptive window

### 3.10.2 Length gate

ระบบวัดความยาวข้อความ query หลังตัดช่องว่าง แล้วปรับเป็น `G_len` แบบ logarithmic
เพื่อไม่ให้ข้อความสั้นหรือยาวผิดปกติมีอิทธิพลมากเกินไป ไม่ใช้เกณฑ์จำนวนคำตายตัว

### 3.10.3 Subject gate

ระบบตรวจว่า problem subject เป็นผู้รับบริการเอง บุคคลอื่น หรือเป็นกรอบคำบอกเล่า
ถ้าเป็นบุคคลอื่นจะลดน้ำหนักด้วย `SUB_LAMBDA = 0.85` และถ้าเป็น reported framing
ใช้ `SUB_REPORTED_LAMBDA = 0.70` โดยใช้กฎนี้กับ severity ตั้งแต่ 3 ขึ้นไป

### 3.10.4 ขอบเขตของกลไก

การตรวจ actor/target, temporal context, counterfactual และการตัดรหัสซ้ำเป็นกฎของ
L1 detector และ context filters ใน `h2l/detector.py` ส่วน polarity gate มีเพียงสาม
องค์ประกอบข้างต้น จึงไม่ควรนับเป็น “7-gate architecture” หรืออ้างว่า H2L สร้าง
care plan/HIS output ในระเบียบวิธีการทดลองนี้

### 3.10.5 ตัวอย่างการคำนวณ Polarity Gate จากเคสจริง `NEG_SH_NEG`

เคส `NEG_SH_NEG` มี keyword ของ `X60-X84` และ `F32` อยู่ในประโยคปฏิเสธ
ระบบจึงคงหลักฐานไว้สำหรับการตรวจสอบ แต่ลดน้ำหนัก polarity ก่อนคำนวณคะแนนสุดท้าย
ผล `g_full_details` ที่ใช้ตรวจสอบได้อยู่ใน
[`evaluation_results/sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json)

---

## 3.11 รูปแบบผลลัพธ์การตรวจจับ

ผลตรวจจับจริงเก็บเป็น snapshot แยกจากบทวิธี โดยแต่ละ candidate มี `code`, `confidence`,
`matched_keywords`, `evidence_spans`, `context_valid`, `review_status` และ `review_action`.
ตัวอย่างที่ตรวจสอบย้อนกลับได้อยู่ใน
[`evaluation_results/detection_snapshot_typhoon8b_20260911.json`](../../evaluation_results/detection_snapshot_typhoon8b_20260911.json)
ซึ่งมี 101 เคสและระบุชัดว่าเป็น machine output (`human_judgment: false`)
จึงไม่ควรสร้างตัวเลขตัวอย่างใหม่ในบทนี้แล้วเรียกว่าเป็นผลการรันจริง

### 3.11.1 ตัวอย่างผลลัพธ์แบบราย candidate

ตัวอย่างจาก `CHILD_004` แสดง schema ที่ส่งต่อให้ retrieval:

```json
{
  "code": "1601",
  "confidence": 0.7457,
  "matched_keywords": ["สุรา", "ดื่มสุรา"],
  "matched_spans": [{"keyword": "ดื่มสุรา", "start": 262, "end": 270}],
  "context_valid": true,
  "detection_level": "L1",
  "review_status": "confirmed",
  "review_action": "keep"
}
```

candidate `T74` ของเคสเดียวกันมี `confidence=0.2537` และ `detection_level=L1-L2Unadjudicated` จึงยังเป็น candidate ที่ต้องทบทวน ไม่ใช่คำตอบที่ยืนยันแล้ว

**ภาพที่ 3.6: จุดตรวจสอบย้อนกลับของผลลัพธ์**

```mermaid
flowchart LR
    A[case_id] --> B[detection snapshot]
    B --> C[detected_codes + confidence]
    C --> D[expanded query]
    D --> E[retrieval artifact]
    E --> F[doc_id/chunk_id + base score]
    F --> G[h2l_breakdown]
    G --> H[final rank + metric]
    H --> I[automated qrels หรือ human qrels]
```

สายนี้ช่วยแยกสาเหตุของผลลัพธ์เป็นสามชั้น ได้แก่ การตรวจจับปัญหา การค้นคืน/จัดอันดับ และวิธีสร้าง qrels หากชั้นใดเปลี่ยนต้องระบุ artifact และ provenance ของชั้นนั้นใหม่

---

## 3.12 การประเมินผลระบบ

### 3.12.1 ชุดข้อมูล

**ตารางที่ 3.4: ชุดข้อมูลที่ใช้**

| Split | จำนวน | คำอธิบาย |
|:---|---:|:---|
| **Train** | 125 | สำหรับปรับ parameters |
| **Test** | 101 | สำหรับประเมินผล (ใช้รายงานในบทที่ 4) |
| **รวม** | 226 | ทั้งหมด |

> **ที่มา**: [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) และ [`evaluation_results/train_test_split_analysis.json`](../../evaluation_results/train_test_split_analysis.json)

**การแบ่งข้อมูล**: Family-level split
```python
# ครอบครัวเดียวกันต้องอยู่ split เดียวกัน
families = group_by_family(cases)
train_families, test_families = split_families(families, ratio=0.65)

train_cases = [c for f in train_families for c in f.cases]
test_cases = [c for f in test_families for c in f.cases]
```

**เหตุผล**: ป้องกัน data leakage (เคสในครอบครัวเดียวกันมักคล้ายกัน)

### 3.12.2 Baseline Systems

**4 baselines** ที่ทดสอบ:

| Baseline | วิธีการ | Implementation |
|:---|:---|:---|
| **BM25** | Keyword matching | `rank_bm25.BM25Okapi` + PyThaiNLP newmm tokenizer |
| **Dense (Naive RAG)** | Embedding similarity | `intfloat/multilingual-e5-base` (768 dims) + LanceDB |
| **HyDE** | Hypothetical doc embeddings | Typhoon 2 8B (สร้างเอกสารสมมติ) + e5-base |
| **Hybrid (basic)** | BM25 + Dense + RRF + Reranker | Combined + `BAAI/bge-reranker-v2-m3` |

### 3.12.3 Metrics

**Retrieval Quality**:
- **nDCG@15**: Normalized Discounted Cumulative Gain ที่ Top-15
- **MAP@15**: Mean Average Precision ที่ Top-15
- **MRR**: Mean Reciprocal Rank

**Polarity Safety** (แยกต่างหาก):
- **Accuracy**: ถูกต้องทั้งหมด
- **NDR**: Negation Detection Rate
- **FPR**: False Positive Rate
- **F1**: F1-score

### 3.12.4 Paired Comparison

เปรียบเทียบแต่ละ baseline กับ H2L แบบ paired:

```
For each query q:
  baseline_score = baseline.search(q)
  h2l_score = h2l.search(q, detected_problems)
  
  if h2l_score > baseline_score:
    improvements += 1
  elif h2l_score < baseline_score:
    degradations += 1
  else:
    ties += 1

report:
  win_rate = improvements / total_queries
  p_value = wilcoxon_signed_rank_test(baseline, h2l)
```

### 3.12.5 Ablation Study

ปิด component ทีละตัวเพื่อวัดความสำคัญ:

```
Full system = L1 + L2 + H2L_scoring + Polarity_gate

Ablations:
  [-L1]        → วัด impact ของ L1 detection
  [-L2]        → วัด impact ของ L2 validation
  [-H2L]       → วัด impact ของ H2L scoring
  [-Polarity]  → วัด impact ของ polarity gate
```

### 3.12.6 Expert Evaluation

การประเมินโดยผู้เชี่ยวชาญใช้แบบฟอร์ม relevance judgment ที่สุ่ม 100 คู่
จาก pool 5,497 คู่ และเพิ่มคู่ซ้ำ 5 คู่เพื่อวัดความสม่ำเสมอ รวม 105 แถวต่อผู้ประเมิน
สำหรับผู้ประเมิน 3 คน (A, B, C) ตาม manifest ใน
[`human_evaluation/relevance_judgment/_sample_manifest.json`](../../human_evaluation/relevance_judgment/_sample_manifest.json)

**Protocol ที่กำหนดล่วงหน้า**:
1. ให้คะแนนความเกี่ยวข้องของเอกสารกับปัญหาในเคสด้วยมาตรา 0 (ไม่เกี่ยวข้อง), 1 (เกี่ยวข้องบางส่วน), 2 (เกี่ยวข้องมาก)
2. ไม่เปิดเผย machine grade หรือคะแนนของผู้ประเมินคนอื่น
3. รวมผลด้วย majority vote; กรณี 0, 1, 2 ต่างกันใช้ median
4. คำนวณ Fleiss' kappa และ Cohen's kappa รายคู่หลังได้รับแบบฟอร์มครบทั้งสามชุด

ผลที่ได้รับเมื่อ **17 กันยายน 2569** มีคะแนนครบทั้ง 105 แถวจากผู้ประเมินแต่ละคน
จึงคำนวณ agreement และ consensus ได้แล้ว ผลหลักคือ Fleiss' κ = 0.5089,
ความเห็นตรงกันทั้งสามคน 56/100 คู่ และ Cohen's kappa แบบถ่วงน้ำหนักเชิงเส้น
รายคู่ A--B = 0.4941, A--C = 0.5491 และ B--C = 0.6729 รายละเอียดอยู่ใน
[`evaluation_results/relevance_judgment_agreement.json`](../../evaluation_results/relevance_judgment_agreement.json)

สคริปต์สร้าง human qrels จาก consensus 100 คู่ไว้ที่
[`evaluation_results/corpus_qrels_human.json`](../../evaluation_results/corpus_qrels_human.json)
แต่ qrels นี้ครอบคลุมเพียง 100/5,497 คู่ (1.82%) และมี 51 เคสที่มี chunk เกี่ยวข้องอย่างน้อยหนึ่งรายการ
จึงใช้สำหรับรายงานความสอดคล้องและการตรวจสอบความเป็นอิสระของป้ายกำกับเท่านั้น
ยังไม่ใช้แทน qrels อัตโนมัติในการคำนวณ metric ของ benchmark ทั้ง 101 เคส

ดังนั้น human qrels จึงเป็น **offline evaluation lane** แยกจาก runtime: ใช้ตรวจว่าการให้
คะแนนของผู้ประเมินมีความสอดคล้องกันเพียงใด และใช้เปรียบเทียบกับ automated qrels โดยไม่ทำให้
การประมวลผลจริงต้องรอมนุษย์หรือรับป้ายกำกับจากผลการจัดอันดับเดียวกัน ซึ่งช่วยรักษา
ความสามารถในการทำซ้ำและแยก provenance ของการตรวจสอบออกจากผลการทดลองหลัก

ตัวอย่างการรวมผลจากคู่ `NEG_LH_POS_V2::chunk_e2ba344909b1` คือผู้ประเมิน A, B และ C
ให้คะแนน 0, 1 และ 2 ตามลำดับ จึงใช้ค่ามัธยฐานเป็น consensus = 1 ตามกติกาที่กำหนดไว้ล่วงหน้า
ส่วน coverage เท่ากับ 1.82% ของคู่ทั้งหมด ไม่ตีความคู่ที่ไม่ได้สุ่ม
ว่าเป็นคะแนน 0

**ภาพที่ 3.7: ขั้นตอนการสร้าง human consensus qrels**

```mermaid
flowchart LR
    P["Pool 5,497 คู่<br/>case-chunk"] --> S["Stratified sample<br/>100 คู่ไม่ซ้ำ + 5 คู่ซ้ำ"]
    S --> A["ผู้ประเมิน A<br/>0 / 1 / 2"]
    S --> B["ผู้ประเมิน B<br/>0 / 1 / 2"]
    S --> C["ผู้ประเมิน C<br/>0 / 1 / 2"]
    A --> Q{"ครบ 3 คะแนน<br/>ต่อคู่หรือไม่?"}
    B --> Q
    C --> Q
    Q -->|"เสียงข้างมาก"| M["Consensus grade"]
    Q -->|"0, 1, 2 ต่างกัน"| D["Median grade"]
    D --> M
    M --> K["Fleiss kappa<br/>pairwise Cohen kappa"]
    M --> H["Human qrels เฉพาะ 100 คู่<br/>coverage = 1.82%"]
    H -.-> X["ไม่ใช้แทน automated qrels<br/>ของ benchmark ทั้งคลัง"]
```

แผนภาพนี้แสดงว่าคู่ซ้ำใช้วัดความสม่ำเสมอภายในผู้ประเมิน แต่ไม่เพิ่มน้ำหนักของผู้ประเมิน
ในการรวมคะแนน โดยสคริปต์ใช้คะแนนครั้งแรกของคู่ที่ซ้ำสำหรับ agreement และ consensus

**Inclusion criteria สำหรับผู้เชี่ยวชาญ**:
- นักสังคมสงเคราะห์ หรือ
- จิตแพทย์ หรือ
- นักวิชาการด้านสังคมสงเคราะห์
- ประสบการณ์ >= 5 ปี

### 3.12.7 Statistical Testing

ผล retrieval ใช้ paired Wilcoxon signed-rank test ตามที่สคริปต์ประเมินผลกำหนด
และรายงาน effect size/การปรับ multiple comparisons ใน artifact ของแต่ละ RQ
โดยไม่ใส่ค่าตัวอย่างสมมติในบทวิธี รายละเอียดคำสั่งสร้างซ้ำอยู่ใน
[`docs/REPRODUCING_RESULTS.md`](../../docs/REPRODUCING_RESULTS.md)

---

## 3.13 สรุปบท

บทนี้นำเสนอวิธีดำเนินการวิจัยและการออกแบบระบบ H2L ครบทั้ง 6 ขั้นตอน ตั้งแต่การเตรียมข้อมูล การออกแบบ taxonomy การพัฒนา L1/L2 detection การสร้าง retrieval pipeline การพัฒนา H2L scoring และ polarity gates ไปจนถึงการประเมินผล

**สรุปพารามิเตอร์สำคัญ**:

| Component | Parameter | ค่าที่ใช้ | Rationale |
|:---|:---|---:|:---|
| **Chunking** | Minimum / maximum | 100 / 2,000 อักขระ | ค่าจาก `h2l/config.py` |
| | Overlap | 300 อักขระ | ป้องกันตัดข้อมูลครึ่ง |
| **L1 Detection** | Context multiplier threshold | 0.80 | แยก candidate ที่ผ่าน context rule กับ `L1-NeedsValidation` |
| | Base confidence | 0.50 | เริ่มต้นกลาง ๆ |
| | Confidence range | 0.05–0.95 | clamp หลังรวม evidence และ context multiplier |
| | Final output minimum confidence | 0.25 | กรอง candidate ที่ความเชื่อมั่นต่ำมากใน `detect_problems()` |
| **L2 Validation** | Model | Typhoon 2 8B / Gemma 3 4B | ความแม่นยำภาษาไทยและความคุ้มค่าทรัพยากร |
| | Context window | 8192 tokens | พอสำหรับ case text + candidates |
| | Max tokens | 2048–4096 | เพิ่มเป็น 2 เท่าถ้า truncate |
| **Retrieval** | BM25 / fusion candidate | 25 / 30 | ค่าจาก `h2l/config.py` ในแขน Hybrid |
| | Top-K final | 15 | จำนวนที่ user อ่านได้ |
| | RRF k | 60 | ค่า default ที่ดี |
| **H2L Scoring** | Feature weights | 0.35 / 0.30 / 0.15 / 0.10 / 0.10 | confidence / semantic / prior / IDF / polarity |
| | Matching mode | `soft` | margin-aware semantic match เป็นค่าเริ่มต้น |
| **Polarity Gate** | `NEG_LAMBDA` | 0.60 | $G_{neg}$ แบบต่อเนื่อง |
| | Adaptive window | 20–32 อักขระ | balanced; fallback 30 อักขระ |
| | Subject gate | 0.85 / 0.70 | third-party / reported framing |

**ผล retrieval ที่มีอยู่ในบทที่ 4** ยังคงอ้างอิง automated corpus qrels จาก keyword matching
เพราะ human qrels ครอบคลุมเฉพาะตัวอย่าง 100 คู่ ผู้ประเมินช่วยตรวจสอบความสอดคล้องและ
ความแตกต่างจาก keyword judge ได้ แต่ยังไม่เพียงพอสำหรับการแทนที่ป้ายกำกับทั้งคลัง

บทถัดไปจะนำเสนอผลการทดลองจริงและการวิเคราะห์เชิงลึก โดยระบุแหล่ง qrels และสถานะ
human judgment แยกกันอย่างชัดเจน

---

## 3.14 เอกสารอ้างอิงประจำบทที่ 3 (References - APA 7th Edition)

กระทรวงการพัฒนาสังคมและความมั่นคงของมนุษย์. (2560). *ระเบียบกระทรวงการพัฒนาสังคมและความมั่นคงของมนุษย์ ว่าด้วยการสงเคราะห์ครอบครัวผู้มีรายได้น้อยและผู้ไร้ที่พึ่ง พ.ศ. 2560*. ราชกิจจานุเบกษา เล่ม 134 ตอนพิเศษ 171 ง. หน้า 10–13.

กระทรวงสาธารณสุข. (2563). *คู่มือมาตรฐานการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์ (Medical Social Work Practice Standards)*. กรมการแพทย์ กระทรวงสาธารณสุข.

Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. In *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 758–759). https://doi.org/10.1145/1571941.1572114

Gao, L., Ma, X., Lin, J., & Callan, J. (2023). Precise zero-shot dense retrieval without relevance labels. In *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 1762–1777). https://doi.org/10.18653/v1/2023.acl-long.99

Harkema, H., Dowling, J. N., Thornblade, T., & Chapman, W. W. (2009). ConText: An algorithm for determining negation, experiencer, and temporality in clinical notes. *Journal of Biomedical Informatics*, 42(5), 839–851. https://doi.org/10.1016/j.jbi.2009.05.002

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems*, 33, 9459–9474.

พระราชบัญญัติการป้องกันและแก้ไขปัญหาการตั้งครรภ์ในวัยรุ่น พ.ศ. 2559. (2559, 31 มีนาคม). *ราชกิจจานุเบกษา*. เล่ม 133 ตอนที่ 30 ก. หน้า 1–11.

พระราชบัญญัติคุ้มครองเด็ก พ.ศ. 2546. (2546, 2 ตุลาคม). *ราชกิจจานุเบกษา*. เล่ม 120 ตอนที่ 95 ก. หน้า 1–25.

พระราชบัญญัติสุขภาพจิต พ.ศ. 2551 (และที่แก้ไขเพิ่มเติม ฉบับที่ 2 พ.ศ. 2562). (2551, 20 กุมภาพันธ์). *ราชกิจจานุเบกษา*. เล่ม 125 ตอนที่ 36 ก. หน้า 1–18.

ประมวลกฎหมายยาเสพติด พ.ศ. 2564. (2564, 8 พฤศจิกายน). *ราชกิจจานุเบกษา*. เล่ม 138 ตอนที่ 73 ก. หน้า 1–55.

Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends® in Information Retrieval*, 3(4), 333–389. https://doi.org/10.1561/1500000019

Xiao, S., Liu, Z., Zhang, P., & Muennighoff, N. (2023). C-Pack: Packaged resources to advance general Chinese embedding. *arXiv preprint arXiv:2309.07597*. https://doi.org/10.48550/arXiv.2309.07597
