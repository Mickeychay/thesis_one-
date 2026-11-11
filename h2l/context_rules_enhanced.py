#!/usr/bin/env python3
"""
Enhanced Context Rules for Detection Accuracy
==============================================

Fixes 4 key issues:
1. 02XX vs 07XX: Actor/context confusion
2. 16XX: Semantic over-detection (substance abuse)
3. 14XX: Healthcare barriers vs conditions
4. General context validation
"""

from typing import Tuple, Optional, Set, Dict, List
import re


class EnhancedContextRules:
    """Rules for validating problem code detections."""

    # 02XX vs 07XX: Distinguish parent-child from caregiver burden
    PARENT_CHILD_MARKERS = {
        'required': {'พ่อ', 'แม่', 'บิดา', 'มารดา', 'ลูก', 'บุตร', 'เด็ก'},
        'exclude': {'ผู้ดูแล', 'caregiver', 'ดูแล', 'ภาระ'},
    }

    CAREGIVER_MARKERS = {
        'required': {'ดูแล', 'ผู้ดูแล', 'ภาระ', 'เหนื่อย', 'caregiver'},
        'required_patient': {'ผู้สูงอายุ', 'คนแก่', 'ผู้ป่วย', 'พิการ', 'สมองเสื่อม'},
        'exclude': {'ลูก', 'บุตร', 'เด็ก'},
    }

    # 16XX: Active abuse indicators vs passive mention
    SUBSTANCE_ABUSE_ACTIVE = {
        'use': {'ใช้', 'ดื่ม', 'สูบ', 'เสพ', 'กินยา', 'ฉีด'},
        'addiction': {'ติด', 'เลิกไม่ได้', 'เสพซ้ำ', 'กลับไปใช้'},
        'harm': {'มึนเมา', 'หมดสติ', 'พฤติกรรมแปลก', 'ป่วยจากยา'},
        'coercion': {'ถูกบังคับ', 'ถูกหลอก', 'ถูกเอาเปรียบ', 'ถูกเจ้าหนี้'},
    }

    # Context that should exclude 16XX despite keywords
    SUBSTANCE_BENIGN_CONTEXTS = {
        'diet_pills': 'ยาลดความอ้วน',
        'prescription': 'ยาจากเภสัชกร',
        'treatment': 'การรักษา',
        'occupational': 'ประกอบอาชีพ',
        'medical_term': 'ส่วนเกิน',
        'history': 'เคยใช้แต่เลิกแล้ว',
    }

    # 14XX: Healthcare barriers vs medical conditions
    HEALTHCARE_BARRIER_KEYWORDS = {
        '1401': {'ขาดความรู้', 'ไม่เข้าใจ', 'ปฏิเสธ', 'ไม่ร่วมมือ'},
        '1402': {'สื่อสารไม่ได้', 'ต่างภาษา', 'ฟังไม่เข้า', 'ภาษาถิ่น'},
        '1403': {'อับอาย', 'ตีตรา', 'stigma', 'ถูกรังเกียจ', 'ลังเล'},
        '1404': {'เข้าถึงยาก', 'ไม่สะดวก', 'นัดนาน', 'ห่างไกล'},
        '1405': {'ขาดผู้ดูแล', 'ดูแลไม่ได้', 'ไม่มีคนดูแล', 'ผู้ดูแลป่วย'},
        '1406': {'ญาติปฏิเสธ', 'รังเกียจ', 'เกี่ยงกัน', 'รู้สึกเป็นภาระ'},
        '1407': {'จำหน่ายยาก', 'สมองเสื่อม', 'ต่างด้าว', 'ไม่มีญาติ'},
    }

    # Medical condition keywords (should NOT trigger 14XX alone)
    MEDICAL_CONDITION_ONLY = {
        'เป็นโรค', 'เป็นโรคเรื้อรัง', 'ป่วย', 'หนัก', 'เรื้อรัง',
        'บาดแผล', 'แผล', 'ฉุกเฉิน', 'กร้าน', 'ติดเชื้อ'
    }

    @staticmethod
    def validate_02_vs_07(text: str, code: str) -> Tuple[bool, Optional[str]]:
        """
        Distinguish 02XX (parent-child) from 07XX (caregiver burden).
        Returns (is_valid, reason_if_invalid).
        """
        text_lower = text.lower()

        if code.startswith('02'):
            # Must have parent-child markers
            has_required = any(m in text_lower for m in EnhancedContextRules.PARENT_CHILD_MARKERS['required'])
            has_exclude = any(m in text_lower for m in EnhancedContextRules.PARENT_CHILD_MARKERS['exclude'])

            if not has_required:
                return False, 'Missing parent-child markers'
            if has_exclude:
                return False, 'Has caregiver burden markers (should be 07XX)'

        elif code.startswith('07'):
            # Must have caregiver markers AND patient type
            has_caregiver = any(m in text_lower for m in EnhancedContextRules.CAREGIVER_MARKERS['required'])
            has_patient = any(m in text_lower for m in EnhancedContextRules.CAREGIVER_MARKERS['required_patient'])
            has_child_only = any(m in text_lower for m in EnhancedContextRules.CAREGIVER_MARKERS['exclude'])

            if not has_caregiver:
                return False, 'Missing caregiver markers'
            if not has_patient:
                return False, 'Missing elderly/disabled patient context'
            if has_child_only and not has_patient:
                return False, 'Parent-child, not caregiver burden (should be 02XX)'

        return True, None

    @staticmethod
    def validate_16_substance_abuse(text: str, code: str) -> Tuple[bool, Optional[str]]:
        """
        Validate 16XX (substance abuse). Requires active indicators.
        Returns (is_valid, reason_if_invalid).
        """
        if not code.startswith('16'):
            return True, None

        text_lower = text.lower()

        # Special case: 1603 is diet pills and handled differently
        if code == '1603':
            if 'ยาลดความอ้วน' in text_lower or 'ยาผอม' in text_lower:
                return True, None
            return False, 'Not diet pill context'

        # Check for benign contexts that exclude substance abuse
        for context_type, keyword in EnhancedContextRules.SUBSTANCE_BENIGN_CONTEXTS.items():
            if keyword in text_lower:
                return False, f'Benign context: {context_type}'

        # Check for active abuse indicators
        has_active = False
        for category, keywords in EnhancedContextRules.SUBSTANCE_ABUSE_ACTIVE.items():
            if any(kw in text_lower for kw in keywords):
                has_active = True
                break

        if not has_active:
            return False, 'No active abuse indicators'

        # Check for explicit negation
        negations = {'ไม่ใช้', 'เลิกแล้ว', 'ไม่ติด', 'ไม่ดื่ม', 'ไม่สูบ'}
        if any(neg in text_lower for neg in negations):
            return False, 'Explicitly negated'

        return True, None

    @staticmethod
    def validate_14_healthcare_barrier(text: str, code: str) -> Tuple[bool, Optional[str]]:
        """
        Validate 14XX (healthcare barriers). Must describe actual barrier, not just condition.
        Returns (is_valid, reason_if_invalid).
        """
        if not code.startswith('14'):
            return True, None

        text_lower = text.lower()

        # Check if it's just a medical condition
        is_just_condition = False
        for cond in EnhancedContextRules.MEDICAL_CONDITION_ONLY:
            if cond in text_lower:
                is_just_condition = True
                break

        if is_just_condition:
            # Allow if also mentions barrier indicators
            code_num = code
            barrier_keywords = EnhancedContextRules.HEALTHCARE_BARRIER_KEYWORDS.get(code_num, set())
            if barrier_keywords:
                has_barrier = any(kw in text_lower for kw in barrier_keywords)
                if not has_barrier:
                    return False, 'Just medical condition, not barrier'

        # Verify code-specific barrier keywords
        if code in EnhancedContextRules.HEALTHCARE_BARRIER_KEYWORDS:
            keywords = EnhancedContextRules.HEALTHCARE_BARRIER_KEYWORDS[code]
            has_any = any(kw in text_lower for kw in keywords)
            if not has_any:
                return False, f'Missing barrier keywords for {code}'

        return True, None

    @staticmethod
    def validate_general_context(text: str, code: str) -> Tuple[bool, Optional[str]]:
        """
        General context validation.
        """
        # Check for obviously off-topic content
        if len(text.strip()) < 10:
            return False, 'Text too short'

        # Check code format
        if not re.match(r'^[\dF]{4}$|^[A-Z]\d{2}(?:\.\d)?$|^[A-Z]\d{2}(?:-[A-Z]\d{2})?$', code):
            return False, 'Invalid code format'

        return True, None

    @staticmethod
    def comprehensive_validation(text: str, code: str) -> Tuple[bool, List[str]]:
        """
        Run all applicable validators and return comprehensive result.
        Returns (is_valid, list_of_reasons_if_invalid).
        """
        reasons = []

        # General context
        valid, reason = EnhancedContextRules.validate_general_context(text, code)
        if not valid:
            reasons.append(reason)

        # Code-specific validations
        if code[:2] in ['02', '07']:
            valid, reason = EnhancedContextRules.validate_02_vs_07(text, code)
            if not valid:
                reasons.append(f'Context mismatch 02/07: {reason}')

        elif code.startswith('16'):
            valid, reason = EnhancedContextRules.validate_16_substance_abuse(text, code)
            if not valid:
                reasons.append(f'Substance abuse: {reason}')

        elif code.startswith('14'):
            valid, reason = EnhancedContextRules.validate_14_healthcare_barrier(text, code)
            if not valid:
                reasons.append(f'Healthcare barrier: {reason}')

        return len(reasons) == 0, reasons


