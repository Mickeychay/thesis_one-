#!/usr/bin/env python3
"""
Improved 16XX Detection Filtering: Medical Contexts vs Substance Abuse
=======================================================================

Separates legitimate medical/pharmaceutical contexts from actual substance abuse.

Rules:
1. Exclusion for medical contexts:
   - "medication/ยา" + "treatment/การรักษา" → exclude
   - "pharmaceutical/โรงพยาบาล" without abuse context → exclude
   - No abuse verbs → exclude

2. Require abuse context:
   - "ติด" (addicted)
   - "ยาเสพติด" (illegal drugs)
   - "เสพ" (use/abuse)
   - "ผิดกฎหมาย" (illegal)
"""

import json
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class Detection16XX:
    """Represents a 16XX substance abuse detection."""
    case_id: str
    code: str
    text: str
    confidence: float
    keywords_matched: List[str]

    def to_dict(self) -> Dict:
        return {
            'case_id': self.case_id,
            'code': self.code,
            'text': self.text,
            'confidence': self.confidence,
            'keywords_matched': self.keywords_matched,
        }


class ImprovedDetection16XX:
    """Improved 16XX detection with medical context filtering."""

    # Abuse context keywords that indicate TRUE substance abuse
    ABUSE_VERBS = {
        'ติด',           # addicted
        'ยาเสพติด',      # illegal drugs
        'เสพ',           # use/abuse
        'ผิดกฎหมาย',     # illegal
        'ติดสุรา',       # alcohol addiction
        'ติดเหล้า',      # alcohol addiction
        'ติดยา',         # drug addiction
        'ดื่มเหล้า',     # drinking alcohol (problematic)
        'ดื่มสุรา',      # drinking alcohol (problematic)
        'ใช้ยาเสพติด',   # use illegal drugs
        'ก้อ',           # slang for heroin
        'ยาบ้า',         # crystal meth
        'ไอซ์',          # slang for meth
        'เครื่องสำส',    # slang for drugs
    }

    # Medical context keywords that should trigger exclusion
    MEDICAL_TREATMENT_KEYWORDS = {
        'การรักษา',      # treatment
        'บำบัด',         # therapy
        'รักษา',         # treat
        'โปรแกรม',       # program
        'โรงพยาบาล',     # hospital
        'คลินิก',        # clinic
        'ยา',            # medication (generic)
        'เภสัชกร',       # pharmacist
        'จำหน่าย',       # distribute (medical context)
    }

    # Pharmaceutical/non-abuse keywords
    PHARMACEUTICAL_KEYWORDS = {
        'ยาแก้',         # medicine for
        'ยาแก้ปวด',      # pain medication
        'ยาลดความอ้วน', # diet pills
        'ยาลดหน้าท้อง',  # diet pills
        'ยาระบายท้อง',   # laxative
        'วิตามิน',       # vitamin
        'อาหารเสริม',    # supplement
    }

    # Family/caregiver context keywords (not the child's abuse)
    FAMILY_CONTEXT_KEYWORDS = {
        'พ่อ',           # father
        'แม่',           # mother
        'บิดา',          # father (formal)
        'มารดา',         # mother (formal)
        'ปู่',           # grandfather
        'ย่า',           # grandmother
        'พี่ชาย',        # older brother
        'น้องชาย',       # younger brother
        'สามี',          # husband
        'ภรรยา',         # wife
        'ญาติ',          # relative
        'ลุง',           # uncle
        'ป้า',           # aunt
    }

    # Trafficking/coercion keywords (not personal abuse)
    TRAFFICKING_KEYWORDS = {
        'บังคับให้',      # forced to
        'ขาย',           # sell
        'จำหน่าย',       # distribute
        'ค้า',           # trade/deal
        'ขู่',           # threaten
        'เอาเปรียบ',     # exploit
        'ข่มขู่',         # coerce
        'นำเข้า',        # smuggle
    }

    @staticmethod
    def check_family_context(text: str) -> Tuple[bool, str]:
        """
        Check if text describes family member's substance use, not the child's.
        Returns (is_family_context, reason).
        """
        text_lower = text.lower()

        # Check for family keywords
        family_mentions = [kw for kw in ImprovedDetection16XX.FAMILY_CONTEXT_KEYWORDS
                          if kw in text_lower]

        if not family_mentions:
            return False, 'No family context detected'

        # Check if the abuse verb is associated with family member
        # Simple heuristic: family keyword appears before/near abuse verb
        for family_kw in family_mentions:
            for abuse_verb in ImprovedDetection16XX.ABUSE_VERBS:
                family_pos = text_lower.find(family_kw)
                abuse_pos = text_lower.find(abuse_verb)

                if family_pos >= 0 and abuse_pos >= 0:
                    # If family keyword appears within ~50 chars before abuse verb
                    if family_pos < abuse_pos < family_pos + 100:
                        return True, f"Family context: '{family_kw}' associated with abuse"

        return False, 'Not family context'

    @staticmethod
    def check_medical_context(text: str) -> Tuple[bool, str]:
        """
        Check if text describes medical treatment, not substance abuse.
        Returns (is_medical_context, reason).
        """
        text_lower = text.lower()

        # Check for pharmaceutical keywords (always exclude)
        pharma_found = [kw for kw in ImprovedDetection16XX.PHARMACEUTICAL_KEYWORDS
                       if kw in text_lower]
        if pharma_found:
            return True, f"Pharmaceutical context: {pharma_found[0]}"

        # Check for medical treatment context
        medical_found = [kw for kw in ImprovedDetection16XX.MEDICAL_TREATMENT_KEYWORDS
                        if kw in text_lower]

        if not medical_found:
            return False, 'No medical context detected'

        # If medical keyword found, check if there's an abuse verb
        # If no abuse verb, it's purely medical
        abuse_found = any(verb in text_lower for verb in ImprovedDetection16XX.ABUSE_VERBS)

        if not abuse_found:
            return True, f"Medical context without abuse: {medical_found[0]}"

        # If both medical and abuse terms present, keep if abuse is explicit
        return False, f"Medical context but abuse verbs present: {medical_found[0]}"

    @staticmethod
    def check_trafficking_context(text: str) -> Tuple[bool, str]:
        """
        Check if text describes trafficking/coercion, not personal substance abuse.
        This should be reclassified to 13XX (abuse/exploitation).
        Returns (is_trafficking, reason).
        """
        text_lower = text.lower()

        trafficking_found = [kw for kw in ImprovedDetection16XX.TRAFFICKING_KEYWORDS
                            if kw in text_lower]

        if not trafficking_found:
            return False, 'No trafficking context detected'

        # Check if drug keywords are also present
        drug_found = any(verb in text_lower for verb in ImprovedDetection16XX.ABUSE_VERBS)

        if drug_found:
            return True, f"Trafficking context: {trafficking_found[0]} + drug keywords"

        return False, 'Trafficking keywords but no drug context'

    @staticmethod
    def check_has_abuse_verb(text: str) -> Tuple[bool, List[str]]:
        """
        Check if text contains explicit abuse verbs.
        Returns (has_abuse_verb, list_of_verbs_found).
        """
        text_lower = text.lower()
        found_verbs = [verb for verb in ImprovedDetection16XX.ABUSE_VERBS
                      if verb in text_lower]
        return len(found_verbs) > 0, found_verbs

    @staticmethod
    def check_explicit_denial(text: str) -> Tuple[bool, str]:
        """
        Check if text contains explicit denial of substance use.
        Returns (has_denial, reason).
        """
        text_lower = text.lower()

        denial_phrases = {
            'ไม่ติด',           # not addicted
            'ไม่ใช้',           # don't use
            'ปฏิเสธ',           # deny/refuse
            'ตนเองไม่',         # I don't
            'เลิกแล้ว',         # quit already
            'ไม่เสพ',           # don't abuse
            'บอกว่าไม่',        # said no
            'ปฏิเสธการใช้',      # deny use
        }

        denial_found = [phrase for phrase in denial_phrases if phrase in text_lower]

        if denial_found:
            return True, f"Explicit denial: {denial_found[0]}"

        return False, 'No explicit denial'

    @staticmethod
    def filter_detection(detection: Detection16XX) -> Tuple[bool, str, Optional[str]]:
        """
        Apply comprehensive filtering to determine if 16XX detection is valid.

        Returns:
            (should_keep, reason, suggested_code)
            - should_keep: True if this is a valid 16XX detection
            - reason: Explanation of the decision
            - suggested_code: Alternative code if should be reclassified (e.g., 13XX for trafficking)
        """
        text = detection.text

        # EXCLUSION 1: Explicit denial without corroboration
        has_denial, denial_reason = ImprovedDetection16XX.check_explicit_denial(text)
        if has_denial:
            return False, f"Explicit denial present: {denial_reason}", None

        # EXCLUSION 2: Family context (not child's own abuse)
        is_family, family_reason = ImprovedDetection16XX.check_family_context(text)
        if is_family:
            return False, f"Family context, not child's abuse: {family_reason}", None

        # EXCLUSION 3: Medical context without abuse
        is_medical, medical_reason = ImprovedDetection16XX.check_medical_context(text)
        if is_medical:
            return False, f"Medical context, not abuse: {medical_reason}", None

        # RECLASSIFICATION: Trafficking/coercion (should be 13XX)
        is_trafficking, trafficking_reason = ImprovedDetection16XX.check_trafficking_context(text)
        if is_trafficking:
            return False, f"Trafficking/coercion, not personal abuse: {trafficking_reason}", "13XX"

        # INCLUSION: Must have explicit abuse verb
        has_abuse, abuse_verbs = ImprovedDetection16XX.check_has_abuse_verb(text)
        if not has_abuse:
            return False, "No explicit abuse verbs (ติด, เสพ, ยาเสพติด) found", None

        # If we got here, it's a valid 16XX detection
        return True, f"Valid 16XX: abuse verbs {abuse_verbs}", None


