#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build relevance-judgment sheets for human social workers.

Purpose
-------
Every IR metric in Chapter 4 currently rests on `judge_relevance()`, which decides
whether a document is relevant by counting taxonomy keywords — the same keyword
lists that `expand_query_with_problems()` injects into the query. The judge and
the contestant share a dictionary, so a system can score by retrieving documents
containing words it added itself. That is the circularity threat disclosed in
ch4 §4.3.1 and ch5 §5.4.2.

Fixing it needs relevance labels that do not come from those keyword lists. This
script produces the sheets two social workers fill in, so their judgments can be
compared against the LLM judgments that will cover the full pool.

Design decisions that matter for the result
-------------------------------------------
*Annotators never see any machine grade.* The keyword grade and the retrieval
score are recorded in the manifest, not in the sheets. Showing them would anchor
the judgment and destroy the independence the whole exercise depends on.

*Stratified, with weights recorded.* 90.4% of the pool is keyword-grade 0, so a
simple random sample of 200 would contain ~181 grade-0 pairs and say almost
nothing about the boundary the keyword judge gets wrong. Sampling is therefore
stratified by keyword grade and the stratum weights are stored, so both a
per-stratum agreement and a weight-corrected pool-level estimate can be reported.
Reporting only the raw sample agreement would overstate precision on the rare
strata and understate the pool.

*Two annotators, two files, different row order.* Independent judgments are what
make Cohen's kappa meaningful. Different row order stops any order effect from
being shared between the two.

*Full document text, not the preview.* `doc_details.text_preview` is truncated to
100 characters, which is not enough to judge usefulness. The text is pulled from
the metadata store instead.

*Repeated pairs for intra-annotator consistency.* A few pairs appear twice in each
sheet. If someone's two answers for the same pair disagree often, their labels are
noisy and that has to be known before the labels are used. The instructions say
this is happening — hiding it is not necessary and being straight about it costs
nothing, since nobody remembers a specific row 80 rows later.

Output
------
    human_evaluation/relevance_judgment/
        INSTRUCTIONS.md          plain-Thai guide (no code, no jargon)
        judgment_sheet_A.csv     annotator 1 (opens in Excel / Numbers / Sheets)
        judgment_sheet_B.csv     annotator 2, same pairs in different order
        _sample_manifest.json    strata, weights, hidden machine grades — for the
                                 researcher's analysis only, NOT for annotators

Usage
-----
    python scripts/build_relevance_judgment_sheet.py
    python scripts/build_relevance_judgment_sheet.py --sample-size 300
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Excel on Windows and macOS needs a BOM to detect UTF-8, otherwise Thai text
# arrives as mojibake and the annotator cannot read anything.
CSV_ENCODING = "utf-8-sig"

DEFAULT_OUTPUT_DIR = ROOT / "human_evaluation" / "relevance_judgment"

# Sampling plan. Keys are keyword grades; values are how many pairs to draw.
# Deliberately over-samples the rare strata — that is where the keyword judge's
# decisions are contestable and where agreement is informative.
STRATUM_PLAN = {0: 90, 1: 55, 2: 55}

# Pairs repeated within a sheet to measure intra-annotator consistency.
REPEAT_COUNT = 5

# Deterministic sample so the sheets can be rebuilt identically if lost.
RANDOM_SEED = 20260910


