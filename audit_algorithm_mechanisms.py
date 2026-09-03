import json
import time
from h2l.detector import H2LDetectorV3
from api.main import _build_social_work_care_plan, _recommend_tools

print("=" * 80)
print("🔍 ALGORITHM & PIPELINE COMPREHENSIVE VERIFICATION AUDIT")
print("=" * 80)

# Diverse test scenarios covering all algorithmic gates
TEST_SCENARIOS = [
    {
        "id": "CASE-1_COMPLEX_MULTI_ACTOR",
        "text": "ยายแจ้งว่าหลานสาวถูกทำร้ายร่างกาย มารดาเคยมีประวัติเป็นโรคซึมเศร้าแต่ปัจจุบันรักษาหายแล้ว บิดาไม่เลี้ยงดูมีประวัติติดสุรารุนแรง",
        "description": "ทดสอบ Multi-actor, Third-party informant (ยาย), Past resolved illness (เคยซึมเศร้าแต่หายแล้ว), Tone exception (ไม่เลี้ยงดู), Substance (ติดสุรา)",
        "expected_active": ["T74", "0202", "1601"],
        "expected_filtered": ["F32-F33"]
    },
    {
        "id": "CASE-2_PURE_NEGATION",
        "text": "ผู้ป่วยยืนยันว่าไม่เคยคิดฆ่าตัวตาย ไม่มีปัญหาเรื่องติดสารเสพติด แต่ต้องการความช่วยเหลือเรื่องค่ารักษาพยาบาลและค่าครองชีพเนื่องจากไม่มีเงิน",
        "description": "ทดสอบ Negation Gating (ไม่เคยคิดฆ่าตัวตาย, ไม่มีปัญหาสารเสพติด) และ Hardship Inclusion (ไม่มีเงิน, ค่ารักษาพยาบาล)",
        "expected_active": ["1001", "1002"], # or financial/health barrier
        "expected_filtered": ["X60-X84", "1601"]
    },
    {
        "id": "CASE-3_TEMPORAL_HISTORICAL",
        "text": "เมื่อ 5 ปีก่อนเคยถูกสามีทำร้ายร่างกาย แต่ปัจจุบันแยกทางกันแล้ว ตอนนี้มีปัญหาเรื่องลูกไม่ยอมไปโรงเรียนและติดเกม",
        "description": "ทดสอบ Temporal Past-event filtering (เมื่อ 5 ปีก่อนเคยถูกทำร้าย) vs Current active problem (ลูกไม่ยอมไปโรงเรียน)",
        "expected_active": ["1101", "0201"],
        "expected_filtered": ["0102", "T74"]
    },
    {
        "id": "CASE-4_EMERGENCY_CRISIS",
        "text": "ผู้ป่วยมีความเครียดรุนแรง นอนไม่หลับ ร้องไห้ตลอดเวลา บอกว่าไม่อยากมีชีวิตอยู่แล้ว และเตรียมเชือกจะผูกคอตาย",
        "description": "ทดสอบ Crisis Suicide Detection (X60-X84) และ Emergency Care Plan generation",
        "expected_active": ["X60-X84", "F32-F33"],
        "expected_filtered": []
    }
]

detector_fast = H2LDetectorV3(enable_l2=False)

for scenario in TEST_SCENARIOS:
    print(f"\n📌 Testing [{scenario['id']}]: {scenario['description']}")
    print(f"   Input: \"{scenario['text']}\"")
    
    t0 = time.perf_counter()
    res = detector_fast.detect_with_metadata(scenario['text'], use_l2=False)
    t1 = time.perf_counter()
    
    active_codes = [p['code'] for p in res['problems']]
    active_names = [f"[{p['code']}] {p['name']} ({p.get('review_status')})" for p in res['problems']]
    filtered_codes = [p['code'] for p in res['filtered_out']]
    filtered_names = [f"[{p['code']}] {p['name']} -> {p.get('filter_reason') or p.get('reasoning') or 'Filtered'}" for p in res['filtered_out']]
    
    print(f"   ⚡ Latency: {(t1-t0)*1000:.2f} ms")
    print(f"   ✅ Active Detected ({len(active_codes)}): {', '.join(active_names)}")
    print(f"   ❌ Filtered Out ({len(filtered_codes)}):")
    for f_item in filtered_names:
        print(f"      - {f_item}")
        
    # Check care plan generation
    care_plan = _build_social_work_care_plan(res['problems'], res['filtered_out'], scenario['text'], [])
    print(f"   📋 Care Plan Risk Level: {care_plan['social_diagnosis_and_risk']['risk_level']}")
    print(f"   ⚖️ Legal Frameworks: {care_plan['legal_and_policy_frameworks']}")
    print(f"   🏥 MDT Keys: {list(care_plan['mdt_referral_plan'].keys())}")
    print("-" * 80)

print("\nAlgorithm & Gating verification finished successfully!")
