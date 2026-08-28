# ผลการประเมิน H2L (ฉบับที่ใช้อ้างอิงได้)

**ชุดข้อมูล:** held-out test split, 101 เคส, 192 gold problems
**การเทียบรหัส:** notation-aware, จับคู่แบบหนึ่งต่อหนึ่ง (`h2l/metrics.py`)
**เครื่อง:** Apple Silicon, RAM 18 GB, Ollama (local inference เท่านั้น)
**L2 failures:** 0 จาก 303 การเรียก (101 เคส × 3 configuration)

> ผลชุดก่อนหน้าทั้งหมดใช้อ้างอิงไม่ได้ ดู
> [`output/INVALID_RESULTS_NOTICE.md`](../INVALID_RESULTS_NOTICE.md)

---

## 1. ตารางหลัก

| Configuration | micro-P | micro-R | micro-F1 | micro-F2 | macro-F1 | TP | FP | FN | s/เคส |
|---|---|---|---|---|---|---|---|---|---|
| **L1 strict** (ไม่ใช้ LLM) | **0.457** | 0.474 | **0.465** | 0.471 | **0.412** | 91 | **108** | 101 | **0.01** |
| L1 + derived keywords (ไม่ใช้ LLM) | 0.334 | 0.500 | 0.401 | 0.455 | 0.380 | 96 | 191 | 96 | 0.01 |
| L1 strict + L2 (Typhoon 8B) | 0.371 | 0.500 | 0.426 | 0.467 | 0.378 | 96 | 163 | 96 | 14.01 |
| L1 derived + L2 (Typhoon 8B) | 0.281 | 0.526 | 0.366 | 0.448 | 0.356 | 101 | 259 | 91 | 14.19 |
| L1 derived + L2 (Gemma 4B) | 0.285 | **0.536** | 0.372 | 0.456 | 0.352 | **103** | 259 | **89** | 9.07 |

ไฟล์พร้อมใช้: `configuration_comparison.csv`, `configuration_comparison.tex`

---

## 2. ข้อสรุปที่ชี้ขาด: L2 ไม่เพิ่มมูลค่าให้ L1 strict

คำถามหลักของสถาปัตยกรรมสองชั้นคือ **ชั้นที่สองคุ้มค่าหรือไม่** คำตอบวัดได้จาก
ablation บน L1 strict (ซึ่งเป็นจุดทำงานที่ดีที่สุด)

| variant | micro-F1 | micro-F2 | Δ F1 | p (Holm) |
|---|---|---|---|---|
| L1 strict อย่างเดียว | 0.465 | 0.471 | — | — |
| + L2 validation (override คำปฏิเสธ) | 0.468 | **0.475** | +0.003 | 1.00 ✘ |
| + L2 validation (เคารพคำปฏิเสธ) | **0.471** | 0.470 | +0.006 | 1.00 ✘ |
| + L2 implicit problems (แบบที่ใช้จริง) | 0.426 | 0.467 | **−0.040** | **0.0066 ✔** |

**อ่านตารางนี้:** ชั้น validation ของ L2 ให้ผลบวกเล็กน้อยแต่ **แยกจากความบังเอิญ
ไม่ได้** (ค่า p ปรับแล้วเท่ากับ 1.00 ทุกตัว, 95% CI คร่อมศูนย์) ส่วนชั้น implicit
generation **ทำให้แย่ลงอย่างมีนัยสำคัญ**

จึงสรุปได้ว่า L2 ในรูปแบบใดก็ตามไม่ให้ผลตอบแทนที่พิสูจน์ได้ แต่มีต้นทุน
**ช้ากว่า 1,400 เท่า** (14.01 vs 0.01 วินาที/เคส)

---

## 3. ข้อค้นพบรอง

### 3.1 ความเสียหายของ L2 มาจาก implicit generation แทบทั้งหมด

| | บน L1 strict | บน L1 derived |
|---|---|---|
| เคสที่ L2 แก้ | 51/101 | 59/101 |
| รหัสที่เพิ่ม | 60 | 73 |
| — กู้ปัญหาที่ L1 พลาดได้จริง | 5 | 5 |
| — เกินจริง (spurious) | 55 | 68 |
| รหัสที่ตัดออก | **0** | **0** |
| edit precision | 0.083 | 0.068 |

L2 สร้าง implicit problem ที่ precision เพียง **0.07–0.08** แล้วถูก merge เข้า
problem list ของ L1 ที่ precision 0.334–0.457 — เป็นการเจือจางโดยตรง

### 3.2 ชั้น validation ของ L2 แทบไม่ทำงาน

`removals = 0` ในทุก configuration ทั้งที่การกรอง candidate คือหน้าที่หลักข้อแรก
ใน SYSTEM_PROMPT สาเหตุมี 2 ชั้น

1. **prompt directive** — ข้อ 4 ของ `L2SemanticDetector.SYSTEM_PROMPT` ระบุว่า
   > **Be Permissive, Not Restrictive** — เมื่อไม่แน่ใจ: ให้ is_valid=true

   Gemma 4B จึงตอบ `is_valid=true` ทุกครั้ง (ปฏิเสธ 0 ตัว)

