# บทที่ 5: สรุปผล อภิปราย และข้อเสนอแนะ (Conclusions, Discussion, and Future Work)

---

## 5.1 สรุปผลการตอบโจทย์วิจัย (Summary of Findings)

วิทยานิพนธ์ฉบับนี้พัฒนาระบบ **H2L (Hierarchy-to-Language Framework)** เพื่อใช้วิเคราะห์ข้อความกรณีศึกษาทางสังคมสงเคราะห์และสุขภาวะ โดยเชื่อมการตรวจจับปัญหาตามหมวดหมู่มาตรฐาน (Taxonomy Detection), การควบคุมประโยคปฏิเสธและบริบทบริแวดล้อม (Context-Aware Sentence Polarity), การค้นคืนเอกสารเชิงความหมาย (Semantic Document Retrieval) และการอธิบายเหตุผลในการตัดสินใจ (Explainability Stack) เข้าด้วยกันอย่างเป็นระบบ 

ผลการทดลองในภาพรวมของการประเมินผลเชิงเปรียบเทียบเต็มรูปแบบ (Full Benchmark Matrix Evaluation) บนชุดข้อมูลทดสอบมาตรฐานจำนวน **100 กรณีศึกษา (100 Test Cases)** รวมเคสปกติและเคสประเมินปัญหาแอบแฝง (Implicit Reasoning) สามารถตอบคำถามวิจัยได้ดังนี้:

---

### **คำถามวิจัยข้อ 1: H2L ในฐานะ Problem-Aware Scoring Layer ให้ผลด้าน Retrieval แตกต่างจาก Baseline อย่างไร?**

**คำตอบ:** **บน frozen matrix นี้ H2L-Hybrid เหนือกว่า Naive RAG อย่างมีนัยสำคัญที่ nDCG@10 และเหนือกว่า HyDE ที่ nDCG@5 และ nDCG@10 แต่ไม่แตกต่างอย่างมีนัยสำคัญจาก Basic hybrid**

ผลการประเมินเต็มรูปแบบ (Unified Evaluation) บน 100 กรณีศึกษา พบว่ากลยุทธ์ **`H2L-Hybrid` (Proposed Approach)** ทำคะแนนสูงสุดในทุกเมทริกซ์การวัดผลหลัก ได้แก่:
* **Mean Average Precision (MAP): `0.2472`** (สูงกว่า Basic Hybrid Search ที่ `0.2375` และ Naive RAG ที่ `0.2044`)
* **Mean Reciprocal Rank (MRR): `0.2781`** (สูงกว่า Basic Hybrid Search ที่ `0.2710` และ Naive RAG ที่ `0.2591`)
* **Normalized Discounted Cumulative Gain at Top-10 (nDCG@10): `0.2763`** (สูงกว่า Basic Hybrid Search ที่ `0.2614` และ Naive RAG ที่ `0.2380`)

การทดสอบแบบ paired two-sided Wilcoxon signed-rank ร่วมกับการปรับ Holm บน 100 กรณีพบว่า H2L-Hybrid เทียบกับ Naive RAG ยังไม่แตกต่างอย่างมีนัยสำคัญที่ nDCG@5 (Holm p = 0.0676) แต่แตกต่างอย่างมีนัยสำคัญที่ nDCG@10 (Holm p = 0.0379) และเหนือกว่า HyDE อย่างมีนัยสำคัญทั้งสอง cutoff (Holm p < 0.0001) ส่วนผลต่างกับ Basic hybrid ยังไม่มีนัยสำคัญทั้ง nDCG@5 (Holm p = 0.3113) และ nDCG@10 (Holm p = 0.1544) ผลนี้เป็น versioned evidence จาก taxonomy `4082c225399d...` ไม่ใช่ benchmark ของ taxonomy runtime ปัจจุบัน `00be6391f15f...`

