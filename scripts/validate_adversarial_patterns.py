#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Adversarial Pattern Validator
==============================
ทดสอบระบบกับ adversarial patterns และสร้างรายงานผล

Usage:
    python scripts/validate_adversarial_patterns.py
    python scripts/validate_adversarial_patterns.py --pattern temporal
    python scripts/validate_adversarial_patterns.py --save-report
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Tuple
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent))

from h2l.detector import H2LDetector, codes_refer_to_same_problem
from h2l.adversarial_patterns import (
    TEMPORAL_PATTERNS,
    ACTOR_PATTERNS,
    NEGATION_PATTERNS,
    AMBIGUITY_PATTERNS
)


class AdversarialValidator:
    def __init__(self):
        self.detector = H2LDetector()
        self.results = []

    def validate_example(self, example: Dict, pattern_type: str, pattern_name: str) -> Dict:
        """Validate a single example against the detector."""
        text = example["text"]
        should_detect = set(example.get("should_detect", []))
        should_not_detect = set(example.get("should_not_detect", []))

        # Run detector (L1 only for adversarial validation)
        detected = self.detector.detect_problems(text, use_l2=False)
        detected_codes = set(r["code"] for r in detected)

        # Taxonomy may encode an ICD family as F32-F33 while the expected
        # annotation records F32. Use the same notation-aware semantics as
        # corpus measurement so this stress test does not manufacture an FP
        # and FN from one clinically equivalent prediction.
        def semantic_matches(expected_codes: set[str]) -> set[str]:
            return {
                expected
                for expected in expected_codes
                if any(codes_refer_to_same_problem(expected, detected) for detected in detected_codes)
            }

        # Calculate metrics using canonical code equivalence.
        true_positives = semantic_matches(should_detect)
        false_negatives = should_detect - true_positives
        false_positives = semantic_matches(should_not_detect)
        true_negatives = should_not_detect - false_positives

        # Pass/fail
        passed = len(false_negatives) == 0 and len(false_positives) == 0

        result = {
            "pattern_type": pattern_type,
            "pattern_name": pattern_name,
            "text": text,
            "should_detect": list(should_detect),
            "should_not_detect": list(should_not_detect),
            "detected_codes": list(detected_codes),
            "true_positives": list(true_positives),
            "false_negatives": list(false_negatives),
            "false_positives": list(false_positives),
            "true_negatives": list(true_negatives),
            "passed": passed,
            "reason": example.get("reason", ""),
            "detected_details": [
                {
                    "code": r["code"],
                    "name": r["name"],
                    "confidence": r["confidence"],
                    "context_valid": r.get("context_valid", True),
                    "detection_level": r.get("detection_level", "L1")
                }
                for r in detected
            ]
        }

        return result

    def validate_pattern_dict(self, pattern_dict: Dict, pattern_type: str) -> List[Dict]:
        """Validate all examples in a pattern dictionary."""
        results = []

        for pattern_name, pattern_data in pattern_dict.items():
            print(f"   Testing {pattern_name}...")

            for example in pattern_data.get("example_cases", []):
                result = self.validate_example(example, pattern_type, pattern_name)
                results.append(result)

                # Print result
                status = "✅ PASS" if result["passed"] else "❌ FAIL"
                print(f"      {status}: {example['text'][:60]}...")

                if not result["passed"]:
                    if result["false_negatives"]:
                        print(f"         Missing: {result['false_negatives']}")
                    if result["false_positives"]:
                        print(f"         False positives: {result['false_positives']}")

        return results

    def generate_report(self) -> Dict:
        """Generate summary report from all results."""
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(self.results),
            "passed": sum(1 for r in self.results if r["passed"]),
            "failed": sum(1 for r in self.results if not r["passed"]),
            "pass_rate": 0.0,
            "by_pattern_type": {},
            "by_pattern_name": {},
            "false_positives_by_code": defaultdict(int),
            "false_negatives_by_code": defaultdict(int),
            "failures": []
        }

        if report["total_tests"] > 0:
            report["pass_rate"] = report["passed"] / report["total_tests"]

        # Group by pattern type
        by_type = defaultdict(lambda: {"total": 0, "passed": 0, "failed": 0})
        by_name = defaultdict(lambda: {"total": 0, "passed": 0, "failed": 0})

        for result in self.results:
            ptype = result["pattern_type"]
            pname = result["pattern_name"]

            by_type[ptype]["total"] += 1
            by_name[pname]["total"] += 1

            if result["passed"]:
                by_type[ptype]["passed"] += 1
                by_name[pname]["passed"] += 1
            else:
                by_type[ptype]["failed"] += 1
                by_name[pname]["failed"] += 1

                # Track failure details
                report["failures"].append({
                    "pattern_type": ptype,
                    "pattern_name": pname,
                    "text": result["text"][:100],
                    "false_positives": result["false_positives"],
                    "false_negatives": result["false_negatives"]
                })

            # Count FP/FN by code
            for code in result["false_positives"]:
                report["false_positives_by_code"][code] += 1
            for code in result["false_negatives"]:
                report["false_negatives_by_code"][code] += 1

        report["by_pattern_type"] = dict(by_type)
        report["by_pattern_name"] = dict(by_name)
        report["false_positives_by_code"] = dict(report["false_positives_by_code"])
        report["false_negatives_by_code"] = dict(report["false_negatives_by_code"])

        return report

    def print_report(self, report: Dict):
        """Print formatted report."""
        print("\n" + "=" * 80)
        print("📊 ADVERSARIAL PATTERN VALIDATION REPORT")
        print("=" * 80)

        print(f"\n📈 Overall Results:")
        print(f"   Total tests: {report['total_tests']}")
        print(f"   Passed: {report['passed']} ({report['pass_rate']*100:.1f}%)")
        print(f"   Failed: {report['failed']} ({(1-report['pass_rate'])*100:.1f}%)")

        print(f"\n📂 Results by Pattern Type:")
        for ptype, stats in report["by_pattern_type"].items():
            pass_rate = stats["passed"] / stats["total"] if stats["total"] > 0 else 0
            print(f"   {ptype:15s}: {stats['passed']:2d}/{stats['total']:2d} passed ({pass_rate*100:5.1f}%)")

        print(f"\n🔍 Results by Pattern Name:")
        for pname, stats in sorted(report["by_pattern_name"].items()):
            pass_rate = stats["passed"] / stats["total"] if stats["total"] > 0 else 0
            status = "✅" if pass_rate == 1.0 else "⚠️" if pass_rate >= 0.5 else "❌"
            print(f"   {status} {pname:30s}: {stats['passed']:2d}/{stats['total']:2d} ({pass_rate*100:5.1f}%)")

        if report["false_positives_by_code"]:
            print(f"\n❌ Most Common False Positives:")
            for code, count in sorted(report["false_positives_by_code"].items(), key=lambda x: -x[1])[:5]:
                print(f"   {code}: {count} times")

        if report["false_negatives_by_code"]:
            print(f"\n⚠️  Most Common False Negatives:")
            for code, count in sorted(report["false_negatives_by_code"].items(), key=lambda x: -x[1])[:5]:
                print(f"   {code}: {count} times")

        if report["failures"]:
            print(f"\n🔴 Failed Cases (showing first 5):")
            for i, failure in enumerate(report["failures"][:5], 1):
                print(f"\n   {i}. Pattern: {failure['pattern_type']}/{failure['pattern_name']}")
                print(f"      Text: {failure['text']}...")
                if failure["false_positives"]:
                    print(f"      False Positives: {failure['false_positives']}")
                if failure["false_negatives"]:
                    print(f"      False Negatives: {failure['false_negatives']}")

        print("\n" + "=" * 80)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Validate adversarial patterns")
    parser.add_argument(
        "--pattern",
        choices=["temporal", "actor", "negation", "ambiguity", "all"],
        default="all",
        help="Which pattern type to validate"
    )
    parser.add_argument(
        "--save-report",
        action="store_true",
        help="Save detailed report to JSON"
    )
    parser.add_argument(
        "--output",
        default="evaluation_results/adversarial_validation_report.json",
        help="Output report file"
    )

    args = parser.parse_args()

    validator = AdversarialValidator()

    print("\n🧪 ADVERSARIAL PATTERN VALIDATION")
    print("=" * 80)

    # Run validations
    if args.pattern in ["temporal", "all"]:
        print("\n🕐 Validating temporal patterns...")
        results = validator.validate_pattern_dict(TEMPORAL_PATTERNS, "temporal")
        validator.results.extend(results)

    if args.pattern in ["actor", "all"]:
        print("\n👥 Validating actor patterns...")
        results = validator.validate_pattern_dict(ACTOR_PATTERNS, "actor")
        validator.results.extend(results)

    if args.pattern in ["negation", "all"]:
        print("\n🚫 Validating negation patterns...")
        results = validator.validate_pattern_dict(NEGATION_PATTERNS, "negation")
        validator.results.extend(results)

    if args.pattern in ["ambiguity", "all"]:
        print("\n❓ Validating ambiguity patterns...")
        results = validator.validate_pattern_dict(AMBIGUITY_PATTERNS, "ambiguity")
        validator.results.extend(results)

    # Generate and print report
    report = validator.generate_report()
    validator.print_report(report)

    # Save detailed report
    if args.save_report:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        full_report = {
            "summary": report,
            "detailed_results": validator.results
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(full_report, f, ensure_ascii=False, indent=2)

        print(f"\n💾 Detailed report saved to: {output_path}")


if __name__ == "__main__":
    main()
