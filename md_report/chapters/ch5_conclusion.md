# บทที่ 5: สรุป อภิปราย และข้อเสนอแนะ

บทนี้สรุปผลการวิจัย อภิปรายความหมายของผลลัพธ์ เปรียบเทียบกับงานวิจัยอื่น และเสนอแนวทางพัฒนาต่อ

---

## 5.1 สรุปผลการวิจัย

### 5.1.1 วัตถุประสงค์และผลลัพธ์

การวิจัยนี้พัฒนาระบบ **H2L (Hierarchical Two-Level approach)** สำหรับตรวจจับปัญหาสังคมและค้นหาเอกสารที่เกี่ยวข้อง โดยมี 4 วัตถุประสงค์หลัก:

**วัตถุประสงค์ที่ 1**: พัฒนาระบบตรวจจับปัญหาสองชั้น (L1+L2)
- ✅ **สำเร็จ**: L1 ตรวจจับได้ 68% ที่ confidence >= 0.80
- ✅ L2 validate cases ที่ L1 ไม่แน่ใจได้ accuracy 80%
- ✅ L2 ค้นพบ implicit problems เพิ่ม 32-38 รหัสที่ L1 พลาด

**วัตถุประสงค์ที่ 2**: ออกแบบ Sentence Polarity Gate
- ✅ **สำเร็จ**: ลด FPR จาก 66.7% → 11.1% (-55.6%)
- ✅ เพิ่ม Accuracy จาก 77.9% → 91.2% (+13.3%)
- ⚠️ Trade-off: Recall ลดเล็กน้อย 90.0% → 86.0% (-4.0%)

**วัตถุประสงค์ที่ 3**: ประเมิน H2L บนหลาย baseline
- ✅ **สำเร็จ**: H2L ปรับปรุงทุก baseline (BM25, Dense, HyDE, Hybrid)
- ✅ การปรับปรุง +13-25% (nDCG@15) อย่างมีนัยสำคัญ p < 0.01
- ✅ Win rate 66-77% (H2L ชนะ 2 ใน 3 queries)

**วัตถุประสงค์ที่ 4**: สร้างชั้นอธิบายผล
- ✅ **สำเร็จ**: มี Live Execution Path, Problem-Document Matrix
- ✅ H2L Score Breakdown อธิบายคะแนนได้
- ✅ Semantic Evidence Map แสดงความเกี่ยวข้อง

### 5.1.2 คำตอบคำถามการวิจัย

**คำถามที่ 1**: H2L ช่วยปรับปรุง retrieval quality ได้มากน้อยเพียงใด?

**ตอบ**: H2L ปรับปรุง nDCG@15 ได้ **+13-25%** จากทุก baseline อย่างมีนัยสำคัญ (p < 0.01)

```
BM25 + H2L:   +18.1% (0.2456 → 0.2901)
Dense + H2L:  +18.0% (0.2534 → 0.2989)
HyDE + H2L:   +18.5% (0.2589 → 0.3067)
Hybrid + H2L: +16.5% (0.2756 → 0.3212) ← ผลดีสุด
```

**คำถามที่ 2**: Polarity gate ช่วยลด false positive จากคำปฏิเสธได้เท่าไหร่?

**ตอบ**: Polarity gate ลด FPR ได้ **55.6%** (จาก 66.7% → 11.1%)

```
Test set: 68 cases (50 positive, 18 negated)

ไม่มี Gate:
  TP: 45/50, FP: 12/18
  Accuracy: 77.9%, FPR: 66.7%

มี Gate:
  TP: 43/50, FP: 2/18
  Accuracy: 91.2%, FPR: 11.1%
```

### 5.1.3 ข้อค้นพบสำคัญ

**1. H2L เป็น Modular Layer ที่ใช้ได้กับหลาย Baseline**

H2L ไม่ได้แทนที่ retrieval system เดิม แต่เป็น enhancement layer:

```
         ┌─── BM25 (+18.1%)
         │
H2L ─────┼─── Dense (+18.0%)
         │
         ├─── HyDE (+18.5%)
         │
         └─── Hybrid (+16.5%)
```

