#!/usr/bin/env python3
"""
P6: Medical Domain Filter
ฟิลเตอร์รหัส ICD-10 ที่เป็นโรคทางการแพทย์ ไม่ใช่ปัญหาทางสังคม

FP Pattern: รหัสอย่าง I64 (stroke), L89 (pressure ulcer), G20 (Parkinson)
ถูกตรวจจับเพราะมี keyword แต่ไม่ใช่ปัญหาทางสังคมที่ social worker จัดการ

Strategy: Exclude ICD-10 medical diagnosis codes (Chapter I-XX)
Keep only: Z-codes (social circumstances) and custom problem codes (0xxx, 1xxx series)
"""

from typing import List
from dataclasses import dataclass

# ICD-10 Chapter prefixes ที่เป็นโรคทางการแพทย์ (ไม่ใช่ปัญหาทางสังคม)
MEDICAL_CODE_PREFIXES = [
    # Chapter I: Infectious diseases (A00-B99)
    'A', 'B',
    # Chapter II: Neoplasms (C00-D48)
    'C', 'D',
    # Chapter III: Blood diseases (D50-D89)
    # Chapter IV: Endocrine (E00-E90)
    'E',
    # Chapter V: Mental disorders (F00-F99) - EXCEPT specific codes
    # F is handled separately below
    # Chapter VI: Nervous system (G00-G99)
    'G',
    # Chapter VII: Eye (H00-H59)
    # Chapter VIII: Ear (H60-H95)
    'H',
    # Chapter IX: Circulatory (I00-I99)
    'I',
    # Chapter X: Respiratory (J00-J99)
    'J',
    # Chapter XI: Digestive (K00-K93)
    'K',
    # Chapter XII: Skin (L00-L99)
    'L',
    # Chapter XIII: Musculoskeletal (M00-M99)
    'M',
    # Chapter XIV: Genitourinary (N00-N99)
    'N',
    # Chapter XV: Pregnancy (O00-O99)
    'O',
    # Chapter XVI: Perinatal (P00-P96)
    'P',
    # Chapter XVII: Congenital (Q00-Q99)
    'Q',
    # Chapter XVIII: Symptoms (R00-R99)
    'R',
    # Chapter XIX: Injury (S00-T98) - EXCEPT T74 (abuse)
    # S, T handled separately below
]

# F-codes (mental disorders): เก็บเฉพาะที่เกี่ยวกับปัญหาสังคม
# Exclude: F00-F09 (organic), F20-F29 (psychotic), F70-F79 (intellectual disability)
# Keep: F10-F19 (substance), F30-F48 (mood/anxiety), F50-F59 (behavioral), F60-F69 (personality), F90-F98 (childhood)
F_MEDICAL_RANGES = [
    ('F00', 'F09'),  # Organic mental disorders
    ('F20', 'F29'),  # Schizophrenia
    ('F70', 'F79'),  # Intellectual disabilities
]

# T-codes: เก็บเฉพาะ T74 (abuse), ตัดที่เหลือ (injuries)
T_KEEP_CODES = ['T74', 'T74.0', 'T74.1', 'T74.2', 'T74.3', 'T74.8', 'T74.9']

# S-codes: ทั้งหมดเป็นโรค (injuries), ตัดทิ้ง
S_MEDICAL_PREFIX = 'S'


def is_medical_code(code: str) -> bool:
    """
    ตรวจสอบว่า code เป็นรหัสทางการแพทย์หรือไม่

    Returns:
        True ถ้าเป็นรหัสทางการแพทย์ (ควรตัดทิ้ง)
        False ถ้าเป็นรหัสปัญหาทางสังคม (ควรเก็บ)
    """
    if not code:
        return False

    # Custom problem codes (0xxx, 1xxx series) → social problems
    if code[0].isdigit():
        return False

    # Z-codes (factors influencing health status) → social circumstances
    if code.startswith('Z'):
        return False

    # T74 (abuse) → social problem
    if code.startswith('T74'):
        return False

    # Other T-codes → medical injuries
    if code.startswith('T'):
        return True

    # S-codes → medical injuries
    if code.startswith('S'):
        return True

    # F-codes: check if in medical ranges
    if code.startswith('F'):
        return _is_f_code_medical(code)

    # Other ICD-10 chapters → medical
    if code[0] in MEDICAL_CODE_PREFIXES:
        return True

    # X-codes (external causes) → keep (e.g., X60-X84 self-harm)
    if code.startswith('X'):
        return False

    # Unknown format → keep (conservative)
    return False


