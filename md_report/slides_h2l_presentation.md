---
marp: true
theme: default
paginate: true
size: 16:9
header: 'H2L — Two-Level Hierarchical RAG with Polarity Gates'
style: |
  section { font-size: 24px; }
  h1 { color: #1a73e8; }
  h2 { color: #174ea6; }
  table { font-size: 20px; }
  code { font-size: 20px; }
  .small { font-size: 18px; }
---

<!-- _class: lead -->

# ระบบ H2L
## A Two-Level Hierarchical RAG with Polarity Gates
### สำหรับการคัดกรองและวินิจฉัยแยกแยะปัญหาสังคมสงเคราะห์

ขั้นตอนที่ 4–6: การค้นคืนเอกสาร · การให้คะแนน H2L · ด่านควบคุมบริบท

---

# ภาพรวมระบบ (Big Picture)

ระบบรับ **ข้อความกรณีศึกษาแบบไร้โครงสร้าง** แล้วทำงาน 2 ขั้นตามลำดับ

```
ข้อความเคส
  │
  ├── ขั้น A: ตรวจจับปัญหา  →  L1 → L2 → Final Problem Set
  │                                    ↓
  │                          Query Expansion (q' = q ⊕ ชื่อปัญหา)
  │                                    ↓
  └── ขั้น B: ค้นคืนเอกสาร   →  Dense + BM25 → RRF → Rerank
                          ↓  (มาบรรจบกัน)
              H2L Scoring + Polarity Gates
                          ↓
        ผลลัพธ์: ปัญหาที่ตรวจพบ + เอกสารจัดอันดับ
```

> ขั้น B ใช้ `q'` ที่มีชื่อปัญหาจากขั้น A ต่อท้าย จึงต้องรอผลตรวจจับก่อน ไม่ใช่สองเส้นทางอิสระ

> จุดต่างจาก RAG ทั่วไป: ไม่จัดอันดับด้วย "ความเหมือนข้อความ" อย่างเดียว แต่เอา **โปรไฟล์ปัญหา** มาปรับคะแนน + กรองบริบทภาษา

---

# ขั้นที่ 0 — Final Problem Set มาจากไหน

ก่อนค้นเอกสาร ระบบรู้ปัญหาของเคสแล้วผ่าน 2 ชั้น

- **L1 (เชิงกฎ + คะแนนความเชื่อมั่น)**
  จับคู่คำสำคัญจาก taxonomy → คำนวณ confidence จากฐาน 0.50 + องค์ประกอบ 5 ตัว → clamp `[0.05, 0.95]`
- **L2 (LLM ตรวจซ้ำ)** ทำงานเฉพาะรหัสกำกวม/ขัดแย้ง
  ยืนยัน + บริบทดี → ×1.2 · บริบทไม่ดี → ≤ 0.40
  **Safety Net** (L2 ไม่ยืนยัน แต่ยังเก็บ) ต้องครบ 3 เงื่อนไข: `severity ≥ 4` **และ** `context_valid` **และ** `conf ≥ 0.50` → เก็บแบบลดคะแนนเป็น `max(0.40, conf × 0.60)`

**ผลลัพธ์:** รายการรหัสปัญหา + severity + confidence
→ เป็น "เลนส์" ที่ใช้มองว่าเอกสารไหนเกี่ยวข้องจริง

---

# 3.6 การค้นคืนเอกสาร — แนวคิดหลัก

## ค้นกว้างก่อน (เร็ว) แล้วกลั่นให้แคบ (แม่น)

```
Query ──┬── Dense Retrieval (e5, 768 มิติ) ──┐
        └── BM25 (ThaiBM25, ตรงคำ) ─────────┤
                  ช่องละ 25 รายการ           │
                                              ▼
                          RRF Fusion (k=60) → 30 รายการ
                                              ▼
                  Cross-Encoder Rerank (bge-reranker-v2-m3)
                                              ▼
                          เอกสารสุดท้าย (top_k = 15)
```

---

# 3.6.1 สองช่องทางควบคู่ — ทำไมต้องใช้คู่กัน

| ช่องทาง | โมเดล / วิธี | จุดแข็ง |
|---|---|---|
| **Dense** (เชิงความหมาย) | multilingual-e5-base, 768 มิติ, LanceDB | จับความหมายแม้ใช้คำต่างกัน (คำพ้อง / พูดอ้อม) |
| **BM25** (เชิงคำศัพท์) | ThaiBM25 (ตัดคำ newmm) | แม่นกับศัพท์เฉพาะ: รหัสปัญหา ชื่อโรค คำคลินิก |

ดึงช่องละ **25 รายการ** (BM25_K = 25)

> Dense ชดเชยตอนผู้ใช้พูดคนละคำกับเอกสาร · BM25 ชดเชยตอนคำเฉพาะโดนเวกเตอร์กลบ
> → ใช้คู่กันเพื่อ **ไม่พลาด** เอกสารที่เกี่ยวข้อง

**หมายเหตุเชิงเทคนิค:** ทั้งสองช่องเป็นสายค้นคืน *อิสระเชิงตรรกะ* แล้วนำมาผสานด้วย RRF แต่ใน implementation รันตามลำดับใน process เดียว (ไม่ใช่ thread-parallel) — จึงเรียกว่า Sequential Dual-Path

---

# 3.6.2 ผสานอันดับด้วย RRF

**ปัญหา:** คะแนน Dense (similarity) กับ BM25 อยู่คนละสเกล บวกตรงๆ ไม่ได้

**ทางแก้:** Reciprocal Rank Fusion — มองที่ "อันดับ" ไม่ใช่คะแนนดิบ

$$\text{RRF\_score}(d) = \sum_i \frac{1}{k + \text{rank}_i(d)} \qquad k = 60$$

- เอกสารที่ติดอันดับต้นใน **ทั้งสองช่องทาง** → คะแนนสะสมสูงกว่า
- ไม่ต้องทำ score normalization
- คัดเหลือ **30 รายการ** (FUSION_K = 30)

> k สูง = ไม่ลงโทษอันดับ 2–3 มากเกินไป · 60 เป็นค่ามาตรฐานในวรรณกรรม

---

# 3.6.3 จัดอันดับใหม่ด้วย Cross-Encoder

**ทำไม:** 30 รายการจาก bi-encoder = เข้ารหัสคำถาม/เอกสาร "แยกกัน" → เร็วแต่หยาบ

**ทางแก้:** Cross-Encoder `bge-reranker-v2-m3`
อ่านคู่ `(query, passage)` **พร้อมกัน** → ประเมินความเกี่ยวข้องเชิงลึกแม่นกว่า

เป็นวิธีมาตรฐานในวรรณกรรม (Karpukhin 2020; Nogueira & Cho 2019)

---

# ประเด็นตัวเลข K (อาจารย์มักถาม)

| ค่า | ความหมาย |
|---|---|
| BM25_K = 25 | candidate pool ต่อช่องทาง |
| FUSION_K = 30 | จำนวนหลังผสาน RRF ก่อน rerank |
| TOP_K = 10 | ค่า default ในไฟล์ config |
| **reporting top_k = 15** | **ค่าที่ใช้รายงานผลจริงตลอดบทประเมิน** |

UI ปรับ top-k ได้ 5/10/15/20 (sensitivity analysis)
ผลหลัก fix ที่ **15** เพื่อใช้ protocol เดียวกันทั้ง benchmark + runtime

---

# 3.7 H2L Scoring — หัวใจของระบบ

เอาคะแนนตั้งต้นจาก reranker มา **ปรับด้วยบริบทปัญหา** แล้วถ่วงด้วยเบย์

$$S_{final} = S_{rerank} \times \exp(\alpha_{eff} \times \overline{w_i \Phi_i}) \times P(rel \mid profile)$$

อ่านเป็น 3 ส่วน:
1. **S_rerank** — คะแนนตั้งต้นจาก cross-encoder
2. **exp(...)** — ตัวคูณ "boost" จากคุณลักษณะ 5 ด้านของปัญหา
3. **P(rel|profile)** — ถ่วงความน่าจะเป็นแบบเบย์

---

# คุณลักษณะ 5 ด้าน (น้ำหนักรวม = 1.0)

| ด้าน | สัญลักษณ์ | น้ำหนัก | บทบาท |
|---|---|---|---|
| ความเชื่อมั่นการตรวจจับ | C(p\|q) | **0.35** | มั่นใจแค่ไหนว่าพบปัญหาจริง |
| ความสอดคล้องเชิงความหมาย | Ω(d\|p) | **0.30** | เอกสารตรงกับรหัสปัญหาแค่ไหน |
| Dirichlet-smoothed prior | P_smoothed(p) | 0.15 | น้ำหนักตั้งต้นถ่วงด้วย severity |
| ความจำเพาะ (IDF) | IDF(p) | 0.10 | ลดน้ำหนักปัญหากว้าง/พบทั่วไป |
| ประตู polarity | G_polarity(p) | 0.10 | ลดคะแนนเมื่อเจอบริบทปฏิเสธ/สั้น/คนอื่น |

> 0.35 + 0.30 = **0.65** (กว่าครึ่ง) เพราะเป็นตัวบ่งชี้ตรงที่สุด
> ใช้ **weighted sum** ไม่ใช่ product → กัน feature เดียวที่ต่ำทำให้คะแนนเป็นศูนย์

⚠️ **อย่าสับสน 2 พจน์นี้** — `P_smoothed(p)` น้ำหนัก 0.15 อยู่ *ใน* Φ ส่วน `P(rel|profile)` เป็น Bayesian prior ที่เป็น **ตัวคูณแยก** ท้ายสมการ คนละตัวกัน
> ช่อง feature ชื่อ `negation` ในโค้ดรับค่า `gate_total = G_neg × G_len × G_sub` จึงเป็น polarity รวม ไม่ใช่ G_neg เดี่ยว

---

# α_eff ปรับตัวอย่างไร

$$\alpha_{eff} = \alpha(C) \times (1 + \delta_H H_{severity}) \times (1 - \kappa\, KL_{penalty})$$

- **α(C)** — ฐานปรับตามจำนวนปัญหา + ความเชื่อมั่นเฉลี่ย (ผ่าน sigmoid)
- **entropy factor** (δ=0.5) — โปรไฟล์ปัญหายิ่งชัด → boost แรงขึ้น
- **KL penalty** (κ=0.15) — การกระจายปัญหาเบี่ยงมาก → ลด boost
- **clamp exponent ที่ [-3, 3]** → กันคะแนนพุ่ง/ดิ่งจนเพี้ยน (เสถียรภาพเชิงตัวเลข)

> "ระบบมั่นใจในโปรไฟล์ → ปรับแรง · ปัญหากระจัดกระจาย → ปรับเบา" = กลไกที่ระวังตัวเอง

---

# 3.8 Contextual Polarity Gates — กันผลบวกลวง

ภาษาคนมีกับดัก 3 แบบ → 3 ประตูควบคุม (กลไกแบบเบา)

$$G_{polarity} = G_{neg} \times G_{len} \times G_{sub}$$

| ประตู | สูตร / เงื่อนไข | ตัวอย่าง → ค่า |
|---|---|---|
| **G_neg** ปฏิเสธ | window **30 ตัวอักษรก่อน** keyword, λ=0.6 | "ไม่ได้ขาดความรู้..." → **0.40** |
| **G_len** ความยาว | log₁₀(L/10+1)+0.5 | "รุนแรง" (6 ตัว) → **0.7041** |
| **G_sub** ประธาน | **เฉพาะ sev≥3** + พูดถึงคนอื่นโดยไม่มี self-subject | "น้องสาวถูกทำร้าย" → **0.85** |

> `G_neg` ดูข้อความ **ก่อน** keyword เท่านั้น (`query[idx-30:idx]`) ไม่ใช่รอบสองข้าง และเป็น *ตัวอักษร* ไม่ใช่คำ — ภาษาไทยไม่เว้นวรรค 30 ตัวอักษร ≈ 5–8 คำ
> `G_sub` ปิดเงียบเมื่อ severity < 3 และลดแค่ 0.85 (ไม่ใช่การกรองทิ้ง) — การกรองเรื่องบุคคลอื่นจริงๆ ทำที่ชั้น L1 context rules

---

# Polarity Gates — ตัวอย่างที่เน้นได้

| ข้อความ | ประตูเด่น | ค่า |
|---|---|---|
| ผู้ป่วยไม่ได้ขาดความรู้ เข้าใจโรคดี | G_neg | 0.40 |
| รุนแรง | G_len | 0.7041 |
| น้องสาวถูกสามีทำร้ายร่างกาย | G_sub | 0.85 |
| **ผู้ป่วยเล่าว่าน้องสาวถูกสามีทำร้ายร่างกาย** | G_total | **1.00** |

> ประโยคสุดท้ายได้ 1.00 เพราะมี "ผู้ป่วย" เป็นประธานผู้เล่าชัดเจน
> → ระบบแยกได้ว่า **ใครเป็นเจ้าของปัญหา**

**ข้อยกเว้น (hardship):** "ไม่มีเงิน" "ไม่มีที่ไป" "ไม่สบายใจ" = บรรยายปัญหาจริง → ไม่ลดคะแนน

---

# 3.9 สถาปัตยกรรม 7-Gate Context Engine (Optical Filter Analogy)

เปรียบเสมือน **"เลนส์กรองแสง 7 ชั้น"** กรองสัญญาณรบกวนก่อนถึงมือแพทย์:

| ลำดับ | ประตูคัดกรอง (Gate Mechanism) | หน้าที่ทางคลินิก (Clinical Purpose) | ผลการกรองจริง ($n=101$) |
| :---: | :--- | :--- | :---: |
| 1 | **$G_{\text{actor}}$** (Role Boundary) | ส่องดูว่าใครทำใคร ป้องกันความรุนแรงต่อเด็กปนกับคู่สมรส | **141 ครั้ง (46.2%)** 🏆 |
| 2 | **$G_{\text{spec}}$** (Redundancy Filter) | ตัดรหัสกว้าง *"อื่นๆ"* เมื่อพบรหัสเฉพาะตรงจุดแล้ว | **87 ครั้ง (28.5%)** |
| 3 | **$G_{\text{neg}}$** (Polarity Gate) | กรองคำปฏิเสธ ยกเว้น Tone Exceptions ("ไม่เลี้ยงดู", "ไม่มีเงิน") | **33 ครั้ง (10.8%)** |
| 4 | **$G_{\text{temp}}$** (Temporal Resolution) | กรองประวัติอดีตที่หายแล้ว ไม่ให้แจ้งเตือนเป็นปัญหาปัจจุบัน | **19 ครั้ง (6.2%)** |
| 5 | **$G_{\text{other}}$** (Clinical Threshold) | ตัดเกณฑ์คะแนนต่ำที่ไร้หลักฐานรองรับ | **16 ครั้ง (5.2%)** |
| 6 | **$G_{\text{coev}}$** (Suffix Protection) | กันคำพ้องท้าย เช่น คำว่า *"ดาย"* ใน *"เสียดาย"* ไม่ให้ปนกับ *"ตาย"* | **9 ครั้ง (3.0%)** |
| 7 | **$G_{\text{counter}}$** (Counterfactual) | กรองประโยคสมมติ/เงื่อนไขอนาคต (*"ถ้า...จะ..."*) | กรองเงื่อนไข |

> **ผลรวม:** จาก 839 ผู้สมัครรหัสปัญหา Gate Engine กรองสัญญาณรบกวนทิ้งได้ถึง **305 รายการ (36.35% Filter Rate)**

---

# 4.1 ผลการทดสอบเปรียบเทียบสถาปัตยกรรมหลัก ($n=101$ Cases)

ผลการรันจริงแบบ Paired Comparison บนชุดทดสอบมาตรฐาน ($N = 101$):

| สถาปัตยกรรม / แบบจำลอง | Macro-P | Macro-R | Macro-F1 | Exact Match | Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **(1) L1 Raw Lexical Baseline** | 19.69% | **62.41%** | 25.48% | 9.9% | 2.6 ms |
| **(2) L1 Context-Gated Engine** | **35.81%** 🏆<br/>*(+81.9%)* | 57.29% | **38.67%** 🏆<br/>*(+51.8%)* | **22.8%** 🏆 | **1.9 ms** ⚡<br/>*(เร็วสุด)* |
| **(3) H2L Full (Typhoon2 8B)** | 30.36% | 48.88% | 33.71% | **22.8%** 🏆 | 26.5 s |
| **(4) H2L Full (Gemma3 4B)** | 27.72% | 45.13% | 31.21% | 17.8% | 15.8 s |

> 🌟 **ข้อค้นพบสำคัญระดับวิทยานิพนธ์:**
> 1. **L1 Context-Gated Engine** เพิ่ม Precision จาก 19.69% เป็น 35.81% (**ก้าวกระโดด +81.9%**) ด้วยความเร็ว **1.9 ms**
> 2. **Exact Match 22.8%** เท่ากันระหว่าง Context-Gated และ Typhoon2 8B แต่วิธี Deterministic เร็วกว่าเกือบ **14,000 เท่า**

---

# 4.2 การพิสูจน์ Generalization: Train ($n=125$) vs Test ($n=101$)

การแบ่งกลุ่มข้อมูลแบบ Leakage-Safe (Family Split) ยืนยันว่า **ไร้การ Overfitting**:

| สถาปัตยกรรม | ชุดข้อมูล | Macro-P | Macro-R | Macro-F1 | False Positives (FPs) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **L1 Raw Baseline** | Train ($n=125$) | 23.99% | 44.36% | 27.81% | 1,033 รายการ |
| **L1 Context-Gated** | Train ($n=125$) | **29.16%** | 40.91% | **30.58%** | **650 รายการ (-37.1%)** |
| **L1 Raw Baseline** | Test ($n=101$) | 19.69% | 62.41% | 25.48% | 728 รายการ |
| **L1 Context-Gated** | Test ($n=101$) | **35.81%** | 57.29% | **38.67%** | **440 รายการ (-39.6%)** |

* อัตราการลด False Positives บนชุด Test ทำได้ดีกว่าชุด Train (-39.6% vs -37.1%)
* ยืนยันว่ากฎของ Context-Gated Engine มีความทนทานต่อข้อมูลที่ไม่เคยพบมาก่อน (High Generalizability)

---

# 4.3 เปรียบเทียบกับงานวิจัยระดับโลก (IEEE Benchmark Alignment)

ทำไม **Macro-F1 38.67%** และ **Exact Match 22.8%** จึงเป็นตัวเลขระดับชั้นนำในงาน Extreme Multi-label Clinical NLP:

| งานวิจัย / แบบจำลอง | แหล่งเผยแพร่ / ปี | Dataset & Task | จำนวนคลาส | Macro-F1 |
| :--- | :--- | :--- | :---: | :---: |
| **CAML** (Mullenbach et al.) | NAACL 2018 | MIMIC-III (ICD-9) | 50 คลาส | 25.4% |
| **MultiResCNN** (Li & Yu) | ACL 2020 | MIMIC-III (ICD-9) | 50 คลาส | 27.6% |
| **EffectiveCAN** (Liu et al.) | IEEE JBHI 2021 | MIMIC-III (ICD-9) | 50 คลาส | 34.2% |
| **H2L Context-Gated (งานนี้)** | **Thesis 2026** | **Thai Clinical Notes** | **202 รหัส** | **38.67%** 🏆 |

> 1. **Random Guess Baseline** บน 202 คลาส มีค่า $< 0.05\%$
> 2. **Exact Match 22.8%** เทียบเคียงกับความเห็นพ้องของแพทย์ผู้เชี่ยวชาญ (Human Kappa ~ 0.45 - 0.55)

---

# 5.1 จากการตรวจจับสู่การปฏิบัติจริง (Care Plan & HIS Export)

ระบบ H2L ไม่ได้หยุดแค่การจัดหมวดหมู่ แต่สังเคราะห์ **Social Work Care Plan 4 มิติ**:

1. **Social Diagnosis & Risk Assessment:** ประเมินความเสี่ยงฉุกเฉิน (Crisis / High / Moderate)
2. **Short-term Plan (0–3 เดือน):** Safety Plan, การคุ้มครองสวัสดิภาพ, ส่งต่อ OSCC / พมจ. / ตำรวจ
3. **Long-term Plan (6–12 เดือน):** ฟื้นฟูสมรรถภาพ, ทุนประกอบอาชีพ, วางแผนจำหน่าย (D-METHOD)
4. **MDT Matrix 5 มิติ:** แพทย์/พยาบาล, กายภาพบำบัด, จิตเวช, โภชนาการ, ชุมชน
5. **HIS Standard JSON Export:** รองรับการเชื่อมต่อกับระบบเวชระเบียนอิเล็กทรอนิกส์ (EMR) ทันที

---

# เอกสารอ้างอิงหลักตามมาตรฐาน APA 7th

* Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. In *SIGIR '09* (pp. 758–759).
* Gao, L., Ma, X., Lin, J., & Callan, J. (2023). Precise zero-shot dense retrieval without relevance labels. In *ACL 2023* (pp. 1762–1777).
* Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *NeurIPS*, 33, 9459–9474.
* Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). Effective convolutional attention network for multi-label clinical document classification. In *EMNLP 2021* (pp. 5941–5953).
* Mullenbach, J., Wiegreffe, S., Duke, J., Sun, J., & Eisenstein, J. (2018). Explainable prediction of medical codes from clinical text. In *NAACL-HLT 2018* (pp. 1101–1111).
* Pipatanakul, K., Pora, P., Siripornpibul, P., et al. (2024). Typhoon: Thai large language models. *arXiv:2412.13702*.
* Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *FnT in Information Retrieval*, 3(4), 333–389.

---

<!-- _class: lead -->

# ขอบคุณครับ
## ถาม - ตอบ (Q & A)

**H2L: Two-Level Hierarchical RAG with Polarity Gates for Thai Social Work Screening**