2. **override ในโค้ด** — `_process_validation` (`detector.py` ~บรรทัด 3560-3575)
   เก็บ candidate ที่ L2 ปฏิเสธไว้อยู่ดีเป็น `L1-L2Disagreed` Typhoon 8B ปฏิเสธ
   21 ตัว **ถูกเก็บไว้ทั้ง 21** ในกลุ่มนั้นถูกจริง 2 spurious 19 (precision 0.095)

การเคารพคำปฏิเสธทั้งหมดให้ผลเพียง +0.006 F1 และไม่มีนัยสำคัญ

### 3.3 ขนาดโมเดล L2 ไม่มีผล

Typhoon-Gemma 4B (2.6 GB) เทียบกับ Typhoon 8B (4.9 GB): ไม่มี metric ใดต่างกัน
อย่างมีนัยสำคัญ (p ปรับแล้ว = 1.00 ทุกตัว) แต่โมเดลเล็กเร็วกว่า 1.6 เท่า

### 3.4 L2 ให้ recall เพิ่มแบบ monotone แต่ต้นทุนสูง

McNemar บน L1 strict + full L2: กู้ gold code เพิ่ม 5 ตัวจาก 192
โดยไม่สูญเสียตัวเดิม (p = 0.0625, ยังไม่ถึงเกณฑ์) เทียบกับ L1 derived เป็น 10 ตัว
(p ปรับแล้ว = 0.0022 ✔) — ทิศทางถูกต้องเสมอ แต่แลกด้วย precision −0.087 ถึง −0.177

### 3.5 53% ของ implicit code ที่ผิดเป็น near-miss ในหมวดเดียวกัน

จาก 66 รหัสที่นับเป็น spurious มี 35 ตัวอยู่ในหมวด taxonomy เดียวกับ gold

```
DISABLED_006   L2 ตอบ 0302 (แยกกันอยู่)       gold คือ 0301 (หย่าร้าง)
HOMELESS_003   L2 ตอบ 1002 (มีหนี้สิน)         gold คือ 1001 (รายได้ไม่พอ)
MENTAL_008     L2 ตอบ 1106 (การศึกษา อื่นๆ)    gold คือ 1102 (การเรียนจากความเจ็บป่วย)
```

L2 อ่านเคสถูกในระดับหมวด แต่เลือกรหัสพี่น้องผิดตัว ประเด็นนี้อาจเป็นเรื่องของ
**ระดับความละเอียดที่ควรใช้วัด** ไม่ใช่ความผิดพลาดของโมเดล — เป็นคำถามที่
ผู้เชี่ยวชาญตอบได้ (ดู §6)

---

## 4. การทดสอบนัยสำคัญ (paired, Holm–Bonferroni, α = 0.05)

Δ = treatment − baseline; CI เป็น percentile bootstrap 10,000 resamples

### 4.1 บน L1 strict (การทดลองชี้ขาด)

| treatment | micro-F1 Δ | 95% CI | p (Holm) | นัยสำคัญ |
|---|---|---|---|---|
| + L2 validation | +0.0027 | [−0.003, +0.012] | 1.0000 | ✘ |
| + L2 validation, เคารพคำปฏิเสธ | +0.0057 | [−0.012, +0.024] | 1.0000 | ✘ |
| + L2 เต็มรูปแบบ | **−0.0398** | [−0.062, −0.017] | **0.0066** | **✔** |

### 4.2 ผลของ derived keywords (L1 + derived เทียบ L1 strict)

| metric | Δ | 95% CI | p (Holm) | นัยสำคัญ |
|---|---|---|---|---|
| micro-precision | −0.1228 | [−0.165, −0.086] | 0.0010 | ✔ |
| micro-recall | +0.0260 | [+0.005, +0.050] | 0.0208 | ✔ |
| micro-F1 | −0.0646 | [−0.092, −0.036] | 0.0010 | ✔ |

### 4.3 L2 บน L1 derived (เทียบ L1 derived)

| metric | Δ | 95% CI | p (Holm) | นัยสำคัญ |
|---|---|---|---|---|
| micro-precision | −0.0539 | [−0.074, −0.035] | 0.0010 | ✔ |
| micro-recall | +0.0260 | [+0.005, +0.050] | 0.0256 | ✔ |
| micro-F1 | −0.0349 | [−0.054, −0.015] | 0.0042 | ✔ |
| gold-code recovery (McNemar) | +5 / −0 | — | 0.0625 | ✘ |

rank-biserial = −0.587 (คู่ที่ต่างกันจริง 41 จาก 101 เคส)

### 4.4 H2L เต็มรูปแบบ (derived) เทียบ L1 strict — สองปลายทาง

| metric | Δ | 95% CI | p (Holm) | นัยสำคัญ |
|---|---|---|---|---|
| micro-precision | −0.1767 | [−0.230, −0.130] | 0.0010 | ✔ |
| micro-recall | +0.0521 | [+0.024, +0.085] | 0.0012 | ✔ |
| micro-F1 | −0.0995 | [−0.135, −0.063] | 0.0010 | ✔ |
| **gold-code recovery (McNemar)** | **+10 / −0** | — | **0.0022** | **✔** |

