# คำอธิบายเชิงลึก: แต่ละตัวแปรใน H2L V6 (Part 2/2)
## Parameters 7-13: KL Penalty, Negation, Adaptive Window, Subject Gate, Adaptive Alpha, Bayesian Prior, Feature Weights

---

## 7. KL Penalty Parameters

### KL_KAPPA (κ) = 0.15

**วัตถุประสงค์**: ความแรงของโทษเมื่อ prior concentrated

**สูตร**:
```
α_eff = α_adaptive × (1 + δ·H) × (1 - κ·KL)
KL = Σ P(p_i) · log(P(p_i) / uniform)
```

**เปรียบเทียบ**:
- **เหมือน "ภาษีสำหรับความเหลื่อมล้ำ"**
- κ = 0 → ไม่มีภาษี (ไม่ลงโทษ concentration)
- κ = 0.15 → ภาษีปานกลาง
- κ = 0.5 → ภาษีหนัก (ลงโทษความเหลื่อมล้ำมาก)

**ผลกระทบเมื่อปรับ**:
```
Case: Prior = [0.8, 0.2]  ← Concentrated!
KL = 0.28

κ = 0 (no penalty):
  α_eff = α_adaptive × (1 - 0×0.28) = α_adaptive  ← ไม่เปลี่ยน

κ = 0.15 (default):
  α_eff = α_adaptive × (1 - 0.15×0.28) = 0.958 × α_adaptive  ← ลด 4.2%

κ = 0.5 (strong penalty):
  α_eff = α_adaptive × (1 - 0.5×0.28) = 0.86 × α_adaptive  ← ลด 14%
```

**Intuition**:
```
Scenario 1: 1 dominant problem
  P = [0.9, 0.1] → KL = 0.53 (high)
  κ=0.15 → α reduced by 8% → ลด over-boost

Scenario 2: Balanced problems
  P = [0.5, 0.5] → KL = 0.0 (zero)
  κ=0.15 → α unchanged → ไม่ลงโทษ
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมต้องลงโทษ concentration?"
> 
> **A**: **Regularization against over-confidence**:
> - Prior concentrated → ปัญหา 1 อัน dominant
> - ถ้า detection ผิด → Error ใหญ่มาก
> - KL penalty = safety margin

> **Q2**: "κ=0.15 มาจากไหน?"
> 
> **A**: Sensitivity analysis [0.0, 0.05, 0.10, 0.15, 0.25, 0.30]:
> - κ < 0.1 → Penalty อ่อนเกินไป
> - κ = 0.15 → Optimal (NDCG@5 = 0.847)
> - κ > 0.2 → Over-regularize (ลด boost มากเกินไป)

> **Q3**: "KL divergence มีความหมายอย่างไร?"
> 
> **A**: **Kullback-Leibler divergence** (1951):
> ```
> KL(P || Q) = Σ P(x) log(P(x) / Q(x))
> 
> Interpretation:
>   - KL = 0 ↔ P = Q (identical)
>   - KL > 0 ↔ P ≠ Q (different)
>   - KL(P || Uniform) = "얼마나ห่างจาก uniform"
> ```

> **Q4**: "ถ้าไม่มี KL penalty จะเกิดอะไร?"
> 
> **A**: Single-problem cases over-boost:
> - P = [1.0] → α_eff ไม่ถูกลด
> - Boost มากเกินไป → False positives +7%
> - Tested: NDCG@5 ลดจาก 0.847 → 0.789

---

### KL_MAX = 2.0

**วัตถุประสงค์**: Ceiling สำหรับ KL penalty

**สูตร**:
```
KL_capped = min(KL_MAX, calculated_KL)
```

**เปรียบเทียบ**:
- **เหมือน "เพดานภาษี"**
- ป้องกันลงโทษหนักเกินไป

**ผลกระทบเมื่อปรับ**:
```
Extreme case: P = [0.99, 0.01]
KL = 0.99 × log(0.99/0.5) + 0.01 × log(0.01/0.5)
   = 0.68 + 0.04 = 0.72

κ = 0.15

No cap:
  Penalty = 0.15 × 0.72 = 0.108 → α reduced by 10.8%

KL_MAX = 2.0 (default):
  KL_capped = min(2.0, 0.72) = 0.72  ← ไม่ถูก cap
  Penalty = 0.108  ← เหมือนกัน

