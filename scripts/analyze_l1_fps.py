#!/usr/bin/env python3
"""
Analyze False Positive patterns in L1 detector output.
"""

import json
import random
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from h2l.detector import L1Detector

def load_test_cases():
    """Load test split from expanded ground truth."""
    data_path = project_root / 'data' / 'expanded_ground_truth.json'
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    test_cases = [case for case in data['cases'] if case.get('split') == 'test']
    print(f"Loaded {len(test_cases)} test cases")
    return test_cases

def extract_gold_codes(case):
    """Extract gold standard L1 codes from expected_diagnosis."""
    problem_list = case.get('expected_diagnosis', {}).get('problem_list', [])
    # L1 codes are 4-digit ICPC codes like "0201", "0301"
    gold_codes = set()
    for problem in problem_list:
        code = problem.get('code', '')
        # L1 codes are 4-digit numeric strings
        if code.isdigit() and len(code) == 4:
            gold_codes.add(code)
    return gold_codes

def run_l1_detector(text):
    """Run L1 detector on text and return detected codes."""
    detector = L1Detector()
    result = detector.detect(text)
    detected_codes = set(result.get('detected_codes', []))
    return detected_codes

def classify_fp_root_cause(case_text, fp_code, gold_codes):
    """
    Manually classify the root cause of a false positive.
    This requires reading the case text and understanding why the code was detected.

    Categories:
    - negation: keyword present but negated
    - third_person: problem belongs to family member, not client
    - weak_evidence: single keyword match without supporting context
    - past_resolved: problem existed in past but resolved now
    - ambiguous_keyword: keyword too generic or out of context
    - wrong_granularity: parent+child codes both detected (redundancy)
    - other: doesn't fit above categories
    """
    # For now, return placeholder - will need manual review
    return {
        'fp_code': fp_code,
        'case_text': case_text,
        'gold_codes': list(gold_codes),
        'root_cause': None,  # To be manually classified
        'explanation': None,
        'matched_keywords': []
    }

def main():
    print("="*80)
    print("L1 False Positive Analysis")
    print("="*80)

    # Load test cases
    test_cases = load_test_cases()

    # Collect all false positives
    all_fps = []

    print("\nRunning L1 detector on test cases...")
    for i, case in enumerate(test_cases):
        case_id = case.get('case_id', f'case_{i}')
        case_text = case.get('case_description', '')
        gold_codes = extract_gold_codes(case)

        # Run L1 detector
        detected_codes = run_l1_detector(case_text)

        # Identify false positives
        fps = detected_codes - gold_codes

        if fps:
            for fp_code in fps:
                all_fps.append({
                    'case_id': case_id,
                    'fp_code': fp_code,
                    'case_text': case_text,
                    'gold_codes': gold_codes,
                    'detected_codes': detected_codes
                })

        if (i + 1) % 20 == 0:
            print(f"  Processed {i + 1}/{len(test_cases)} cases...")

    print(f"\nTotal false positives found: {len(all_fps)}")

    # Sample 20 FPs randomly
    if len(all_fps) > 20:
        sampled_fps = random.sample(all_fps, 20)
        print(f"Randomly sampled 20 FPs for analysis")
    else:
        sampled_fps = all_fps
        print(f"Using all {len(all_fps)} FPs (less than 20)")

    # Output sampled FPs for manual classification
    print("\n" + "="*80)
    print("SAMPLED FALSE POSITIVES FOR MANUAL CLASSIFICATION")
    print("="*80)

    for i, fp in enumerate(sampled_fps, 1):
        print(f"\n--- FP #{i} ---")
        print(f"Case ID: {fp['case_id']}")
        print(f"FP Code: {fp['fp_code']}")
        print(f"Gold Codes: {sorted(fp['gold_codes'])}")
        print(f"All Detected: {sorted(fp['detected_codes'])}")
        print(f"\nCase Text:")
        print(fp['case_text'])
        print("\n" + "-"*80)

    # Save to JSON for further analysis
    output_path = project_root / 'evaluation_results' / 'l1_fp_sample.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(sampled_fps, f, ensure_ascii=False, indent=2)

    print(f"\nSaved sampled FPs to: {output_path}")
    print("\nNext step: Manually classify each FP's root cause")

if __name__ == '__main__':
    random.seed(42)  # For reproducibility
    main()
