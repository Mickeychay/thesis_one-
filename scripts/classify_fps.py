#!/usr/bin/env python3
"""
Manual classification of sampled False Positives.
"""

import json
from pathlib import Path

project_root = Path(__file__).parent.parent

# Manual classification based on careful reading of each case
fps_analyzed = [
    {
        "case_id": "REHAB_002",
        "fp_code": "1205",
        "fp_name": "ปัญหาการประกอบอาชีพ อื่นๆ",
        "matched_keywords": ["ทำงาน"],
        "root_cause": "ambiguous_keyword",
        "explanation": "คำว่า 'ทำงาน' ถูกใช้ในบริบทของความปรารถนา ('อยากกลับไปทำงาน') ไม่ใช่ปัญหาการทำงานปัจจุบัน - gold 1204 คือปัญหาความกังวลเรื่องการกลับไปทำงาน ไม่ใช่ 1205 ปัญหาอาชีพอื่นๆ"
    },
    {
        "case_id": "DISABLED_004",
        "fp_code": "1205",
        "fp_name": "ปัญหาการประกอบอาชีพ อื่นๆ",
        "matched_keywords": ["ทำงาน"],
        "root_cause": "third_person",
        "explanation": "'สามีทำงานก่อสร้าง' - การทำงานเป็นของสามี ไม่ใช่ของผู้รับบริการ (ผู้รับบริการคือหญิงพิการที่ไม่ได้ทำงาน)"
    },
    {
        "case_id": "NEG_SM_NEG",
        "fp_code": "1001",
        "fp_name": "ไม่มีรายได้/รายได้ไม่เพียงพอ",
        "matched_keywords": ["ขาดแคลน"],
        "root_cause": "negation",
        "explanation": "'ไม่ได้ขาดแคลนเงินทุน' - ถูก negate อย่างชัดเจน กรณีนี้เป็น adversarial case ที่ออกแบบมาเพื่อทดสอบ negation handling"
    },
    {
        "case_id": "ADV_004",
        "fp_code": "0102",
        "fp_name": "การใช้ความรุนแรงระหว่างคู่สมรส",
        "matched_keywords": ["ทำร้ายร่างกาย"],
        "root_cause": "other",
        "explanation": "'เล่นเกมออนไลน์ที่มีฉากการทำร้ายร่างกาย' - บริบทเป็นสื่อ/เกม ไม่ใช่เหตุการณ์จริง (informational context แต่ไม่ match pattern ที่กำหนด)"
    },
    {
        "case_id": "ADV_002",
        "fp_code": "0901",
        "fp_name": "ปัญหาความสัมพันธ์กับคนนอกครอบครัว",
        "matched_keywords": ["ไม่มีเงิน"],
        "root_cause": "ambiguous_keyword",
        "explanation": "'ไม่มีเงิน' กว้างเกินไป match กับหลายรหัส - ในบริบทนี้เป็นปัญหาการเงินครอบครัว (1104) ไม่ใช่ปัญหาความสัมพันธ์กับคนนอก (0901)"
    },
    {
        "case_id": "CHILD_004_PAR_01",
        "fp_code": "0206",
        "fp_name": "การกระทำทารุณกรรมต่อบุตร/พ่อแม่",
        "matched_keywords": ["ตี", "ทารุณกรรม"],
        "root_cause": "wrong_granularity",
        "explanation": "Gold มี 0201 (ปัญหาพฤติกรรมไม่เหมาะสม) แต่ L1 detect 0206 (ทารุณกรรม) ซึ่งเฉพาะเจาะจงกว่า - อาจเป็นปัญหา parent-child code redundancy"
    },
    {
        "case_id": "BEDRIDDEN_004",
        "fp_code": "0902",
        "fp_name": "ถูกรังเกียจ/หลอกลวง/ข่มขู่จากคนนอก",
        "matched_keywords": ["นินทา"],
        "root_cause": "weak_evidence",
        "explanation": "'กลัวคนนินทา' เป็นเพียงความกลัว ไม่ใช่เหตุการณ์จริงที่ถูกนินทา - weak evidence สำหรับ 0902"
    },
    {
        "case_id": "IMPLICIT_051F27",
        "fp_code": "1106",
        "fp_name": "ปัญหาการศึกษา อื่นๆ",
        "matched_keywords": ["เรียน"],
        "root_cause": "wrong_granularity",
        "explanation": "Gold มี 1102 (ปัญหาไม่ได้เรียน/ออกจากระบบการศึกษา) L1 detect ทั้ง 1102 และ 1106 - 1106 เป็น catch-all category ไม่ควร detect เมื่อมี specific code"
    },
    {
        "case_id": "BEDRIDDEN_003",
        "fp_code": "0206",
        "fp_name": "การกระทำทารุณกรรมต่อบุตร/พ่อแม่",
        "matched_keywords": ["ตี"],
        "root_cause": "ambiguous_keyword",
        "explanation": "'ตี' match เป็น suffix ของคำอื่น (เช่น 'ติด' → 'ติดเตียง') - keyword สั้นเกินไป ambiguous"
    },
    {
        "case_id": "NEG_LH_POS_V2",
        "fp_code": "0902",
        "fp_name": "ถูกรังเกียจ/หลอกลวง/ข่มขู่จากคนนอก",
        "matched_keywords": ["ข่มขู่"],
        "root_cause": "wrong_granularity",
        "explanation": "Gold มี 0202 (ปัญหาพฤติกรรมเด็ก/เยาวชนเกี่ยวกับบุคคลภายนอก) แล้ว แต่ L1 ยัง detect 0902 ซึ่งคล้ายกัน - parent-child overlap"
    },
    {
        "case_id": "DISABLED_006",
        "fp_code": "1205",
        "fp_name": "ปัญหาการประกอบอาชีพ อื่นๆ",
        "matched_keywords": ["ทำงาน"],
        "root_cause": "third_person",
        "explanation": "'มารดาดูแลคนเดียว ทำงานขายของออนไลน์' - ทำงานเป็นของมารดา ไม่ใช่ของเด็กผู้รับบริการ"
    },
    {
        "case_id": "DISABLED_004",
        "fp_code": "1005",
        "fp_name": "ปัญหาการเงิน อื่นๆ",
        "matched_keywords": ["เงิน"],
        "root_cause": "wrong_granularity",
        "explanation": "Gold มี 1001 (ไม่มีรายได้/รายได้ไม่เพียงพอ) แล้ว L1 detect ทั้ง 1001 และ 1005 - 1005 เป็น catch-all ไม่ควร detect ควบคู่กับ specific code"
    },
    {
        "case_id": "BEDRIDDEN_003",
        "fp_code": "0807",
        "fp_name": "ผู้ป่วยเร่ร่อนในโรงพยาบาล",
        "matched_keywords": ["ไม่มีญาติ"],
        "root_cause": "weak_evidence",
        "explanation": "'ไม่มีญาติ' เป็น keyword เดียวไม่เพียงพอสำหรับ 0807 ซึ่งต้องการหลักฐานเพิ่มเติมของการเร่ร่อน"
    },
    {
        "case_id": "ADV_001",
        "fp_code": "0303",
        "fp_name": "การเสียชีวิตของสมาชิกในครอบครัว",
        "matched_keywords": ["ตาย"],
        "root_cause": "past_resolved",
        "explanation": "'เคยคิดฆ่าตัวตายเมื่อสิบปีก่อน แต่ปัจจุบันหายดีและไม่มีความคิดดังกล่าว' - อดีตที่แก้ไขแล้ว, 'ตาย' ใน 'ฆ่าตัวตาย' ก็เป็นส่วนหนึ่งของปัญหาที่แก้ไขแล้ว"
    },
    {
        "case_id": "ADV_003",
        "fp_code": "1205",
        "fp_name": "ปัญหาการประกอบอาชีพ อื่นๆ",
        "matched_keywords": ["ทำงาน"],
        "root_cause": "wrong_granularity",
        "explanation": "Gold มี 1201 (ว่างงาน) แล้ว L1 detect ทั้ง 1204 (กลัวจะทำงานไม่ได้) และ 1205 - 1205 เป็น catch-all redundant"
    },
    {
        "case_id": "ADV_009",
        "fp_code": "0102",
        "fp_name": "การใช้ความรุนแรงระหว่างคู่สมรส",
        "matched_keywords": ["ทำร้ายร่างกาย"],
        "root_cause": "other",
        "explanation": "'ใช้คลิปจำลองการทำร้ายร่างกายในการอบรม' - บริบทเป็นการอบรม/สื่อการสอน ไม่ใช่เหตุการณ์จริง (occupational/informational context)"
    },
    {
        "case_id": "DISABLED_004",
        "fp_code": "0901",
        "fp_name": "ปัญหาความสัมพันธ์กับคนนอกครอบครัว",
        "matched_keywords": ["ไม่มีเงิน"],
        "root_cause": "ambiguous_keyword",
        "explanation": "'ไม่มีเงิน' ไม่เกี่ยวกับความสัมพันธ์กับคนนอก - keyword ambiguous เกินไป"
    },
    {
        "case_id": "ADV_TEMPORAL_ACTOR_001",
        "fp_code": "0102",
        "fp_name": "การใช้ความรุนแรงระหว่างคู่สมรส",
        "matched_keywords": ["ทำร้ายร่างกาย"],
        "root_cause": "third_person",
        "explanation": "'แม่ของเด็กยังทำร้ายร่างกายลูกของตนอยู่' - เป็นความสัมพันธ์แม่-ลูก (0206) ไม่ใช่คู่สมรส (0102)"
    },
    {
        "case_id": "FAMILY_001_PAR_01",
        "fp_code": "1201",
        "fp_name": "ไม่มีงานทำ/ว่างงาน",
        "matched_keywords": ["ติดเหล้า"],
        "root_cause": "ambiguous_keyword",
        "explanation": "'ติดเหล้า' เป็น keyword ของ 1601 (ปัญหายาเสพติด/สุรา) ไม่ควร match 1201 (ว่างงาน) - likely keyword overlap/misconfiguration"
    },
    {
        "case_id": "NEG_LH_POS_V2",
        "fp_code": "1106",
        "fp_name": "ปัญหาการศึกษา อื่นๆ",
        "matched_keywords": ["เรียน"],
        "root_cause": "wrong_granularity",
        "explanation": "Gold มี 1102 แล้ว L1 detect ทั้ง 1101 และ 1106 - 1106 เป็น catch-all redundant"
    }
]

