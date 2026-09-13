# บทที่ 2: ทฤษฎีและงานวิจัยที่เกี่ยวข้อง

ในการพัฒนาระบบ H2L ผู้วิจัยได้ศึกษางานวิจัยและทฤษฎีที่เกี่ยวข้องอย่างเป็นระบบ ทั้งในด้านวิทยาการคอมพิวเตอร์และสังคมศาสตร์คลินิก เพื่อสร้างรากฐานในการพัฒนา แบ่งออกเป็น 8 หมวดหมู่หลัก

ตัวอย่างข้อความและตัวเลขในบทนี้มีไว้เพื่ออธิบายแนวคิดหรือสาธิตการคำนวณเท่านั้น เว้นแต่จะระบุ
แหล่งที่มาเป็นอย่างอื่น จึงไม่ควรตีความว่าเป็นผลการทดลองของงานวิจัย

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

BM25 (k1=1.5 และสมมติว่า document-length factor = 1):
  A: 2.5 × (1 × 2.5)/(1 + 1.5) = 2.5
  B: 2.5 × (10 × 2.5)/(10 + 1.5) ≈ 5.43
  C: 2.5 × (100 × 2.5)/(100 + 1.5) ≈ 6.16
  
→ เมื่อความถี่เพิ่มขึ้น คะแนนยังเพิ่ม แต่เพิ่มในอัตราที่ลดลง
  ทั้งนี้ ตัวเลขเป็นตัวอย่างเชิงสาธิต โดยกำหนด IDF และ document-length factor ไว้ล่วงหน้า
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

emb1 = sbert.encode(sent1)  # ขนาดเวกเตอร์ขึ้นกับรุ่นของ encoder
emb2 = sbert.encode(sent2)

similarity = cosine(emb1, emb2)  # ค่าขึ้นกับโมเดลและข้อมูล ไม่ใช่ค่าคงที่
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

**ข้อเสีย**: ต้องใช้ทรัพยากรคำนวณและดัชนีเวกเตอร์เพิ่มเติม โดยทั่วไปมีต้นทุนสูงกว่า BM25

ใน implementation ของงานวิจัยนี้ ส่วน dense retrieval ใช้
`intfloat/multilingual-e5-base` ร่วมกับเวกเตอร์ที่ทำ normalization และค้นหาใน
LanceDB ด้วย squared L2 distance ซึ่งแปลงกลับเป็น cosine similarity เพื่อใช้เป็นคะแนน
การอธิบาย DPR ข้างต้นจึงเป็นพื้นฐานเชิงแนวคิด ไม่ใช่การอ้างว่าระบบนี้ฝึก DPR ใหม่หรือใช้
dual-encoder ที่ fine-tune ด้วยข้อมูลของงานวิจัย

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

**จุดเด่น**: RRF ไม่ต้องปรับ scale ระหว่าง retrievers เพราะใช้ลำดับแทนคะแนนดิบ
ซึ่งมี scale แตกต่างกันตาม implementation

### 2.3.2 Hypothetical Document Embeddings (HyDE)

Gao et al. (2023) เสนอ HyDE ที่ใช้ LLM สร้างเอกสารสมมติ:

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

### 2.4.2 Dirichlet Prior Smoothing (Bayesian Approach)

Zhai และ Lafferty (2001) เสนอ **Dirichlet Prior Smoothing** ซึ่งตีความการปรับความเรียบในกรอบเบย์เซียน โดยมองการแจกแจงคำในเอกสารว่าเป็น multinomial ที่มี Dirichlet distribution เป็น conjugate prior ผลลัพธ์คือตัวประมาณค่าแบบ posterior mean ดังสมการ

$$P(q_i \mid M_D) = \frac{f(q_i, D) + \mu \cdot P(q_i \mid \mathcal{C})}{|D| + \mu}$$

**สมการที่ 9** Dirichlet Prior Smoothing