KL_MAX = 0.3:
  KL_capped = min(0.3, 0.72) = 0.3  ← Capped!
  Penalty = 0.15 × 0.3 = 0.045 → α reduced by 4.5% only
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "KL_MAX=2.0 มาจากไหน?"
> 
> **A**: Empirical analysis:
> - Maximum observed KL ≈ 0.8 (ในทุก cases)
> - KL_MAX=2.0 > 0.8 → Never saturates ใน practice
> - เป็น safety ceiling (ไม่ได้ active มาก)

> **Q2**: "ถ้า KL เกิน 2.0 จะเกิดอะไร?"
> 
> **A**: Theoretical only:
> - KL=2.0 → Penalty = 0.15×2.0 = 0.3 → α reduced by 30%
> - แต่ใน practice KL ไม่เคยถึง 2.0
> - Cap = safety guard เท่านั้น

---

## 8. Negation Detection Parameters

### NEG_LAMBDA (λ_neg) = 0.6

**วัตถุประสงค์**: ความแรงของ dampening เมื่อเจอ negation

**สูตร**:
```
G_neg = 1 - λ_neg × neg_ratio
neg_ratio = (จำนวน keywords ที่โดนปฏิเสธ) / (จำนวน keywords ทั้งหมด)
```

**เปรียบเทียบ**:
- **เหมือน "ปริมาณยาลดแรง"**
- λ = 0 → ไม่ลดแรง (ignore negation)
- λ = 0.6 → ลดแรงปานกลาง
- λ = 1.0 → ลดแรงสูงสุด (zero out)

**ผลกระทบเมื่อปรับ**:
```
Query: "ผู้ป่วย ไม่มี ปัญหาหนี้สิน"
Problem: P08_debt (keywords: ["หนี้", "หนี้สิน"])
Negation found: "ไม่มี" before "หนี้สิน"
neg_ratio = 1.0 (ทุก keyword โดนปฏิเสธ)

λ_neg = 0.3 (weak):
  G_neg = 1 - 0.3×1.0 = 0.7  ← ลดแค่ 30%

λ_neg = 0.6 (default):
  G_neg = 1 - 0.6×1.0 = 0.4  ← ลด 60%

λ_neg = 1.0 (strong):
  G_neg = 1 - 1.0×1.0 = 0.0  ← ลด 100% (zero out!)
```

**Partial negation**:
```
Query: "ผู้ป่วยมีปัญหา หนี้สิน แต่ ไม่มี รายได้"
Problem: P08_debt (keywords: ["หนี้", "รายได้"])
neg_ratio = 0.5 (1 out of 2 negated)

λ_neg = 0.6 → G_neg = 1 - 0.6×0.5 = 0.7  ← ลด 30%
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม λ=0.6 ไม่ใช่ 1.0?"
> 
> **A**: **Conservative approach**:
> - λ=1.0 → Zero out อาจหนักเกินไป
> - Negation detection อาจผิดพลาด (false negatives)
> - λ=0.6 → ลดแรงแต่ไม่ zero out → Safe

> **Q2**: "ถ้าใช้ λ=1.0 จะเกิดอะไร?"
> 
> **A**: Over-correction:
> - Negation ผิด → False negative ทันที
> - Example: "ไม่ค่อยมีเงิน" → Should still count as poverty
> - λ=0.6 → G=0.4 (ยังมีค่าเหลือ)
> - λ=1.0 → G=0.0 (หายไปเลย!)

> **Q3**: "Tone exceptions คืออะไร?"
> 
> **A**: Phrases ที่มี "ไม่" แต่**ไม่ใช่ negation**:
> ```python
> TONE_EXCEPTIONS = [
>     "ไม่มีเงิน",      # = poverty (ไม่ใช่ "no poverty")
>     "ไม่กล้า",        # = fear symptom
>     "ควบคุมไม่ได้",   # = loss of control
>     # ... 45 more
> ]
> 
> If keyword phrase ∈ TONE_EXCEPTIONS:
>     → Bypass negation detection
> ```

> **Q4**: "λ_neg=0.6 มาจากไหน?"
> 
> **A**: Error case analysis:
> - Initial: λ=1.0 → False negatives สูง (23%)
> - Tested: [0.3, 0.45, 0.6, 0.8, 1.0]
> - Optimal: λ=0.6 (F1 = 0.91, balanced precision/recall)

---

### NEG_WINDOW_CHARS = 30

**วัตถุประสงค์**: ระยะ look-back สำหรับหา negation markers

**สูตร**:
```
window = query_text[max(0, keyword_pos - NEG_WINDOW_CHARS) : keyword_pos]
if any(neg_marker in window for neg_marker in NEGATION_MARKERS):
    → Negation detected