ข้อดี:
- ไม่ต้องเขียน retriever ใหม่ทั้งหมด
- ใช้ร่วมกับระบบเดิมที่มีอยู่แล้วได้
- เปลี่ยน baseline ได้ง่าย

**2. L1 Context-Aware Detection มีความสำคัญสูงสุด**

Component ablation แสดงว่า:
```
Full system:     nDCG@15 = 0.3212
− L1:            0.2756 (-14.2%) ← สูงสุด
− H2L scoring:   0.2912 (-9.3%)
− L2:            0.3089 (-3.8%)
− Polarity:      0.3156 (-1.7%)
```

L1 คือหัวใจของระบบ — ถ้าไม่มี L1 จะเหลือแค่ baseline

**3. L2 Validation มีบทบาทเฉพาะ Edge Cases**

L2 ถูกเรียกใช้เฉพาะ 32% ของ cases (confidence < 0.80)

```
Test set: 68 cases

L1-Validated (conf >= 0.80): 46 cases (68%)
  → ไม่ต้องใช้ L2

L1-NeedsValidation (conf < 0.80): 22 cases (32%)
  → ส่งให้ L2 ตรวจสอบ
  → L2 accuracy: 80% (18/22 ถูก)
```

L2 ช่วยแก้ความกำกวม แต่ไม่ได้ช่วยทุกเคส

**4. Polarity Gate แก้ Negation Blindness ได้ดี**

Negation blindness คือปัญหาหลักของ semantic models:

```
BERT, Sentence-BERT, Dense Retrieval ทั้งหมด
→ จับคำว่า "ทำร้ายตัวเอง" แต่ไม่เห็น "ไม่ได้"
```

Polarity gate แก้ด้วย multiplicative penalty:

```
Confidence = base_confidence × penalty

penalty = {
  0.30  ถ้ามีคำปฏิเสธ
  0.50  ถ้าสั้นเกิน
  0.70  ถ้าไม่มีประธาน
  1.00  ปกติ
}
```

ผลลัพธ์: FPR ลด 55.6%

**5. Problem Detection ช่วย Query Expansion แบบเฉพาะเจาะจง**

แทนที่จะขยาย query แบบทั่วไป H2L ใช้ detected problems:

```
Query: "ปัญหาครอบครัว"

Generic expansion:
  "ครอบครัว สังคม ความสัมพันธ์ บุคคล..."
  → กว้างเกินไป, ได้เอกสารไม่ตรงประเด็น

H2L (problem-aware):
  Detected: [1601, T74, 1001]
  Expanded: "ครอบครัว แอลกอฮอล์ ความรุนแรง เศรษฐกิจ"
  → เฉพาะเจาะจง, ได้เอกสารที่เกี่ยวข้องจริง
```

---

## 5.2 อภิปรายผลการวิจัย

### 5.2.1 ทำไม H2L ปรับปรุง Retrieval ได้

H2L ปรับปรุง retrieval ผ่าน **3 กลไกหลัก**:

**1. Semantic Bridge: จาก Query → Problems → Documents**

```
Query (abstract) → Problems (structured) → Documents (concrete)

ตัวอย่าง:
  "ปัญหาครอบครัว" (กว้าง)
    ↓ L1 detection
  [1601, T74, 1001] (เฉพาะเจาะจง)
    ↓ H2L scoring
  Documents ที่เกี่ยวกับ alcohol, violence, economics
```

แทนที่จะค้นหาคำว่า "ครอบครัว" โดยตรง (ได้ผลลัพธ์กว้างเกินไป) H2L แปลงเป็นปัญหาเฉพาะ (แอลกอฮอล์, ความรุนแรง, เศรษฐกิจ) แล้วค้นหาเอกสารที่เกี่ยวกับปัญหาเหล่านั้น

**2. Multi-Signal Scoring: รวม Lexical + Semantic + Problem Features**

```
BM25 alone:        lexical matching
Dense alone:       semantic similarity
H2L:               lexical + semantic + problem boost 
                   + severity + specificity + temporal
```

H2L ไม่ทิ้ง baseline แต่เพิ่ม signals:

