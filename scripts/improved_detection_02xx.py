#!/usr/bin/env python3
"""
Improved 02XX Detection with Context Rules

Distinguishes between:
- 02XX: Victim abuse / violence with harm (abuse, beat, harm, victim language)
- 07XX: Mutual conflict / caregiving burden (mutual, argue, conflict, caregiving)

Context Rules:
1. If contains "mutual", "argue", "conflict" (without harm verbs) → 07XX (conflict)
2. If contains "hit", "beat", "abuse", "harm", "victim" → 02XX (abuse/violence)
3. If victim language ("ผู้ถูกกระทำ", "เด็กกลัว") → 02XX
4. If family/caregiving language alone → check severity verb

Keyword Additions:
- "ผู้ถูกกระทำความรุนแรง" (victim of violence - explicit 02XX marker)
- "ทะเลาะวิวาท" (conflict, argument - safer for 07XX)
- "ทารุณกรรม" (abuse, cruelty - explicit 02XX marker)
- "ข่มขู่" (threaten, intimidate - 02XX)
- "เด็กกลัว" (child fear - implicit 02XX)

Usage:
    python scripts/improved_detection_02xx.py --text "ตัวอย่างข้อความ" [--case-id "123"]
    python scripts/improved_detection_02xx.py --test-cases
"""

import argparse
import json
import re
from typing import Dict, List, Tuple, Optional
from enum import Enum


class ProblemCategory(Enum):
    """Problem categories for detection"""
    ABUSE_VIOLENCE_02XX = "02XX"  # Victim abuse / violence
    CONFLICT_CAREGIVING_07XX = "07XX"  # Mutual conflict / caregiving
    UNCERTAIN = "UNCERTAIN"


