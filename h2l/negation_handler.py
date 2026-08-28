#!/usr/bin/env python3
"""
P5: Negation Handler
กรองปัญหาที่ถูกปฏิเสธ (negation) เช่น "ไม่เคยคิดฆ่าตัวตาย"

Strategy:
1. Detect negation patterns within ±5 words of matched keyword
2. Thai negation markers: ไม่, ไม่เคย, ไม่มี, ปฏิเสธ, ยืนยันว่าไม่
3. Check sentence boundaries (don't cross sentence breaks)
4. Special handling for financial/resource terms ("ไม่มีเงิน" = has problem, not negation)
"""

import re
from typing import List, Tuple, Optional, Set

# Negation markers (sorted by strength)
STRONG_NEGATION = [
    'ไม่เคย',      # never
    'ปฏิเสธว่า',   # deny that
    'ยืนยันว่าไม่', # confirm that not
    'แน่ใจว่าไม่',  # certain that not
    'ไม่มีปัญหา',  # no problem
]

WEAK_NEGATION = [
    'ไม่',         # not
    'ไม่ได้',      # didn't/can't
    'ไม่ใช่',      # is not
]

# Special case: "ไม่มี" + resource/financial terms = PROBLEM, not negation
FINANCIAL_RESOURCES = [
    'เงิน', 'รายได้', 'งาน', 'ที่อยู่', 'บ้าน', 'ที่พัก',
    'อาหาร', 'ข้าว', 'น้ำ', 'ไฟฟ้า', 'ประกัน'
]

# Sentence boundary markers
SENTENCE_BREAKS = ['.', '!', '?', '\n', '  ']  # period, exclamation, question, newline, double space

# Exceptions: contexts where negation doesn't mean problem absence
NEGATION_EXCEPTIONS = [
    # Double negation
    r'ไม่ใช่ว่าไม่มี',
    r'ไม่ใช่ว่าไม่',
    r'ไม่ได้ไม่มี',

    # Uncertainty
    r'ไม่แน่ใจว่า(ไม่|ไม่มี)',
    r'ไม่รู้ว่า(ไม่|ไม่มี)',

    # Conditional
    r'ถ้า(ไม่|ไม่มี)',
    r'หาก(ไม่|ไม่มี)',

    # Comparison
    r'เหมือน(ไม่|ไม่มี)',
    r'คล้าย(ไม่|ไม่มี)',

    # Past negation (problem may exist now)
    r'เคย(ไม่|ไม่มี)',
    r'แต่ก่อน(ไม่|ไม่มี)',
]

# Problem categories where negation is LESS reliable
NEGATION_SENSITIVE_CATEGORIES = {
    'crisis',      # X60-X84: suicide/self-harm
    'violence',    # Abuse cases - victim may deny
    'substance',   # F10-F19: substance abuse - denial is common
}


def crosses_sentence_boundary(text: str, start: int, end: int) -> bool:
    """Check if range crosses a sentence boundary"""
    snippet = text[start:end]
    for marker in SENTENCE_BREAKS:
        if marker in snippet:
            return True
    return False


def is_financial_resource_problem(text: str, keyword: str, keyword_pos: int) -> bool:
    """
    Check if 'ไม่มี' + keyword indicates a problem, not negation
    Example: "ไม่มีเงิน" = has financial problem (not negation)
    """
    # Check if ไม่มี appears before the keyword
    window = text[max(0, keyword_pos - 20):keyword_pos + len(keyword) + 20]

    if 'ไม่มี' not in window:
        return False

    # Check if any financial resource term is mentioned
    for resource in FINANCIAL_RESOURCES:
        if resource in window:
            return True

    return False