| สัญลักษณ์ | ความหมาย |
|---|---|
| $P(q_i \mid M_D)$ | ความน่าจะเป็นของคำค้นหา $q_i$ ภายใต้แบบจำลองภาษาของเอกสาร $M_D$ ที่ผ่านการปรับความเรียบแล้ว |
| $f(q_i, D)$ | ความถี่ของคำค้นหา $q_i$ ที่ปรากฏจริงในเอกสาร $D$ |
| $\mu$ | พารามิเตอร์ดิริชเลต (Dirichlet parameter หรือ pseudo-count) ควบคุมความเข้มข้นของการปรับความเรียบ (smoothing strength) หรือน้ำหนักของการแจกแจงเบื้องหลัง |
| $P(q_i \mid \mathcal{C})$ | ความน่าจะเป็นเบื้องหลัง (background probability) ของคำค้นหา $q_i$ ในคลังข้อมูลรวม $\mathcal{C}$ |
| $|D|$ | ความยาวรวมของเอกสาร $D$ (จำนวนคำทั้งหมด) |

คุณสมบัติสำคัญของสมการนี้คือ **น้ำหนักของการปรับความเรียบปรับตัวตามความยาวของเอกสาร** เมื่อจัดรูปใหม่จะได้

$$P(q_i \mid M_D) = (1 - \lambda) \cdot \frac{f(q_i, D)}{|D|} + \lambda \cdot P(q_i \mid \mathcal{C}), \qquad \lambda = \frac{\mu}{|D| + \mu}$$

กล่าวคือ Dirichlet smoothing เทียบเท่ากับการผสมเชิงเส้น (convex combination) ระหว่างตัวประมาณ maximum likelihood ของเอกสารกับการแจกแจงเบื้องหลัง โดยที่ $\lambda$ ไม่ใช่ค่าคงที่แบบ Jelinek–Mercer smoothing แต่ลดลงเมื่อเอกสารยาวขึ้น เอกสารสั้นซึ่งมีหลักฐานทางสถิติน้อยจึงถูกดึงเข้าหาการแจกแจงเบื้องหลังมากกว่าเอกสารยาว ซึ่งเป็นพฤติกรรมที่พึงประสงค์ในเชิงการอนุมาน

#### การประยุกต์ใช้ในงานวิจัยนี้

ผู้วิจัยนำหลักการของ Dirichlet Prior Smoothing มาปรับใช้ในโมดูลถ่วงน้ำหนักความน่าจะเป็นของปัญหาตามแนวคิดแบบเบย์เซียน (Bayesian Problem Prior Component) ของสถาปัตยกรรม H2L โดยเปลี่ยนผ่านจากการนับความถี่คำแบบดั้งเดิม (term frequency) ไปสู่การคำนวณตามระดับความรุนแรง (severity-weighted prior)

$$P_{\text{smoothed}}(p_i) = \frac{\text{sev}_i + \mu \cdot P_{\text{bg}}(p_i)}{\sum_j \text{sev}_j + \mu}$$

**สมการที่ 10** Severity-Weighted Dirichlet Prior

| สัญลักษณ์ | ความหมาย |
|---|---|
| $P_{\text{smoothed}}(p_i)$ | ความน่าจะเป็นก่อนหน้าของปัญหาทางสังคม $p_i$ หลังการปรับความเรียบ |
| $\text{sev}_i$ | ระดับความรุนแรงของปัญหาทางสังคม $p_i$ (ระดับ 1–5 ตามอนุกรมวิธานของงานวิจัยนี้) ทำหน้าที่แทน $f(q_i, D)$ ในสมการต้นฉบับ |
| $\mu$ | พารามิเตอร์ควบคุมระดับการปรับความเรียบ (งานวิจัยนี้ใช้ $\mu = 2.0$) |
| $P_{\text{bg}}(p_i)$ | ความน่าจะเป็นเบื้องหลังแบบเอกรูป (uniform background probability) บนเซตปัญหาที่ตรวจพบในเวชระเบียนรายนั้น กำหนดให้ $P_{\text{bg}}(p_i) = 1/n$ โดย $n$ คือจำนวนปัญหาที่ตรวจพบ |
| $\sum_j \text{sev}_j$ | ผลรวมของระดับความรุนแรงของทุกปัญหาที่ตรวจพบในข้อความเวชระเบียนของผู้รับบริการรายนั้น ทำหน้าที่แทน $|D|$ ในสมการต้นฉบับ |