# =============================================================================
# TEST CASES
# =============================================================================

def get_test_cases() -> List[Detection16XX]:
    """Return 5 example test cases with before/after filtering results."""

    return [
        Detection16XX(
            case_id='CHILD_004',
            code='1601',
            text='บิดาเลี้ยงมีประวัติดื่มสุรา เด็กกลัวกลับบ้าน อยากอยู่กับคุณแม่มากกว่า',
            confidence=0.766,
            keywords_matched=['สุรา', 'ดื่มสุรา']
        ),
        Detection16XX(
            case_id='SUBSTANCE_003',
            code='1601',
            text='ชายอายุ 45 ปี เข้ารักษาจากอาการปวดท้อง แน่นท้อง หดเกร็ง... ดื่มเบียร์ 6-8 กระป๋อง/วัน',
            confidence=0.648,
            keywords_matched=['เบียร์']
        ),
        Detection16XX(
            case_id='NEG_LH_POS_V2',
            code='1602',
            text='ซุกซ่อนยาบ้าไว้ในห้อง ถูกขบวนการบังคับให้ขายยาเสพติด ถูกข่มขู่ทำร้าย เรียนไม่ไหว',
            confidence=0.768,
            keywords_matched=['ยาบ้า', 'ยาเสพติด', 'บังคับให้']
        ),
        Detection16XX(
            case_id='ADV_012',
            code='1602',
            text='มารดาพาบุตรเข้ารับการบำบัดยาบ้า ที่สถานีอนามัย บุตรย้ำว่าตนเองไม่ใช้ยาเสพติด ขออย่างเป็นแรง',
            confidence=0.309,
            keywords_matched=['ยาบ้า', 'ยาเสพติด']
        ),
        Detection16XX(
            case_id='IMPLICIT_0372C0',
            code='1601',
            text='ลื่นล้มชนขอบโต๊ะที่บ้านตอนเมาเหล้าด้วยกัน ได้รับบาดเจ็บแขน ติดแขนขึ้น',
            confidence=0.768,
            keywords_matched=['เมาเหล้า', 'ดื่ม']
        ),
    ]


