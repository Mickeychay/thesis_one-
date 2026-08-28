#!/usr/bin/env python3
"""
P8: Hierarchy Deduplication (Evidence-Based)
แก้ wrong_granularity โดยตรวจสอบว่า parent-child ใช้ evidence เดียวกันหรือไม่

Strategy:
1. Build parent-child relationships from taxonomy
2. When both detected, check if they share >70% of evidence spans
3. If yes → same problem, keep more specific (child)
4. If no → legitimate comorbidities, keep both

Based on workflow recommendation: "Evidence Span Tracking"
"""

from typing import List, Tuple, Dict, Set, Optional
import json
from pathlib import Path

# Parent-child relationships (manually curated from taxonomy structure)
HIERARCHY_RELATIONSHIPS = {
    # Financial problems
    '10': ['1001', '1002', '1003', '1004', '1005'],  # Z59 parent
    '1005': ['1001', '1002', '1003', '1004'],  # 1005=other, children=specific

    # Occupation problems
    '12': ['1201', '1202', '1203', '1204', '1205'],  # Z56 parent
    '1205': ['1201', '1202', '1203', '1204'],

    # Legal problems
    '13': ['1301', '1302', '1303', '1304', '1305', '1306', '1307'],  # Z65 parent
    '1307': ['1301', '1302', '1303', '1304', '1305', '1306'],

    # Housing problems
    '11': ['1101', '1102', '1103', '1104', '1105', '1106'],  # Z59.0-9 parent
    '1106': ['1101', '1102', '1103', '1104', '1105'],

    # Relationship problems - spousal
    '01': ['0101', '0102', '0103', '0104', '0105'],  # Z63.0 parent
    'Z63.0': ['0101', '0102', '0103', '0104', '0105'],

    # Relationship problems - parent-child
    '02': ['0201', '0202', '0203', '0204', '0205', '0206'],  # Z63.1-3 parent
    'Z62': ['0201', '0202', '0203', '0204', '0205', '0206'],

    # Mental health - ICD ranges
    'F43': ['F43.0', 'F43.1', 'F43.2', 'F43.8', 'F43.9'],  # Stress disorders
    'F41': ['F41.0', 'F41.1', 'F41.2', 'F41.3', 'F41.8', 'F41.9'],  # Anxiety
    'F32': ['F32.0', 'F32.1', 'F32.2', 'F32.3', 'F32.8', 'F32.9'],  # Depression
}

# Catch-all codes (ที่ควรถูก suppress เมื่อมี specific code)
CATCH_ALL_CODES = {
    '1005', '1106', '1205', '1307',  # xxx5, xxx6, xxx7 = "other"
    'Z59', 'Z56', 'Z65', 'Z63',  # ICD parent codes
}


def get_parent_codes(code: str) -> List[str]:
    """Find all parent codes for a given code"""
    parents = []
    for parent, children in HIERARCHY_RELATIONSHIPS.items():
        if code in children:
            parents.append(parent)
    return parents


def get_child_codes(code: str) -> List[str]:
    """Find all child codes for a given code"""
    return HIERARCHY_RELATIONSHIPS.get(code, [])


def calculate_evidence_overlap(prob1, prob2) -> float:
    """Calculate evidence overlap between two problems (0.0 to 1.0)"""
    # Use matched_keywords as proxy for evidence
    kw1 = set(prob1.matched_keywords) if prob1.matched_keywords else set()
    kw2 = set(prob2.matched_keywords) if prob2.matched_keywords else set()

    if not kw1 or not kw2:
        return 0.0

    intersection = kw1 & kw2
    union = kw1 | kw2

    return len(intersection) / len(union) if union else 0.0


def is_catch_all_code(code: str) -> bool:
    """Check if code is a catch-all / generic code"""
    return code in CATCH_ALL_CODES


def filter_hierarchy_duplicates(
    problems: List,
    text: str,
    overlap_threshold: float = 0.5,
    verbose: bool = False
) -> Tuple[List, List]:
    """
    Filter hierarchy duplicates based on evidence overlap

    Args:
        problems: List[DetectedProblem]
        text: original case description
        overlap_threshold: minimum overlap to consider duplicate (default 0.5)
        verbose: print filtering details

    Returns:
        (kept_problems, filtered_problems)
    """
    if not problems:
        return problems, []

    # Build code index
    code_to_problem = {p.code: p for p in problems}
    codes = set(code_to_problem.keys())

    filtered = []
    to_remove = set()

    # Check each parent-child pair
    for parent_code in codes:
        if parent_code in to_remove:
            continue

        children = get_child_codes(parent_code)
        detected_children = [c for c in children if c in codes and c not in to_remove]

        if not detected_children:
            continue

        parent_prob = code_to_problem[parent_code]

        # Check each child
        for child_code in detected_children:
            child_prob = code_to_problem[child_code]

            # Calculate evidence overlap
            overlap = calculate_evidence_overlap(parent_prob, child_prob)

            if overlap >= overlap_threshold:
                # High overlap → same problem, prefer child (more specific)
                if verbose:
                    print(f"  ⚠️  P8-Hierarchy: [{parent_code}] suppressed by child [{child_code}] (overlap={overlap:.2f})")

                to_remove.add(parent_code)
                filtered.append(parent_prob)
                break  # Don't check other children once parent is removed

    # Also check catch-all codes vs specific siblings
    for catch_all in CATCH_ALL_CODES & codes:
        if catch_all in to_remove:
            continue

        # Find siblings (same parent)
        siblings = []
        for parent, children in HIERARCHY_RELATIONSHIPS.items():
            if catch_all in children:
                siblings = [c for c in children if c in codes and c != catch_all and c not in to_remove]
                break

        if not siblings:
            continue

        catch_all_prob = code_to_problem[catch_all]

        # If any specific sibling exists with high overlap, suppress catch-all
        for sibling_code in siblings:
            sibling_prob = code_to_problem[sibling_code]
            overlap = calculate_evidence_overlap(catch_all_prob, sibling_prob)

            if overlap >= overlap_threshold:
                if verbose:
                    print(f"  ⚠️  P8-Hierarchy: [{catch_all}] (catch-all) suppressed by specific [{sibling_code}] (overlap={overlap:.2f})")

                to_remove.add(catch_all)
                filtered.append(catch_all_prob)
                break

    # Return kept problems
    kept = [p for p in problems if p.code not in to_remove]

    if verbose and filtered:
        print(f"\n  📊 P8 filtered {len(filtered)} hierarchy duplicates")

    return kept, filtered


def analyze_hierarchy_patterns(problems: List) -> Dict:
    """Analyze hierarchy patterns for debugging"""
    code_to_problem = {p.code: p for p in problems}
    codes = set(code_to_problem.keys())

    parent_child_pairs = []
    catch_all_with_specific = []

    # Find parent-child co-occurrences
    for parent_code in codes:
        children = get_child_codes(parent_code)
        detected_children = [c for c in children if c in codes]
        if detected_children:
            parent_child_pairs.append((parent_code, detected_children))

    # Find catch-all with specific siblings
    for catch_all in CATCH_ALL_CODES & codes:
        for parent, children in HIERARCHY_RELATIONSHIPS.items():
            if catch_all in children:
                siblings = [c for c in children if c in codes and c != catch_all]
                if siblings:
                    catch_all_with_specific.append((catch_all, siblings))
                break

    return {
        'total_problems': len(problems),
        'parent_child_pairs': parent_child_pairs,
        'catch_all_with_specific': catch_all_with_specific,
    }