การกำหนด $P_{\text{bg}}$ ให้เป็นเอกรูปบนเซตปัญหาที่ตรวจพบ (ไม่ใช่บนพื้นที่รหัสทั้ง 202 รหัสในอนุกรมวิธาน) เป็นการเลือกเชิงออกแบบที่ทำให้ค่าที่ได้เป็นการแจกแจงความน่าจะเป็นที่สมบูรณ์บนเซตปัญหาที่กำลังพิจารณาโดยไม่ต้องปรับมาตรฐานเพิ่มเติม เนื่องจาก $\sum_i \left( \text{sev}_i + \mu/n \right) = \sum_j \text{sev}_j + \mu$ พอดี

เมื่อจัดรูปใหม่ในลักษณะเดียวกับสมการต้นฉบับจะได้

$$P_{\text{smoothed}}(p_i) = (1 - \lambda) \cdot \frac{\text{sev}_i}{\sum_j \text{sev}_j} + \lambda \cdot \frac{1}{n}, \qquad \lambda = \frac{\mu}{\sum_j \text{sev}_j + \mu}$$

กลไกดังกล่าวให้ประโยชน์สำคัญ 2 ประการ

**(2.1) การลดความลำเอียงจากการกระจุกตัวของน้ำหนัก (Prior Concentration)**

ในกรณีที่ตรวจพบปัญหาหลายรหัสซึ่งมีระดับความรุนแรงต่างกันมาก ตัวประมาณแบบ maximum likelihood จะจัดสรรน้ำหนักให้ปัญหาที่รุนแรงที่สุดสูงเกินกว่าที่หลักฐานเชิงข้อความจะรองรับ พจน์ $\mu \cdot P_{\text{bg}}(p_i)$ ทำหน้าที่ดึงการแจกแจงเข้าหาความเป็นเอกรูปตามสัดส่วน $\lambda$ ทำให้ปัญหาที่มีความรุนแรงต่ำกว่ายังคงมีน้ำหนักเพียงพอที่จะส่งผลต่อการจัดอันดับเอกสาร ตัวอย่างเช่น กรณีที่ตรวจพบ 3 ปัญหาด้วยระดับความรุนแรง 4, 3 และ 2 ($\sum_j \text{sev}_j = 9$, $\lambda = 0.182$) ตัวประมาณแบบ MLE ให้ค่า 0.444, 0.333 และ 0.222 ขณะที่สมการที่ 10 ให้ค่า 0.424, 0.333 และ 0.242 ตามลำดับ ซึ่งลดช่องว่างระหว่างปัญหาที่รุนแรงสูงสุดและต่ำสุดลง

**(2.2) การปรับน้ำหนักตามปริมาณหลักฐาน (Evidence-Adaptive Weighting)**

เนื่องจาก $\lambda$ เป็นฟังก์ชันลดของ $\sum_j \text{sev}_j$ กรณีที่มีหลักฐานน้อย (ตรวจพบปัญหาไม่มากหรือปัญหาที่พบมีความรุนแรงต่ำ) จะได้รับการปรับความเรียบเข้มข้นกว่ากรณีที่มีหลักฐานหนาแน่น สอดคล้องกับหลักการเบย์เซียนที่ความเชื่อก่อนหน้าควรมีอิทธิพลมากขึ้นเมื่อข้อมูลที่สังเกตได้มีจำกัด อย่างไรก็ตาม พึงระบุขอบเขตไว้ว่ากลไกนี้มีผลเมื่อ $n \ge 2$ เท่านั้น กรณีที่ตรวจพบปัญหาเพียงรหัสเดียว สมการที่ 10 จะให้ค่าเท่ากับ 1.0 เสมอโดยโครงสร้างทางคณิตศาสตร์ เพราะการแจกแจงบนเซตที่มีสมาชิกเพียงตัวเดียวไม่มีทางเลือกอื่น การป้องกันความเชื่อมั่นสูงเกินจริงในกรณีนี้จึงอาศัยองค์ประกอบอื่นในสมการการให้คะแนน ได้แก่ detection confidence จากชั้น L1–L2 และ polarity gate มิใช่การปรับความเรียบนี้

