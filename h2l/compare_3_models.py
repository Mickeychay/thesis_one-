"""
3-Model Comparison for Thesis

Compare:
1. Llama 3.2 3B - Small, fast, general
2. Llama 3 8B - Medium, general (same size as Typhoon)
3. Typhoon 8B - Large, Thai-specific

Research Questions:
- Q1: Size impact (3B vs 8B)
- Q2: Domain-specific training (Llama 8B vs Typhoon 8B)
- Q3: Speed vs Accuracy trade-off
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
    print(f"Testing: {model_label}")
    print(f"Model: {model_name}")
    print(f"{'=' * 80}")

    # Create test file
    test_file = Path(f"/tmp/test_3way_{model_label.replace(' ', '_').lower()}.json")
    output_file = Path(f"/tmp/output_3way_{model_label.replace(' ', '_').lower()}.jsonl")

    test_data = {
        "metadata": {"source": f"test_{model_label}"},
        "cases": TEST_CASES
    }

    with open(test_file, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False)

    # Create pipeline with specific model
    ROOT = Path(__file__).parent.parent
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
    print(f"\n🚀 Running...")
    start_time = time.time()

    try:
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

        print(f"\n✅ Completed!")
        print(f"   Total time: {total_time:.2f}s")
        print(f"   L2 validations: {stats['l2_triggered']}")
        print(f"   Avg per validation: {avg_time:.2f}s")
        print(f"   Accuracy: {accuracy:.1f}% ({correct}/{total})")

        return {
            'model': model_label,
            'model_name': model_name,
            'success': True,
            'total_time': total_time,
            'l2_count': stats['l2_triggered'],
            'avg_time': avg_time,
            'accuracy': accuracy,
            'correct': correct,
            'total': total,
            'results': results
        }

    except Exception as e:
        print(f"\n❌ Failed: {e}")
        return {
            'model': model_label,
            'model_name': model_name,
            'success': False,
            'error': str(e)
        }


def main():
    print("=" * 80)
    print("3-Model Comparison for Thesis")
    print("=" * 80)

    models = [
        ("llama3.2:3b", "Llama 3.2 3B", "2.0 GB"),
        ("llama3:latest", "Llama 3 8B", "4.7 GB"),
        ("scb10x/llama3.1-typhoon2-8b-instruct", "Typhoon 8B", "4.9 GB")
    ]

    print("\nModels to compare:")
    for i, (name, label, size) in enumerate(models, 1):
        print(f"  {i}. {label} ({size})")

    print("\n" + "=" * 80)

    all_results = []

    for model_name, model_label, model_size in models:
        result = test_with_model(model_name, model_label)
        result['size'] = model_size
        all_results.append(result)

    # Filter successful results
    successful = [r for r in all_results if r.get('success')]

    if not successful:
        print("\n❌ No successful tests!")
        return

    # Comparison Table
    print("\n" + "=" * 80)
    print("COMPARISON TABLE")
    print("=" * 80)

    print(f"\n{'Model':<20} {'Size':<10} {'Speed':<10} {'Accuracy':<12} {'Status'}")
    print("-" * 80)

    for r in all_results:
        if r['success']:
            status = "✅"
            speed = f"{r['avg_time']:.2f}s"
            acc = f"{r['accuracy']:.1f}%"
        else:
            status = "❌ Failed"
            speed = "-"
            acc = "-"

        print(f"{r['model']:<20} {r['size']:<10} {speed:<10} {acc:<12} {status}")

    # Analysis
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)

    if len(successful) >= 2:
        # Sort by speed
        by_speed = sorted(successful, key=lambda x: x['avg_time'])
        # Sort by accuracy
        by_acc = sorted(successful, key=lambda x: x['accuracy'], reverse=True)

        print("\n🏆 Speed Ranking:")
        for i, r in enumerate(by_speed, 1):
            print(f"  {i}. {r['model']}: {r['avg_time']:.2f}s/validation")

        print("\n🎯 Accuracy Ranking:")
        for i, r in enumerate(by_acc, 1):
            print(f"  {i}. {r['model']}: {r['accuracy']:.1f}%")

        # Research Questions
        print("\n📊 Research Questions:")

        # Q1: Size vs Performance
        small = next((r for r in successful if '3B' in r['model']), None)
        large_general = next((r for r in successful if 'Llama 3 8B' in r['model']), None)
        large_thai = next((r for r in successful if 'Typhoon' in r['model']), None)

        if small and large_general:
            acc_gain = large_general['accuracy'] - small['accuracy']
            speed_loss = (large_general['avg_time'] - small['avg_time']) / small['avg_time'] * 100
            print(f"\n  Q1: Does model size help?")
            print(f"      3B → 8B: +{acc_gain:+.1f}% accuracy, +{speed_loss:.1f}% slower")
            if acc_gain > 10:
                print(f"      ✅ Yes, 8B is {acc_gain:.0f}% more accurate")
            else:
                print(f"      ⚠️ Marginal improvement only")

        if large_general and large_thai:
            acc_diff = large_thai['accuracy'] - large_general['accuracy']
            speed_diff = (large_thai['avg_time'] - large_general['avg_time']) / large_general['avg_time'] * 100
            print(f"\n  Q2: Does Thai-specific training help?")
            print(f"      Llama 8B → Typhoon 8B: {acc_diff:+.1f}% accuracy, {speed_diff:+.1f}% speed")
            if acc_diff > 20:
                print(f"      ✅ YES! Thai training gives +{acc_diff:.0f}% accuracy")
            elif acc_diff > 10:
                print(f"      ✅ Yes, moderate improvement")
            else:
                print(f"      ⚠️ Similar performance")

        # Best choice
        print(f"\n💡 Recommendation:")
        best_acc = by_acc[0]
        fastest = by_speed[0]

        if best_acc['model'] == fastest['model']:
            print(f"   🏆 {best_acc['model']}")
            print(f"   Reason: Best accuracy AND fastest")
        else:
            print(f"   Accuracy Priority: {best_acc['model']} ({best_acc['accuracy']:.1f}%)")
            print(f"   Speed Priority: {fastest['model']} ({fastest['avg_time']:.2f}s)")

    print("\n" + "=" * 80)
    print("✅ 3-Model Comparison Complete!")
    print("=" * 80)


if __name__ == '__main__':
    main()
