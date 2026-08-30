# Evaluation Runbook — H2L Problem Detection

ขั้นตอนทั้งหมดที่จำเป็นต่อการทำผลลัพธ์ซ้ำ ตั้งแต่ raw prediction จนถึงตาราง
ที่ใช้ในบทความ ทุกคำสั่งรันได้จาก repository root

---

## 0. องค์ประกอบและหน้าที่

| โมดูล | หน้าที่ | ไม่ทำอะไร |
|---|---|---|
| `h2l/detector.py` | ตรรกะการตรวจจับทั้งหมด (`L1ContextAwareDetector`, `L2SemanticDetector`, `H2LDetectorV3`) | — |
| `h2l/run_detection.py` | จัดคิวงาน กำหนด deadline บันทึกผล | **ไม่มี**ตรรกะการตรวจจับ |
| `h2l/metrics.py` | การเทียบรหัสและคำนวณ P/R/F1 | ไม่อ่านไฟล์ |
| `h2l/evaluate.py` | ให้คะแนน เปรียบเทียบ L1 vs H2L | ไม่ทดสอบสถิติ |
| `h2l/significance.py` | ทดสอบนัยสำคัญแบบจับคู่ | ไม่คำนวณ metric เอง |
| `expert_review/` | การตรวจสอบโดยผู้เชี่ยวชาญจริง | **ไม่สร้าง label เอง** |

หลักที่ยึด: ตรรกะการตรวจจับมีที่เดียวคือ `detector.py` การเทียบรหัสมีที่เดียว
คือ `metrics.py` โมดูลอื่นห้ามเขียนซ้ำ

---

## 1. ข้อกำหนดเบื้องต้น

```bash
# local inference server ต้องทำงานอยู่ และดึงโมเดลมาแล้ว
ollama serve &
ollama pull scb10x/llama3.1-typhoon2-8b-instruct
ollama pull h2l/typhoon-gemma3-4b-templatefix-v2
```

> `run_detection.py` จะลบ `ANTHROPIC_API_KEY` และ `OPENROUTER_API_KEY` ออกจาก
> environment เสมอ เพื่อกันไม่ให้ cloud key ที่ค้างอยู่เปลี่ยนระบบที่กำลังวัด
> โดยไม่รู้ตัว

### โมเดลต้องประกาศ `num_ctx` ในตัวเอง

prompt ของ L2 ใน discovery mode ยาว **3.6–3.9k token** ถ้า tag ไม่ประกาศ
`num_ctx` ไว้ Ollama จะใช้ค่า default ของมันเอง (วัดได้ 4096) ซึ่งไม่พอ
`run_detection` จะ**ปฏิเสธไม่ให้รันเริ่ม** พร้อมบอกวิธีแก้ (ดู §8.7)

ตั้งค่าเป็นราย request ไม่ได้ เพราะ `/v1/chat/completions` ทิ้ง
`options.num_ctx` เงียบ ๆ ต้องสร้าง tag ใหม่

```bash
# ตรวจว่า tag ประกาศ num_ctx ไว้หรือยัง
ollama show --parameters h2l/typhoon-gemma3-4b-templatefix-v2:latest

# tag ที่ผลรันปัจจุบันใช้ สร้างจาก Modelfile ที่อยู่ในรีโป
ollama create h2l/typhoon-gemma3-4b-ctx8k:latest \
    -f models/typhoon-gemma3-4b-ctx8k.Modelfile
```

`models/typhoon-gemma3-4b-ctx8k.Modelfile` ถูก commit ไว้ในรีโป เพื่อให้ tag ที่
ผลรันอ้างถึงสร้างซ้ำได้ (ไม่ทับ tag เดิม เพื่อให้ผลเก่าตรวจย้อนได้)

`scb10x/llama3.1-typhoon2-8b-instruct` ประกาศ `num_ctx 8192` มาแล้วในตัว
จึงใช้ได้เลย ส่วน Gemma 4B ต้องใช้ tag `h2l/typhoon-gemma3-4b-ctx8k:latest`

### หน่วยความจำว่างมีผลต่อตัวเลขเวลา

**ปิดโปรแกรมอื่นก่อนวัดเวลา** โมเดลเดียวกันบนเครื่องเดียวกันวัดได้ 231 วินาที/เคส
ตอน RAM ว่าง 2.1 GiB และ 20.4 วินาที/เคส ตอนเครื่องว่าง (generation ตกจาก
~40 เหลือ 4.75 tok/s) `run_detection` จะ**เตือน** ถ้า RAM ว่างน้อยกว่า 1.3 เท่า
ของขนาดโมเดล

manifest บันทึกหน่วยความจำไว้ **สองค่า** ต้องดูทั้งคู่

| ฟิลด์ | ความหมาย |
|---|---|
| `memory_available_bytes` | RAM ว่าง **ตอนเริ่ม** รัน |
| `memory_floor_bytes` | ค่า **ต่ำสุด** ที่วัดได้ระหว่างรัน (สุ่มทุกเคสที่จบ) |

ค่าแรกเป็นแค่ snapshot เดียว และรันยาว ๆ อยู่ได้นานกว่าเงื่อนไขนั้น — พบจริงใน
รัน 101 เคสที่เริ่มด้วย 6.7 GiB ผ่าน preflight แล้วตกลงเหลือ 1.8 GiB กลางทาง
latency ต่อเคสขยับ ~26 → ~68 → ~25 วินาที ถ้าดูแต่ค่าแรกจะรับประกันสภาพที่
เลิกเป็นจริงไปแล้ว

ถ้า `memory_floor_bytes` ต่ำกว่าครึ่งหนึ่งของค่าเริ่มต้น สรุปท้ายรันจะเตือน
ให้ถือว่าตัวเลข s/เคส ของรันนั้นใช้ไม่ได้ (**metric อื่นยังใช้ได้** ความช้าไม่
เปลี่ยนคำตอบของโมเดล เปลี่ยนแต่เวลา)

> รันที่ทำก่อน 2026-08-29 ไม่มีสองฟิลด์นี้ ต้องย้อนดูจากล็อกของ Ollama
> (`grep evicting ~/.ollama/logs/server*.log`) แทน

### จำนวน worker

**ใช้ `--workers 1`** ข้อมูลที่วัดได้บนเครื่องพัฒนา (Apple Silicon, RAM 18 GB,
Typhoon 8B):

| workers | latency ต่อ call | throughput |
|---|---|---|
| 1 | 16–18 s | ~3.4 เคส/นาที |
| 2 | 41 s | ~3.4 เคส/นาที |

Ollama ประมวลผลทีละคำขอ การเพิ่ม worker จึงไม่เพิ่ม throughput แต่ทำให้
tail latency แย่ลงจนเสี่ยงชน timeout (สังเกตค่าสูงสุด 84 s ที่ 2 workers)