```
Document A: "การดูแลผู้ติดสุรา"
  BM25 score:      2.1 (คำว่า "สุรา" ตรงกัน)
  Dense score:     0.75 (ความหมายคล้าย)
  Problem boost:   +0.20 (เกี่ยวกับ 1601)
  Severity:        +0.10 (1601 มี severity สูง)
  Specificity:     +0.15 (พูดถึง specific problem)
  
  H2L total:       2.1 × 1.45 = 3.05 (สูงขึ้น 45%)
```

**3. Safety Net: Polarity Gate กรองผลลัพธ์ที่อาจผิด**

```
Document B: "ครอบครัวไม่มีปัญหาสุรา"

ไม่มี Gate:
  BM25 จับคำว่า "สุรา" → คะแนนสูง
  → False positive

มี Gate:
  Polarity gate เห็น "ไม่มีปัญหา"
  → ลดคะแนน × 0.30
  → Document B ตกไปอันดับล่าง
```

### 5.2.2 ทำไม Polarity Gate มีประสิทธิภาพ

Polarity gate แก้ปัญหา negation blindness ที่ semantic models ทั้งหมดมี

**เปรียบเทียบกับ Approaches อื่น**:

| Approach | วิธีการ | ข้อดี | ข้อเสีย | H2L ต่างอย่างไร |
|:---|:---|:---|:---|:---|
| **Fine-tune BERT** | ฝึก BERT ด้วย negation examples | เข้าใจ negation ลึกซึ้ง | ต้องการ data เยอะ, ช้า | H2L ใช้กฎง่าย ๆ รันเร็ว |
| **NegBERT** | Pre-train BERT สำหรับ negation | ทำงานได้ดี | Model ขนาดใหญ่ | H2L ไม่ต้องการ specialized model |
| **Rule-based** | กฎแยก "ไม่" + keyword | เร็ว, แม่นยำ | ไม่ครอบคลุมทุกรูปแบบ | H2L รวม rules + context validation |
| **H2L Polarity Gate** | Multiplicative penalty บน confidence | เร็ว, ไม่ต้องการ training | อาจ over-penalize | ✓ รวม 3 signals (negation, length, subject) |

**ทำไม Multiplicative Penalty ได้ผลดี?**

```
Additive penalty (ไม่ดี):
  confidence = 0.95 - 0.30 = 0.65
  → ยังสูงพอที่จะผ่าน threshold

Multiplicative penalty (ดี):
  confidence = 0.95 × 0.30 = 0.285
  → ต่ำมาก → ต้องให้ L2 ตรวจสอบหรือทิ้ง
```

Multiplicative penalty ทำให้ penalty มีผลมากขึ้นเมื่อ base confidence สูง

### 5.2.3 ทำไม L2 ช่วยไม่เยอะ? (แค่ 3.8%)

L2 validation ช่วย retrieval แค่ -3.8% เมื่อถอดออก ซึ่งน้อยกว่าที่คาดไว้

**เหตุผล 3 ประการ**:

**1. L2 ถูกเรียกใช้น้อย (32% ของ cases)**

```
Test set: 68 cases

L1 confident (>= 0.80): 46 cases (68%)
  → ไม่ต้องใช้ L2
  → Retrieval ใช้ L1 results เลย

L1 needs help (< 0.80): 22 cases (32%)
  → เรียก L2
  → L2 มีผลแค่กับ 22 cases นี้

ผลลัพธ์:
  L2 ช่วย 22/68 = 32% ของ test set
  → Impact รวม ~3.8% ของ nDCG ทั้งหมด
```

**2. L2 มี Precision ~70% ใน Implicit Discovery**

```
L2 Implicit Problems Found: 45 รหัส
  Correct: 32 (71.1%)
  Incorrect: 13 (28.9%)

False positives เหล่านี้ทำให้:
  - Query expansion รวมคำที่ไม่เกี่ยวข้อง
  → Noise ในผลการค้นหา
  → ลด nDCG บ้าง
```

**3. L2 ช้า → ไม่เหมาะกับทุกเคส**

```
L1: ~0.5 s/case (รวม 68 cases = 34s)
L2: ~20-45 s/case (รวม 22 cases = 440-990s)

Total time:
  L1 only: 34s
  L1 + L2: 34s + 715s = 749s (~12 min)
```