class ImprovedDetector02XX:
    """Detects 02XX (abuse) vs 07XX (conflict) with context rules"""

    # Victim-specific markers (strong 02XX indicators)
    VICTIM_MARKERS = {
        "abuse": [
            "ทารุณกรรม",  # abuse, cruelty
            "ผู้ถูกกระทำความรุนแรง",  # victim of violence
            "เสียหาย",  # damaged, harmed
            "บาดเจ็บ",  # injured, hurt
            "เด็กกลัว",  # child fear
            "ผู้ถูกกระทำ",  # victim (general)
            "ผู้เสียหาย",  # victim (harmed)
            "ทำร้าย",  # harm, injure
            "ทุบตี",  # beat, hit repeatedly
            "ตี",  # hit, beat
            "กำลังตี",  # hitting (ongoing)
            "กำลังทำร้าย",  # harming (ongoing)
            "ใช้ความรุนแรง",  # use violence
            "ใช้กำลัง",  # use force
            "บีบคอ",  # strangle
            "ข่มขู่",  # threaten, intimidate
            "บังคับ",  # force, coerce
            "กักขัง",  # confine, imprison
        ]
    }

    # Conflict-neutral markers (07XX indicators)
    CONFLICT_MARKERS = {
        "neutral": [
            "ทะเลาะ",  # argue, quarrel
            "ทะเลาะวิวาท",  # conflict, dispute (safer)
            "ขัดแย้ง",  # conflict, discord
            "ไม่เห็นด้วย",  # disagree
            "มีความเห็นไม่ตรงกัน",  # differ in opinion
            "ไม่เข้าใจกัน",  # misunderstand
            "ความแตกต่าง",  # difference
            "ปัญหาการสื่อสาร",  # communication problem
        ]
    }

    # Caregiving markers (07XX indicators)
    CAREGIVING_MARKERS = {
        "caregiving": [
            "ดูแล",  # care for
            "ภาระดูแล",  # caregiving burden
            "ดูแลผู้ป่วย",  # care for patient
            "ดูแลผู้สูงอายุ",  # care for elderly
            "ดูแลคนพิการ",  # care for disabled
            "ดูแลผู้ป่วยเรื้อรัง",  # care for chronic patient
            "เหนื่อยดูแล",  # tired from caregiving
            "เครียดดูแล",  # stressed from caregiving
            "caregiver",  # English term
            "ภาระหนัก",  # heavy burden
        ]
    }

    # Family relationship markers (context needed)
    FAMILY_MARKERS = [
        "พ่อ",  # father
        "แม่",  # mother
        "ลูก",  # child
        "บุตร",  # son/daughter
        "พ่อแม่",  # parents
        "ลูกชาย",  # son
        "ลูกสาว",  # daughter
        "สามี",  # husband
        "ภรรยา",  # wife
        "เมีย",  # wife (informal)
        "ผัว",  # husband (informal)
        "เด็ก",  # child, children
    ]

    # Negation markers (context inversion)
    NEGATION_MARKERS = [
        "ไม่",  # not
        "ไม่มี",  # don't have
        "ไม่เคย",  # never
        "ไม่มีการ",  # no occurrence of
        "ไม่มีเหตุ",  # no reason
    ]

    def __init__(self):
        """Initialize detector with loaded keywords"""
        self.victim_keywords = self._flatten_keywords(self.VICTIM_MARKERS)
        self.conflict_keywords = self._flatten_keywords(self.CONFLICT_MARKERS)
        self.caregiving_keywords = self._flatten_keywords(self.CAREGIVING_MARKERS)

    @staticmethod
    def _flatten_keywords(marker_dict: Dict[str, List[str]]) -> List[str]:
        """Flatten nested keyword dictionary"""
        result = []
        for keywords in marker_dict.values():
            result.extend(keywords)
        return result

    def _normalize_text(self, text: str) -> str:
        """Normalize text for matching"""
        return text.lower().strip()

    def _check_negation_context(self, text: str, keyword: str, position: int) -> bool:
        """Check if keyword is negated by preceding negation markers"""
        # Look back up to 50 characters for negation markers
        lookback = max(0, position - 50)
        preceding_text = text[lookback:position]

        # Check for negation markers
        for neg_marker in self.NEGATION_MARKERS:
            if neg_marker in preceding_text:
                return True

        return False

    def _find_keyword_matches(self, text: str, keywords: List[str]) -> List[Tuple[str, int]]:
        """Find all keyword matches with positions"""
        matches = []
        normalized_text = self._normalize_text(text)

        for keyword in keywords:
            normalized_keyword = self._normalize_text(keyword)

            # Find all occurrences
            start = 0
            while True:
                pos = normalized_text.find(normalized_keyword, start)
                if pos == -1:
                    break

                # Check for negation context
                if not self._check_negation_context(normalized_text, normalized_keyword, pos):
                    matches.append((keyword, pos))

                start = pos + 1

        return matches

    def detect(self, text: str) -> Tuple[ProblemCategory, Dict[str, any]]:
        """
        Detect whether text indicates 02XX (abuse) or 07XX (conflict).

        Returns:
            Tuple[ProblemCategory, Dict] containing:
                - category: 02XX, 07XX, or UNCERTAIN
                - evidence: dict with matched keywords and confidence
        """
        evidence = {
            "victim_markers_found": [],
            "conflict_markers_found": [],
            "caregiving_markers_found": [],
            "confidence": 0.0,
            "reasoning": "",
        }

        # Find all matches
        victim_matches = self._find_keyword_matches(text, self.victim_keywords)
        conflict_matches = self._find_keyword_matches(text, self.conflict_keywords)
        caregiving_matches = self._find_keyword_matches(text, self.caregiving_keywords)

        # Extract unique keywords
        evidence["victim_markers_found"] = list(set(m[0] for m in victim_matches))
        evidence["conflict_markers_found"] = list(set(m[0] for m in conflict_matches))
        evidence["caregiving_markers_found"] = list(set(m[0] for m in caregiving_matches))

        # Decision logic
        num_victim = len(victim_matches)
        num_conflict = len(conflict_matches)
        num_caregiving = len(caregiving_matches)

        # Rule 1: Strong victim markers present → 02XX (high confidence)
        if num_victim > 0:
            evidence["confidence"] = min(1.0, 0.7 + 0.1 * num_victim)
            evidence["reasoning"] = f"Strong abuse/violence indicators found ({num_victim} markers). Clear victim language or harm verbs detected."
            return ProblemCategory.ABUSE_VIOLENCE_02XX, evidence

        # Rule 2: Conflict markers present but no victim markers → 07XX
        if num_conflict > 0 and num_victim == 0:
            evidence["confidence"] = min(1.0, 0.6 + 0.1 * num_conflict)
            evidence["reasoning"] = f"Conflict/dispute indicators found ({num_conflict} markers) without violence markers. Suggests mutual disagreement or communication issue."
            return ProblemCategory.CONFLICT_CAREGIVING_07XX, evidence

        # Rule 3: Caregiving markers present → 07XX
        if num_caregiving > 0 and num_victim == 0:
            evidence["confidence"] = min(1.0, 0.6 + 0.05 * num_caregiving)
            evidence["reasoning"] = f"Caregiving burden indicators found ({num_caregiving} markers). Suggests care-related stress, not abuse."
            return ProblemCategory.CONFLICT_CAREGIVING_07XX, evidence

        # Rule 4: Family markers present but no clear indicators → UNCERTAIN
        family_matches = self._find_keyword_matches(text, self.FAMILY_MARKERS)
        if len(family_matches) > 0 and num_victim == 0 and num_conflict == 0 and num_caregiving == 0:
            evidence["confidence"] = 0.3
            evidence["reasoning"] = "Family context present but insufficient markers for definitive classification."
            return ProblemCategory.UNCERTAIN, evidence

        # Default: Uncertain
        evidence["confidence"] = 0.1
        evidence["reasoning"] = "Insufficient markers to classify. Requires manual review."
        return ProblemCategory.UNCERTAIN, evidence

    def batch_detect(self, cases: List[Dict[str, str]]) -> List[Dict]:
        """Detect category for multiple cases"""
        results = []

        for case in cases:
            case_id = case.get("id", "unknown")
            text = case.get("text", "")

            category, evidence = self.detect(text)

            results.append({
                "case_id": case_id,
                "text": text[:100] + "..." if len(text) > 100 else text,
                "detected_category": category.value,
                "confidence": evidence["confidence"],
                "victim_markers": evidence["victim_markers_found"],
                "conflict_markers": evidence["conflict_markers_found"],
                "caregiving_markers": evidence["caregiving_markers_found"],
                "reasoning": evidence["reasoning"],
            })

        return results