---

## 2. รัน detection

```bash
python3 -m h2l.run_detection \
    --split test \
    --workers 1 \
    --timeout 150 \
    --model "scb10x/llama3.1-typhoon2-8b-instruct:latest" \
    --output output/runs/test_typhoon8b.jsonl
```

ได้ 2 ไฟล์

- `…jsonl` — หนึ่งบรรทัดต่อหนึ่งเคส มีทั้ง `l1_codes` และ `h2l_codes`
  จาก detector ตัวเดียวกัน จึงเป็นการเปรียบเทียบแบบจับคู่โดยสมบูรณ์
- `…manifest.json` — provenance: git revision, SHA-256 ของ ground truth /
  taxonomy / `detector.py`, ชื่อโมเดล, เวลาที่ใช้

ตัวเลือกที่ใช้บ่อย

| flag | ผล |
|---|---|
| `--resume` | ทำต่อจากไฟล์เดิม ข้ามเคสที่บันทึกแล้ว |
| `--limit N` | รันแค่ N เคสแรก (สำหรับ smoke test) |
| `--split all` | ใช้ทุกเคส — **ห้ามใช้รายงานผล** เพราะปน train |
| `--derived-keywords exclusive` | เปิด derived keywords (recall สูงขึ้น, precision ต่ำลงมาก) |
| `--no-l2` | รันเฉพาะชั้น L1 |

### ค่า default ของ derived keywords

ตั้งแต่การวัดบน test split ค่า default คือ **`strict`** (ใช้เฉพาะ curated keyword)
เพราะให้ผลดีกว่าทั้ง F1 (0.465 vs 0.401) และ F2 (0.471 vs 0.455) ค่าเดิม
`exclusive` ยังเรียกใช้ได้ผ่าน flag นี้ หรือตั้งทั้งระบบด้วย
`L1_ALLOW_EXCLUSIVE_DERIVED=true` ใน environment

---

## 3. ให้คะแนน

```bash
python3 -m h2l.evaluate output/runs/test_typhoon8b.jsonl
```

รายงาน micro/macro P-R-F1 ของทั้งสองอาร์ม, แยกตาม complexity และ category,
และ **audit ว่า L2 แก้อะไรบ้าง** — แยกให้ชัดระหว่างการเพิ่มรหัสที่กู้ปัญหา
ที่ L1 พลาด กับการตัดรหัสที่เป็น false positive ซึ่งค่า F1 รวมกลบทับไว้

---

## 4. ทดสอบนัยสำคัญ

เปรียบเทียบสอง arm แบบจับคู่ (มาจากไฟล์เดียวกันหรือคนละไฟล์ก็ได้)

```bash
# L2 เพิ่มอะไรให้ L1 บ้าง (สอง arm ในไฟล์เดียวกัน)
python3 -m h2l.significance \
    --baseline  "L1 derived=output/runs/test_typhoon8b.jsonl:l1" \
    --treatment "H2L Typhoon 8B=output/runs/test_typhoon8b.jsonl:h2l" \
    --output output/runs/sig_derived_vs_h2l.json

# เทียบข้าม configuration (คนละไฟล์)
python3 -m h2l.significance \
    --baseline  "L1 strict=output/runs/test_l1_strict.jsonl:l1" \
    --treatment "H2L Typhoon 8B=output/runs/test_typhoon8b.jsonl:h2l" \
    --output output/runs/sig_strict_vs_h2l.json
```

case_id ของทั้งสอง arm ต้องตรงกันทุกตัว มิฉะนั้นจะไม่ใช่การเปรียบเทียบแบบจับคู่
และเครื่องมือจะหยุดทำงานพร้อมแจ้งว่าเคสไหนไม่ตรง

ทดสอบ 3 แบบ ปรับค่า p ด้วย Holm–Bonferroni ภายในกลุ่ม

| การทดสอบ | ตอบคำถาม |
|---|---|
| paired bootstrap (10,000 resamples) | micro-P/R/F1 ต่างกันจริงหรือไม่ — micro-F1 เป็นอัตราส่วนจากผลรวม จึงใช้การทดสอบที่เฉลี่ยค่ารายเคสไม่ได้ |
| Wilcoxon signed-rank | F1 รายเคสต่างกันหรือไม่ พร้อมรายงาน **จำนวนคู่ที่ต่างกันจริง** |
| McNemar exact | รหัสเฉลยแต่ละตัวถูกกู้คืนโดยอาร์มไหน — แยกผลด้าน recall ออกจาก precision |

### arm ที่เลือกได้

| arm | ความหมาย |
|---|---|
| `l1` | ผลของชั้น L1 เท่านั้น |
| `h2l` | ผลเต็มรูปแบบตามที่ระบบส่งออกจริง |
| `validation_only` | L1 + L2 validation ตัด implicit problems ออก |
| `validation_rejections_honoured` | เหมือนบน แต่เคารพคำปฏิเสธของ L2 ด้วย |
| `validation_unadjudicated_dropped` | เหมือนบน แต่ตัด candidate ที่ส่งไปให้ L2 แล้ว L2 ไม่ตอบ ออกด้วย |

สาม arm หลังคำนวณจาก `detection_level` ของแต่ละ problem ในไฟล์เดิม จึงทดสอบ
ablation variant ได้โดย**ไม่ต้องเรียก LLM ใหม่** และใช้นิยามชุดเดียวกับตาราง
ablation ใน `h2l.evaluate` (มี test บังคับไว้ว่าต้องตรงกัน)

### ความหมายของ `detection_level`

ค่านี้บอกว่า candidate หนึ่งผ่านอะไรมา จึงเป็นฐานของทุก ablation arm

| ระดับ | ความหมาย |
|---|---|
| `L1` | L1 มั่นใจ ไม่ได้ส่งให้ L2 ตรวจ |
| `L1-NeedsValidation` | L1 ขอความเห็นที่สอง แต่ยังไม่ได้เรียก L2 |
| `L1-Validated` | ส่งให้ L2 แล้ว L2 ยืนยัน |
| `L1-L2Disagreed` | ส่งให้ L2 แล้ว L2 ปฏิเสธ แต่ระบบคงไว้ (override) |
| `L1-L2Unadjudicated` | ส่งให้ L2 แล้ว **L2 ไม่ตอบเรื่องรหัสนี้** จึงลดความเชื่อมั่นลงครึ่งหนึ่ง |
| `L2`, `L2-NeedsReview` | L2 เสนอเป็น implicit problem |

`L1-L2Unadjudicated` เป็นสถานะที่แยกออกมาเพราะ "L2 เงียบ" ไม่เท่ากับ "L2 รับรอง"
ดู §8

> รายงาน `n_informative` ควบคู่กับ p-value เสมอ ค่า p ต่ำที่มาจากคู่ที่ต่างกัน
> เพียงไม่กี่คู่ เป็นข้ออ้างที่อ่อนกว่าที่ขนาดตัวอย่างบอก

