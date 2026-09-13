# การทำซ้ำผลการวิจัย (Reproducing the Results)

เอกสารนี้ระบุคำสั่งที่ใช้สร้าง **ทุกตาราง** ในบทที่ 4 และตัวเลขทุกตัวในบทที่ 5
พร้อมระบุตารางที่ยัง **สร้างซ้ำไม่ได้** และเหตุผล

> เอกสารนี้เขียนขึ้นเมื่อ 9 กันยายน 2569 เพราะก่อนหน้านั้นคลังโค้ดไม่มีคำสั่งที่บอกวิธี
> สร้างตารางใดขึ้นใหม่เลย ซึ่งเป็นข้อบกพร่องด้านการทำซ้ำ (reproducibility) โดยตรง

---

## 0. การเตรียมสภาพแวดล้อม

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**ตัวแบบภาษาสำหรับชั้น L2** (จำเป็นสำหรับตารางที่ 4.2, 4.9, 4.10, 4.13 และคู่ HyDE ในตารางที่ 4.6–4.8):

```bash
ollama serve                 # ต้องรันค้างไว้ที่ http://localhost:11434
bash setup_h2l_models.sh     # ติดตั้ง h2l/typhoon2-8b-instruct และ h2l/typhoon2.1-gemma3-4b
```

**ตรวจสอบว่าข้อมูลตรงกับที่รายงาน** — ถ้า SHA-256 ไม่ตรง ตัวเลขที่ได้จะไม่ตรงกับในเล่ม:

```bash
shasum -a 256 data/expanded_ground_truth.json   # ต้องเริ่มด้วย 05d0937b2d90
shasum -a 256 data/problem_codes.json           # ต้องเริ่มด้วย 581ae6ec8c40
```

---

## 1. ตารางที่สร้างซ้ำได้

| ตาราง | เนื้อหา | คำสั่ง | Artifact ที่ได้ | เวลาโดยประมาณ |
|:---|:---|:---|:---|:---|
| 4.1, 4.3 | ลักษณะชุดข้อมูล / การแบ่ง polarity | `python scripts/ground_truth_audit.py` | `evaluation_results/ground_truth_audit.json` | < 1 นาที |
| 4.2, 4.2ข, 4.2ค | ผลการตรวจจับ L1 variants | `python evaluate_l1_variants.py` | `evaluation_results/l1_variants_evaluation.json` | ~2 นาที |
| **4.4** | Polarity gate เปิด/ปิด | `python eval/evaluate_sentence_polarity.py --gate-ablation` | `evaluation_results/polarity_gate_ablation_<วันที่>.json` | ~2 นาที |
| 4.5, 4.14 | รายละเอียด polarity รายเคส | `python eval/evaluate_sentence_polarity.py` | `evaluation_results/sentence_polarity_latest.json` | ~2 นาที |
| 4.6, 4.7, 4.8, 4.16 | Retrieval benchmark 8 กลยุทธ์ | `python eval/evaluate_h2l_proper.py --top-k 15 --problem-source detected` | `evaluation_results/proper_eval_latest_{summary,cases,raw}.json` | **~8 ชั่วโมง** |
| — | ตารางฉบับเครื่องอ่านได้ของ 4.6–4.8 | `python scripts/build_ch4_retrieval_tables.py` | `evaluation_results/ch4_retrieval_tables.json` | < 1 นาที |
| 4.9, 4.10 | เปรียบเทียบโมเดล L2 | `python scripts/compare_l2_models.py --repeats 1 --top-k 15` | `evaluation_results/model_comparison/l2_model_comparison_*.json` | ~2 ชั่วโมง |
| **4.12** | RQ6 Component Ablation | `python eval/ablation_study.py --rq 6 --split test --top-k 15` | `evaluation_results/rq6_scorefix_20260912_v3/rq6_results.csv`, `rq6_significance.csv`, `run_metadata.json` | ~40 นาที |
| **4.13, 4.13ก, 4.13ข** | RQ1 Detection Layer Contribution | `python eval/ablation_study.py --rq 1 --split test --top-k 15` | `ablation_results/rq1_results.csv` | ~3 ชั่วโมง |