นอกจากนี้ ในขั้นตอนการนำไปปฏิบัติจริง เพื่อรักษาเสถียรภาพเชิงตัวเลขและป้องกันปัญหาความน่าจะเป็นเข้าใกล้ศูนย์ ระบบได้กำหนดค่าขอบล่างของความน่าจะเป็น (prior floor) ด้วยค่าคงที่ $\text{MIN\_PRIOR} = 0.01$ จากนั้นจึงดำเนินการปรับเทียบค่าผลรวมให้กลับมาเป็น 1 (renormalization) ดังสมการ

$$P_{\text{final}}(p_i) = \frac{\max\left(\text{MIN\_PRIOR}, P_{\text{smoothed}}(p_i)\right)}{\sum_{j=1}^{n} \max\left(\text{MIN\_PRIOR}, P_{\text{smoothed}}(p_j)\right)}$$

**สมการที่ 11** Prior Floor และการปรับมาตรฐานซ้ำ

ทั้งนี้ เงื่อนไขที่กลไก prior floor จะถูกกระตุ้นให้ทำงานอย่างแท้จริง คือกรณีที่ค่าความน่าจะเป็นจากการปรับความเรียบมีค่าน้อยกว่าขอบล่าง ($P_{\text{smoothed}}(p_i) < 0.01$) ซึ่งขึ้นอยู่กับอัตราส่วนความต่างของระดับความรุนแรงระหว่างปัญหาที่ตรวจพบ (severity disparity) ร่วมกับผลรวมความรุนแรงทั้งหมด ($\sum_j \text{sev}_j$) ในเคสนั้น มิใช่ขึ้นอยู่กับจำนวนรหัสที่ตรวจพบเพียงลำพัง

สำหรับชุดข้อมูลของงานวิจัยนี้ สามารถแสดงได้ว่ากลไกดังกล่าวไม่ถูกกระตุ้นเลย เนื่องจากอนุกรมวิธานกำหนดระดับความรุนแรงไว้ในสเกล 1–5 และจำนวนรหัสต่อเคสสูงสุดเท่ากับ 6 รหัส (ชุดทดสอบสูงสุด 5 รหัส เฉลี่ย 1.89 รหัสต่อเคส) เมื่อค้นหาค่าต่ำสุดที่เป็นไปได้ทั้งหมดภายใต้ข้อจำกัดนี้ พบว่าค่า $P_{\text{smoothed}}$ ที่ต่ำที่สุดเท่ากับ 0.0476 ซึ่งเกิดขึ้นในกรณี $n = 6$ ที่มีระดับความรุนแรง $(1, 5, 5, 5, 5, 5)$ ค่านี้ยังสูงกว่าขอบล่าง 0.01 อยู่ประมาณ 4.8 เท่า กลไก prior floor จึงทำหน้าที่เป็นมาตรการความปลอดภัยเชิงโครงสร้าง (structural safeguard) เพื่อรองรับกรณีสุดโต่ง (edge cases) ที่อาจเกิดขึ้นหากมีการขยายอนุกรมวิธานหรือปรับสเกลความรุนแรงในอนาคต มากกว่าจะส่งผลเปลี่ยนแปลงค่าน้ำหนักในเคสปกติของงานวิจัยนี้

### 2.4.3 BERT และ Transformer Architecture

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

ตัวอย่างลักษณะนี้ใช้ตรวจว่าการเติมคำปฏิเสธเปลี่ยนการคาดการณ์ของโมเดลอย่างเหมาะสมหรือไม่
งานดังกล่าวรายงานว่าโมเดลภาษาที่ทดสอบยังมีความเปราะบางต่อคำปฏิเสธในบางบริบท
จึงไม่ควรสรุปแบบเหมารวมว่าโมเดล “ไม่เข้าใจ” คำปฏิเสธทุกกรณี
```

**Negated Probes**

Kassner & Schütze (2020) ทดสอบด้วย negated factual probes:

```
Positive: "Birds can [MASK]" → "fly" ✓
Negated: "Birds cannot [MASK]" → "fly" ✗ (ยังตอบ "fly")

