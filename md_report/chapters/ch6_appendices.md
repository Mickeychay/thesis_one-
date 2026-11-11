# บทที่ 6: ภาคผนวก (Appendices)

---

## โครงสร้างภาคผนวก

ภาคผนวกนี้รวบรวมข้อมูลเสริมที่สนับสนุนเนื้อหาหลักในบทที่ 1-5 โดยจัดเรียงตามลำดับดังนี้:

- **ภาคผนวก ก**: แผนภาพและสูตรทางเทคนิค (Technical Diagrams and Formulas)
- **ภาคผนวก ข**: Taxonomy ฉบับสมบูรณ์ (Complete Problem Taxonomy)
- **ภาคผนวก ค**: ชุดข้อมูลและการประเมินผล (Dataset and Evaluation Details)
- **ภาคผนวก ง**: ผลการทดลองเพิ่มเติม (Supplementary Experimental Results)
- **ภาคผนวก จ**: การทำซ้ำผลการวิจัย (Reproducibility Guide)
- **ภาคผนวก ฉ**: การประเมินโดยผู้เชี่ยวชาญ (Human Relevance Judgment)
- **ภาคผนวก ช**: รายการอักษรย่อและสัญลักษณ์ (Abbreviations and Symbols)

---

## ภาคผนวก ก: แผนภาพและสูตรทางเทคนิค

### ก.1 สถาปัตยกรรมระบบ H2L

**แผนภาพที่ ก.1: สถาปัตยกรรมระดับสูง (High-Level Architecture)**

```mermaid
flowchart TB
    subgraph Input["📥 Input Layer"]
        A[Case Text<br/>ข้อความกรณีศึกษา]
    end
    
    subgraph Detection["🔍 Problem Detection Layer"]
        B[L1: Context-Aware<br/>Keyword Detection]
        C{Context Valid<br/>& conf ≥ 0.80?}
        D[L2: Semantic<br/>Validation LLM]
    end
    
    subgraph Retrieval["📚 Retrieval Layer"]
        E[Query Expansion<br/>ขยายคำค้นด้วยรหัสปัญหา]
        F1[BM25<br/>Lexical]
        F2[Dense Vector<br/>Semantic]
        F3[HyDE<br/>Hypothetical]
        G[RRF Fusion<br/>รวมผล]
        H[Cross-Encoder<br/>Reranker]
    end
    
    subgraph Scoring["⚖️ H2L Scoring Layer"]
        I[Problem-Aware<br/>Feature Extraction]
        J[Polarity Gates<br/>G_neg × G_len × G_sub]
        K[Final Ranking<br/>S_final]
    end
    
    subgraph Output["📤 Output Layer"]
        L[Top-K Documents<br/>+ Explainability]
    end
    
    A --> B
    B --> C
    C -->|Yes| E
    C -->|No/Ambiguous| D
    D --> E
    E --> F1 & F2 & F3
    F1 & F2 & F3 --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
```

**องค์ประกอบหลัก**:
1. **Problem Detection Layer**: ตรวจจับปัญหาด้วย L1 (rule-based + context) และ L2 (LLM-based)
2. **Retrieval Layer**: ค้นหาเอกสารด้วย multi-path retrieval และ reranker
3. **H2L Scoring Layer**: ปรับคะแนนด้วย problem-aware features และ polarity gates
4. **Explainability**: ทุกขั้นตอนเก็บ trace และ breakdown เพื่อตรวจสอบย้อนกลับ

> **ที่มา**: [`md_report/diagrams/diagram_h2l_architecture.md`](../diagrams/diagram_h2l_architecture.md)

---

### ก.2 สูตร H2L Scoring

ระบบ H2L ปรับคะแนนเอกสารด้วย 5 features หลัก ตามสมการ:

$$
S_{final} = S_{rerank} + \alpha \cdot \left( \sum_{i=1}^{5} w_i \cdot \Phi_i \right) \cdot f_{count}(|P|) \cdot \text{prior}(q)
$$

โดย:
- $S_{rerank}$: คะแนนจาก cross-encoder reranker (baseline)
- $\alpha$: adaptive strength (ค่าเริ่มต้น 0.25, ปรับตาม $\bar{c}$)
- $w_i$: น้ำหนักของ feature ที่ $i$
- $\Phi_i$: feature value ที่ normalize แล้ว
- $f_{count}(|P|)$: ฟังก์ชันปรับตามจำนวนปัญหา
- $\text{prior}(q)$: relevance prior ของเคส

**5 Features และน้ำหนัก**:

| Feature | สัญลักษณ์ | น้ำหนัก $w_i$ | คำอธิบาย |
|:---|:---|:---:|:---|
| Detection Confidence | $\Phi_1$ | 0.35 | ค่าเฉลี่ยความเชื่อมั่นของรหัสที่ตรวจพบ |
| Document-Problem Match | $\Phi_2$ | 0.30 | ความตรงกันระหว่างรหัสกับเนื้อหาเอกสาร |
| Bayesian Prior | $\Phi_3$ | 0.15 | Prior probability จากความถี่รหัสในชุดข้อมูล |
| IDF Specificity | $\Phi_4$ | 0.10 | ความเฉพาะเจาะจงของรหัสในคลังเอกสาร |
| Polarity Gate | $\Phi_5$ | 0.10 | $G_{neg} \times G_{len} \times G_{sub}$ |

**Adaptive Strength**:
$$
\alpha = \alpha_{base} \cdot \left(1 + 0.5 \cdot \frac{\bar{c} - 0.5}{\max(0.5, 1 - 0.5)}\right)
$$

โดย $\bar{c}$ คือค่าเฉลี่ยความเชื่อมั่นของรหัสที่ตรวจพบ, $\alpha_{base} = 0.25$

**Count Adjustment**:
$$
f_{count}(|P|) = \begin{cases}
0.8 & \text{if } |P| = 0 \\
1.0 + 0.1 \cdot \log(1 + |P|) & \text{if } |P| \geq 1
\end{cases}
$$

โดย $|P|$ คือจำนวนรหัสที่ตรวจพบ

---

### ก.3 กลไก L1 Context-Aware Detection

**แผนภาพที่ ก.2: L1 Detection Flow**

```mermaid
flowchart TD
    A[Input Text] --> B[Keyword Matching<br/>ตรวจคำสำคัญตามขอบเขตคำ]
    B --> C{พบ keyword?}
    C -->|ไม่| Z[No Candidate]
    C -->|ใช่| D[Extract Evidence Spans<br/>สกัดตำแหน่งหลักฐาน]
    
    D --> E[Context Validation]
    E --> E1[Actor/Subject Check<br/>ตรวจประธาน]
    E --> E2[Negation Detection<br/>ตรวจปฏิเสธ]
    E --> E3[Temporal Context<br/>ตรวจกาลเวลา]
    E --> E4[Code-Specific Rules<br/>กฎเฉพาะรหัส]
    
    E1 & E2 & E3 & E4 --> F[Calculate Context Multiplier<br/>คำนวณตัวคูณบริบท]
    
    F --> G{multiplier ≥ 0.80<br/>& context_valid?}
    G -->|ใช่| H[Detection Level: L1<br/>ยอมรับ]
    G -->|ไม่| I[Detection Level:<br/>L1-NeedsValidation]
    
    H & I --> J[Calculate Confidence<br/>คำนวณความเชื่อมั่น]
    J --> K[Clamp to 0.05–0.95<br/>จำกัดช่วง]
    K --> L[Output Candidate<br/>+ Review Status]
```

**สูตรคำนวณ Confidence**:

ความเชื่อมั่นถูกคำนวณจากหลายปัจจัย ไม่ใช่ค่าคงที่:

1. **Base Confidence**: เริ่มที่ 0.50 (ค่าเริ่มต้นของ detector)
2. **Keyword Evidence**: รวมจำนวน keyword ที่ไม่ซ้ำ, ความครอบคลุม, ความยาว, การเป็นวลี
3. **Repetition Bonus**: ถ้าคำปรากฏซ้ำในข้อความ
4. **Context Multiplier**: คูณด้วยค่าจาก context rules (actor, negation, temporal, code-specific)
5. **Clamp**: จำกัดผลลัพธ์ให้อยู่ในช่วง 0.05–0.95

$$
\text{confidence} = \text{clamp}\left( f_{evidence}(\text{keywords}) \cdot m_{context}, 0.05, 0.95 \right)
$$

โดย $m_{context}$ มาจากการประเมินบริบททั้ง 4 มิติ (actor, negation, temporal, code-specific)

> **ที่มา**: [`h2l/detector.py`](../../h2l/detector.py) ฟังก์ชัน `detect_problems_in_text()` และ [`h2l/core.py`](../../h2l/core.py)

---

### ก.4 Context Multiplier สำหรับรหัสเฉพาะ

**ตารางที่ ก.1: กฎ Context Multiplier ของรหัสสำคัญ**