> ⚠️ **RQ1 เปลี่ยนจาก 2 แขนเป็น 3 แขน (10 กันยายน 2569)** — ตารางที่ 4.13 ฉบับที่มีอยู่ (`rq1_results.csv` รัน 8 กันยายน) มีเพียง 2 แขนคือ `L1-only detection` และ `L1+L2 detection` จึงตอบได้แค่ *"L2 ช่วย L1 ไหม"* แต่ตอบไม่ได้ว่า *"การตรวจจับปัญหาช่วยการค้นคืนหรือไม่"* ซึ่งเป็นคำถามที่วิทยานิพนธ์ตั้งไว้
>
> ได้เพิ่มแขน **`No detection`** ที่ไม่ส่งรหัสปัญหาให้ retriever เลย ทำให้ H2L scoring ไม่ทำงาน เป็นเส้นฐานของการค้นคืนล้วน ๆ โดย**คงค่า backbone, คำค้น และ config ของการให้คะแนนไว้เหมือนกันทั้งสามแขน** ต่างกันเฉพาะสิ่งที่ detector ส่งให้
>
> เหตุที่ต้องมีแขนนี้: การเทียบ baseline กับ H2L ในตารางที่ 4.6–4.8 **แยกผลของชั้นตรวจจับออกมาไม่ได้** เพราะการเทียบนั้นเปลี่ยนคำค้นไปด้วย (H2L ขยายคำค้น) แขนนี้จึงเป็นการวัดชั้นตรวจจับที่ควบคุมตัวแปรอื่นได้จริง
>
> **ต้องรัน RQ1 ใหม่** เพื่อให้ได้ผลทั้งสามแขน (ไฟล์ปัจจุบันมีแค่ 2 แขน) ห้ามใส่ `--detected-problems-cache` เพราะ cache เก็บรายการที่ผ่าน L2 มาแล้ว จะทำให้ทั้งสองแขนตรวจจับเหมือนกัน — สคริปต์จะ raise error ถ้าใส่
>
> ผลจากการทดสอบ 3 เคสยืนยันว่ากลไกทำงาน: แขน floor ได้รับ 0 รหัสทุกเคส และให้ผลต่างจาก L1-only จริง (`ELDER_002` floor nDCG@5 = 0.2617 → L1-only = 0.7920 คือดีขึ้นมาก แต่ `CHILD_004` floor 0.0619 → L1-only 0.0537 คือ **แย่ลง**) ซึ่งเป็นข้อมูลที่ RQ1 แบบ 2 แขนมองไม่เห็นเลย

### ค่า p ในตารางที่ 4.10, 4.13ก และ 4.13ข

ค่านัยสำคัญไม่ได้ถูกเขียนลง artifact โดยสคริปต์ ต้องคำนวณจาก artifact ดังนี้:

```bash
# ตารางที่ 4.13ก และ 4.13ข — RQ1 (คำนวณจาก rq1_results.csv)
python3 - <<'PY'
import pandas as pd
from scipy.stats import wilcoxon
d = pd.read_csv('ablation_results/rq1_results.csv')
a = d[d.variant == 'L1+L2 detection'].set_index('case_id').sort_index()
b = d[d.variant == 'L1-only detection'].set_index('case_id').sort_index()
for m in ['P@5','R@5','F1@5','nDCG@5','nDCG@10','P@10','R@10','F1@10','MAP','MRR']:
    nz = int(((a[m].values - b[m].values) != 0).sum())
    p = wilcoxon(a[m].values, b[m].values, zero_method='wilcox').pvalue if nz else 1.0
    print(f'{m:9s} {a[m].mean():.4f} {b[m].mean():.4f} n_nonzero={nz:3d} p={p:.4f}')
PY

# ตารางที่ 4.10 — เปรียบเทียบโมเดล L2 (คำนวณจาก per_case[].detector_metrics)
python3 - <<'PY'
import json
from scipy.stats import wilcoxon
d = json.load(open('evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json'))
A, B = 'h2l/typhoon2-8b-instruct:latest', 'h2l/typhoon2.1-gemma3-4b:latest'
ra = {r['case_id']: r['detector_metrics'] for r in d['per_case'][A] if int(r.get('repeat',1)) == 1}
rb = {r['case_id']: r['detector_metrics'] for r in d['per_case'][B] if int(r.get('repeat',1)) == 1}
ids = sorted(set(ra) & set(rb))
for m in ['precision','recall','f1','exact_match','jaccard']:
    x = [ra[i][m] for i in ids]; y = [rb[i][m] for i in ids]
    nz = sum(1 for u, v in zip(x, y) if u != v)
    p = wilcoxon(x, y, zero_method='wilcox').pvalue if nz else 1.0
    print(f'{m:12s} {sum(x)/len(x):.4f} {sum(y)/len(y):.4f} n_nonzero={nz:3d} p={p:.4f}')
PY
```

### เวลาประมวลผลใน 5.3 ข้อ 3

```bash
python3 -c "
import json
rows = json.load(open('evaluation_results/proper_eval_latest_cases.json'))['per_strategy']['h2l-hybrid']
t = [r['metrics']['retrieval_time'] for r in rows if r.get('metrics',{}).get('retrieval_time')]
print(f'mean={sum(t)/len(t):.1f}s  n={len(t)}')
"
```

---

## 2. ตารางที่ยังสร้างซ้ำไม่ได้

