# สรุปภาษาไทย: การทำงานของค่าต่างๆ ใน H2L V6

## 🎯 คำตอบโดยตรง

**ค่าเหล่านี้คงที่ต่อปัญหา ไม่ใช่ต่อเอกสาร:**
- ✅ `P(p)` — Prior Probability
- ✅ `IDF(p)` — Document Specificity  
- ✅ `G_polarity` — Sentence Polarity (G_neg × G_len × G_sub)
- ✅ `KL_penalty` — Concentration Penalty
- ✅ `C(p|q)` — Calibrated Confidence
- ✅ `w_i` — Co-occurrence Weight
- ✅ `α_eff` — Effective Alpha

**ค่าเดียวที่เปลี่ยนต่อเอกสาร:**
- ⚡ `P(d|p)` — Document-Problem Probability

---

## 📐 สามระดับการคำนวณ

### ระดับ 1: Query/Case Level (คำนวณครั้งเดียวต่อ case)

```
Input: ผู้ป่วยไม่มีเงิน ทำให้เครียดมาก คิดอยากตายบ้าง
Detected: P01_poverty (sev=4, conf=0.85), P05_suicide (sev=5, conf=0.75)
```

| ค่า | สูตร | ผลลัพธ์ | ความหมาย |
|-----|------|---------|----------|
| **P(p)** | `(sev + μ·P_bg) / (Σsev + μ)` | P01: 0.4545<br>P05: 0.5455 | น้ำหนักของแต่ละปัญหา (severity-weighted) |
| **H_severity** | `-Σ P(p)·log₂ P(p)` | 0.994 | ความกระจายของปัญหา (0=มุ่งเน้น, high=กระจาย) |
| **KL_penalty** | `Σ P(p)·log(P(p)/uniform)` | 0.004 | โทษเมื่อ prior เบ้มาก (0=uniform, high=concentrated) |
| **α_adaptive** | `α₀·2·σ(γ·\|P\|+δ·avg_conf)` | 1.026 | Alpha ที่ปรับตามบริบท (2 problems, avg_conf=0.80) |
| **α_eff** | `α_adaptive·(1+δH)·(1-κKL)` | 1.535 | Alpha สุดท้ายหลัง regularization |
| **P(rel\|profile)** | `Σ P(p)·confidence` | 0.898 | Bayesian prior ว่าเอกสารจะเกี่ยวข้อง |

**👉 ค่าเหล่านี้คำนวณครั้งเดียว ใช้กับเอกสารทุกฉบับในกรณีนี้**

---

### ระดับ 2: Problem Level (คำนวณครั้งเดียวต่อปัญหา)

#### Problem P01 (poverty):

| ค่า | สูตร | ผลลัพธ์ | ความหมาย |
|-----|------|---------|----------|
| **C(p\|q)** | `P(p\|q)^(1/T_i)` | 0.817 | Calibrated confidence (amplified เพราะ sev=4) |
| **IDF(p)** | `log(1 + N/(1+DF))` | 2.474 | ค่าความหายาก (DF=45 → ค่อนข้างพบบ่อย) |
| **G_neg** | `1 - λ·neg_ratio` | 1.0 | ไม่โดนปฏิเสธ ("ไม่มีเงิน" ∈ TONE_EXCEPTIONS) |
| **G_len** | `log₁₀(len/10+1)+0.5` | 1.0 | Query ยาวพอ (48 chars) |
| **G_sub** | `λ if other_subject` | 1.0 | ผู้ป่วยเป็นประธาน (ไม่ใช่คนอื่น) |
| **w_i** | `1 + γ·avg_sim` | 1.105 | น้ำหนักจาก co-occurrence กับ P05 |

#### Problem P05 (suicide):

| ค่า | ผลลัพธ์ | ความหมาย |
|-----|---------|----------|
| **C(p\|q)** | 0.563 | Dampened เพราะ sev สูง (5) แต่ conf ปานกลาง (0.75) |
| **IDF(p)** | 3.0 | Saturated! (DF=8 → หายากมาก) |
| **G_polarity** | 1.0 | ไม่โดนปฏิเสธ, query ยาวพอ, ประธานถูกต้อง |
| **w_i** | 1.105 | เหมือน P01 |

