# บทที่ 2: ทฤษฎีและงานวิจัยที่เกี่ยวข้อง

ในการพัฒนาระบบ H2L ผู้วิจัยได้ศึกษางานวิจัยและทฤษฎีที่เกี่ยวข้องอย่างเป็นระบบ ทั้งในด้านวิทยาการคอมพิวเตอร์และสังคมศาสตร์คลินิก เพื่อสร้างรากฐานในการพัฒนา แบ่งออกเป็น 8 หมวดหมู่หลัก

---

## 2.1 การสืบค้นข้อมูลเชิงพจนานุกรม (Lexical/Sparse Retrieval)

### 2.1.1 จาก TF-IDF สู่ BM25

ระบบสืบค้นข้อมูล (Information Retrieval: IR) แบบดั้งเดิมใช้การจับคู่คำศัพท์ระหว่าง query และ document โดย Manning et al. (2008) อธิบายว่าข้อความสามารถบันทึกเป็น bag-of-words representation และทำดัชนีผกผัน (inverted index) เพื่อค้นหาอย่างรวดเร็ว

**TF-IDF (Term Frequency - Inverse Document Frequency)**

Sparck Jones (1972) เสนอแนวคิดว่า คำที่ปรากฏบ่อยในเอกสารหนึ่งแต่หายากในเอกสารอื่น ย่อมสำคัญ:

$$\text{TF-IDF}(t, d) = \text{tf}(t, d) \times \log\frac{N}{\text{df}(t)}$$

เมื่อ:
- $\text{tf}(t,d)$ = จำนวนครั้งที่คำ $t$ ปรากฏในเอกสาร $d$
- $N$ = จำนวนเอกสารทั้งหมด
- $\text{df}(t)$ = จำนวนเอกสารที่มีคำ $t$

**ตัวอย่าง:**
```
เอกสาร A: "แอลกอฮอล์ แอลกอฮอล์ แอลกอฮอล์" (คำ "แอลกอฮอล์" ปรากฏ 3 ครั้ง)
เอกสาร B: "แอลกอฮอล์" (ปรากฏ 1 ครั้ง)

TF-IDF(แอลกอฮอล์, A) = 3 × IDF = 3 × 2.5 = 7.5
TF-IDF(แอลกอฮอล์, B) = 1 × IDF = 1 × 2.5 = 2.5

→ เอกสาร A ได้คะแนนสูงกว่า 3 เท่า
```

**ปัญหา**: คะแนน term frequency โตไม่จำกัด — ถ้าคำปรากฏ 100 ครั้ง จะได้คะแนนสูงกว่า 1 ครั้งถึง 100 เท่า ทั้งที่ความสำคัญจริงไม่ได้เพิ่มแบบเส้นตรง

**BM25 (Best Matching 25)**

Robertson et al. (1994) แก้ปัญหาด้วย BM25 ที่มี **term frequency saturation** (ค่าความถี่อิ่มตัว) และ **document length normalization**:

$$\text{Score}(Q, D) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\text{avgdl}}\right)}$$

เมื่อ:
- $k_1 \in [1.2, 2.0]$ = ควบคุมความอิ่มตัว (ยิ่งสูง ยิ่งให้น้ำหนักความถี่มาก)
- $b = 0.75$ = ปรับเทียบความยาว (ยิ่งสูง ยิ่งลงโทษเอกสารยาว)
- $|D|$ = จำนวนคำในเอกสาร
- $\text{avgdl}$ = ความยาวเฉลี่ยของเอกสารทั้ง corpus

**จุดเด่น**: เมื่อ $f(q_i) \to \infty$ คะแนนจะลู่เข้าหา $(k_1 + 1) \cdot \text{IDF}$ ไม่ทะลุเพดาน

**ตัวอย่างเปรียบเทียบ:**
```
Query: "แอลกอฮอล์"

เอกสาร A: "แอลกอฮอล์" ปรากฏ 1 ครั้ง, ความยาว 50 คำ
เอกสาร B: "แอลกอฮอล์" ปรากฏ 10 ครั้ง, ความยาว 50 คำ
เอกสาร C: "แอลกอฮอล์" ปรากฏ 100 ครั้ง, ความยาว 50 คำ

TF-IDF:
  A: 1.0 × 2.5 = 2.5
  B: 10.0 × 2.5 = 25.0 (สูงกว่า A 10 เท่า)
  C: 100.0 × 2.5 = 250.0 (สูงกว่า A 100 เท่า)

BM25 (k1=1.5):
  A: 2.5 × (1.5/2.5) = 1.5
  B: 2.5 × (15/11.5) ≈ 3.3 (สูงกว่า A แค่ 2.2 เท่า)
  C: 2.5 × (150/101.5) ≈ 3.7 (อิ่มตัวแล้ว ไม่โตต่อ)
  
→ BM25 ป้องกันการให้คะแนนสูงเกินจริง
```