# Count by category
category_breakdown = {
    "ambiguous_keyword": 0,
    "third_person": 0,
    "negation": 0,
    "weak_evidence": 0,
    "past_resolved": 0,
    "wrong_granularity": 0,
    "other": 0
}

for fp in fps_analyzed:
    category = fp["root_cause"]
    if category in category_breakdown:
        category_breakdown[category] += 1

# Print summary
print("="*80)
print("FALSE POSITIVE ROOT CAUSE ANALYSIS")
print("="*80)
print(f"\nTotal FPs analyzed: {len(fps_analyzed)}")
print(f"\nBreakdown by category:")
for category, count in sorted(category_breakdown.items(), key=lambda x: -x[1]):
    pct = count / len(fps_analyzed) * 100
    print(f"  {category:20s}: {count:2d} ({pct:5.1f}%)")

print("\n" + "="*80)
print("DETAILED FINDINGS")
print("="*80)

for i, fp in enumerate(fps_analyzed, 1):
    print(f"\n{i}. [{fp['root_cause']}] {fp['fp_code']} - {fp['fp_name']}")
    print(f"   Case: {fp['case_id']}")
    print(f"   Keywords: {fp['matched_keywords']}")
    print(f"   Explanation: {fp['explanation']}")

# Save results
output = {
    "fps_analyzed": fps_analyzed,
    "category_breakdown": category_breakdown
}

output_path = project_root / 'evaluation_results' / 'l1_fp_analysis.json'
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n\nResults saved to: {output_path}")
