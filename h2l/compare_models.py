"""
Compare 3 Models: Speed vs Accuracy

Tests:
1. Typhoon 8B (current) - slow but accurate
2. Typhoon Gemma 4B - medium speed
3. Llama 3.2 3B - fast but may be less accurate
"""

import json
import time
import requests
from pathlib import Path

# Test case
TEST_CASE = {
    "text": "เด็กหญิง อายุ 9 ขวบ อาศัยอยู่กับบิดา มารดา และพี่ชาย บิดาติดสุรา ดื่มทุกวัน เมื่อดื่มแล้วจะมีอาการก้าวร้าว",
    "problem_code": "1601",
    "problem_name": "ปัญหาการใช้สุราของบุคคลในครอบครัว",
    "expected": "VALID"
}

MODELS = [
    "scb10x/llama3.1-typhoon2-8b-instruct",
    "scb10x/typhoon2.1-gemma3-4b",
    "llama3.2:3b"
]

SYSTEM_PROMPT = """คุณเป็นผู้เชี่ยวชาญสังคมสงเคราะห์ ตรวจสอบว่าปัญหามีจริงในข้อความ

กฎ:
1. **Negation**: มี "ไม่/ไม่เคย/ไม่มี" → false
2. **Past**: มี "เคย/แล้ว/หายแล้ว" → false
3. **Family**: ปัญหาคนในครอบครัว → true (กระทบผู้รับบริการ)

ตอบ JSON: {"is_valid": true/false, "reasoning": "สั้นๆ"}"""


def test_model(model_name: str, text: str, problem_code: str, problem_name: str) -> dict:
    """Test a single model."""

    user_prompt = f"""ข้อความ: "{text}"

ปัญหา: {problem_code} - {problem_name}

มีจริงหรือไม่?"""

    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_prompt}"

    payload = {
        "model": model_name,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.05,
            "num_predict": 100
        }
    }

    start = time.time()

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=60
        )

        elapsed = time.time() - start

        if response.status_code == 200:
            result = response.json()
            answer = result.get('response', '').strip()

            # Parse JSON
            try:
                if '{' in answer and '}' in answer:
                    json_start = answer.index('{')
                    json_end = answer.rindex('}') + 1
                    json_str = answer[json_start:json_end]
                    parsed = json.loads(json_str)

                    return {
                        'model': model_name,
                        'success': True,
                        'time': elapsed,
                        'is_valid': parsed.get('is_valid', False),
                        'reasoning': parsed.get('reasoning', ''),
                        'raw_answer': answer
                    }
                else:
                    return {
                        'model': model_name,
                        'success': False,
                        'time': elapsed,
                        'error': 'No JSON in response',
                        'raw_answer': answer
                    }
            except json.JSONDecodeError:
                return {
                    'model': model_name,
                    'success': False,
                    'time': elapsed,
                    'error': 'Invalid JSON',
                    'raw_answer': answer
                }
        else:
            return {
                'model': model_name,
                'success': False,
                'time': time.time() - start,
                'error': f'HTTP {response.status_code}'
            }

    except Exception as e:
        return {
            'model': model_name,
            'success': False,
            'time': time.time() - start,
            'error': str(e)
        }


def main():
    print("=" * 80)
    print("Model Comparison: Speed vs Accuracy")
    print("=" * 80)
    print(f"\nTest Case:")
    print(f"  Text: {TEST_CASE['text'][:80]}...")
    print(f"  Problem: {TEST_CASE['problem_code']} - {TEST_CASE['problem_name']}")
    print(f"  Expected: {TEST_CASE['expected']}")
    print("\n" + "=" * 80)

    results = []

    for i, model in enumerate(MODELS, 1):
        print(f"\n[{i}/{len(MODELS)}] Testing {model}...")

        result = test_model(
            model,
            TEST_CASE['text'],
            TEST_CASE['problem_code'],
            TEST_CASE['problem_name']
        )

        results.append(result)

        if result['success']:
            status = "✅ VALID" if result['is_valid'] else "❌ INVALID"
            correct = "✅" if (result['is_valid'] and TEST_CASE['expected'] == 'VALID') else "❌"

            print(f"  Time: {result['time']:.2f}s")
            print(f"  Result: {status}")
            print(f"  Reasoning: {result['reasoning']}")
            print(f"  Correct: {correct}")
        else:
            print(f"  ❌ Failed: {result.get('error', 'Unknown')}")
            if 'raw_answer' in result:
                print(f"  Raw: {result['raw_answer'][:100]}")

    # Summary
    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)

    successful = [r for r in results if r['success']]

    if successful:
        # Sort by speed
        by_speed = sorted(successful, key=lambda x: x['time'])

        print("\n🏆 Ranking by Speed:")
        for i, r in enumerate(by_speed, 1):
            model_name = r['model'].split('/')[-1] if '/' in r['model'] else r['model']
            correct = "✅" if (r['is_valid'] and TEST_CASE['expected'] == 'VALID') else "❌"
            print(f"  {i}. {model_name}")
            print(f"     Time: {r['time']:.2f}s")
            print(f"     Accuracy: {correct}")

        # Best balance
        print("\n💡 Recommendation:")
        fastest = by_speed[0]
        fastest_name = fastest['model'].split('/')[-1] if '/' in fastest['model'] else fastest['model']

        if fastest['is_valid'] == (TEST_CASE['expected'] == 'VALID'):
            print(f"  Use {fastest_name}")
            print(f"  Reason: Fastest ({fastest['time']:.2f}s) and accurate")
        else:
            # Find fastest accurate one
            accurate = [r for r in by_speed if r['is_valid'] == (TEST_CASE['expected'] == 'VALID')]
            if accurate:
                best = accurate[0]
                best_name = best['model'].split('/')[-1] if '/' in best['model'] else best['model']
                print(f"  Use {best_name}")
                print(f"  Reason: Fastest accurate model ({best['time']:.2f}s)")
            else:
                print(f"  None accurate - stick with current model")

    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