→ ผลการทดสอบสะท้อนข้อจำกัดของการประมวลผลคำปฏิเสธในบางบริบท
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
- เป็นมาตรฐานฉบับปรับปรุงที่มีโครงสร้างการจำแนกและการเข้ารหัสเป็นลำดับชั้นมากขึ้น
- รองรับการต่อยอดข้อมูลสุขภาพหลายมิติ รวมถึงบริบทที่เกี่ยวข้องกับสุขภาพ

ในงานวิจัยนี้ ICD-10/ICD-11 ใช้เป็นกรอบอ้างอิงทางคลินิกเท่านั้น ส่วน taxonomy ที่ใช้ทดลอง
เป็น taxonomy ที่ผู้วิจัยจัดทำขึ้นเองและมีทั้งกลุ่มปัญหาสังคมกับรหัสอ้างอิงทางคลินิก
จึงไม่ควรตีความว่าเป็นชุดรหัส ICD อย่างเป็นทางการ

### 2.6.2 Taxonomy ปัญหาสังคมในงานวิจัยนี้

**โครงสร้าง:**
```
34 กลุ่มปัญหาหลัก
  ├─ 01: ปัญหาคู่สมรสและการครองเรือน
  │   ├─ 0101: ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส
  │   ├─ 0102: การใช้ความรุนแรงระหว่างคู่สมรส
  │   └─ ...
  ├─ 16: ปัญหาสารเสพติด
  │   ├─ 1601: การใช้สุราและแอลกอฮอล์
  │   ├─ 1602: ยาเสพติดชนิดอื่น
  │   └─ ...
  └─ T74: ความรุนแรง/ทารุณกรรม

รวม 202 รหัสย่อย
```

**ตัวอย่างการแมปเชิงแนวคิด:**
```
Case: "บิดาเลี้ยงดื่มสุรา บางครั้งทำร้ายครอบครัว"

  - 1601: การใช้สุราและแอลกอฮอล์ (คำสำคัญที่เกี่ยวข้อง เช่น "ดื่มสุรา")
  - T74: กลุ่มอาการจากการถูกทารุณกรรม (ต้องพิจารณาหลักฐานถ้อยคำและบริบทว่าเป็นการถูกกระทำ)
```

อนึ่ง taxonomy นี้เป็น taxonomy ที่ผู้วิจัยจัดทำเพื่อการทดลอง โดยอ้างอิงแนวคิดและ
รหัสทางคลินิกบางส่วน แต่ไม่ใช่ชุดรหัส ICD-10 หรือ ICD-11 อย่างเป็นทางการ ดังนั้นชื่อและ
รหัสภายใน เช่น `1601` และ `T74` ต้องตีความตามไฟล์ `data/problem_codes.json` ของงานวิจัยนี้
ไม่ใช่การอ้างความหมายแทนรหัสมาตรฐานของ WHO โดยตรง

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

ใน implementation ปัจจุบัน gate ไม่ได้เลือกค่าคงที่จากตาราง 4 ระดับ แต่คำนวณเป็นค่าต่อเนื่อง
จากสามองค์ประกอบ:

$$G_{\text{polarity}} = G_{\text{neg}} \times G_{\text{len}} \times G_{\text{sub}}$$

โดยมีรายละเอียดดังนี้:
- $G_{\text{neg}} = \operatorname{clip}(1 - \lambda_{\text{neg}} r_{\text{neg}},\ 0.1,\ 1.0)$ เมื่อ $r_{\text{neg}}$ คือสัดส่วนคำสำคัญที่พบคำปฏิเสธในหน้าต่างบริบท และงานนี้กำหนด `NEG_LAMBDA = 0.6`
- $G_{\text{len}} = \min\left(1,\log_{10}(L/10+1)+0.5\right)$ เมื่อ $L$ คือจำนวนอักขระของข้อความ
- $G_{\text{sub}}$ ลดลงเป็น `0.85` เมื่อกล่าวถึงบุคคลอื่น หรือ `0.70` เมื่ออยู่ในกรอบการรายงาน/การบอกเล่า โดยใช้เงื่อนไขกับปัญหาที่มี severity ตั้งแต่ 3 ขึ้นไป