### 4.5 Gemma 4B เทียบ Typhoon 8B

ทุก metric ให้ p (Holm) = 1.00 — ไม่มีความแตกต่าง

---

## 5. การแก้ที่ดำเนินการแล้ว

**ปิด derived keywords เป็นค่า default** — `H2LDetectorV3` เดิม hardcode
`allow_exclusive_derived_only=True` ปัจจุบันเป็น parameter ที่ default `False`
ตั้งทั้งระบบได้ด้วย `L1_ALLOW_EXCLUSIVE_DERIVED`

ผล: micro-F1 0.401 → **0.465**, micro-F2 0.455 → **0.471**, false positive
191 → **108** โดยไม่มีต้นทุนคำนวณเพิ่ม (แลกกับ recall −0.026)

การเปลี่ยนนี้ไม่ทำให้ test ใดเสียหาย และแก้ test ที่ค้างอยู่ได้ 2 ตัว
จุดทำงานเดิมยังเข้าถึงได้ผ่าน `--derived-keywords exclusive`

**แก้ timeout ของ L2** — OpenAI client เดิมสร้างโดยไม่มี timeout ทำให้ inference
server ที่ค้างบล็อก worker thread ตลอดไป (และ SIGALRM ไม่สามารถ interrupt
blocking socket read ได้ จึงเป็นเหตุผลที่ workaround เดิมไม่เคยได้ผล) ปัจจุบัน
ตั้งผ่าน `LLM_TIMEOUT` / `LLM_MAX_RETRIES` — **303 การเรียก ไม่มี failure**

---

## 6. สิ่งที่ยังทำไม่ได้ถ้าไม่มีผู้เชี่ยวชาญ

ชุดตรวจสอบพร้อมแล้วที่ `expert_review/packet/` — 30 เคส (stratified sample),
131 รายการต่อผู้ตรวจหนึ่งคน, ช่อง judgement ว่างทั้งหมด

ต้องมีนักสังคมสงเคราะห์ **อย่างน้อย 2 คน** ตรวจอย่างเป็นอิสระ จึงจะได้
1. inter-annotator agreement (κ) — ยืนยันความน่าเชื่อถือของ label อ้างอิง
2. expert gold standard สำหรับวัดระบบใหม่
3. **การตรวจสอบ ground truth สังเคราะห์เอง** — ชุดตรวจรวมรหัสจาก gold เดิมไว้
   ด้วย จึงบอกได้ว่า benchmark ที่ใช้อยู่ถูกต้องเพียงใด
4. **คำตอบว่าควรวัดที่ระดับ sub-code หรือระดับหมวด** — ซึ่งกระทบข้อสรุปใน §3.5
   โดยตรง

รายละเอียด: [`expert_review/PROTOCOL.md`](../../expert_review/PROTOCOL.md)

---

## 7. ข้อจำกัด

- test split มี 101 เคส เล็กสำหรับการอ้างอิงทั่วไป
- ผลทั้งหมดวัดเทียบ ground truth สังเคราะห์ ยังไม่ผ่านการตรวจสอบโดยผู้เชี่ยวชาญ
- โดเมนเดียว (สังคมสงเคราะห์ภาษาไทย)
- L2 ทดสอบเฉพาะ local model ขนาด 4B และ 8B ยังไม่ทดสอบโมเดลขนาดใหญ่หรือ cloud

---

## 8. ไฟล์ผลลัพธ์

| ไฟล์ | เนื้อหา |
|---|---|
| `test_l1_strict.jsonl` + `.manifest.json` | prediction + provenance (L1 strict) |
| `test_strict_typhoon8b.jsonl` + `.manifest.json` | prediction + provenance (L1 strict + L2) |
| `test_typhoon8b.jsonl` + `.manifest.json` | prediction + provenance (L1 derived + Typhoon 8B) |
| `test_gemma4b.jsonl` + `.manifest.json` | prediction + provenance (L1 derived + Gemma 4B) |
| `*_evaluation.json` | metric รายเคส + รวม + subgroup + audit + **ablation** |
| `sig_strict_l1_vs_validation.json` | นัยสำคัญ §4.1 (validation) |
| `sig_strict_l1_vs_validation_honoured.json` | นัยสำคัญ §4.1 (เคารพคำปฏิเสธ) |
| `sig_strict_l1_vs_full_l2.json` | นัยสำคัญ §4.1 (เต็มรูปแบบ) |
| `sig_strict_vs_derived.json` | นัยสำคัญ §4.2 |
| `sig_derived_vs_h2l.json` | นัยสำคัญ §4.3 |
| `sig_strict_vs_h2l.json` | นัยสำคัญ §4.4 |
| `sig_typhoon_vs_gemma.json` | นัยสำคัญ §4.5 |
| `configuration_comparison.{csv,tex}` | ตาราง §1 |

ทุก manifest บันทึก git revision และ SHA-256 ของ ground truth / taxonomy /
`detector.py` จึงตรวจสอบย้อนหลังได้ว่าตัวเลขมาจากโค้ดและข้อมูลชุดใด
