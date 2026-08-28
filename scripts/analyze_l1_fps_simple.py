#!/usr/bin/env python3
"""
Analyze False Positive patterns in L1 detector output.
Simple keyword-based approach to work around detector syntax issues.
"""

import json
import random
import re
from pathlib import Path
from collections import defaultdict

# Project root
project_root = Path(__file__).parent.parent

def load_test_cases():
    """Load test split from expanded ground truth."""
    data_path = project_root / 'data' / 'expanded_ground_truth.json'
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    test_cases = [case for case in data['cases'] if case.get('split') == 'test']
    print(f"Loaded {len(test_cases)} test cases")
    return test_cases

def load_taxonomy():
    """Load taxonomy for L1 keywords."""
    tax_path = project_root / 'data' / 'problem_codes.json'
    with open(tax_path, 'r', encoding='utf-8') as f:
        taxonomy = json.load(f)
    print(f"Loaded taxonomy with {len(taxonomy)} codes")
    return taxonomy

def extract_gold_l1_codes(case):
    """Extract gold standard L1 codes (4-digit codes) from expected_diagnosis."""
    expected_diag = case.get('expected_diagnosis', {})
    if not expected_diag:
        return set()

    problem_list = expected_diag.get('problem_list', [])
    gold_codes = set()
    for problem in problem_list:
        code = problem.get('code', '')
        # L1 codes are 4-digit numeric strings
        if code.isdigit() and len(code) == 4:
            gold_codes.add(code)
    return gold_codes

def simple_keyword_detect(text, taxonomy):
    """Simple keyword-based detection (mimics L1)."""
    text_lower = text.lower()
    detected = set()

    for code, info in taxonomy.items():
        # Only check 4-digit codes (L1 codes)
        if not (code.isdigit() and len(code) == 4):
            continue

        keywords = info.get('keywords', [])
        for kw in keywords:
            if kw and kw.lower() in text_lower:
                detected.add(code)
                break

    return detected

def main():
    print("="*80)
    print("L1 False Positive Analysis (Simple Keyword-Based)")
    print("="*80)

    # Load data
    test_cases = load_test_cases()
    taxonomy = load_taxonomy()

    # Collect all false positives
    all_fps = []

    print("\nRunning simple L1 detection on test cases...")
    for i, case in enumerate(test_cases):
        case_id = case.get('case_id', f'case_{i}')
        case_text = case.get('case_description', '')
        gold_codes = extract_gold_l1_codes(case)

        # Run simple keyword detection
        detected_codes = simple_keyword_detect(case_text, taxonomy)

        # Identify false positives
        fps = detected_codes - gold_codes

        if fps:
            for fp_code in fps:
                code_info = taxonomy.get(fp_code, {})
                fp_name = code_info.get('name', fp_code)
                keywords = code_info.get('keywords', [])

                # Find which keywords matched
                text_lower = case_text.lower()
                matched_kws = [kw for kw in keywords if kw and kw.lower() in text_lower]

                all_fps.append({
                    'case_id': case_id,
                    'fp_code': fp_code,
                    'fp_name': fp_name,
                    'case_text': case_text,
                    'gold_codes': sorted(gold_codes),
                    'detected_codes': sorted(detected_codes),
                    'matched_keywords': matched_kws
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
        print(f"FP Code: {fp['fp_code']} - {fp['fp_name']}")
        print(f"Matched Keywords: {fp['matched_keywords']}")
        print(f"Gold Codes: {fp['gold_codes']}")
        print(f"All Detected: {fp['detected_codes']}")
        print(f"\nCase Text:")
        print(fp['case_text'])
        print("\n" + "-"*80)

    # Save to JSON for further analysis
    output_path = project_root / 'evaluation_results' / 'l1_fp_sample.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(sampled_fps, f, ensure_ascii=False, indent=2)

    print(f"\nSaved sampled FPs to: {output_path}")

    # Show distribution by code
    fp_by_code = defaultdict(int)
    for fp in all_fps:
        fp_by_code[fp['fp_code']] += 1

    print(f"\nTop 10 most frequent FP codes:")
    for code, count in sorted(fp_by_code.items(), key=lambda x: -x[1])[:10]:
        code_name = taxonomy.get(code, {}).get('name', code)
        print(f"  {code} ({code_name}): {count} FPs")

if __name__ == '__main__':
    random.seed(42)  # For reproducibility
    main()