**👉 ค่าเหล่านี้คำนวณครั้งเดียวต่อปัญหา ใช้กับเอกสารทุกฉบับ**

---

### ระดับ 3: Document Level (คำนวณทุกครั้งต่อเอกสาร)

#### Doc A: "แนวทางช่วยเหลือผู้ยากไร้ โปรแกรมสวัสดิการสังคม"

```
Embedding similarity:
  sim(doc_A, P01_poverty) = 0.72   ← สูง! เกี่ยวกับความยากจน
  sim(doc_A, P05_suicide) = 0.45   ← ปานกลาง
```

| ปัญหา | P(d\|p) | Φ_i | w·Φ | คำอธิบาย |
|-------|---------|-----|-----|----------|
| P01 | **0.963** | 0.822 | 0.908 | Match ดีมาก (semantic + keyword) |
| P05 | 0.578 | 0.578 | 0.639 | Match ปานกลาง |

```
Σ(w·Φ) = 1.547
mean = 1.547 / 2 = 0.774
exponent = 1.535 × 0.774 = 1.187
boost = exp(1.187) = 3.279

S_final = 0.75 × 3.279 × 0.898 = 2.209
```

#### Doc B: "การประเมินความเสี่ยงการฆ่าตัวตาย และการป้องกัน"

```
Embedding similarity:
  sim(doc_B, P01_poverty) = 0.50   ← ปานกลาง
  sim(doc_B, P05_suicide) = 0.82   ← สูงมาก! เกี่ยวกับ suicide
```

| ปัญหา | P(d\|p) | Φ_i | w·Φ |
|-------|---------|-----|-----|
| P01 | 0.822 | 0.822 | 0.908 |
| P05 | **0.986** | 0.775 | 0.857 |

```
Σ(w·Φ) = 1.765
mean = 0.883
boost = exp(1.535 × 0.883) = 3.876

S_final = 0.82 × 3.876 × 0.898 = 2.854  ← อันดับ 1! 🥇
```

#### Doc C: "วิธีบริหารเวลาให้มีประสิทธิภาพ"

```
Embedding similarity:
  sim(doc_C, P01) = 0.20   ← ต่ำ
  sim(doc_C, P05) = 0.15   ← ต่ำมาก
```

| ปัญหา | P(d\|p) | Φ_i | w·Φ |
|-------|---------|-----|-----|
| P01 | 0.15 | 0.578 | 0.639 |
| P05 | 0.08 | 0.503 | 0.556 |

```
Σ(w·Φ) = 1.195
boost = 2.502
S_final = 0.45 × 2.502 × 0.898 = 1.011  ← ต่ำสุด
```

---

## 🔄 สรุปภาพรวม

```
┌────────────────────────────────────────────────────────────┐
│          QUERY LEVEL (คำนวณครั้งเดียวต่อ case)             │
├────────────────────────────────────────────────────────────┤
│  P(P01) = 0.4545        H = 0.994         α_eff = 1.535  │
│  P(P05) = 0.5455        KL = 0.004        P(rel) = 0.898 │
└────────────────────────────────────────────────────────────┘
                            ↓
┌────────────────────────────────────────────────────────────┐
│       PROBLEM LEVEL (คำนวณครั้งเดียวต่อปัญหา)              │
├────────────────────────────────────────────────────────────┤
│  P01: C=0.817, IDF=2.474, G=1.0, w=1.105                 │
│  P05: C=0.563, IDF=3.0,   G=1.0, w=1.105                 │
└────────────────────────────────────────────────────────────┘
                            ↓
┌────────────────────────────────────────────────────────────┐
│       DOCUMENT LEVEL (คำนวณทุกครั้งต่อเอกสาร)              │
├────────────────────────────────────────────────────────────┤
│  Doc A:  P(A|P01)=0.963, P(A|P05)=0.578 → S=2.209       │
│  Doc B:  P(B|P01)=0.822, P(B|P05)=0.986 → S=2.854 🥇    │
│  Doc C:  P(C|P01)=0.15,  P(C|P05)=0.08  → S=1.011       │
└────────────────────────────────────────────────────────────┘
```

