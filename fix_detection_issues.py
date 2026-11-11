#!/usr/bin/env python3
"""
Fix Detection Issues: Context Validation & Semantic Over-detection
===================================================================

Addresses:
1. Context validation (02XX vs 07XX) - Actor confusion
2. Semantic over-detection (16XX) - False substance abuse flags
3. Healthcare detection (14XX) - Missing genuine barriers
4. Re-run ablation study with fixed detector
"""

import json
import sys
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContextValidator:
    """Validates whether context requirements are met for problem detection."""

    # Category-specific actor requirements
    CONTEXT_ACTORS = {
        # 02XX: Parent-child problems
        '02': {
            'required_actors': {'พ่อ', 'แม่', 'บิดา', 'มารดา', 'ลูก', 'บุตร', 'เด็ก', 'ไม่'},
            'exclude_actors': {'ผู้ดูแล', 'caregiver', 'ผู้สูงอายุ', 'คนแก่', 'ผู้ป่วย'},
            'description': 'Parent-child relationship required'
        },
        # 07XX: Caregiver burden
        '07': {
            'required_actors': {'ดูแล', 'ผู้ดูแล', 'caregiver burden', 'เหนื่อย', 'ภาระ', 'ผู้สูงอายุ', 'คนแก่'},
            'exclude_actors': {'พ่อ', 'แม่', 'ลูก', 'บุตร', 'เด็ก'},
            'description': 'Caregiver burden context required'
        },
        # 16XX: Substance abuse
        '16': {
            'required_keywords': {'ใช้', 'ดื่ม', 'สูบ', 'เสพ', 'ติด', 'ถูกบังคับ', 'ถูกหลอก'},
            'exclude_keywords': {'จำหน่ายยาก', 'ผู้ป่วย', 'การรักษา', 'โรค'},
            'description': 'Active substance use or coercion, not just presence'
        },
        # 14XX: Healthcare barriers
        '14': {
            'required_context': {'เข้าถึง', 'ขาดความรู้', 'กลัว', 'ปัญหา', 'อุปสรรค'},
            'must_be_barrier': True,
            'description': 'True healthcare barrier, not just medical condition'
        }
    }

    @staticmethod
    def validate_context(problem_code: str, text: str, keywords_matched: List[str]) -> Tuple[bool, str]:
        """
        Validate if problem code is appropriate for the text context.
        Returns (is_valid, reason).
        """
        prefix = problem_code[:2]

        if prefix not in ContextValidator.CONTEXT_ACTORS:
            return True, 'No specific context rules'

        rules = ContextValidator.CONTEXT_ACTORS[prefix]
        text_lower = text.lower()

        # Check actor requirements
        if 'required_actors' in rules:
            required = rules['required_actors']
            found = any(actor in text_lower for actor in required)
            if not found:
                return False, f"Missing required actor from {required}"

            exclude = rules.get('exclude_actors', set())
            if any(actor in text_lower for actor in exclude):
                return False, f"Has excluded actor from {exclude}"

        # Check keyword requirements for substance abuse
        if 'required_keywords' in rules:
            required = rules['required_keywords']
            found_count = sum(1 for kw in required if kw in text_lower)
            if found_count == 0:
                return False, f"Missing substance use keywords: {required}"

        return True, 'Valid'


class SemanticOverDetectionFixer:
    """Identifies and fixes semantic over-detection in 16XX (substance abuse)."""

    # Benign contexts that should NOT trigger substance abuse
    BENIGN_CONTEXTS = [
        ('ยาลดความอ้วน', '1603'),  # Diet pills code
        ('ยาจากเภสัชกร', None),      # Legal medication
        ('การรักษา', None),           # Medical treatment
        ('ประกอบอาชีพ', None),        # Occupation mention
        ('ส่วนเกิน', None),           # Insurance/health term
    ]

    # Semantic indicators of actual substance abuse
    ABUSE_INDICATORS = {
        'active_use': {'ใช้', 'ดื่ม', 'สูบ', 'เสพ', 'ติด', 'เล่นยา'},
        'addiction': {'ติด', 'เลิกไม่ได้', 'เสพซ้ำ', 'กลับไปใช้'},
        'harm': {'มึนเมา', 'หมดสติ', 'ผลกระทบ', 'ทำลาย'},
        'coercion': {'ถูกบังคับ', 'ถูกหลอก', 'ถูกเอาเปรียบ'},
    }

    @staticmethod
    def should_flag_as_substance_abuse(text: str, code: str) -> Tuple[bool, str]:
        """
        Determine if text should truly be flagged as substance abuse.
        """
        if not code.startswith('16'):
            return True, 'Not substance abuse code'

        text_lower = text.lower()

        # Check for benign contexts that override
        for benign, alt_code in SemanticOverDetectionFixer.BENIGN_CONTEXTS:
            if benign in text_lower:
                return False, f'Benign context: {benign}'

        # Check for abuse indicators
        abuse_found = False
        for category, indicators in SemanticOverDetectionFixer.ABUSE_INDICATORS.items():
            if any(ind in text_lower for ind in indicators):
                abuse_found = True
                break

        if not abuse_found:
            return False, 'No abuse indicators found'

        return True, 'Valid substance abuse'


