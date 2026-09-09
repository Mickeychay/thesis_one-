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

---

## 3.2 วิธีดำเนินการวิจัย

การวิจัยนี้แบ่งเป็น **6 ขั้นตอนหลัก**:

### ขั้นตอนที่ 1: การเตรียมข้อมูลและสร้าง Knowledge Base

**วัตถุประสงค์**: สร้างฐานเอกสารที่พร้อมค้นหาและฐานความรู้รหัสปัญหา

**กิจกรรม**:
1. รวบรวมเอกสารจากแหล่งข้อมูลที่เชื่อถือได้ (WHO, กระทรวงสาธารณสุข, วิชาการ)
2. ทำความสะอาดข้อความ (ลบตัวอักษรพิเศษ, normalize spaces)
3. แบ่ง chunk (400-600 คำต่อ chunk, overlap 50 คำ)
4. สร้างดัชนี BM25 และ embeddings
5. ออกแบบ taxonomy 34 กลุ่มปัญหา, 202 รหัสย่อย

**ผลลัพธ์**:
- เอกสารต้นทาง 14 ฉบับ (คู่มือปฏิบัติงาน 3 ฉบับหลัก และกฎหมาย/ระเบียบ 11 ฉบับ) แตกเป็น 896 chunks พร้อมค้นหา
- Taxonomy พร้อม keywords และกฎเชิงบริบท

### ขั้นตอนที่ 2: พัฒนา L1 Context-Aware Detection

**วัตถุประสงค์**: สร้างกลไกตรวจจับปัญหาเบื้องต้นที่เข้าใจบริบท

**กิจกรรม**:
1. กำหนด keywords สำหรับแต่ละรหัส (3-10 keywords/รหัส)
2. สร้างกฎ actor/context validation
3. ออกแบบสูตรคำนวณ confidence
4. ทดสอบกับ case จริง 50 เคส

**ตัวอย่างกฎ**:
```python
# Actor cue: ใครเป็นผู้มีปัญหา?
actor_patterns = {
    "บิดา", "พ่อ", "สามี": "male_adult",
    "แม่", "ภริยา": "female_adult",
    "ลูก", "เด็ก": "child"
}

# Context validation
if "ดื่มสุรา" in text:
    if any(actor in nearby_text for actor in actor_patterns):
        context_valid = True
        confidence = 0.95
    else:
        context_valid = False  # ไม่ชัดว่าใครดื่ม
        confidence = 0.30
```

**ผลลัพธ์**:
- L1 detector ที่จับ keyword + validate context
- Confidence score 0.05–0.95

### ขั้นตอนที่ 3: พัฒนา L2 Semantic Validation

**วัตถุประสงค์**: ตรวจสอบกรณีที่ L1 ไม่แน่ใจด้วย LLM

**กิจกรรม**:
1. เลือก LLM เฉพาะทางภาษาไทย (Typhoon 2 8B Instruct และ Gemma 3 4B, 8192 context)
2. ออกแบบ prompt สำหรับ validation
3. สร้าง JSON schema สำหรับ output
4. ทดสอบกับ 30 เคสที่ L1 confidence < 0.80

**Validation Logic**:
```
L1 candidate → confidence < 0.80?
    ↓ Yes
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
- L2 validator ที่แก้ความกำกวมได้
- Implicit problem discovery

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
Query Expansion: "ครอบครัว เศรษฐกิจ ความรุนแรง"
    ↓
    ├─→ BM25 → Top 100
    ├─→ Dense → Top 100
    └─→ HyDE → Top 100
    ↓
RRF Fusion → Top 100 merged
    ↓
Rerank → Top 15
```

**ผลลัพธ์**:
- 4 baselines: BM25, Dense, HyDE, Hybrid
- Top-15 documents สำหรับแต่ละ query

### ขั้นตอนที่ 5: พัฒนา H2L Scoring + Polarity Gates

**วัตถุประสงค์**: ปรับคะแนนเอกสารด้วย problem features และกรองประโยคปฏิเสธ

**H2L Scoring Formula** (ดูรายละเอียดในหัวข้อ 3.9):

$$S_{final} = S_{rerank} \times \exp\left(\alpha_{eff} \cdot \overline{w_i \Phi_i}\right) \times P(rel \mid profile)$$

เป็นสูตรแบบ **log-linear** โดย $\Phi_i$ รวมฟีเจอร์ 5 ตัวแบบถ่วงน้ำหนัก คือ detection confidence (0.35), semantic match (0.30), Bayesian prior (0.15), IDF specificity (0.10) และ polarity gate (0.10)

**Polarity Gate** — เป็นการคูณสามมิติ ไม่ใช่การเลือกค่าจากตาราง:

$$G_{polarity} = G_{neg} \times G_{len} \times G_{sub}$$

| มิติ | สูตรที่ใช้จริง | พารามิเตอร์ |
|:---|:---|:---|
| $G_{neg}$ (การปฏิเสธ) | $1 - \lambda_{neg} \cdot \text{neg\_score}(p, q)$ | `NEG_LAMBDA` = 0.6 |
| $G_{len}$ (ความยาว) | $\min\left(1,\ \log_{10}\!\left(\frac{L}{10} + 1\right) + 0.5\right)$ โดย $L$ = จำนวนอักขระ | — |
| $G_{sub}$ (ประธาน) | ลดค่าเมื่อปัญหาเป็นของบุคคลอื่นหรือมาจากการบอกเล่า | `SUB_LAMBDA` = 0.85, `SUB_REPORTED_LAMBDA` = 0.7 |

ขอบเขตการมองหาคำปฏิเสธเป็นแบบปรับตามความยาวประโยค (`ADAPTIVE_WINDOW_MODE = 'balanced'`) โดยมีค่าคงที่สำรอง `NEG_WINDOW_CHARS` = 30 อักขระ

> ⚠️ **แก้ไข (9 กันยายน 2569)**: ฉบับก่อนหน้าระบุสูตรแบบบวก `baseline_score × (1 + problem_boost + severity_weight + specificity_bonus + temporal_factor) × polarity_penalty` และตาราง `polarity_penalty` แบบ 4 ระดับ (0.30 / 0.50 / 0.70 / 1.00) **ทั้งสองอย่างไม่มีอยู่ในระบบที่ใช้สร้างผลในบทที่ 4** — ค้นทั้งคลังโค้ดไม่พบชื่อพจน์เหล่านั้นเลย และ polarity gate ที่ใช้จริงเป็นค่าต่อเนื่องจากการคูณสามมิติ ไม่ใช่การเลือกค่าคงที่ตามเงื่อนไข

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
7. ผู้เชี่ยวชาญประเมิน 30 เคส

**ผลลัพธ์**:
- ตาราง paired comparison
- สถิติ Wilcoxon signed-rank test
- Cohen's kappa สำหรับ inter-rater reliability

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
    B --> C{confidence >= 0.80?}
    C -->|Yes| D[Accepted]
    C -->|No| E[L2 Validation]
    E --> F{L2 valid?}
    F -->|Yes| D
    F -->|No| G[Filtered]
    D --> H[Problem Set]
    H --> I[Query Expansion]
    I --> J[Dual-Path Retrieval]
    J --> K[RRF Fusion]
    K --> L[H2L Scoring]
    L --> M[Polarity Gate]
    M --> N[Top-K Results]
```

### 3.3.2 Data Flow ตัวอย่าง

**Input:**
```
"บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว 
 แม่ไม่มีเงินจ่ายค่าเช่าบ้าน"
```

**Step 1: L1 Detection**
```
พบ keywords:
  - "ดื่มสุรา" → 1601 (การใช้แอลกอฮอล์)
  - "ทำร้าย" → T74 (ความรุนแรง)
  - "ไม่มีเงิน" → 1001 (ปัญหาเศรษฐกิจ)

Context validation:
  - 1601: "บิดาเลี้ยง" ดื่ม → actor ชัดเจน → conf=0.95 ✓
  - T74: "บิดาเลี้ยง" ทำร้าย "ครอบครัว" → conf=0.90 ✓
  - 1001: "แม่" ไม่มีเงิน → conf=0.85 ✓