| รหัส | ชื่อ | กฎพิเศษ | Context Multiplier |
|:---|:---|:---|:---|
| **0102** | ความรุนแรงคู่สมรส | ต้องมี actor (สามี/ภรรยา) และ target ชัดเจน | 1.00 ถ้ามี, 0.30 ถ้าไม่มี |
| **T74** | ทารุณกรรม | ต้องมี victim และ perpetrator | 1.00 ถ้ามีทั้งคู่ |
| **X60-X84** | ทำร้ายตัวเอง | ต้องเป็นเจตนา ไม่ใช่อุบัติเหตุ | 1.00 ถ้าเจตนา, 0.20 ถ้าอุบัติเหตุ |
| **F43.2** | Adjustment disorder | ต้องมี stressor ในอดีตใกล้ | 1.00 ถ้ามี, 0.40 ถ้าไม่มี |
| **1601** | สุราและแอลกอฮอล์ | ตรวจ temporal (ปัจจุบัน vs. อดีต) | 1.00 ปัจจุบัน, 0.60 อดีต |

**ตัวอย่างการคำนวณ Context Multiplier**:

**กรณี 1: รหัส 0102 (ความรุนแรงคู่สมรส)**
```
Text: "สามีทำร้ายภรรยา ตบตีบ่อยครั้ง"

ขั้นตอน:
1. ตรวจ actor: พบ "สามี" (actor cue)
2. ตรวจ target: พบ "ภรรยา" (target cue)
3. ตรวจ negation: ไม่พบคำปฏิเสธ
4. ตรวจ temporal: ใช้กาล "ทำร้าย" (ปัจจุบัน)

→ context_valid = True
→ multiplier = 1.00
→ detection_level = "L1"
```

**กรณี 2: รหัส X60-X84 (ทำร้ายตัวเอง) — อุบัติเหตุ**
```
Text: "พลัดตกน้ำ เกือบจมน้ำตาย"

ขั้นตอน:
1. ตรวจ intent: "พลัดตก" = อุบัติเหตุ (ไม่ใช่เจตนา)
2. ตรวจ negation: ไม่พบ

→ context_valid = True (พบเหตุการณ์)
→ multiplier = 0.20 (ลงโทษเพราะไม่ใช่เจตนา)
→ detection_level = "L1-NeedsValidation"
```

> **ที่มา**: [`md_report/diagrams/diagram_context_multiplier_fixed.md`](../diagrams/diagram_context_multiplier_fixed.md)

---

### ก.5 Polarity Gates

Polarity Gates ประกอบด้วย 3 components ที่ทำงานต่อเนื่อง:

**1. Negation Gate ($G_{neg}$)**

ตรวจจับประโยคปฏิเสธด้วย Clause-Boundary Segmentation:

$$
G_{neg} = \begin{cases}
\lambda_{neg} & \text{if negation detected in clause} \\
1.0 & \text{otherwise}
\end{cases}
$$

โดย $\lambda_{neg} = 0.6$ (ค่าที่ใช้จริง)

**คำปฏิเสธที่ตรวจจับ**: "ไม่", "ไม่ได้", "ไม่มี", "ไม่เคย", "ปฏิเสธ", "ไม่พบ"

**Clause boundaries**: ",", ";", "แต่", "และ", "หรือ", "\n"

**2. Length Gate ($G_{len}$)**

ลดน้ำหนักในข้อความสั้น:

$$
G_{len} = \begin{cases}
0.70 & \text{if } |text| < 100 \text{ chars} \\
0.85 & \text{if } 100 \leq |text| < 200 \\
1.00 & \text{if } |text| \geq 200
\end{cases}
$$

**3. Subject Gate ($G_{sub}$)**

ลดน้ำหนักเมื่อปัญหาเป็นของบุคคลอื่น:

$$
G_{sub} = \begin{cases}
\lambda_{sub,other} & \text{if subject is other person} \\
\lambda_{sub,reported} & \text{if reported context} \\
1.0 & \text{if subject is case owner}
\end{cases}
$$

โดย $\lambda_{sub,other} = 0.85$, $\lambda_{sub,reported} = 0.70$

**ผลรวม Polarity Gate**:
$$
G_{total} = G_{neg} \times G_{len} \times G_{sub}
$$

**ตัวอย่างการคำนวณ**:

```
Case: NEG_SH_NEG
Text: "ผู้ป่วยไม่มีอาการซึมเศร้า ไม่เคยคิดทำร้ายตัวเอง" (85 chars)

สำหรับรหัส X60-X84:
  G_neg = 0.40  (พบ "ไม่เคย" ในประโยคเดียวกับ "ทำร้ายตัวเอง")
  G_len = 0.70  (ข้อความสั้นกว่า 100 chars)
  G_sub = 1.00  (ประธานคือผู้ป่วย)
  
  G_total = 0.40 × 0.70 × 1.00 = 0.28

→ คะแนนของเอกสารที่พูดถึงรหัสนี้จะถูกคูณด้วย 0.28
```

> **ผลการประเมิน**: เปิด gate ได้ Accuracy 88.12%, NDR 55.56%, FPR 4.82% (ตารางที่ 4.4)

---

### ก.6 L2 Semantic Validation

**แผนภาพที่ ก.3: L2 Validation Flow**

```mermaid
flowchart TD
    A[L1 Candidates] --> B{เงื่อนไขเรียก L2}
    
    B -->|มี candidate<br/>ต้อง validation| C1[Validation Mode]
    B -->|มี conflict| C1
    B -->|ไม่มี L1 result<br/>+ narrative ยาว| C2[Implicit Scan Mode]
    
    C1 --> D1[Validation Prompt<br/>+ Candidate Context]
    C2 --> D2[Discovery Prompt<br/>+ Full Text]
    
    D1 & D2 --> E[LLM Inference<br/>Typhoon 8B / Gemma 4B]
    
    E --> F[Parse JSON Response]
    F --> G{Response Valid?}
    
    G -->|ใช่| H[Extract Validation<br/>+ Implicit Problems]
    G -->|ไม่| I[Mark as<br/>L1-L2Unadjudicated]
    
    H --> J{is_valid?}
    J -->|True| K[Keep + Adjust Confidence]
    J -->|False| L{Safety Net Check}
    
    L -->|severity ≥ 4<br/>& context_valid<br/>& conf ≥ 0.50| M[Keep with Flag]
    L -->|ไม่ผ่าน| N[Filter Out]
    
    K & M & N & I --> O[Final Problem Set]
```

**เงื่อนไขเรียก L2** (ใช้จริงใน code):
1. มี candidate ที่ `detection_level = "L1-NeedsValidation"`
2. มี conflict (รหัสที่ขัดแย้งกัน)
3. ไม่มีผล L1 และข้อความเป็น narrative ยาว (≥ 2 clause cues)

**Validation Prompt Structure** (ย่อ):
```
คุณเป็นนักสังคมสงเคราะห์ที่มีประสบการณ์
งานของคุณคือตรวจสอบว่าปัญหา "{problem_name}" (รหัส: {code})
ปรากฏในบริบทจริงหรือไม่

บริบท:
"""
{case_text}
"""

Candidates จาก L1:
{candidates_json}

ตอบเป็น JSON:
{
  "validated_codes": [
    {"code": "...", "is_valid": true/false, "reason": "..."}
  ],
  "implicit_problems": [],
  "context_analysis": {}
}
```

**ข้อจำกัด Implicit Discovery**:
- ต้องอยู่ใน taxonomy allowlist
- ต้องมี evidence quote จากข้อความจริง
- ไม่ยกระดับรหัสที่อยู่นอกโครงสร้าง

> **ที่มา**: [`h2l/l2_validator.py`](../../h2l/l2_validator.py) และ [`md_report/diagrams/diagram_L1_L2.md`](../diagrams/diagram_L1_L2.md)

---

## ภาคผนวก ข: Taxonomy ฉบับสมบูรณ์

### ข.1 โครงสร้างและขอบเขต

**Taxonomy Overview**:
- **จำนวนกลุ่มหลัก**: 34 categories
- **จำนวนรหัสย่อย**: 202 codes
- **แหล่งที่มา**: ดัดแปลงจาก ICD-10/11, คู่มือสังคมสงเคราะห์ทางการแพทย์
- **ขอบเขต**: ปัญหาสังคม, เศรษฐกิจ, สุขภาพจิต, ความรุนแรง

**ตารางที่ ข.1: กลุ่มหลัก 34 Categories**

| รหัสกลุ่ม | ชื่อกลุ่ม | จำนวนรหัสย่อย | Severity Range |
|:---|:---|:---:|:---:|
| **01** | ปัญหาคู่สมรสและการครองเรือน | 7 | 2–4 |
| **02** | ปัญหาระหว่างบิดา มารดา บุตร | 6 | 2–4 |
| **03** | ปัญหาระหว่างผู้อาวุโสและผู้ดูแล | 5 | 2–4 |
| **04** | ปัญหาพฤติกรรมวัยรุ่น | 4 | 2–3 |
| **05** | ปัญหาความรัก ความผูกพัน | 5 | 2–4 |
| **06** | ปัญหาทางเพศ | 8 | 2–4 |
| **10** | ปัญหาการเงิน | 4 | 3–4 |
| **11** | ปัญหาการศึกษา | 5 | 2–3 |
| **12** | ปัญหาการประกอบอาชีพ | 6 | 2–4 |
| **13** | ปัญหาสภาพแวดล้อมและที่อยู่อาศัย | 8 | 2–4 |
| **14** | ปัญหาสิทธิประโยชน์และบริการ | 6 | 2–3 |
| **15** | ปัญหากฎหมายและสิทธิ | 7 | 3–5 |
| **16** | ปัญหาสารเสพติด | 5 | 3–5 |
| **17** | ปัญหาการดูแลสุขภาพและโภชนาการ | 8 | 2–4 |
| **18** | ปัญหาครอบครัวและการสนับสนุนทางสังคม | 6 | 2–3 |
| **F** | ปัญหาสุขภาพจิต (ICD-10 F-codes) | 42 | 2–5 |
| **T74** | ทารุณกรรมและการทอดทิ้ง | 5 | 4–5 |
| **X60-X84** | การทำร้ายตัวเองโดยเจตนา | 1 | 5 |
| **Z** | ปัญหาสังคมและสิ่งแวดล้อม (ICD Z-codes) | 64 | 1–4 |