---

## 5. ตารางสำหรับต้นฉบับ (LaTeX พร้อมวาง)

ตารางทุกตัวอ่านจาก artefact ที่ run ผลิตไว้ **ไม่คำนวณเลขใหม่** ตัวเลขในต้นฉบับ
จึงขัดกับ JSON ที่มาไม่ได้ ต้องใช้ `\usepackage{booktabs}` (มีอยู่แล้วใน IEEEtran)

### 5.1 ตารางเปรียบเทียบ configuration

```bash
python3 -m h2l.report \
    "L1 strict (no LLM)=output/runs/rerun_l1_strict_evaluation.json:l1" \
    "L1 + derived keywords (no LLM)=output/runs/rerun_l1_derived_evaluation.json:l1" \
    "H2L: L1 strict + Typhoon 8B=output/runs/fix_strict_typhoon8b_evaluation.json:h2l" \
    "H2L: L1 strict + Gemma 4B=output/runs/fix_strict_gemma4b_evaluation.json:h2l" \
    "H2L: L1 derived + Typhoon 8B=output/runs/fix_derived_typhoon8b_evaluation.json:h2l" \
    "H2L: L1 derived + Gemma 4B=output/runs/fix_derived_gemma4b_evaluation.json:h2l"
```

ได้ `configuration_comparison.csv` + `.tex` (bold ค่าที่ดีที่สุดต่อ metric
โดย FP/FN ถือว่าน้อยกว่าดีกว่า)

> ต้องใส่ทั้ง **4 run ของ L2** ไม่ใช่แค่สาย strict เพราะข้อสรุปหลักของ §2
> ยืนอยู่บนการที่ผลซ้ำได้ทั้ง 2×2 (L1 strict/derived × Typhoon/Gemma)
> ถ้าใส่ไม่ครบ ตารางจะดูเหมือนผลของ configuration เดียว

> ท้ายตารางจะพิมพ์บรรทัด **L2 reliability** ให้เองถ้ามี run ใดที่ `l2_failures`
> หรือ `l2_degraded` ไม่เป็นศูนย์ — ใช้ตรวจว่ามี run ไหน fail-open ไปโดยไม่รู้ตัว

> คอลัมน์เวลาเป็น **median** สำหรับ arm ที่ใช้ L2 ไม่ใช่ mean เพราะ latency
> มี tail ที่มาจากสภาพเครื่อง ไม่ใช่จากระบบที่วัด — รันหนึ่งมี 8 จาก 101 เคส
> ที่ใช้ 182–288 วินาที ขณะที่อีก 93 เคสเฉลี่ย 24.9 ค่า mean ของรันนั้นคือ
> 42.88 ซึ่งชวนให้อ่านว่าเป็นผลของขนาดโมเดล (ดู §8.7) ส่วน arm L1 ใช้ mean
> ได้ตามปกติเพราะไม่มีการเรียกผ่านเครือข่าย

### 5.2 ตาราง ablation และ significance

```bash
python3 -m h2l.tables \
    --ablation "L1 strict + Typhoon 8B=output/runs/fix_strict_typhoon8b_evaluation.json" \
    --ablation "L1 strict + Gemma 4B=output/runs/fix_strict_gemma4b_evaluation.json" \
    --ablation "L1 derived + Typhoon 8B=output/runs/fix_derived_typhoon8b_evaluation.json" \
    --ablation "L1 derived + Gemma 4B=output/runs/fix_derived_gemma4b_evaluation.json" \
    --significance "L1 strict + Typhoon: + validation=output/runs/sig_fix_l1_vs_validation.json" \
    --significance "L1 strict + Typhoon: + full L2=output/runs/sig_fix_l1_vs_full_l2.json" \
    --significance "L1 strict + Gemma: + validation=output/runs/sig_fix_gemma_l1_vs_validation.json" \
    --significance "L1 strict + Gemma: + full L2=output/runs/sig_fix_gemma_l1_vs_full_l2.json" \
    --significance "L1 derived + Typhoon: + validation=output/runs/sig_fix_derived_l1_vs_validation.json" \
    --significance "L1 derived + Typhoon: + full L2=output/runs/sig_fix_derived_l1_vs_full_l2.json" \
    --significance "L1 derived + Gemma: + validation=output/runs/sig_fix_derived_gemma_l1_vs_validation.json" \
    --significance "L1 derived + Gemma: + full L2=output/runs/sig_fix_derived_gemma_l1_vs_full_l2.json" \
    --breakdown "strict+Typhoon 8B=output/runs/fix_strict_typhoon8b_evaluation.json" \
    --breakdown "strict+Gemma 4B=output/runs/fix_strict_gemma4b_evaluation.json" \
    --breakdown "derived+Typhoon 8B=output/runs/fix_derived_typhoon8b_evaluation.json" \
    --breakdown "derived+Gemma 4B=output/runs/fix_derived_gemma4b_evaluation.json"
```

ได้ `l2_ablation.tex` (4 run × 5 variant), `l2_significance.tex`
(8 การเปรียบเทียบ × 3 metric) และ `difficulty_breakdown.tex` (4 ระดับความยาก)

> **`--breakdown` สำคัญกว่าที่ดู** เป็นตารางเดียวที่เห็นว่าเคสกลุ่ม
> `implicit_reasoning` ได้ **0.0000 ทุก configuration** (§3.6) ตัวเลข micro-F1
> รวมกลบไว้เพราะเป็นแค่ 5 จาก 101 เคส — console output จะพิมพ์คำเตือนให้ด้วย
> ถ้าเจอกลุ่มที่เป็นศูนย์ทุกคอลัมน์ **ให้รันคำสั่งนี้ทุกครั้งที่เพิ่ม run ใหม่**

ข้อกำหนดที่ test บังคับไว้ (`tests/test_paper_tables.py`)

- ตาราง significance รายงาน **Δ + 95% CI + p ที่ปรับแล้ว** เสมอ ไม่รายงาน p เดี่ยว
  เพราะ "ไม่ต่างกัน" กับ "ตัวอย่างน้อยเกินกว่าจะบอกได้" ให้ค่า p เหมือนกัน
  มีแต่ CI ที่แยกสองกรณีนี้ออก
- ใช้เฉพาะ `paired_bootstrap` ไม่ผสม Wilcoxon เข้ามา เพราะคนละสเกล
- ทำเครื่องหมายนัยสำคัญด้วยสัญลักษณ์ **ไม่ bold ค่า p** เพื่อไม่ให้ p ที่เล็ก
  แต่ไม่ผ่าน family-wise correction ถูกอ่านว่าเป็นผลบวก
- แถว baseline ของ ablation แสดง `---` ไม่ใช่ `+0.0000` เพราะ Δ เทียบกับตัวเอง
  ไม่ใช่ค่าที่วัดได้
