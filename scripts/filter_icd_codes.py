#!/usr/bin/env python3
"""
Filter ICD codes from detection results.

Removes codes starting with F, T, L, Z (ICD-10 codes) and keeps only
social problem codes matching pattern 01XX-17XX.

Usage:
    python scripts/filter_icd_codes.py <input_json> [output_json]

Examples:
    python scripts/filter_icd_codes.py ablation_results/detection_cache_v2.json
    python scripts/filter_icd_codes.py input.json output_filtered.json
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


def is_social_code(code: str) -> bool:
    """Check if code is a valid social problem code (01XX-17XX)."""
    if not code or len(code) != 4:
        return False

    # Must start with digit
    if not code[0].isdigit():
        return False

    # Must be in range 0100-1799
    try:
        code_num = int(code)
        return 100 <= code_num <= 1799
    except ValueError:
        return False


def is_icd_code(code: str) -> bool:
    """Check if code is an ICD-10 code (starts with letter)."""
    if not code:
        return False
    return code[0] in ('F', 'T', 'L', 'Z', 'Y', 'X')


def filter_detected_problems(problems: List[Dict[str, Any]]) -> tuple[List[Dict[str, Any]], int, int]:
    """
    Filter detected problems to keep only social codes.

    Returns:
        (filtered_problems, social_count, icd_count)
    """
    filtered = []
    social_count = 0
    icd_count = 0

    for problem in problems:
        code = problem.get('code', '')

        if is_icd_code(code):
            icd_count += 1
        elif is_social_code(code):
            filtered.append(problem)
            social_count += 1
        else:
            # Keep other codes (might be edge cases)
            filtered.append(problem)

    return filtered, social_count, icd_count


def filter_detection_cache(data: Dict[str, Any]) -> tuple[Dict[str, Any], Dict[str, int]]:
    """
    Filter detection cache to remove ICD codes.

    Returns:
        (filtered_data, statistics)
    """
    filtered_data = {
        'metadata': data.get('metadata', ),
        'per_case': {}
    }

    # Add filtering metadata
    filtered_data['metadata']['filtered_at'] = datetime.now().isoformat()
    filtered_data['metadata']['filter_applied'] = 'remove_icd_codes'

    total_social = 0
    total_icd = 0
    cases_affected = 0

    for model_key, cases in data.get('per_case', {}).items():
        filtered_cases = []

        for case in cases:
            original_count = len(case.get('detected_problems', []))

            filtered_problems, social_count, icd_count = filter_detected_problems(
                case.get('detected_problems', [])
            )

            filtered_case = case.copy()
            filtered_case['detected_problems'] = filtered_problems
            filtered_cases.append(filtered_case)

            total_social += social_count
            total_icd += icd_count

            if icd_count > 0:
                cases_affected += 1

        filtered_data['per_case'][model_key] = filtered_cases

    statistics = {
        'total_social_codes': total_social,
        'total_icd_codes_removed': total_icd,
        'cases_affected': cases_affected,
        'total_cases': filtered_data['metadata'].get('test_cases', 0)
    }

    return filtered_data, statistics


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    input_path = Path(sys.argv[1])

    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)

    # Determine output path
    if len(sys.argv) >= 3:
        output_path = Path(sys.argv[2])
    else:
        # Default: add _filtered suffix
        output_path = input_path.parent / f"{input_path.stem}_filtered{input_path.suffix}"

    print(f"Reading: {input_path}")

    with open(input_path) as f:
        data = json.load(f)

    print("Filtering ICD codes...")
    filtered_data, stats = filter_detection_cache(data)

    print(f"Writing: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(filtered_data, f, ensure_ascii=False, indent=2)

    # Print statistics
    print("\n" + "="*60)
    print("FILTERING STATISTICS")
    print("="*60)
    print(f"Total cases:              {stats['total_cases']}")
    print(f"Cases affected:           {stats['cases_affected']}")
    print(f"Social codes kept:        {stats['total_social_codes']}")
    print(f"ICD codes removed:        {stats['total_icd_codes_removed']}")

    if stats['total_social_codes'] + stats['total_icd_codes_removed'] > 0:
        removal_rate = 100 * stats['total_icd_codes_removed'] / (
            stats['total_social_codes'] + stats['total_icd_codes_removed']
        )
        print(f"Removal rate:             {removal_rate:.1f}%")

    print("="*60)
    print(f"\n✅ Filtered results saved to: {output_path}")

    return stats


if __name__ == '__main__':
    main()