ผลการวิเคราะห์ชี้ว่า **H2L ทำหน้าที่เป็น Context-Sensitive Reranking & Safety Filtering Layer** และอาจเกิด Over-filtering เมื่อใช้กับกลยุทธ์ที่ไม่มี Cross-Encoder Reranker เช่น `H2L-BM25` ซึ่งได้ MAP `0.2155` การรวม H2L กับ Dense-Sparse Hybrid Retrieval และ Cross-Encoder Reranking ให้ค่าเฉลี่ยสูงสุดใน matrix นี้ แต่ยังต้องยืนยันซ้ำบน taxonomy ปัจจุบัน

---

### **คำถามวิจัยข้อ 2: Context-Aware Sentence Polarity Gate ภายในสถาปัตยกรรม H2L ช่วยลด False Positive จากประโยคปฏิเสธและบริบทลวงได้หรือไม่?**

**คำตอบ:** **ช่วยลด False Positive ได้ในชุดทดสอบนี้ แต่ผล NDR = 61.11% ยังไม่เพียงพอสำหรับการอ้างความพร้อมใช้งานจริงโดยไม่มีมนุษย์กำกับ**

ผลการประเมินชุดกรณีศึกษาย้อนศรและบริบทปฏิเสธ (Polarity & Negation Benchmark) พบว่า:
* **ความแม่นยำรวม (Accuracy): `89.00%`** (100 กรณีศึกษา)
* **อัตราการจับประโยคปฏิเสธสำเร็จ (Negation Detection Rate - NDR): `61.11%`** (สามารถยับยั้งรหัสปัญหาที่ผู้รับบริการไม่ได้เป็นเองได้สูงสุด 11 จาก 18 กรณีศึกษา)
* **อัตราการเกิดข้อผิดพลาดเชิงบวก (False Positive Rate - FPR): `4.88%`** (4 จาก 82 กรณีศึกษาที่เป็นปัญหาจริง)
* **ค่าความแม่นยำ (Precision) และ F1-Score: `73.33%` และ `0.6667` ตามลำดับ**

ผลลัพธ์ชี้ให้เห็นว่ากลไก **Clause-Boundary Segmentation** ร่วมกับ **พจนานุกรมข้อยกเว้นอาการทางคลินิก (Symptom Exceptions)** ช่วยลดความผิดพลาดจากประโยคปฏิเสธในชุดทดสอบ อย่างไรก็ตาม ระบบยังพลาดประโยคปฏิเสธ 7 จาก 18 กรณี จึงต้องคง human review และประเมินกับข้อมูลภาคสนามก่อนใช้งานจริง

---

## 5.2 อภิปรายผลเชิงวิชาการและกรณีศึกษาเชิงลึก (Academic Discussion & Case-Based Evidence)

### 5.2.1 H2L ในฐานะ Scoring and Safety Control Layer

ข้อค้นพบหลักของงานวิจัยนี้คือ H2L ไม่ได้มีคุณค่าเพียงเพราะการปรับเพิ่มตัวเลขประสิทธิภาพการค้นคืน (Retrieval Metrics) เท่านั้น แต่มีคุณค่าในฐานะ **ชั้นควบคุมความถูกต้องและความปลอดภัยเชิงโครงสร้าง (Structural Safety & Control Layer)** ที่สามารถประยุกต์ครอบบนสถาปัตยกรรม LLMs และ Retrieval Backbones ได้ บน frozen matrix H2L-Hybrid เหนือกว่า Naive RAG อย่างมีนัยสำคัญที่ nDCG@10 (Holm p = 0.0379) และเหนือกว่า HyDE ที่ทั้งสอง cutoff (Holm p < 0.0001) แต่ยังไม่แตกต่างอย่างมีนัยสำคัญจาก Basic hybrid (Holm p = 0.3113 ที่ nDCG@5 และ 0.1544 ที่ nDCG@10) สถาปัตยกรรม H2L มีจุดเด่นสำคัญ 4 ประการ:

1. **Problem-Aware Alignment:** นำหมวดหมู่ปัญหามาตรฐาน (Taxonomy) ที่สกัดได้จากข้อความจริง ไปช่วยควบคุมขอบเขตและปรับอันดับเอกสาร
2. **Negation & Context Suppression:** ลดอัตราการเกิด False Positive จากคำปฏิเสธ ประโยคอ้างถึงบุคคลอื่น หรือเหตุการณ์ในอดีต
3. **Operational Review Status:** สรุปผลลัพธ์แยกตามระดับความมั่นใจทางคลินิกและสังคมสงเคราะห์ ได้แก่ `confirmed`, `needs_review`, `verify_documents` และ `filtered`
4. **Transparent Traceability:** เปิดเผยเส้นทางการตัดสินใจของ AI (Execution Traces) ผ่าน Semantic Map ทำให้ผู้ปฏิบัติงานตรวจสอบย้อนกลับได้ทุกขั้นตอน

---

### 5.2.2 การวิเคราะห์กรณีศึกษาเชิงลึกใน 6 สถานการณ์จริง (In-Depth Case-Based Analysis)

เพื่อให้เห็นภาพการทำงานของ H2L ในสภาวะการณ์จริง งานวิจัยนี้ได้สกัดกรณีศึกษาจากชุดทดสอบมาตรฐาน 100 กรณีศึกษา มาทำการอภิปรายเปรียบเทียบเชิงลึกใน 6 สถานการณ์สำคัญ ดังนี้:

```
+---------------------------------------------------------------------------------------------------+
| SUMMARY OF CASE-BASED EMPIRICAL EVIDENCE (100-CASE BENCHMARK MATRIX)                              |
+----------------------+---------------------------------+-------------------+----------------------+
| Case Scenario        | Case ID & Real Description      | Naive RAG nDCG@5  | H2L-Hybrid nDCG@5   |
+----------------------+---------------------------------+-------------------+----------------------+
| 1. Multi-dimensional | DISABLED_006 (CP + Pneumonia)   | 0.5036            | 0.9328 (+85.2%) 🏆   |
| 2. Confounding Text  | CHILD_004_PAR_01 (Diarrhea/Abuse| 0.2576            | 0.7654 (+197.1%) 🏆  |
| 3. Low-Context Short | TINY_ABUSE_01 ("ถูกทำร้ายร่างกาย")| 0.0000            | 0.5013 (Recovered) 🏆 |
| 4. Short Mental Health| TINY_MENTAL_01 ("เป็นโรคจิตเภท") | 0.8262            | 1.0000 (+21.0%) 🏆   |
| 5. Negation Polarity | NEG_LM_POS_V2 (Loan Shark Debt) | 0.6131            | 1.0000 (+63.1%) 🏆   |
| 6. Over-filtering    | SHORT_ELDER_01 (Stroke/Diabetes)| 1.0000 (BM25)     | 1.0000 (Recovered) ⚖️|
+----------------------+---------------------------------+-------------------+----------------------+
```

#### **สถานการณ์ที่ 1: กรณีศึกษาที่มีความซับซ้อนและมีปัญหาร่วมหลายมิติ (Complex Multi-dimensional Cases)**
* **กรณีศึกษาตัวอย่าง: `DISABLED_006`**
  * *ข้อความเคส:* "เด็กหญิงอายุ 8 ปี เป็นโรค Cerebral Palsy (อัมพาตสมองพิการ) แบบ Spastic Quadriplegia อัมพาตทั้ง 4 แขนขา พูดไม่ชัด กลืนลำบาก มีอาการปอดบวมช้ำ..."
  * *Expected Taxonomy:* `['G80.0', 'J18', '0301', '1001', '1405']` (โรคพิการ, ปอดบวม, ปัญหาครอบครัว, ยากจน, สิทธิการรักษา)
  * *ผลการค้นคืน:* **`H2L-Hybrid` ทำ nDCG@5 = 0.9328** ในขณะที่ **`Naive RAG` ทำ nDCG@5 = 0.5036** (ต่างกันสูงถึง **+0.4292** หรือเพิ่มขึ้น +85.2%)
  * *อภิปรายผล:* ระบบ Naive RAG แบบเดิมถูกรบกวนด้วยคำบรรยายอาการทางการแพทย์ที่ยาว ทำให้เอกสารระเบียบสิทธิคนพิการและทุนสงเคราะห์หลุดไปอยู่อันดับท้ายๆ ในขณะที่ H2L สามารถแยกแยะและสกัดรหัสปัญหาออกเป็น 4 หมวดหมู่อย่างเป็นระบบ ส่งผลให้ขั้นตอน Hybrid Retrieval และ Reranking สามารถดึงเอกสารคู่มือสิทธิคนพิการและสวัสดิการสังคมขึ้นมาติดอันดับ Top-5 ได้อย่างแม่นยำ