### 2.1.2 ข้อจำกัดของ Sparse Retrieval

**Vocabulary Mismatch Problem**

Furnas et al. (1987) พบว่า เมื่อให้คนสองคนเลือกคำบรรยายสิ่งเดียวกัน โอกาสที่จะเลือกคำเดียวกันต่ำกว่า 20% (ค่าจริงอยู่ที่ 0.07-0.18)

**ตัวอย่างในบริบทสังคมสงเคราะห์:**

```
ผู้ป่วยรายงาน: "ไม่มีเงินจ่ายค่าเช่าบ้านแล้ว"
Taxonomy มีรหัส: 1002 "มีหนี้สิน"

BM25 มองหา: "หนี้สิน" "หนี้" "เป็นหนี้"
ในข้อความมี: "ไม่มีเงิน" "ค่าเช่าบ้าน"
→ ไม่มีคำตรงกัน → BM25 ไม่จับคู่ได้

แต่ถ้าเอกสารใช้คำว่า "เงิน" หรือ "ค่าเช่า" อยู่
→ BM25 จับคู่บางส่วนได้ แต่คะแนนต่ำ
```

**ปัญหาเพิ่มเติม:**
- **Synonym problem**: "ฆ่าตัวตาย" vs "พยายามทำร้ายตนเอง" vs "คิดสั้น"
- **Negation blindness**: BM25 จับคำว่า "ทำร้ายตัวเอง" แต่ไม่เห็น "ไม่ได้" ข้างหน้า
- **Context ignorance**: ไม่เข้าใจบริบทว่าใครเป็นผู้กระทำ/ผู้ถูกกระทำ

---

## 2.2 การสืบค้นเชิงความหมาย (Dense Retrieval & Semantic Search)

### 2.2.1 จาก Word2Vec สู่ Transformer Embeddings

**Word2Vec**

Mikolov et al. (2013) เสนอการแปลงคำเป็นเวกเตอร์ที่จับความหมายได้:

```
vec("king") - vec("man") + vec("woman") ≈ vec("queen")
```

**ข้อจำกัด**: Word2Vec ให้เวกเตอร์เดียวต่อคำ ไม่คำนึงบริบท

```
"ธนาคารข้างถนน" → vec("ธนาคาร") = [0.2, 0.5, ...]
"ธนาคารข้อมูล" → vec("ธนาคาร") = [0.2, 0.5, ...] (เหมือนกัน!)
```

**Sentence-BERT**

Reimers & Gurevych (2019) ขยาย BERT ให้สร้าง sentence embeddings ด้วย Siamese networks:

```python
# Sentence-BERT
sent1 = "บิดาดื่มสุรา"
sent2 = "พ่อติดแอลกอฮอล์"

emb1 = sbert.encode(sent1)  # [768 dimensions]
emb2 = sbert.encode(sent2)

similarity = cosine(emb1, emb2)  # 0.89 (คล้ายกันมาก)
```

### 2.2.2 Dense Passage Retrieval (DPR)

Karpukhin et al. (2020) เสนอ DPR ที่ใช้ dual-encoder:

```
Encoder_Q: query → query_embedding
Encoder_D: document → document_embedding

score(Q, D) = query_embedding · document_embedding
```

**ข้อดี**: จับความหมายได้ แม้คำไม่ตรงกัน

**ตัวอย่าง:**
```
Query: "ปัญหาการเงิน"
Query embedding: [0.8, 0.2, -0.3, ...]

Doc A: "มีหนี้สิน ไม่มีเงินจ่าย"
Doc A embedding: [0.75, 0.25, -0.28, ...]
Similarity: 0.92 (สูง) ← เกี่ยวข้องจริง

Doc B: "ธนาคารกลาง ประกาศอัตราดอกเบี้ย"
Doc B embedding: [0.3, -0.5, 0.8, ...]
Similarity: 0.42 (ต่ำ) ← ไม่เกี่ยวข้อง

→ DPR จัดอันดับได้ถูก แม้คำไม่ตรง
```