def _load_pool() -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], Dict[str, Any], Dict[str, str]]:
    """Collect every (case, chunk) pair any strategy retrieved, plus lookups.

    Pooling — judging only what some system actually returned — is the standard
    TREC approach. Judging all 896 chunks against all 101 cases would be 90,496
    pairs, which is not feasible by hand.
    """
    artifact = json.loads(
        (ROOT / "evaluation_results/proper_eval_latest_cases.json").read_text(encoding="utf-8")
    )
    cases = {
        case["case_id"]: case
        for case in json.loads(
            (ROOT / "data/expanded_ground_truth.json").read_text(encoding="utf-8")
        )["cases"]
    }
    metadata = json.loads(
        (ROOT / "data/vector_db_lancedb/metadata.json").read_text(encoding="utf-8")
    )
    chunk_text = {
        entry["chunk_id"]: (entry.get("text") or entry.get("content") or "")
        for entry in metadata
        if entry.get("chunk_id")
    }
    chunk_source = {
        entry["chunk_id"]: (entry.get("source_document") or "").strip()
        for entry in metadata
        if entry.get("chunk_id")
    }

    pool: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for strategy, rows in artifact["per_strategy"].items():
        for row in rows:
            case_id = row.get("case_id")
            for rank, doc in enumerate(row.get("doc_details") or [], start=1):
                chunk_id = doc.get("chunk_id")
                key = (case_id, chunk_id)
                if key not in pool:
                    pool[key] = {
                        "case_id": case_id,
                        "chunk_id": chunk_id,
                        # Recorded for analysis, never shown to the annotator.
                        "keyword_grade": int(doc.get("relevance_grade", 0)),
                        "best_rank": rank,
                        "strategies": set(),
                    }
                pool[key]["strategies"].add(strategy)
                pool[key]["best_rank"] = min(pool[key]["best_rank"], rank)

    return pool, cases, {"text": chunk_text, "source": chunk_source}


def _draw_sample(pool: Dict[Tuple[str, str], Dict[str, Any]], plan: Dict[int, int]):
    """Stratified draw by keyword grade, returning rows plus stratum weights."""
    rng = random.Random(RANDOM_SEED)
    by_stratum: Dict[int, List[Tuple[str, str]]] = {}
    for key, entry in pool.items():
        by_stratum.setdefault(entry["keyword_grade"], []).append(key)

    selected: List[Tuple[str, str]] = []
    weights: Dict[str, Dict[str, Any]] = {}
    for grade, wanted in sorted(plan.items()):
        available = sorted(by_stratum.get(grade, []))
        take = min(wanted, len(available))
        drawn = rng.sample(available, take) if take else []
        selected.extend(drawn)
        weights[str(grade)] = {
            "pool_size": len(available),
            "pool_share": round(len(available) / len(pool), 6) if pool else 0.0,
            "sampled": take,
            # Each sampled pair in this stratum represents this many pool pairs,
            # which is what turns a stratified sample into a pool-level estimate.
            "weight_per_sampled_pair": round(len(available) / take, 4) if take else None,
        }
    return selected, weights


def _sheet_rows(
    selected: List[Tuple[str, str]],
    pool: Dict[Tuple[str, str], Dict[str, Any]],
    cases: Dict[str, Any],
    lookups: Dict[str, Dict[str, str]],
) -> List[Dict[str, str]]:
    """One row per pair, with everything an annotator needs and nothing else."""
    rows = []
    for index, key in enumerate(selected, start=1):
        case_id, chunk_id = key
        case = cases.get(case_id, {})
        # Collapse whitespace: a newline inside a CSV cell makes the sheet hard
        # to scan in a spreadsheet.
        document = " ".join((lookups["text"].get(chunk_id) or "").split())
        narrative = " ".join((case.get("case_description") or "").split())
        rows.append(
            {
                "ลำดับ": str(index),
                "รหัสอ้างอิง": f"{case_id}::{chunk_id}",
                "เคส (สถานการณ์ผู้รับบริการ)": narrative,
                "เอกสารที่ระบบค้นมาให้": document,
                "แหล่งที่มาของเอกสาร": lookups["source"].get(chunk_id, ""),
                "คะแนนของคุณ (0/1/2)": "",
                "หมายเหตุ (ไม่บังคับ)": "",
            }
        )
    return rows