| ตาราง | สถานะ | เหตุผล |
|:---|:---|:---|
| 4.11 | ไม่มีในเอกสาร | ถูกลบออกโดยไม่ได้ระบุเหตุผล เลขตารางจึงข้ามจาก 4.10 ไป 4.12 |
| 4.14 (Feature Importance ฉบับเดิม) | **ถูกถอนออก** | ค่า nDCG@15 ที่รายงานไม่ปรากฏใน artifact ใด เครื่องมือที่ใช้ได้จริงคือ `eval/sensitivity_analysis.py` ซึ่งยังไม่ได้รัน |
| 4.15 | ยังไม่ได้รัน | ต้องใช้ `python eval/ablation_study.py --rq 3` |
| 4.17 | **ถูกถอนออก** | อ้างเคสที่ไม่มีอยู่ในชุดข้อมูล |
| Exact Match ในตารางที่ 4.2 แถว (1) และ (2) | **ค่าฮาร์ดโค้ด** | `summarize_thesis_master_results.py` ฝังค่า 0.099 / 0.228 ไว้ในโค้ด ไม่ได้อ่านจาก artifact — `evaluate_l1_variants.py` ยังไม่คำนวณ exact match ออกมา |
| Inter-annotator agreement | **ไม่มีข้อมูลจริง** | ไฟล์ใน `human_evaluation/analysis/` สร้างจาก `scripts/analyze_expert_agreement.py --dry-run` ซึ่งใช้ `make_mock_data()` (RNG seed 42) ไม่ใช่คำตัดสินผู้เชี่ยวชาญ วิทยานิพนธ์จึงไม่อ้างอิงค่าเหล่านี้ |
| กลยุทธ์ `h2l-full` (adaptive boundaries + multi-hop) | **ถูกลบออกจากระบบ** | ไม่เคยถูกประเมิน — ไม่ปรากฏใน `STRATEGY_CONFIGS`, ตาราง หรือ artifact ใดเลย รายละเอียดในหัวข้อ 2.1 |
| เคส `ADV_TEMPORAL_ACTOR_001` | **gold label มองไม่เห็นจากทุกสคริปต์ประเมินผล** | ใช้ field layout เก่า รายละเอียดในหัวข้อ 2.2 |
| ตารางที่ 4.6–4.8 แถว `h2l-bm25`, `h2l-naive_rag`, `h2l-hyde` | **คะแนน H2L ถูกคำนวณแต่ไม่ถูกใช้จัดอันดับ** | รายละเอียดในหัวข้อ 2.3 |

### 2.3 คะแนน H2L ไม่ถึงการจัดอันดับใน 3 จาก 4 แขน (พบ 10 กันยายน 2569)

**อาการ**: [`h2l/core.py`](../h2l/core.py) `_apply_h2l_scoring()` เขียนคะแนน H2L ลงฟิลด์
`rerank_score` แต่การจัดอันดับใช้ `final_score` ผลคือ:

| แขน | คลาสผลลัพธ์ | `final_score` เป็นอะไร | คะแนน H2L มีผลต่ออันดับ? |
|:---|:---|:---|:---|
| `h2l-bm25` | `Result` | attribute คงที่ | ❌ **ไม่มีผล** |
| `h2l-naive_rag` | `Result` | attribute คงที่ | ❌ **ไม่มีผล** |
| `h2l-hyde` | `Result` | attribute คงที่ | ❌ **ไม่มีผล** |
| `h2l-hybrid` | `RetrievalResult` | **property** ที่อ่าน `rerank_score` | ✅ มีผล |

**กลไก**: [`h2l/retriever.py`](../h2l/retriever.py) กำหนด `RetrievalResult.final_score` เป็น property
ที่คืนค่า `rerank_score` จึงเปลี่ยนตามเมื่อ H2L เขียนทับ แต่ [`eval/baselines.py`](../eval/baselines.py)
สร้างผลลัพธ์ด้วย `type('Result', (), {...})` ซึ่ง `final_score` เป็นค่าคงที่ตั้งแต่ตอนสร้าง

**หลักฐานจากการรันจริง** (เคส `ชายอายุ 70 ปี ติดเตียงจากมะเร็งตับระยะสุดท้าย`):

```
h2l-bm25       h2l_final_score = 49.98   แต่   final_score = 28.18  (คะแนน BM25 เดิม)
h2l-hyde       h2l_final_score =  1.684  แต่   final_score =  0.887
h2l-hybrid     h2l_final_score = final_score  (ตรงกัน — property ทำงาน)
```

**ผลต่อตัวเลขที่รายงาน**: ส่วนต่างในตารางที่ 4.6 ของสามแขนนี้ (เช่น `h2l-bm25` ยก MAP +46.5%)
**ไม่ได้มาจากสูตรการให้คะแนนแบบ problem-aware** แต่มาจาก**การขยายคำค้นเพียงอย่างเดียว**
เพราะ `retrieve()` ขยายคำค้นก่อนค้นคืน (ขั้นที่ 1) แล้วให้คะแนนใหม่ (ขั้นที่ 3) — ขั้นที่ 1 มีผล
แต่ขั้นที่ 3 ถูกละเลยตอนจัดอันดับ

