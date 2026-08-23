#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Adversarial Test Case Generator
================================
สร้าง test cases จาก adversarial patterns อัตโนมัติ
และเพิ่มเข้า ground truth

Usage:
    python scripts/generate_adversarial_tests.py --pattern temporal --count 5
    python scripts/generate_adversarial_tests.py --all
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from h2l.adversarial_patterns import (
    TEMPORAL_PATTERNS,
    ACTOR_PATTERNS,
    NEGATION_PATTERNS,
    AMBIGUITY_PATTERNS
)


def load_ground_truth(path: str = "data/expanded_ground_truth.json") -> Dict:
    """Load existing ground truth."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_ground_truth(data: Dict, path: str = "data/expanded_ground_truth.json"):
    """Save updated ground truth."""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def create_test_case_from_pattern(
    pattern_type: str,
    pattern_name: str,
    example: Dict,
    case_number: int
) -> Dict:
    """Create a ground truth test case from a pattern example."""

    case_id = f"ADV_{pattern_type.upper()}_{pattern_name.upper()}_{case_number:03d}"

    # Build expected_problems
    expected_problems = {}
    for code in example.get("should_detect", []):
        expected_problems[code] = {
            "name": f"Auto-generated from {pattern_name}",
            "severity": 3,
            "confidence": "medium",
            "code_type": "SOCIAL" if code.startswith("0") else "ICD",
            "evidence": example["text"][:100],
            "rationale": example.get("reason", f"Pattern: {pattern_name}")
        }

    # Build false_positives_to_avoid
    false_positives = {}
    for code in example.get("should_not_detect", []):
        false_positives[code] = example.get("reason", f"Should not match {pattern_name} pattern")

    test_case = {
        "case_id": case_id,
        "case_description": example["text"],
        "problem_list": example.get("should_detect", []),
        "expected_problems": expected_problems,
        "false_positives_to_avoid": false_positives,
        "complexity": "complex",
        "split": "test",
        "slice": "adversarial_test",
        "category": [],  # Will be inferred from codes
        "augmentation_type": "adversarial",
        "test_purpose": f"{pattern_type} pattern: {pattern_name}",
        "pattern_metadata": {
            "pattern_type": pattern_type,
            "pattern_name": pattern_name,
            "actors": example.get("actors", {}),
            "negation_type": example.get("negation_type", None)
        },
        "added_date": datetime.now().strftime("%Y-%m-%d")
    }

    # Infer categories from codes
    for code in test_case["problem_list"]:
        if code.startswith("0"):
            category = code[:2]
            if category not in test_case["category"]:
                test_case["category"].append(category)

    return test_case


def generate_cases_from_patterns(
    pattern_dict: Dict,
    pattern_type: str,
    existing_count: int = 0
) -> List[Dict]:
    """Generate test cases from all examples in a pattern dictionary."""
    test_cases = []
    case_number = existing_count + 1

    for pattern_name, pattern_data in pattern_dict.items():
        for example in pattern_data.get("example_cases", []):
            test_case = create_test_case_from_pattern(
                pattern_type,
                pattern_name,
                example,
                case_number
            )
            test_cases.append(test_case)
            case_number += 1

    return test_cases


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Generate adversarial test cases")
    parser.add_argument(
        "--pattern",
        choices=["temporal", "actor", "negation", "ambiguity", "all"],
        default="all",
        help="Which pattern type to generate"
    )
    parser.add_argument(
        "--output",
        default="data/expanded_ground_truth.json",
        help="Output ground truth file"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview cases without saving"
    )

    args = parser.parse_args()

    # Load existing ground truth
    print("📂 Loading existing ground truth...")
    gt = load_ground_truth(args.output)
    existing_count = len(gt["cases"])
    existing_adversarial = gt["metadata"].get("adversarial_cases_total", 0)

    print(f"   Current cases: {existing_count}")
    print(f"   Current adversarial: {existing_adversarial}\n")

    # Generate new cases
    new_cases = []

    if args.pattern in ["temporal", "all"]:
        print("🕐 Generating temporal pattern cases...")
        cases = generate_cases_from_patterns(
            TEMPORAL_PATTERNS,
            "temporal",
            existing_adversarial
        )
        new_cases.extend(cases)
        print(f"   Generated: {len(cases)} cases")

    if args.pattern in ["actor", "all"]:
        print("👥 Generating actor pattern cases...")
        cases = generate_cases_from_patterns(
            ACTOR_PATTERNS,
            "actor",
            existing_adversarial + len(new_cases)
        )
        new_cases.extend(cases)
        print(f"   Generated: {len(cases)} cases")

    if args.pattern in ["negation", "all"]:
        print("🚫 Generating negation pattern cases...")
        cases = generate_cases_from_patterns(
            NEGATION_PATTERNS,
            "negation",
            existing_adversarial + len(new_cases)
        )
        new_cases.extend(cases)
        print(f"   Generated: {len(cases)} cases")

    if args.pattern in ["ambiguity", "all"]:
        print("❓ Generating ambiguity pattern cases...")
        cases = generate_cases_from_patterns(
            AMBIGUITY_PATTERNS,
            "ambiguity",
            existing_adversarial + len(new_cases)
        )
        new_cases.extend(cases)
        print(f"   Generated: {len(cases)} cases")

    print(f"\n📊 Total new cases: {len(new_cases)}")

    if args.dry_run:
        print("\n🔍 Preview (first 3 cases):")
        for i, case in enumerate(new_cases[:3], 1):
            print(f"\n{i}. {case['case_id']}")
            print(f"   Text: {case['case_description'][:80]}...")
            print(f"   Should detect: {case['problem_list']}")
            print(f"   Should avoid: {list(case['false_positives_to_avoid'].keys())}")
        print("\n⚠️  Dry run mode - not saving to file")
        return

    # Add cases to ground truth
    gt["cases"].extend(new_cases)

    # Update metadata
    gt["metadata"]["total_cases"] = len(gt["cases"])
    gt["metadata"]["test_cases"] = gt["metadata"].get("test_cases", 0) + len(new_cases)
    gt["metadata"]["adversarial_cases_total"] = existing_adversarial + len(new_cases)
    gt["metadata"]["adversarial_test_cases"] = gt["metadata"]["adversarial_cases_total"]
    gt["metadata"]["last_updated"] = datetime.now().isoformat()

    # Save
    print(f"\n💾 Saving to {args.output}...")
    save_ground_truth(gt, args.output)

    print(f"\n✅ Done!")
    print(f"   Total cases now: {gt['metadata']['total_cases']}")
    print(f"   Test cases: {gt['metadata']['test_cases']}")
    print(f"   Adversarial cases: {gt['metadata']['adversarial_cases_total']}")


if __name__ == "__main__":
    main()