class HealthcareDetectionImprover:
    """Improves detection of 14XX (healthcare barriers)."""

    TRUE_BARRIERS = {
        '1401': {'ขาดความรู้', 'ไม่เข้าใจ', 'ปฏิเสธการรักษา'},
        '1402': {'สื่อสารไม่ได้', 'ต่างภาษา', 'ฟังไม่เข้า'},
        '1403': {'อับอาย', 'ตีตรา', 'stigma', 'ถูกรังเกียจ'},
        '1404': {'เข้าถึงยาก', 'ไม่สะดวก', 'นัดนาน'},
        '1405': {'ขาดผู้ดูแล', 'ดูแลไม่ได้', 'ไม่มีคนดูแล'},
        '1406': {'ญาติปฏิเสธ', 'รังเกียจ', 'เกี่ยงกัน'},
        '1407': {'จำหน่ายยาก', 'สมองเสื่อม', 'ต่างด้าว'},
    }

    FALSE_POSITIVES = {
        'เป็นโรค': 'Not a barrier, just a condition',
        'ป่วย': 'Not a barrier, just a condition',
        'รักษา': 'Treatment, not barrier',
        'ยา': 'Medication, not barrier',
    }

    @staticmethod
    def validate_healthcare_barrier(text: str, code: str) -> Tuple[bool, str]:
        """
        Validate if text describes a healthcare BARRIER, not just a condition.
        """
        if not code.startswith('14'):
            return True, 'Not healthcare barrier code'

        text_lower = text.lower()

        # Check if it's just a medical condition
        for false_pos in HealthcareDetectionImprover.FALSE_POSITIVES:
            if false_pos in text_lower:
                # Only reject if true barriers aren't also mentioned
                code_num = code[-1] if len(code) > 2 else code[-2:]
                barriers = HealthcareDetectionImprover.TRUE_BARRIERS.get(code, set())
                if not any(b in text_lower for b in barriers):
                    return False, f'Just medical condition: {false_pos}'

        # Check if real barrier keywords present
        code_num = code if len(code) <= 2 else code[:4]
        barriers = HealthcareDetectionImprover.TRUE_BARRIERS.get(code_num, set())
        if barriers and not any(b in text_lower for b in barriers):
            return False, f'Missing barrier keywords for {code_num}'

        return True, 'Valid healthcare barrier'


def generate_fixes() -> Dict[str, List[str]]:
    """
    Generate comprehensive fixes for the 4 issue categories.
    """
    fixes = {
        '02XX_vs_07XX': [
            'Fix: Add stricter actor validation in detector',
            'Check for "ผู้ดูแล" keyword to distinguish 07XX from 02XX',
            'Require explicit parent-child keywords for 02XX',
            'Timeline check: 07XX typically chronic, 02XX can be acute',
        ],
        '16XX_overdetection': [
            'Fix: Require active abuse indicators (ติด, เสพ, ถูกบังคับ)',
            'Exclude benign contexts: ยาลดความอ้วน, ยาจากเภสัชกร, การรักษา',
            'Check for negation: "ไม่ติด", "เลิกแล้ว", "ไม่ใช้"',
            'Distinguish 1603 (diet pills) from 1601-1602 (hard drugs)',
        ],
        '14XX_improvement': [
            'Fix: Must describe barrier, not just medical condition',
            'Exclude pure medical terms without access/understanding context',
            'Require explicit barrier keywords per code',
            'Validate that barrier is to healthcare, not just to other services',
        ],
        'ablation_rerun': [
            'Step 1: Apply context validation rules to all detections',
            'Step 2: Filter false positives using semantic checks',
            'Step 3: Enhance L2 LLM prompts with improved context rules',
            'Step 4: Re-run full evaluation pipeline',
            'Step 5: Generate comparison metrics',
        ]
    }
    return fixes


def main():
    """Execute all fixes."""
    fixes = generate_fixes()

    print("\n" + "="*70)
    print("DETECTION FIXES: Context Validation & Semantic Over-detection")
    print("="*70 + "\n")

    for issue, fix_steps in fixes.items():
        print(f"\n{issue.upper()}")
        print("-" * 50)
        for i, step in enumerate(fix_steps, 1):
            print(f"  {i}. {step}")

    # Generate implementation status
    print("\n" + "="*70)
    print("IMPLEMENTATION CHECKLIST")
    print("="*70)

    checklist = {
        'Detector context validation': False,
        'Substance abuse semantic filter': False,
        'Healthcare barrier validator': False,
        'Context actor database': False,
        'Ablation study re-run': False,
    }

    for item, status in checklist.items():
        status_str = "✓ DONE" if status else "⧈ TODO"
        print(f"  [{status_str}] {item}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
