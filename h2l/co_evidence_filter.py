#!/usr/bin/env python3
"""
P7: Co-Evidence Filter
กรองปัญหาที่มี weak evidence (single keyword without supporting context)

Strategy:
1. Penalize single-keyword matches without co-evidence
2. Check for problem indicators (มีปัญหา, ทุกข์, ลำบาก)
3. Check for impact indicators (ทำให้, จน, ไม่สามารถ)
4. Boost confidence when multiple keywords from same code appear

Based on workflow recommendation for "weak_evidence" category
"""

import re
from typing import List, Tuple, Dict, Optional, Set

# Problem indicators (ระบุว่ามีปัญหาจริง)
PROBLEM_INDICATORS = [
    'มีปัญหา', 'เป็นปัญหา', 'ประสบปัญหา',
    'ทุกข์', 'ทุกข์ทรมาน', 'เดือดร้อน',
    'ลำบาก', 'ยากลำบาก', 'ความลำบาก',
    'ต้องการความช่วยเหลือ', 'ขอความช่วยเหลือ',
]

# Impact indicators (บอกว่าปัญหามีผลกระทบ)
IMPACT_INDICATORS = [
    'ทำให้', 'จนทำให้', 'จน', 'จนกระทั่ง',
    'ไม่สามารถ', 'ไม่อาจ', 'ทำไม่ได้',
    'ต้อง', 'จำเป็นต้อง', 'บังคับ',
    'เสี่ยง', 'อันตราย', 'รุนแรง',
    'ทุกวัน', 'เป็นประจำ', 'บ่อยครั้ง', 'ตลอดเวลา',
]

# Neutral context markers (บอกว่าเป็นเพียงการกล่าวถึง ไม่ใช่ปัญหา)
NEUTRAL_MARKERS = [
    'ไม่มีปัญหา', 'ปกติ', 'ปกติดี',
    'อธิบาย', 'ให้ความรู้', 'แนะนำ',
    'เคย', 'แต่ก่อน', 'ในอดีต',
    'ถ้า', 'หาก', 'ถ้าหาก',
]


def extract_context_window(text: str, keyword_pos: int, keyword: str, window_chars: int = 50) -> str:
    """Extract context around keyword"""
    start = max(0, keyword_pos - window_chars)
    end = min(len(text), keyword_pos + len(keyword) + window_chars)
    return text[start:end]


def has_problem_indicator(context: str) -> bool:
    """Check if context has problem indicators"""
    for indicator in PROBLEM_INDICATORS:
        if indicator in context:
            return True
    return False


def has_impact_indicator(context: str) -> bool:
    """Check if context has impact indicators"""
    for indicator in IMPACT_INDICATORS:
        if indicator in context:
            return True
    return False


def has_neutral_marker(context: str) -> bool:
    """Check if context has neutral markers"""
    for marker in NEUTRAL_MARKERS:
        if marker in context:
            return True
    return False


def calculate_evidence_strength(
    problem,
    text: str,
    taxonomy: Optional[Dict] = None
) -> Tuple[float, str]:
    """
    Calculate evidence strength score for a detected problem

    Returns:
        (evidence_score, reasoning)
        evidence_score: 0.0 to 1.0
        reasoning: explanation
    """
    keyword_count = len(problem.matched_keywords)

    # Base score from keyword count
    if keyword_count >= 3:
        base_score = 0.9
        reason = f"{keyword_count} keywords matched"
    elif keyword_count == 2:
        base_score = 0.7
        reason = "2 keywords matched"
    else:  # single keyword
        base_score = 0.4
        reason = "single keyword only"

    # Check context around keywords
    has_problem_ind = False
    has_impact_ind = False
    has_neutral = False

    for keyword in problem.matched_keywords[:3]:  # check top 3
        keyword_pos = text.find(keyword)
        if keyword_pos == -1:
            continue

        context = extract_context_window(text, keyword_pos, keyword, window_chars=50)

        if has_problem_indicator(context):
            has_problem_ind = True
        if has_impact_indicator(context):
            has_impact_ind = True
        if has_neutral_marker(context):
            has_neutral = True

    # Adjust score based on context
    if has_neutral:
        base_score *= 0.5
        reason += " + neutral context (-50%)"

    if has_problem_ind:
        base_score = min(1.0, base_score + 0.2)
        reason += " + problem indicator (+0.2)"

    if has_impact_ind:
        base_score = min(1.0, base_score + 0.15)
        reason += " + impact indicator (+0.15)"

    return base_score, reason


def filter_weak_evidence(
    problems: List,
    text: str,
    taxonomy: Optional[Dict] = None,
    threshold: float = 0.45,
    verbose: bool = False
) -> Tuple[List, List]:
    """
    Filter problems with weak evidence

    Args:
        problems: List[DetectedProblem]
        text: original case description
        taxonomy: problem code taxonomy
        threshold: minimum evidence score to keep (default 0.45)
        verbose: print filtering details

    Returns:
        (kept_problems, weak_problems)
    """
    kept = []
    weak_list = []

    for problem in problems:
        # Skip if no keywords
        if not problem.matched_keywords:
            kept.append(problem)
            continue

        # Calculate evidence strength
        evidence_score, reasoning = calculate_evidence_strength(problem, text, taxonomy)

        # Apply threshold
        if evidence_score < threshold:
            if verbose:
                print(f"  ⚠️  P7-Weak: [{problem.code}] {problem.name}")
                print(f"       evidence_score={evidence_score:.2f} < {threshold:.2f}")
                print(f"       {reasoning}")

            # Mark as filtered
            if isinstance(problem.validation_notes, list):
                problem.validation_notes.append(f"P7-WeakEvidence: score={evidence_score:.2f}, {reasoning}")
            else:
                problem.validation_notes = f"P7-WeakEvidence: score={evidence_score:.2f}, {reasoning}"

            weak_list.append(problem)
        else:
            kept.append(problem)

    if verbose and weak_list:
        print(f"\n  📊 P7 filtered {len(weak_list)} weak-evidence problems")

    return kept, weak_list


def analyze_weak_evidence_patterns(problems: List, text: str) -> Dict:
    """
    Analyze weak evidence patterns for debugging

    Returns dict with statistics
    """
    single_kw = []
    multi_kw = []
    with_problem_ind = []
    with_impact_ind = []

    for problem in problems:
        if not problem.matched_keywords:
            continue

        kw_count = len(problem.matched_keywords)

        if kw_count == 1:
            single_kw.append(problem.code)
        else:
            multi_kw.append(problem.code)

        # Check context
        for keyword in problem.matched_keywords[:1]:  # check first keyword
            keyword_pos = text.find(keyword)
            if keyword_pos == -1:
                continue

            context = extract_context_window(text, keyword_pos, keyword, 50)

            if has_problem_indicator(context):
                with_problem_ind.append(problem.code)
            if has_impact_indicator(context):
                with_impact_ind.append(problem.code)

    return {
        'total': len(problems),
        'single_keyword': len(single_kw),
        'multi_keyword': len(multi_kw),
        'with_problem_indicator': len(with_problem_ind),
        'with_impact_indicator': len(with_impact_ind),
        'single_kw_codes': single_kw[:5],  # first 5 examples
        'multi_kw_codes': multi_kw[:5],
    }