def test_validators():
    """Test the validators with known cases."""
    test_cases = [
        # 02XX vs 07XX
        ('ลูกตีตอมพบ', '0206', True),  # Parent-child abuse
        ('เหนื่อยดูแลแม่แก่ไม่ไหว', '0701', False),  # Should be 07XX
        ('เหนื่อยดูแลผู้สูงอายุที่ป่วย', '0701', True),  # Caregiver burden

        # 16XX
        ('ใช้ยาบ้ารหัสมายา 5 ปี', '1602', True),  # Active abuse
        ('ยาลดความอ้วนจากเภสัชกร', '1603', True),  # Diet pills OK
        ('เคยติดเหล้าแต่เลิกแล้ว', '1601', False),  # Negated

        # 14XX
        ('ไม่เข้าใจโรคเบาหวาน', '1401', True),  # Healthcare barrier
        ('ป่วยเบาหวาน', '1401', False),  # Just condition
        ('อับอายจากสังคม', '1403', True),  # Stigma barrier
    ]

    print("\n" + "="*60)
    print("CONTEXT VALIDATION TESTS")
    print("="*60)

    for text, code, expected in test_cases:
        is_valid, reasons = EnhancedContextRules.comprehensive_validation(text, code)
        result = "✓ PASS" if is_valid == expected else "✗ FAIL"
        print(f"\n{result}: {text[:40]:40} | {code}")
        if reasons:
            print(f"      Reasons: {', '.join(reasons)}")


if __name__ == '__main__':
    test_validators()
