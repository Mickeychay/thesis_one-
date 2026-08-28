#!/usr/bin/env python3
"""
P6: Hierarchy Filter
กรองปัญหาที่ซ้ำซ้อนเนื่องจาก parent-child hierarchy

Problem: L1 ตรวจจับทั้ง parent code (Z63) และ child code (0201) ในเวลาเดียวกัน
ซึ่งเป็นความซ้ำซ้อน เพราะ 0201 เฉพาะเจาะจงกว่า

Strategy:
1. Define parent-child relationships ใน taxonomy
2. เมื่อตรวจจับทั้ง parent และ child → เก็บเฉพาะ child (specific > general)
3. เมื่อตรวจจับเฉพาะ parent โดดๆ → เก็บไว้ (ไม่มี child ที่เจาะจงกว่า)

Examples:
- Z63 (family problems general) → 0201, 0202, 0301, 0302 (specific family issues)
- Z59 (housing/economic general) → 1001, 1002, 1003 (specific financial issues)
- F10-F19 (substance general) → F10, F11, F12... (specific substances)
"""

from typing import List, Tuple, Dict, Set

# Parent-child relationships from taxonomy
# Format: parent_code -> [child_codes]
HIERARCHY_RULES = {
    # Family problems
    'Z63': ['0201', '0202', '0203', '0301', '0302', '0303', '0304'],
    'Z63.0': ['0201', '0202', '0203'],  # marital problems
    'Z63.1': ['0301', '0302'],  # parent-child problems
    'Z63.8': ['0303'],  # other family discord

    # Housing/Economic
    'Z59': ['1001', '1002', '1003', '1004', '1005'],
    'Z59.0': ['1001'],  # homelessness
    'Z59.4': ['1004'],  # inadequate food
    'Z59.6': ['1002'],  # low income

    # Legal
    'Z65.3': ['1301', '1302', '1303', '1304', '1305', '1306', '1307'],

    # Occupation
    'Z56': ['1201', '1202', '1203', '1204', '1205'],

    # ICD-10 ranges (general → specific)
    'F10-F19': [f'F{i}' for i in range(10, 20)],  # substance use
    'F40-F48': [f'F{i}' for i in range(40, 49)],  # anxiety/stress
    'F30-F39': [f'F{i}' for i in range(30, 40)],  # mood disorders

    # Violence (general → specific)
    'T74': ['T74.0', 'T74.1', 'T74.2', 'T74.3', 'T74.9'],
}

# Generic "catch-all" codes that should be removed if ANY sibling exists
GENERIC_CATCHALLS = {
    '1005',  # financial-other
    '1205',  # occupation-other
    '1307',  # legal-other
    'Z63.8', # other family discord
    'Z63.9', # family problem unspecified
    'Z59.8', # other housing/economic
    'Z59.9', # housing/economic unspecified
}


def get_parent_codes(code: str) -> List[str]:
    """หา parent codes ทั้งหมดที่ครอบคลุม code นี้"""
    parents = []
    for parent, children in HIERARCHY_RULES.items():
        if code in children:
            parents.append(parent)
    return parents


def get_child_codes(code: str) -> List[str]:
    """หา child codes ทั้งหมดภายใต้ parent code นี้"""
    return HIERARCHY_RULES.get(code, [])


def is_code_match(code1: str, code2: str) -> bool:
    """
    Check if two codes match (exact or range notation)
    Examples:
    - is_code_match('F10', 'F10') → True
    - is_code_match('F10.2', 'F10') → True (child matches parent)
    - is_code_match('F10', 'F10-F19') → True (within range)
    """
    if code1 == code2:
        return True

    # Check if code1 is a child of code2 (dot notation)
    if code2 in code1 and code1.startswith(code2):
        return True

    # Check range notation (e.g., F10-F19)
    if '-' in code2:
        try:
            start, end = code2.split('-')
            # Simple alphabetic comparison for ICD codes
            return start <= code1 <= end
        except:
            pass

    return False


def filter_hierarchy_redundancy(
    problems: List,
    text: str,
    verbose: bool = False
) -> Tuple[List, List]:
    """
    กรอง parent codes ที่มี child codes เจาะจงกว่าอยู่ในรายการ

    Args:
        problems: List[DetectedProblem]
        text: original case description (not used, for API consistency)
        verbose: print filtering details

    Returns:
        (kept_problems, filtered_problems)
    """
    if not problems:
        return problems, []

    kept = []
    filtered = []

    # Build code set for faster lookup
    all_codes = {p.code for p in problems}

    for problem in problems:
        should_filter = False
        filter_reason = None

        # Check if this is a generic catch-all that should be removed
        if problem.code in GENERIC_CATCHALLS:
            # Check if ANY sibling code exists
            parents = get_parent_codes(problem.code)
            for parent in parents:
                children = get_child_codes(parent)
                sibling_exists = any(c in all_codes and c != problem.code for c in children)
                if sibling_exists:
                    should_filter = True
                    filter_reason = f'Generic catch-all removed (sibling exists under {parent})'
                    break

        # Check if this is a parent with existing children
        if not should_filter:
            children = get_child_codes(problem.code)
            if children:
                # Check if ANY child exists in detected problems
                child_exists = any(c in all_codes for c in children)
                if child_exists:
                    should_filter = True
                    existing_children = [c for c in children if c in all_codes]
                    filter_reason = f'Parent removed (child exists: {", ".join(existing_children[:3])})'

        # Check if this is a child whose parent also exists (keep child, filter parent elsewhere)
        # This is handled by the parent check above

        if should_filter:
            if verbose:
                print(f"  P6-Hierarchy: {problem.code} — {filter_reason}")

            # Add filter note
            note = f"P6-Hierarchy: {filter_reason}"
            if isinstance(problem.validation_notes, str):
                problem.validation_notes = f"{problem.validation_notes}; {note}" if problem.validation_notes else note
            else:
                problem.validation_notes = note

            filtered.append(problem)
        else:
            kept.append(problem)

    if verbose and filtered:
        print(f"\n[P6-Hierarchy] Filtered {len(filtered)} redundant codes")

    return kept, filtered


def analyze_hierarchy_coverage(problems: List) -> Dict:
    """
    วิเคราะห์ว่ามี hierarchy redundancy เท่าไหร่

    Returns:
        {
            'parent_child_pairs': [(parent_code, child_code), ...],
            'generic_with_siblings': [code, ...],
            'coverage_summary': str
        }
    """
    all_codes = {p.code for p in problems}

    parent_child_pairs = []
    for code in all_codes:
        children = get_child_codes(code)
        for child in children:
            if child in all_codes:
                parent_child_pairs.append((code, child))

    generic_with_siblings = []
    for code in all_codes:
        if code in GENERIC_CATCHALLS:
            parents = get_parent_codes(code)
            for parent in parents:
                children = get_child_codes(parent)
                if any(c in all_codes and c != code for c in children):
                    generic_with_siblings.append(code)
                    break

    return {
        'parent_child_pairs': parent_child_pairs,
        'generic_with_siblings': generic_with_siblings,
        'coverage_summary': f'{len(parent_child_pairs)} parent-child overlaps, {len(generic_with_siblings)} generic codes with siblings'
    }
