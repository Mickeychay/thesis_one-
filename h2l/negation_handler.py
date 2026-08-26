"""
Negation Handler for Thai Language
Handles complex negation patterns that L1 keywords miss
"""

from typing import List, Tuple, Dict
import re


class ThaiNegationHandler:
    """Handle complex negation patterns in Thai text"""

    def __init__(self):
        # Double negation patterns (ไม่ใช่ว่าไม่... = มี)
        self.double_negation_patterns = [
            (r"ไม่ใช่ว่าไม่มี(.+)", "มี{}", True),
            (r"ไม่ใช่ว่าไม่(.+)", "{}", True),
            (r"ไม่ได้ไม่(.+)", "{}", True),
        ]

        # Conditional negation (ถ้า...ก็คงไม่ต้อง... = ไม่มี)
        self.conditional_negation_patterns = [
            (r"ถ้า(.+?)ก็คงไม่ต้อง(.+)", "ไม่มี{} ต้อง{}", True),
            (r"ถ้า(.+?)พอ\s*ก็คงไม่(.+)", "ไม่มี{} จึง{}", True),
            (r"ถ้า(.+?)ก็ไม่(.+)", "ไม่มี{} จึง{}", True),
        ]

        # Implicit negation (บอกว่าไม่... แต่พบ... = จริงๆมี)
        self.implicit_negation_patterns = [
            (r"(.+?)บอกว่า(.+?)ไม่(.+?)\s*แต่(.+?)พบ(.+)", "จริงๆ{} มี{}", True),
            (r"(.+?)ปฏิเสธว่า(.+?)\s*แต่(.+?)ยืนยัน(.+)", "จริงๆ{} มี{}", True),
            (r"(.+?)บอกไม่(.+?)\s*แต่(.+?)เห็น(.+)", "จริงๆ{} มี{}", True),
        ]

        # Evidence-based detection markers
        self.evidence_markers = [
            "แต่พบ", "แต่ตรวจ", "แต่เห็น", "แต่มี", "แต่ยืนยัน",
            "แต่หลักฐาน", "แต่จริงๆ", "แต่ความจริง", "พบรอย", "ตรวจร่างกาย"
        ]

        # Statement negation markers
        self.statement_negation_markers = [
            "บอกว่าไม่", "บอกไม่", "ปฏิเสธว่า", "ปฏิเสธ", "อ้างว่าไม่",
            "บอกว่าไม่เคย", "บอกว่าไม่มี", "ไม่เคยถูก"
        ]

    def detect_double_negation(self, text: str) -> Tuple[bool, str, str]:
        """
        Detect double negation: ไม่ใช่ว่าไม่มี = มี

        Returns:
            (detected, original_text, normalized_text)
        """
        text_lower = text.lower()

        for pattern, replacement, is_positive in self.double_negation_patterns:
            match = re.search(pattern, text_lower)
            if match:
                # Extract the subject
                subject = match.group(1) if match.groups() else ""
                normalized = replacement.format(subject) if "{}" in replacement else replacement
                return True, text, normalized

        return False, text, text

    def detect_conditional_negation(self, text: str) -> Tuple[bool, str, List[str]]:
        """
        Detect conditional negation: ถ้ามี...ก็คงไม่ต้อง... = ไม่มี

        Returns:
            (detected, original_text, inferred_problems)
        """
        text_lower = text.lower()
        inferred = []

        for pattern, replacement, indicates_lack in self.conditional_negation_patterns:
            match = re.search(pattern, text_lower)
            if match:
                condition = match.group(1) if len(match.groups()) >= 1 else ""
                consequence = match.group(2) if len(match.groups()) >= 2 else ""

                # Infer what's lacking
                if "เงิน" in condition:
                    inferred.append("ขาดเงิน")
                if "ช่วยเหลือ" in consequence or "ขอ" in consequence:
                    inferred.append("ต้องการความช่วยเหลือ")
                if "อาหาร" in condition:
                    inferred.append("ขาดอาหาร")

                return True, text, inferred

        return False, text, []

    def detect_implicit_negation(self, text: str) -> Tuple[bool, str, str]:
        """
        Detect implicit negation: บอกว่าไม่... แต่พบ... = จริงๆมี

        Returns:
            (detected, original_text, truth_statement)
        """
        text_lower = text.lower()

        # Check for statement + evidence contradiction
        has_negation_statement = any(marker in text_lower for marker in self.statement_negation_markers)
        has_evidence = any(marker in text_lower for marker in self.evidence_markers)

        if has_negation_statement and has_evidence:
            # Extract what the evidence shows
            for marker in self.evidence_markers:
                if marker in text_lower:
                    parts = text_lower.split(marker)
                    if len(parts) > 1:
                        evidence_part = parts[1].strip()
                        # Return that the evidence contradicts the statement
                        return True, text, f"ความจริงคือ {evidence_part}"

        return False, text, text

    def augment_text_for_detection(self, text: str) -> Tuple[str, Dict]:
        """
        Augment text by resolving negations and adding inferred statements

        Returns:
            (augmented_text, metadata)
        """
        augmented = text
        metadata = {
            "original": text,
            "negation_type": None,
            "resolved_text": None,
            "inferred_problems": []
        }

        # 1. Check double negation
        detected, orig, normalized = self.detect_double_negation(text)
        if detected:
            augmented = f"{text} [แปลความ: {normalized}]"
            metadata["negation_type"] = "double_negation"
            metadata["resolved_text"] = normalized
            return augmented, metadata

        # 2. Check conditional negation
        detected, orig, inferred = self.detect_conditional_negation(text)
        if detected:
            inferred_text = " ".join(inferred)
            augmented = f"{text} [สรุป: {inferred_text}]"
            metadata["negation_type"] = "conditional_negation"
            metadata["inferred_problems"] = inferred
            return augmented, metadata

        # 3. Check implicit negation
        detected, orig, truth = self.detect_implicit_negation(text)
        if detected:
            augmented = f"{text} [ความจริง: {truth}]"
            metadata["negation_type"] = "implicit_negation"
            metadata["resolved_text"] = truth
            return augmented, metadata

        return augmented, metadata


# Example usage
if __name__ == "__main__":
    handler = ThaiNegationHandler()

    test_cases = [
        "ไม่ใช่ว่าไม่มีปัญหาทางการเงิน แต่ก็ไม่ถึงกับล้มละลาย",
        "ถ้ามีเงินพอก็คงไม่ต้องมาขอความช่วยเหลือ",
        "แม่บอกว่าลูกไม่เคยถูกทำร้าย แต่ตรวจร่างกายพบรอยฟกช้ำ",
        "ผู้ป่วยปฏิเสธว่าตนดื่มเหล้า แต่ญาติยืนยันว่าดื่มทุกวัน"
    ]

    print("🧪 Testing Negation Handler\n")

    for text in test_cases:
        augmented, metadata = handler.augment_text_for_detection(text)
        print(f"Original: {text}")
        print(f"Type: {metadata['negation_type']}")
        print(f"Augmented: {augmented}")
        print()
