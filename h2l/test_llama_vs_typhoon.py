"""
Test Llama 3.2 3B with All Test Cases

Compare Llama 3.2 3B vs Typhoon 8B on all 5 test cases.
"""

import json
import time
from pathlib import Path
from optimized_pipeline import OptimizedL1Detector, OptimizedL2Detector, OptimizedDetectionPipeline

# Test cases
TEST_CASES = [
    {
        "case_id": "test_001",
        "case_description": "เด็กหญิง อายุ 9 ขวบ อาศัยอยู่กับบิดา มารดา และพี่ชาย บิดาติดสุรา ดื่มทุกวัน เมื่อดื่มแล้วจะมีอาการก้าวร้าว",
        "expected": "VALID"
    },
    {
        "case_id": "test_002",
        "case_description": "ไม่เคยคิดฆ่าตัวตาย ไม่มีปัญหาสุขภาพจิต แต่มีปัญหาค่ารักษาพยาบาล ต้องการความช่วยเหลือด้านการเงิน",
        "expected": "INVALID (negation)"
    },
    {
        "case_id": "test_003",
        "case_description": "เคยมีปัญหาการเงิน เคยติดหนี้ แต่ตอนนี้หายแล้ว มีงานทำแล้ว รายได้เพียงพอ",
        "expected": "INVALID (past)"
    },
    {
        "case_id": "test_004",
        "case_description": "สามีทำร้ายร่างกาย ตีบ่อยมาก เมื่อวานถูกตีจนมีรอยฟกช้ำ ลูกเห็นเหตุการณ์ด้วย",
        "expected": "VALID"
    },
    {
        "case_id": "test_005",
        "case_description": "รู้สึกเครียดมาก นอนไม่หลับ อยากตาย คิดจะฆ่าตัวตาย ไม่อยากมีชีวิตอยู่แล้ว",
        "expected": "VALID"
    }
]


def test_with_model(model_name: str, model_label: str):
    """Test pipeline with specific model."""

    print(f"\n{'=' * 80}")
    print(f"Testing with {model_label}")
    print(f"Model: {model_name}")
    print(f"{'=' * 80}")

    # Create test file
    test_file = Path(f"/tmp/test_{model_label.replace(' ', '_').lower()}.json")
    output_file = Path(f"/tmp/output_{model_label.replace(' ', '_').lower()}.jsonl")

    test_data = {
        "metadata": {"source": f"test_{model_label}"},
        "cases": TEST_CASES
    }

    with open(test_file, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False)

    # Create pipeline with specific model
    from pathlib import Path as P
    ROOT = P(__file__).parent.parent
    taxonomy_path = str(ROOT / 'data' / 'problem_codes.json')

    l1_detector = OptimizedL1Detector(taxonomy_path)
    l2_detector = OptimizedL2Detector(model_name=model_name, max_workers=6)

    pipeline = OptimizedDetectionPipeline(
        taxonomy_path=taxonomy_path,
        batch_size=32,
        l2_workers=6,
        enable_l2=True
    )
    pipeline.l2_detector = l2_detector

    # Run
    start_time = time.time()
    stats = pipeline.process_file(str(test_file), str(output_file))
    total_time = time.time() - start_time

    # Read results
    results = []
    with open(output_file, 'r', encoding='utf-8') as f:
        for line in f:
            results.append(json.loads(line))

    # Calculate accuracy
    correct = 0
    total = 0

    for i, result in enumerate(results):
        case = TEST_CASES[i]
        expected_valid = "VALID" in case['expected']

        for v in result.get('l2_validated', []):
            total += 1
            if (v['is_valid'] and expected_valid) or (not v['is_valid'] and not expected_valid):
                correct += 1

    accuracy = (correct / total * 100) if total > 0 else 0
    avg_time = total_time / stats['l2_triggered'] if stats['l2_triggered'] > 0 else 0

    return {
        'model': model_label,
        'total_time': total_time,
        'l2_count': stats['l2_triggered'],
        'avg_time': avg_time,
        'accuracy': accuracy,
        'correct': correct,
        'total': total,
        'results': results
    }


def main():
    print("=" * 80)
    print("Full Test: Llama 3.2 3B vs Typhoon 8B")
    print("=" * 80)

    models = [
        ("llama3.2:3b", "Llama 3.2 3B"),
        ("scb10x/llama3.1-typhoon2-8b-instruct", "Typhoon 8B")
    ]

    all_results = []

    for model_name, model_label in models:
        result = test_with_model(model_name, model_label)
        all_results.append(result)

        print(f"\n✅ Completed:")
        print(f"   Total time: {result['total_time']:.2f}s")
        print(f"   L2 validations: {result['l2_count']}")
        print(f"   Avg per validation: {result['avg_time']:.2f}s")
        print(f"   Accuracy: {result['accuracy']:.1f}% ({result['correct']}/{result['total']})")

    # Comparison
    print("\n" + "=" * 80)
    print("Comparison")
    print("=" * 80)

    llama = all_results[0]
    typhoon = all_results[1]

    print(f"\n⏱️ Speed:")
    print(f"   Llama 3.2: {llama['avg_time']:.2f}s per validation")
    print(f"   Typhoon 8B: {typhoon['avg_time']:.2f}s per validation")
    speedup = (typhoon['avg_time'] - llama['avg_time']) / typhoon['avg_time'] * 100
    print(f"   Improvement: {speedup:.1f}% faster")

    print(f"\n🎯 Accuracy:")
    print(f"   Llama 3.2: {llama['accuracy']:.1f}%")
    print(f"   Typhoon 8B: {typhoon['accuracy']:.1f}%")
    acc_diff = llama['accuracy'] - typhoon['accuracy']
    print(f"   Difference: {acc_diff:+.1f}%")

    print(f"\n💡 Recommendation:")
    if speedup > 10 and acc_diff >= -5:  # >10% faster and not much worse
        print(f"   ✅ Use Llama 3.2 3B")
        print(f"   Reason: {speedup:.0f}% faster with similar accuracy")
    elif acc_diff > 5:
        print(f"   ⚠️ Stick with Typhoon 8B")
        print(f"   Reason: {acc_diff:.0f}% more accurate")
    else:
        print(f"   ⚖️ Both acceptable - choose based on priority")
        print(f"   Speed priority → Llama 3.2")
        print(f"   Accuracy priority → Typhoon 8B")

    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