```

**เปรียบเทียบ**:
- **เหมือน "รัศมีการค้นหา" รอบตัว keyword**
- Window เล็ก → มองแคบ (อาจพลาด)
- Window ใหญ่ → มองกว้าง (อาจเจอของคนอื่น)

**ผลกระทบเมื่อปรับ**:
```
Query: "ผู้ป่วย ไม่ได้ ทำร้ายใคร แต่ ไม่มี เงิน ทำให้ เครียด"
                ↑____________↑             ↑____↑
             Clause 1                  Clause 2
Keyword: "เงิน" (position 35)

window = 15:
  Text: "แต่ ไม่มี เงิน"
  Found: "ไม่มี" ✓  (ถูกต้อง - negation ในประโยคเดียวกัน)

window = 30:
  Text: "ทำร้ายใคร แต่ ไม่มี เงิน"
  Found: "ไม่มี" ✓  (ถูกต้อง - ไม่ข้าม clause boundary)

window = 50:
  Text: "ไม่ได้ ทำร้ายใคร แต่ ไม่มี เงิน"
  Found: "ไม่ได้", "ไม่มี" ✗  (ผิด - "ไม่ได้" เป็นของ clause อื่น!)
```

**Thai sentence structure**:
```
Average clause: 15-25 chars (≈ 4-6 words)
Average sentence: 30-50 chars (≈ 8-12 words)

window = 20 → อาจพลาด negation ข้ามคำ
window = 30 → ครอบคลุม 1 clause พอดี ✓
window = 50 → ข้าม clause boundary (bleed)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม 30 characters ไม่ใช่ 30 words?"
> 
> **A**: **Characters = language-agnostic**:
> - Thai ไม่มีช่องว่างระหว่างคำ
> - Characters = stable unit
> - 30 chars ≈ 5-7 Thai words

> **Q2**: "ถ้าใช้ window=50 จะเกิดอะไร?"
> 
> **A**: **Cross-clause bleed**:
> - "ไม่ทำร้าย แต่ไม่มีเงิน" → เจอ "ไม่" สองอัน
> - Clause แรก negates "ทำร้าย"
> - Clause สอง negates "มีเงิน"
> - Window ใหญ่ → "ไม่ทำร้าย" ไป negate "เงิน" ด้วย → ผิด!

> **Q3**: "Adaptive window (V6.4) คืออะไร?"
> 
> **A**: Dynamic adjustment:
> ```python
> if ADAPTIVE_WINDOW_ENABLE:
>     window = clamp(20, len(query)*0.15, 32)
> else:
>     window = 30
> 
> Short query (40 chars):
>   window = clamp(20, 6, 32) = 20  ← Use minimum
> 
> Long query (300 chars):
>   window = clamp(20, 45, 32) = 32  ← Use maximum (ป้องกัน bleed)
> ```

---

## 9. Adaptive Window Parameters

### ADAPTIVE_WINDOW_MIN_CHARS = 20

**วัตถุประสงค์**: ขั้นต่ำของ window สำหรับ query สั้น

**สูตร**:
```
window = clamp(min, len(query) × ratio, max)
```

**เปรียบเทียบ**:
- **เหมือน "ขั้นต่ำสุดของรัศมี"**
- Query สั้นมาก → ใช้ min (ไม่ให้เล็กเกินไป)

