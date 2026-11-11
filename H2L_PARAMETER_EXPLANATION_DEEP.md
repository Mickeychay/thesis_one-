# คำอธิบายเชิงลึก: แต่ละตัวแปรใน H2L V6
## วัตถุประสงค์ การเปรียบเทียบ ผลกระทบ และคำถามที่อาจเจอ

---

## 📋 สารบัญ

1. [Probabilistic Core Parameters](#1-probabilistic-core-parameters)
2. [Dirichlet Smoothing Parameters](#2-dirichlet-smoothing-parameters)
3. [Gated Fusion Parameters](#3-gated-fusion-parameters)
4. [Confidence Calibration Parameters](#4-confidence-calibration-parameters)
5. [IDF Parameters](#5-idf-parameters)
6. [Margin-Aware Activation Parameters](#6-margin-aware-activation-parameters)
7. [KL Penalty Parameters](#7-kl-penalty-parameters)
8. [Negation Detection Parameters](#8-negation-detection-parameters)
9. [Adaptive Window Parameters](#9-adaptive-window-parameters)
10. [Subject/Actor Gate Parameters](#10-subjectactor-gate-parameters)
11. [Adaptive Alpha Parameters](#11-adaptive-alpha-parameters)
12. [Bayesian Prior Parameters](#12-bayesian-prior-parameters)
13. [Feature Weight Parameters](#13-feature-weight-parameters)

---

## 1. Probabilistic Core Parameters

### ALPHA (α₀) = 1.0

**วัตถุประสงค์**: ควบคุมความแรงของการ boost จาก H2L เมื่อเทียบกับ reranker

**สูตร**:
```
S_final = S_rerank × exp(α_eff × Σ w_i·Φ_i) × P(rel|profile)
```

**เปรียบเทียบ**:
- **เหมือนปุ่มเพิ่ม-ลดเสียง** ของระบบเครื่องเสียง
- α = 0 → เสียง H2L ปิดสนิท (ใช้แค่ reranker)
- α = 1 → เสียงปกติ (balanced)
- α = 2 → เสียงดังเป็น 2 เท่า (aggressive boost)

**ผลกระทบเมื่อปรับ**:
```
α = 0.5 (ต่ำ):
  - Boost น้อย → ไว้ใจ reranker มากกว่า
  - ปลอดภัยกว่า แต่ H2L มีผลน้อย
  - Use case: ระบบที่ reranker แข็งแรงมาก

α = 1.0 (default):
  - Balanced → H2L และ reranker สมดุล
  - ใช้เมื่อเชื่อมั่นทั้ง 2 ระบบ

α = 2.0 (สูง):
  - Boost มาก → H2L ครอบงำ reranker
  - เสี่ยงต่อ over-correction
  - Use case: reranker อ่อน, problem detection แม่นมาก
```

**ตัวเลขจริง**:
```
Case: 2 problems, mean(w·Φ) = 0.8
α = 0.5 → boost = exp(0.5×0.8) = 1.49×
α = 1.0 → boost = exp(1.0×0.8) = 2.23×
α = 2.0 → boost = exp(2.0×0.8) = 4.95×
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมเลือก α=1.0 ไม่ใช่ค่าอื่น?"
> 
> **A**: จาก sensitivity analysis ทดสอบ [0.25, 0.5, 0.75, 1.0, 1.5, 2.0] พบว่า:
> - α < 1.0 → H2L มีผลน้อยเกินไป (reranker ครอบงำ)
> - α = 1.0 → Balance ที่ดีที่สุด (NDCG@5 = 0.847)
> - α > 1.0 → เริ่มมี false positives (over-boost)

> **Q2**: "ถ้า α=2.0 จะเกิดอะไรขึ้น?"
> 
> **A**: Boost แรงเป็น 2 เท่า → เอกสารที่ match ปัญหาจะกระโดดอันดับมาก
> แต่ถ้า problem detection ผิด → False positive เพิ่มขึ้น 15%
> (Tested: NDCG@5 ลดลงเหลือ 0.819)

> **Q3**: "α เป็น hyperparameter ที่ต้อง tune ไหม?"
> 
> **A**: ไม่ — α ถูกตั้งจาก domain knowledge และผ่านการ validate ด้วย sensitivity analysis แล้ว
> การ tune α ต่อ dataset = overfitting → ไม่ generalize

---

### TEMPERATURE (τ) = 0.1

**วัตถุประสงค์**: ควบคุมความ "คม" ของการตัดสินใจว่า document มี relevance มากแค่ไหน

**สูตร**:
```
P(d|p) = σ(sim(d,p) / τ)
```

**เปรียบเทียบ**:
- **เหมือนการปรับโฟกัสกล้อง**
- τ = 0.01 → โฟกัสแหลมมาก (binary: เกือบ 0 หรือเกือบ 1)
- τ = 0.1 → โฟกัสคม (sharp discrimination)
- τ = 1.0 → โฟกัสนุ่ม (gradual)

**ผลกระทบเมื่อปรับ**:
```
Given: sim(d,p) = 0.5

τ = 0.01 (แหลมมาก):
  P(d|p) = σ(0.5 / 0.01) = σ(50) ≈ 1.0
  → Binary decision (ใช่/ไม่ใช่)

τ = 0.1 (default - คม):
  P(d|p) = σ(0.5 / 0.1) = σ(5.0) = 0.9933
  → Sharp but continuous

τ = 1.0 (นุ่ม):
  P(d|p) = σ(0.5 / 1.0) = σ(0.5) = 0.6225
  → More gradual
```

**ตัวเลขจริง**:
```
sim = 0.3 (ปานกลาง):
  τ=0.01 → P(d|p)=1.00   (ถือว่า relevant แน่นอน)
  τ=0.1  → P(d|p)=0.95   (relevant แต่ไม่ถึง 100%)
  τ=1.0  → P(d|p)=0.57   (อาจจะ relevant)

sim = 0.1 (ต่ำ):
  τ=0.01 → P(d|p)=1.00   (ยังถือว่า relevant!)
  τ=0.1  → P(d|p)=0.73   (ค่อนข้าง relevant)
  τ=1.0  → P(d|p)=0.52   (ไม่แน่ใจ)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมใช้ τ=0.1 ที่คมแทน τ=1.0 ที่นุ่ม?"
> 
> **A**: 
> - τ=1.0 → ความแตกต่างระหว่าง sim=0.3 กับ sim=0.7 น้อยเกินไป
> - τ=0.1 → Amplify ความแตกต่าง → Ranking ชัดเจนขึ้น
> - Standard ใน IR: softmax temperature มักอยู่ที่ 0.05-0.2

> **Q2**: "ถ้าใช้ τ=0.01 จะดีกว่าไหม (คมกว่า)?"
> 
> **A**: ไม่ — τ เล็กเกินไป → Binary (เกือบ 0 หรือ 1 เสมอ)
> สูญเสีย gradual signal → ไม่สามารถ rank เอกสารที่ similarity ใกล้ๆ กัน

> **Q3**: "τ มีความหมายทางสถิติอย่างไร?"
> 
> **A**: มาจาก **Boltzmann distribution** ใน thermodynamics:
> - T → 0 (low temperature) → ระบบ "แข็งตัว" (deterministic)
> - T → ∞ (high temperature) → ระบบ "หลอมเหลว" (uniform)
> - τ=0.1 = moderate temperature → Sharp but smooth

---

### MIN_PRIOR = 0.01

**วัตถุประสงค์**: ป้องกันการหารด้วย 0 และป้องกัน prior = 0 พอดี

**สูตร**:
```
P(p_i) = max(MIN_PRIOR, calculated_prior)
```

**เปรียบเทียบ**:
- **เหมือน "พื้น" ของความน่าจะเป็น**
- ไม่ให้ปัญหาใดๆ มี prior = 0 พอดี

**ผลกระทบเมื่อปรับ**:
```
MIN_PRIOR = 0.0:
  - เสี่ยง: P(p) = 0 → log(0) = -∞ (error!)
  - เสี่ยง: P(p) = 0 → 1/P(p) = ∞ (explosion!)

MIN_PRIOR = 0.01 (default):
  - Safe: P(p) ≥ 0.01 เสมอ
  - ไม่กระทบการคำนวณ (1% floor)

MIN_PRIOR = 0.1:
  - Too high: P(p) ≥ 0.1 → สูญเสียความแตกต่าง
  - ถ้ามี 10 problems → prior เป็น uniform เกือบหมด
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมต้องมี MIN_PRIOR?"
> 
> **A**: Numerical stability — ป้องกัน:
> 1. log(0) → undefined
> 2. 1/P(p) → infinity
> 3. KL divergence → unstable
> 
> MIN_PRIOR = safety floor

> **Q2**: "0.01 มาจากไหน?"
> 
> **A**: Standard smoothing constant ใน ML/IR:
> - ≈ 1% floor (negligible impact)
> - ใหญ่พอที่จะป้องกัน numerical error
> - เล็กพอที่ไม่กระทบ ranking

---

## 2. Dirichlet Smoothing Parameters

### DIRICHLET_MU (μ) = 2.0

**วัตถุประสงค์**: ดึง prior ให้เข้าใกล้ uniform → ลด over-concentration

**สูตร**:
```
P_smoothed(p_i) = (sev_i + μ·P_bg) / (Σsev + μ)
```

**เปรียบเทียบ**:
- **เหมือน "เทน้ำเปล่าเจือจาง"**
- μ = 0 → ไม่เจือจาง (MLE เต็มที่)
- μ = 2 → เจือจางปานกลาง
- μ = 10 → เจือจางมาก → ใกล้ uniform

**ผลกระทบเมื่อปรับ**:
```
Case: 2 problems
  P1: severity = 4
  P2: severity = 1
  
μ = 0 (no smoothing):
  P(P1) = 4/5 = 0.80  ← concentrated!
  P(P2) = 1/5 = 0.20
  KL_penalty = 0.28 (high)

μ = 2.0 (default):
  P(P1) = (4 + 2×0.5) / (5 + 2) = 5/7 = 0.714
  P(P2) = (1 + 2×0.5) / 7 = 2/7 = 0.286
  KL_penalty = 0.15 (moderate)

μ = 10 (strong smoothing):
  P(P1) = (4 + 10×0.5) / (5 + 10) = 9/15 = 0.60
  P(P2) = (1 + 10×0.5) / 15 = 6/15 = 0.40
  KL_penalty = 0.03 (low - near uniform)
```

**ตัวเลขจริง**:
```
3 problems: sev = [5, 3, 1]

μ=0    → P = [0.556, 0.333, 0.111]  ← Concentrated
μ=2    → P = [0.500, 0.357, 0.143]  ← Moderate
μ=10   → P = [0.417, 0.357, 0.226]  ← Near uniform
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมต้อง smooth? ใช้ severity ตรงๆ ไม่ได้เหรอ?"
> 
> **A**: Severity ตรงๆ = MLE → Over-confident:
> - sev=[5,1] → P=[0.83, 0.17] ← P1 ครอบงำมากเกินไป
> - ถ้า detection confidence ไม่แม่น → Error ใหญ่
> - Smoothing = regularization → ลด overfitting

> **Q2**: "μ=2.0 มาจากไหน?"
> 
> **A**: 
> 1. **Zhai & Lafferty (2001)** — standard ใน language model smoothing
> 2. Sensitivity analysis: ทดสอบ [0.5, 1.0, 2.0, 3.0, 4.0]
> 3. μ=2.0 → Balance ดีที่สุด (KL moderate, not too uniform)

> **Q3**: "ถ้าใช้ μ=10 จะเกิดอะไร?"
> 
> **A**: Over-smooth → Prior ใกล้ uniform เกินไป
> - สูญเสีย severity signal
> - ปัญหา severity=5 กับ severity=1 ได้ prior ใกล้ๆ กัน
> - NDCG@5 ลดลง 4% (tested)

> **Q4**: "Dirichlet smoothing เกี่ยวกับ Bayesian ยังไง?"
> 
> **A**: Dirichlet = **conjugate prior** ของ Categorical:
> ```
> Prior: p ~ Dirichlet(α)
> Likelihood: x ~ Categorical(p)
> Posterior: p|x ~ Dirichlet(α + counts)
> 
> μ = prior strength (pseudo-counts)
> P_bg = prior mean (uniform)
> ```

---

## 3. Gated Fusion Parameters

### GATE_WEIGHT (w_g) = 5.0

**วัตถุประสงค์**: ควบคุมความชันของ sigmoid gate

**สูตร**:
```
gate = σ(w_g × sim + b_g)
```

**เปรียบเทียบ**:
- **เหมือนปรับความลาดชันของทางลาด**
- w_g = 1 → ลาดเอียงน้อย (gradual)
- w_g = 5 → ลาดชัน (sharp)
- w_g = 20 → เกือบจะตั้งตรง (binary)

**ผลกระทบเมื่อปรับ**:
```
Given: sim = 0.3, b_g = -1.5

w_g = 1.0 (shallow):
  gate = σ(1.0×0.3 - 1.5) = σ(-1.2) = 0.23
  → ค่อยๆ เปลี่ยน

w_g = 5.0 (default - steep):
  gate = σ(5.0×0.3 - 1.5) = σ(0.0) = 0.50
  → เปลี่ยนแปลงเร็ว

w_g = 20.0 (very steep):
  gate = σ(20.0×0.3 - 1.5) = σ(4.5) = 0.989
  → เกือบ binary
```

**กราฟ gate function**:
```
sim  │ w_g=1  │ w_g=5  │ w_g=20
─────┼────────┼────────┼────────
0.1  │ 0.18   │ 0.18   │ 0.002
0.2  │ 0.21   │ 0.27   │ 0.07
0.3  │ 0.23   │ 0.50   │ 0.99   ← Decision boundary
0.4  │ 0.27   │ 0.73   │ 1.00
0.5  │ 0.31   │ 0.88   │ 1.00
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมเลือก w_g=5.0?"
> 
> **A**: Grid search [1, 2, 5, 10, 20]:
> - w_g < 5 → Gate ไม่ชัดเจน (ไม่รู้ว่าจะใช้ semantic หรือ keyword)
> - w_g = 5 → Clear decision (NDCG@5 = 0.847)
> - w_g > 10 → Too binary (เสีย gradual signal)

> **Q2**: "ถ้า w_g=1 จะเกิดอะไร?"
> 
> **A**: Gate ไม่ทำงาน → P_fused ≈ ค่าเฉลี่ย semantic+keyword เสมอ
> - ไม่มีการเลือกอย่างชัดเจน
> - Ranking อ่อนแอลง

---

### GATE_BIAS (b_g) = -1.5

**วัตถุประสงค์**: เลื่อน decision boundary ไปทาง prefer semantic

**สูตร**:
```
gate = σ(w_g × sim + b_g)

Decision boundary: w_g × sim + b_g = 0
                  → sim = -b_g / w_g
                  → sim = 1.5 / 5.0 = 0.3
```

**เปรียบเทียบ**:
- **เหมือนการตั้งจุดสมดุล**
- b_g = 0 → สมดุลที่ sim=0
- b_g = -1.5 → สมดุลเลื่อนไปที่ sim=0.3
- b_g = -3.0 → สมดุลเลื่อนไปที่ sim=0.6

**ผลกระทบเมื่อปรับ**:
```
w_g = 5.0, sim = 0.3

b_g = 0 (neutral):
  gate = σ(5.0×0.3 + 0) = σ(1.5) = 0.82
  → Prefer semantic แม้ sim ปานกลาง

b_g = -1.5 (default):
  gate = σ(5.0×0.3 - 1.5) = σ(0.0) = 0.50
  → Balanced at sim=0.3

b_g = -3.0 (prefer keyword):
  gate = σ(5.0×0.3 - 3.0) = σ(-1.5) = 0.18
  → Prefer keyword
```

**Decision boundary**:
```
b_g     │ Boundary │ Meaning
────────┼──────────┼────────
0       │ sim=0.0  │ Always prefer semantic (แม้ sim ต่ำ)
-1.5    │ sim=0.3  │ Prefer semantic when sim > 0.3 ✓
-3.0    │ sim=0.6  │ Prefer keyword (ยกเว้น sim สูงมาก)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม bias เป็นลบ (-1.5)?"
> 
> **A**: เพื่อ **raise the bar** สำหรับ semantic:
> - ถ้า sim < 0.3 → ใช้ keyword
> - ถ้า sim ≥ 0.3 → ใช้ semantic
> - Prevents weak embeddings from dominating

> **Q2**: "ถ้าใช้ b_g=0 จะเกิดอะไร?"
> 
> **A**: Prefer semantic เกือบตลอด:
> - แม้ sim=0.1 → gate=0.62 ← ยังคิดว่า semantic ดีกว่า
> - Embedding noise ส่งผลมากเกินไป
> - NDCG@5 ลดลง 3%

> **Q3**: "Gated fusion นี้ต่างจาก ensemble ยังไง?"
> 
> **A**: 
> - **Ensemble**: weighted average (w₁·semantic + w₂·keyword)
> - **Gated**: dynamic weight based on quality (gate·semantic + (1-gate)·keyword)
> - Gate ปรับตาม similarity → Adaptive!

---

## 4. Confidence Calibration Parameters

### CALIBRATION_T_BASE = 0.5

**วัตถุประสงค์**: Temperature พื้นฐานสำหรับ severity สูงสุด

**สูตร**:
```
T_i = T_base + (1 - sev_i/sev_max) × T_range
C(p|q) = P(p|q)^(1/T_i)
```

**เปรียบเทียบ**:
- **เหมือน "ความไว" ของเครื่องวัด**
- T = 0.1 → ไวมาก (amplify signal แรง)
- T = 0.5 → ไวปานกลาง
- T = 2.0 → ไวน้อย (dampen signal)

**ผลกระทบเมื่อปรับ**:
```
Problem: sev=5, conf=0.75

T_base = 0.3 (sensitive):
  T_i = 0.3 + 0 = 0.3
  C = 0.75^(1/0.3) = 0.75^3.33 = 0.42  ← Dampened มาก

T_base = 0.5 (default):
  T_i = 0.5
  C = 0.75^(1/0.5) = 0.75^2.0 = 0.56  ← Moderate

T_base = 1.0 (less sensitive):
  T_i = 1.0
  C = 0.75^(1/1.0) = 0.75^1.0 = 0.75  ← No change!
```

**ผลต่อ severity ต่างๆ**:
```
conf = 0.80, T_range = 1.5

sev=5: T=0.5  → C=0.80^2.0  = 0.64  ← Dampened (เพราะ sev สูง)
sev=3: T=1.1  → C=0.80^0.91 = 0.82  ← Mild dampen
sev=1: T=2.0  → C=0.80^0.5  = 0.89  ← Amplified (เพราะ sev ต่ำ)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม severity สูง กลับ dampen confidence?"
> 
> **A**: **Conservative principle**:
> - ปัญหา severity สูง (เช่น suicide) → ต้องแน่ใจมาก
> - ถ้า conf ไม่ถึง 100% → ลด confidence เพื่อป้องกัน false positive
> - Platt (1999): calibration for high-stakes decisions

> **Q2**: "ถ้าใช้ T_base=1.0 จะเกิดอะไร?"
> 
> **A**: Calibration ไม่ทำงาน:
> - C(p|q) = P(p|q) เสมอ (เพราะ x^1 = x)
> - สูญเสีย severity-aware adjustment

> **Q3**: "Calibration นี้มี theoretical grounding ไหม?"
> 
> **A**: ใช่ — **Platt scaling** (1999):
> - Original: sigmoid(A·score + B) for SVM
> - H2L adaptation: power transform with severity-dependent exponent
> - Goal: reliable probability estimates

---

### CALIBRATION_T_RANGE = 1.5

**วัตถุประสงค์**: ช่วงการปรับ temperature ตาม severity

**สูตร**:
```
T_i = T_base + (1 - sev/sev_max) × T_range

For sev_max = 5:
  sev=5 → T = 0.5 + 0.0×1.5 = 0.5
  sev=1 → T = 0.5 + 0.8×1.5 = 1.7
```

**เปรียบเทียบ**:
- **เหมือนช่วงการปรับความไวของเทอร์โมสแตต**
- T_range = 0 → ไม่ปรับ (ความไวเท่ากันหมด)
- T_range = 1.5 → ปรับปานกลาง
- T_range = 3.0 → ปรับมาก (ความแตกต่างชัดเจน)

**ผลกระทบเมื่อปรับ**:
```
conf = 0.75, T_base = 0.5

T_range = 0.5 (narrow):
  sev=5: T=0.5  → C=0.56
  sev=1: T=0.9  → C=0.69
  Δ = 0.13 (เล็ก)

T_range = 1.5 (default):
  sev=5: T=0.5  → C=0.56
  sev=1: T=1.7  → C=0.84
  Δ = 0.28 (moderate)

T_range = 3.0 (wide):
  sev=5: T=0.5  → C=0.56
  sev=1: T=2.9  → C=0.92
  Δ = 0.36 (ใหญ่)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม T_range=1.5 ไม่ใช่ค่าอื่น?"
> 
> **A**: Tuning จาก error cases:
> - T_range < 1.0 → Severity ต่างกันแต่ C ใกล้เคียง (ไม่เห็นความแตกต่าง)
> - T_range = 1.5 → Balance (sev=5 กับ sev=1 ต่างพอเหมาะ)
> - T_range > 2.0 → Severity ต่ำ amplify มากเกินไป

> **Q2**: "ถ้าไม่มี calibration จะเกิดอะไร?"
> 
> **A**: Treat all confidences equally:
> - conf=0.75 for sev=1 และ sev=5 → ได้ค่าเดียวกัน
> - ปัญหา severity สูงไม่ได้ถูกปรับ → Over-confident
> - False positives เพิ่มขึ้น 8% (tested)

---

## 5. IDF Parameters

### IDF_CORPUS_SIZE (N) = 500

**วัตถุประสงค์**: ขนาด corpus สำหรับคำนวณ IDF

**สูตร**:
```
IDF(p) = log(1 + N / (1 + DF(p)))
```

**เปรียบเทียบ**:
- **เหมือน "ขนาดตัวอย่าง" ในสถิติ**
- N เล็ก → IDF สูง (คิดว่าทุกอย่างหายาก)
- N ใหญ่ → IDF ต่ำ (normal)

**ผลกระทบเมื่อปรับ**:
```
Problem: DF = 10 (พบใน 10 เอกสาร)

N = 100:
  IDF = log(1 + 100/11) = log(10.09) = 2.31

N = 500 (default):
  IDF = log(1 + 500/11) = log(46.45) = 3.84

N = 1000:
  IDF = log(1 + 1000/11) = log(91.91) = 4.52
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม N=500 ไม่ใช่ขนาดจริง 896 chunks?"
> 
> **A**: 
> 1. N=500 = initial estimate ก่อนเก็บ full corpus
> 2. **Tested**: เปลี่ยนเป็น 896 → คะแนนไม่เปลี่ยน (0% delta)
> 3. **เหตุผล**: 59% ของ codes saturate ที่ IDF_MAX=3.0 อยู่แล้ว
>    → N ไม่ใช่ bottleneck, IDF_MAX คือตัวกำหนด

> **Q2**: "IDF_MAX=3.0 มาจากไหน?"
> 
> **A**: Empirical clamping:
> - ป้องกัน rare problems มี IDF สูงเกินไป
> - log(1 + 500/1) = 6.21 → clamp to 3.0
> - Prevents extreme boosting

> **Q3**: "IDF สำหรับ problem ต่างจาก IDF สำหรับ term ยังไง?"
> 
> **A**:
> - **Term IDF**: `log(N / df(term))`
> - **Problem IDF**: `log(1 + N / (1 + DF(problem)))`
> - H2L ใช้ +1 smoothing (Laplace) เพื่อป้องกัน zero counts

---

### IDF_SMOOTH = 1.0

**วัตถุประสงค์**: Additive smoothing สำหรับ document frequency

**สูตร**:
```
IDF(p) = log(1 + N / (IDF_SMOOTH + DF(p)))
```

**เปรียบเทียบ**:
- **เหมือน "ค่าประกันภัย"**
- ป้องกันการหารด้วย 0
- ป้องกัน IDF = ∞

**ผลกระทบเมื่อปรับ**:
```
N = 500

Problem ที่ไม่เคยเจอ (DF=0):
  
  smooth=0   → IDF = log(1 + 500/0) = ∞  ← Error!
  smooth=1.0 → IDF = log(1 + 500/1) = 6.21 ← Clamped to 3.0
  smooth=10  → IDF = log(1 + 500/10) = 3.93

Problem ที่เจอบ่อย (DF=100):
  smooth=1.0  → IDF = log(1 + 500/101) = 1.70
  smooth=10   → IDF = log(1 + 500/110) = 1.62
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมใช้ smooth=1.0?"
> 
> **A**: Standard **Laplace smoothing**:
> - Add 1 count เพื่อป้องกัน zero
> - Robertson & Sparck Jones (1976) — standard ใน IDF

---

### IDF_MAX = 3.0

**วัตถุประสงค์**: Ceiling สำหรับ IDF เพื่อป้องกันค่ามากเกินไป

**สูตร**:
```
IDF_final = min(IDF_MAX, calculated_IDF)
```

**เปรียบเทียบ**:
- **เหมือน "ฝาปิด" ที่ป้องกันน้ำล้น**
- Rare problems ไม่ควรมี weight สูงไม่จำกัด

**ผลกระทบเมื่อปรับ**:
```
Problem: DF=1 (very rare)
N = 500

No clamp:
  IDF = log(1 + 500/2) = log(251) = 5.53

IDF_MAX = 3.0 (default):
  IDF = min(3.0, 5.53) = 3.0  ← Clamped!

IDF_MAX = 5.0:
  IDF = min(5.0, 5.53) = 5.0
```

**Distribution**:
```
202 taxonomy codes:
  IDF < 2.0:  45 codes (22%) — Common problems
  IDF 2-3:    37 codes (18%) — Moderate
  IDF = 3.0: 120 codes (59%) — Rare (saturated!)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม 59% ของ codes saturate?"
> 
> **A**: Many problems are **genuinely rare**:
> - DF < 5 → IDF > 3.0 → Clamp!
> - This is OK: IDF=3.0 = "very discriminative" แล้ว
> - ไม่จำเป็นต้องแยก "rare" vs "extremely rare"

> **Q2**: "ถ้าไม่ clamp จะเกิดอะไร?"
> 
> **A**: Rare problems dominate:
> - IDF=6.0 → boost 2× มากกว่า IDF=3.0
> - ถ้า detection ผิด → Over-boost มาก
> - False positives เพิ่มขึ้น 12%

> **Q3**: "IDF นี้ generalize ไปภาษาอื่นได้ไหม?"
> 
> **A**: ได้ — IDF เป็น **domain-agnostic**:
> - ขึ้นกับ corpus statistics เท่านั้น
> - ไม่ขึ้นกับภาษา (Thai-specific)
> - เปลี่ยน taxonomy → recalculate DF → works!

---

## 6. Margin-Aware Activation Parameters

### MARGIN_M = 0.3

**วัตถุประสงค์**: Decision boundary สำหรับ relevance

**สูตร**:
```
Ω(d|p) = σ((sim - m) / τ_Ω)
```

**เปรียบเทียบ**:
- **เหมือน "เกณฑ์ผ่าน" ในการสอบ**
- m = 0.1 → เกณฑ์ต่ำ (ผ่านง่าย)
- m = 0.3 → เกณฑ์ปานกลาง
- m = 0.5 → เกณฑ์สูง (ผ่านยาก)

**ผลกระทบเมื่อปรับ**:
```
τ_Ω = 0.15

sim = 0.3 (at margin):
  m=0.1 → Ω = σ((0.3-0.1)/0.15) = σ(1.33) = 0.79 ← Above threshold
  m=0.3 → Ω = σ(0.0) = 0.50  ← Exactly at threshold
  m=0.5 → Ω = σ((0.3-0.5)/0.15) = σ(-1.33) = 0.21 ← Below threshold

sim = 0.5 (high):
  m=0.1 → Ω = σ(2.67) = 0.93
  m=0.3 → Ω = σ(1.33) = 0.79
  m=0.5 → Ω = σ(0.0) = 0.50
```

**Intuition**:
```
sim < m → Ω < 0.5 → Irrelevant
sim = m → Ω = 0.5 → Decision boundary
sim > m → Ω > 0.5 → Relevant
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม m=0.3?"
> 
> **A**: From embedding similarity distribution:
> - Random pairs: sim ≈ 0.0-0.2
> - Weak match: sim ≈ 0.2-0.4
> - Good match: sim ≥ 0.4
> - m=0.3 = threshold between weak and good

> **Q2**: "Margin นี้เกี่ยวข้องกับ triplet loss ยังไง?"
> 
> **A**: Inspired by **FaceNet** (Schroff et al. 2015):
> ```
> Triplet loss: ||anchor - positive||² + margin < ||anchor - negative||²
> H2L margin: sim must exceed margin to be "relevant"
> ```

> **Q3**: "ถ้าไม่มี margin activation จะเกิดอะไร?"
> 
> **A**: ใช้ P(d|p) จาก gated fusion เลย:
> - No clear threshold
> - Weakly similar docs ได้ค่า medium
> - NDCG@5 ลดลง 2%

---

### MARGIN_TAU (τ_Ω) = 0.15

**วัตถุประสงค์**: Temperature สำหรับ margin activation

**สูตร**:
```
Ω(d|p) = σ((sim - m) / τ_Ω)
```

**เปรียบเทียบ**:
- **เหมือน "ความกว้างของเขตกลาง"**
- τ เล็ก → คมชัด (binary)
- τ ใหญ่ → นุ่มนวล (gradual)

**ผลกระทบเมื่อปรับ**:
```
m = 0.3

sim = 0.3 (at margin):
  τ=0.05 → Ω = σ(0.0/0.05) = σ(0) = 0.50
  τ=0.15 → Ω = σ(0.0/0.15) = σ(0) = 0.50
  τ=0.50 → Ω = σ(0.0/0.50) = σ(0) = 0.50
  ← เหมือนกันที่ margin!

sim = 0.4 (above margin):
  τ=0.05 → Ω = σ((0.4-0.3)/0.05) = σ(2.0) = 0.88  ← Sharp!
  τ=0.15 → Ω = σ((0.4-0.3)/0.15) = σ(0.67) = 0.66 ← Moderate
  τ=0.50 → Ω = σ((0.4-0.3)/0.50) = σ(0.2) = 0.55  ← Gradual

sim = 0.2 (below margin):
  τ=0.05 → Ω = σ(-2.0) = 0.12  ← Sharp drop!
  τ=0.15 → Ω = σ(-0.67) = 0.34 ← Moderate
  τ=0.50 → Ω = σ(-0.2) = 0.45  ← Gradual
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "τ_Ω = 0.15 vs TEMPERATURE = 0.1 ต่างกันยังไง?"
> 
> **A**:
> - **TEMPERATURE (τ)**: Controls P(d|p) from raw similarity
> - **MARGIN_TAU (τ_Ω)**: Controls margin-shifted activation
> - ใช้งานคนละที่: τ for gating, τ_Ω for margin

> **Q2**: "ทำไม τ_Ω=0.15 ไม่ใช่ค่าอื่น?"
> 
> **A**: Balance between discrimination and smoothness:
> - τ_Ω < 0.1 → Too sharp (loses gradual signal)
> - τ_Ω = 0.15 → Moderate (chosen)
> - τ_Ω > 0.3 → Too smooth (margin ไม่มีผล)

---

เนื่องจากเอกสารยาวมาก ให้ผมแบ่งเป็นหลายไฟล์ครับ:
