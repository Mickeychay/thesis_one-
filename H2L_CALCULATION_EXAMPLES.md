# H2L V6 Calculation Examples
## ตัวอย่างการคำนวณและแปลงค่าแบบ Step-by-Step

---

## 📊 Scenario: Case ตัวอย่าง

**Query**: "ผู้ป่วยไม่มีเงิน ทำให้เครียดมาก คิดอยากตายบ้าง"

**Detected Problems**:
1. `P01_poverty` (ความยากจน) — severity = 4, confidence = 0.85
2. `P05_suicide_risk` (ความคิดฆ่าตัวตาย) — severity = 5, confidence = 0.75

**Retrieved Documents**: 3 เอกสาร
- Doc A: "แนวทางช่วยเหลือผู้ยากไร้ โปรแกรมสวัสดิการสังคม"
- Doc B: "การประเมินความเสี่ยงการฆ่าตัวตาย และการป้องกัน"
- Doc C: "วิธีบริหารเวลาให้มีประสิทธิภาพ"

---

## Step 1: คำนวณค่าระดับ Query (คำนวณครั้งเดียวต่อ case)

### 1.1 Problem Prior — P(p) (Dirichlet Smoothing)

**สูตร**:
```
P_smoothed(p_i) = (sev_i + μ·P_bg) / (Σsev + μ)
```

**การคำนวณ**:
```
μ = 2.0                    # DIRICHLET_MU
P_bg = 1/2 = 0.5           # uniform over 2 problems
Σsev = 4 + 5 = 9

P(P01) = (4 + 2.0×0.5) / (9 + 2.0)
       = (4 + 1.0) / 11
       = 5.0 / 11
       = 0.4545

P(P05) = (5 + 2.0×0.5) / (9 + 2.0)
       = (5 + 1.0) / 11
       = 6.0 / 11
       = 0.5455

✓ ตรวจสอบ: 0.4545 + 0.5455 = 1.0 ✓
```

**ผลลัพธ์**:
- `P(P01_poverty) = 0.4545`
- `P(P05_suicide_risk) = 0.5455`

---

### 1.2 Shannon Entropy — H_severity

**สูตร**:
```
H = -Σ P(p_i) · log₂ P(p_i)
```

**การคำนวณ**:
```
H = -[0.4545 × log₂(0.4545) + 0.5455 × log₂(0.5455)]
  = -[0.4545 × (-1.138) + 0.5455 × (-0.874)]
  = -[-0.517 + -0.477]
  = -(-0.994)
  = 0.994
```

**ผลลัพธ์**: `H_severity = 0.994` (ใกล้ 1.0 = ค่อนข้าง uniform)

---

### 1.3 KL Divergence Penalty

**สูตร**:
```
KL(P || U) = Σ P(p_i) · log(P(p_i) / uniform)
           = Σ P(p_i) · log(k · P(p_i))
```

**การคำนวณ**:
```
k = 2 (จำนวนปัญหา)
uniform = 1/2 = 0.5

KL = 0.4545 × ln(0.4545/0.5) + 0.5455 × ln(0.5455/0.5)
   = 0.4545 × ln(0.909) + 0.5455 × ln(1.091)
   = 0.4545 × (-0.095) + 0.5455 × (0.087)
   = -0.043 + 0.047
   = 0.004

KL_penalty = min(0.004, 2.0) = 0.004
```

**ผลลัพธ์**: `KL_penalty = 0.004` (ต่ำมาก = prior ค่อนข้าง uniform)

---

### 1.4 Adaptive Alpha — α(C)

**สูตร**:
```
α(C) = α_base · 2 · σ(γ·|P| + δ·avg_conf - z_center)
z_center = γ·2 + δ·0.7
```

**การคำนวณ**:
```
α_base = 1.0
γ = 0.3 (ADAPTIVE_ALPHA_GAMMA)
δ = 0.5 (ADAPTIVE_ALPHA_DELTA)

|P| = 2
avg_conf = (0.85 + 0.75) / 2 = 0.80

z_center = 0.3×2 + 0.5×0.7 = 0.6 + 0.35 = 0.95
z = 0.3×2 + 0.5×0.80 - 0.95
  = 0.6 + 0.4 - 0.95
  = 0.05

σ(0.05) = 1 / (1 + e^(-0.05))
        = 1 / (1 + 0.951)
        = 1 / 1.951
        = 0.5128

α_adaptive = 1.0 × 2 × 0.5128 = 1.026
```