def load_test_cases() -> List[Dict[str, str]]:
    """Load 5 test cases: 3 should be 02XX, 1 should be 07XX, 1 ambiguous"""
    return [
        {
            "id": "case_01",
            "text": "ลูกชายกลัวพ่อ เพราะพ่อใช้ความรุนแรง กำลังตีเมื่อไหร่ก็ได้ บีบคอลูก ทำร้ายร่างกายจนบาดเจ็บ",
            "expected": "02XX",
            "reason": "Clear victim language (เด็กกลัว, บาดเจ็บ) + abuse verbs (ตี, บีบคอ, ทำร้าย)"
        },
        {
            "id": "case_02",
            "text": "ผู้ถูกกระทำความรุนแรง ถูกสามีทำร้ายร่างกายอยู่เสมอ ไม่มีวันที่ไม่ถูกตี ทารุณกรรมต่อเรื่อยๆ",
            "expected": "02XX",
            "reason": "Explicit victim language (ผู้ถูกกระทำความรุนแรง) + abuse-specific keywords (ทารุณกรรม, ตี)"
        },
        {
            "id": "case_03",
            "text": "แม่กับพ่อโทษลูกทารุณมากเกินไป จับตีจนบาดเจ็บ บังคับให้ทำเรื่องต่างๆ เด็กเสียหายทั้งกาย และจิตใจ",
            "expected": "02XX",
            "reason": "Abuse markers (ตี, บาดเจ็บ, บังคับ) + victim harm (เด็กเสียหาย)"
        },
        {
            "id": "case_04",
            "text": "สามีและภรรยาทะเลาะวิวาท ไม่เห็นด้วยกันเรื่องการเงิน มีความเห็นไม่ตรงกัน ปัญหาการสื่อสาร",
            "expected": "07XX",
            "reason": "Conflict markers (ทะเลาะวิวาท, ไม่เห็นด้วย) without abuse verbs"
        },
        {
            "id": "case_05",
            "text": "พ่อและแม่ต่างเหนื่อยดูแลลูกที่พิการ ภาระดูแลหนัก เครียดจากการดูแลต่อเนื่อง",
            "expected": "07XX",
            "reason": "Caregiving burden markers (ดูแล, เหนื่อย, ภาระ) without violence indicators"
        },
    ]