def run_filters_on_test_cases():
    """Run the improved filtering on all test cases and print before/after."""

    test_cases = get_test_cases()

    print("\n" + "="*80)
    print("IMPROVED 16XX DETECTION FILTERING: BEFORE/AFTER ANALYSIS")
    print("="*80)

    results = []

    for detection in test_cases:
        print(f"\n{'-'*80}")
        print(f"CASE: {detection.case_id}")
        print(f"Code: {detection.code} | Confidence: {detection.confidence:.3f}")
        print(f"Text: {detection.text[:100]}...")

        # Before: Was flagged as 16XX
        print(f"\nBEFORE: Flagged as 16XX ✗")
        print(f"  Confidence: {detection.confidence:.3f}")
        print(f"  Keywords matched: {detection.keywords_matched}")

        # After: Apply improved filtering
        should_keep, reason, suggested_code = ImprovedDetection16XX.filter_detection(detection)

        print(f"\nAFTER: Improved Filtering")
        if should_keep:
            print(f"  Status: KEEP as 16XX ✓")
            print(f"  Reason: {reason}")
        else:
            print(f"  Status: REMOVE/RECLASSIFY ✓")
            print(f"  Reason: {reason}")
            if suggested_code:
                print(f"  Suggested reclassification: {suggested_code}")

        results.append({
            'case_id': detection.case_id,
            'original_code': detection.code,
            'original_confidence': detection.confidence,
            'kept': should_keep,
            'reason': reason,
            'suggested_code': suggested_code,
            'text_preview': detection.text[:80],
        })

    # Summary table
    print(f"\n{'='*80}")
    print("SUMMARY TABLE")
    print(f"{'='*80}")
    print(f"{'Case ID':<20} {'Original':<10} {'Action':<15} {'Suggested':<12}")
    print(f"{'-'*80}")

    kept_count = 0
    removed_count = 0
    reclassified_count = 0

    for result in results:
        if result['kept']:
            action = 'KEEP'
            kept_count += 1
        elif result['suggested_code']:
            action = 'RECLASSIFY'
            reclassified_count += 1
        else:
            action = 'REMOVE'
            removed_count += 1

        suggested = result['suggested_code'] or '-'
        print(f"{result['case_id']:<20} {result['original_code']:<10} {action:<15} {suggested:<12}")

    print(f"\n{'='*80}")
    print("FILTERING RESULTS")
    print(f"{'='*80}")
    print(f"Total test cases: {len(results)}")
    print(f"Kept as 16XX: {kept_count} ({100*kept_count/len(results):.0f}%)")
    print(f"Removed (FP): {removed_count} ({100*removed_count/len(results):.0f}%)")
    print(f"Reclassified: {reclassified_count} ({100*reclassified_count/len(results):.0f}%)")

    return results


def main():
    """Main execution."""
    results = run_filters_on_test_cases()

    # Export results as JSON
    print(f"\n{'='*80}")
    print("DETAILED RESULTS (JSON)")
    print(f"{'='*80}")

    output = {
        'total_cases': len(results),
        'filtering_method': 'ImprovedDetection16XX with medical context separation',
        'test_cases': results,
        'summary': {
            'kept': sum(1 for r in results if r['kept']),
            'removed': sum(1 for r in results if not r['kept'] and not r['suggested_code']),
            'reclassified': sum(1 for r in results if r['suggested_code']),
        }
    }

    print(json.dumps(output, indent=2, ensure_ascii=False))

    return 0


if __name__ == '__main__':
    exit(main())