L1 Output: [1601, T74, 1001] ทั้งหมด confidence >= 0.80
```

**Step 2: L2 Validation**
```
ข้าม (เพราะ L1 confidence สูงหมดแล้ว)
```

**Step 3: Query Expansion**
```
Original: "ปัญหาครอบครัว"
Expanded: "ครอบครัว แอลกอฮอล์ สุรา ความรุนแรง ทำร้าย 
           เศรษฐกิจ เงิน หนี้สิน"
```

**Step 4: Retrieval**
```
BM25 Top-5:
  1. "การดูแลผู้ติดสุรา" (8.2)
  2. "ผลกระทบของแอลกอฮอล์ต่อครอบครัว" (7.5)
  3. "ความรุนแรงในครอบครัว" (6.8)
  ...

Dense Top-5:
  1. "ผลกระทบของแอลกอฮอล์ต่อครอบครัว" (0.89)
  2. "การป้องกันความรุนแรง" (0.85)
  ...

RRF merged Top-5:
  1. "ผลกระทบของแอลกอฮอล์ต่อครอบครัว"
  2. "การดูแลผู้ติดสุรา"
  3. "ความรุนแรงในครอบครัว"
  ...
```

**Step 5: H2L Scoring**
```
Doc: "ผลกระทบของแอลกอฮอล์ต่อครอบครัว"
  - Baseline (RRF): 0.0325
  - Problem boost: +0.15 (เกี่ยวข้อง 1601, T74)
  - Severity: +0.08 (T74 มี severity สูง)
  - Specificity: +0.05 (เนื้อหาตรงกับ 1601)
  - Temporal: +0.02 (เอกสารใหม่)
  - H2L score: 0.0325 × 1.30 = 0.0423

Polarity check:
  - ไม่มีคำปฏิเสธ → penalty = 1.00
  - Final: 0.0423 × 1.00 = 0.0423
```

**Output:**
```
Top-3 Documents:
  1. "ผลกระทบของแอลกอฮอล์ต่อครอบครัว" (H2L: 0.0423)
  2. "การดูแลผู้ติดสุรา" (H2L: 0.0398)
  3. "การจัดการปัญหาหนี้สิน" (H2L: 0.0356)
```

### 3.3.3 Model Logic Tree

**ภาพที่ 3.2: ต้นไม้การตัดสินใจของ H2L**

```mermaid
flowchart TD
    A[Case Text] --> B[Context Cues Check]
    B --> C{พบ keyword?}
    C -->|ไม่| Z[No Problem]
    C -->|ใช่| D[Context Validation]
    D --> E{context_valid && conf >= 0.80?}
    E -->|ใช่| F[Accepted by L1]
    E -->|ไม่| G[L1-NeedsValidation]
    G --> H{use_l2 && ambiguous?}
    H -->|ไม่| I[Keep/Filter by threshold]
    H -->|ใช่| J[L2 Validation]
    J --> K{L2 valid?}
    K -->|valid| L[Keep + adjust conf]
    K -->|invalid| M{high severity?}
    M -->|ใช่| N[Safety Net Keep]
    M -->|ไม่| O[Filtered Out]
    F --> P[Problem Set]
    I --> P
    L --> P
    N --> P
    P --> Q[Retrieval]
    Q --> R[H2L Scoring]
    R --> S[Polarity Gates]
    S --> T[Top-K Results]
```

**อธิบาย Decision Points:**

1. **พบ keyword?** — มีคำใน keyword list หรือไม่
2. **context_valid && conf >= 0.80?** — บริบทถูกต้องและความเชื่อมั่นสูงพอ
3. **use_l2 && ambiguous?** — เปิดใช้ L2 และมีความกำกวม
4. **L2 valid?** — L2 ยืนยันว่าเป็นปัญหาจริง
5. **high severity?** — ปัญหารุนแรง (ต้องระวังไว้ก่อน)

---

## 3.4 การเตรียมข้อมูลเอกสารและการสร้างฐานข้อมูล

### 3.4.1 แหล่งข้อมูลเอกสาร

**ตารางที่ 3.2: แหล่งที่มาของเอกสาร**

| แหล่งข้อมูล | จำนวน | ประเภท | ตัวอย่าง |
|:---|---:|:---|:---|
| WHO Guidelines | 45 | คู่มือนโยบาย | ICD-11, Mental Health Action Plan |
| กระทรวงสาธารณสุข | 120 | แนวทางปฏิบัติ | คู่มือนักสังคมสงเคราะห์ |
| วารสารวิชาการ | 180 | บทความวิจัย | Social Work Journal, BMJ |
| เอกสารฝึกอบรม | 85 | สื่อการเรียนรู้ | เอกสารอบรมนักสังคมสงเคราะห์ |
| คู่มือการวินิจฉัย | 70 | เอกสารอ้างอิง | DSM-5, ICD-10 |
| **รวม** | **500** | | |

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

**พารามิเตอร์**:
- **Chunk size**: 400–600 คำ
- **Overlap**: 50 คำ
- **Boundary**: แบ่งที่ขอบย่อหน้า (ไม่ตัดกลางประโยค)

**ตัวอย่าง**:

```
เอกสาร: "การดูแลผู้ติดสุรา" (1500 คำ)

Chunk 1: คำที่ 1–500
  "... การตรวจประเมินเบื้องต้น
   ควรดูที่ประวัติการดื่ม..."

Chunk 2: คำที่ 451–950 (overlap 50 คำ)
  "... ควรดูที่ประวัติการดื่ม     ← overlap
   ขั้นตอนการบำบัด..."

Chunk 3: คำที่ 901–1400
  "... ขั้นตอนการบำบัด           ← overlap
   การติดตามผล..."

Chunk 4: คำที่ 1351–1500
  "... การติดตามผล              ← overlap
   บทสรุป..."
```

**เหตุผลของ overlap**:
- ป้องกันข้อมูลถูกตัดครึ่ง
- เมื่อค้นหาคำที่อยู่บริเวณขอบ chunk จะได้ทั้งบริบทข้างหน้าและข้างหลัง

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

> **ที่มา**: นับจาก [`data/vector_db_lancedb/metadata.json`](../../data/vector_db_lancedb/metadata.json) (896 รายการ, ฟิลด์ `word_count` และ `source_document`) โดย backend ที่ใช้จริงกำหนดไว้ที่ `VECTOR_BACKEND=lancedb` ใน [`h2l/config.py:87`](../../h2l/config.py#L87)

---

## 3.5 การออกแบบฐานความรู้รหัสปัญหา (Problem Taxonomy)

### 3.5.1 โครงสร้าง Taxonomy

ระบบใช้ **34 กลุ่มปัญหาหลัก** และ **202 รหัสย่อย** ดัดแปลงจาก ICD-10/11:

**ตารางที่ 3.3: ตัวอย่างโครงสร้าง Taxonomy**

| กลุ่มหลัก | รหัสย่อย | ชื่อปัญหา | Severity | Keywords (ตัวอย่าง) |
|:---|:---|:---|:---|:---|
| **01: สุขภาพกาย** |
| | 0101 | ความพิการทางร่างกาย | 4 | "พิการ", "ทุพพลภาพ", "ขาขาด" |
| | 0102 | โรคเรื้อรัง | 3 | "เบาหวาน", "ความดันสูง", "หัวใจ" |
| **02: สุขภาพจิต** |
| | 0201 | ซึมเศร้า | 5 | "เบื่อชีวิต", "หมดหวัง", "ซึมเศร้า" |
| | 0202 | วิตกกังวล | 3 | "กังวล", "หวาดกลัว", "ตื่นตระหนก" |
| **10: ปัญหาเศรษฐกิจ** |
| | 1001 | ปัญหาทางเศรษฐกิจ | 4 | "ไม่มีเงิน", "จน", "ค่าครองชีพ" |
| | 1002 | มีหนี้สิน | 4 | "หนี้สิน", "เป็นหนี้", "ติดหนี้" |
| **16: สารเสพติด** |
| | 1601 | การใช้แอลกอฮอล์ | 5 | "ดื่มสุรา", "แอลกอฮอล์", "เมา" |
| | 1602 | ยาเสพติดอื่น | 5 | "ยาบ้า", "กัญชา", "ยาเสพติด" |
| **T74: ความรุนแรง** |
| | T74.0 | ทารุณกรรมเด็ก | 5 | "ทำร้ายเด็ก", "ทุบตี", "ล่วงละเมิด" |
| | T74.1 | ความรุนแรงในครอบครัว | 5 | "ทำร้าย", "ทุบตี", "ฟาด", "เตะ" |

**Severity Scale**: 1 (ต่ำ) → 5 (สูงสุด, ต้องแทรกแซงทันที)

### 3.5.2 Keywords และ Context Rules

**ตัวอย่าง: 1601 การใช้แอลกอฮอล์**

```python
{
  "code": "1601",
  "name": "การใช้แอลกอฮอล์",
  "severity": 5,
  "keywords": [
    "ดื่มสุรา",
    "แอลกอฮอล์",
    "เมาสุรา",
    "ติดเหล้า",
    "เหล้า",
    "เบียร์"
  ],
  "actor_cues": [
    "บิดา", "พ่อ", "สามี", "แม่", "ภริยา"
  ],
  "context_validation": {
    "require_actor": true,     # ต้องมีผู้กระทำชัดเจน
    "negation_sensitive": true # ระวังคำปฏิเสธ
  }
}
```

**Context Validation Logic**:
```python
if "ดื่มสุรา" in sentence:
    # หา actor
    actors = find_actors(sentence, actor_cues)
    
    if actors:
        confidence = 0.95  # มี actor ชัดเจน
    else:
        confidence = 0.30  # ไม่ชัดเจน → ต้องให้ L2 ตรวจสอบ
    
    # เช็คคำปฏิเสธ
    if has_negation(sentence):
        confidence *= 0.30  # ลดความเชื่อมั่นลงมาก