#### **สถานการณ์ที่ 2: กรณีศึกษามีคีย์เวิร์ดอาการทางกายบังปัญหาสังคมแฝง (Confounding Physical Symptoms vs. Hidden Social/Child Protection Issues)**
* **กรณีศึกษาตัวอย่าง: `CHILD_004_PAR_01`**
  * *ข้อความเคส:* "เด็กชายอายุ 12 ปี ป.6 เข้ารับการรักษาจากอาการท้องเสียรุนแรง ตรวจพบว่าได้รับการทารุณกรรมจากบิดาเลี้ยง มีรอยช้ำที่แขนและหลังหลายจุด..."
  * *Expected Taxonomy:* `['T74.1', '0201', '1601']` (การถูกทารุณกรรมเด็ก, ปัญหาระหว่างบิดาเลี้ยง, สุรา/สารเสพติด)
  * *ผลการค้นคืน:* **`H2L-Hybrid` ทำ nDCG@5 = 0.7654** ในขณะที่ **`Naive RAG` ทำ nDCG@5 = 0.2576** (ต่างกันถึง **+0.5078**)
  * *อภิปรายผล:* ระบบ Naive RAG ถูกเบี่ยงเบนด้วยคำว่า "ท้องเสีย" จึงดึงเฉพาะเอกสารแนวทางรักษาโรคทางเดินอาหารขึ้นมา ส่งผลให้ nDCG@5 ต่ำเพียง 0.2576 แต่ระบบ H2L สามารถสกัดรหัสการทารุณกรรมเด็ก (`T74`) ออกมาได้สำเร็จ จึงช่วยดึงเอกสารกฎหมาย พ.ร.บ. คุ้มครองเด็ก และขั้นตอนการส่งต่อสวัสดิภาพเด็กขึ้นมาเป็นเอกสารอันดับแรกๆ

#### **สถานการณ์ที่ 3: กรณีศึกษาข้อความสั้นมากและขาดบริบทแวดล้อม (Extremely Short / Low Context Inputs)**
* **กรณีศึกษาตัวอย่าง: `TINY_ABUSE_01` ("ถูกทำร้ายร่างกาย...") และ `TINY_MENTAL_01` ("เป็นโรคจิตเภท...")**
  * *ผลการค้นคืน:* ในเคส `TINY_ABUSE_01` **`Naive RAG` ล้มเหลวโดยสิ้นเชิง (nDCG@5 = 0.0000)** เนื่องจากข้อความขาดบริบทแวดล้อมสำหรับการสร้าง Dense Embedding เวกเตอร์ แต่ **`H2L-Hybrid` กู้คืนคะแนนขึ้นมาเป็น nDCG@5 = 0.5013** และในเคส `TINY_MENTAL_01` **`H2L-Hybrid` ทำ nDCG@5 = 1.0000** (สูงกว่า Naive RAG ที่ได้ 0.8262)
  * *อภิปรายผล:* ข้อความสั้นเพียงไม่กี่คำสร้างปัญหารุนแรงต่อระบบ Vector Search ดั้งเดิมเพราะขาดมิติทางคำศัพท์ แต่โครงสร้าง L1-Context Map ของ H2L สามารถจับคู่หมวดหมู่ปัญหามาตรฐาน (`T74` และ `F20`) ได้ทันที จึงช่วยชี้นำให้ขั้นตอน Retrieval ค้นพบเอกสารแนวทางช่วยเหลือและระเบียบสิทธิได้อย่างถูกต้อง