**ข้อเสีย**: ต้องการ GPU, ช้ากว่า BM25

---

## 2.3 การสืบค้นแบบผสม (Hybrid Retrieval)

### 2.3.1 Reciprocal Rank Fusion (RRF)

Cormack et al. (2009) เสนอ RRF เพื่อรวมผลจากหลาย retrievers:

$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)}$$

เมื่อ:
- $R$ = เซตของ retrievers (เช่น BM25, Dense)
- $r(d)$ = อันดับของเอกสาร $d$ จาก retriever $r$
- $k = 60$ (ค่า default ที่ทำงานได้ดี)

**ตัวอย่าง:**
```
Query: "ปัญหาสุรา"

BM25 results:
  1. Doc A (คะแนน 5.2)
  2. Doc B (คะแนน 4.8)
  3. Doc C (คะแนน 3.1)

Dense results:
  1. Doc B (คะแนน 0.89)
  2. Doc D (คะแนน 0.82)
  3. Doc A (คะแนน 0.78)

RRF scores:
  Doc A: 1/(60+1) + 1/(60+3) = 0.0164 + 0.0159 = 0.0323
  Doc B: 1/(60+2) + 1/(60+1) = 0.0161 + 0.0164 = 0.0325 ← highest
  Doc C: 1/(60+3) + 0 = 0.0159
  Doc D: 0 + 1/(60+2) = 0.0161

Final ranking: B, A, D, C
```

**จุดเด่น**: RRF ไม่ต้องปรับ scale ระหว่าง retrievers (BM25 ใช้คะแนน 0-10, Dense ใช้ 0-1)

### 2.3.2 Hypothetical Document Embeddings (HyDE)

Gao et al. (2022) เสนอ HyDE ที่ใช้ LLM สร้างเอกสารสมมติ:

```
Query: "อาการซึมเศร้า"

Step 1: LLM สร้างเอกสารสมมติ
"ผู้ป่วยมีอาการเบื่อชีวิต ไม่อยากทำอะไร นอนไม่หลับ 
 รู้สึกสิ้นหวัง อาจมีความคิดทำร้ายตัวเอง..."

Step 2: Embed เอกสารสมมติ (ไม่ใช่ query)
hypo_doc_emb = embed("ผู้ป่วยมีอาการเบื่อชีวิต...")

Step 3: ค้นหาด้วย embedding นี้
similar_docs = search(hypo_doc_emb)
```

**ทำไมได้ผลดี?**
- เอกสารสมมติ "คล้าย" เอกสารจริงมากกว่า query
- Query สั้น (1-5 คำ) → embedding ไม่มีบริบทเพียงพอ
- Hypothetical doc ยาว (50-100 คำ) → embedding รวยขึ้น

---

## 2.4 โมเดลภาษาขนาดใหญ่ (LLMs & Probabilistic IR)

### 2.4.1 Query Likelihood Model

Ponte & Croft (1998) เสนอ language modeling approach:

$$P(Q|D) = \prod_{t \in Q} P(t|D)$$

ความน่าจะเป็นที่เอกสาร $D$ จะสร้าง query $Q$

**Smoothing** (Zhai & Lafferty, 2001):
```
P(t|D) = (1-λ) × P_ML(t|D) + λ × P(t|C)
```
- $P_ML(t|D)$ = ความถี่ของคำ $t$ ในเอกสาร
- $P(t|C)$ = ความถี่ในทั้ง corpus (smoothing term)
- $λ$ = พารามิเตอร์ควบคุม

**ตัวอย่าง:**
```
Query: "สุรา"
Document: "บิดาดื่มสุรา สุรา สุรา" (100 คำ, คำว่า "สุรา" 3 ครั้ง)

P_ML("สุรา"|D) = 3/100 = 0.03
P("สุรา"|C) = 50/100000 = 0.0005 (หายากใน corpus)

P("สุรา"|D) = 0.7 × 0.03 + 0.3 × 0.0005 = 0.02115

→ คะแนนสูงเพราะ "สุรา" ถี่ในเอกสาร + หายากใน corpus
```

### 2.4.2 BERT และ Transformer Architecture

Vaswani et al. (2017) เสนอ Transformer ที่ใช้ self-attention:

$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$$