**ผลลัพธ์**: `α_adaptive = 1.026` (ใกล้ base เพราะอยู่ใกล้ typical case)

---

### 1.5 Effective Alpha — α_eff

**สูตร**:
```
α_eff = α_adaptive · (1 + δ·H) · (1 - κ·KL)
```

**การคำนวณ**:
```
δ = 0.5 (ENTROPY_SCALE_DELTA)
κ = 0.15 (KL_KAPPA)

α_eff = 1.026 × (1 + 0.5×0.994) × (1 - 0.15×0.004)
      = 1.026 × (1 + 0.497) × (1 - 0.0006)
      = 1.026 × 1.497 × 0.9994
      = 1.535
```

**ผลลัพธ์**: `α_eff = 1.535`

---

### 1.6 Bayesian Prior — P(rel|profile)

**สูตร**:
```
P(rel|profile) = Σ P(p_i) · P(rel|p_i)
               = Σ P(p_i) · confidence_i
```

**การคำนวณ**:
```
relevance_prior = 0.4545 × 0.85 + 0.5455 × 0.75
                = 0.3863 + 0.4091
                = 0.7954

base = 0.5 (BAYESIAN_PRIOR_BASE)
P(rel|profile) = 0.5 + (1.0 - 0.5) × 0.7954
               = 0.5 + 0.3977
               = 0.8977
```

**ผลลัพธ์**: `P(rel|profile) = 0.898`

---

## Step 2: คำนวณค่าระดับ Problem (คำนวณครั้งเดียวต่อปัญหาในแต่ละ case)

### 2.1 Calibrated Confidence — C(p|q)

**สูตร**:
```
C(p|q) = P(p|q)^(1/T_i)
T_i = T_base + (1 - sev/sev_max) × T_range
```

**การคำนวณ Problem P01 (poverty)**:
```
P(p|q) = 0.85
severity = 4
max_severity = 5

T_base = 0.5
T_range = 1.5

T_1 = 0.5 + (1 - 4/5) × 1.5
    = 0.5 + 0.2 × 1.5
    = 0.5 + 0.3
    = 0.8

C(P01|q) = 0.85^(1/0.8)
         = 0.85^1.25
         = 0.8169
```

**การคำนวณ Problem P05 (suicide)**:
```
P(p|q) = 0.75
severity = 5

T_2 = 0.5 + (1 - 5/5) × 1.5
    = 0.5 + 0
    = 0.5

C(P05|q) = 0.75^(1/0.5)
         = 0.75^2.0
         = 0.5625
```

**ผลลัพธ์**:
- `C(P01|q) = 0.817` (amplified เล็กน้อย)
- `C(P05|q) = 0.563` (dampened เพราะ severity สูงแต่ confidence ไม่สูงมาก)

---

### 2.2 IDF Weight — IDF(p)

**สูตร**:
```
IDF(p) = log(1 + N / (1 + DF(p)))
```

**การคำนวณ Problem P01** (สมมติ DF = 45 เอกสาร):
```
N = 500
DF(P01) = 45 (ประมาณการจาก keywords)

IDF(P01) = log(1 + 500 / (1 + 45))
         = log(1 + 500 / 46)
         = log(1 + 10.87)
         = log(11.87)
         = 2.474

# Clamp to [0.5, 3.0]
IDF(P01) = min(3.0, max(0.5, 2.474)) = 2.474
```

**การคำนวณ Problem P05** (สมมติ DF = 8 เอกสาร):
```
DF(P05) = 8 (rare problem)

IDF(P05) = log(1 + 500 / (1 + 8))
         = log(1 + 500 / 9)
         = log(1 + 55.56)
         = log(56.56)
         = 4.035

# Clamp
IDF(P05) = min(3.0, 4.035) = 3.0  ← saturated!
```

**ผลลัพธ์**:
- `IDF(P01) = 2.474` (ค่อนข้างพบบ่อย)
- `IDF(P05) = 3.0` (หายาก → IDF สูงสุด)

---

### 2.3 Co-occurrence Weight — w_i

**สูตร**:
```
w_i = 1 + γ · avg_sim(p_i, other_problems)
```

**การคำนวณ** (สมมติ cosine similarity ระหว่าง embeddings):
```
γ = 0.3

sim(P01, P05) = 0.35  # พอมีความเกี่ยวข้อง (ปัญหาทางสังคม)

w_1 = 1 + 0.3 × 0.35 = 1 + 0.105 = 1.105
w_2 = 1 + 0.3 × 0.35 = 1 + 0.105 = 1.105
```