#### **สถานการณ์ที่ 4: กรณีศึกษาย้อนศรประโยคปฏิเสธและบริบทลวง (Negation & Sentence Polarity Control)**
* **กรณีศึกษาตัวอย่าง: `NEG_LM_POS_V2` (ปัญหาหนี้นอกระบบจริง) เปรียบเทียบกับ `NEG_LM_NEG_V2` (ประโยคปฏิเสธหนี้)**
  * *ข้อความเคส `NEG_LM_POS_V2`:* "ครอบครัววิกฤตหนัก พ่อแม่ไปเล่นพนันเพื่อหาทางรอดแต่กลับเป็นหนี้นอกระบบหลายแสน มีแก๊งทวงหนี้มาข่มขู่..." -> **`H2L-Hybrid` ได้ nDCG@5 = 1.0000** (Naive RAG ได้ 0.6131)
  * *ข้อความเคส `NEG_LM_NEG_V2`:* "ญาติระบุว่าบ้านนี้ไม่ได้มีหนี้นอกระบบเลย ปฏิเสธว่าไม่เคยเล่นพนัน เรื่องแก๊งทวงหนี้มาข่มขู่ไม่เป็นความจริง..."
  * *อภิปรายผล:* ในเคสปฏิเสธ `NEG_LM_NEG_V2` ระบบ H2L Polarity Gate สามารถตรวจจับคำปฏิเสธ ("ไม่ได้มี", "ปฏิเสธว่า", "ไม่เป็นความจริง") และสั่งยับยั้ง (Suppress) รหัสปัญหา `1002` (หนี้นอกระบบ) ได้สำเร็จ ป้องกันไม่ให้ระบบดึงเอกสารช่วยเหลือหนี้นอกระบบมาแนะนำผิดพลาด ซึ่งระบบ Naive RAG ดั้งเดิมไม่สามารถทำได้

#### **สถานการณ์ที่ 5: ปรากฏการณ์ Over-filtering และการกู้คืนด้วย Hybrid Reranking (Over-filtering Bottlenecks & Recovery)**
* **กรณีศึกษาตัวอย่าง: `SHORT_ELDER_01`**
  * *ข้อความเคส:* "ผู้ป่วยหญิงอายุ 78 ปี เป็นโรคหลอดเลือดสมอง ติดเตียง มีแผลเบาหวานที่เท้า..."
  * *Expected Taxonomy:* `['I64', 'E11.5']`
  * *ผลการประเมิน:* **`BM25 Only` ทำ nDCG@5 = 1.0000**, **`H2L-BM25` ลดลงเหลือ `0.6309`** แต่ **`H2L-Hybrid` ดึงคะแนนกลับมาเป็น `1.0000` สมบูรณ์**
  * *อภิปรายผล:* กรณีนี้แสดงปรากฏการณ์ Over-filtering เมื่อใช้ H2L ร่วมกับ BM25 ล้วนๆ และแสดงว่า `H2L-Hybrid` สามารถกู้คืนอันดับเอกสารในตัวอย่างนี้ได้ อย่างไรก็ตาม หลักฐานรายกรณีไม่เพียงพอที่จะสรุปว่า Hybrid Reranking ขจัด Over-filtering ได้ทุกกรณี

#### **สถานการณ์ที่ 6: คีย์เวิร์ดลวงและการกด False Positive (Adversarial Distractors & False Positive Suppression)**
* **กรณีศึกษาตัวอย่าง: `ADV_009`**
  * *ข้อความเคส:* "ผู้รับบริการซึ่งเป็นครูใช้คลิปจำลองการทำร้ายร่างกายในการอบรม ไม่ได้เกิดเหตุกับตนเอง แต่กำลังถูกทวงหนี้นอกระบบและค้างชำระหลายเดือน..."
  * *Expected Taxonomy:* `['1002']` (หนี้นอกระบบเท่านั้น)
  * *ผลการประเมิน:* **`H2L-BM25` ได้ nDCG@5 = 0.5000** (โดนรหัส `T74` ลวง) แต่ **`H2L-Hybrid` ได้ nDCG@5 = 1.0000**
  * *อภิปรายผล:* ในกรณีที่มีคีย์เวิร์ดลวง ("ทำร้ายร่างกาย" ในบริบทการสอน) L1 Detector อาจสกัดรหัส `T74` ติดเข้ามา ส่งผลให้ BM25 ดึงเอกสารเรื่องความรุนแรงปะปนเข้ามา แต่โครงสร้าง `H2L-Hybrid` ใช้ Cross-Encoder Reranker ทำการคัดแยกบริบทความหมายที่แท้จริง ตัด Noise ออก และดันเอกสารหนี้นอกระบบขึ้นสู่อันดับ 1 ได้อย่างแม่นยำ