def print_test_results(detector: ImprovedDetector02XX, test_cases: List[Dict]) -> None:
    """Print formatted test results"""
    print("\n" + "="*80)
    print("IMPROVED 02XX DETECTION - TEST CASES")
    print("="*80 + "\n")

    results = detector.batch_detect(test_cases)

    correct = 0
    for i, result in enumerate(results, 1):
        test_case = test_cases[i-1]
        expected = test_case["expected"]
        detected = result["detected_category"]
        is_correct = expected == detected
        correct += is_correct

        status = "✓ PASS" if is_correct else "✗ FAIL"

        print(f"Test Case {i}: {result['case_id']} {status}")
        print(f"  Expected:  {expected}")
        print(f"  Detected:  {detected}")
        print(f"  Confidence: {result['confidence']:.1%}")
        print(f"  Text: {result['text']}")

        if result["victim_markers"]:
            print(f"  Victim Markers: {', '.join(result['victim_markers'])}")
        if result["conflict_markers"]:
            print(f"  Conflict Markers: {', '.join(result['conflict_markers'])}")
        if result["caregiving_markers"]:
            print(f"  Caregiving Markers: {', '.join(result['caregiving_markers'])}")

        print(f"  Reasoning: {result['reasoning']}")
        print(f"  Test Reason: {test_case['reason']}")
        print()

    print("="*80)
    print(f"SUMMARY: {correct}/{len(results)} test cases passed ({correct/len(results)*100:.0f}%)")
    print("="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Improved 02XX Detection with Context Rules"
    )
    parser.add_argument(
        "--text",
        type=str,
        help="Single text to analyze"
    )
    parser.add_argument(
        "--case-id",
        type=str,
        default="manual",
        help="Case ID for single text analysis"
    )
    parser.add_argument(
        "--test-cases",
        action="store_true",
        help="Run test suite with 5 example cases"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON"
    )

    args = parser.parse_args()
    detector = ImprovedDetector02XX()

    if args.test_cases:
        # Run test suite
        test_cases = load_test_cases()
        if args.json:
            results = detector.batch_detect(test_cases)
            print(json.dumps(results, ensure_ascii=False, indent=2))
        else:
            print_test_results(detector, test_cases)

    elif args.text:
        # Analyze single text
        category, evidence = detector.detect(args.text)

        if args.json:
            result = {
                "case_id": args.case_id,
                "text": args.text,
                "detected_category": category.value,
                "confidence": evidence["confidence"],
                "victim_markers": evidence["victim_markers_found"],
                "conflict_markers": evidence["conflict_markers_found"],
                "caregiving_markers": evidence["caregiving_markers_found"],
                "reasoning": evidence["reasoning"],
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("\n" + "="*80)
            print("DETECTION RESULT")
            print("="*80)
            print(f"Case ID: {args.case_id}")
            print(f"Text: {args.text}")
            print(f"\nDetected Category: {category.value}")
            print(f"Confidence: {evidence['confidence']:.1%}")
            print(f"\nMarkers Found:")
            if evidence["victim_markers_found"]:
                print(f"  Victim: {', '.join(evidence['victim_markers_found'])}")
            if evidence["conflict_markers_found"]:
                print(f"  Conflict: {', '.join(evidence['conflict_markers_found'])}")
            if evidence["caregiving_markers_found"]:
                print(f"  Caregiving: {', '.join(evidence['caregiving_markers_found'])}")
            print(f"\nReasoning: {evidence['reasoning']}")
            print("="*80 + "\n")

    else:
        # No arguments - show usage
        parser.print_help()


if __name__ == "__main__":
    main()