ดังนั้นค่าของ gate ขึ้นกับข้อความ ปัญหาที่กำลังพิจารณา และพารามิเตอร์ของ configuration
ไม่ควรแทนด้วยค่า `0.30`, `0.50` หรือ `0.70` แบบตายตัวสำหรับทุกกรณี ส่วนการประเมินผล
ของ gate ในงานวิจัยนี้เป็นการปิด/เปิด `NEG_ENABLE` ในชุดกรณีทดสอบเดียวกัน ไม่ใช่การยืนยันว่า
ค่าดังกล่าวเป็นประสิทธิภาพทั่วไปของระบบทุกบริบท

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

มีนิยามที่ใช้กันทั้งแบบ gain เชิงเส้นและแบบ exponential gain ในงานวิจัยนี้ใช้แบบหลัง:

$$\text{DCG}@K = \sum_{i=1}^{K} \frac{2^{\text{rel}_i}-1}{\log_2(i + 1)}$$

- $\text{rel}_i$ = ระดับความเกี่ยวข้องของเอกสารที่อันดับ $i$ (งานนี้ใช้ระดับ 0–2 จาก qrels)
- $2^{\text{rel}_i}-1$ = gain ที่เพิ่มตามระดับความเกี่ยวข้อง
- $\log_2(i+1)$ = ตัวลดทอนตามอันดับ

**nDCG (Normalized):**