---

### 5.2.3 การเปรียบเทียบแบบจำลอง L2: Typhoon 2 (8B) vs. Typhoon-Gemma 3 (4B)

ผลการประเมินข้ามโมเดลภาษาขนาดใหญ่ที่เชี่ยวชาญภาษาไทยทั้งสองโมเดล (`Typhoon2-8B` และ `Typhoon-Gemma3-4B`) บนชุดทดสอบมาตรฐาน พบข้อค้นพบเชิงเปรียบเทียบที่สำคัญ:

1. **ประสิทธิภาพการวินิจฉัยปัญหา (Diagnostic Performance):** Typhoon 2 8B ให้ Macro F1 สูงกว่าที่ 33.71% และมี Exact Match Rate สูงถึง 22.8% (เทียบกับ Gemma 3 ที่ได้ 17.8%) สะท้อนความสามารถในการให้เหตุผลเชิงความหมายในกรณีเคสซับซ้อนหลายมิติ
2. **ความคุ้มค่าด้านเวลาและทรัพยากร (Latency & Resource Efficiency):** Typhoon-Gemma 3 4B ใช้เวลาประมวลผลเฉลี่ยเพียง 15.8 วินาทีต่อเคส (เร็วกว่า Typhoon 2 8B ถึง 40%) และใช้หน่วยความจำ VRAM เพียง 2.44 GB ทำให้เหมาะสมอย่างยิ่งสำหรับการติดตั้งใช้งานบนเครื่องคอมพิวเตอร์ระดับปฏิบัติการในสถานพยาบาลชุมชน
3. **บทสรุปเชิงสถาปัตยกรรม:** ทั้งสองโมเดลทำหน้าที่เป็น L2 Semantic Validator ในกรอบ Selective Triage โดยมี L1 Context-Gated Engine (1.9 ms) เป็นด่านคัดกรองปฐมภูมิ เพื่อให้ระบบตอบสนองได้แบบเรียลไทม์ควบคู่กับความแม่นยำสูงสูด

---

## 5.3 ข้อจำกัดของการวิจัย (Limitations)

1. **ขนาดของคลังเอกสารอ้างอิง (Corpus Size):** คลังเอกสารคู่มือปฏิบัติงานและกฎหมายในระบบทดสอบมีจำนวน 92 ฉบับ แม้จะครอบคลุมระเบียบหลักของงานสังคมสงเคราะห์ แต่การขยายไปยังคลังเอกสารระดับสิบพันฉบับยังต้องทำการประเมินเพิ่มเติม
2. **ความซับซ้อนของภาษาถิ่นและคำสแลง:** ระบบยังพึ่งพาการตรวจจับคีย์เวิร์ดและบริบทมาตรฐาน การรับมือกับภาษาพูดที่ไม่เป็นทางการ ภาษาถิ่น หรือคำสแลงในโซเชียลมีเดียยังต้องการการขยายพจนานุกรมบริบทเพิ่มเติม
3. **ข้อจำกัดด้านเวลาประมวลผล (Latency):** สถาปัตยกรรม H2L-Hybrid ที่ใช้ Cross-Encoder Reranking มีเวลาประมวลผลเฉลี่ย ~1.04 วินาทีต่อเคส ซึ่งหากนำไปใช้ในบริการที่มีปริมาณผู้รับบริการพร้อมกันจำนวนมาก (High-Throughput Concurrent Users) อาจต้องมีการปรับแต่งระบบ Caching เพิ่มเติม
4. **ความเป็นปัจจุบันของหลักฐาน Retrieval:** frozen matrix ใช้ taxonomy คนละ hash กับ runtime ปัจจุบัน จึงต้องรัน matrix และสถิติใหม่ก่อนอ้างผลกับระบบรุ่นปัจจุบัน