---

## 💡 ข้อสังเกตสำคัญ

### 1. ทำไม P(d|p) เท่านั้นที่เปลี่ยนต่อเอกสาร?

เพราะ:
- **P(p)** ขึ้นกับ severity ของปัญหา → เหมือนกันทุกเอกสาร
- **IDF(p)** ขึ้นกับ keywords ของปัญหา → เหมือนกันทุกเอกสาร
- **G_polarity** ขึ้นกับ query text + problem keywords → เหมือนกันทุกเอกสาร
- **P(d|p)** ขึ้นกับ **document embedding** → แตกต่างกันแต่ละเอกสาร ✓

### 2. Performance Optimization

```python
# ❌ ไม่มี cache (ช้า)
for doc in 50_documents:
    P_p = calculate_problem_prior(problems)      # คำนวณซ้ำ 50 ครั้ง!
    IDF = calculate_idf_weight(problem)          # คำนวณซ้ำ 50 ครั้ง!
    score = final_score(doc, P_p, IDF, ...)

# ✅ มี cache (เร็ว 3x)
P_p = calculate_problem_prior(problems)          # คำนวณครั้งเดียว
IDF = {p: calculate_idf_weight(p) for p in problems}  # คำนวณครั้งเดียว
for doc in 50_documents:
    P_d_p = calculate_similarity(doc, problem)   # แค่นี้เท่านั้นที่เปลี่ยน
    score = final_score(doc, P_p, IDF, P_d_p, ...)
```

### 3. ทำไม Doc B ชนะ?

```
Doc B ได้คะแนนสูงสุดเพราะ:

1. P(B|P05) = 0.986  ← Match กับ suicide problem สูงมาก
2. P05 มี IDF = 3.0  ← Rare problem (discriminative signal แรง)
3. P(P05) = 0.5455   ← Prior สูงกว่า P01 เล็กน้อย
4. S_rerank = 0.82   ← Reranker ก็ให้คะแนนสูงอยู่แล้ว

→ Boost = 3.876 (สูงที่สุด)
→ S_final = 2.854 🥇
```

Doc A แม้จะ match P01 ได้ดี (0.963) แต่:
- P01 มี IDF ต่ำกว่า (2.474 vs 3.0)
- Match กับ P05 ได้แค่ 0.578 (ปานกลาง)
- → Boost = 3.279 (ต่ำกว่า Doc B)

### 4. V5 vs V6: Product vs Weighted Sum

**V5 (Product)**: `Φ = C × P(d|p) × P(p) × IDF × G_neg`
```
ถ้า P(d|p) = 0.1 (ต่ำ)
→ Φ = 0.8 × 0.1 × 0.5 × 2.0 × 1.0 = 0.08  ← ค่าเดียวทำให้ต่ำมาก!
```

**V6 (Weighted Sum)**: `Φ = 0.35×C + 0.30×P(d|p) + 0.15×P(p) + ...`
```
ถ้า P(d|p) = 0.1
→ Φ = 0.35×0.8 + 0.30×0.1 + 0.15×0.5 + 0.10×0.8 + 0.10×1.0
    = 0.28 + 0.03 + 0.075 + 0.08 + 0.10
    = 0.565  ← ยังคงมีค่าอยู่! (ไม่ถูก zero out)
```

---

## 🎓 สำหรับวิทยานิพนธ์

### Table 1: ระดับการคำนวณและจำนวนครั้ง

| ระดับ | ตัวอย่าง | จำนวนการคำนวณ | Complexity |
|-------|----------|----------------|------------|
| Query | P(p), H, KL, α_eff | 1 ครั้งต่อ case | O(k) |
| Problem | C(p\|q), IDF, G_polarity | k ครั้งต่อ case | O(k²) |
| Document | P(d\|p), Φ_i | k×n ครั้ง | O(kn) |