$$\text{nDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$$

- IDCG = DCG ของการจัดอันดับที่สมบูรณ์แบบ

**ตัวอย่าง:**

```
Query: "ปัญหาครอบครัว"
มีเอกสารที่เกี่ยวข้องจริง 2 เอกสาร: A (ระดับ 2) และ B (ระดับ 1)

Ideal ranking: A(2), B(1), D(0)
IDCG@3 = 3/log₂(2) + 1/log₂(3) ≈ 3.63

System ranking: B(1), A(2), D(0)
DCG@3 = 1/log₂(2) + 3/log₂(3) ≈ 2.89

nDCG@3 ≈ 2.89 / 3.63 = 0.797

→ ตัวอย่างนี้สะท้อนว่าการวางเอกสารระดับความเกี่ยวข้องสูงไว้ลำดับหลังทำให้ nDCG ลดลง
```

### 2.8.2 MAP (Mean Average Precision)

**Average Precision** สำหรับ query หนึ่ง:

$$\text{AP} = \frac{1}{|\text{Rel}|} \sum_{k=1}^{N} P(k) \times \text{rel}(k)$$

เมื่อ:
- $P(k)$ = precision ที่อันดับ $k$
- $\text{rel}(k)$ = 1 ถ้าเอกสารที่ $k$ เกี่ยวข้อง, 0 ถ้าไม่
- $|\text{Rel}|$ = จำนวนเอกสารที่เกี่ยวข้องทั้งหมดตามชุด qrels ที่กำหนด

ในการประเมินของงานวิจัยนี้ AP ใช้จำนวนเอกสารที่เกี่ยวข้องทั้งคลังจาก automated corpus qrels
เป็นตัวหารเดียวกันทุกกลยุทธ์ ไม่ใช่จำนวนเอกสารที่บังเอิญปรากฏในผลลัพธ์ top-$K$ ของแต่ละกลยุทธ์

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

MRR = (1.00 + 0.33 + 0.50) / 3 ≈ 0.61

→ ค่า 0.61 คือ reciprocal rank เฉลี่ย ไม่ใช่อันดับเฉลี่ยโดยตรง
```

### 2.8.4 Inter-Rater Reliability

**Cohen's Kappa:**

$$\kappa = \frac{p_o - p_e}{1 - p_e}$$

- $p_o$ = observed agreement
- $p_e$ = expected agreement by chance

Landis & Koch (1977) เสนอเกณฑ์เชิงพรรณนาเพื่อช่วยตีความค่า $\kappa$:
- $\kappa < 0.20$: slight agreement
- $\kappa = 0.21$–$0.40$: fair
- $\kappa = 0.41$–$0.60$: moderate
- $\kappa = 0.61$–$0.80$: substantial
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

## เอกสารอ้างอิงประจำบทที่ 2 (References - APA 7th Edition)

กรมการแพทย์ กระทรวงสาธารณสุข. (2560). *คู่มือมาตรฐานการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์*. สำนักงานกิจการโรงพิมพ์องค์การสงเคราะห์ทหารผ่านศึก.

กรมสุขภาพจิต กระทรวงสาธารณสุข. (2561). *คู่มือการใช้แบบประเมินและคัดกรองปัญหาสุขภาพจิต*. กรมสุขภาพจิต.

ศจีพรรณ กาญจน-อัคคี. (2554). *งานสังคมสงเคราะห์ทางการแพทย์* (พิมพ์ครั้งที่ 3). สำนักพิมพ์มหาวิทยาลัยธรรมศาสตร์.

Chapman, W. W., Bridewell, W., Hanbury, P., Cooper, G. F., & Buchanan, B. G. (2001). A simple algorithm for identifying negated findings and diseases in discharge summaries. *Journal of Biomedical Informatics*, 34(5), 301–310. https://doi.org/10.1006/jbin.2001.1029

Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. In *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 758–759). https://doi.org/10.1145/1571941.1572114

Devlin, J., Chang, M. W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. In *Proceedings of the 2019 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long and Short Papers)* (pp. 4171–4186). https://doi.org/10.18653/v1/N19-1423

Dodge, J., Ilharco, G., Schwartz, R., Farhadi, A., Hajishirzi, H., & Smith, N. (2020). Fine-tuning pretrained language models: Weight initializations, data orders, and early stopping. *arXiv preprint arXiv:2002.06305*. https://doi.org/10.48550/arXiv.2002.06305

Ettinger, A. (2020). What BERT is not: Lessons from a new suite of psycholinguistic diagnostics for language models. *Transactions of the Association for Computational Linguistics*, 8, 34–48. https://doi.org/10.1162/tacl_a_00298

Fleiss, J. L. (1971). Measuring nominal scale agreement among many raters. *Psychological Bulletin*, 76(5), 378–382. https://doi.org/10.1037/h0031619

Furnas, G. W., Landauer, T. K., Gomez, L. M., & Dumais, S. T. (1987). The vocabulary problem in human-system communication. *Communications of the ACM*, 30(11), 964–971. https://doi.org/10.1145/32206.32212

Gao, L., Ma, X., Lin, J., & Callan, J. (2023). Precise zero-shot dense retrieval without relevance labels. In *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 1762–1777). https://doi.org/10.18653/v1/2023.acl-long.99

Gehlert, S., & Browne, T. (Eds.). (2019). *Handbook of health social work* (3rd ed.). John Wiley & Sons.

Harkema, H., Dowling, J. N., Thornblade, T., & Chapman, W. W. (2009). ConText: An algorithm for determining negation, experiencer, and temporality in clinical notes. *Journal of Biomedical Informatics*, 42(5), 839–851. https://doi.org/10.1016/j.jbi.2009.05.002

Hepworth, D. H., Rooney, R. H., Rooney, G. D., & Strom-Gottfried, K. (2017). *Direct social work practice: Theory and skills* (10th ed.). Cengage Learning.

Hochreiter, S., & Schmidhuber, J. (1997). Long short-term memory. *Neural Computation*, 9(8), 1735–1780. https://doi.org/10.1162/neco.1997.9.8.1735

Johnson, A. E., Pollard, T. J., Shen, L., Lehman, L. W. H., Feng, M., Ghassemi, M., Moody, B., Szolovits, P., Celi, L. A., & Mark, R. G. (2016). MIMIC-III, a freely accessible critical care database. *Scientific Data*, 3(1), 160035. https://doi.org/10.1038/sdata.2016.35

Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., & Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP)* (pp. 6769–6781). https://doi.org/10.18653/v1/2020.emnlp-main.550

Kassner, N., & Schütze, H. (2020). Negated and misprimed probes for pretrained language models: Birds can talk, but cannot fly. In *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics* (pp. 7811–7818). https://doi.org/10.18653/v1/2020.acl-main.698

Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159–174. https://doi.org/10.2307/2529310

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems*, 33, 9459–9474.

Li, F., & Yu, H. (2020). ICD coding from clinical text using multi-filter residual convolutional neural network. In *Proceedings of the AAAI Conference on Artificial Intelligence*, 34(05), 8180–8187. https://doi.org/10.1609/aaai.v34i05.6331

Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). Effective convolutional attention network for multi-label clinical document classification. In *Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing* (pp. 5941–5953). https://doi.org/10.18653/v1/2021.emnlp-main.481

Lowphansirikul, L., Polpanumas, C., Jantrakulchai, N., & Vateekul, P. (2021). WangchanBERTa: Pretrained language model for Thai diverse domains. *arXiv preprint arXiv:2101.09635*. https://doi.org/10.48550/arXiv.2101.09635

Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to information retrieval*. Cambridge University Press. https://doi.org/10.1017/CBO9780511809071

Mikolov, T., Chen, K., Corrado, G., & Dean, J. (2013). Efficient estimation of word representations in vector space. *arXiv preprint arXiv:1301.3781*. https://doi.org/10.48550/arXiv.1301.3781

Morante, R., & Daelemans, W. (2012). ConanDoyle-neg: Annotation of negation cues and their scope in Conan Doyle stories. In *Proceedings of the Eighth International Conference on Language Resources and Evaluation (LREC'12)* (pp. 1563–1568).

Mullenbach, J., Wiegreffe, S., Duke, J., Sun, J., & Eisenstein, J. (2018). Explainable prediction of medical codes from clinical text. In *Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long Papers)* (pp. 1101–1111). https://doi.org/10.18653/v1/N18-1100

Pipatanakul, K., Pora, P., Siripornpibul, P., Suwannagate, S., & Chuangsuwanich, E. (2024). Typhoon: Thai large language models. *arXiv preprint arXiv:2412.13702*.

Ponte, J. M., & Croft, W. B. (1998). A language modeling approach to information retrieval. In *Proceedings of the 21st Annual International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 275–281). https://doi.org/10.1145/290941.291008

Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. In *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP)* (pp. 3982–3992). https://doi.org/10.18653/v1/D19-1410

Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond the imitation game: Quantifying and extrapolating the capabilities of language models. In *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics* (pp. 444–456). https://doi.org/10.18653/v1/2020.acl-main.414

Robertson, S. E., Walker, S., Jones, S., Hancock-Beaulieu, M. M., & Gatford, M. (1994). Okapi at TREC-3. *NIST Special Publication*, 500(225), 109–126.

Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends® in Information Retrieval*, 3(4), 333–389. https://doi.org/10.1561/1500000019

Royce, D., Thyer, B. A., & Padgett, D. K. (2016). *Program evaluation: An introduction to an evidence-based approach* (6th ed.). Cengage Learning.

Schroff, F., Kalenichenko, D., & Philbin, J. (2015). FaceNet: A unified embedding for face recognition and clustering. In *Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR)* (pp. 815–823). https://doi.org/10.1109/CVPR.2015.7298682

Shrout, P. E., & Fleiss, J. L. (1979). Intraclass correlations: Uses in assessing rater reliability. *Psychological Bulletin*, 86(2), 420–428. https://doi.org/10.1037/0033-2909.86.2.420

Sparck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation*, 28(1), 11–21. https://doi.org/10.1108/eb026526

Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is all you need. *Advances in Neural Information Processing Systems*, 30, 5998–6008.

World Health Organization. (1992). *The ICD-10 classification of mental and behavioural disorders: Clinical descriptions and diagnostic guidelines*. World Health Organization.

World Health Organization. (2019). *International statistical classification of diseases and related health problems (11th ed.)*. World Health Organization. https://icd.who.int/

Xiao, S., Liu, Z., Zhang, P., & Muennighoff, N. (2023). C-Pack: Packaged resources to advance general Chinese embedding. *arXiv preprint arXiv:2309.07597*. https://doi.org/10.48550/arXiv.2309.07597

Zhai, C., & Lafferty, J. (2001). A study of smoothing methods for language models applied to ad hoc information retrieval. In *Proceedings of the 24th Annual International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 334–342). https://doi.org/10.1145/383952.384019