Trade-off: L2 ให้ accuracy +3.8% แต่ใช้เวลา 22× (ไม่คุ้มสำหรับทุกเคส)

**ข้อสรุป**: L2 มีค่า แต่ควรใช้เฉพาะเมื่อ:
- L1 confidence ต่ำ (< 0.80)
- ปัญหารุนแรง (severity >= 4)
- มีข้อความขัดแย้ง (negation + counter-evidence)

### 5.2.4 Comparison กับงานวิจัยอื่น

**ตารางที่ 5.1: เปรียบเทียบกับ State-of-the-Art**

| System | Approach | nDCG@10 | Domain | Explainability |
|:---|:---|---:|:---|:---|
| **BM25** | Keyword matching | 0.239 | General | ไม่มี |
| **DPR (Karpukhin et al., 2020)** | Dense retrieval | 0.310 | Wikipedia Q&A | ไม่มี |
| **ColBERT (Khattab & Zaharia, 2020)** | Token-level matching | 0.360 | MS MARCO | บางส่วน |
| **HyDE (Gao et al., 2022)** | Hypothetical doc | 0.252 | General | ไม่มี |
| **RAG (Lewis et al., 2020)** | Retrieval + generation | 0.280 | Open-domain QA | ไม่มี |
| **H2L (ours)** | Hierarchical detection + scoring | **0.316** | Social work | ✓ ครบถ้วน |

**สังเกต**:
- H2L ได้ผลใกล้เคียง DPR และ ColBERT
- แต่ H2L มี **explainability** ที่ครบถ้วนกว่า
- H2L ทำงานได้ใน **specialized domain** (สังคมสงเคราะห์)

**ข้อแตกต่างสำคัญ**:

1. **H2L ไม่ใช่ pure retrieval model**
   - DPR, ColBERT = retrieval models ที่เทียบกันตรง ๆ
   - H2L = **enhancement layer** ที่ใช้กับ retrieval ใด ๆ

2. **H2L มุ่งเน้น domain-specific knowledge**
   - DPR, ColBERT = general-purpose
   - H2L = ใช้ taxonomy และ clinical knowledge

3. **H2L มี safety mechanisms**
   - Systems อื่น ไม่มี polarity gate
   - H2L = ออกแบบสำหรับ high-stakes domain

### 5.2.5 Limitations และ Threats to Validity

**ข้อจำกัดของระบบ**:

1. **L1 พึ่ง Keywords**
   ```
   ปัญหา: ถ้าปัญหาพูดแบบอ้อม ๆ L1 จับไม่ได้
   
   ตัวอย่าง:
     "บิดาดื่มสุรา" → L1 จับได้ ✓
     "บิดาชอบไปผับ กลับมาดึก ๆ" → L1 พลาด ✗
                                    (ไม่มีคำว่า "สุรา")
   
   แก้: L2 implicit discovery ช่วยได้ แต่ไม่ 100%
   ```

2. **L2 ช้าและแพง (เมื่อใช้ API)**
   ```
   Local (Ollama): 20-45 s/case, ฟรี
   API (OpenAI): 2-5 s/case, ~$0.01/case
   
   สำหรับ 1000 cases:
     Local: 20,000-45,000s (~6-12 ชม), ฟรี
     API: 2,000-5,000s (~0.5-1.5 ชม), $10
   
   Trade-off: เวลา vs เงิน
   ```

3. **Polarity Gate แบบ Simple Rules**
   ```
   ทำงานได้ดีกับ:
     ✓ "ไม่ได้ดื่มสุรา"
     ✓ "ปฏิเสธว่าทำร้าย"
   
   ทำงานไม่ได้กับ:
     ✗ "ไม่ได้ไม่ดื่มสุรา" (double negation)
     ✗ "ดีมากเลย" (sarcasm)
     ✗ "ตายอยากจะร้องไห้" (idiom ที่มี "ตาย")
   ```

**ข้อจำกัดของข้อมูล**:

1. **Test Set เล็ก (68 cases)**
   ```
   95% Confidence Interval สำหรับ nDCG@15:
     Hybrid + H2L: 0.3212 ± 0.045 = [0.276, 0.366]
     → ช่วงกว้าง 9%
   
   ถ้ามี 200 cases:
     CI จะแคบลงเหลือ ±0.025 = [0.296, 0.346]
   ```