**ผลลัพธ์**:
- `w(P01) = 1.105`
- `w(P05) = 1.105`

---

### 2.4 Sentence Polarity — G_polarity

**สูตร**:
```
G_polarity = G_neg × G_len × G_sub
```

#### 2.4.1 G_neg (Negation Gate)

**Query**: "ผู้ป่วย**ไม่มี**เงิน ทำให้เครียดมาก คิดอยากตายบ้าง"

**P01 (poverty)** — keyword "ไม่มีเงิน" ตรงกับ tone exception:
```
keyword: "เงิน"
window (30 chars): "ผู้ป่วยไม่มีเงิน"
negation found: "ไม่มี"
tone exception: "ไม่มีเงิน" ∈ TONE_EXCEPTIONS

→ G_neg(P01) = 1.0 (bypass)
```

**P05 (suicide)** — keyword "ตาย":
```
keyword: "ตาย"
window: "คิดอยากตายบ้าง"
negation found: None

→ G_neg(P05) = 1.0 (no negation)
```

#### 2.4.2 G_len (Length Gate)

```
query_length = 48 chars

G_len = min(1.0, log₁₀(48/10 + 1) + 0.5)
      = min(1.0, log₁₀(5.8) + 0.5)
      = min(1.0, 0.763 + 0.5)
      = min(1.0, 1.263)
      = 1.0
```

#### 2.4.3 G_sub (Subject Gate)

```
Query contains: "ผู้ป่วย" ∈ SELF_SUBJECTS

→ G_sub(P01) = 1.0 (patient is the subject)
→ G_sub(P05) = 1.0
```

**ผลลัพธ์**:
- `G_polarity(P01) = 1.0 × 1.0 × 1.0 = 1.0`
- `G_polarity(P05) = 1.0 × 1.0 × 1.0 = 1.0`

---

## Step 3: คำนวณค่าระดับ Document (คำนวณต่อ document แต่ละฉบับ)

### 3.1 Document-Problem Probability — P(d|p)

**สมมติ embeddings** (pre-normalized):
```
doc_A_emb = [0.2, 0.8, 0.1, ...]  # เกี่ยวกับความยากจน
doc_B_emb = [0.1, 0.2, 0.9, ...]  # เกี่ยวกับการฆ่าตัวตาย
doc_C_emb = [0.7, 0.1, 0.05, ...] # เกี่ยวกับการจัดการเวลา

p01_emb = [0.25, 0.75, 0.05, ...]  # poverty
p05_emb = [0.05, 0.15, 0.85, ...]  # suicide
```

#### Doc A + P01 (poverty):
```
# 1. Semantic similarity
sim(doc_A, p01) = 0.2×0.25 + 0.8×0.75 + 0.1×0.05 + ...
                = 0.05 + 0.60 + 0.005
                ≈ 0.72

# 2. Keyword matching
P_kw(A, P01) = 2/3 = 0.67  # 2 out of 3 keywords matched

# 3. Gated fusion
gate = σ(5.0 × 0.72 - 1.5)
     = σ(3.6 - 1.5)
     = σ(2.1)
     = 0.891

P_sem = σ(0.72 / 0.1) = σ(7.2) ≈ 0.999

P_fused = 0.891 × 0.999 + (1 - 0.891) × 0.67
        = 0.890 + 0.073
        = 0.963

# 4. Margin-aware activation
Ω = σ((0.72 - 0.3) / 0.15)
  = σ(0.42 / 0.15)
  = σ(2.8)
  = 0.943

P(doc_A | P01) = max(0.963, 0.943) = 0.963
```

#### Doc B + P05 (suicide):
```
sim(doc_B, p05) = 0.82
P_kw(B, P05) = 0.80
gate = σ(5.0 × 0.82 - 1.5) = σ(2.6) = 0.931
P_sem = σ(0.82 / 0.1) = σ(8.2) ≈ 0.9997
P_fused = 0.931 × 0.9997 + 0.069 × 0.80 = 0.986
Ω = σ((0.82 - 0.3) / 0.15) = σ(3.47) = 0.970
P(doc_B | P05) = max(0.986, 0.970) = 0.986
```

#### Doc C (irrelevant):
```
P(doc_C | P01) = 0.15
P(doc_C | P05) = 0.08
```