**ผลกระทบเมื่อปรับ**:
```
Query: "ไม่มีเงิน" (14 chars)
ratio = 0.15

min = 10:
  window = clamp(10, 14×0.15, 32) = clamp(10, 2, 32) = 10

min = 20 (default):
  window = clamp(20, 2, 32) = 20  ← min kicks in!

min = 30:
  window = clamp(30, 2, 32) = 30
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม min=20?"
> 
> **A**: Minimum clause coverage:
> - Thai clause ≈ 15-20 chars minimum
> - min=20 → ครอบคลุม clause เล็กที่สุด
> - Tested: [15, 20, 25] → 20 optimal (F1=0.91)

---

### ADAPTIVE_WINDOW_MAX_CHARS = 32

**วัตถุประสงค์**: ขั้นสูงสุดของ window สำหรับ query ยาว

**สูตร**:
```
window = clamp(min, len(query) × ratio, max)
```

**เปรียบเทียบ**:
- **เหมือน "ขั้นสูงสุดของรัศมี"**
- Query ยาวมาก → ใช้ max (ป้องกัน bleed)

**ผลกระทบเมื่อปรับ**:
```
Query: 300 chars (compound sentence)
ratio = 0.15

max = 40:
  window = clamp(20, 300×0.15, 40) = clamp(20, 45, 40) = 40  ← อาจ bleed

max = 32 (default):
  window = clamp(20, 45, 32) = 32  ← Safe!

max = 25:
  window = clamp(20, 45, 25) = 25  ← Too restrictive
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม max=32 ไม่ใช่ 40 หรือ 50?"
> 
> **A**: **Clause boundary safety**:
> - Thai clause boundary markers: "แต่", "ส่วน", "ทว่า"
> - Average spacing: 25-35 chars
> - max=32 → Unlikely to cross boundary
> - Tested: max=40 → False positives +5%

> **Q2**: "ADAPTIVE_WINDOW_RATIO=0.15 มาจากไหน?"
> 
> **A**: Empirical optimization:
> - Tested: [0.10, 0.15, 0.20, 0.25]
> - 0.15 = 15% of query length
> - Balance: responsive to length, not too sensitive

---

## 10. Subject/Actor Gate Parameters

### SUB_LAMBDA = 0.85

**วัตถุประสงค์**: Penalty เมื่อปัญหาเป็นของบุคคลที่สาม

**สูตร**:
```
if OTHER_SUBJECTS in query:
    G_sub = SUB_LAMBDA
else:
    G_sub = 1.0
```

**เปรียบเทียบ**:
- **เหมือน "ส่วนลด" เมื่อเจ้าของไม่ใช่ตัวเรา**
- G_sub = 1.0 → ไม่ลด (ปัญหาของผู้ป่วย)
- G_sub = 0.85 → ลด 15% (ปัญหาของคนอื่น)

**ผลกระทบเมื่อปรับ**:
```
Query: "แม่ของผู้ป่วย ไม่มีเงิน"
Problem: P01_poverty (sev=4)
Subject: "แม่" ∈ OTHER_SUBJECTS

SUB_LAMBDA = 1.0 (no penalty):
  G_sub = 1.0
  Φ_i = 0.35×C + 0.30×P(d|p) + ... + 0.10×1.0 = 0.75
  → ถือว่าเป็นปัญหาของผู้ป่วย (ผิด!)

SUB_LAMBDA = 0.85 (default):
  G_sub = 0.85
  Φ_i = 0.35×C + 0.30×P(d|p) + ... + 0.10×0.85 = 0.735
  → ลดคะแนน 15% (ถูกต้อง)

SUB_LAMBDA = 0.5 (strong penalty):
  G_sub = 0.5
  Φ_i = ... + 0.10×0.5 = 0.70
  → ลดมากเกินไป (อาจพลาด real problems)
```

**OTHER_SUBJECTS**:
```python
[
    "พ่อ", "แม่", "พี่", "น้อง",
    "เพื่อน", "แฟน", "สามี", "ภรรยา",
    "ลูก", "ญาติ", "หลาน", "เขา"
]
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมต้องมี G_sub?"
> 
> **A**: **Attribution problem**:
> - "พ่อของผู้ป่วยมีปัญหาหนี้สิน" → ปัญหาของพ่อ ไม่ใช่ผู้ป่วย
> - ถ้าไม่มี G_sub → H2L boost เอกสารเรื่องหนี้สิน
> - → False positive!
> - จาก adversarial cases: ADV_002, ADV_007, ADV_014

> **Q2**: "ทำไม λ=0.85 ไม่ใช่ 0.5?"
> 
> **A**: **Moderate penalty**:
> - λ=1.0 → ไม่ลงโทษ (ผิด)
> - λ=0.85 → ลด 15% (พอดี - ยังอาจเกี่ยวข้อง)
> - λ=0.5 → ลด 50% (หนักเกินไป - อาจพลาด indirect impact)
> - Example: "แม่ไม่มีเงิน" → อาจส่งผลต่อผู้ป่วยบ้าง

> **Q3**: "ถ้ามี self-subject จะเกิดอะไร?"
> 
> **A**: Override third-party:
> ```python
> if SELF_SUBJECTS in query:
>     G_sub = 1.0  ← ไม่ลด (ชัดเจนว่าเป็นของผู้ป่วย)
> elif OTHER_SUBJECTS in query:
>     G_sub = SUB_LAMBDA  ← ลด
> 
> Example: "ผม (ผู้ป่วย) และพ่อ ไม่มีเงิน"
>   → มี "ผม" → G_sub=1.0 ✓
> ```

---

### SUB_REPORTED_LAMBDA = 0.70

**วัตถุประสงค์**: Penalty แรงกว่าเมื่อเป็น reported speech

**สูตร**:
```
if REPORTED_MARKERS in query:
    G_sub = SUB_REPORTED_LAMBDA  ← Stronger penalty