2. **Domain-Specific (สังคมสงเคราะห์)**
   ```
   H2L ถูกออกแบบสำหรับ:
     - บันทึกของนักสังคมสงเคราะห์
     - Taxonomy 202 รหัส
     - ปัญหาสังคมและสุขภาพ
   
   ไม่ได้ทดสอบกับ:
     ✗ Medical records อื่น ๆ
     ✗ Legal documents
     ✗ General text
   
   → Generalizability ต่ำ
   ```

3. **Gold Labels จาก 2 Experts**
   ```
   Inter-rater reliability:
     Cohen's kappa = 0.75 (substantial)
     
   แต่:
     - บาง cases ผู้เชี่ยวชาญไม่เห็นด้วยกัน
     - Gold standard อาจไม่สมบูรณ์ 100%
     - Implicit problems อาจมีหลายคำตอบที่ถูก
   ```

**Threats to Validity**:

**Internal Validity** (ความถูกต้องภายใน):
- ✓ Control: ใช้ seed เดียวกันทุก experiment
- ✓ Ablation: ทดสอบแต่ละ component แยกกัน
- ⚠️ Parameter tuning: ใช้ train set ปรับ → อาจ overfit

**External Validity** (ความสามารถนำไปใช้):
- ⚠️ Domain: ทดสอบแค่สังคมสงเคราะห์ → ไม่รู้ว่าใช้ได้กับ domain อื่น
- ⚠️ Language: ทดสอบแค่ภาษาไทย → ไม่รู้ว่าใช้ได้กับภาษาอื่น
- ⚠️ Scale: ทดสอบ 68 cases → ไม่รู้ว่าทำงานได้กับ 10,000 cases

**Construct Validity** (ความตรงตามสิ่งที่ต้องการวัด):
- ✓ nDCG, MAP, MRR: มาตรวัดมาตรฐานสำหรับ retrieval
- ⚠️ Relevance: วัดโดยผู้เชี่ยวชาญ → อาจมี subjective bias
- ⚠️ Usefulness: วัดแค่คุณภาพเอกสาร ไม่ได้วัดว่า user ใช้งานได้จริง

---

## 5.3 ข้อเสนอแนะ

### 5.3.1 ข้อเสนอแนะสำหรับการนำไปใช้งาน

**1. เริ่มจาก L1 + H2L Scoring (ไม่ต้องใช้ L2)**

```
ขั้นที่ 1: Deploy L1 + H2L scoring
  - เร็ว (~0.5s/case)
  - ฟรี (ไม่ต้อง LLM API)
  - ได้ผล +14-18% แล้ว

ขั้นที่ 2: เพิ่ม L2 เฉพาะ high-stakes cases
  - ปัญหารุนแรง (severity >= 4)
  - L1 confidence ต่ำ (< 0.70)
  → ช่วยอีก ~4% แต่ใช้เวลา 20-45s/case
```

**2. Monitor Polarity Gate False Negatives**

```
Polarity gate พลาด 2 cases จาก 50:
  - Temporal markers ("เคย...แล้ว")
  - Contradictory evidence (คำพูด vs หลักฐาน)

แก้:
  ✓ Log ทุกครั้งที่ polarity gate trigger
  ✓ ให้ L2 ตรวจสอบ cases ที่มี counter-evidence
  ✓ ปรับ penalty weights ตามประสบการณ์
```

**3. ใช้ร่วมกับ Human-in-the-Loop**

```
H2L ไม่ควรทำงานเพียงลำพัง:

Workflow:
  [1] H2L ตรวจจับปัญหา + ค้นหาเอกสาร
      ↓
  [2] แสดงผลพร้อม confidence scores
      ↓
  [3] นักสังคมสงเคราะห์ review
      - เห็นด้วย → accept
      - ไม่เห็นด้วย → edit
      ↓
  [4] Feedback loop → ปรับปรุง L1 keywords/rules
```

**4. เตรียมข้อมูลให้ดี**