ข้อนี้**สอดคล้องกับผลของตารางที่ 4.12 (RQ6)** ที่ทุก variant ให้ค่าเท่ากัน เพราะ RQ6 รันบน
`h2l-hybrid` ซึ่งคะแนน H2L มีผลจริง แต่คอมโพเนนต์ที่ ablate เป็นฟีเจอร์ per-problem
จึงไม่เปลี่ยนอันดับด้วยเหตุผลเชิงโครงสร้าง (ดูหัวข้อ 4.5.1 ในบทที่ 4)

**สถานะ: แก้แล้ว** — baseline และ H2L ทุกแขนคืนชนิดผลลัพธ์เดียวกัน และการจัดอันดับใช้
`final_score` ที่สะท้อน `rerank_score` หลัง H2L scoring แล้ว ผล retrieval ที่อ้างอิงได้จึงต้องใช้
artifact ชุดใหม่และ qrels กลางใน `evaluation_results/retrieval_qrels_derived_20260912/`

**ตรึงด้วย test แล้ว**: [`tests/test_query_expansion_control_arm.py`](../tests/test_query_expansion_control_arm.py)
บันทึกการควบคุม query expansion และยืนยันว่าคะแนน/อันดับของแขน H2L ใช้คะแนนที่ปรับแล้ว

### 2.4 แขนควบคุม: การขยายคำค้นเพียงอย่างเดียว (เพิ่ม 10 กันยายน 2569)

ทุกคู่เปรียบเทียบในตารางที่ 4.6 **เปลี่ยนสองอย่างพร้อมกัน** — แขน H2L ได้ทั้งคำค้นที่ขยายด้วย
ชื่อและคีย์เวิร์ดจาก taxonomy **และ** สูตรการให้คะแนนแบบ problem-aware ส่วนต่างที่รายงาน
จึงแยกไม่ได้ว่ามาจากอะไร

เพิ่มแขนควบคุม 4 แขน (`expand-bm25`, `expand-naive_rag`, `expand-hyde`, `expand-hybrid`)
ที่**ใช้ retriever ตัวเดียวกันกับ baseline ขยายคำค้นด้วยฟังก์ชันเดียวกับที่ H2L ใช้
แล้วหยุด — ไม่ให้คะแนนใหม่**

| แขน | คำค้น | H2L scoring |
|:---|:---|:---|
| `bm25_only` | ดั้งเดิม | ไม่มี |
| **`expand-bm25`** | **ขยายแล้ว** | **ไม่มี** |
| `h2l-bm25` | ขยายแล้ว | มี (แต่ดูหัวข้อ 2.3) |

ส่วนต่างจากคอลัมน์ 1 ไป 2 คือผลของการขยายคำค้น ส่วนต่างจาก 2 ไป 3 คือผลของสูตรการให้คะแนน

**ยังบอกเรื่อง circularity ได้โดยไม่ต้องใช้คน** — เพราะ `judge_relevance()` นับคีย์เวิร์ดชุดเดียวกับ
ที่การขยายคำค้นเติมเข้าไป ถ้าแขนควบคุมอธิบายส่วนต่างที่รายงานได้เกือบทั้งหมด แปลว่าผลที่วัดได้
เป็นผลของการที่ผู้ตัดสินและระบบใช้พจนานุกรมร่วมกันเป็นหลัก

**คำสั่งรัน** (รวมแขนควบคุมเข้าไปในการรันเดียว):

```bash
python eval/evaluate_h2l_proper.py --top-k 15 --problem-source detected \
  --strategies bm25_only expand-bm25 h2l-bm25 \
               naive_rag expand-naive_rag h2l-naive_rag \
               hyde expand-hyde h2l-hyde \
               basic expand-hybrid h2l-hybrid
```

12 แขน × 101 เคส ใช้เวลาประมาณ **12 ชั่วโมง** (จาก 8 ชั่วโมงของ 8 แขน)


### 2.2 เคส `ADV_TEMPORAL_ACTOR_001` — gold label ที่ระบบมองไม่เห็น (พบ 10 กันยายน 2569)

เคสนี้ 1 ใน 226 เคสถูกเพิ่มเข้ามาด้วย field layout รุ่นเก่า ทำให้เกิดปัญหา **2 ข้อที่แยกจากกัน**:

**ข้อ 1 — gold label หายไปจากการประเมินทุกครั้ง**

เคสนี้เก็บรหัสปัญหาไว้ที่ `problem_list` ระดับบนสุด ขณะที่อีก 225 เคสเก็บไว้ที่
`expected_diagnosis.problem_list` และ **สคริปต์ประเมินผลทั้ง 8 ตัว** อ่านจากตำแหน่งหลัง:

```
eval/evaluate_h2l_proper.py       eval/ablation_study.py
eval/baselines.py                 eval/run_benchmark.py
eval/sensitivity_analysis.py      eval/evaluate_sentence_polarity.py
eval/expert_validation.py         run_thesis_comparative_benchmark.py
```