---

## 5.4 ภัยคุกคามต่อความเที่ยงตรงของงานวิจัย (Threats to Validity)

### 5.4.1 Internal Validity
ความเที่ยงตรงภายในอาจได้รับผลกระทบจากความผิดพลาดของ Detector (Detector Error Propagation) โดยหาก L1/L2 Detector สกัดรหัสปัญหาผิดพลาด อาจส่งผลกระทบต่อขั้นตอน Pre-filtering ของ Retrieval เพื่อลดผลกระทบนี้ งานวิจัยได้ออกแบบให้ `H2L-Hybrid` ใช้ Soft Multi-vector Score Fusion และ Rerank ซึ่งช่วยบรรเทาความผิดพลาดในชั้น Detector ได้อย่างมีประสิทธิภาพ

### 5.4.2 Construct Validity
ความเที่ยงตรงเชิงโครงสร้างได้รับการคุ้มครองโดยการแยกแปรผลระหว่าง **Retrieval Metrics (MAP, MRR, nDCG)** และ **Safety Metrics (Polarity Accuracy, NDR, FPR)** ออกจากกันอย่างชัดเจน เพื่อป้องกันอคติจากการนำตัวเลขวัดการจัดอันดับเพียงอย่างเดียวมาเป็นตัวแทนความปลอดภัยของระบบ AI

### 5.4.3 External Validity
ความเที่ยงตรงภายนอกได้รับการประเมินเบื้องต้นด้วยชุดทดสอบ 100 กรณีที่ครอบคลุมเคสทั่วไป เคสยาก เคสปฏิเสธ และเคสท้าทาย แต่ยังไม่สามารถรับประกันการถ่ายโอนไปยังองค์กรหรือข้อมูลภาคสนามอื่น การใช้งานจริงต้องประเมินซ้ำกับข้อมูลเฉพาะหน่วยงานและกำหนดกระบวนการ human review

---

## 5.5 ข้อเสนอแนะสำหรับการวิจัยในอนาคต (Future Work)

1. **การวิเคราะห์โครงสร้างต้นไม้วากยสัมพันธ์และการเชื่อมโยงสัมพันธสาร (Syntactic Dependency Parsing & Discourse Analysis):** ขยายขีดความสามารถของ Polarity Gate สู่ระดับโครงสร้างประโยคเชิงลึก (Syntactic Trees) และการเชื่อมโยงความสัมพันธ์ระดับข้อความ (Discourse Parsing) เพื่อแก้ปัญหาประโยคปฏิเสธซ้อน (Double Negation) และปัญหาคำปฏิเสธที่อยู่ห่างจากคำนามหลักในระยะทางไกลข้ามประโยค
2. **การขยายสถาปัตยกรรมสู่ Multi-lingual Social Work Tasks:** พัฒนาและทดสอบ H2L กับข้อความภาษาต่างประเทศหรือภาษาเพื่อนบ้านในกลุ่มอาเซียนเพื่อรองรับแรงงานข้ามชาติ
3. **การบูรณาการกับระบบสแกนเอกสารอัตโนมัติ (OCR to H2L Pipeline):** เชื่อมต่อ H2L เข้ากับระบบอ่านเอกสารประวัติผู้ป่วย/ผู้รับบริการในรูปแบบกระดาษ (Physical Case Files OCR) เพื่อแปลงข้อมูลเป็นรหัสปัญหาและแนะนำสิทธิโดยอัตโนมัติ
4. **การพัฒนาโมเดลสกัดบริบทภาษาไทยเฉพาะทาง (Fine-tuned Thai Social Work LLM):** ทำการ Fine-tune โมเดลภาษาขนาดเล็ก (เช่น Gemma 3 4B หรือ Typhoon 8B) ด้วยคลังข้อมูลสังคมสงเคราะห์ภาษาไทยโดยตรง เพื่อลดเวลาประมวลผล L2 Detection ให้ต่ำกว่า 1 วินาที

---

## 5.6 บทสรุปสุดท้าย (Final Concluding Remarks)