โดย k = จำนวนปัญหา, n = จำนวนเอกสาร

### Table 2: ความสำคัญของแต่ละค่า

| ค่า | น้ำหนักใน Φ | Impact | ทฤษฎีพื้นฐาน |
|-----|-------------|--------|--------------|
| **C(p\|q)** | 0.35 | สูงสุด | Platt scaling (1999) |
| **P(d\|p)** | 0.30 | สูง | Query likelihood (Ponte & Croft 1998) |
| **P(p)** | 0.15 | ปานกลาง | Dirichlet smoothing (Zhai & Lafferty 2001) |
| **IDF(p)** | 0.10 | ปานกลาง | Robertson & Sparck Jones (1976) |
| **G_neg** | 0.10 | ปานกลาง | Negation scope analysis |

### Figure: Information Flow

```
┌─────────────┐
│   Query     │  "ผู้ป่วยไม่มีเงิน..."
└──────┬──────┘
       │
       ↓
┌─────────────────────────────────────────────┐
│  Problem Detection (L1 + L2)                │
│  • P01_poverty (sev=4, conf=0.85)          │
│  • P05_suicide (sev=5, conf=0.75)          │
└──────┬──────────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────────┐
│  Query-Level Processing (once)              │
│  • P(p) — Dirichlet smoothing               │
│  • H, KL — Distribution metrics             │
│  • α_eff — Adaptive scaling                 │
└──────┬──────────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────────┐
│  Problem-Level Processing (per problem)     │
│  • C(p|q) — Severity calibration            │
│  • IDF(p) — Rarity weight                   │
│  • G_polarity — Negation/Subject analysis   │
└──────┬──────────────────────────────────────┘
       │
       ↓
┌─────────────────────────────────────────────┐
│  Document-Level Scoring (per document)      │
│  • P(d|p) — Semantic similarity             │
│  • Φ_i — Multi-granularity aggregation      │
│  • S_final — Log-linear combination         │
└─────────────────────────────────────────────┘
```

---

## 🔍 ตัวอย่างการใช้งาน

```python
from h2l.core import calculate_final_score_probabilistic, H2LConfigV3

# Setup
config = H2LConfigV3()
problems = [
    {"code": "P01", "severity": 4, "confidence": 0.85, "keywords": ["เงิน", "ยากจน"]},
    {"code": "P05", "severity": 5, "confidence": 0.75, "keywords": ["ตาย", "ฆ่าตัวตาย"]}
]
query_text = "ผู้ป่วยไม่มีเงิน ทำให้เครียดมาก คิดอยากตายบ้าง"

# Precompute query-level and problem-level values (once per case)
from h2l.core import calculate_problem_prior, calculate_adaptive_alpha
from h2l.core import calculate_kl_concentration_penalty, calculate_bayesian_prior
from h2l.core import calibrate_confidence, calculate_idf_weight
from h2l.core import calculate_sentence_polarity, calculate_co_occurrence_weights

priors = calculate_problem_prior(problems, config)
alpha_eff = calculate_adaptive_alpha(problems, config)
# ... (ดูใน H2L_VALUE_HIERARCHY.md สำหรับโค้ดเต็ม)

# Score each document
for doc in candidate_documents:
    score, breakdown = calculate_final_score_probabilistic(
        rerank_score=doc.score,
        problems=problems,
        doc_embedding=doc.embedding,
        problem_embeddings=problem_embeddings,
        query_text=query_text,
        config=config,
        precomputed=precomputed_cache  # ใช้ค่าที่ cache ไว้
    )
    
    print(f"Doc {doc.id}: {score:.3f}")
    print(f"  Boost: {breakdown['boost']:.3f}")
    print(f"  Factors: {breakdown['factors']}")
```

---

**สรุป**: ค่าส่วนใหญ่คงที่ต่อปัญหา มีเพียง **P(d|p)** เท่านั้นที่เปลี่ยนต่อเอกสาร ทำให้ประหยัดการคำนวณได้มาก (3× faster) โดยใช้ precomputed cache
