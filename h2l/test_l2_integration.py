"""
Test L2 Integration with Typhoon LLM

Tests the complete L1 + L2 pipeline with real Typhoon model.
"""

import json
import time
from pathlib import Path
from optimized_pipeline import create_optimized_pipeline

# Test cases
TEST_CASES = [
    {
        "case_id": "test_001",
        "case_description": "เด็กหญิง อายุ 9 ขวบ อาศัยอยู่กับบิดา มารดา และพี่ชาย บิดาติดสุรา ดื่มทุกวัน เมื่อดื่มแล้วจะมีอาการก้าวร้าว",
        "expected_problems": ["1601"],
        "note": "Should detect family alcohol problem - VALID"
    },
    {
        "case_id": "test_002",
        "case_description": "ไม่เคยคิดฆ่าตัวตาย ไม่มีปัญหาสุขภาพจิต แต่มีปัญหาค่ารักษาพยาบาล ต้องการความช่วยเหลือด้านการเงิน",
        "expected_problems": [],
        "note": "Has negation - should be INVALID"
    },
    {
        "case_id": "test_003",
        "case_description": "เคยมีปัญหาการเงิน เคยติดหนี้ แต่ตอนนี้หายแล้ว มีงานทำแล้ว รายได้เพียงพอ",
        "expected_problems": [],
        "note": "Past problem - should be INVALID"
    },
    {
        "case_id": "test_004",
        "case_description": "สามีทำร้ายร่างกาย ตีบ่อยมาก เมื่อวานถูกตีจนมีรอยฟกช้ำ ลูกเห็นเหตุการณ์ด้วย",
        "expected_problems": ["0102"],
        "note": "Domestic violence - VALID, high severity"
    },
    {
        "case_id": "test_005",
        "case_description": "รู้สึกเครียดมาก นอนไม่หลับ อยากตาย คิดจะฆ่าตัวตาย ไม่อยากมีชีวิตอยู่แล้ว",
        "expected_problems": ["X60-X84"],
        "note": "Suicidal ideation - VALID, critical severity"
    }
]


def main():
    print("=" * 80)
    print("L2 Integration Test with Typhoon LLM")
    print("=" * 80)

    # Create temporary test file
    test_file = Path("/tmp/l2_test_input.json")
    output_file = Path("/tmp/l2_test_output.jsonl")

    test_data = {
        "metadata": {
            "source": "l2_integration_test",
            "total_cases": len(TEST_CASES)
        },
        "cases": TEST_CASES
    }

    with open(test_file, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Created test file: {test_file}")
    print(f"   Cases: {len(TEST_CASES)}")

    # Test L1 only first
    print("\n" + "=" * 80)
    print("1. Testing L1 Only (No LLM)")
    print("=" * 80)

    pipeline_l1 = create_optimized_pipeline(enable_l2=False)

    start_time = time.time()
    stats_l1 = pipeline_l1.process_file(
        str(test_file),
        str(output_file.with_suffix('.l1.jsonl'))
    )
    l1_time = time.time() - start_time

    print(f"\n✅ L1 completed in {l1_time:.2f}s")
    print(f"   Throughput: {stats_l1['throughput']:.2f} cases/sec")

    # Read L1 results
    l1_results = []
    with open(output_file.with_suffix('.l1.jsonl'), 'r', encoding='utf-8') as f:
        for line in f:
            l1_results.append(json.loads(line))

    print(f"\n📊 L1 Results:")
    for i, result in enumerate(l1_results, 1):
        print(f"\n[{i}] {result['case_id']}")
        print(f"   Total detected: {len(result['l1_problems'])}")
        print(f"   High confidence: {len(result['l1_high_confidence'])}")
        print(f"   Needs validation: {len(result['l1_needs_validation'])}")

    # Test L1 + L2
    print("\n" + "=" * 80)
    print("2. Testing L1 + L2 (With Typhoon LLM)")
    print("=" * 80)

    pipeline_l2 = create_optimized_pipeline(
        enable_l2=True,
        l2_workers=2  # Use 2 workers to avoid overloading
    )

    start_time = time.time()
    stats_l2 = pipeline_l2.process_file(
        str(test_file),
        str(output_file.with_suffix('.l2.jsonl'))
    )
    l2_time = time.time() - start_time

    print(f"\n✅ L1+L2 completed in {l2_time:.2f}s")
    print(f"   Throughput: {stats_l2['throughput']:.2f} cases/sec")
    print(f"   L2 triggered: {stats_l2['l2_triggered']} times")

    # Read L2 results
    l2_results = []
    with open(output_file.with_suffix('.l2.jsonl'), 'r', encoding='utf-8') as f:
        for line in f:
            l2_results.append(json.loads(line))

    print(f"\n📊 L2 Results:")
    for i, result in enumerate(l2_results, 1):
        case = TEST_CASES[i-1]
        print(f"\n[{i}] {result['case_id']}")
        print(f"   Note: {case['note']}")
        print(f"   L1 detected: {len(result['l1_problems'])}")
        print(f"   L2 validated: {len(result['l2_validated'])}")

        if result['l2_validated']:
            for v in result['l2_validated']:
                status = "✅ VALID" if v['is_valid'] else "❌ INVALID"
                print(f"      {status} - {v['problem_code']}: {v['reasoning']}")

    # Comparison
    print("\n" + "=" * 80)
    print("3. Comparison: L1 vs L1+L2")
    print("=" * 80)

    print(f"\n⏱️ Performance:")
    print(f"   L1 only: {l1_time:.2f}s")
    print(f"   L1+L2: {l2_time:.2f}s")
    print(f"   L2 overhead: {l2_time - l1_time:.2f}s ({(l2_time/l1_time - 1)*100:.1f}%)")

    print(f"\n📊 Detection Summary:")
    l1_total = sum(len(r['l1_problems']) for r in l1_results)
    l2_valid = sum(len([v for v in r['l2_validated'] if v.get('is_valid')]) for r in l2_results)

    print(f"   L1 detected: {l1_total} problems")
    print(f"   L2 validated: {l2_valid} problems")
    print(f"   Filtered out: {l1_total - l2_valid} problems ({(1-l2_valid/l1_total)*100:.1f}%)")

    print(f"\n📁 Output Files:")
    print(f"   L1 only: {output_file.with_suffix('.l1.jsonl')}")
    print(f"   L1+L2: {output_file.with_suffix('.l2.jsonl')}")

    print("\n" + "=" * 80)
    print("✅ Test Complete!")
    print("=" * 80)


if __name__ == '__main__':
    main()
