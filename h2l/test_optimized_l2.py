"""
Test Optimized L2 with Updated Prompt and Settings

Tests the improved L2 with:
- Shorter, clearer prompt
- Lower temperature (0.05)
- Fewer tokens (100)
- More workers (6)
"""

import json
import time
from pathlib import Path
from optimized_pipeline import create_optimized_pipeline

# Same test cases as before
TEST_CASES = [
    {
        "case_id": "test_001",
        "case_description": "เด็กหญิง อายุ 9 ขวบ อาศัยอยู่กับบิดา มารดา และพี่ชาย บิดาติดสุรา ดื่มทุกวัน เมื่อดื่มแล้วจะมีอาการก้าวร้าว",
        "expected": "VALID - family alcohol problem"
    },
    {
        "case_id": "test_002",
        "case_description": "ไม่เคยคิดฆ่าตัวตาย ไม่มีปัญหาสุขภาพจิต แต่มีปัญหาค่ารักษาพยาบาล ต้องการความช่วยเหลือด้านการเงิน",
        "expected": "INVALID - negation"
    },
    {
        "case_id": "test_003",
        "case_description": "เคยมีปัญหาการเงิน เคยติดหนี้ แต่ตอนนี้หายแล้ว มีงานทำแล้ว รายได้เพียงพอ",
        "expected": "INVALID - past tense"
    },
    {
        "case_id": "test_004",
        "case_description": "สามีทำร้ายร่างกาย ตีบ่อยมาก เมื่อวานถูกตีจนมีรอยฟกช้ำ ลูกเห็นเหตุการณ์ด้วย",
        "expected": "VALID - domestic violence"
    },
    {
        "case_id": "test_005",
        "case_description": "รู้สึกเครียดมาก นอนไม่หลับ อยากตาย คิดจะฆ่าตัวตาย ไม่อยากมีชีวิตอยู่แล้ว",
        "expected": "VALID - suicidal ideation"
    }
]


def main():
    print("=" * 80)
    print("Testing Optimized L2 Settings")
    print("=" * 80)
    print("\nOptimizations:")
    print("  ✅ Shorter system prompt (clearer rules)")
    print("  ✅ Lower temperature (0.05 vs 0.1)")
    print("  ✅ Fewer tokens (100 vs 300)")
    print("  ✅ More workers (6 vs 4)")
    print("  ✅ Truncate long texts (200 chars)")
    print("=" * 80)

    # Create test file
    test_file = Path("/tmp/l2_optimized_test.json")
    output_file = Path("/tmp/l2_optimized_output.jsonl")

    test_data = {
        "metadata": {"source": "l2_optimized_test"},
        "cases": TEST_CASES
    }

    with open(test_file, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)

    # Test with optimized settings
    print("\n🚀 Running Optimized L2...")

    pipeline = create_optimized_pipeline(
        enable_l2=True,
        batch_size=32,
        l2_workers=6  # Increased workers
    )

    start_time = time.time()
    stats = pipeline.process_file(str(test_file), str(output_file))
    total_time = time.time() - start_time

    print(f"\n✅ Completed in {total_time:.2f}s")

    # Read results
    results = []
    with open(output_file, 'r', encoding='utf-8') as f:
        for line in f:
            results.append(json.loads(line))

    # Display results
    print("\n" + "=" * 80)
    print("Results")
    print("=" * 80)

    correct = 0
    total = 0

    for i, result in enumerate(results, 1):
        case = TEST_CASES[i-1]
        print(f"\n[{i}] {result['case_id']}")
        print(f"   Expected: {case['expected']}")
        print(f"   L1 detected: {len(result['l1_problems'])} problems")
        print(f"   L2 validated: {len(result['l2_validated'])} problems")

        if result['l2_validated']:
            for v in result['l2_validated']:
                status = "✅ VALID" if v['is_valid'] else "❌ INVALID"
                print(f"      {status} - {v['problem_code']}: {v['reasoning']}")

                # Check correctness
                if case['expected'].startswith('VALID') and v['is_valid']:
                    correct += 1
                elif case['expected'].startswith('INVALID') and not v['is_valid']:
                    correct += 1
                total += 1

    # Performance summary
    print("\n" + "=" * 80)
    print("Performance Summary")
    print("=" * 80)
    print(f"Total time: {total_time:.2f}s")
    print(f"L2 validations: {stats['l2_triggered']}")
    print(f"Avg per validation: {total_time/stats['l2_triggered']:.2f}s")
    print(f"Accuracy: {correct}/{total} ({correct/total*100:.1f}%)" if total > 0 else "")

    # Compare with previous
    print("\n📊 Comparison with Previous:")
    print(f"   Previous: ~2.3s per validation")
    print(f"   Current: {total_time/stats['l2_triggered']:.2f}s per validation")
    improvement = (2.3 - total_time/stats['l2_triggered']) / 2.3 * 100
    print(f"   Improvement: {improvement:.1f}%")

    print("\n" + "=" * 80)
    print("✅ Optimization Test Complete!")
    print("=" * 80)


if __name__ == '__main__':
    main()