def find_negation_context(text: str, keyword: str, keyword_pos: int,
                          problem_code: str = None,
                          window: int = 5) -> Tuple[bool, str, str]:
    """
    ตรวจสอบว่ามี negation ใกล้ keyword หรือไม่

    Args:
        text: full text
        keyword: the matched keyword
        keyword_pos: starting position of matched keyword
        problem_code: optional problem code for context-specific rules
        window: จำนวนคำที่จะมองซ้าย-ขวา (default 5 words ≈ 30 chars)

    Returns:
        (is_negated, negation_type, negation_snippet)
        negation_type: 'strong' | 'weak' | ''
    """
    # Define window in characters (rough estimate: 1 word ≈ 6 chars in Thai)
    char_window = window * 6
    start = max(0, keyword_pos - char_window)
    end = min(len(text), keyword_pos + len(keyword) + char_window)

    # Check sentence boundary
    if crosses_sentence_boundary(text, start, end):
        # Narrow to same sentence only
        left_start = start
        for i in range(keyword_pos - 1, start - 1, -1):
            if text[i] in '.!?\n':
                left_start = i + 1
                break

        right_end = end
        for i in range(keyword_pos + len(keyword), end):
            if text[i] in '.!?\n':
                right_end = i
                break

        start, end = left_start, right_end

    context = text[start:end]

    # Check for negation exceptions first
    for exception_pattern in NEGATION_EXCEPTIONS:
        if re.search(exception_pattern, context):
            return False, '', ''

    # Special case: financial resource problems
    if is_financial_resource_problem(text, keyword, keyword_pos):
        return False, '', ''

    # Check for strong negation
    for marker in STRONG_NEGATION:
        if marker in context:
            # Get snippet around the negation marker
            marker_pos = context.find(marker)
            snippet_start = max(0, marker_pos - 10)
            snippet_end = min(len(context), marker_pos + 40)
            snippet = context[snippet_start:snippet_end].strip()
            return True, 'strong', f'...{snippet}...'

    # Check for weak negation (require closer proximity)
    for marker in WEAK_NEGATION:
        marker_pos = context.find(marker)
        if marker_pos == -1:
            continue

        keyword_rel_pos = context.find(keyword)
        if keyword_rel_pos == -1:
            continue

        # Check distance (must be within 15 chars for weak negation)
        distance = abs(marker_pos - keyword_rel_pos)
        if distance <= 15:
            snippet_start = max(0, marker_pos - 10)
            snippet_end = min(len(context), marker_pos + 40)
            snippet = context[snippet_start:snippet_end].strip()
            return True, 'weak', f'...{snippet}...'

    return False, '', ''


def is_negation_reliable(problem_code: str, problem_category: str,
                         negation_type: str, confidence: float) -> bool:
    """
    ตัดสินว่าควรใช้ negation filter หรือไม่

    Conservative approach: ใช้ strong negation เท่านั้น

    Returns:
        True = ใช้ negation filter (ตัดปัญหาทิ้ง)
        False = ไม่ใช้ (เก็บปัญหาไว้)
    """
    # Only strong negation is reliable enough to filter
    if negation_type != 'strong':
        return False

    # For sensitive categories, be extra conservative
    # Only filter if confidence is already low
    if problem_category in NEGATION_SENSITIVE_CATEGORIES:
        return confidence < 0.5

    # Default: trust strong negation
    return True


def filter_negated_problems(problems: List, text: str, verbose: bool = False) -> Tuple[List, List]:
    """
    กรองปัญหาที่มี negation

    Args:
        problems: List[DetectedProblem]
        text: original case description
        verbose: print filtering details

    Returns:
        (kept_problems, negated_problems)
    """
    kept = []
    negated = []

    for problem in problems:
        # Skip if no keywords (shouldn't happen, but be safe)
        if not problem.matched_keywords:
            kept.append(problem)
            continue

        # Check each matched keyword
        is_negated = False
        negation_evidence = []

        for keyword in problem.matched_keywords[:3]:  # check top 3 keywords
            # Find keyword position in text
            keyword_pos = text.find(keyword)
            if keyword_pos == -1:
                continue

            # Check for negation
            has_negation, neg_type, snippet = find_negation_context(
                text, keyword, keyword_pos, problem.code
            )

            if has_negation:
                # Decide if we should apply the filter
                reliable = is_negation_reliable(
                    problem.code,
                    problem.category,
                    neg_type,
                    problem.confidence
                )

                if reliable:
                    is_negated = True
                    negation_evidence.append({
                        'keyword': keyword,
                        'type': neg_type,
                        'snippet': snippet
                    })

                    if verbose:
                        print(f"  🔍 Negation found for {problem.code}")
                        print(f"     keyword: '{keyword}' ({neg_type})")
                        print(f"     context: {snippet}")

                    break  # One strong negation is enough

        if is_negated:
            # Add negation info to problem
            negation_note = f"P5-Negation: filtered due to {negation_evidence[0]['type']} negation"
            if isinstance(problem.validation_notes, str):
                problem.validation_notes = f"{problem.validation_notes}; {negation_note}" if problem.validation_notes else negation_note
            else:
                problem.validation_notes = negation_note
            negated.append(problem)

            if verbose:
                print(f"  ❌ Filtered: {problem.code} - {problem.name}")
        else:
            kept.append(problem)

    return kept, negated


def analyze_negation_patterns(text: str) -> dict:
    """
    วิเคราะห์ negation patterns ในข้อความ (for debugging/analysis)

    Returns:
        {
            'has_negation': bool,
            'negation_markers': List[str],
            'contexts': List[str]
        }
    """
    result = {
        'has_negation': False,
        'negation_markers': [],
        'contexts': []
    }

    # Check all negation markers
    all_markers = STRONG_NEGATION + WEAK_NEGATION

    for marker in all_markers:
        if marker in text:
            result['has_negation'] = True
            result['negation_markers'].append(marker)

            # Get context
            pos = text.find(marker)
            start = max(0, pos - 20)
            end = min(len(text), pos + 40)
            context = text[start:end].strip()
            result['contexts'].append(f"...{context}...")

    return result