def _write_sheet(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding=CSV_ENCODING, newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


INSTRUCTIONS = """# คู่มือการให้คะแนนความเกี่ยวข้องของเอกสาร

> เอกสารนี้เขียนสำหรับนักสังคมสงเคราะห์ผู้ให้คะแนน ไม่ต้องมีความรู้ด้านโปรแกรม

## 1. เรากำลังทำอะไร และทำไม

งานวิจัยนี้พัฒนาระบบที่อ่านข้อความบันทึกเคส แล้ว **ค้นหาเอกสารระเบียบ/แนวปฏิบัติ**
ที่นักสังคมสงเคราะห์ควรอ่านเพื่อจัดการเคสนั้น

ปัญหาที่พบคือ ที่ผ่านมา **ระบบเป็นคนตรวจงานตัวเอง** — โปรแกรมตัดสินว่า "เอกสารนี้เกี่ยวข้อง"
โดยการนับว่าเอกสารมีคำตรงกับคำในบัญชีรหัสปัญหาหรือไม่ ซึ่งเป็นบัญชีคำชุดเดียวกับที่ระบบ
ใช้ในการค้นหา จึงเท่ากับ **ระบบได้คะแนนจากการหาเจอคำที่ตัวเองใส่เข้าไป** ไม่ใช่จากการ
ตอบโจทย์ของเคสได้จริง

**สิ่งที่ต้องการจากท่าน**: คำตัดสินจากวิชาชีพว่าเอกสารนั้นช่วยจัดการเคสได้จริงหรือไม่
โดยไม่สนใจว่ามีคำตรงกันหรือไม่

## 2. ท่านต้องทำอะไร

เปิดไฟล์ที่ได้รับ (`judgment_sheet_A.csv` หรือ `judgment_sheet_B.csv`) ด้วย **Excel, Numbers
หรือ Google Sheets** จะเห็นตารางที่แต่ละแถวมี:

| ช่อง | ความหมาย |
|:---|:---|
| เคส (สถานการณ์ผู้รับบริการ) | ข้อความบันทึกเคส |
| เอกสารที่ระบบค้นมาให้ | เนื้อหาเอกสารที่ระบบเสนอ |
| แหล่งที่มาของเอกสาร | ชื่อไฟล์ต้นทาง (เช่น พ.ร.บ. หรือคู่มือปฏิบัติงาน) |
| **คะแนนของคุณ (0/1/2)** | **ช่องที่ท่านต้องกรอก** |
| หมายเหตุ (ไม่บังคับ) | เขียนได้ถ้าลังเลหรืออยากอธิบายเหตุผล |

กรอกเฉพาะช่อง **คะแนนของคุณ** ด้วยเลข `0`, `1` หรือ `2` แล้วบันทึกไฟล์ไว้ที่เดิม

## 3. เกณฑ์การให้คะแนน

คำถามหลักที่ใช้ตัดสิน:

> **"ถ้าฉันได้รับเคสนี้ เอกสารฉบับนี้ช่วยให้ฉันทำงานต่อได้หรือไม่"**

| คะแนน | ความหมาย | ลักษณะที่พบ |
|:---:|:---|:---|
| **2** | **เกี่ยวข้องมาก — ใช้ได้ทันที** | เอกสารระบุ **สิทธิ ขั้นตอนปฏิบัติ แนวทางการช่วยเหลือ หรือหน่วยงานที่ต้องประสาน** ที่นำไปใช้กับเคสนี้ได้ตรง ๆ |
| **1** | **เกี่ยวข้องบางส่วน** | เอกสารพูดถึงปัญหาแบบเดียวกับเคสนี้ หรือให้ความรู้พื้นหลังที่เป็นประโยชน์ แต่ **ไม่ได้บอกว่าต้องทำอะไรต่อ** |
| **0** | **ไม่เกี่ยวข้อง** | อ่านแล้วไม่ช่วยจัดการเคสนี้ แม้จะมีคำที่ดูคล้ายกันก็ให้ 0 |

### หลักที่ต้องยึด

1. **ตัดสินจากประโยชน์ต่อการปฏิบัติงาน ไม่ใช่จากคำที่ตรงกัน**
   เอกสารอาจมีคำว่า "ผู้สูงอายุ" ตรงกับเคส แต่ถ้าเนื้อหาพูดถึงเรื่องอื่นที่ใช้กับเคสนี้ไม่ได้ ให้ `0`

2. **เอกสารไม่จำเป็นต้องครอบคลุมทุกปัญหาในเคส**
   ถ้าเคสมีสามปัญหาและเอกสารช่วยได้ชัดเจนหนึ่งปัญหา ก็ให้ `2` ได้

3. **ถ้าลังเลระหว่าง 1 กับ 2** ให้ถามว่า *"เอกสารนี้บอกขั้นตอนหรือสิทธิที่ทำต่อได้เลยไหม"*
   - บอก → `2`
   - พูดถึงเรื่องนั้นแต่ไม่บอกว่าทำอะไรต่อ → `1`

4. **ถ้าลังเลระหว่าง 0 กับ 1** ให้ถามว่า *"เอกสารนี้พูดถึงปัญหาที่เคสนี้มีจริงไหม"*
   - พูดถึง → `1`
   - ไม่พูดถึง (คำคล้ายแต่คนละเรื่อง) → `0`

5. **เอกสารบางฉบับเป็นตารางหรือข้อความที่ตัดมาไม่สมบูรณ์** ให้ตัดสินจากเท่าที่อ่านได้
   ถ้าอ่านไม่รู้เรื่องเลยจนตัดสินไม่ได้ ให้ `0` และเขียนหมายเหตุว่า "ข้อความไม่สมบูรณ์"

### ตัวอย่างการตัดสิน

**เคส**: "ชายอายุ 70 ปี ติดเตียงจากมะเร็งตับระยะสุดท้าย ไม่มีญาติ ค้างโรงพยาบาล
ต้องการการดูแลแบบประคับประคอง"

| เอกสาร | คะแนน | เหตุผล |
|:---|:---:|:---|
| "ผู้ป่วยโรคมะเร็ง การดูแลระยะยาวและผู้ป่วยระยะท้าย **ขั้นตอนปฏิบัติงาน**..." | **2** | ตรงกับสภาพผู้ป่วยและมีขั้นตอนที่ทำต่อได้ |
| "ผู้ป่วยสูงอายุที่ขาดรายได้ อาจได้รับเงินช่วยเหลือผู้สูงอายุจากรัฐ..." | **1** | เกี่ยวกับผู้สูงอายุและอาจใช้ได้ แต่เคสนี้ประเด็นหลักคือการดูแลระยะท้าย ไม่ใช่รายได้ |
| "แนวทางการคุ้มครองสวัสดิภาพเด็กและกรณีทารุณกรรม..." | **0** | คนละกลุ่มเป้าหมาย ใช้กับเคสนี้ไม่ได้ |

## 4. ข้อสำคัญ 3 ข้อ

1. **อย่าปรึกษากันระหว่างให้คะแนน** — งานวิจัยต้องวัดว่านักสังคมสงเคราะห์สองคน
   เห็นตรงกันมากน้อยเพียงใด (ค่า Cohen's kappa) ถ้าปรึกษากันค่านี้จะไม่มีความหมาย
   พูดคุยกันได้หลังส่งไฟล์แล้ว

2. **ท่านจะไม่เห็นคำตอบของระบบหรือของอีกฝ่าย** — เป็นความตั้งใจ เพื่อไม่ให้คำตัดสิน
   ของท่านถูกชักนำ

3. **มีบางแถวที่ซ้ำกันโดยตั้งใจ** (ประมาณ 5 แถว) เพื่อวัดความสม่ำเสมอของการให้คะแนน
   ไม่ต้องพยายามจำหรือหาว่าแถวไหน ให้คะแนนตามที่เห็นในแต่ละแถวตามปกติ

## 5. เวลาที่ใช้

ประมาณ **1 ชั่วโมง 30 นาที** สำหรับ 205 แถว (เฉลี่ยราว 25 วินาทีต่อแถว)
แบ่งทำหลายรอบได้ ไม่ต้องทำจบในครั้งเดียว — บันทึกไฟล์ไว้แล้วเปิดต่อได้

## 6. เมื่อเสร็จแล้ว

บันทึกไฟล์ (รูปแบบ CSV เดิม) แล้วส่งคืน โดยตั้งชื่อให้รู้ว่าเป็นของใคร เช่น
`judgment_sheet_A_เสร็จแล้ว.csv`

ผลที่ได้จะถูกใช้เพื่อ:
- ตรวจสอบว่าการให้คะแนนโดยระบบอัตโนมัติเชื่อถือได้เพียงใด
- คำนวณค่าความสอดคล้องระหว่างผู้ให้คะแนน (Cohen's kappa) ซึ่งจะรายงานในวิทยานิพนธ์
- สร้างชุดเฉลยความเกี่ยวข้อง (qrels) ที่เป็นอิสระจากบัญชีคำของระบบ

ขอบคุณครับ — งานส่วนนี้เป็นสิ่งที่ทำให้ตัวเลขในวิทยานิพนธ์เชื่อถือได้
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build human relevance-judgment sheets for two social workers"
    )
    parser.add_argument("--sample-size", type=int, default=sum(STRATUM_PLAN.values()),
                        help="total pairs to sample (scales the stratum plan)")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    args = parser.parse_args()

    pool, cases, lookups = _load_pool()
    print(f"pool: {len(pool)} distinct (case, chunk) pairs")

    plan = STRATUM_PLAN
    requested = sum(STRATUM_PLAN.values())
    if args.sample_size != requested:
        scale = args.sample_size / requested
        plan = {grade: max(1, round(count * scale)) for grade, count in STRATUM_PLAN.items()}

    selected, weights = _draw_sample(pool, plan)
    print(f"sampled: {len(selected)} pairs")
    for grade, info in sorted(weights.items()):
        print(
            f"  keyword grade {grade}: {info['sampled']} of {info['pool_size']} "
            f"({info['pool_share'] * 100:.1f}% of pool, "
            f"weight {info['weight_per_sampled_pair']})"
        )

    rng = random.Random(RANDOM_SEED)

    # Repeated pairs measure whether one annotator is self-consistent.
    repeats = rng.sample(selected, min(REPEAT_COUNT, len(selected)))
    with_repeats = selected + repeats

    order_a = with_repeats[:]
    rng.shuffle(order_a)
    order_b = with_repeats[:]
    rng.shuffle(order_b)

    output_dir = Path(args.output_dir)
    rows_a = _sheet_rows(order_a, pool, cases, lookups)
    rows_b = _sheet_rows(order_b, pool, cases, lookups)
    _write_sheet(output_dir / "judgment_sheet_A.csv", rows_a)
    _write_sheet(output_dir / "judgment_sheet_B.csv", rows_b)
    (output_dir / "INSTRUCTIONS.md").write_text(INSTRUCTIONS, encoding="utf-8")

    manifest = {
        "purpose": (
            "Human relevance judgments to break the circularity between "
            "judge_relevance() and expand_query_with_problems(), which share the "
            "taxonomy keyword lists."
        ),
        "random_seed": RANDOM_SEED,
        "pool_size": len(pool),
        "sample_size": len(selected),
        "rows_per_sheet": len(with_repeats),
        "repeat_pairs": [f"{c}::{k}" for c, k in repeats],
        "stratum_plan": {str(g): n for g, n in plan.items()},
        "stratum_weights": weights,
        "annotators": ["A", "B"],
        "independence": (
            "Sheets contain no machine grade and no retrieval score; A and B are "
            "ordered differently and must be completed without discussion."
        ),
        # Held here, never in the sheets, so agreement can be computed afterwards.
        "hidden_reference": {
            f"{case_id}::{chunk_id}": {
                "keyword_grade": pool[(case_id, chunk_id)]["keyword_grade"],
                "best_rank": pool[(case_id, chunk_id)]["best_rank"],
                "retrieved_by": sorted(pool[(case_id, chunk_id)]["strategies"]),
            }
            for case_id, chunk_id in selected
        },
    }
    (output_dir / "_sample_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print()
    print(f"rows per sheet: {len(with_repeats)} ({len(selected)} unique + {len(repeats)} repeated)")
    print(f"written to: {output_dir}")
    for name in ("INSTRUCTIONS.md", "judgment_sheet_A.csv", "judgment_sheet_B.csv",
                 "_sample_manifest.json"):
        print(f"  {name}")
    print()
    print("Give INSTRUCTIONS.md plus one sheet to each annotator.")
    print("_sample_manifest.json is for analysis only — it contains the machine grades.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