```

---

## 3.6 กลไกการตรวจจับปัญหาระดับ L1

L1 Detection ทำงาน 3 ขั้นตอน:
1. **Keyword Matching**: จับคำสำคัญ
2. **Context Validation**: ตรวจสอบบริบท
3. **Confidence Scoring**: คำนวณความเชื่อมั่น

### 3.6.1 Keyword Matching

**อัลกอริทึม**:
```python
def detect_keywords(text, taxonomy):
    candidates = []
    
    for problem_code in taxonomy:
        keywords = taxonomy[problem_code]['keywords']
        
        for keyword in keywords:
            if keyword in text:
                # พบ keyword
                candidates.append({
                    'code': problem_code,
                    'keyword': keyword,
                    'position': text.index(keyword)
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

**Negation Detection**:
```python
NEGATION_WORDS = [
    "ไม่", "ไม่ได้", "ไม่เคย", "ไม่มี",
    "ปฏิเสธ", "ยืนยันว่าไม่", "บอกว่าไม่"
]

def has_negation(sentence, keyword_pos, window=5):
    """เช็คว่ามีคำปฏิเสธใกล้ keyword หรือไม่"""
    words = sentence.split()
    keyword_idx = keyword_pos // len(sentence) * len(words)  # ประมาณ
    
    # เช็ค 5 คำข้างหน้า keyword
    before_window = words[max(0, keyword_idx-window):keyword_idx]
    
    for word in before_window:
        if word in NEGATION_WORDS:
            return True
    
    return False
```

**ตัวอย่าง**:
```
Sentence 1: "บิดาดื่มสุรา"
  has_negation() → False
  → ปกติ

Sentence 2: "บิดาไม่ได้ดื่มสุรา"
              ^^^^^^ (2 คำก่อน "ดื่มสุรา")
  has_negation() → True
  → confidence ลดลง
```

### 3.6.3 Confidence Scoring

**สูตรการคำนวณ**:

$$\text{confidence} = \text{base} + \text{match\_bonus} + \text{coverage} + \text{specificity} + \text{phrase} + \text{repetition}$$

**องค์ประกอบ**:

1. **Base confidence**: 0.50 (เริ่มต้น)

2. **Match count bonus**: จำนวน keywords ที่พบ
   ```python
   match_bonus = min(0.10 * match_count, 0.20)
   # พบ 1 keyword → +0.10
   # พบ 2+ keywords → +0.20 (สูงสุด)
   ```

3. **Coverage score**: สัดส่วน keywords ที่พบ
   ```python
   coverage = 0.15 * (matched / total_keywords)
   # พบ 3/10 keywords → 0.15 × 0.30 = 0.045
   ```

4. **Specificity bonus**: keyword เฉพาะเจาะจง
   ```python
   if keyword in high_specificity_list:
       specificity += 0.10
   # "คิดสั้น" → เฉพาะเจาะจงกว่า "เครียด"
   ```

5. **Phrase match bonus**: พบวลีสมบูรณ์
   ```python
   if full_phrase_matched:
       phrase_bonus = 0.10
   # "ทำร้ายตัวเอง" ทั้งวลี → +0.10
   ```

6. **Repetition score**: keyword ซ้ำ
   ```python
   repetition = min(0.05 * (count - 1), 0.10)
   # พบ "สุรา" 3 ครั้ง → 0.05 × 2 = 0.10
   ```

**Context Multiplier**:
```python
conf_mult = 1.00  # เริ่มต้น

if not context_valid:
    conf_mult *= 0.30   # บริบทไม่ถูกต้อง
if has_negation:
    conf_mult *= 0.30   # มีคำปฏิเสธ
if too_short:
    conf_mult *= 0.50   # ประโยคสั้นเกิน

final_confidence = raw_confidence * conf_mult
final_confidence = max(0.05, min(0.95, final_confidence))  # clamp
```

**ตัวอย่างการคำนวณ**:

**Case 1: บริบทชัดเจน**
```
Text: "บิดาเลี้ยงดื่มสุรา ติดเหล้า เมาบ่อย"

Calculation:
  base = 0.50
  match_count = 3 ("ดื่มสุรา", "ติดเหล้า", "เมา") → +0.20
  coverage = 3/6 keywords → 0.15 × 0.50 = +0.075
  specificity = "ติดเหล้า" specific → +0.10
  phrase = "ดื่มสุรา" complete → +0.10
  repetition = 0 (ไม่ซ้ำ)
  
  raw = 0.50 + 0.20 + 0.075 + 0.10 + 0.10 = 0.975

Context:
  มี "บิดาเลี้ยง" → context_valid = True
  ไม่มีคำปฏิเสธ
  conf_mult = 1.00

final = 0.975 × 1.00 = 0.95 (clamped)
```

**Case 2: มีคำปฏิเสธ**
```
Text: "บิดาไม่ได้ดื่มสุรา"

Calculation:
  base = 0.50
  match_count = 1 → +0.10
  coverage = 1/6 → 0.15 × 0.167 = +0.025
  ...
  raw = 0.60

Context:
  มี "บิดา" → context_valid = True
  มี "ไม่ได้" → has_negation = True
  conf_mult = 1.00 × 0.30 = 0.30

final = 0.60 × 0.30 = 0.18 (ต่ำมาก)
```

**Case 3: ไม่มี actor**
```
Text: "ดื่มสุรา"

Calculation:
  raw = 0.60

Context:
  ไม่มี actor cue → context_valid = False
  conf_mult = 0.30

final = 0.60 × 0.30 = 0.18 (ต่ำ → ต้องให้ L2 ช่วย)
```

### 3.6.4 L1 Detection Levels

L1 แบ่ง candidates เป็น 3 levels:

| Level | Confidence | ความหมาย | การจัดการ |
|:---|---:|:---|:---|
| **L1-Validated** | >= 0.80 | มั่นใจสูง | ใช้เลย ไม่ต้องให้ L2 ตรวจ |
| **L1-NeedsValidation** | 0.30–0.79 | ไม่แน่ใจ | ส่งให้ L2 ตรวจสอบ |
| **L1-Rejected** | < 0.30 | มั่นใจต่ำมาก | ทิ้งเลย |

**ตัวอย่าง**:
```
Case: "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว 
       แม่บอกว่าลูกไม่ได้ทำร้ายตัวเอง แต่มีรอยบาดแผล"

L1 Detection:
  1601 (แอลกอฮอล์): conf=0.95 → L1-Validated ✓
  T74 (ความรุนแรง): conf=0.90 → L1-Validated ✓
  0201 (self-harm): conf=0.25 → L1-Rejected ✗
       (เพราะมี "ไม่ได้" + "แม่บอกว่า" = ความเชื่อมั่นต่ำ)
       
แต่ถ้ามี L2:
  0201 จะถูกส่งให้ L2 ตรวจสอบ
  L2 อ่านว่า "แม่ปฏิเสธ แต่มีรอยบาดแผล" = ขัดแย้ง
  L2 อาจยืนยันว่ามีปัญหา self-harm จริง
```

---

## 3.7 กลไก L2 Validation และ Implicit Problem Detection

L2 ใช้ Open-Source Local LLM ที่เชี่ยวชาญภาษาไทย (SCB 10X Typhoon 2 8B Instruct หรือ Typhoon 2.1 Gemma 3 4B) ตรวจสอบ 2 กรณี:
1. **Validation**: ตรวจสอบ candidates ที่ L1 ไม่แน่ใจ
2. **Discovery**: หาปัญหาแฝงที่ L1 พลาด

### 3.7.1 เมื่อไหร่ที่เรียก L2

**เงื่อนไข**:
```python
def should_call_l2(candidate):
    # กรณีที่ 1: confidence ต่ำ
    if candidate.confidence < 0.80:
        return True
    
    # กรณีที่ 2: มี conflict
    if has_negation(candidate) and has_counter_evidence(candidate):
        return True
    
    # กรณีที่ 3: ปัญหารุนแรงแต่ไม่แน่ใจ
    if candidate.severity >= 4 and candidate.confidence < 0.90:
        return True
    
    return False
```

**ตัวอย่าง**:
```
Candidates จาก L1:
  [1] 1601 (แอลกอฮอล์): conf=0.95, severity=4 → ไม่ต้อง L2 ✓
  [2] T74 (ความรุนแรง): conf=0.90, severity=4 → ไม่ต้อง L2 ✓
  [3] 0201 (พฤติกรรมไม่เหมาะสม): conf=0.35, severity=3 → ต้อง L2 ✓ (conf ต่ำ)
  [4] 1602 (สารเสพติด): conf=0.75, severity=4 → ต้อง L2 ✓ (รุนแรง+ไม่แน่ใจ)
```

### 3.7.2 L2 Prompt Design

**Validation Prompt**:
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
3. หลักฐานอะไรสนับสนุนการวินิจฉัยนี้?

ตอบเป็น JSON:
{
  "validated_codes": [
    {
      "code": "...",
      "is_valid": true/false,
      "confidence": 0.0-1.0,
      "actor": "...",
      "reasoning": "...",
      "evidence": ["...", "..."]
    }
  ]
}
```

**Discovery Prompt** (สำหรับหาปัญหาแฝง):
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

### 3.7.3 ตัวอย่าง L2 Validation

**Input:**
```
Case: "แม่บอกว่าลูกชายไม่ได้ทำร้ายตัวเอง 
       แต่พบว่ามีรอยบาดแผลที่แขน"

L1 Candidate:
  - 0201 (self-harm): confidence=0.35
    ต่ำเพราะมี "ไม่ได้"
```

**L2 Analysis:**
```json
{
  "validated_codes": [
    {
      "code": "0201",
      "is_valid": true,
      "confidence": 0.85,
      "actor": "ลูกชาย",
      "reasoning": "แม่ปฏิเสธว่าลูกทำร้ายตัวเอง แต่มีหลักฐานกายภาพ
                    'รอยบาดแผลที่แขน' ที่ขัดแย้งกับคำปฏิเสธ 
                    การปฏิเสธอาจเป็นกลไกป้องกันของครอบครัว",
      "evidence": [
        "มีรอยบาดแผลที่แขน",
        "แม่ปฏิเสธอย่างไม่สอดคล้องกับหลักฐาน"
      ]
    }
  ]
}
```

**Result:**
```
L1: confidence = 0.35 (ต่ำ)
L2: confidence = 0.85 (สูง) → ยืนยันว่ามีปัญหาจริง

Final: 0201 (self-harm) ถูก validated โดย L2
```

### 3.7.4 Implicit Problem Discovery

**Input:**
```
Case: "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว
       ลูกชายอายุ 10 ขวบขาดเรียนบ่อย"

L1 Detection:
  - 1601 (แอลกอฮอล์): conf=0.95
  - T74 (ความรุนแรง): conf=0.90
```

**L2 Discovery:**
```json
{
  "implicit_problems": [
    {
      "code": "0801",
      "name": "ปัญหาการศึกษา",
      "confidence": 0.75,
      "reasoning": "ลูกขาดเรียนบ่อย อาจเป็นผลจากสถานการณ์ความรุนแรงที่บ้าน
                    เด็กอาจกลัวหรือมีภาวะจิตใจที่ไม่พร้อมเรียน",
      "affected_person": "ลูกชาย"
    },
    {
      "code": "0201",
      "name": "ปัญหาสุขภาพจิตของเด็ก",
      "confidence": 0.65,
      "reasoning": "การเห็นความรุนแรงในครอบครัวส่งผลต่อสุขภาพจิตเด็ก
                    อาจมีอาการวิตกกังวล กลัว หรือซึมเศร้าแฝง",
      "affected_person": "ลูกชาย"
    }
  ]
}
```

**Result:**
```
Final Problem Set:
  [1] 1601 (แอลกอฮอล์) — L1 validated
  [2] T74 (ความรุนแรง) — L1 validated
  [3] 0801 (ปัญหาการศึกษา) — L2 discovered
  [4] 0201 (สุขภาพจิตเด็ก) — L2 discovered
```

### 3.7.5 Safety Net Mechanism

สำหรับปัญหารุนแรง (severity >= 4) ถ้า L2 reject แต่บริบทเดิมดูน่าเชื่อถือ 
ระบบจะ "เก็บไว้" เพื่อความปลอดภัย:

```python
def safety_net(candidate, l2_verdict):
    if candidate.severity >= 4:  # ปัญหารุนแรง
        if not l2_verdict.is_valid:  # L2 reject
            if candidate.l1_confidence >= 0.70:  # แต่ L1 มั่นใจพอสมควร
                # Keep ไว้ด้วย confidence ลดลง
                return {
                    'keep': True,
                    'confidence': 0.60,  # ลดลงแต่ยังเก็บไว้
                    'level': 'L2-SafetyNet'
                }
    return {'keep': False}
```

**ตัวอย่าง**:
```
Case: "บิดาเลี้ยงทำร้ายลูก"

L1: T74 (ความรุนแรง), conf=0.75 → ส่ง L2
L2: "ไม่มีหลักฐานชัดเจน" → reject

Safety Net:
  - severity = 5 (สูงสุด)
  - L1 conf = 0.75 (พอใช้)
  → เก็บไว้ด้วย conf=0.60, level="L2-SafetyNet"
  
เหตุผล: ปัญหาความรุนแรงต่อเด็กสำคัญเกินไป
        ถ้าพลาดอาจเสี่ยงอันตราย
        ดีกว่าให้ผู้เชี่ยวชาญตรวจสอบเอง
```

---

## 3.8 Retrieval Pipeline และการจัดอันดับเอกสาร

### 3.8.1 Query Expansion

**Input**: Original query + Detected problems

**Process**:
```python
def expand_query(original_query, detected_problems):
    # เริ่มจาก original
    expanded_terms = [original_query]
    
    # เพิ่มชื่อปัญหา
    for problem in detected_problems:
        expanded_terms.append(problem.name)
    
    # เพิ่ม keywords
    for problem in detected_problems:
        expanded_terms.extend(problem.keywords[:3])  # top 3
    
    # เพิ่ม synonyms
    for problem in detected_problems:
        expanded_terms.extend(problem.synonyms)
    
    # รวมเป็น query string
    expanded_query = ' '.join(set(expanded_terms))
    return expanded_query
```

**ตัวอย่าง**:
```
Original: "ปัญหาครอบครัว"

Detected Problems:
  - 1601 (การใช้แอลกอฮอล์)
  - T74 (ความรุนแรงในครอบครัว)
  - 1001 (ปัญหาเศรษฐกิจ)

Expanded:
"ปัญหาครอบครัว การใช้แอลกอฮอล์ แอลกอฮอล์ ดื่มสุรา ติดเหล้า 
 ความรุนแรงในครอบครัว ทำร้าย ทุบตี ทารุณกรรม 
 ปัญหาเศรษฐกิจ เงิน หนี้สิน รายได้"
```

### 3.8.2 Dual-Path Retrieval

ระบบใช้ **2 เส้นทาง** ค้นหาพร้อมกัน:

**Path 1: Lexical (BM25)**
```python
# ThaiBM25 (rank_bm25.BM25Okapi + newmm tokenizer)
bm25_results = bm25.search(expanded_query, top_k=100)
# -> List[Tuple[doc_id, score]]
```

**Path 2: Semantic (Dense)**
```python
# Encode query แล้วค้นใน LanceDB (cosine similarity บนเวกเตอร์ที่ normalize แล้ว)
query_embedding = model.encode(expanded_query, normalize_embeddings=True)

dense_results = dense_index.search(expanded_query, top_k=100)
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
hyde_results = dense_index.search(hypo_doc, top_k=100)
```

### 3.8.3 Reciprocal Rank Fusion (RRF)

รวมผลจากหลาย retrievers:

$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + \text{rank}_r(d)}$$

เมื่อ $k = 60$ (ค่า default ที่ทำงานได้ดี)

**ตัวอย่าง**:
```
BM25 ranking:
  1. Doc A (score 8.2)
  2. Doc B (score 7.5)
  3. Doc C (score 6.8)

Dense ranking:
  1. Doc B (score 0.89)
  2. Doc D (score 0.85)
  3. Doc A (score 0.78)

RRF calculation:
  Doc A: 1/(60+1) + 1/(60+3) = 0.0164 + 0.0159 = 0.0323
  Doc B: 1/(60+2) + 1/(60+1) = 0.0161 + 0.0164 = 0.0325 ← highest
  Doc C: 1/(60+3) + 0        = 0.0159
  Doc D: 0        + 1/(60+2) = 0.0161

Final ranking: B (0.0325), A (0.0323), D (0.0161), C (0.0159)
```

**Hybrid Retrieval** = BM25 + Dense + RRF

**ผลลัพธ์**: Top-100 documents (จะถูกตัดเหลือ Top-15 ในขั้นตอน reranking)

---

## 3.9 กรอบการให้คะแนน H2L

> ⚠️ **แก้ไขสูตรที่ไม่ตรงกับระบบที่ใช้ประเมิน (9 กันยายน 2569)**
>
> หัวข้อนี้ฉบับก่อนหน้าอธิบายสูตรแบบ **additive** ที่ประกอบด้วย `problem_boost + severity_weight + specificity_bonus + temporal_factor` คูณด้วย `polarity_penalty` แบบตาราง 4 ระดับ (0.30 / 0.50 / 0.70 / 1.00) **สูตรนั้นไม่มีอยู่ในระบบที่ใช้สร้างผลในบทที่ 4** — ตรวจสอบทั้งคลังโค้ดแล้วไม่พบชื่อพจน์ใดเลยแม้แต่ครั้งเดียว (`problem_boost`, `severity_weight`, `specificity_bonus`, `temporal_factor`, `polarity_penalty` = 0 การอ้างอิงใน `h2l/`, `eval/`, `api/`) โดยเฉพาะ **`temporal_factor` ไม่มีการ implement ในรูปแบบใดเลย** จึงไม่ใช่คอมโพเนนต์ของระบบ
>
> หัวข้อนี้ได้รับการเขียนใหม่ให้ตรงกับ [`h2l/core.py`](../../h2l/core.py) ฟังก์ชัน `calculate_final_score_probabilistic()` ซึ่งเป็นสิ่งที่รันจริงในทุกตารางของบทที่ 4 ส่วนสูตรเดิมยังปรากฏในตารางที่ 4.14 ฉบับที่ถูกถอนออก (Feature Importance) ซึ่งเป็นเหตุผลหนึ่งที่ตารางนั้นตรวจสอบย้อนกลับไม่ได้

H2L scoring ปรับคะแนนจาก baseline ด้วยสูตร **log-linear** ไม่ใช่ additive:

$$S_{final} = S_{rerank} \times \exp\left(\alpha_{eff} \cdot \frac{1}{|P|}\sum_{i} w_i \cdot \Phi_i\right) \times P(rel \mid profile)$$

โดยที่ $\Phi_i$ คือการรวมฟีเจอร์ 5 ตัวแบบถ่วงน้ำหนัก (`FEATURE_MODE = 'weighted_sum'`):

| ฟีเจอร์ | สัญลักษณ์ | น้ำหนัก | ความหมาย |
|:---|:---|---:|:---|
| Detection confidence | $C(p\mid q) = P(p\mid q)^{1/T_i}$ | **0.35** | ความเชื่อมั่นจาก L1+L2 ปรับเทียบด้วย severity (Platt-inspired) |
| Semantic match | $\Omega(d\mid p) = \sigma\!\left(\frac{\text{sim}(d,p) - m}{\tau_\Omega}\right)$ | **0.30** | ความคล้ายเอกสาร-ปัญหาแบบ margin-aware |
| Bayesian prior | $P_{smoothed}(p) = \frac{sev + \mu P_{bg}}{\sum sev + \mu}$ | **0.15** | prior จาก severity ปรับเรียบแบบ Dirichlet |
| Document specificity | $\text{IDF}(p) = \log\!\left(1 + \frac{N}{1 + DF(p)}\right)$ | **0.10** | ความจำเพาะของคำในคลังเอกสาร |
| Polarity gate | $G_{neg}(p) = G_{neg} \times G_{len} \times G_{sub}$ | **0.10** | การปฏิเสธ / ความยาว / ประธานของประโยค |

และค่าประกอบอื่น:

- $w_i = 1 + \gamma \cdot \text{CoOccur}(p_i, P \setminus \{p_i\})$ — โบนัสเมื่อปัญหาปรากฏร่วมกัน
- $\alpha_{eff} = \alpha_0 \cdot (1 + \delta H_{severity}) \cdot (1 - \kappa \cdot KL_{penalty})$ — ปรับความแรงของ boost ตามเอนโทรปีของ severity และการกระจุกตัวของ prior
- $\alpha_0 = \alpha(C)$ จาก adaptive alpha ซึ่งขึ้นกับจำนวนปัญหาและ confidence เฉลี่ย

**ข้อสังเกตเชิงโครงสร้างที่สำคัญ**: ฟีเจอร์ Bayesian prior, IDF specificity, polarity gate และ KL penalty เป็นค่า **ต่อปัญหา (per-problem)** ไม่ใช่ต่อเอกสาร ในเคสหนึ่ง ๆ ค่าเหล่านี้จึงเท่ากันสำหรับทุกเอกสารใน candidate pool และมีผลเป็นการคูณคะแนนของทุกเอกสารด้วยค่าคงที่เดียวกัน **ซึ่งไม่เปลี่ยนลำดับการจัดอันดับ** ฟีเจอร์เดียวที่เป็นต่อเอกสารคือ $\Omega(d\mid p)$ ข้อนี้อธิบายผลของตารางที่ 4.12 (RQ6) โดยตรง และเป็นข้อจำกัดที่ต้องแก้ที่การออกแบบฟีเจอร์ ไม่ใช่ที่การเลือก backbone

**ค่าพารามิเตอร์ที่ประกาศไว้แต่ไม่มีผล** — ต้องระบุเพื่อไม่ให้ถูกนำไปทำ sensitivity analysis:

| พารามิเตอร์ | สถานะ |
|:---|:---|
| `L1_WEIGHT_BETA` ($\beta$ ใน $S_{detect} = \beta S_{L1} + (1-\beta) S_{L2}$) | **ไม่มีการ implement** — ไม่มีจุดใดในโค้ดอ่านค่านี้ และ $S_{L1}$ / $S_{L2}$ ไม่ได้ถูกคำนวณแยกกัน ค่า confidence มาจาก detector แบบรวมแล้ว |
| `EPSILON` | ประกาศไว้แต่ไม่มีใครอ่าน (ทุกจุดใช้ค่าคงที่ในบรรทัด) |
| `PROBLEM_RELEVANCE_WEIGHT` | ค่าตกทอดจาก V2 ไม่มีการใช้ใน V6 |
| `IDF_CORPUS_SIZE` | ค่าคงที่ 500 ไม่ได้อัปเดตขณะรันตามที่ comment เดิมระบุ และไม่มีผลต่อคะแนนเพราะ IDF อิ่มตัวที่ค่าสูงสุดใน 120 จาก 202 รหัส |

### 3.9.1 Detection Confidence: $C(p \mid q)$

**แนวคิด**: ความเชื่อมั่นจากชั้นตรวจจับถูกปรับเทียบด้วย severity ก่อนเข้าสูตร เพื่อให้ปัญหารุนแรงมีอิทธิพลชัดเจนขึ้นแม้ confidence ปานกลาง

$$C(p\mid q) = P(p\mid q)^{1/T_i}, \qquad T_i = f(\text{severity})$$

severity สูง → $T_i$ ต่ำ → ยกกำลังส่วนกลับที่มากขึ้น → ขยายค่า confidence
severity ต่ำ → $T_i$ สูง → ลดทอนค่า confidence

**ที่มาของ $P(p\mid q)$**: อ่านตรงจากฟิลด์ `confidence` ของปัญหาที่ผ่านชั้น detection มาแล้ว ([`h2l/core.py`](../../h2l/core.py) ฟังก์ชัน `calculate_detection_probability`) ซึ่งค่านี้ถูกปรับโดย L2 มาก่อนหน้า (เช่น คูณ 1.2 เมื่อ L2 ยืนยัน, คูณ 0.5 เมื่อ L2 ไม่ตอบ) รายละเอียดในบทที่ 4 หัวข้อ 4.5.2

### 3.9.2 หลักฐานประกอบ (ตัวอย่างเดิมที่ถูกถอนออก)

> ตัวอย่างการคำนวณ `problem_boost = (0.95 × 0.20) + (0.90 × 0.10)` และการให้คะแนน `relevance()` แบบบวกทีละ 0.10/0.15/0.20 ที่ปรากฏในฉบับก่อนหน้า **ไม่ตรงกับโค้ดที่รันจริง** — ฟังก์ชัน `relevance(document, problem)` ในรูปแบบนั้นไม่มีอยู่ในคลังโค้ด การคำนวณความคล้ายเอกสาร-ปัญหาที่ใช้จริงคือ $\Omega(d\mid p)$ แบบ margin-aware บน embedding (โหมด `soft`) หรือการนับคีย์เวิร์ดที่ตรง (โหมด `keyword`) ตามค่า `MATCHING_MODE` ตัวอย่างตัวเลขทั้งชุดจึงถูกถอนออกแทนที่จะแก้ เพราะการสร้างตัวอย่างขึ้นใหม่ต้องรัน embedding จริงและควรอ้างจาก artifact
>
> ผู้ที่ต้องการตรวจสอบการคำนวณรายเอกสารสามารถอ่าน breakdown ที่ระบบบันทึกไว้จริงได้จากฟิลด์ `h2l_breakdown` ที่ `_apply_h2l_scoring()` แนบไว้กับทุกผลลัพธ์ ซึ่งมีค่า `C(p|q)`, `P(d|p)`, `P(p)`, `IDF`, `G_neg`, `w_i`, `Φ_i`, `α_eff` และ `S_final` ต่อรหัสปัญหา

**การคำนวณความคล้ายเอกสาร-ปัญหาที่ใช้จริง**

โหมดการจับคู่กำหนดด้วย `MATCHING_MODE` ใน `H2LConfigV3`:

| โหมด | การคำนวณ $\Omega(d\mid p)$ | ใช้เมื่อ |
|:---|:---|:---|
| `soft` (ค่าเริ่มต้น) | $\sigma\!\left(\frac{\cos(e_d, e_p) - m}{\tau_\Omega}\right)$ บน embedding จาก `intfloat/multilingual-e5-base` | มี embedding พร้อมใช้ |
| `keyword` | สัดส่วนคีย์เวิร์ดของรหัสปัญหาที่ปรากฏในเอกสาร | ปิดการใช้ embedding (RQ3) |
| `hard` | 1.0 เมื่อพบคีย์เวิร์ดใด ๆ, 0.0 เมื่อไม่พบ | เงื่อนไขเปรียบเทียบใน RQ3 |

โดย $m$ = `MARGIN_M` (0.3) และ $\tau_\Omega$ = `MARGIN_TAU` (0.15) การใช้ sigmoid แบบ margin-aware
ทำให้เอกสารที่ความคล้ายต่ำกว่า margin ถูกกดคะแนนลงอย่างรวดเร็ว แทนที่จะลดลงเป็นเส้นตรง

### 3.9.3 ตัวอย่างการคำนวณจากการรันจริง

ค่าทุกตัวข้างล่างนี้เป็นค่าที่ระบบบันทึกไว้ในฟิลด์ `h2l_breakdown` ระหว่างการรัน ไม่ใช่ตัวเลขสมมติ
โครงสร้างที่บันทึกต่อเอกสารประกอบด้วย:

```
S_rerank        คะแนนจาก backbone ก่อนปรับ
α₀ / α_adaptive / α_eff   ความแรงของ boost (ฐาน / ปรับตามบริบท / หลังปรับเอนโทรปีและ KL)
H_severity      เอนโทรปีของ severity ในเคสนั้น
KL_penalty      การกระจุกตัวของ prior
factors[]       ต่อรหัสปัญหา: C(p|q), P(d|p), P(p), IDF, G_neg, gate_len, gate_sub, w_i, Φ_i, w·Φ
Σ(w·Φ) / mean(w·Φ) / exponent / boost
P(rel|profile)  Bayesian prior ของเคส
S_final         คะแนนสุดท้ายที่ใช้จัดอันดับ
```

ตัวอย่างที่ตรวจสอบย้อนกลับได้ของค่าเหล่านี้อยู่ในบทที่ 4 หัวข้อ 4.5.1 (ตารางที่ 4.12
คอลัมน์ "คะแนน H2L เฉลี่ย top-5") ซึ่งแสดงว่าการปิดคอมโพเนนต์แต่ละตัวเปลี่ยนคะแนนจริง
ตั้งแต่ 0.2335 ถึง 1.6840 เทียบกับ 1.4688 ของ Full V6

> **หมายเหตุ**: ฉบับก่อนหน้ามีหัวข้อย่อย 3.9.2 Severity Weight, 3.9.3 Specificity Bonus,
> 3.9.4 Temporal Factor และ 3.9.5 ตัวอย่างการคำนวณ ซึ่งอธิบายสูตรแบบบวก
> ($\text{severity\_weight} = \max_p (\text{severity}_p/10 \times \text{relevance})$ เป็นต้น)
> พร้อมตัวอย่างตัวเลข ทั้งหมดถูกถอนออกเพราะ **ไม่มีสูตรใดในกลุ่มนั้นอยู่ในระบบที่ใช้ประเมิน**
> บทบาทของ severity ในระบบจริงอยู่ในสองที่ คือการปรับเทียบ confidence ($T_i = f(\text{severity})$)
> และการเป็น prior หลังปรับเรียบแบบ Dirichlet ($P_{smoothed}$) ไม่ใช่พจน์ที่บวกเพิ่มแยก
> ส่วน specificity คือ IDF ที่มีน้ำหนัก 0.10 ในการรวมฟีเจอร์ และ **temporal factor ไม่มีอยู่ในระบบเลย**

## 3.10 Contextual Polarity Gates

Polarity gate ลด false positive จากประโยคที่อาจตีความผิด โดยลดความเชื่อมั่นผ่าน **multiplicative penalty**

### 3.10.1 สาเหตุของ False Positive

**3 สาเหตุหลัก**:

1. **Negation**: มีคำปฏิเสธ
   ```
   "ไม่ได้ทำร้ายตัวเอง" → ระบบจับ "ทำร้ายตัวเอง" ผิด
   ```

2. **Too Short**: ประโยคสั้นเกิน ไม่มีบริบทเพียงพอ
   ```
   "ทำร้าย" (1 คำ) → ไม่รู้ว่าใครทำร้ายใคร
   ```

3. **No Subject**: ไม่มีประธานชัดเจน
   ```
   "ดื่มสุรา" → ไม่รู้ว่าใครดื่ม
   ```

### 3.10.2 Polarity Penalty Formula

$$\text{adjusted\_confidence} = \text{base\_confidence} \times \prod_{g \in G} \text{penalty}_g$$

เมื่อ $G$ = เซตของ gates ที่ trigger

**ค่า penalty**:
```python
POLARITY_PENALTIES = {
    'negation': 0.30,       # คำปฏิเสธใกล้ keyword
    'too_short': 0.50,      # < 10 คำ
    'no_subject': 0.70,     # ไม่มี actor cue
}
```

### 3.10.3 Negation Gate

**Detection**:
```python
NEGATION_WORDS = [
    "ไม่", "ไม่ได้", "ไม่เคย", "ไม่มี",
    "ปฏิเสธ", "ยืนยันว่าไม่", "บอกว่าไม่",
    "ไม่เป็น", "ไม่ใช่"
]

def has_negation(sentence, keyword_pos, window=5):
    words = sentence.split()
    keyword_idx = find_word_index(keyword_pos)
    
    # เช็ค 5 คำข้างหน้า keyword
    before_window = words[max(0, keyword_idx-window):keyword_idx]
    
    for word in before_window:
        if word in NEGATION_WORDS:
            return True
    
    return False
```

**ตัวอย่าง**:
```
Sentence 1: "บิดาดื่มสุรา"
  → has_negation() = False
  → penalty = 1.00 (ปกติ)

Sentence 2: "บิดาไม่ได้ดื่มสุรา"
              ^^^^^^ (2 คำก่อน "ดื่ม")
  → has_negation() = True
  → penalty = 0.30

Result:
  base_conf = 0.95
  adjusted = 0.95 × 0.30 = 0.285 (ลดลง 70%)
```

### 3.10.4 Length Gate

**Detection**:
```python
def is_too_short(sentence, min_words=10):
    words = sentence.split()
    return len(words) < min_words
```

**ตัวอย่าง**:
```
Sentence 1: "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว" (6 คำ)
  → too_short = True
  → penalty = 0.50

Sentence 2: "บิดาเลี้ยงดื่มสุรา บางครั้งเมื่อมึนเมา 
             จะทำร้ายแม่และลูก ๆ ในบ้าน" (14 คำ)
  → too_short = False
  → penalty = 1.00 (ปกติ)
```

### 3.10.5 Subject Gate

**Detection**:
```python
ACTOR_CUES = [
    "บิดา", "พ่อ", "สามี", "แม่", "ภริยา",
    "ลูก", "เด็ก", "ผู้ป่วย", "คนไข้"
]

def has_subject(sentence):
    for actor in ACTOR_CUES:
        if actor in sentence:
            return True
    return False
```

**ตัวอย่าง**:
```
Sentence 1: "บิดาดื่มสุรา"
            ^^^^^
  → has_subject = True
  → penalty = 1.00

Sentence 2: "ดื่มสุรา" (ไม่มีประธาน)
  → has_subject = False
  → penalty = 0.70

Result:
  base_conf = 0.95
  adjusted = 0.95 × 0.70 = 0.665
```

### 3.10.6 รายละเอียด 7 กลไกหลักของ Context-Gated Engine (7-Gate Architecture)

**การเปรียบเทียบเชิงอุปมา (The Multi-layer Optical Filter Analogy):**
การทำงานของ Context-Gated Engine สามารถเปรียบเทียบได้กับ **"ระบบเลนส์คัดกรองแสงหลายชั้น (Multi-layer Optical Filter)"** — ระบบค้นหาข้อความทั่วไปเปรียบเสมือนกล้องธรรมดาที่มองเห็นเพียง "การสะท้อนของแสงหรือคำสำคัญ" (เช่น พบคำว่า *"ซึมเศร้า"* หรือ *"ทำร้ายร่างกาย"*) แต่ไม่สามารถแยกได้ว่าเป็นแสงจริงหรือเงาสะท้อน ในขณะที่ Context-Gated Engine จะวางเลนส์กรองเฉพาะทาง 7 ชั้นเพื่อตัดสัญญาณรบกวน (Noise/False Positives) ให้เหลือเฉพาะปัญหาที่มีผลทางคลินิกจริง:

**ตารางที่ 3.3ข: การทำงานของ 7 กลไก Gate พร้อมตัวอย่างเคสและผลการคัดกรองทางคลินิก**

| สัญลักษณ์ Gate | บทบาทหลัก (Clinical Purpose) | ตัวอย่างข้อความนำเข้า | กลไกการคัดกรองของระบบ | ผลลัพธ์ทางคลินิก |
| :--- | :--- | :--- | :--- | :--- |
| **$G_{\text{actor}}$** | ตรวจสอบผู้กระทำและผู้ถูกกระทำ (Role Boundary) | *"พ่อทำร้ายร่างกายลูกสาว"* | ตรวจพบความสัมพันธ์ พ่อ-ลูก ไม่ใช่คู่สมรส | ตัดรหัส `0102` (ความรุนแรงคู่สมรส) $\rightarrow$ คงรหัส `0206` (ทารุณกรรมบุตร) |
| **$G_{\text{spec}}$** | ตัดรหัสกว้างซ้ำซ้อน (Taxonomic Redundancy) | *"บิดาติดสุรารุนแรง ทำร้ายร่างกาย"* | เมื่อพบรหัสเฉพาะเจาะจง `0102`/`0206` แล้ว | ตัดรหัส `0107` (ปัญหาครอบครัวอื่นๆ) ไม่ให้เกิดขยะรหัสซ้ำซ้อน |
| **$G_{\text{neg}}$** | กรองประโยคปฏิเสธ (Morphological Polarity) | *"ผู้ป่วยยืนยันว่าไม่ได้ทำร้ายตัวเอง"* | พบคำปฏิเสธ *"ไม่ได้"* ใน Clause Window | ลด Confidence $\times 0.30$ $\rightarrow$ กรองรหัส `X84` (ทำร้ายตัวเอง) ออก |
| **$G_{\text{temp}}$** | กรองประวัติอดีตที่หายแล้ว (Temporal Resolution) | *"เคยมีประวัติซึมเศร้าแต่รักษาหายแล้ว"* | พบโครงสร้าง *"เคย...แต่หายแล้ว"* | กรองรหัส `F32` ออก เนื่องจากไม่ใช่ปัญหาสุขภาพจิตปัจจุบัน |
| **$G_{\text{sub}}$** | ตรวจสอบบุคคลที่สาม (Third-Party Informant) | *"เพื่อนบ้านเล่าว่า..."* vs *"ยายแจ้งว่า..."* | ยกเว้นการลดน้ำหนักในเคสคุ้มครองเด็ก/ความรุนแรง | ยอมรับรายงานของยายเพื่อคุ้มครองสวัสดิภาพเด็กทันที |
| **$G_{\text{coev}}$** | ป้องกันคำลงท้ายกำกวม (Suffix Protection) | *"รู้สึกเสียดายโอกาส"* | มีคำว่า *"ดาย"* ที่พ้องกับ *"ตาย"* แต่ไร้หลักฐานร่วม | ตัดรหัสคิดสั้นฆ่าตัวตาย ไม่ให้แจ้งเตือนผิดพลาด |
| **$G_{\text{counter}}$** | กรองประโยคสมมติ (Counterfactual Filter) | *"ถ้าสามีกลับมาดื่มเหล้าอีกจะแจ้งตำรวจ"* | โครงสร้างสมมติ *"ถ้า...จะ..."* | ไม่นับเป็นเหตุการณ์ปัจจุบันที่ต้องเปิดรหัสบำบัดสุราฉุกเฉิน |

### 3.10.7 กลไกการสร้างแผนการช่วยเหลือทางสังคมสงเคราะห์ (Social Work Care Plan & HIS Integration)

เพื่อเปลี่ยนผลการวินิจฉัยปัญหาไปสู่การปฏิบัติงานจริงในโรงพยาบาล ระบบ H2L สังเคราะห์แผนการช่วยเหลือแบบบูรณาการ 4 มิติ:
1. **การวินิจฉัยทางสังคมและประเมินระดับความเสี่ยง (Social Diagnosis & Risk Level):** จำแนกเป็น วิกฤตเร่งด่วน, ปานกลาง, หรือทั่วไป
2. **แผนการช่วยเหลือระยะสั้น (0 - 3 เดือน):** การคุ้มครองสวัสดิภาพฉุกเฉิน, แผนความปลอดภัย (Safety Plan), การส่งต่อ OSCC/พมจ./ตำรวจ
3. **แผนการช่วยเหลือระยะยาว (6 เดือน - 1 ปี+):** การฟื้นฟูสมรรถภาพจิตสังคม, การพัฒนาอาชีพ, การวางแผนจำหน่าย (D-METHOD)
4. **การผสานงานทีมสหวิชาชีพ (MDT Matrix 5 มิติ):** แพทย์/พยาบาล, กายภาพบำบัด (PT/OT), สุขภาพจิต, เภสัชกร/โภชนาการ, และเครือข่ายชุมชน
5. **การส่งออกข้อมูลมาตรฐานโรงพยาบาล (HIS JSON Schema):** รองรับการบันทึกลงในระบบเวชระเบียนอิเล็กทรอนิกส์ (EMR) ด้วยมาตรฐาน JSON Format ทันที

---

## 3.11 ตัวอย่างผลลัพธ์ L1

ตัวอย่างจากการรันจริง (ใช้ประกอบการอธิบายในภาพ):

**Case ID: FAMILY_001**

**Input**:
```
"บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว 
 แม่ไม่มีเงินจ่ายค่าเช่าบ้าน ลูกชายขาดเรียน"
```

**L1 Detection Results**:
```json
{
  "case_id": "FAMILY_001",
  "l1_candidates": [
    {
      "code": "1601",
      "name": "การใช้แอลกอฮอล์",
      "confidence": 0.95,
      "level": "L1-Validated",
      "matched_keywords": ["ดื่มสุรา"],
      "actor": "บิดาเลี้ยง",
      "context_valid": true
    },
    {
      "code": "T74",
      "name": "ความรุนแรงในครอบครัว",
      "confidence": 0.90,
      "level": "L1-Validated",
      "matched_keywords": ["ทำร้าย", "ครอบครัว"],
      "actor": "บิดาเลี้ยง",
      "context_valid": true
    },
    {
      "code": "1001",
      "name": "ปัญหาเศรษฐกิจ",
      "confidence": 0.85,
      "level": "L1-Validated",
      "matched_keywords": ["ไม่มีเงิน"],
      "actor": "แม่",
      "context_valid": true
    },
    {
      "code": "0801",
      "name": "ปัญหาการศึกษา",
      "confidence": 0.75,
      "level": "L1-NeedsValidation",
      "matched_keywords": ["ขาดเรียน"],
      "actor": "ลูกชาย",
      "context_valid": true
    }
  ],
  "processing_time_ms": 45
}
```

**Explanation**:
- 3 ปัญหาผ่าน L1 (conf >= 0.80)
- 1 ปัญหาต้อง L2 ตรวจสอบ (0.75 < 0.80)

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

ผู้เชี่ยวชาญ 2 ท่าน ประเมิน 30 เคส:

**Protocol**:
1. แสดงผลลัพธ์ Top-15 จาก baseline และ H2L (สลับลำดับ)
2. ให้คะแนน relevance: 0 (ไม่เกี่ยวข้อง), 1 (เกี่ยวข้องบ้าง), 2 (เกี่ยวข้องมาก)
3. คำนวณ nDCG จาก gold labels
4. วัด inter-rater reliability ด้วย Cohen's kappa

**Inclusion criteria สำหรับผู้เชี่ยวชาญ**:
- นักสังคมสงเคราะห์ หรือ
- จิตแพทย์ หรือ
- นักวิชาการด้านสังคมสงเคราะห์
- ประสบการณ์ >= 5 ปี

### 3.12.7 Statistical Testing

**Wilcoxon Signed-Rank Test**:
```python
from scipy.stats import wilcoxon

baseline_scores = [0.75, 0.82, 0.68, ...]  # 68 queries
h2l_scores = [0.80, 0.85, 0.72, ...]

statistic, p_value = wilcoxon(baseline_scores, h2l_scores)

if p_value < 0.05:
    print("H2L significantly better than baseline")
else:
    print("No significant difference")
```

**Effect Size (Cohen's d)**:
```python
def cohens_d(x, y):
    nx, ny = len(x), len(y)
    dof = nx + ny - 2
    return (mean(x) - mean(y)) / sqrt(((nx-1)*std(x)**2 + (ny-1)*std(y)**2) / dof)

d = cohens_d(h2l_scores, baseline_scores)

if d >= 0.80:
    print("Large effect")
elif d >= 0.50:
    print("Medium effect")
elif d >= 0.20:
    print("Small effect")
```

---

## 3.13 สรุปบท

บทนี้นำเสนอวิธีดำเนินการวิจัยและการออกแบบระบบ H2L ครบทั้ง 6 ขั้นตอน ตั้งแต่การเตรียมข้อมูล การออกแบบ taxonomy การพัฒนา L1/L2 detection การสร้าง retrieval pipeline การพัฒนา H2L scoring และ polarity gates ไปจนถึงการประเมินผล

**สรุปพารามิเตอร์สำคัญ**:

| Component | Parameter | ค่าที่ใช้ | Rationale |
|:---|:---|---:|:---|
| **Chunking** | Size | 400–600 คำ | พอมีบริบท ไม่ยาวเกินไป |
| | Overlap | 50 คำ | ป้องกันตัดข้อมูลครึ่ง |
| **L1 Detection** | Confidence threshold | 0.80 | แบ่ง validated / needs-validation |
| | Base confidence | 0.50 | เริ่มต้นกลาง ๆ |
| | Negation penalty | 0.30 | ลดมากพอให้ L2 ตรวจ |
| **L2 Validation** | Model | Typhoon 2 8B / Gemma 3 4B | ความแม่นยำภาษาไทยและความคุ้มค่าทรัพยากร |
| | Context window | 8192 tokens | พอสำหรับ case text + candidates |
| | Max tokens | 2048–4096 | เพิ่มเป็น 2 เท่าถ้า truncate |
| **Retrieval** | Top-K retrieve | 100 | ก่อน reranking |
| | Top-K final | 15 | จำนวนที่ user อ่านได้ |
| | RRF k | 60 | ค่า default ที่ดี |
| **H2L Scoring** | Problem boost | 0–0.50 | ตาม relevance |
| | Severity | 0–0.50 | ตาม severity ÷ 10 |
| | Specificity | 0–0.15 | ตามระดับความเฉพาะ |
| | Temporal | 0–0.05 | เอกสารใหม่ |
| **Polarity Gate** | Negation | ×0.30 | ลดมาก |
| | Too short | ×0.50 | ลดปานกลาง |
| | No subject | ×0.70 | ลดน้อย |

**ผลลัพธ์ที่คาดหวัง** (รายงานในบทที่ 4):
- H2L ปรับปรุง nDCG@15 จาก baseline
- Polarity gate ลด FPR < 15%
- L2 ช่วยแก้ความกำกวม
- Ablation แสดงว่าทุก component มีประโยชน์

บทถัดไปจะนำเสนอผลการทดลองจริงและการวิเคราะห์เชิงลึก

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