Devlin et al. (2019) สร้าง BERT (Bidirectional Encoder Representations from Transformers) ด้วย masked language modeling

**ข้อดีของ BERT**:
- เข้าใจบริบท 2 ทาง (อ่านทั้งซ้ายและขวา)
- Pre-trained บน corpus ใหญ่ → เข้าใจภาษาทั่วไป
- Fine-tune ได้สำหรับ task เฉพาะ

---

## 2.5 ปัญหาตาบอดต่อคำปฏิเสธ (Negation Blindness)

### 2.5.1 หลักฐานจาก Psycholinguistic Tests

**การทดสอบ BERT**

Ettinger (2020) ทดสอบ BERT ด้วย psycholinguistic diagnostics:

```
Test: "A robin is not a ___"

คำตอบที่ถูก: "mammal", "insect" (สิ่งที่ robin ไม่ใช่)
BERT ตอบ: "bird" (เพิกเฉยคำว่า "not")

→ BERT ไม่เข้าใจคำปฏิเสธ
```

**Negated Probes**

Kassner & Schütze (2020) ทดสอบด้วย negated factual probes:

```
Positive: "Birds can [MASK]" → "fly" ✓
Negated: "Birds cannot [MASK]" → "fly" ✗ (ยังตอบ "fly")

→ Model เพิกเฉย "cannot"
```

### 2.5.2 ผลกระทบในงานสังคมสงเคราะห์

**ตัวอย่างจริง:**

```
ข้อความ: "แม่บอกว่าลูกไม่ได้ทำร้ายตัวเอง"

Semantic similarity system:
  Query: "ทำร้ายตัวเอง"
  Text: "... ไม่ได้ทำร้ายตัวเอง"
  
  Embedding จับคำว่า "ทำร้ายตัวเอง" → similarity สูง
  → ระบบคิดว่ามีปัญหา self-harm
  → FALSE POSITIVE อันตราย
```

**ConanDoyle-neg Corpus**

Morante & Daelemans (2012) สร้าง corpus สำหรับ negation detection:

```
"He did [not]_NEG [return]_SCOPE to Baker Street."
     └─────┬─────┘
        negation cue + scope
```

งานวิจัยนี้ใช้แนวคิดนี้สร้าง **Sentence Polarity Gate** เพื่อตรวจจับและลดความเชื่อมั่นของประโยคปฏิเสธ

---

## 2.6 Taxonomy Engineering สำหรับงานคลินิก

### 2.6.1 ICD-10 และ ICD-11

**ICD-10** (WHO, 1992):
- รหัสโรคและปัญหาสุขภาพมาตรฐานระดับโลก
- รูปแบบ: A00-Z99 (alphabetic + numeric)
- ตัวอย่าง: F10.2 = "Mental and behavioural disorders due to use of alcohol, dependence syndrome"

**ICD-11** (WHO, 2019):
- อัปเดตเป็นโครงสร้างแบบลำดับชั้น
- รองรับหลายภาษา รวมภาษาไทย
- เพิ่มรหัส social determinants of health

### 2.6.2 Taxonomy ปัญหาสังคมในงานวิจัยนี้

**โครงสร้าง:**
```
34 กลุ่มปัญหาหลัก
  ├─ 01: ปัญหาสุขภาพกาย
  │   ├─ 0101: ความพิการทางร่างกาย
  │   ├─ 0102: โรคเรื้อรัง
  │   └─ ...
  ├─ 16: ปัญหาสารเสพติด
  │   ├─ 1601: การใช้แอลกอฮอล์
  │   ├─ 1602: ยาเสพติดชนิดอื่น
  │   └─ ...
  └─ T74: ความรุนแรง/ทารุณกรรม

รวม 202 รหัสย่อย
```

**ตัวอย่างการใช้:**
```
Case: "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว"

L1 จับได้:
  - 1601: การใช้แอลกอฮอล์ (จาก "ดื่มสุรา")
  - T74: ถูกทารุณกรรม (จาก "ทำร้าย")
  - Z61.0: เหตุการณ์ในชีวิตที่มีผลกระทบ (บริบทโดยรวม)
```

---

## 2.7 Gating Mechanisms และ Penalty Functions

### 2.7.1 Multiplicative Gating

Hochreiter & Schmidhuber (1997) เสนอ gating ใน LSTM:

$$
\begin{align}
f_t &= \sigma(W_f \cdot [h_{t-1}, x_t] + b_f) \quad \text{(forget gate)} \\
i_t &= \sigma(W_i \cdot [h_{t-1}, x_t] + b_i) \quad \text{(input gate)} \\
\tilde{C}_t &= \tanh(W_C \cdot [h_{t-1}, x_t] + b_C) \\
C_t &= f_t \odot C_{t-1} + i_t \odot \tilde{C}_t
\end{align}$$

**แนวคิดหลัก**: ใช้ตัวคูณ (gate) ควบคุมว่าข้อมูลไหนผ่าน ไหนถูกบล็อก

### 2.7.2 Sentence Polarity Gate ในงานวิจัยนี้

**Multiplicative Penalty:**

$$\text{adjusted\_confidence} = \text{base\_confidence} \times \text{polarity\_penalty}$$

เมื่อ:
```python
polarity_penalty = {
    "negation": 0.30,      # ประโยคมีคำปฏิเสธ
    "too_short": 0.50,     # ประโยคสั้นเกิน (< 10 คำ)
    "no_subject": 0.70,    # ไม่มีประธานชัดเจน
    "normal": 1.00         # ปกติ
}
```

**ตัวอย่าง:**

```
Case 1: "บิดาดื่มสุรา"
  - base_confidence = 0.95
  - มีประธานชัดเจน ("บิดา")
  - ไม่มีคำปฏิเสธ
  → penalty = 1.00
  → adjusted = 0.95 × 1.00 = 0.95 ✓

Case 2: "ไม่ได้ดื่มสุรา"
  - base_confidence = 0.95
  - มีคำปฏิเสธ "ไม่ได้"
  → penalty = 0.30
  → adjusted = 0.95 × 0.30 = 0.285 ✓ (ลดลงมาก)

Case 3: "ดื่มสุรา" (1 วลี ไม่มีประธาน)
  - base_confidence = 0.95
  - สั้นเกิน + ไม่มีประธาน
  → penalty = 0.50 × 0.70 = 0.35
  → adjusted = 0.95 × 0.35 = 0.333 ✓
```

### 2.7.3 Triplet Loss และ Contrastive Learning

Schroff et al. (2015) เสนอ triplet loss สำหรับ FaceNet:

$$L = \max(0, \|f(a) - f(p)\|^2 - \|f(a) - f(n)\|^2 + \alpha)$$

เมื่อ:
- $a$ = anchor (ตัวอย่างหลัก)
- $p$ = positive (ตัวอย่างที่คล้าย)
- $n$ = negative (ตัวอย่างที่ไม่คล้าย)
- $\alpha$ = margin

**แนวคิด**: ดึง anchor ให้ใกล้ positive และไกล negative

**ประยุกต์ใช้ใน Dense Retrieval:**
```
Query: "ปัญหาแอลกอฮอล์"
Positive doc: "การดูแลผู้ติดสุรา"
Negative doc: "สถิติการส่งออกแอลกอฮอล์"

Loss = max(0, dist(Q,P) - dist(Q,N) + margin)
→ ฝึกให้ Q ใกล้ P และไกล N
```

---

## 2.8 การประเมินระบบ Information Retrieval

### 2.8.1 nDCG (Normalized Discounted Cumulative Gain)

**DCG (Discounted Cumulative Gain):**

$$\text{DCG}@K = \sum_{i=1}^{K} \frac{\text{rel}_i}{\log_2(i + 1)}$$

- $\text{rel}_i$ = relevance score ของเอกสารที่อันดับ $i$
- หารด้วย $\log_2(i+1)$ = discount อันดับที่ต่ำลง

**nDCG (Normalized):**