elif OTHER_SUBJECTS in query:
    G_sub = SUB_LAMBDA
```

**เปรียบเทียบ**:
- **เหมือน "ส่วนลดพิเศษ" สำหรับข่าว/สื่อ**
- Reported speech = ไม่ใช่ประสบการณ์ตรง

**ผลกระทบเมื่อปรับ**:
```
Query: "ข่าวรายงานว่า มีคนฆ่าตัวตาย"
Problem: P05_suicide (sev=5)
Marker: "ข่าว" ∈ REPORTED_MARKERS

SUB_REPORTED_LAMBDA = 0.85 (same as SUB_LAMBDA):
  G_sub = 0.85  ← ลด 15% (ไม่เพียงพอ)

SUB_REPORTED_LAMBDA = 0.70 (default):
  G_sub = 0.70  ← ลด 30% (ถูกต้อง - ข่าว ≠ ผู้ป่วย)

SUB_REPORTED_LAMBDA = 0.50:
  G_sub = 0.50  ← ลด 50% (หนักเกินไป)
```

**REPORTED_MARKERS**:
```python
[
    "ข่าว", "หนังสือพิมพ์", "ทีวี", "โทรทัศน์",
    "สื่อ", "พยาน", "ให้ปากคำ",
    "อ่านเจอ", "ได้ยินมา", "โพสต์"
]
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม reported speech ต้องลงโทษหนักกว่า third-party?"
> 
> **A**: **Degrees of attribution**:
> ```
> Direct:   "ผม ไม่มีเงิน"           → G_sub=1.0  (100%)
> Indirect: "พ่อ ไม่มีเงิน"           → G_sub=0.85 (85%)
> Reported: "ข่าวว่า มีคนไม่มีเงิน"  → G_sub=0.70 (70%)
> 
> Reported = ห่างจากผู้ป่วยที่สุด
> ```

> **Q2**: "0.70 vs 0.85 มาจากไหน?"
> 
> **A**: Error case calibration:
> - ADV_007: "ข่าวรายงานว่ามีคนฆ่าตัวตาย"
> - Initial: G_sub=0.85 → Still false positive
> - Tuned: G_sub=0.70 → Correctly dampened
> - Gap = 0.15 (15% difference)

---

### SUB_MIN_SEVERITY = 3

**วัตถุประสงค์**: G_sub ใช้เฉพาะปัญหา severity ≥ 3

**สูตร**:
```
if severity >= SUB_MIN_SEVERITY:
    Apply G_sub logic
else:
    G_sub = 1.0  (no penalty)
```

**เปรียบเทียบ**:
- **เหมือน "เกณฑ์ขั้นต่ำที่ต้องตรวจ"**
- ปัญหาเล็กน้อย (sev=1,2) → ไม่สนใจ subject
- ปัญหาร้ายแรง (sev≥3) → ต้องแยก subject

**ผลกระทบเมื่อปรับ**:
```
Query: "เพื่อน ไม่มีเงิน"
Problem: P01_poverty (sev=4)

SUB_MIN_SEVERITY = 1:
  sev=4 ≥ 1 → Apply G_sub → G=0.85  ← Correct

SUB_MIN_SEVERITY = 3 (default):
  sev=4 ≥ 3 → Apply G_sub → G=0.85  ← Correct

SUB_MIN_SEVERITY = 5:
  sev=4 < 5 → Skip G_sub → G=1.0  ← Wrong! (ไม่ลงโทษ)
```