เคสนี้อยู่ใน **test split** จึงหมายความว่าตัวเลขที่รายงานทุกตัวคำนวณโดยที่ 1 จาก 101 เคส
มี gold เป็นศูนย์ — เป็นเคสที่**ไม่มีทางค้นคืนถูกได้** เพราะไม่มีอะไรนับเป็นคำตอบที่ถูก
รหัสที่ซ่อนอยู่คือ `0206` (การกระทำทารุณกรรมต่อบุตร, severity 4)

**ข้อ 2 — `split_ground_truth.py` รันไม่ได้เลย**

ฟิลด์ `category` ของเคสนี้เป็น `['02']` (list) ขณะที่อีก 225 เคสเป็น string และสคริปต์แบ่ง
train/test จัดกลุ่มเคสตาม category จึง raise `TypeError: unhashable type: 'list'`
แปลว่า**การแบ่ง train/test ที่ทุกตารางในบทที่ 4 พึ่งพา สร้างซ้ำหรือตรวจสอบไม่ได้เลย**
(นอกจากนี้ค่า default ของ `--ground-truth` ยังชี้ไปที่ `expanded_ground_truth.json`
ซึ่งไม่มีอยู่ที่ root — ไฟล์อยู่ใต้ `data/` ทั้งสองจุดแก้แล้ว)

**สถานะ: เตรียมสคริปต์แก้ไว้แล้วแต่ยังไม่รัน**

```bash
python scripts/migrate_legacy_case_schema.py --dry-run   # ดูผลก่อน
python scripts/migrate_legacy_case_schema.py             # แก้จริง
```

**ยังไม่รันโดยเจตนา** เพราะการแก้จะเปลี่ยน gold ของเคสนี้จากว่างเป็น `['0206']`
ทำให้ตัวเลขทุกตัวที่คำนวณบน test split ขยับ (+1 จาก 191 gold codes = **0.52%**)
ควรรันพร้อมกับการรัน benchmark รอบใหม่ ไม่ใช่รันทิ้งไว้ให้ artifact ที่ commit ไว้
บรรยายชุดข้อมูลที่ไม่มีอยู่แล้ว

**สิ่งที่ตรวจแล้วว่าไม่ใช่ปัญหา** — guard ที่เขียนขึ้นพบอีก 12 เคสที่ไม่มี gold code
แต่ตรวจสอบแล้วว่าถูกต้องทั้งหมด:

| เคส | เหตุผลที่ไม่ใช่ bug |
|:---|:---|
| `NEG_LH_NEG`, `NEG_LM_NEG` | เป็น true negative (`is_negated: True`) การไม่มี field กับมี `problem_list: []` ให้ผลการให้คะแนนเหมือนกัน จึงไม่มีข้อมูลสูญหาย เทียบกับ `NEG_SM_NEG` ที่เขียนเจตนาเดียวกันเป็น `problem_list: []` |
| `*_SIM_01` 10 เคส | เป็น augmentation แบบ `complexity_reduction` ที่**ตัดข้อความโดยเจตนา**ให้เหลือประโยคเปิด (เช่น `"เด็กชายอายุ 9 ปี"` 16 อักขระ) เพื่อทดสอบพฤติกรรมเมื่อข้อมูลน้อย เคสแม่ยังมีข้อความและ label ครบ (`CHILD_002` มี 6 รหัส) และทั้ง 10 เคส**อยู่ใน train split ทั้งหมด** จึงไม่กระทบตัวเลขที่รายงาน |


### 2.1 การลบกลยุทธ์ `h2l-full` (9 กันยายน 2569)

`_STRATEGY_MODE_MAP` ใน [`h2l/core.py`](../h2l/core.py) เคยมีกลยุทธ์ที่ห้าชื่อ `h2l-full`
ซึ่งเป็น `h2l-hybrid` บวกกลไกอีกสองอย่างที่กลยุทธ์อื่นปิดไว้หมด คือ **adaptive boundaries** และ **multi-hop retrieval**

**เหตุผลที่ลบ**: กลยุทธ์นี้**ไม่เคยถูกประเมินเลย** — ไม่ปรากฏใน `STRATEGY_CONFIGS` ของสคริปต์ประเมินผลใด
ไม่ปรากฏในตารางใดในบทที่ 4 และไม่ปรากฏใน artifact ใด การเก็บไว้จึงเท่ากับอ้างความสามารถที่วิทยานิพนธ์ไม่มีหลักฐานรองรับ
นอกจากนี้ทั้งสองกลไกยังมีปัญหาเชิงการ implement ที่ตรวจพบ:

| กลไก | ปัญหาที่ตรวจพบ |
|:---|:---|
| Adaptive boundaries | กรองเอกสารด้วย threshold คงที่ในช่วง [0.5, 0.7] แต่คะแนน log-linear **ไม่ได้ถูกจำกัดในช่วง [0, 1]** — จาก `rq6_results.csv` ของ RQ6 rerun คะแนนเฉลี่ย top-5 อยู่ที่ 0.2333 (Product Feature Mode) ถึง 1.6840 (w/o Bayesian Prior) และ Full V6 = 1.4684 จึงต้องอ่านร่วมกับ diagnostics ของ rank change ไม่ใช่ตีความจาก threshold เพียงอย่างเดียว |
| Multi-hop retrieval | เพิ่มการเรียก LLM 2 ครั้งและการค้นคืน 2 รอบต่อเคส (จาก ~20 วินาที เป็นประมาณ ~130 วินาที) และ query ที่ LLM เขียนใหม่**ทำซ้ำไม่ได้** เพราะ `LLM_TEMPERATURE` ไม่ถูกอ่านโดยการเรียก LLM ใด |

**สิ่งที่ยังคงอยู่เพื่อไม่ให้กระทบระบบ**: พารามิเตอร์ `enable_adaptive` และ `enable_multihop`
ยังอยู่ใน signature ของ `H2LUnifiedRetriever.__init__` เพราะสคริปต์ประเมินผลสี่ตัวส่งค่าเหล่านี้เข้ามาอย่างชัดเจน
(ทุกตัวส่ง `False`) และ [`orchestrator.py`](../orchestrator.py) อ่านเป็น attribute เพื่อรายงานสถานะ runtime
แต่หากส่งค่า `True` จะ **raise `ValueError` พร้อมคำอธิบาย** แทนที่จะเปิดใช้เส้นทางที่ไม่มีผลการวัดรองรับอย่างเงียบ ๆ

**ผลต่อตัวเลขที่รายงาน**: ไม่มี — ตรวจสอบด้วยการรัน `--gate-ablation` ซ้ำหลังการลบ พบว่าค่าทุกตัวในตารางที่ 4.4
เหมือนเดิมทุกตำแหน่งทศนิยม (Accuracy 0.8217821782 → 0.8811881188, NDR 0.0 → 0.5555555556, FPR 0.0481927711)
เพราะโค้ดที่ลบไม่ได้ถูกเรียกใช้ในเส้นทางใดที่รายงาน ค่า `h2l_core_sha256` ของ artifact ถูกอัปเดตให้ตรงกับไฟล์ปัจจุบันแล้ว

**หากต้องการนำกลับมา**: ต้องทำสามอย่างก่อน คือ (ก) แก้ threshold ของ adaptive boundaries ให้สอดคล้องกับช่วงคะแนนจริง
(ข) ตรึง temperature และ seed ของ multi-hop ให้ทำซ้ำได้ และ (ค) เพิ่มเข้า `STRATEGY_CONFIGS` แล้วรันประเมินผล 101 เคส
พร้อมรายงานเป็นแขนการทดลองที่มีหลักฐาน

---

## 3. ข้อจำกัดด้านการทำซ้ำที่ต้องทราบ

**3.1 ชั้น L2 ไม่กำหนดผลตายตัว (non-deterministic)**
`LLM_TEMPERATURE` มีค่า 0.2 แต่**ไม่มีจุดใดในโค้ดที่อ่านค่านี้** — การเรียก L2 ที่
[`h2l/detector.py`](../h2l/detector.py) ไม่ส่ง `temperature` จึงใช้ค่าเริ่มต้นของ Ollama
ส่วน HyDE ส่ง `temperature=0.3` และ `seed=42` อย่างชัดเจน ผลจากตารางที่พึ่งพา L2
(4.2, 4.9, 4.10, 4.13) จึงอาจต่างกันเล็กน้อยในแต่ละรอบ artifact ทั้งหมดรันด้วย
`repeats = 1` จึงไม่มีการวัดความแปรปรวนระหว่างรอบ

**3.2 Ollama tag เปลี่ยนแปลงได้**
`h2l/typhoon2-8b-instruct:latest` เป็น tag ที่ชี้ไปยังน้ำหนักที่เปลี่ยนได้ ให้ตรวจ digest
ที่บันทึกไว้ในฟิลด์ `llm.ollama_model_inventory` ของ artifact เทียบกับเครื่องที่รัน:

```bash
curl -s http://localhost:11434/api/tags | python3 -m json.tool | grep -A2 typhoon
```

**3.3 อุปกรณ์ประมวลผลมีผลต่อตัวเลข**
[`h2l/retriever.py`](../h2l/retriever.py) บังคับให้ reranker รันบน CPU เมื่อ `DEVICE = mps`
ขณะที่ embedding รันบน MPS ผลจึงอาจต่างจากเครื่องที่รันทั้งสองส่วนบน CUDA
ตั้งค่าให้ตรงกับที่รายงานได้ด้วย `export DEVICE=mps` (macOS Apple Silicon)

**3.3.0 ผลการทดสอบย้าย reranker จาก CPU ไป MPS (9–10 กันยายน 2569)**