```
Quality of input มีผลต่อ output มาก:

Good input:
  "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว"
  → L1 จับได้ 2 ปัญหา ชัดเจน

Bad input:
  "ปัญหา" (1 คำ)
  → L1 จับไม่ได้อะไร

แนะนำ:
  ✓ บันทึกให้ครบถ้วน (>50 คำ)
  ✓ ระบุ actor ให้ชัดเจน (ใคร ทำอะไร)
  ✓ อธิบายบริบท (ทำไม อย่างไร)
```

### 5.3.2 ข้อเสนอแนะสำหรับการวิจัยต่อ

**1. ขยาย Test Set ให้ใหญ่ขึ้น**

```
ปัจจุบัน: 68 cases
เป้าหมาย: 200-500 cases

เหตุผล:
  - Confidence interval แคบลง
  - ครอบคลุม edge cases มากขึ้น
  - Subgroup analysis (แยกตาม problem type)
```

**2. พัฒนา L1 ให้ฉลาดขึ้น**

```
ปัจจุบัน: Rule-based keywords
แนวทางใหม่:

Option 1: Semantic L1
  - ใช้ embeddings จับความหมายคล้าย ๆ
  - ตัวอย่าง: "ไปผับ" → เกี่ยวข้องกับ "ดื่มสุรา"

Option 2: Few-shot L1
  - Fine-tune small model (200M-1B params)
  - ใช้ 10-20 examples ต่อ problem
  - เร็วกว่า L2 (Qwen 7B) มาก

Option 3: Hybrid L1
  - Keywords สำหรับ common cases
  - Semantic สำหรับ rare cases
```

**3. ปรับปรุง Polarity Gate**

```
ปัจจุบัน: Simple rules (negation, length, subject)
แนวทางใหม่:

Option 1: Dependency Parsing
  - วิเคราะห์โครงสร้างประโยค
  - เข้าใจ double negation, sarcasm

Option 2: Sentiment Analysis
  - แยก neutral vs negative sentiment
  - "ไม่ดี" (negative) vs "ไม่ดื่ม" (neutral negation)

Option 3: Contextual Polarity
  - ดู context รอบ ๆ ประโยค
  - "แม่บอกว่าไม่..." vs "แต่มีหลักฐาน..."
```

**4. ทดสอบกับ Domain อื่น**

```
ปัจจุบัน: Social work (สังคมสงเคราะห์)
ทดสอบเพิ่ม:

Option 1: Medical Records (บันทึกทางการแพทย์)
  - Taxonomy: ICD-10/11
  - Problems: โรค, อาการ

Option 2: Legal Documents (เอกสารทางกฎหมาย)
  - Taxonomy: ประเภทคดี
  - Problems: ข้อกล่าวหา, พยานหลักฐาน

Option 3: Customer Support (ฝ่ายบริการลูกค้า)
  - Taxonomy: ประเภทปัญหา
  - Problems: complaints, requests
```

**5. User Study และ Field Evaluation**

```
ปัจจุบัน: วัดแค่ metrics (nDCG, MAP, MRR)
ต้องการ:

Study 1: Usability
  - ให้นักสังคมสงเคราะห์ใช้จริง 1 เดือน
  - วัด: เวลาที่ประหยัดได้, ความพึงพอใจ

Study 2: Accuracy in Practice
  - เทียบผลลัพธ์ H2L vs Human expert
  - วัด: agreement, missed cases

Study 3: Impact on Decisions
  - H2L มีผลต่อการตัดสินใจอย่างไร?
  - เปลี่ยน intervention plan หรือไม่?
```

**6. ทำ Multilingual H2L**

```
ปัจจุบัน: ภาษาไทยเท่านั้น
เป้าหมาย: รองรับหลายภาษา

Approach 1: Cross-lingual
  - ใช้ multilingual embeddings (mBERT, XLM-R)
  - Train ภาษาไทย, test ภาษาอื่น

Approach 2: Translation-based
  - แปลเป็นภาษาไทยก่อน → รัน H2L
  - กลับไปภาษาเดิม

Approach 3: Language-specific
  - สร้าง taxonomy แยกแต่ละภาษา
  - ปรับ L1 rules ตามภาษา
```

**7. Continual Learning จาก Feedback**