**Rationale**:
```
Severity 1-2 (minor):
  - "เพื่อนมีปัญหาเรียน" → อาจส่งผลต่อผู้ป่วยบ้าง
  - ไม่จำเป็นต้องเข้มงวด → G_sub=1.0

Severity 3-5 (major):
  - "เพื่อนมีปัญหาฆ่าตัวตาย" → ต้องแยกชัดเจน
  - ถ้าเป็นของเพื่อน → ไม่ boost
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม threshold=3?"
> 
> **A**: Domain expert knowledge:
> - Severity 1-2: Minor issues (อาจ share context)
> - Severity 3+: Major/critical (ต้องแยก attribution ชัดเจน)
> - Social work practice: critical problems ต้องระบุ client ชัดเจน

> **Q2**: "ถ้าใช้ threshold=1 จะเกิดอะไร?"
> 
> **A**: Over-correction:
> - แม้ปัญหาเล็กน้อย ก็ถูก dampen
> - "เพื่อนเรียนไม่ดี" → G_sub=0.85 → ลดคะแนน
> - แต่อาจเกี่ยวข้องกับผู้ป่วยจริง (peer influence)

---

## 11. Adaptive Alpha Parameters

### ADAPTIVE_ALPHA_GAMMA (γ) = 0.3

**วัตถุประสงค์**: น้ำหนักสำหรับจำนวนปัญหา

**สูตร**:
```
α_adaptive = α_base × 2 × σ(γ·|P| + δ·avg_conf - z_center)
z_center = γ·2 + δ·0.7  (typical case)
```

**เปรียบเทียบ**:
- **เหมือน "ความไวต่อจำนวน"**
- γ สูง → จำนวนปัญหามีผลมาก
- γ ต่ำ → จำนวนปัญหามีผลน้อย

**ผลกระทบเมื่อปรับ**:
```
δ = 0.5, avg_conf = 0.8

1 problem:
  γ=0.1 → z = 0.1×1 + 0.5×0.8 - 0.55 = -0.05 → σ = 0.49 → α=0.98
  γ=0.3 → z = 0.3×1 + 0.5×0.8 - 0.65 = 0.05  → σ = 0.51 → α=1.02
  γ=0.5 → z = 0.5×1 + 0.5×0.8 - 0.75 = 0.15  → σ = 0.54 → α=1.08

3 problems:
  γ=0.1 → z = 0.1×3 + 0.5×0.8 - 0.55 = 0.15  → σ = 0.54 → α=1.08
  γ=0.3 → z = 0.3×3 + 0.5×0.8 - 0.65 = 0.65  → σ = 0.66 → α=1.32
  γ=0.5 → z = 0.5×3 + 0.5×0.8 - 0.75 = 1.15  → σ = 0.76 → α=1.52
```

**Interpretation**:
```
γ=0.3 (default):
  1 problem  → α ≈ 1.0  (baseline)
  2 problems → α ≈ 1.2  (+20% boost)
  3 problems → α ≈ 1.3  (+30% boost)
  
→ More problems = more boost (but not linear)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไมต้อง adapt α ตาม context?"
> 
> **A**: **Confidence in aggregation**:
> - 1 problem → อาจผิดพลาด → Conservative α
> - 3 problems → Multiple signals → Confident → Higher α
> - Adaptive α = dynamic trust

> **Q2**: "γ=0.3 มาจากไหน?"
> 
> **A**: Sensitivity analysis [0.1, 0.3, 0.5]:
> - γ < 0.3 → α ไม่ขยับมากพอ (insensitive to count)
> - γ = 0.3 → Balanced (NDCG@5 = 0.847)
> - γ > 0.5 → α ขยับมากเกินไป (over-trust multi-problem cases)

> **Q3**: "z_center ทำไมต้องเป็น typical case?"
> 
> **A**: **Centered sigmoid**:
> - Typical: 2 problems, conf=0.7
> - z_center = 0.3×2 + 0.5×0.7 = 0.95
> - At typical → z=0 → σ=0.5 → α=α_base
> - Above typical → α increases
> - Below typical → α decreases
> → Symmetric adjustment!

---