> **ที่มา**: [`data/problem_codes.json`](../../data/problem_codes.json) (SHA-256: `581ae6ec8c40...`)

---

### ข.2 ตัวอย่างรหัสจากกลุ่มสำคัญ

**ตารางที่ ข.2: รหัสกลุ่ม 01 (ปัญหาคู่สมรส) — ทั้งหมด 7 รหัส**

| รหัส | ชื่อ | Severity | Keywords (ตัวอย่าง 5 คำแรก) |
|:---|:---|:---:|:---|
| 0101 | ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส | 2 | ทะเลาะ, ขัดแย้ง, ทำร้ายร่างกาย, ไม่พูดคุย, ปัญหาครอบครัว |
| 0102 | การใช้ความรุนแรงระหว่างคู่สมรส | 4 | ตบตี, ทำร้าย, สามีทำร้าย, ทำร้ายภรรยา, ทุบตี |
| 0103 | ปัญหาทางเพศในคู่สมรส | 2 | ความต้องการทางเพศ, ไม่มีเพศสัมพันธ์, ปัญหาเพศ |
| 0104 | การนอกใจและความไว้วางใจ | 3 | นอกใจ, มีชู้, ไม่ไว้ใจ, สงสัย, หึงหวง |
| 0105 | ปัญหาเศรษฐกิจในครอบครัว | 3 | ไม่มีเงิน, สามีไม่มีรายได้, ไม่ให้เงิน |
| 0106 | การแยกทางและหย่าร้าง | 3 | หย่า, แยกทาง, ทำเรื่องหย่า, ฟ้องหย่า |
| 0107 | ปัญหาพ่อแม่ภรรยา/สามี | 2 | พ่อแม่ฝ่ายสามี, พ่อแม่ภรรยา, แม่ผัว, ยาย |

**ตารางที่ ข.3: รหัสกลุ่ม T74 (ทารุณกรรม) — ทั้งหมด 5 รหัส**

| รหัส | ชื่อ | Severity | Keywords |
|:---|:---|:---:|:---|
| T74.0 | ถูกละเลย/ทอดทิ้ง | 4 | ถูกละเลย/ทอดทิ้ง |
| T74.1 | ถูกทำร้ายร่างกาย | 4 | ถูกทำร้ายร่างกาย, ถูกทุบตี, ถูกตบตี |
| T74.2 | ถูกล่วงละเมิดทางเพศ | 5 | ถูกล่วงละเมิดทางเพศ, ถูกข่มขืน |
| T74.3 | ถูกทารุณกรรมทางจิตใจ | 4 | ถูกทารุณกรรมทางจิตใจ, ถูกข่มขู่ |
| T74.9 | ทารุณกรรมไม่ระบุชนิด | 4 | ถูกทารุณ, ทารุณกรรม |

**ตารางที่ ข.4: รหัสสุขภาพจิตที่พบบ่อย (F-codes) — 10 รหัสแรก**

| รหัส | ชื่อ | Severity | Keywords (ย่อ) |
|:---|:---|:---:|:---|
| F10.2 | ภาวะพึ่งพาแอลกอฮอล์ | 3 | ติดเหล้า, พึ่งพาแอลกอฮอล์ |
| F11.2 | ภาวะพึ่งพาฝิ่น | 4 | ติดฝิ่น, พึ่งพาฝิ่น |
| F14.2 | ภาวะพึ่งพาโคเคน | 4 | ติดโคเคน |
| F15.2 | ภาวะพึ่งพาสารกระตุ้น (แอมเฟตามีน) | 4 | ติดยาบ้า, พึ่งพายาบ้า |
| F17.2 | ภาวะพึ่งพายาสูบ | 2 | ติดบุหรี่, สูบบุหรี่ |
| F19.2 | ภาวะพึ่งพาสารหลายชนิด | 4 | ติดยาหลายชนิด |
| F20 | โรคจิตเภท | 4 | จิตเภท, ประสาทหลอน |
| F32 | ภาวะซึมเศร้า | 3 | ซึมเศร้า, หดหู่ |
| F41 | ความวิตกกังวล | 2 | วิตกกังวล, กังวล |
| F43.2 | Adjustment disorder | 2 | ปรับตัวไม่ได้, เครียด |

---

### ข.3 การกระจายของรหัสในชุดข้อมูล

**ตารางที่ ข.5: รหัสที่พบบ่อยสุด Top 20 (จาก 226 เคส)**

| อันดับ | รหัส | ชื่อ | จำนวนครั้ง | % |
|:---:|:---|:---|:---:|:---:|
| 1 | 1001 | ไม่มีรายได้/รายได้ไม่เพียงพอ | 87 | 38.5% |
| 2 | 0201 | ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก) | 64 | 28.3% |
| 3 | T74.1 | ถูกทำร้ายร่างกาย | 52 | 23.0% |
| 4 | 1601 | การใช้สุราและแอลกอฮอล์ | 48 | 21.2% |
| 5 | 0102 | ความรุนแรงระหว่างคู่สมรส | 41 | 18.1% |
| 6 | 1002 | มีหนี้สิน | 38 | 16.8% |
| 7 | 0206 | การไม่ได้รับการดูแลจากพ่อแม่ | 34 | 15.0% |
| 8 | F32 | ภาวะซึมเศร้า | 31 | 13.7% |
| 9 | 1102 | ไม่ได้เรียนหรือออกจากโรงเรียน | 28 | 12.4% |
| 10 | 0301 | ดูแลผู้สูงอายุหรือผู้ป่วยเรื้อรัง | 26 | 11.5% |
| 11 | T74 | ทารุณกรรมทั่วไป | 24 | 10.6% |
| 12 | 1602 | การใช้สารเสพติด | 22 | 9.7% |
| 13 | 0101 | ปัญหาสื่อสารคู่สมรส | 20 | 8.8% |
| 14 | 1405 | ปัญหาการเข้าถึงบริการสุขภาพ | 19 | 8.4% |
| 15 | F10.2 | ภาวะพึ่งพาแอลกอฮอล์ | 18 | 8.0% |
| 16 | 1204 | การว่างงาน | 17 | 7.5% |
| 17 | 0501 | ผิดหวังในความรัก | 16 | 7.1% |
| 18 | Z61.0 | การสูญเสียความสัมพันธ์ในครอบครัว | 15 | 6.6% |
| 19 | 1301 | ที่อยู่อาศัยไม่มั่นคง | 14 | 6.2% |
| 20 | F43.2 | Adjustment disorder | 13 | 5.8% |

**สังเกต**:
- รหัสด้านเศรษฐกิจ (1001, 1002) อยู่ในอันดับต้น ๆ
- รหัสด้านความรุนแรง (T74.1, 0102) พบบ่อยเป็นอันดับ 3 และ 5
- รหัส 182 จาก 202 รหัสไม่ปรากฏในชุดข้อมูลเลย (long-tail distribution)

> **ที่มา**: คำนวณจาก [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json)

---

## ภาคผนวก ค: ชุดข้อมูลและการประเมินผล

### ค.1 รายละเอียดชุดข้อมูล

**ตารางที่ ค.1: สรุปลักษณะชุดข้อมูล 226 เคส**

| Characteristic | Train Split | Test Split | รวม |
|:---|:---:|:---:|:---:|
| จำนวนเคส | 125 | 101 | 226 |
| เคสต้นฉบับ (original) | 58 | 34 | 92 |
| เคส augmented | 67 | 67 | 134 |
| ความยาวเฉลี่ย (อักขระ) | 223 | 181 | 204 |
| Median ความยาว | 209 | 146 | 206 |
| ความยาวต่ำสุด | 16 | 16 | 16 |
| ความยาวสูงสุด | 612 | 548 | 612 |
| จำนวนรหัสเฉลี่ย | 2.64 | 2.41 | 2.54 |
| Median จำนวนรหัส | 3 | 2 | 2 |
| รหัสต่ำสุด | 0 | 0 | 0 |
| รหัสสูงสุด | 8 | 7 | 8 |

> **ที่มา**: [`data/expanded_ground_truth.json`](../../data/expanded_ground_truth.json) (SHA-256: `05d0937b2d90...`)

**ข้อสังเกต**:
- Test split มีเคสสั้นกว่า train split (median 146 vs. 209 chars)
- มีเคสที่ไม่มีรหัสใด ๆ (รหัสต่ำสุด = 0) ใน test 13 เคส
- การกระจายของจำนวนรหัสเป็น long-tail (median 2 แต่สูงสุด 8)

