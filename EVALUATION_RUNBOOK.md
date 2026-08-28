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

สอง arm หลังคำนวณจาก `detection_level` ของแต่ละ problem ในไฟล์เดิม จึงทดสอบ
ablation variant ได้โดย**ไม่ต้องเรียก LLM ใหม่** และใช้นิยามชุดเดียวกับตาราง
ablation ใน `h2l.evaluate` (มี test บังคับไว้ว่าต้องตรงกัน)

> รายงาน `n_informative` ควบคู่กับ p-value เสมอ ค่า p ต่ำที่มาจากคู่ที่ต่างกัน
> เพียงไม่กี่คู่ เป็นข้ออ้างที่อ่อนกว่าที่ขนาดตัวอย่างบอก

---

## 5. ตารางเปรียบเทียบ configuration

configuration ที่ต้องมีในรายงาน — L1 strict ไม่ต้องใช้ LLM จึงรันเสร็จในไม่กี่วินาที

```bash
# baseline ที่ไม่ใช้ derived keyword และไม่ใช้ LLM เลย
python3 -m h2l.run_detection --split test --no-l2 --derived-keywords strict \
    --output output/runs/test_l1_strict.jsonl

python3 -m h2l.evaluate output/runs/test_l1_strict.jsonl
python3 -m h2l.evaluate output/runs/test_typhoon8b.jsonl

python3 -m h2l.report \
    "L1 strict (no derived)=output/runs/test_l1_strict_evaluation.json:l1" \
    "L1 + derived keywords=output/runs/test_typhoon8b_evaluation.json:l1" \
    "H2L = L1 + L2 (Typhoon 8B)=output/runs/test_typhoon8b_evaluation.json:h2l"
```

ได้ทั้งตารางบนหน้าจอ, `configuration_comparison.csv` และ
`configuration_comparison.tex` พร้อมวางลงต้นฉบับ

### เปรียบเทียบโมเดล L2

```bash
for m in "scb10x/llama3.1-typhoon2-8b-instruct:latest" \
         "h2l/typhoon-gemma3-4b-templatefix-v2:latest"; do
    tag=$(echo "$m" | tr '/:' '__')
    python3 -m h2l.run_detection --split test --workers 1 \
        --model "$m" --output "output/runs/test_${tag}.jsonl"
    python3 -m h2l.evaluate "output/runs/test_${tag}.jsonl"
done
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

---

## 8. ผลชุดเดิมที่ใช้ไม่ได้

`h2l/optimized_pipeline.py` และเอกสารที่อนุมานจากมัน **ใช้อ้างอิงไม่ได้**
ดู [`output/INVALID_RESULTS_NOTICE.md`](output/INVALID_RESULTS_NOTICE.md)