เนื่องจาก reranker เป็นคอขวด 97.6% ของเวลาการค้นคืน จึงทดสอบว่าย้ายไปรันบน MPS
(ชิปกราฟิกของ Mac) ได้หรือไม่ ด้วย [`scripts/verify_reranker_device_parity.py`](../scripts/verify_reranker_device_parity.py)
บนชุดทดสอบ **ครบทั้ง 101 เคส** รายงานผลอยู่ที่ [`evaluation_results/reranker_device_parity.json`](../evaluation_results/reranker_device_parity.json)

**ด้านความถูกต้อง — ผลเหมือนกันทุกประการ**

| ตัวชี้วัด | ผล |
|:---|:---|
| อันดับเอกสารเปลี่ยน (order flips) | **0 / 101 เคส** |
| ระดับความเกี่ยวข้องเปลี่ยน (grade flips) | **0 / 101 เคส** |
| ค่า metric เปลี่ยน (nDCG@5/@10, P@5/@10, MAP, MRR) | **0 / 101 เคส** |
| ผลต่างคะแนนสูงสุด | 4.038 × 10⁻⁶ (floating-point noise) |
| ผลต่าง metric สูงสุด | **0.000 × 10⁰** |

**สรุปด้านความถูกต้อง**: การเลือก device **ไม่มีผลต่อตัวเลขที่รายงาน** หากย้ายไป MPS
ไม่จำเป็นต้องสร้างตารางใดขึ้นใหม่

**ด้านความเร็ว — CPU เร็วกว่าและนิ่งกว่าบนเครื่องนี้**

| Device | เวลารวม 101 เคส | เวลาต่อเคส | ช่วงที่วัดได้ | ความแปรปรวน |
|:---|---:|---:|:---|---:|
| **CPU** | 2,275.7 วินาที | **22.5 วินาที** | 19–25 วินาที | ±13% |
| MPS | 12,761.5 วินาที | 126.4 วินาที | **17–396 วินาที** | ±2,300% |

ตัวเลข "MPS ช้ากว่า 5.6 เท่า" **อ่านตรงตัวไม่ได้** เพราะเมื่อดูอัตราต่อช่วง 10 เคส พบว่า
MPS **เร็วกว่า CPU จริงในช่วงเคสที่ 31–50** (16.8–18.5 วินาทีต่อเคส) แล้วพุ่งขึ้นเป็น
349–396 วินาทีต่อเคสในช่วงเคสที่ 61–80 ก่อนกลับมาปกติที่ 21 วินาทีในเคสสุดท้าย
ขณะที่ CPU อยู่ที่ 19–25 วินาทีตลอดทั้งการรัน

รูปแบบนี้ไม่ใช่ลักษณะของฮาร์ดแวร์ที่ช้า แต่เป็นผลของ **memory pressure** — MPS ใช้
unified memory ร่วมกับระบบปฏิบัติการ ขณะรันเครื่องใช้ swap อยู่ 13 จาก 14 GB

**ข้อสรุปและการตัดสินใจ**: **คงการรัน reranker บน CPU ไว้** เหตุผลไม่ใช่เรื่องความถูกต้อง
(ทั้งสอง device ให้ผลเหมือนกัน) แต่เป็นเรื่อง **ความสามารถคาดการณ์เวลาได้** ซึ่งจำเป็นต่อการ
รายงานค่า latency ในหัวข้อ 5.3 ของบทที่ 5 — หากใช้ MPS ค่าที่วัดได้จะขึ้นกับว่าเครื่อง
มีหน่วยความจำว่างเท่าใดในขณะนั้น

> ⚠️ **แก้ไขความเข้าใจผิดในคอมเมนต์เดิม**: [`h2l/retriever.py`](../h2l/retriever.py) เคยระบุเหตุผลของการบังคับใช้ CPU ว่า *"avoid MPS Metal driver deadlocks in loops"* การทดสอบนี้พบว่า **ไม่เป็นความจริงบน torch 2.8.0** — การรัน 101 เคสต่อเนื่องบน MPS ไม่เกิดการค้างเลย เหตุผลที่ถูกต้องคือความไม่นิ่งของเวลาบนหน่วยความจำร่วม ซึ่งได้แก้คอมเมนต์ให้ตรงแล้ว
>
> **ทางเลือกที่ยังเปิดอยู่**: เครื่องที่มี NVIDIA GPU จะไม่มีปัญหานี้เพราะใช้ VRAM แยกจาก RAM ระบบ
> ทดสอบก่อนย้ายได้ด้วย `python scripts/verify_reranker_device_parity.py --devices cpu cuda`

**3.3.1 ห้ามปรับพารามิเตอร์ reranker เมื่อต้องการทำซ้ำผล**