ผลการศึกษาสนับสนุนแนวคิดว่า **การพัฒนาระบบปัญญาประดิษฐ์เพื่อช่วยคัดกรองปัญหาสังคมและแนะนำสิทธิประโยชน์ในงานสังคมสงเคราะห์ ต้องพิจารณาร่วมกันทั้งการตรวจจับปัญหาตามหมวดหมู่มาตรฐาน (Taxonomy Detection), การควบคุมบริบทประโยคปฏิเสธ (Sentence Polarity Control), การค้นคืนข้อมูลเชิงความหมายแบบผสมผสาน (Hybrid Retrieval & Reranking) และการเปิดเผยเส้นทางการตัดสินใจที่ตรวจสอบย้อนกลับได้ (Explainability)**

บน frozen matrix 100 กรณี H2L-Hybrid ให้ค่าเฉลี่ย MAP = 0.2472, MRR = 0.2781 และ nDCG@10 = 0.2763 โดยมีนัยสำคัญเหนือ Naive RAG ที่ nDCG@10 และเหนือ HyDE ที่ nDCG@5 และ nDCG@10 แต่ยังไม่แตกต่างอย่างมีนัยสำคัญจาก Basic hybrid ผล polarity ปัจจุบันมี Accuracy = 89.00%, Precision = 73.33%, F1 = 0.6667 และ FPR = 4.88% หลักฐานนี้สนับสนุนการพัฒนาต่อในฐานะระบบช่วยตัดสินใจที่มีมนุษย์กำกับ แต่ยังต้องรัน retrieval benchmark ใหม่บน taxonomy ปัจจุบันและประเมินภาคสนามก่อนอ้างความพร้อมใช้งานจริง

---

## 5.7 เอกสารอ้างอิงประจำบทที่ 5 (References - APA 7th Edition)

กระทรวงการพัฒนาสังคมและความมั่นคงของมนุษย์. (2560). *ระเบียบกระทรวงการพัฒนาสังคมและความมั่นคงของมนุษย์ ว่าด้วยการสงเคราะห์ครอบครัวผู้มีรายได้น้อยและผู้ไร้ที่พึ่ง พ.ศ. 2560*. ราชกิจจานุเบกษา เล่ม 134 ตอนพิเศษ 171 ง. หน้า 10–13.

กระทรวงสาธารณสุข. (2563). *คู่มือมาตรฐานการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์ (Medical Social Work Practice Standards)*. กรมการแพทย์ กระทรวงสาธารณสุข.

Chapman, W. W., Bridewell, W., Hanbury, P., Cooper, G. F., & Buchanan, B. G. (2001). A simple algorithm for identifying negated findings and diseases in discharge summaries. *Journal of Biomedical Informatics*, 34(5), 301–310. https://doi.org/10.1006/jbin.2001.1029

Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. In *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 758–759). https://doi.org/10.1145/1571941.1572114

Harkema, H., Dowling, J. N., Thornblade, T., & Chapman, W. W. (2009). ConText: An algorithm for determining negation, experiencer, and temporality in clinical notes. *Journal of Biomedical Informatics*, 42(5), 839–851. https://doi.org/10.1016/j.jbi.2009.05.002

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems*, 33, 9459–9474.

Liu, P., Gu, J., Wu, X., & You, C. (2021). EffectiveCAN: Efficient convolutional attention network for automated ICD coding from clinical text. *IEEE Journal of Biomedical and Health Informatics*, 25(9), 3624–3634. https://doi.org/10.1109/JBHI.2021.3069176

Mullenbach, J., Wiegreffe, S., Duke, J., Sun, J., & Eisenstein, J. (2018). Explainable prediction of medical codes from clinical text. In *Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long Papers)* (pp. 1101–1111). https://doi.org/10.18653/v1/N18-1100

Pipatanakul, K., Pora, P., Siripornpibul, P., Suwannagate, S., & Chuangsuwanich, E. (2024). Typhoon: Thai large language models. *arXiv preprint arXiv:2412.13702*.

World Health Organization. (2019). *International statistical classification of diseases and related health problems (11th ed.)*. World Health Organization. https://icd.who.int/