---

## Step 4: Multi-Granularity Feature Aggregation — Φ_i

**สูตร** (V6 weighted sum):
```
Φ_i = w_detect × C(p|q) 
    + w_semantic × P(d|p) 
    + w_prior × P(p)
    + w_specificity × IDF_norm
    + w_negation × G_neg
```

**Weights**:
```
w_detect = 0.35
w_semantic = 0.30
w_prior = 0.15
w_specificity = 0.10
w_negation = 0.10
```

### Doc A + P01:
```
IDF_norm = (2.474 - 0.5) / (3.0 - 0.5) = 1.974 / 2.5 = 0.790

Φ(A, P01) = 0.35 × 0.817     # C(p|q)
          + 0.30 × 0.963     # P(d|p)
          + 0.15 × 0.4545    # P(p)
          + 0.10 × 0.790     # IDF
          + 0.10 × 1.0       # G_neg
          
          = 0.286 + 0.289 + 0.068 + 0.079 + 0.100
          = 0.822
```

### Doc B + P05:
```
IDF_norm = (3.0 - 0.5) / (3.0 - 0.5) = 1.0

Φ(B, P05) = 0.35 × 0.563     # C(p|q)
          + 0.30 × 0.986     # P(d|p)
          + 0.15 × 0.5455    # P(p)
          + 0.10 × 1.0       # IDF
          + 0.10 × 1.0       # G_neg
          
          = 0.197 + 0.296 + 0.082 + 0.100 + 0.100
          = 0.775
```

### Doc C (irrelevant):
```
Φ(C, P01) = 0.35×0.817 + 0.30×0.15 + 0.15×0.4545 + 0.10×0.790 + 0.10×1.0
          = 0.286 + 0.045 + 0.068 + 0.079 + 0.100
          = 0.578

Φ(C, P05) = 0.35×0.563 + 0.30×0.08 + 0.15×0.5455 + 0.10×1.0 + 0.10×1.0
          = 0.197 + 0.024 + 0.082 + 0.100 + 0.100
          = 0.503
```

---

## Step 5: Final Score Calculation

**สูตร**:
```
S_final = S_rerank × exp(α_eff × mean(w_i × Φ_i)) × P(rel|profile)
```

**Rerank scores** (สมมติ):
```
S_rerank(A) = 0.75
S_rerank(B) = 0.82
S_rerank(C) = 0.45
```

### Doc A:
```
Σ(w_i × Φ_i) = 1.105 × 0.822 + 1.105 × 0.578
             = 0.908 + 0.639
             = 1.547

n_problems = 2
mean = 1.547 / 2 = 0.7735

exponent = α_eff × mean
         = 1.535 × 0.7735
         = 1.187

boost = exp(1.187) = 3.279

S_final(A) = 0.75 × 3.279 × 0.898
           = 0.75 × 2.945
           = 2.209
```

### Doc B:
```
Σ(w_i × Φ_i) = 1.105 × 0.822 + 1.105 × 0.775
             = 0.908 + 0.857
             = 1.765

mean = 1.765 / 2 = 0.8825
exponent = 1.535 × 0.8825 = 1.355
boost = exp(1.355) = 3.876

S_final(B) = 0.82 × 3.876 × 0.898
           = 0.82 × 3.481
           = 2.854
```

### Doc C:
```
Σ(w_i × Φ_i) = 1.105 × 0.578 + 1.105 × 0.503
             = 0.639 + 0.556
             = 1.195

mean = 1.195 / 2 = 0.5975
exponent = 1.535 × 0.5975 = 0.917
boost = exp(0.917) = 2.502

S_final(C) = 0.45 × 2.502 × 0.898
           = 0.45 × 2.247
           = 1.011
```

---

## 📊 Final Ranking

| Rank | Document | S_rerank | Boost | S_final | Interpretation |
|------|----------|----------|-------|---------|----------------|
| 🥇 **1** | **Doc B** (suicide) | 0.82 | 3.876 | **2.854** | Strong match to high-severity P05 |
| 🥈 **2** | **Doc A** (poverty) | 0.75 | 3.279 | **2.209** | Good match to P01 |
| 🥉 **3** | **Doc C** (time mgmt) | 0.45 | 2.502 | **1.011** | Weak relevance to problems |

---

## 🎯 Key Insights