$$\text{nDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$$

- IDCG = DCG ของการจัดอันดับที่สมบูรณ์แบบ

**ตัวอย่าง:**

```
Query: "ปัญหาครอบครัว"
มีเอกสารที่เกี่ยวข้องจริง 3 เอกสาร: A, B, C (relevance = 3, 2, 1)

Ideal ranking: A(3), B(2), C(1)
IDCG@3 = 3/log(2) + 2/log(3) + 1/log(4) = 3.0 + 1.26 + 0.50 = 4.76

System ranking: B(2), A(3), D(0)
DCG@3 = 2/log(2) + 3/log(3) + 0/log(4) = 2.0 + 1.89 + 0 = 3.89

nDCG@3 = 3.89 / 4.76 = 0.817

→ ระบบจัดอันดับได้ 81.7% ของความสมบูรณ์แบบ
```

### 2.8.2 MAP (Mean Average Precision)

**Average Precision** สำหรับ query หนึ่ง:

$$\text{AP} = \frac{1}{|\text{Rel}|} \sum_{k=1}^{N} P(k) \times \text{rel}(k)$$

เมื่อ:
- $P(k)$ = precision ที่อันดับ $k$
- $\text{rel}(k)$ = 1 ถ้าเอกสารที่ $k$ เกี่ยวข้อง, 0 ถ้าไม่

**MAP** = ค่าเฉลี่ย AP ของทุก queries

**ตัวอย่าง:**

```
Query: "สุรา"
มีเอกสารที่เกี่ยวข้อง 3 เอกสาร จากทั้งหมด 10 เอกสาร

System returns: A(✓), B(✗), C(✓), D(✗), E(✓)

P@1 = 1/1 = 1.00  (เจอ A)
P@2 = 1/2 = 0.50  (เจอแค่ A)
P@3 = 2/3 = 0.67  (เจอ A, C)
P@4 = 2/4 = 0.50  (เจอ A, C)
P@5 = 3/5 = 0.60  (เจอ A, C, E)

AP = (1.00 × 1 + 0.67 × 1 + 0.60 × 1) / 3 = 2.27 / 3 = 0.757

→ Average Precision = 75.7%
```

### 2.8.3 MRR (Mean Reciprocal Rank)

$$\text{MRR} = \frac{1}{|Q|} \sum_{i=1}^{|Q|} \frac{1}{\text{rank}_i}$$

- $\text{rank}_i$ = อันดับแรกที่เจอเอกสารที่เกี่ยวข้องสำหรับ query $i$

**ตัวอย่าง:**

```
Query 1: เจอเอกสารที่เกี่ยวข้องที่อันดับ 1 → RR = 1/1 = 1.00
Query 2: เจอที่อันดับ 3 → RR = 1/3 = 0.33
Query 3: เจอที่อันดับ 2 → RR = 1/2 = 0.50

MRR = (1.00 + 0.33 + 0.50) / 3 = 0.61

→ เฉลี่ยแล้วเจอเอกสารที่เกี่ยวข้องที่อันดับ 1.64
```

### 2.8.4 Inter-Rater Reliability

**Cohen's Kappa:**

$$\kappa = \frac{p_o - p_e}{1 - p_e}$$

- $p_o$ = observed agreement
- $p_e$ = expected agreement by chance

Landis & Koch (1977) กำหนดเกณฑ์:
- $\kappa < 0.20$: slight agreement
- $\kappa = 0.21$–$0.40$: fair
- $\kappa = 0.41$–$0.60$: moderate
- $\kappa = 0.61$–$0.80$: substantial (ขั้นต่ำสำหรับงานคลินิก)
- $\kappa > 0.80$: almost perfect

**Fleiss' Kappa** (Fleiss, 1971): ขยายสำหรับหลาย raters

**ICC (Intraclass Correlation Coefficient)** (Shrout & Fleiss, 1979): เหมาะสำหรับ continuous ratings

### 2.8.5 Ablation Study

Dodge et al. (2020) ชี้ว่า ablation study ใน NLP ต้องระวัง interaction effects ระหว่าง components

**ตัวอย่าง:**

```
System = L1 + L2 + H2L_scoring + Polarity_gate
Performance = 0.85

Ablation:
  - L1           → 0.60 (ลดมาก → L1 สำคัญ)
  - L2           → 0.78 (ลดน้อย → L2 ช่วยบ้าง)
  - H2L_scoring  → 0.72 (ลดปาน กลาง → scoring มีผล)
  - Polarity     → 0.81 (ลดเล็กน้อย → polarity ช่วยใน edge cases)
```

Ribeiro et al. (2020) เสนอ **Behavioral Testing** เพื่อหา failure modes:

```
Test suite:
  ✓ Positive cases: "บิดาดื่มสุรา"
  ✓ Negated cases: "ไม่ได้ดื่มสุรา"
  ✓ Adversarial: "บิดาเลิกดื่มสุรา" (เคยมีปัญหา แต่เลิกแล้ว)
```

---

## รายการอ้างอิง

[รายการอ้างอิงเดิมคงไว้เหมือนเดิม]