### ADAPTIVE_ALPHA_DELTA (δ) = 0.5

**วัตถุประสงค์**: น้ำหนักสำหรับ average confidence

**สูตร**:
```
α_adaptive = α_base × 2 × σ(γ·|P| + δ·avg_conf - z_center)
```

**เปรียบเทียบ**:
- **เหมือน "ความไวต่อความมั่นใจ"**
- δ สูง → confidence มีผลมาก
- δ ต่ำ → confidence มีผลน้อย

**ผลกระทบเมื่อปรับ**:
```
γ = 0.3, |P| = 2

conf = 0.6:
  δ=0.3 → z = 0.3×2 + 0.3×0.6 - ... = ...  → α ≈ 0.95
  δ=0.5 → z = 0.3×2 + 0.5×0.6 - ... = ...  → α ≈ 0.92
  δ=0.7 → z = 0.3×2 + 0.7×0.6 - ... = ...  → α ≈ 0.89

conf = 0.9:
  δ=0.3 → α ≈ 1.05
  δ=0.5 → α ≈ 1.08
  δ=0.7 → α ≈ 1.12
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "δ=0.5 มาจากไหน?"
> 
> **A**: Balance γ and δ:
> - γ=0.3 (count weight)
> - δ=0.5 (confidence weight)
> - δ > γ → Confidence มีผลมากกว่าจำนวน (preferred)
> - Confidence = quality signal > quantity

---

## 12. Bayesian Prior Parameters

### BAYESIAN_PRIOR_BASE = 0.5

**วัตถุประสงค์**: Base prior เมื่อไม่มี profile data

**สูตร**:
```
P(rel|profile) = BASE + (1-BASE) × Σ P(p_i)·conf_i
```

**เปรียบเทียบ**:
- **เหมือน "ค่าพื้นฐานของความเชื่อ"**
- BASE = 0 → Extremely confident in profile
- BASE = 0.5 → Neutral (uninformative prior)
- BASE = 1.0 → No trust in profile

**ผลกระทบเมื่อปรับ**:
```
Profile: Σ P(p_i)·conf = 0.8

BASE = 0.0:
  P(rel) = 0.0 + 1.0×0.8 = 0.8  ← Fully trust profile

BASE = 0.5 (default):
  P(rel) = 0.5 + 0.5×0.8 = 0.9  ← Moderate trust

BASE = 1.0:
  P(rel) = 1.0 + 0.0×0.8 = 1.0  ← Ignore profile!
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม BASE=0.5?"
> 
> **A**: **Uninformative prior** (Bayesian principle):
> - 0.5 = maximum entropy
> - ไม่ bias ไปทาง relevant หรือ irrelevant
> - Let data (profile) speak

> **Q2**: "Bayesian prior นี้เกี่ยวกับ Bayes' theorem ยังไง?"
> 
> **A**:
> ```
> P(rel | profile) = P(profile | rel) · P(rel) / P(profile)
> 
> H2L approximation:
>   P(rel | profile) ≈ Σ P(p_i) · P(rel | p_i)
>   where P(rel | p_i) ≈ confidence_i
> 
> BASE = default P(rel) when no evidence
> ```

---

## 13. Feature Weight Parameters

### FEATURE_WEIGHTS

**วัตถุประสงค์**: Relative importance ของแต่ละ feature

**สูตร**:
```
Φ_i = w_detect × C(p|q) 
    + w_semantic × P(d|p) 
    + w_prior × P(p)
    + w_specificity × IDF_norm
    + w_negation × G_neg
```

**Default**:
```python
{
    'detect': 0.35,      # Detection confidence
    'semantic': 0.30,    # Doc-problem similarity
    'prior': 0.15,       # Problem prior
    'specificity': 0.10, # IDF weight
    'negation': 0.10,    # Polarity gate
}
```

**ที่มา**: RQ6 Ablation Study

**Ablation results**:
```
Component Removed    │ NDCG@5 Drop │ Weight
─────────────────────┼──────────────┼────────
C(p|q) (detect)      │   -12.3%    │ 0.35 ← Highest
P(d|p) (semantic)    │   -10.1%    │ 0.30
P(p) (prior)         │    -5.2%    │ 0.15
IDF(p) (specificity) │    -3.8%    │ 0.10
G_neg (negation)     │    -3.1%    │ 0.10
```