### 1. **Precomputed Values** (คงที่ต่อ case)
```
P(P01) = 0.4545
P(P05) = 0.5455
H_severity = 0.994
KL_penalty = 0.004
α_eff = 1.535
P(rel|profile) = 0.898
```

### 2. **Per-Problem Values** (คงที่ต่อปัญหา)
```
Problem P01:
  - C(p|q) = 0.817
  - IDF = 2.474
  - w_i = 1.105
  - G_polarity = 1.0

Problem P05:
  - C(p|q) = 0.563
  - IDF = 3.0
  - w_i = 1.105
  - G_polarity = 1.0
```

### 3. **Per-Document Values** (เปลี่ยนต่อเอกสาร)
```
P(doc_A | P01) = 0.963
P(doc_A | P05) = 0.578
P(doc_B | P01) = 0.822
P(doc_B | P05) = 0.986  ← highest match!
P(doc_C | P01) = 0.15
P(doc_C | P05) = 0.08
```

### 4. **Why Doc B Wins**
- High semantic similarity to P05 (0.82 → 0.986 after gating)
- P05 has highest IDF (3.0 = rare problem)
- Strong rerank score (0.82)
- Total boost: **3.876× ← strongest amplification**

---

## 🔄 Comparison: V5 Product vs V6 Weighted Sum

### V5 (Product Mode):
```
Φ(A, P01) = 0.817 × 0.963 × 0.4545 × 0.790 × 1.0
          = 0.283  ← one weak feature kills the score!
```

### V6 (Weighted Sum):
```
Φ(A, P01) = 0.35×0.817 + 0.30×0.963 + ... = 0.822
          ← much more robust! ✓
```

**Advantage**: V6 ไม่ถูก "zero out" โดยค่าเดียวที่ต่ำ

---

## 📈 Normalization Examples

### IDF Normalization:
```
Original IDF range: [0.5, 3.0]
Normalized to [0, 1]:

IDF_norm = (IDF - 0.5) / (3.0 - 0.5)

Examples:
  0.5 → (0.5 - 0.5) / 2.5 = 0.0
  2.0 → (2.0 - 0.5) / 2.5 = 0.6
  3.0 → (3.0 - 0.5) / 2.5 = 1.0
```

### Temperature Scaling:
```
Softmax temperature τ = 0.1

Raw similarity = 0.72
Scaled = 0.72 / 0.1 = 7.2
σ(7.2) = 0.9993 ← very sharp!

If τ = 1.0 (softer):
Scaled = 0.72 / 1.0 = 0.72
σ(0.72) = 0.6726 ← more gradual
```

---

## ⚙️ Configuration Impact Examples

### Impact of DIRICHLET_MU:

**Case: μ = 0 (no smoothing)**
```
P(P01) = 4 / 9 = 0.444
P(P05) = 5 / 9 = 0.556
KL_penalty = 0.006 ← slightly higher concentration
```

**Case: μ = 5.0 (strong smoothing)**
```
P(P01) = (4 + 5×0.5) / (9 + 5) = 6.5 / 14 = 0.464
P(P05) = (5 + 5×0.5) / 14 = 7.5 / 14 = 0.536
KL_penalty = 0.003 ← lower (more uniform)
```

### Impact of ALPHA:

**α_base = 0.5 (conservative)**
```
α_eff = 0.5 × 1.497 × 0.9994 = 0.767
boost(doc_B) = exp(0.767 × 0.8825) = exp(0.677) = 1.968
S_final = 0.82 × 1.968 × 0.898 = 1.450
```

**α_base = 2.0 (aggressive)**
```
α_eff = 2.0 × 1.497 × 0.9994 = 3.068
boost(doc_B) = exp(3.068 × 0.8825) = exp(2.708) = 15.02
S_final = 0.82 × 15.02 × 0.898 = 11.06 ← very strong boost!
```

---

## 🧪 Ablation Impact

### Disable IDF (IDF_ENABLE = False):
```
IDF weight becomes 1.0 for all problems
→ No discrimination by rarity
→ Common problems get same weight as rare ones
```

### Disable Negation (NEG_ENABLE = False):
```
G_neg = 1.0 always
→ "ไม่มีปัญหา" would be scored same as "มีปัญหา"
→ False positives increase!
```

### Uniform Prior (PRIOR_MODE = 'uniform'):
```
P(P01) = 0.5
P(P05) = 0.5
→ Severity information ignored in prior
→ All problems weighted equally
```

---

End of calculation examples.