---

### ค.2 การแบ่งชุดข้อมูล (Train-Test Split)

**วิธีการ**: Family-level split เพื่อป้องกัน data leakage
- แยกตามครอบครัว/ผู้รับบริการ ไม่ใช่แยกแบบสุ่ม
- เคสของครอบครัวเดียวกันจะอยู่ใน split เดียวกันทั้งหมด
- อัตราส่วนประมาณ 55:45 (train:test) ตามจำนวนครอบครัว

**การตรวจสอบ**:
```bash
# ตรวจสอบว่าไม่มี case_id ซ้ำระหว่าง split
python scripts/check_data_leakage.py
# → No leakage detected
```

---

### ค.3 ประเภทของเคส Augmented

**ตารางที่ ค.2: การจำแนกเคส Augmented (134 เคส)**

| ประเภท | จำนวน | คำอธิบาย | ตัวอย่าง Case ID |
|:---|:---:|:---|:---|
| **Paraphrase** | 44 | ถอดความเคสต้นฉบับ | `*_PAR_*` |
| **Adversarial** | 21 | คีย์เวิร์ดลวง (media, occupational, actor, temporal) | `ADV_001–ADV_020`, `ADV_TEMPORAL_ACTOR_001` |
| **Negation/Polarity** | 18 | ประโยคปฏิเสธและบริบทลวง | `NEG_*` |
| **Simplification** | 10 | ลดความซับซ้อน | `SIM_*` |
| **Complexity Escalation** | 10 | เพิ่มความซับซ้อน | `COMPLEX_*` |
| **Short/Tiny** | 8 | ทดสอบ length gate | `TINY_*`, `SHORT_*` |
| **Implicit Reasoning** | 5 | ปัญหาแอบแฝง | `IMPLICIT_*` |
| **Domain-Specific** | 18 | เคสเฉพาะทาง (mental, disabled, child, elderly) | `MENTAL_*`, `DISABLED_*`, etc. |

**ตารางที่ ค.3: รายละเอียดเคส Adversarial 21 เคส**

| Adversarial Type | จำนวน | คำอธิบาย |
|:---|:---:|:---|
| Media / Occupational Exposure | 8 | คีย์เวิร์ดมาจากข่าว สื่อ เอกสารอบรม |
| Actor Attribution | 7 | ปัญหาเป็นของญาติหรือผู้ป่วยรายอื่น |
| Explicit Self-Negation | 3 | ปฏิเสธปัญหาโดยตรง |
| Temporal Past-Resolved | 3 | ปัญหาในอดีตที่คลี่คลายแล้ว |

> **ที่มา**: วิเคราะห์จากข้อความจริงทั้ง 21 เคส (ดูบทที่ 4 หัวข้อ 4.7.1)

---

### ค.4 คลังเอกสารอ้างอิง (Document Corpus)

**ตารางที่ ค.4: รายการเอกสารต้นทาง 14 ฉบับ**

| เอกสาร | จำนวน Chunks | % |
|:---|:---:|:---:|
| มาตรฐานการปฏิบัติงานคลินิกสังคมสงเคราะห์ | 461 | 51.5% |
| เครื่องมือการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์ | 218 | 24.3% |
| แนวทางการออกแบบบริการทางสังคม PST | 182 | 20.3% |
| พ.ร.บ. คุ้มครองเด็ก พ.ศ. 2546 | 5 | 0.6% |
| พ.ร.บ. ผู้สูงอายุ พ.ศ. 2546 | 4 | 0.4% |
| พ.ร.บ. ส่งเสริมและพัฒนาคุณภาพชีวิตคนพิการ พ.ศ. 2550 | 4 | 0.4% |
| พ.ร.บ. ป้องกันและปราบปรามการค้ามนุษย์ พ.ศ. 2551 | 3 | 0.3% |
| พ.ร.บ. สุขภาพจิต พ.ศ. 2551 | 2 | 0.2% |
| พ.ร.บ. ป้องกันและแก้ไขปัญหาการตั้งครร ในวัยรุ่น พ.ศ. 2559 | 2 | 0.2% |
| อื่น ๆ (ระเบียบ คำสั่ง แนวทาง) | 15 | 1.7% |
| **รวม** | **896** | **100%** |

**ข้อจำกัดสำคัญ**: 96.1% ของ chunks มาจากเพียง 3 เอกสาร ทำให้คลังไม่สมดุล — เคสที่ต้องอ้างกฎหมายเฉพาะมีเอกสารให้ค้นน้อยมาก

> **ที่มา**: [`data/vector_db_lancedb/metadata.json`](../../data/vector_db_lancedb/metadata.json) ฟิลด์ `source_document`

**ตารางที่ ค.5: ลักษณะ Chunks**

| Statistic | ค่า |
|:---|---:|
| จำนวน chunks ทั้งหมด | 896 |
| ความยาวต่ำสุด (คำ) | 13 |
| ความยาวสูงสุด (คำ) | 566 |
| Median ความยาว (คำ) | 44 |
| ความยาวเฉลี่ย (คำ) | 52.3 |

**พารามิเตอร์ chunking**:
- Maximum chunk length: 2,000 อักขระ
- Overlap: 300 อักขระ
- Boundary: recursive split ตามย่อหน้าและช่องว่าง

---

### ค.5 Automated Corpus Qrels

**วิธีสร้าง**: Keyword matching ระหว่าง keywords ของรหัส gold กับเนื้อหาเอกสาร

**ตารางที่ ค.6: สถิติ Corpus Qrels**

| Metric | ค่า |
|:---|---:|
| จำนวน query (case_id) | 226 |
| จำนวนเอกสารในคลัง | 896 |
| จำนวนคู่ที่ตัดสิน | 5,497 |
| คู่ที่ relevant (score ≥ 1) | 1,842 (33.5%) |
| คู่ที่ highly relevant (score = 2) | 1,104 (20.1%) |
| คู่ที่ not relevant (score = 0) | 3,655 (66.5%) |