- ตาราง breakdown เรียงแถวตาม **ระดับความยาก** ไม่ใช่ตามตัวอักษร (จุดสำคัญคือ
  การลดลงตามลำดับ ซึ่ง "complex" เรียงก่อน "simple" ถ้าเรียงตามตัวอักษร)
- คอลัมน์ L1 ในตาราง breakdown เก็บครั้งเดียว ไม่ซ้ำต่อ run เพราะ L1 ไม่เรียก LLM
- กลุ่มที่เป็น **ศูนย์ทุกคอลัมน์** ต้องถูก bold — ช่องว่างเชิงความสามารถ
  อ่านไม่เหมือนคะแนนต่ำ
- ชื่อกลุ่มต้อง escape underscore (`implicit_reasoning`) ไม่อย่างนั้น LaTeX
  compile ไม่ผ่าน — มี test คุมข้อนี้เฉพาะ

### 5.3 เปรียบเทียบโมเดล L2

รันครบ 2×2 (L1 strict/derived × Typhoon 8B/Gemma 4B) — Gemma ต้องใช้ tag ที่
ประกาศ `num_ctx` แล้ว (ดู §1) รวมเวลาประมาณ 2 ชั่วโมงที่ `--workers 1`

```bash
for kw in strict exclusive; do
  for m in "scb10x/llama3.1-typhoon2-8b-instruct:latest" \
           "h2l/typhoon-gemma3-4b-ctx8k:latest"; do
    case "$m$kw" in
      *typhoon2-8b*strict)    out=fix_strict_typhoon8b ;;
      *ctx8k*strict)          out=fix_strict_gemma4b ;;
      *typhoon2-8b*exclusive) out=fix_derived_typhoon8b ;;
      *ctx8k*exclusive)       out=fix_derived_gemma4b ;;
    esac
    python3 -m h2l.run_detection --split test --workers 1 \
        --timeout 150 --max-retries 1 \
        --derived-keywords "$kw" --l2-implicit-mode discovery \
        --model "$m" --output "output/runs/${out}.jsonl"
    python3 -m h2l.evaluate "output/runs/${out}.jsonl" \
        --manifest "output/runs/${out}.manifest.json" \
        --output "output/runs/${out}_evaluation.json"
  done
done

# เทียบขนาดโมเดล — ต้องทำแยกต่อ L1 arm ไม่ใช่รวมกัน
python3 -m h2l.significance \
    --baseline "H2L Typhoon 8B=output/runs/fix_strict_typhoon8b.jsonl:h2l" \
    --treatment "H2L Gemma 4B=output/runs/fix_strict_gemma4b.jsonl:h2l" \
    --output output/runs/sig_fix_typhoon_vs_gemma.json

python3 -m h2l.significance \
    --baseline "H2L derived + Typhoon 8B=output/runs/fix_derived_typhoon8b.jsonl:h2l" \
    --treatment "H2L derived + Gemma 4B=output/runs/fix_derived_gemma4b.jsonl:h2l" \
    --output output/runs/sig_fix_derived_typhoon_vs_gemma.json
```

> **เทียบขนาดโมเดลต้องแยกต่อ L1 arm** ผลบน strict กับ derived ให้ Δ F1
> **คนละทิศ** (−0.021 เทียบ +0.002) ทั้งคู่ไม่มีนัยสำคัญ ถ้ารายงานแค่ arm เดียว
> จะดูเหมือนมีทิศทางชัดเจนกว่าความจริง

> **ก่อนเทียบสอง run** ตรวจ `detector_sha256` ใน manifest ให้ตรงกัน ถ้าไม่ตรง
> ยังเทียบได้เมื่อพิสูจน์ได้สองข้อ: (1) เส้นทางโค้ดที่ต่างกัน**ไม่เคยรันจริง**
> (นับ event ในล็อก) และ (2) arm ที่ไม่เกี่ยวข้อง เช่น L1 ให้ผล**ตรงกันทุกเคส**
> ตรวจแล้วทั้งสองข้อสำหรับทุกคู่ที่รายงานในรอบนี้ — คู่ derived ต่าง sha กัน
> (`ee878edb` เทียบ `c1faedd7`) แต่ต่างเฉพาะ comment ยืนยันด้วย AST digest

### 5.4 🔬 run เชิงวินิจฉัย: สลับลำดับ allowlist

ใช้ตอบคำถามว่า L2 เลือก implicit code **จากเนื้อหาเคส หรือจากตำแหน่งในรายการ**
(§3.7) โดยคง "ชุดรหัส" ที่ L2 เห็นไว้เหมือนเดิมทุกตัว เปลี่ยนแค่ลำดับ

```bash
L2_ALLOWLIST_SHUFFLE_SEED=20260829 python3 -u -m h2l.run_detection \
    --output output/runs/shuffle_strict_gemma4b.jsonl \
    --model h2l/typhoon-gemma3-4b-ctx8k:latest \
    --workers 1 --timeout 150 --max-retries 1 \
    --derived-keywords strict --l2-implicit-mode discovery --split test

python3 -m h2l.evaluate output/runs/shuffle_strict_gemma4b.jsonl \
    --manifest output/runs/shuffle_strict_gemma4b.manifest.json \
    --output output/runs/shuffle_strict_gemma4b_evaluation.json
```

**ตัวเลขที่ต้องดูคือ Jaccard ของชุดรหัส ไม่ใช่ F1**

```bash
python3 - <<'PY'
import json
def sets(f):
    return {r['case_id']: {str(p['code']) for p in (r.get('h2l_problems') or [])
            if str(p.get('detection_level','')).startswith('L2')}
            for r in map(json.loads, (l for l in open(f) if l.strip()))}
a=sets('output/runs/fix_strict_gemma4b.jsonl')          # ลำดับเดิม
b=sets('output/runs/shuffle_strict_gemma4b.jsonl')      # สลับลำดับ
both=[k for k in a if k in b]
inter=sum(len(a[k]&b[k]) for k in both); union=sum(len(a[k]|b[k]) for k in both)
print(f"Jaccard={inter/union:.3f}  reproduced={inter}/{sum(len(a[k]) for k in both)}")
PY
```

ผลที่วัดได้: **Jaccard 0.015 — เลือกซ้ำเพียง 2 จาก 78** คือ 97.4% เปลี่ยนไป
เมื่อสลับแค่ลำดับ (ดู §3.7 ใน `RESULTS.md`)

> **run นี้เป็นการวินิจฉัย ไม่ใช่ configuration ที่เสนอ** metric ของมันเทียบกับ
> ตาราง §1 ไม่ได้ ตรวจได้สองทาง: รันจะพิมพ์คำเตือนตอนเริ่ม และ manifest มี
> `l2_allowlist_shuffle_seed` ที่ไม่เป็น `null`

> **ห้ามเปิด seed นี้ในรันที่จะรายงานผล** ลำดับ round-robin เดิมให้ implicit
> precision ดีกว่าสุ่ม ~7 เท่า (0.114 เทียบ 0.017) การสลับลำดับจึงทำให้ผลแย่ลง
> โดยไม่ได้ให้ข้อมูลใหม่นอกจากการทดลองนี้

### 5.5 🔬 run เชิงวินิจฉัย: เปลี่ยนถ้อยคำ directive ข้อ 4

ใช้ตอบคำถามว่าการที่ L2 **ไม่ปฏิเสธ candidate เลย** (§3.2: `L1-L2Disagreed`
= 0–3 ตัวต่อ run) มาจาก prompt หรือจากขีดความสามารถของโมเดล

```bash
L2_VALIDATION_DIRECTIVE=balanced python3 -u -m h2l.run_detection \
    --output output/runs/balanced_strict_gemma4b.jsonl \
    --model h2l/typhoon-gemma3-4b-ctx8k:latest \
    --workers 1 --timeout 150 --max-retries 1 \
    --derived-keywords strict --l2-implicit-mode discovery --split test

python3 -m h2l.evaluate output/runs/balanced_strict_gemma4b.jsonl \
    --manifest output/runs/balanced_strict_gemma4b.manifest.json \
    --output output/runs/balanced_strict_gemma4b_evaluation.json
```

**ตัวเลขที่ต้องดูคือจำนวน `L1-L2Disagreed` ไม่ใช่ F1**

```bash
python3 - <<'PY'
import json, collections
for f in ('fix_strict_gemma4b', 'balanced_strict_gemma4b'):
    lv = collections.Counter()
    for r in map(json.loads, (l for l in open(f'output/runs/{f}.jsonl') if l.strip())):
        for p in r.get('h2l_problems') or []:
            lv[p.get('detection_level')] += 1
    print(f"{f:26s} L1-L2Disagreed={lv.get('L1-L2Disagreed', 0):3d} "
          f"L1-Validated={lv.get('L1-Validated', 0):3d}")
PY
```

ผลที่วัดได้: **0 ทั้งสองรัน** — เปลี่ยน prompt แล้วโมเดลยังไม่ปฏิเสธ (§3.8)
สมมติฐานว่า prompt เป็นสาเหตุจึง **ตกไป**

> **ก่อนเชื่อผลลบ ต้องยืนยันว่า treatment ถึงโมเดลจริง** ตรวจสามอย่าง:
> ความยาว prompt (2,140 → 2,231), `l2_validation_directive` ใน manifest
> เป็น `balanced`, และรันพิมพ์คำเตือนตอนเริ่ม ถ้าขาดข้อใดข้อหนึ่ง ผลลบนั้น
> อาจหมายถึง "ไม่ได้เปลี่ยนอะไรเลย" ไม่ใช่ "เปลี่ยนแล้วไม่มีผล"

```bash
# ตรวจว่า prompt เปลี่ยนจริงก่อนรันยาว
L2_VALIDATION_DIRECTIVE=balanced python3 -c "
import sys; sys.path.insert(0, '.')
from h2l.config import get_config
from h2l.detector import L2SemanticDetector as L
o = L.__new__(L); o.config = get_config()
p = o.SYSTEM_PROMPT
print(f'len={len(p)} balanced={\"ตัดสินตามหลักฐานในเคส\" in p} permissive={\"Be Permissive\" in p}')"
```

---

## 6. การตรวจสอบโดยผู้เชี่ยวชาญ (ต้องใช้คนจริง)

```bash
python3 -m expert_review.build_packet output/runs/test_typhoon8b.jsonl \
    --sample-size 30 --annotators A B
```

จากนั้น **ส่งโฟลเดอร์ `expert_review/packet/annotator_*` ให้นักสังคมสงเคราะห์
คนละคน** ห้ามส่ง `_provenance_key.json` เมื่อได้ไฟล์กลับครบ

```bash
python3 -m expert_review.score_agreement expert_review/packet \
    output/runs/test_typhoon8b.jsonl
```

รายละเอียดเกณฑ์และขั้นตอนอยู่ใน [`expert_review/PROTOCOL.md`](expert_review/PROTOCOL.md)

`score_agreement.py` จะ **ปฏิเสธการทำงาน** ถ้าช่อง judgement ยังว่าง หรือมี
ผู้ตรวจน้อยกว่า 2 คน โดยเจตนา — การเติม label ด้วย LLM จะทำให้การตรวจสอบ
วนกลับมาวัดตัวเองและใช้อ้างอิงไม่ได้

---

## 7. การทดสอบ

```bash
python3 -m pytest tests/test_metrics.py tests/test_l2_ablation.py \
    tests/test_significance.py tests/test_expert_review.py -q
python3 -m ruff check h2l/ expert_review/
```

`tests/test_metrics.py` มี regression test ที่ยืนยันว่า `h2l/metrics.py`
ให้ผลตรงกับ `scripts/compare_l2_models._set_metrics` ซึ่งเป็นตัวที่ผลิต
baseline เดิม จึงมั่นใจได้ว่าตัวเลขไม่เคลื่อนเงียบ ๆ

test ที่คุมปัญหาใน §8 ไม่ให้กลับมา

| ไฟล์ | คุมอะไร | จำนวน |
|---|---|---|
| `tests/test_l2_unadjudicated.py` | §8.1 + §8.3 — "L2 เงียบ" ต้องไม่เท่ากับ "L2 รับรอง" และทั้งสองประตูต้องให้ผลเท่ากัน | 16 |
| `tests/test_l2_ablation.py` | §8.2 — ทุกค่าใน `IMPLICIT_LEVELS` ต้องถูกตัดออกจาก arm validation | +8 |
| `tests/test_l2_degradation_accounting.py` | §8.5 — fail-open ต้องถูกนับ และต้องแยกจาก `l2_error` | 14 |
| `tests/test_context_window_preflight.py` | §8.7 — ต้องปฏิเสธรันที่ context window ไม่พอ | 13 |

> `ruff check h2l/ expert_review/` มี error ค้างอยู่ 123 รายการก่อนหน้านี้แล้ว
> (ส่วนใหญ่เป็น f-string ที่ไม่มี placeholder และ bare `except`) ให้ดูว่า
> **จำนวนไม่เพิ่ม** ไม่ใช่ว่าต้องเป็นศูนย์

---

## 8. ปัญหาที่แก้แล้ว (2026-08-29)

แยกเป็นสองกลุ่ม เพราะต้องตรวจต่างวิธีกัน

| กลุ่ม | หัวข้อ | อาการ |
|---|---|---|
| **ตัวเลขผิด** | §8.1, §8.2, §8.3 | metric ที่รายงานไม่ตรงกับความจริง |
| **ตัวเลขตรวจสอบไม่ได้** | §8.5, §8.6 | metric ถูก แต่คำกล่าวเรื่องความน่าเชื่อถือ/provenance ไม่จริง |
| **เวลาผิด** | §8.7 | metric ถูก แต่ตัวเลข s/เคส เป็นของสภาพเครื่อง ไม่ใช่ของโมเดล |

§8.1 กับ §8.3 เป็นบั๊กเดียวกันที่เข้าทางประตูต่างกัน ทุกตัวอยู่ในเส้นทางที่
ไม่มี test คุมมาก่อน

### 8.1 "L2 เงียบ" ถูกนับเป็น "L2 รับรอง" (precision leak)

`_process_validation` ต้องแยกสามสถานะของ candidate: ไม่ได้ส่งตรวจ / ส่งแล้ว
ตอบ / ส่งแล้ว**ไม่ตอบ** สถานะที่สามเคยตกลง branch เดียวกับสถานะแรก จึงถูกส่ง
ออกด้วย confidence เต็มและติดป้าย `L1-NeedsValidation` ซึ่งหมายถึง "ยังไม่ได้
เรียก L2" — อ่านไม่ออกว่าต่างกัน

ผลรวมจาก 4 L2 run บน test split: candidate 81 ตัวเดินเส้นทางนี้ ถูกจริง 6 ตัว
= **precision 0.074** เทียบกับ 0.457 ของ L1 baseline

> **แก้ไข 2026-08-29:** เดิมรายงาน 4 ตัว / 0.049 ซึ่งนับด้วยการเทียบรหัสแบบ
> **สตริงตรงตัว** ไม่ใช่ notation-aware ตามที่โปรเจกต์ใช้ให้คะแนน จึงนับ
> `T74` (gold `T74.1`) กับ `L89` (gold `L89.3`) เป็นผิด ข้อสรุปไม่เปลี่ยน
> — ยังต่ำกว่า baseline ~6 เท่า **บทเรียน: ตัวเลขที่ยกมาสนับสนุนข้อสรุป
> ต้องนับด้วยตัวจับคู่เดียวกับที่ใช้ให้คะแนนจริง**

แก้โดยเพิ่มระดับ `L1-L2Unadjudicated` และคูณ confidence ด้วย
`UNADJUDICATED_CONFIDENCE_FACTOR = 0.5` แล้วปล่อยให้ final confidence filter
(0.25) ตัดสิน — ไม่ได้ตัดทิ้งทั้งหมด candidate ที่หลักฐานแน่นพอยังผ่านได้

### 8.2 `validation_only` ปล่อย implicit problem รอด (ตัวเลข ablation ผิด)

L2 ติดป้าย implicit proposal ได้ 2 ค่า คือ `L2` และ `L2-NeedsReview` แต่
`L2_ABLATION_VARIANTS` ระบุไว้แค่ `L2` ตัว arm ที่ควรแยก "validation ล้วน"
จึงยังมี implicit ปนอยู่

บน discovery run รายงาน Δ ของ validation เป็น **−0.0226** ทั้งที่ค่าจริงคือ
**+0.0027** ตอนนี้รวมทั้งสองค่าไว้ใน `IMPLICIT_LEVELS` ที่เดียว และ
parametrize test ครอบทุกค่าในนั้น

### 8.3 fail-open ปล่อย candidate ผ่านเต็มความเชื่อมั่น

บั๊กเดียวกับ §8.1 แต่การแก้ใน `_process_validation` ไม่ครอบ **2 เส้นทางที่
return ก่อนไปถึงมัน**

1. L2 ตอบ JSON ผิด schema แม้หลัง retry
2. L2 โยน exception เช่น **timeout**

ทั้งสองเคย `return l1_candidates, [], {}` คือคืน candidate ทั้งหมดโดยไม่แตะอะไร
การที่ L2 **ไม่ตอบอะไรเลย** ให้ข้อมูลน้อยกว่าการที่ L2 ตอบแต่ข้ามรหัสหนึ่งไป
จึงไม่ควรมีค่ามากกว่ากัน

หลักฐาน: run `L1 derived + L2` ที่ล้มเลิก L2 timeout ทั้ง 2 เคส candidate
**6 ตัว** ผ่านด้วย confidence เต็ม และเป็น false positive **ทั้ง 6 ตัว**

แก้ด้วย `_unadjudicated_fallback` ที่เรียก `_process_validation` ด้วย verdict
list ว่าง กฎการลด confidence จึงอยู่ที่เดียว มี test บังคับว่าทั้งสองประตู
ต้องให้ผลเท่ากันพอดี

> ยังคงเดิมโดยเจตนา: `is_ready = False` (ไม่ได้ตั้ง L2 เลย) candidate ยังผ่าน
> แบบเดิม เพราะเป็นสถานะ "ระบบทำงานโหมด L1" ไม่ใช่ "ถามแล้วไม่ได้คำตอบ"

### 8.5 fail-open ไม่ถูกนับเป็น failure

เส้นทาง fail-open ใน §8.3 **กู้คืนโดยไม่ raise** ซึ่งถูกต้องสำหรับผู้เรียก
แต่ทำให้ทุกตัวนับรายงานว่าสำเร็จ manifest บันทึก `cases_failed: 0` ในรันที่
log มี malformed schema 1 ครั้งและ timeout 2 ครั้ง

metric ไม่ผิด แต่ "0 failures จาก 101 การเรียก" เป็น**คำกล่าวเรื่องความน่าเชื่อถือ**
และคำกล่าวนั้นไม่จริง

แก้โดยแยก `l2_error` (call ระเบิด) ออกจาก `l2_degraded` (call ตอบแต่ไม่มีคำตัดสิน)
ให้เห็นทุกชั้น: per-case ใน `.jsonl`, `cases_l2_degraded` ใน manifest,
`l2_degraded` + `l2_degraded_rate` ใน evaluate

> ที่เก็บสถานะต้องเป็น `threading.local()` **ต่อ instance** ไม่ใช่ต่อ class:
> thread-local เพราะ detector ถูกแชร์ข้าม worker แต่ถ้าเป็น class-level
> ทุก instance จะเห็นสถานะของกันและกัน

### 8.6 sha ใน manifest คำนวณตอนจบรัน

`run()` เรียก `_sha256(detector.py)` ตอนประกอบ manifest ซึ่งเกิดหลังรันจบ
การแก้ `detector.py` กลางรันจึงถูกบันทึกเป็น sha ของรันนั้น ทั้งที่ Python
คอมไพล์โมดูลตอน import — โค้ดที่บันทึกไว้ **ไม่ได้รัน**

เกิดขึ้นจริง: รัน 24 นาที ถูกประทับ sha ของโค้ดที่เขียนก่อนรันจบ 9 นาที
metric ไม่ผิด แต่ป้าย provenance ผิด และตรวจย้อนจาก artefact เพียงอย่างเดียวไม่ได้

แก้โดยย้ายการคำนวณไปต้น `run()`

### 8.7 ตัวเลขเวลาเป็นของสภาพเครื่อง ไม่ใช่ของโมเดล

รัน Gemma 4B ครั้งแรกได้ **231 วินาที/เคส** คาดเวลารวม 6.5 ชั่วโมงจนต้องยกเลิก
ผมสรุปสาเหตุผิด **สองรอบ** ก่อนจะได้คำตอบ

| รอบ | ข้อสรุปที่เขียนลงเอกสาร | สิ่งที่หักล้าง |
|---|---|---|
| 1 | prompt โต 4,100–4,400 token บน `-c 8192 --context-shift` → "โมเดลเล็กไม่ได้เร็วกว่าเสมอเมื่อ prompt ใหญ่" | ล็อกระบุ `-c 4096` และ prompt วัดได้ 3,642 token |
| 2 | context window 4096 เป็นสาเหตุ ทำให้ช้า **14 เท่า** | ทดลองแยกตัวแปร: `num_ctx` ให้ผลจริง **1.15 เท่า** |
| 3 (ถูก) | **memory pressure** — free RAM 2.1 GiB, `system_limited=true`, generation ตกจาก ~40 เหลือ 4.75 tok/s | ตรงกับ 231 → 20.4 วินาที บน tag เดิมเครื่องว่าง |

การทดลองที่ตัดสินได้คือรัน 5 เคสเดียวกันสามเงื่อนไข: tag เดิม/เครื่องว่าง
(20.4 s), tag ใหม่/เครื่องว่าง (17.7 s), tag เดิม/ขาดหน่วยความจำ (231 s)

แก้สี่ชั้น

1. `check_context_window()` — **ปฏิเสธ**รันถ้า tag ประกาศ `num_ctx` ต่ำเกิน
2. `check_memory_headroom()` — **เตือน** เมื่อ RAM ว่างน้อยกว่า 1.3 เท่าของขนาดโมเดล
3. `memory_available_bytes` ใน manifest — RAM ว่างตอนเริ่มรัน
4. `memory_floor_bytes` ใน manifest — ค่าต่ำสุดระหว่างรัน สุ่มทุกเคสที่จบ

ข้อ 4 เพิ่มเข้ามาเพราะข้อ 2 กับ 3 เป็น snapshot เดียวตอนเริ่ม ซึ่งรันยาวอยู่ได้
นานกว่าเงื่อนไขนั้น พบจริงระหว่างเฝ้ารัน 101 เคส: ผ่าน preflight ที่ 6.7 GiB
แล้วตกเหลือ 1.8 GiB กลางทาง latency ขยับ ~26 → ~68 → ~25 วินาที ถ้าบันทึกแต่
ค่าเริ่มต้นก็เท่ากับรับประกันสภาพที่เลิกเป็นจริงแล้ว — เป็นความผิดพลาดชนิด
เดียวกับ §8.6 (เก็บค่าที่บรรยายรันตอนจบ ไม่ใช่ตอนที่มันเป็นจริง)

> ตั้งค่า context window เป็นราย request ไม่ได้: `/v1/chat/completions` ของ
> Ollama **ทิ้ง `options.num_ctx` เงียบ ๆ** (ยิง `/api/chat` ด้วย body เดียวกัน
> ได้ runner ctx 8192 ยิง `/v1` ได้ 4096) ต้องใส่ `PARAMETER num_ctx` ใน Modelfile

### 8.8 บทเรียนที่ใช้ซ้ำได้

**เรื่องตรรกะของ detector**

- `removals = 0` ของชั้นที่มีหน้าที่กรอง = สัญญาณว่าไม่มีใครเดินเส้นทางนั้น
  ไม่ใช่โมเดลใจดี
- สถานะ "ไม่มีคำตอบ" ต้องมีป้ายของตัวเอง ห้ามใช้ป้ายเดียวกับ "ยังไม่ได้ถาม"
- กฎหนึ่งข้อควรอยู่ที่เดียว ถ้ามีหลายเส้นทาง return ให้ทุกเส้นทางเรียกฟังก์ชัน
  เดียวกัน แล้วเขียน test บังคับว่าผลต้องตรงกัน

**เรื่อง provenance**

- ก่อนเทียบสอง run ตรวจ `detector_sha256` และ config ใน manifest ให้ตรงกันก่อน
  ไม่อย่างนั้นจะเอา config diff ไปตีความเป็นผลของโค้ด (เกือบพลาดตรงนี้)
- ถ้า sha ไม่ตรงกัน อย่าหยุดที่ "เทียบไม่ได้" — ตรวจว่าเส้นทางที่ต่างกัน
  **เคยรันจริงไหม** (นับ event ในล็อก) และ arm ที่ไม่เกี่ยว (เช่น L1) ให้ผล
  ตรงกันทุกเคสหรือไม่ ถ้าใช่ทั้งสองข้อ ยังเทียบได้ วิธีตรวจว่า sha ต่างกัน
  เพราะ comment เท่านั้น: เทียบ `ast.dump(ast.parse(src))` ของสองเวอร์ชัน
- ค่าอะไรที่บรรยาย "รันนี้รันด้วยอะไร" ต้องเก็บ **ตอนเริ่ม** ไม่ใช่ตอนจบ

**เรื่องการอ้างตัวเลข (สองข้อนี้ทำผิดมาแล้วทั้งคู่)**

- **นับด้วยตัวจับคู่เดียวกับที่ใช้ให้คะแนน** ตัวเลข precision ของ leak ใน §8.1
  เคยรายงาน 0.049 เพราะนับด้วยสตริงตรงตัว ขณะที่ทั้งงานให้คะแนนแบบ
  notation-aware ค่าที่ถูกคือ 0.074 (`T74` กับ gold `T74.1` ต้องนับว่าตรงกัน)
- **ระบุจำนวน run ที่รองรับข้อสรุปไว้ในข้อสรุปเอง** ผมเขียนว่า "ทั้งสองโมเดล
  ปฏิเสธตรง ๆ 0 ตัว" จาก 2 run แล้วสรุปต่อเป็นข้อทั่วไป run ที่สามมี 3 ตัว
  หักล้างทันที ถ้าเขียนว่า "จาก 2 run ที่วัด" ตั้งแต่แรก ข้อความจะยังถูกอยู่

**เรื่องการวินิจฉัยความช้า**

- อาการ "โมเดลนี้ช้า" มีสาเหตุได้หลายอย่างที่แยกกันโดยสิ้นเชิง และ **ไม่มี
  metric ใดใน output ที่บอกว่าอยู่ในสภาพไหน** ต้องดูล็อกของ inference server