def _is_f_code_medical(code: str) -> bool:
    """Check if F-code is in medical (organic/psychotic) ranges"""
    try:
        # Extract numeric part (e.g., F20.1 → 20)
        if '.' in code:
            num_str = code[1:].split('.')[0]
        elif '-' in code:
            # F10-F19 → use start
            num_str = code[1:].split('-')[0]
        else:
            num_str = code[1:]

        code_num = int(num_str)

        # Check if in medical ranges
        for start, end in F_MEDICAL_RANGES:
            start_num = int(start[1:])
            end_num = int(end[1:])
            if start_num <= code_num <= end_num:
                return True

        return False

    except (ValueError, IndexError):
        # Conservative: keep if can't parse
        return False


def filter_medical_codes(problems: List, verbose: bool = False) -> tuple:
    """
    กรองรหัสทางการแพทย์ออกจาก problem list

    Args:
        problems: List[DetectedProblem] from L1 detector
        verbose: Print filtering details

    Returns:
        (kept_problems, filtered_problems)
    """
    kept = []
    filtered = []

    for problem in problems:
        if is_medical_code(problem.code):
            if verbose:
                print(f'  🏥 Filtered medical code: {problem.code} ({problem.name})')

            # Mark as filtered with reason
            problem.context_valid = False
            problem.detection_level = 'L1-Filtered'
            problem.confidence = min(problem.confidence, 0.2)
            problem.validation_notes = (
                f'รหัส {problem.code} เป็นการวินิจฉัยทางการแพทย์ '
                f'ไม่ใช่ปัญหาทางสังคมที่ social worker จัดการ (P6 medical filter)'
            )
            filtered.append(problem)
        else:
            kept.append(problem)

    return kept, filtered


# Unit tests
if __name__ == '__main__':
    test_cases = [
        # Medical codes (should be filtered)
        ('I64', True, 'Stroke'),
        ('I69', True, 'Sequelae of cerebrovascular disease'),
        ('L89', True, 'Pressure ulcer'),
        ('G20', True, 'Parkinson disease'),
        ('E11', True, 'Type 2 diabetes'),
        ('C50', True, 'Breast cancer'),
        ('F00', True, 'Dementia'),
        ('F20', True, 'Schizophrenia'),
        ('F70', True, 'Intellectual disability'),
        ('S06', True, 'Head injury'),
        ('T50', True, 'Poisoning'),

        # Social problem codes (should be kept)
        ('Z63', False, 'Family problems'),
        ('Z59', False, 'Housing problems'),
        ('F10', False, 'Alcohol use disorder'),
        ('F32', False, 'Depression'),
        ('F43.0', False, 'Acute stress'),
        ('F60', False, 'Personality disorder'),
        ('T74', False, 'Abuse'),
        ('T74.1', False, 'Child abuse'),
        ('X60-X84', False, 'Self-harm'),
        ('0101', False, 'Marital conflict'),
        ('1001', False, 'Income insufficiency'),

    ]

    print('P6 Medical Filter Unit Tests')
    print('=' * 70)

    passed = 0
    failed = 0

    for code, expected_medical, description in test_cases:
        result = is_medical_code(code)
        status = '✓' if result == expected_medical else '✗'

        if result == expected_medical:
            passed += 1
        else:
            failed += 1

        action = 'FILTER' if result else 'KEEP'
        print(f'{status} {code:12s} → {action:6s}  ({description})')

    print('=' * 70)
    print(f'Passed: {passed}/{len(test_cases)}')

    if failed == 0:
        print('✅ All tests passed!')
    else:
        print(f'❌ {failed} tests failed')