การวัดพบว่า **Cross-Encoder Reranker คือคอขวด 97.6%** ของเวลาการค้นคืน (ประมาณ 19.9 จาก 20.3 วินาทีต่อเคส)
เพราะ `BAAI/bge-reranker-v2-m3` มีขนาด 568M พารามิเตอร์และถูกบังคับให้รันบน CPU
ส่วน dense search ใช้ประมาณ 473 ms, BM25 ประมาณ 8 ms และขั้นตอนอื่นทั้งหมดของ `/analyze` รวมกันเพียง 4.4 ms

พารามิเตอร์สองตัวใน [`h2l/config.py`](../h2l/config.py) ปรับความเร็วได้ แต่**ทั้งสองตัวเปลี่ยนอันดับ**
จากการวัดบน 360 คู่ query-document จริงในชุดทดสอบ:

| พารามิเตอร์ | ค่าที่ใช้รายงาน | ค่าที่เร็วขึ้น | ผลกระทบที่วัดได้ |
|:---|:---|:---|:---|
| `RERANK_MAX_LENGTH` | **8192** | 1024 | ตัดข้อความ 3 จาก 360 คู่ (0.8%) — คู่ที่ยาวที่สุดต้องใช้ **1216 token** จึงไม่ปลอดภัย |
| `RERANK_BATCH_SIZE` | **32** | 8 | เปลี่ยนอันดับ top-15 ใน 1 จาก 12 query ด้วย max \|Δscore\| = 1.4e-07 (เป็นการตัดสินคะแนนที่เสมอกัน ไม่ใช่ความต่างเชิงความหมาย) |

รวมกันได้เร็วขึ้นประมาณ **1.7×** ซึ่งเป็นการแลกเปลี่ยนที่ยอมรับได้สำหรับการใช้งานจริง
แต่ **ผลที่ได้จะไม่ตรงกับตารางในบทที่ 4 แบบ bit-exact** จึงห้ามใช้ค่าที่ปรับแล้วสร้างตารางใดขึ้นใหม่
วิธีลดเวลาที่ไม่กระทบผลคือย้าย reranker ไปรันบน CUDA (ต้องรันตารางที่เกี่ยวข้องใหม่และรายงานใหม่)

**3.3.2 Cache ของ `/analyze` ไม่กระทบตัวเลขงานวิจัย**

[`api/main.py`](../api/main.py) เก็บผลลัพธ์ของคำขอซ้ำไว้ใน cache โดยกุญแจครอบคลุมทุกอินพุตที่เปลี่ยนคำตอบได้
(ข้อความเคส, strategy, top_k, การเปิด/ปิด L2, โมเดล L2, span ที่ผู้ใช้ปรับ, สถานะ `API_EXTRA_POLARITY_FILTER`
และรุ่นของ runtime) ผลที่ degraded จะไม่ถูก cache และ response มีฟิลด์ `served_from_cache` กำกับ
**เส้นทางประเมินผลไม่ได้ใช้ cache นี้เลย** เพราะ `eval/` ไม่ import `api.main` (มี test ตรึงไว้)

**3.4 ไลบรารีตรึงเฉพาะขั้นต่ำ**
`requirements.txt` ใช้ `>=` ทั้งหมด ไม่มี lockfile ไลบรารีที่กระทบตัวเลข
(`torch`, `sentence-transformers`, `rank-bm25`, `lancedb`, `scipy`) จึงอาจได้เวอร์ชันใหม่กว่า
ที่ใช้รัน ให้บันทึกเวอร์ชันที่ใช้จริงไว้เทียบ:

```bash
pip freeze > /tmp/env_used.txt
```

**3.5 ตัวชี้วัดใช้ตัวส่วนระดับผลลัพธ์ที่ดึงมา**
ถ้าไม่ส่ง `--qrels-path` ค่า Recall/MAP/F1/nDCG จะคำนวณด้วยตัวส่วนของแต่ละระบบเอง
(ดูหัวข้อ 4.3.1 และ 5.4.2) การรันซ้ำที่ต้องการเทียบข้ามกลยุทธ์อย่างถูกต้องต้องมีไฟล์ qrels
ระดับคลังเอกสารก่อน ซึ่งคลังโค้ดยังไม่มี

---

## 4. การตรวจสอบว่าเอกสารตรงกับ artifact

ชุดทดสอบมี guard ที่เปรียบเทียบตัวเลขในบทที่ 4 กับ artifact โดยตรง หากรันซ้ำแล้วตัวเลขเปลี่ยน
คำสั่งนี้จะฟ้องให้ทราบว่าต้องแก้เอกสาร:

```bash
python3 -m pytest tests/test_thesis_evidence_claims.py \
                  tests/test_provenance_completeness.py \
                  tests/test_config_field_liveness.py \
                  tests/test_web_eval_parity.py -v
```

รันชุดทดสอบทั้งหมด (ยกเว้นสองไฟล์ที่เรียก Ollama สดและทำให้ค้าง):

```bash
python3 -m pytest tests/ -q \
  --deselect tests/test_strategy_differences.py::test_strategy_differences \
  --ignore=tests/test_hyde_baseline_config.py
```