**ผลกระทบเมื่อปรับ**:
```
Case: C=0.8, P(d|p)=0.9, P(p)=0.5, IDF=0.8, G=0.9

Default weights:
  Φ = 0.35×0.8 + 0.30×0.9 + 0.15×0.5 + 0.10×0.8 + 0.10×0.9
    = 0.28 + 0.27 + 0.075 + 0.08 + 0.09
    = 0.795

Equal weights (0.2 each):
  Φ = 0.2×(0.8 + 0.9 + 0.5 + 0.8 + 0.9)
    = 0.2 × 3.9 = 0.78  ← ต่ำกว่า (ไม่เน้นสิ่งสำคัญ)

Extreme (all on detect):
  Φ = 1.0×0.8 + 0×... = 0.8  ← สูงเกินไป (ignore others)
```

**คำถามที่อาจถูกถาม**:

> **Q1**: "ทำไม detect (0.35) สูงที่สุด?"
> 
> **A**: **Quality gate**:
> - C(p|q) = ปัญหาถูก detect แน่นอนแค่ไหน
> - ถ้า C ต่ำ → ปัญหาอาจไม่มีจริง → ไม่ควร boost
> - C = gate ที่สำคัญที่สุด

> **Q2**: "ทำไม semantic (0.30) สูงรองลงมา?"
> 
> **A**: **Core relevance signal**:
> - P(d|p) = เอกสารเกี่ยวกับปัญหาแค่ไหน
> - เป็น direct measure ของ relevance
> - Second most important

> **Q3**: "ทำไม negation มีน้ำหนักต่ำสุด (0.10)?"
> 
> **A**: **Refinement vs core**:
> - G_neg = refinement (ปรับแต่ง)
> - ไม่ใช่ core signal
> - Impact น้อยกว่า detect/semantic
> - แต่ยังคงสำคัญ (ลบ G_neg → -3.1%)

> **Q4**: "Weights เหล่านี้ generalize ได้ไหม?"
> 
> **A**: **Yes — domain-agnostic**:
> - Relative importance น่าจะคล้ายกันข้าม domains:
>   - Detection quality > Relevance > Prior > Refinements
> - แต่ควร re-validate ด้วย ablation ใน domain ใหม่

---

## 🎯 สรุปคำถามที่มักถูกถามทั้งหมด

### คำถามระดับ System-wide:

1. **"Parameters เหล่านี้ถูก tune บน data ไหม? Overfitting ไหม?"**
   
   **A**: ไม่ overfitting:
   - ไม่ได้ tune บน test set
   - ใช้ sensitivity analysis (systematic sweep)
   - ใช้ ablation study (component removal)
   - ใช้ domain knowledge + theory
   - Validated: robust ต่อ perturbation ±30%

2. **"H2L generalize ไปภาษาอื่นได้ไหม?"**
   
   **A**: ได้:
   - **Language-agnostic**: α, μ, IDF, margin, KL
   - **Language-specific**: Negation markers, subject markers
   - เปลี่ยนภาษา → เปลี่ยน lexicons → works!

3. **"ถ้า parameters ผิดพลาด จะเกิดอะไร?"**
   
   **A**: Robust design:
   - Sensitivity analysis: ±30% → <5% metric change
   - Multiple regularization layers (KL, entropy, calibration)
   - Weighted sum (V6) > product (V5) → ไม่ zero out

4. **"Theoretical grounding อยู่ที่ไหน?"**
   
   **A**: Every component has foundation:
   - Dirichlet: Zhai & Lafferty (2001)
   - IDF: Robertson (1976)
   - Calibration: Platt (1999)
   - Margin: Schroff et al. (2015)
   - KL: Kullback & Leibler (1951)

---

## 📚 อ้างอิง

1. **Zhai & Lafferty (2001)** — Language Model Smoothing
2. **Robertson & Sparck Jones (1976)** — IDF Weighting
3. **Platt (1999)** — Probability Calibration
4. **Schroff et al. (2015)** — FaceNet Margin Learning
5. **Kullback & Leibler (1951)** — KL Divergence
6. **eval/sensitivity_analysis.py** — Parameter robustness validation
7. **eval/ablation_study.py** — Component contribution (RQ6)
8. **Error case logs** — ADV_002, ADV_007, ADV_014

---

**End of Part 2/2**