- เห็นค่าที่น่าสงสัยในล็อก (`-c 4096`) แล้วอย่าหยุดหา — ต้องทดลองแยกตัวแปร
  จริงก่อนสรุป ผมข้ามขั้นนี้ไปสองรอบ
- นับ event ในล็อกต้อง**จำกัดช่วงบรรทัดให้ตรงกับหน้าต่างเวลา**ก่อนเสมอ ผมนับ
  `forcing full prompt re-processing` ได้ 995 ครั้งแล้วอ้างว่าเป็นของรันเดียว
  ความจริง 993 ครั้งมาจากรันก่อน ๆ ในหน้าต่างจริงมีแค่ 2
- รายงาน **median** เมื่อ latency มี outlier และบอกจำนวน outlier ไว้ด้วย
  ค่า mean 42.88 s/เคส ของรัน Typhoon มาจาก 8 เคสที่ใช้ 182–288 วินาที ขณะที่
  อีก 93 เคสเฉลี่ย 24.9

### 8.8 การตัดทอน response ของ L2 ถูกวินิจฉัยผิดเป็น schema error

**อาการ**: L1-derived run มี fail-open 2 เคส (`FAMILY_001`, `NEG_ML_NEG_V2`) 
บันทึกเป็น "malformed schema: root=NoneType" แต่ตรวจสอบแล้วพบว่า JSON 
ไม่ผิดรูปแบบ — มันถูกตัดทอนตรงกลาง เพราะ generation ชน token limit

**สาเหตุ**: สามจุดพร้อมกัน

1. **Retry ไม่ได้เพิ่มงบประมาณ** — response ที่ตัดทอนที่ 2048 tokens 
   ถูก retry ที่ 2048 tokens เดิม ซึ่งไม่มีทางสำเร็จ
2. **Corrective instruction ผิด** — บอก model ว่า schema ผิด ทั้งที่ควรบอกว่า
   "คำตอบถูกตัดทอน กรุณาตอบสั้นลง"
3. **Degradation reason บันทึกผิด** — บันทึกว่า "malformed schema" ซึ่งส่ง
   การสืบสวนไปหา prompt ทั้งที่ปัญหาอยู่ที่ token budget

#### กรณีศึกษา: FAMILY_001

เคสนี้มีบริบทซับซ้อน (ครอบครัวที่มีปัญหาหลายมิติ: ความรุนแรง, สารเสพติด, 
การเงิน, การศึกษา) L2 พยายามตอบครบทุกปัญหา:

```
Call 1: max_tokens=2048, finish_reason='length', generated=2048
  → JSON ตัดทอนตรงกลาง ระบบเรียก retry
Call 2: max_tokens=2048, finish_reason='length', generated=2048  (ก่อนแก้)
  → ยังตัดทอน ระบบบันทึก "malformed schema" และ fail open
```

**หลังแก้**:

```
Call 1: max_tokens=2048, finish_reason='length', generated=2048
  → ตรวจจับการตัดทอน retry ที่ 4096
Call 2: max_tokens=4096, finish_reason='stop', generated=2252
  → JSON สมบูรณ์ 9 problems จาก L2, รวม 17 problems ทั้งหมด
```

**ผลกระทบ**: ก่อนแก้ FAMILY_001 ได้แค่ 9 problems (L1 อย่างเดียว) หลังแก้ได้ 
17 problems พร้อม L2 verdicts ทั้งหมด และไม่นับเป็น degraded case

#### กรณีศึกษา: NEG_ML_NEG_V2

เคส negative (ไม่มีปัญหาจริง) แต่ model พยายามอธิบายว่าทำไมทุกรหัสใน 
allowlist ไม่ตรงกับบริบท จนเกิน 4096 tokens:

```
Call 1: max_tokens=2048, finish_reason='length', generated=2048
  → retry ที่ 4096
Call 2: max_tokens=4096, finish_reason='length', generated=4096
  → ยังตัดทอน แต่ตอนนี้รายงานสาเหตุถูกต้องว่า "response truncated at 4096 tokens"
```

เคสนี้ยังคง fail แต่เหตุผลชัดเจน (model ยาวเกินไป ไม่ใช่ prompt ผิด)

#### การแก้ไข

1. **เพิ่ม `_hit_token_limit(response)`** — อ่าน `finish_reason` แบบ defensive 
   (ป้องกัน AttributeError จากเปลี่ยนเป็น fail-open)
   
2. **Retry logic ใหม่**:
   ```python
   if truncated:
       max_tokens *= 2  # เพิ่มเป็น 2 เท่า
       corrective = "คำตอบก่อนหน้าถูกตัดทอน กรุณาตอบสั้นและกระชับ"
   else:
       # schema error — ใช้ budget เดิม
       corrective = "รูปแบบผิด กรุณาตอบตาม schema"
   ```

3. **ผ่อนปรน `context_analysis` validation** — ฟิลด์นี้ไม่มีโค้ดไหนอ่าน แต่ถูก
   ตั้งเป็น fatal error ทำให้ FAMILY_001 ที่ตอบครบถูกทิ้งเพียงเพราะ 
   `context_analysis: null`

#### ผลลัพธ์

| Metric | ก่อนแก้ | หลังแก้ | เปลี่ยนแปลง |
|--------|---------|---------|-------------|
| Precision | 0.302 | 0.294 | -0.008 |
| Recall | 0.479 | 0.479 | 0.000 |
| F1 | 0.370 | 0.364 | -0.006 |
| Degraded cases | 2/101 | 1/101 | -1 |

**หมายเหตุ**: Precision ลดเล็กน้อยเพราะ FAMILY_001 ได้ implicit problems 
เพิ่ม (8 รหัส) ที่บางรหัสไม่ตรงกับ gold standard แต่นี่คือพฤติกรรมที่ถูกต้อง
ของ L2 — ตัวเลขก่อนหน้านี้ต่ำเกินไปเพราะ fail-open ปิดกั้น L2 ไม่ให้ทำงาน

#### ทดสอบ

22 tests ใหม่ครอบคลุม:
- การ retry ที่ budget เพิ่มเป็น 2 เท่าเมื่อตัดทอน
- corrective instruction ที่ถูกต้องตามสาเหตุ
- การไม่นับ recovered retry เป็น degradation
- การอ่าน `finish_reason` แบบ defensive
- การผ่อนปรน `context_analysis` โดยไม่ผ่อนปรนฟิลด์ verdict

รันทดสอบ:
```bash
pytest tests/test_l2_truncation.py -v
# 22 passed
```

---

## 9. ผลชุดเดิมที่ใช้ไม่ได้

`h2l/optimized_pipeline.py` และเอกสารที่อนุมานจากมัน **ใช้อ้างอิงไม่ได้**
ดู [`output/INVALID_RESULTS_NOTICE.md`](output/INVALID_RESULTS_NOTICE.md)