**ข้อจำกัด Circularity**:
- Keywords ที่ใช้ตัดสินเป็นชุดเดียวกับที่ระบบใช้ขยายคำค้น
- Human judgment ครอบคลุมเพียง 100 คู่ (1.82%)
- ความตรงกันระหว่าง human consensus และ keyword judge เพียง 32.0% (Cohen's κ = 0.0037)

> **ที่มา**: [`evaluation_results/automated_corpus_qrels_typhoon8b_20260912.json`](../../evaluation_results/automated_corpus_qrels_typhoon8b_20260912.json)

---

## ภาคผนวก ง: ผลการทดลองเพิ่มเติม

### ง.1 ผลการตรวจจับรายเคส (Per-Case Detection Results)

**ที่มา**: [`evaluation_results/detection_snapshot_typhoon8b_20260911.json`](../../evaluation_results/detection_snapshot_typhoon8b_20260911.json)

**โครงสร้าง JSON**:
```json
{
  "case_id": "CHILD_004",
  "split": "test",
  "gold_labels": ["1601", "0206", "T74"],
  "detected_problems": [
    {
      "code": "1601",
      "name": "การใช้สุราและแอลกอฮอล์",
      "confidence": 0.7457,
      "matched_keywords": ["สุรา", "ดื่มสุรา"],
      "evidence_spans": [[35, 47]],
      "detection_level": "L1",
      "review_status": "confirmed",
      "context_valid": true,
      "validation_notes": null
    },
    ...
  ],
  "metrics": {
    "exact_match": true,
    "precision": 1.0,
    "recall": 1.0,
    "f1": 1.0
  }
}
```

**ตารางที่ ง.1: ตัวอย่างผลการตรวจจับ 10 เคสแรก (Test Split)**

| Case ID | Gold | Detected | Exact Match | Precision | Recall | F1 |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| CHILD_004 | 3 | 3 | ✓ | 1.000 | 1.000 | 1.000 |
| FAMILY_001 | 4 | 17 | ✗ | 0.235 | 1.000 | 0.381 |
| IMPLICIT_051F27 | 2 | 2 | ✓ | 1.000 | 1.000 | 1.000 |
| ADV_004 | 1 | 4 | ✗ | 0.250 | 1.000 | 0.400 |
| ADV_009 | 1 | 1 | ✓ | 1.000 | 1.000 | 1.000 |
| NEG_SH_NEG | 0 | 0 | ✓ | — | — | — |
| MENTAL_006 | 1 | 1 | ✓ | 1.000 | 1.000 | 1.000 |
| DISABLED_006 | 5 | 11 | ✗ | 0.455 | 1.000 | 0.625 |
| TINY_ABUSE_01 | 2 | 2 | ✓ | 1.000 | 1.000 | 1.000 |
| COMPLEX_FAM_01 | 5 | 6 | ✗ | 0.833 | 1.000 | 0.909 |

**สังเกต**:
- เคส `FAMILY_001` และ `DISABLED_006` ตรวจจับได้มากเกินไป (17 และ 11 รหัส)
- Recall เป็น 1.000 หมายความว่าไม่พลาดรหัสใด ๆ (no false negative)
- Precision ต่ำหมายความว่ามี false positive

---

### ง.2 ผล Retrieval รายเคส

**ที่มา**: [`evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json`](../../evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json)

**ตารางที่ ง.2: ตัวอย่างผล Retrieval 5 เคสที่ H2L ช่วยได้มากที่สุด**

| Case ID | Strategy | nDCG@5 | nDCG@10 | MAP | MRR | Δ nDCG@10 |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| **IMPLICIT_051F27** | BM25 only | 0.0000 | 0.0000 | 0.0000 | 0.0000 | — |
|  | H2L+BM25 | 0.8231 | 0.8385 | 0.7234 | 0.8333 | **+0.8385** |
| **ADV_004** | BM25 only | 0.0000 | 0.0000 | 0.0000 | 0.0000 | — |
|  | H2L+BM25 | 0.7039 | 0.7654 | 0.6429 | 0.7500 | **+0.7654** |
| **ADV_009** | BM25 only | 0.0000 | 0.0000 | 0.0000 | 0.0000 | — |
|  | H2L+BM25 | 0.6053 | 0.3040 | 0.2500 | 0.5000 | **+0.3040** |
| **MENTAL_006** | Basic hybrid | 0.6137 | 0.7212 | 0.5238 | 0.6667 | — |
|  | H2L-hybrid | 0.9317 | 0.9469 | 0.8929 | 1.0000 | **+0.2257** |
| **CHILD_004_PAR_01** | Basic hybrid | 0.2303 | 0.4016 | 0.2619 | 0.3333 | — |
|  | H2L-hybrid | 0.2562 | 0.4990 | 0.3214 | 0.3333 | **+0.0974** |

---

### ง.3 ผล Polarity Gate รายเคส

**ที่มา**: [`evaluation_results/sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json)

**ตารางที่ ง.3: ตัวอย่าง Polarity Gate 10 เคส**

| Case ID | Type | Length | Problems | G_neg | G_len | G_sub | G_total | Correct? |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| NEG_SH_NEG | full_neg | 85 | 2 | 0.40 | 1.00 | 1.00 | 0.40 | ✓ |
| NEG_MM_NEG_V2 | full_neg | 142 | 2 | 0.40 | 1.00 | 1.00 | 0.40 | ✓ |
| NEG_LH_POS_V2 | partial_neg | 187 | 3 | 1.00 | 1.00 | 1.00 | 1.00 | ✗ |
| NEG_CHILD_POS | partial_neg | 156 | 2 | 1.00 | 1.00 | 1.00 | 1.00 | ✗ |
| ADV_011 | explicit_neg | 134 | 1 | 0.40 | 1.00 | 1.00 | 0.40 | ✓ |
| ADV_015 | explicit_neg | 167 | 1 | 0.40 | 1.00 | 1.00 | 0.40 | ✓ |
| TINY_ABUSE_01 | positive | 16 | 2 | 1.00 | 0.70 | 1.00 | 0.70 | ✓ |
| SHORT_MENTAL_01 | positive | 67 | 1 | 1.00 | 0.70 | 1.00 | 0.70 | ✓ |
| FAMILY_001 | positive | 243 | 17 | 1.00 | 1.00 | 1.00 | 1.00 | ✓ |
| COMPLEX_FAM_01 | positive | 312 | 6 | 1.00 | 1.00 | 1.00 | 1.00 | ✓ |

**สรุปผล Polarity Gate (18 เคสปฏิเสธ + 83 เคสบวก)**:
- **Accuracy**: 88.12% (89/101)
- **NDR** (Negation Detection Rate): 55.56% (10/18)
- **Precision**: 71.43% (10/14)
- **FPR** (False Positive Rate): 4.82% (4/83)

**รูปแบบที่ gate ทำงาน**:
- Full negation: 10/10 ✓
- Explicit self-negation: 3/3 ✓
- **Partial negation: 0/8** ✗ (ข้อจำกัดหลัก)

---

### ง.4 การเปรียบเทียบโมเดล L2 รายเคส

**ที่มา**: [`evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json`](../../evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json)

**ตารางที่ ง.4: ตัวอย่างการเปรียบเทียบ L2 Output 5 เคส**

| Case ID | Gold | Typhoon 8B Detected | Gemma 4B Detected | Agreement? |
|:---|:---:|:---:|:---:|:---:|
| IMPLICIT_051F27 | 2 | 2 (1102, 1001) | 2 (1102, 1001) | ✓ |
| ADV_004 | 1 | 4 (1101 + 3 FP) | 3 (1101 + 2 FP) | Partial |
| COMPLEX_FAM_01 | 5 | 6 (all 5 + 1 FP) | 5 (exact) | Partial |
| NEG_SH_NEG | 0 | 0 | 0 | ✓ |
| FAMILY_001 | 4 | 17 | 15 | Partial |

**สรุปประสิทธิภาพ (Test Split 101 เคส)**:

| Model | Exact Match | Macro-F1 | Precision | Recall | Latency (median) |
|:---|:---:|:---:|:---:|:---:|---:|
| Typhoon 2 8B Instruct | 22.77% | 33.71% | 36.24% | 32.18% | 26.5 s |
| Typhoon 2.1 Gemma 3 4B | 17.82% | 29.86% | 32.45% | 28.67% | 15.9 s |
| **Wilcoxon p-value** | 0.1317 | 0.4510 | — | — | — |

**สังเกต**: ความต่างระหว่างสองโมเดลไม่มีนัยสำคัญทางสถิติ (Holm-adjusted p > 0.05 ทุกเมทริกซ์)

---

### ง.5 Win/Tie/Loss Analysis

**ตารางที่ ง.5: Win/Tie/Loss ที่ nDCG@10 ของคู่เปรียบเทียบหลัก**

| Baseline → H2L | Win | Tie | Loss | Win Rate | Notes |
|:---|:---:|:---:|:---:|:---:|:---|
| BM25 → H2L+BM25 | 62 | 30 | 9 | 61.4% | ผลชัดเจนที่สุด |
| Dense → H2L+Dense | 37 | 47 | 17 | 36.6% | Tie สูงเพราะ dense ล้มเหลวบนเคสเดียวกัน |
| HyDE → H2L+HyDE | 8 | 87 | 6 | 7.9% | ไม่แตกต่างกัน |
| Basic hybrid → H2L-hybrid | 53 | 28 | 20 | 52.5% | ผลดีแต่มี loss |

**การวิเคราะห์ Tie**:
- **BM25**: Tie 30 เคส → 27 เคสทั้งคู่ได้ 0.0000 (คลังไม่มีเอกสาร), 1 เคสทั้งคู่ได้ 1.0000, 2 เคสเสมอที่ค่ากลาง
- **Dense**: Tie 47 เคส → 42 เคสทั้งคู่ได้ 0.0000, 5 เคสเสมอที่ค่ากลาง
- **HyDE**: Tie 87 เคส → 86 เคสทั้งคู่ได้ 0.0000 (HyDE ล้มเหลวส่วนใหญ่)

**ข้อสรุป**: Tie ส่วนใหญ่ (>90%) เกิดจากคลังเอกสารไม่มีเนื้อหา ไม่ใช่จากการที่ H2L ไม่มีผล

---

## ภาคผนวก จ: การทำซ้ำผลการวิจัย (Reproducibility Guide)

### จ.1 สภาพแวดล้อมและการติดตั้ง

**ความต้องการระบบ**:
- Python 3.10+
- VRAM ≥ 8 GB (สำหรับ L2 LLM)
- Disk space ≥ 10 GB
- RAM ≥ 16 GB (แนะนำ 32 GB)

**ติดตั้งและตรวจสอบ**:
```bash
# Clone repository
git clone https://github.com/[repository]/thesis_one-.git
cd thesis_one-

# ติดตั้ง dependencies
pip install -r requirements.txt

# ดาวน์โหลด LLM models (Ollama)
ollama pull typhoon2:8b-instruct-q8_0
ollama pull supachai/llama3-typhoon2.1-typhoon3-instruct-4b:latest

# ตรวจสอบ checksums ของข้อมูลหลัก
shasum -a 256 data/expanded_ground_truth.json
# Expected: 05d0937b2d90...

shasum -a 256 data/problem_codes.json
# Expected: 581ae6ec8c40...

shasum -a 256 evaluation_results/automated_corpus_qrels_typhoon8b_20260912.json
# Expected: f6945f525455...
```

> **ที่มา**: [`docs/REPRODUCING_RESULTS.md`](../../docs/REPRODUCING_RESULTS.md)

---

### จ.2 คำสั่งสร้างผลการทดลอง

**ตารางที่ จ.1: คำสั่งสำหรับแต่ละตารางในบทที่ 4**

| ตาราง | คำสั่ง | เวลา (โดยประมาณ) | Output Artifact |
|:---|:---|---:|:---|
| **4.1** | `python scripts/ground_truth_audit.py` | < 1 นาที | `ground_truth_audit.json` |
| **4.2, 4.2ข** | `python evaluate_l1_variants.py` | ~2 นาที | `l1_variants_evaluation.json` |
| **4.3** | `python scripts/ground_truth_audit.py --split test` | < 1 นาที | (ส่วนหนึ่งของ 4.1) |
| **4.4, 4.5** | `python eval/evaluate_sentence_polarity.py --gate-ablation` | ~2 นาที | `polarity_gate_ablation_*.json`, `sentence_polarity_latest.json` |
| **4.6, 4.7, 4.8** | `python eval/evaluate_h2l_proper.py --top-k 15 --all-strategies` | ~8 ชั่วโมง | `proper_eval_latest_*.json`, `retrieval_qrels_cases.json` |
| **4.9, 4.10** | `python scripts/compare_l2_models.py --repeats 1` | ~2 ชั่วโมง | `l2_model_comparison_*.json` |
| **4.11** | (คำนวณจาก artifact 4.6) | — | — |
| **4.12** | `python eval/ablation_study.py --rq 6` | ~40 นาที | `rq6_results.csv` |
| **4.13** | `python eval/ablation_study.py --rq 1 --skip-baselines` | ~3 ชั่วโมง | `rq1_results.csv` |
| **4.15, 4.16** | (วิเคราะห์จาก artifact 4.6 กรอง `ADV_*`) | — | — |
| **4.18** | `python human_evaluation/calculate_agreement.py` | < 1 นาที | `relevance_judgment_agreement.json` |

**ตารางที่ จ.2: คำสั่งรวมสำหรับสร้างผลลัพธ์ทั้งหมด**

```bash
# ขั้นตอนที่ 1: ตรวจสอบข้อมูล
python scripts/ground_truth_audit.py

# ขั้นตอนที่ 2: ประเมิน L1 variants
python evaluate_l1_variants.py

# ขั้นตอนที่ 3: ประเมิน Polarity Gate
python eval/evaluate_sentence_polarity.py --gate-ablation

# ขั้นตอนที่ 4: รัน Retrieval benchmark (นานที่สุด ~8 ชั่วโมง)
python eval/evaluate_h2l_proper.py --top-k 15 --all-strategies

# ขั้นตอนที่ 5: เปรียบเทียบโมเดล L2
python scripts/compare_l2_models.py --repeats 1

# ขั้นตอนที่ 6: Ablation studies
python eval/ablation_study.py --rq 6
python eval/ablation_study.py --rq 1 --skip-baselines

# ขั้นตอนที่ 7: คำนวณ agreement
python human_evaluation/calculate_agreement.py
```

**เวลารวมทั้งหมด**: ประมาณ 14–16 ชั่วโมง (ขึ้นกับฮาร์ดแวร์)

---

### จ.3 ข้อจำกัดด้านการทำซ้ำ

1. **L2 ไม่กำหนดผลตายตัว**:
   - LLM ใช้ temperature > 0 (Typhoon: 0.3, Gemma: 0.2)
   - Output มีความแปรปรวนระหว่างรอบ
   - การตั้ง seed ไม่รับประกันผลเหมือนกันทุกประการ

2. **Ollama model tags เปลี่ยนได้**:
   - `typhoon2:8b-instruct-q8_0` อาจชี้ไปยังเวอร์ชันต่างกันในเวลาต่างกัน
   - แนะนำบันทึก model hash หลังการ pull

3. **Cross-Encoder Reranker บังคับ CPU**:
   - `BAAI/bge-reranker-v2-m3` รันบน CPU เพื่อหลีกเลี่ยง CUDA OOM
   - ความเร็วแตกต่างกันตามฮาร์ดแวร์

4. **Dependencies ไม่ pin minor version ทั้งหมด**:
   - `requirements.txt` pin เฉพาะ package สำคัญ
   - แนะนำใช้ virtual environment และบันทึก `pip freeze`

**คำสั่งบันทึกสภาพแวดล้อม**:
```bash
# บันทึกเวอร์ชันที่ใช้จริง
pip freeze > requirements.exact.txt

# บันทึก Ollama model info
ollama show typhoon2:8b-instruct-q8_0 > ollama_typhoon_info.txt
ollama show supachai/llama3-typhoon2.1-typhoon3-instruct-4b:latest > ollama_gemma_info.txt

# บันทึก system info
python -c "import sys; print(sys.version)" > python_version.txt
uname -a > system_info.txt
```

---

### จ.4 การตรวจสอบความถูกต้อง (Validation Checks)

**ตารางที่ จ.3: Checksum สำหรับไฟล์สำคัญ**

| ไฟล์ | SHA-256 (8 ตัวแรก) | หมายเหตุ |
|:---|:---|:---|
| `data/expanded_ground_truth.json` | `05d0937b2d90...` | Ground truth 226 เคส |
| `data/problem_codes.json` | `581ae6ec8c40...` | Taxonomy 202 codes |
| `evaluation_results/automated_corpus_qrels_typhoon8b_20260912.json` | `f6945f525455...` | Corpus qrels อัตโนมัติ |
| `evaluation_results/detection_snapshot_typhoon8b_20260911.json` | (ดูใน artifact) | Detection results |

**คำสั่งตรวจสอบความสมบูรณ์**:
```bash
# ตรวจสอบจำนวนเคส
python -c "import json; data=json.load(open('data/expanded_ground_truth.json')); print(f'Total: {len(data)}, Train: {sum(1 for c in data if c[\"split\"]==\"train\")}, Test: {sum(1 for c in data if c[\"split\"]==\"test\")}')"
# Expected: Total: 226, Train: 125, Test: 101

# ตรวจสอบจำนวนรหัส
python -c "import json; codes=json.load(open('data/problem_codes.json')); print(f'Total codes: {len(codes)}')"
# Expected: Total codes: 202

# ตรวจสอบ vector database
python -c "import lancedb; db=lancedb.connect('data/vector_db_lancedb'); print(f'Chunks: {db.open_table(\"social_work_docs\").count_rows()}')"
# Expected: Chunks: 896
```

---

## ภาคผนวก ฉ: การประเมินโดยผู้เชี่ยวชาญ (Human Relevance Judgment)

### ฉ.1 โปรโตคอลการประเมิน

**การออกแบบการประเมิน**:
- **จำนวนผู้ประเมิน**: 3 คน (A, B, C)
- **คุณสมบัติผู้ประเมิน**: มีประสบการณ์ด้านสังคมสงเคราะห์หรือสาธารณสุข
- **จำนวนคู่**: 100 คู่ (query-document pairs) + 5 คู่ซ้ำ = 105 แถวต่อผู้ประเมิน
- **มาตราส่วน**: 
  - `0` = ไม่เกี่ยวข้อง
  - `1` = เกี่ยวข้องบางส่วน
  - `2` = เกี่ยวข้องมาก/ตรงประเด็น

**การสุ่มตัวอย่าง**:
1. สุ่มจาก pool 5,497 คู่ด้วย stratified sampling
2. เก็บสัดส่วน relevant:not-relevant ใกล้เคียงกับ population
3. เพิ่ม 5 คู่ซ้ำเพื่อวัด intra-rater consistency

**กฎ Consensus**:
- ถ้าสองคนเห็นตรงกัน → ใช้คะแนนนั้น
- ถ้าทั้งสามคนให้คะแนนต่างกัน → ใช้ median

---

### ฉ.2 ผล Inter-Annotator Agreement

**ตารางที่ ฉ.1: ความสอดคล้องระหว่างผู้ประเมิน**

| ตัวชี้วัด | ค่า | การตีความ |
|:---|:---:|:---|
| **Fleiss' κ** (3 คน, unweighted) | 0.5089 | Moderate agreement |
| ความเห็นตรงกันทั้งสามคน | 56/100 (56.0%) | — |
| **Cohen's κ A--B** (linear weighted) | 0.4941 | Moderate |
| **Cohen's κ A--C** | 0.5491 | Moderate |
| **Cohen's κ B--C** | 0.6729 | Substantial |
| **Intra-rater A** (คู่ซ้ำ) | 2/5 (40.0%) | — |
| **Intra-rater B** | 3/5 (60.0%) | — |
| **Intra-rater C** | 4/5 (80.0%) | — |

> **ที่มา**: [`evaluation_results/relevance_judgment_agreement.json`](../../evaluation_results/relevance_judgment_agreement.json)

**การตีความตาม Landis & Koch (1977)**:
- κ < 0.00: Poor
- 0.00–0.20: Slight
- 0.21–0.40: Fair
- 0.41–0.60: **Moderate** ← Fleiss' κ อยู่ที่นี่
- 0.61–0.80: **Substantial** ← Cohen's κ B--C อยู่ที่นี่
- 0.81–1.00: Almost perfect

---

### ฉ.3 การกระจายของ Consensus Labels

**ตารางที่ ฉ.2: การกระจายของคะแนน Consensus (100 คู่)**

| คะแนน | จำนวนคู่ | สัดส่วน | คำอธิบาย |
|:---|:---:|:---:|:---|
| **0** (ไม่เกี่ยวข้อง) | 29 | 29.0% | เอกสารไม่เกี่ยวกับปัญหาในเคส |
| **1** (เกี่ยวข้องบางส่วน) | 20 | 20.0% | เอกสารพูดถึงหัวข้อเดียวกันแต่ไม่ตรงประเด็น |
| **2** (เกี่ยวข้องมาก) | 51 | 51.0% | เอกสารตอบโจทย์ตรงจุด |

**จำนวนคู่ที่มี relevant document อย่างน้อย 1 รายการ**: 51 คู่ (51.0%)

---

### ฉ.4 การเปรียบเทียบกับ Keyword Judge

**ตารางที่ ฉ.3: Confusion Matrix ระหว่าง Human Consensus และ Keyword Judge**

|  | Keyword: 0 | Keyword: 1 | Keyword: 2 | Total |
|:---|:---:|:---:|:---:|:---:|
| **Human: 0** | 18 | 8 | 3 | 29 |
| **Human: 1** | 12 | 4 | 4 | 20 |
| **Human: 2** | 20 | 15 | 16 | 51 |
| **Total** | 50 | 27 | 23 | 100 |

**ตัวชี้วัด**:
- **Raw agreement**: 38/100 = 38.0%
- **Cohen's κ (linear weighted)**: 0.0037 (almost zero)
- **Weighted agreement (by pool proportion)**: 34.78%

**ข้อสรุป**: Human consensus และ keyword judge ให้ป้ายต่างกันมาก ซึ่งเป็นหลักฐานสนับสนุนการตรวจสอบ circularity ของ automated qrels

> **ที่มา**: [`evaluation_results/corpus_qrels_human.json`](../../evaluation_results/corpus_qrels_human.json)

---

### ฉ.5 ตัวอย่างความแตกต่างของการตัดสิน

**ตารางที่ ฉ.4: ตัวอย่างคู่ที่ Human และ Keyword Judge ตัดสินต่างกัน**

| Query (Case ID) | Document ID | Keyword Score | Human Consensus | เหตุผลที่ต่างกัน |
|:---|:---|:---:|:---:|:---|
| FAMILY_001 | doc_345 | 2 | 0 | Keyword match "ครอบครัว" แต่บริบทคนละเรื่อง |
| CHILD_004 | doc_123 | 0 | 2 | เอกสารตอบโจทย์แต่ใช้ศัพท์แปลงเป็น "ภาวะเสี่ยง" |
| ADV_009 | doc_678 | 2 | 0 | Match "หนี้" แต่เอกสารพูดถึงนโยบายทั่วไป ไม่ใช่แนวทางช่วยเหลือ |

---

## ภาคผนวก ช: รายการอักษรย่อและสัญลักษณ์

### ช.1 อักษรย่อทางเทคนิค (Technical Abbreviations)

**ตารางที่ ช.1: อักษรย่อที่ใช้ในงานวิจัย**

| อักษรย่อ | ความหมายเต็ม | ความหมายภาษาไทย |
|:---|:---|:---|
| **H2L** | Hierarchy-to-Language | กรอบการเชื่อมโยงโครงสร้างหมวดหมู่กับภาษาธรรมชาติ |
| **RAG** | Retrieval-Augmented Generation | การสร้างข้อความที่เสริมด้วยการค้นคืน |
| **BM25** | Best Matching 25 | อัลกอริทึมการค้นหาแบบน้ำหนักคำ (Okapi BM25) |
| **TF-IDF** | Term Frequency–Inverse Document Frequency | ความถี่คำ–ความถี่เอกสารผกผัน |
| **RRF** | Reciprocal Rank Fusion | การรวมอันดับแบบส่วนกลับ |
| **HyDE** | Hypothetical Document Embeddings | Embeddings จากเอกสารสมมติ |
| **LLM** | Large Language Model | โมเดลภาษาขนาดใหญ่ |
| **ICD** | International Classification of Diseases | มาตรฐานการจำแนกโรคระหว่างประเทศ |

**ตารางที่ ช.2: อักษรย่อด้านการประเมินผล (Evaluation Metrics)**

| อักษรย่อ | ความหมายเต็ม | ความหมายภาษาไทย |
|:---|:---|:---|
| **nDCG** | Normalized Discounted Cumulative Gain | กำไรสะสมลดค่าแบบปรับมาตรฐาน |
| **MAP** | Mean Average Precision | ความแม่นยำเฉลี่ยรวม |
| **MRR** | Mean Reciprocal Rank | อันดับส่วนกลับเฉลี่ย |
| **AP** | Average Precision | ความแม่นยำเฉลี่ย |
| **IDCG** | Ideal Discounted Cumulative Gain | กำไรสะสมลดค่าในสถานะอุดมคติ |
| **DCG** | Discounted Cumulative Gain | กำไรสะสมลดค่า |
| **P@K** | Precision at K | ความแม่นยำที่ตำแหน่ง K |
| **R@K** | Recall at K | ความครอบคลุมที่ตำแหน่ง K |
| **F1** | F1 Score | ค่า F1 (harmonic mean ของ precision และ recall) |

**ตารางที่ ช.3: อักษรย่อด้าน Detection และ Safety**

| อักษรย่อ | ความหมายเต็ม | ความหมายภาษาไทย |
|:---|:---|:---|
| **L1** | Level 1 (Context-Aware Detection) | ชั้นที่ 1 การตรวจจับแบบตระหนักบริบท |
| **L2** | Level 2 (Semantic Validation) | ชั้นที่ 2 การตรวจสอบเชิงความหมาย |
| **NDR** | Negation Detection Rate | อัตราการจับประโยคปฏิเสธ |
| **FPR** | False Positive Rate | อัตราบวกปลอม |
| **TPR** | True Positive Rate | อัตราบวกจริง |
| **TNR** | True Negative Rate | อัตราลบจริง |
| **TP** | True Positive | บวกจริง |
| **FP** | False Positive | บวกปลอม |
| **TN** | True Negative | ลบจริง |
| **FN** | False Negative | ลบปลอม |

---

### ช.2 สัญลักษณ์ทางคณิตศาสตร์

**ตารางที่ ช.4: สัญลักษณ์หลักที่ใช้ในสูตร**

| สัญลักษณ์ | ความหมาย | หน่วย/ขอบเขต |
|:---|:---|:---|
| $S_{final}$ | คะแนนสุดท้ายของเอกสารหลังผ่าน H2L scoring | ℝ |
| $S_{rerank}$ | คะแนนจาก cross-encoder reranker (baseline) | ℝ |
| $\alpha$ | Adaptive strength parameter | [0, 1] |
| $\Phi_i$ | Feature value ที่ $i$ (normalized) | [0, 1] |
| $w_i$ | น้ำหนักของ feature ที่ $i$ | $\sum w_i = 1$ |
| $P$ | เซตของรหัสปัญหาที่ตรวจพบ | — |
| $\|P\|$ | จำนวนรหัสที่ตรวจพบ | ℕ |
| $\bar{c}$ | ค่าเฉลี่ยความเชื่อมั่นของรหัสที่ตรวจพบ | [0, 1] |
| $P(p)$ | Bayesian prior ของปัญหา $p$ | [0, 1] |

**ตารางที่ ช.5: สัญลักษณ์ Polarity Gates**

| สัญลักษณ์ | ความหมาย | ขอบเขต |
|:---|:---|:---|
| $G_{neg}$ | Negation gate (ตรวจปฏิเสธ) | [0, 1] |
| $G_{len}$ | Length gate (ตรวจความยาว) | [0, 1] |
| $G_{sub}$ | Subject gate (ตรวจประธาน) | [0, 1] |
| $G_{total}$ | Polarity gate รวม = $G_{neg} \times G_{len} \times G_{sub}$ | [0, 1] |
| $\lambda_{neg}$ | Negation penalty parameter | 0.6 |
| $\lambda_{sub}$ | Subject penalty (other person) | 0.85 |
| $\lambda_{sub,reported}$ | Subject penalty (reported context) | 0.70 |

**ตารางที่ ช.6: สัญลักษณ์เพิ่มเติม**

| สัญลักษณ์ | ความหมาย |
|:---|:---|
| $f_{count}(\|P\|)$ | ฟังก์ชันปรับคะแนนตามจำนวนปัญหา |
| $\text{prior}(q)$ | Relevance prior ของ query/case |
| $m_{context}$ | Context multiplier จาก validation rules |
| $f_{evidence}()$ | ฟังก์ชันประเมินหลักฐาน keyword |
| $\rho$ | Spearman correlation coefficient |
| $p$ | p-value (ความมีนัยสำคัญทางสถิติ) |
| $\kappa$ | Cohen's kappa / Fleiss' kappa |

---

### ช.3 คำศัพท์เฉพาะทาง (Domain-Specific Terms)

**ตารางที่ ช.7: คำศัพท์ทางสังคมสงเคราะห์**

| คำศัพท์ | คำอธิบาย |
|:---|:---|
| **Medical Social Work** | สังคมสงเคราะห์ทางการแพทย์ — การให้บริการสังคมสงเคราะห์ในสถานพยาบาล |
| **Problem Taxonomy** | โครงสร้างการจำแนกปัญหาตามหมวดหมู่มาตรฐาน |
| **Case Text** | ข้อความกรณีศึกษา — บันทึกของนักสังคมสงเคราะห์เกี่ยวกับผู้รับบริการ |
| **Gold Label** | ป้ายมาตรฐาน — รหัสปัญหาที่ผู้เชี่ยวชาญกำหนดไว้ |
| **Evidence Span** | ช่วงหลักฐาน — ตำแหน่งในข้อความที่สนับสนุนการตรวจจับ |

**ตารางที่ ช.8: คำศัพท์ทางเทคนิค**

| คำศัพท์ | คำอธิบาย |
|:---|:---|
| **Context-Aware** | ตระหนักบริบท — พิจารณาบริบทรอบ ๆ คำสำคัญ |
| **Semantic Validation** | การตรวจสอบเชิงความหมาย — ใช้ LLM ตรวจสอบความหมายในบริบท |
| **Query Expansion** | การขยายคำค้น — เพิ่มคำที่เกี่ยวข้องเข้าไปในคำค้น |
| **Cross-Encoder** | โมเดลที่ประมวลผล (query, document) เป็นคู่พร้อมกัน |
| **Bi-Encoder** | โมเดลที่แปลง query และ document เป็น vector แยกกัน |
| **Reranker** | ตัวจัดอันดับใหม่ — โมเดลที่ปรับอันดับผลลัพธ์จาก retriever |
| **Chunk** | ส่วนย่อย — เอกสารที่ถูกแบ่งออกเป็นชิ้นเล็ก |
| **Vector Database** | ฐานข้อมูลเวกเตอร์ — จัดเก็บและค้นหา embeddings |
| **Embedding** | การแทนค่าข้อความด้วยเวกเตอร์หนาแน่น |

---

### ช.4 ตัวย่อชื่อไฟล์และ Artifact

**ตารางที่ ช.9: รูปแบบชื่อไฟล์สำคัญ**

| รูปแบบ | คำอธิบาย | ตัวอย่าง |
|:---|:---|:---|
| `*_snapshot_*.json` | ภาพรวมผลการตรวจจับ | `detection_snapshot_typhoon8b_20260911.json` |
| `*_qrels_*.json` | ป้ายความเกี่ยวข้องสำหรับ evaluation | `automated_corpus_qrels_typhoon8b_20260912.json` |
| `*_ablation_*.json` | ผล ablation study | `polarity_gate_ablation_20260911.json` |
| `*_comparison_*.json` | ผลการเปรียบเทียบโมเดล | `l2_model_comparison_typhoon8b_vs_gemma4b.json` |
| `proper_eval_*.json` | ผล retrieval evaluation แบบสมบูรณ์ | `proper_eval_latest_cases.json` |

---

### ช.5 รหัสสถานะและ Flags

**ตารางที่ ช.10: Detection Levels และ Review Status**

| สถานะ | ความหมาย |
|:---|:---|
| `L1` | ผ่านการตรวจจับ L1 ด้วยความเชื่อมั่นสูง |
| `L1-NeedsValidation` | ผ่าน L1 แต่ต้องตรวจสอบด้วย L2 |
| `L1-Validated` | ผ่าน L1 และ L2 ยืนยัน |
| `L1-L2Disagreed` | L1 เห็นแต่ L2 ไม่ยืนยัน (คง candidate ไว้ด้วย safety net) |
| `L1-L2Unadjudicated` | L2 ไม่ให้ verdict ที่ชัดเจน |
| `L1-Negated` | ถูกกรองโดย negation detection |
| `L1-Filtered` | ถูกกรองโดยกฎอื่น ๆ |

**ตารางที่ ช.11: Operational Review Status**

| Status | ความหมาย | การใช้งาน |
|:---|:---|:---|
| `confirmed` | ยืนยันแล้ว — ใช้ได้ทันที | แสดงผลโดยตรง |
| `needs_review` | ต้องทบทวน — มีความกำกวม | ส่งให้ผู้เชี่ยวชาญตรวจสอบ |
| `verify_documents` | ต้องตรวจสอบเอกสาร — มีปัญหาร้ายแรง | ยืนยันด้วยเอกสารประกอบ |
| `filtered` | ถูกกรองออก — ไม่ใช่ปัญหาจริง | ไม่แสดงผล |

---

## สรุปภาคผนวก

ภาคผนวกนี้รวบรวมข้อมูลเสริมที่สนับสนุนเนื้อหาหลักในบทที่ 1–5 ครอบคลุม:

### สรุปเนื้อหาแต่ละภาคผนวก

**ภาคผนวก ก: แผนภาพและสูตรทางเทคนิค**
- สถาปัตยกรรม H2L ทั้งระบบ
- กลไก L1 Context-Aware Detection และ L2 Semantic Validation
- สูตร H2L Scoring พร้อม 5 features
- Context Multiplier และ Polarity Gates
- ตัวอย่างการคำนวณจริง

**ภาคผนวก ข: Taxonomy ฉบับสมบูรณ์**
- โครงสร้าง 34 categories, 202 codes
- รายละเอียดรหัสแต่ละกลุ่ม
- Keywords และ severity
- การกระจายของรหัสในชุดข้อมูล
- รหัสที่พบบ่อยสุด Top 20

**ภาคผนวก ค: ชุดข้อมูลและการประเมินผล**
- ลักษณะชุดข้อมูล 226 เคส (train 125, test 101)
- การแบ่ง train-test split แบบ family-level
- ประเภทเคส augmented 134 เคส
- คลังเอกสาร 896 chunks จาก 14 ฉบับ
- Automated corpus qrels และข้อจำกัด circularity

**ภาคผนวก ง: ผลการทดลองเพิ่มเติม**
- ผลการตรวจจับรายเคส (detection_snapshot)
- ผล retrieval รายเคส (retrieval_qrels_cases)
- ผล polarity gate รายเคส
- การเปรียบเทียบโมเดล L2 (Typhoon 8B vs. Gemma 4B)
- Win/Tie/Loss analysis

**ภาคผนวก จ: การทำซ้ำผลการวิจัย**
- สภาพแวดล้อมและการติดตั้ง
- คำสั่งสร้างตารางแต่ละตาราง
- Checksums สำหรับไฟล์สำคัญ
- ข้อจำกัดด้านการทำซ้ำ
- คำสั่งตรวจสอบความถูกต้อง

**ภาคผนวก ฉ: การประเมินโดยผู้เชี่ยวชาญ**
- โปรโตคอลการประเมิน 100 คู่ + 5 คู่ซ้ำ
- Inter-annotator agreement (Fleiss' κ = 0.5089)
- การกระจายของ consensus labels
- การเปรียบเทียบกับ keyword judge (κ = 0.0037)
- ตัวอย่างความแตกต่างของการตัดสิน

**ภาคผนวก ช: รายการอักษรย่อและสัญลักษณ์**
- อักษรย่อทางเทคนิค (H2L, RAG, BM25, RRF, ...)
- อักษรย่อด้านการประเมินผล (nDCG, MAP, MRR, ...)
- อักษรย่อด้าน detection และ safety (L1, L2, NDR, FPR, ...)
- สัญลักษณ์ทางคณิตศาสตร์
- คำศัพท์เฉพาะทาง
- รหัสสถานะและ flags

---

### จุดเชื่อมโยงกับเนื้อหาหลัก

**การอ้างอิงภาคผนวกในบทหลัก**:

| บท | หัวข้อ | ภาคผนวกที่เกี่ยวข้อง |
|:---|:---|:---|
| บทที่ 1 | ขอบเขตการวิจัย | ข (Taxonomy), ค (Dataset) |
| บทที่ 2 | ทฤษฎีและงานวิจัยที่เกี่ยวข้อง | ก (Architecture), ช (Abbreviations) |
| บทที่ 3 | วิธีดำเนินการวิจัย | ก (Diagrams), ข (Taxonomy), ค (Dataset) |
| บทที่ 4 | ผลการทดลอง | ง (Supplementary Results), จ (Reproducibility), ฉ (Human Judgment) |
| บทที่ 5 | สรุปและอภิปราย | ทุกภาคผนวก |

**ข้อมูลที่ตรวจสอบย้อนกลับได้**:
- ทุกตารางและแผนภาพระบุแหล่งที่มา (file path)
- ทุก artifact มี SHA-256 checksum
- ทุกคำสั่งมีวิธีการทำซ้ำ
- ทุกสูตรมีตัวอย่างการคำนวณ

---

## เอกสารอ้างอิงประจำภาคผนวก

Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. In *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 758–759). https://doi.org/10.1145/1571941.1572114

Gao, L., Ma, X., Lin, J., & Callan, J. (2022). Precise zero-shot dense retrieval without relevance labels. *arXiv preprint arXiv:2212.10496*.

Karpukhin, V., Oguz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., & Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP)* (pp. 6769–6781). https://doi.org/10.18653/v1/2020.emnlp-main.550

Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159–174. https://doi.org/10.2307/2529310

Nogueira, R., & Cho, K. (2019). Passage re-ranking with BERT. *arXiv preprint arXiv:1901.04085*.

Pipatanakul, K., Pora, P., Siripornpibul, P., Suwannagate, S., & Chuangsuwanich, E. (2024). Typhoon: Thai large language models. *arXiv preprint arXiv:2412.13702*.

Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. https://doi.org/10.1561/1500000019

World Health Organization. (2019). *International statistical classification of diseases and related health problems (11th ed.)*. World Health Organization. https://icd.who.int/

Xiao, S., Liu, Z., Zhang, P., & Muennighoff, N. (2024). C-Pack: Packaged resources to advance general Chinese embedding. *arXiv preprint arXiv:2309.07597*.

---

**สิ้นสุดภาคผนวก**