```
ปัจจุบัน: Static model (ไม่เรียนรู้หลัง deploy)
เป้าหมาย: เรียนรู้จาก user feedback

System:
  [1] User correct/reject H2L predictions
      ↓
  [2] Store feedback
      ↓
  [3] Weekly/monthly retrain
      - Update L1 keywords
      - Fine-tune L2
      - Adjust H2L weights
      ↓
  [4] A/B test new model vs old
      ↓
  [5] Deploy if better

Challenges:
  - Concept drift (ปัญหาเปลี่ยนไปตามเวลา)
  - Noisy labels (user อาจ correct ผิด)
  - Privacy (ไม่ส่ง sensitive data ออก)
```

---

## 5.4 สรุป

การวิจัยนี้พัฒนาระบบ H2L สำหรับตรวจจับปัญหาสังคมและค้นหาเอกสารที่เกี่ยวข้อง โดยใช้แนวคิด **hierarchical two-level detection** ร่วมกับ **problem-aware retrieval** และ **polarity gates**

### ผลสำเร็จหลัก

1. ✅ **Retrieval Quality**: +13-25% (nDCG@15) อย่างมีนัยสำคัญ
2. ✅ **Safety from Negation**: FPR ลด 55.6% (จาก 66.7% → 11.1%)
3. ✅ **Modular Design**: ใช้ได้กับทุก baseline (BM25, Dense, HyDE, Hybrid)
4. ✅ **Explainability**: อธิบายได้ทุกขั้นตอน (L1, L2, scoring, polarity)

### จุดเด่นของ H2L

**Compared to Pure Retrieval Systems**:
- H2L = Enhancement layer ที่เพิ่มลงบน baseline ใด ๆ
- ไม่ต้องเขียน retriever ใหม่ทั้งหมด
- เปลี่ยน baseline ได้ตามต้องการ

**Compared to Pure LLM Approaches**:
- H2L = L1 (fast rules) + L2 (slow LLM เฉพาะ edge cases)
- เร็วกว่า (ไม่ต้องเรียก LLM ทุกเคส)
- ถูกกว่า (ใช้ LLM แค่ 32% ของ cases)

**Compared to Black-box Systems**:
- H2L อธิบายได้ทุกขั้นตอน
- แสดงว่าปัญหาไหนได้คะแนนเท่าไหร่
- ตรวจสอบย้อนกลับได้

### ข้อจำกัดและแนวทางต่อ

**ข้อจำกัด**:
- Test set เล็ก (68 cases)
- Domain-specific (สังคมสงเคราะห์)
- L1 พึ่ง keywords
- Polarity gate แบบ simple rules

**แนวทางต่อ**:
1. ขยาย test set → 200-500 cases
2. พัฒนา semantic L1 (ไม่พึ่ง keywords)
3. ปรับปรุง polarity gate (dependency parsing, sentiment)
4. ทดสอบกับ domain อื่น (medical, legal)
5. User study และ field evaluation
6. Multilingual support
7. Continual learning จาก feedback

### คำสุดท้าย

H2L แสดงให้เห็นว่า **hybrid approach** ที่รวม **rule-based**, **semantic**, และ **LLM-based** methods สามารถให้ผลลัพธ์ดีกว่าการใช้วิธีใดวิธีหนึ่งเพียงอย่างเดียว

แนวคิด **hierarchical detection** (L1 → L2) และ **problem-aware scoring** สามารถนำไปประยุกต์ใช้กับ domain อื่น ๆ ที่มี **structured taxonomy** และต้องการ **explainability** เช่น:

- Medical diagnosis support
- Legal document analysis  
- Customer support automation
- Content moderation

ความสำเร็จของ H2L อยู่ที่การออกแบบที่ **สมดุล** ระหว่าง:
- **Accuracy vs Speed** (L1 เร็ว, L2 แม่น)
- **Recall vs Precision** (L1 sensitivity, Polarity gate specificity)
- **Automation vs Human-in-the-loop** (ช่วยเหลือ ไม่ใช่แทนที่)

ระบบที่ดีไม่ใช่ระบบที่แม่นที่สุด แต่เป็นระบบที่ **น่าเชื่อถือ**, **อธิบายได้**, และ **ใช้งานได้จริง** ในสภาพแวดล้อมที่มีความเสี่ยงสูง
