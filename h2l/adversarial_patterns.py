#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Adversarial Pattern Library
============================
รวม patterns ที่ท้าทายระบบและวิธีจัดการ

หลักการ:
1. แต่ละ pattern มี: ตัวอย่างเคส, false positive ที่คาดว่าจะเกิด, วิธีแก้
2. ใช้สร้าง test cases อัตโนมัติ
3. ใช้ปรับปรุง context rules แบบเป็นระบบ
"""

from typing import Dict, List, Tuple, Any

# ==============================================================================
# PATTERN 1: TEMPORAL CONFUSION (อดีต vs ปัจจุบัน)
# ==============================================================================

TEMPORAL_PATTERNS = {
    "past_resolved": {
        "description": "ปัญหาในอดีตที่แก้ไขแล้ว แต่ระบบยังตรวจจับ",
        "markers": [
            "เคย...แต่...ไม่ได้ทำ",
            "เมื่อ X ปี/เดือน/วันที่แล้ว",
            "หายแล้ว", "หายดีแล้ว", "ดีขึ้นแล้ว",
            "ได้รับการรักษาจนหาย",
            "ปัจจุบันไม่มีปัญหาแล้ว",
            "ไม่ได้...อีกแล้ว",
        ],
        "example_cases": [
            {
                "text": "คุณยายเคยป่วยเป็นโรคซึมเศร้าเมื่อ 5 ปีที่แล้ว แต่ปัจจุบันหายดีแล้ว",
                "should_not_detect": ["F32", "F41"],
                "reason": "เป็นอดีตที่แก้ไขแล้ว"
            },
            {
                "text": "ผู้ป่วยเคยคิดจะฆ่าตัวตายตอนอายุ 20 แต่ตอนนี้อายุ 50 แล้วไม่มีปัญหา",
                "should_not_detect": ["X60-X84"],
                "reason": "อดีตไกล 30 ปี และระบุว่าไม่มีปัญหาแล้ว"
            },
            {
                "text": "เคยถูกสามีทุบตีแต่หย่ากันไปแล้ว 10 ปี ปัจจุบันใช้ชีวิตปกติ",
                "should_not_detect": ["0102", "T74"],
                "reason": "อดีตและสถานการณ์เปลี่ยนไปแล้ว (หย่า)"
            }
        ],
        "validation_logic": {
            "function": "_check_temporal_context",
            "confidence_penalty": 0.85,  # ลดเหลือ 15% ถ้าพบ marker
            "action": "filter_out"
        }
    },

    "past_ongoing_mixed": {
        "description": "มีทั้งปัญหาอดีต (แก้แล้ว) และปัญหาปัจจุบัน (ยังอยู่) ในข้อความเดียวกัน",
        "markers": [
            "เคย...แต่ตอนนี้...",
            "แต่ปัจจุบัน...",
            "ขณะนี้...",
            "ยังคง...", "ยัง...อยู่",
        ],
        "example_cases": [
            {
                "text": "คุณแม่เคยป่วยเป็นโรคซึมเศร้าแต่หายแล้ว แต่ปัจจุบันลูกสาวกำลังป่วยเป็นโรคเดียวกัน",
                "should_detect": ["F32"],  # สำหรับลูกสาว
                "should_not_detect": [],  # F32 ของแม่ไม่ควรนับ
                "reason": "ต้องแยก actor: แม่ (อดีต) vs ลูก (ปัจจุบัน)"
            },
            {
                "text": "เคยถูกพ่อทำร้ายแต่พ่อเสียชีวิตไปแล้ว ตอนนี้แม่เลี้ยงทำร้ายแทน",
                "should_detect": ["0206"],  # แม่เลี้ยงทำร้าย (ปัจจุบัน)
                "should_not_detect": [],
                "reason": "พ่อ (อดีต/เสียชีวิต) vs แม่เลี้ยง (ปัจจุบัน)"
            }
        ],
        "validation_logic": {
            "function": "_check_temporal_actor_separation",
            "requires": "actor_tracking",
            "action": "separate_by_timeframe_and_actor"
        }
    }
}

# ==============================================================================
# PATTERN 2: ACTOR CONFUSION (ใครทำอะไรกับใคร)
# ==============================================================================

ACTOR_PATTERNS = {
    "parent_child_vs_spouse": {
        "description": "สับสนระหว่างความรุนแรงพ่อแม่-ลูก vs คู่สมรส",
        "conflicting_codes": [
            ("0102", "0206"),  # คู่สมรส vs พ่อแม่-ลูก
            ("0206", "0202"),  # ทารุณกรรมต่อบุตร vs ปัญหาพฤติกรรมบุตร
        ],
        "example_cases": [
            {
                "text": "แม่ของเด็กทำร้ายลูกของตนเป็นประจำ",
                "should_detect": ["0206"],
                "should_not_detect": ["0102"],
                "actors": {"perpetrator": "แม่", "victim": "ลูก", "relationship": "parent_child"}
            },
            {
                "text": "สามีทุบตีภรรยาหลังดื่มเหล้า",
                "should_detect": ["0102"],
                "should_not_detect": ["0206"],
                "actors": {"perpetrator": "สามี", "victim": "ภรรยา", "relationship": "spouse"}
            },
            {
                "text": "พ่อเลี้ยงทำร้ายลูกเลี้ยงของตนเอง",
                "should_detect": ["0206"],
                "should_not_detect": ["0102"],
                "actors": {"perpetrator": "พ่อเลี้ยง", "victim": "ลูกเลี้ยง", "relationship": "parent_child"}
            }
        ],
        "validation_logic": {
            "function": "_check_actor_relationship",
            "requires": "relationship_extraction",
            "action": "match_code_to_relationship"
        }
    },

    "self_vs_other": {
        "description": "สับสนระหว่างทำร้ายตัวเอง vs ถูกคนอื่นทำร้าย",
        "conflicting_codes": [
            ("X60-X84", "T74"),  # ฆ่าตัวตาย vs ทารุณกรรม
            ("X60-X84", "0102"),  # ฆ่าตัวตาย vs ความรุนแรงคู่สมรส
        ],
        "example_cases": [
            {
                "text": "คุณแม่คิดจะฆ่าตัวตายเพราะไม่ไหวแล้ว",
                "should_detect": ["X60-X84"],
                "should_not_detect": ["T74", "0102"],
                "actors": {"perpetrator": "self", "victim": "self"}
            },
            {
                "text": "สามีบีบคอจนเกือบตาย",
                "should_detect": ["0102"],
                "should_not_detect": ["X60-X84"],
                "actors": {"perpetrator": "สามี", "victim": "implied_self"}
            },
            {
                "text": "ผู้ป่วยเล่าว่าตัวเองทำร้ายตัวเองด้วยการกรีดแขน",
                "should_detect": ["X60-X84"],
                "should_not_detect": ["T74"],
                "actors": {"perpetrator": "self", "victim": "self", "method": "self_harm"}
            }
        ]
    },

    "multi_actor_scenarios": {
        "description": "มีหลาย actors และหลายปัญหาพร้อมกัน",
        "example_cases": [
            {
                "text": "สามีทำร้ายภรรยา และภรรยาก็ทำร้ายลูกตามด้วย",
                "should_detect": ["0102", "0206"],
                "actors": [
                    {"perpetrator": "สามี", "victim": "ภรรยา", "code": "0102"},
                    {"perpetrator": "ภรรยา", "victim": "ลูก", "code": "0206"}
                ]
            },
            {
                "text": "ปู่ย่าทอดทิ้งหลาน และหลานถูกเพื่อนบ้านล่วงละเมิดทางเพศ",
                "should_detect": ["0208", "T74"],
                "actors": [
                    {"perpetrator": "ปู่ย่า", "victim": "หลาน", "code": "0208", "type": "neglect"},
                    {"perpetrator": "เพื่อนบ้าน", "victim": "หลาน", "code": "T74", "type": "sexual_abuse"}
                ]
            }
        ]
    },

    "parental_neglect_vs_marital_communication": {
        "description": "การแยกแยะระหว่างการละเลยการดูแลบุตร (0202) กับปัญหาการสื่อสารคู่สมรส (0101)",
        "conflicting_codes": [("0202", "0101")],
        "example_cases": [
            {
                "text": "พ่อไม่สนใจและปล่อยปละละเลยลูก ไม่ยอมดูแล",
                "should_detect": ["0202"],
                "should_not_detect": ["0101"],
                "reason": "พ่อไม่สนใจสะท้อนการละเลยบุตรในบริบทพ่อแม่-ลูก ไม่ใช่ปัญหาการสื่อสารระหว่างคู่สมรส"
            },
            {
                "text": "สามีภรรยาไม่สนใจกัน ไม่พูดคุยกันมาหลายเดือน",
                "should_detect": ["0101"],
                "should_not_detect": ["0202"],
                "reason": "ไม่สนใจกันในบริบทคู่สมรสสะท้อนปัญหาการสื่อสาร/ความสัมพันธ์คู่สมรส"
            }
        ]
    },

    "absenteeism_vs_disinterest": {
        "description": "การขาดเรียนเพราะถูกทำร้าย/ปัจจัยภายนอก vs พฤติกรรมไม่สนใจเรียน (1101)",
        "conflicting_codes": [("0206", "1101"), ("1005", "1101")],
        "example_cases": [
            {
                "text": "เด็กถูกทำร้ายร่างกายและถูกตีเป็นประจำจึงขาดเรียนบ่อย",
                "should_detect": ["0206"],
                "should_not_detect": ["1101"],
                "reason": "ขาดเรียนเพราะถูกทารุณกรรม ไม่ใช่เจตนาไม่สนใจเรียนของเด็กเอง"
            },
            {
                "text": "เด็กติดเกม ไม่อยากเรียน และหนีเรียนเป็นประจำ",
                "should_detect": ["1101"],
                "should_not_detect": [],
                "reason": "พฤติกรรมไม่สนใจเรียนโดยตรงและมีเจตนาปฏิเสธการเรียน"
            }
        ]
    },

    "complex_child_abuse_multi_problem": {
        "description": "เคสสหปัญหาความรุนแรงต่อเด็ก การละเลย ประวัติจิตเวชเดิม และการขาดเรียน",
        "example_cases": [
            {
                "text": "ยายแจ้งว่ามารดาเคยป่วยเป็นโรคซึมเศร้าแต่ปัจจุบันหายแล้ว และยังมีการทำร้ายร่างกายโดยการตีเด็กอยู่ พ่อไม่สนใจและติดสุราสารเสพติด เด็กขาดเรียนบ่อย",
                "should_detect": ["0206", "0202"],
                "should_not_detect": ["0102", "0101", "1101", "F32"],
                "reason": "ทารุณกรรมต่อบุตร (0206) เป็นปัญหาหลัก, พ่อไม่สนใจ (0202), ไม่สรุป 1101/0101/0102/F32"
            }
        ]
    }
}

# ==============================================================================
# PATTERN 3: NEGATION COMPLEXITY (การปฏิเสธซับซ้อน)
# ==============================================================================

NEGATION_PATTERNS = {
    "double_negation": {
        "description": "การปฏิเสธซ้อน เช่น 'ไม่ได้ไม่มี' = มี",
        "example_cases": [
            {
                "text": "ไม่ใช่ว่าไม่มีปัญหาทางการเงิน แต่ก็ไม่ถึงกับล้มละลาย",
                "should_detect": ["1001"],  # มีปัญหาทางการเงิน (บางส่วน)
                "negation_type": "partial_negation"
            }
        ]
    },

    "implicit_negation": {
        "description": "การปฏิเสธโดยปริยาย ไม่ใช่คำว่า 'ไม่'",
        "markers": [
            "ปฏิเสธ", "ไม่ยอมรับ", "ไม่จริง",
            "แกล้งทำ", "โกหก", "เล่าไม่จริง",
            "ไม่เคย", "ไม่มีทาง"
        ],
        "example_cases": [
            {
                "text": "ผู้ป่วยปฏิเสธว่าตนดื่มเหล้า แต่ญาติยืนยันว่าดื่มทุกวัน",
                "should_detect": ["1601"],  # ปัญหาสุรา (ญาติยืนยัน)
                "confidence_adjustment": "increase_from_third_party_confirmation"
            },
            {
                "text": "แม่บอกว่าลูกไม่เคยถูกทำร้าย แต่ตรวจร่างกายพบรอยฟกช้ำ",
                "should_detect": ["0206"],  # หลักฐานทางกายปฏิเสธคำให้การ
                "evidence_type": "physical_contradicts_verbal"
            }
        ]
    },

    "conditional_negation": {
        "description": "ปฏิเสธแบบมีเงื่อนไข 'ถ้า...ก็ไม่'",
        "example_cases": [
            {
                "text": "ถ้ามีเงินพอก็คงไม่ต้องมาขอความช่วยเหลือ",
                "should_detect": ["1001"],  # บอกโดยปริยายว่าไม่มีเงินพอ
                "logic_type": "counterfactual_implies_problem"
            }
        ]
    }
}

# ==============================================================================
# PATTERN 4: AMBIGUOUS CONTEXT (บริบทคลุมเครือ)
# ==============================================================================

AMBIGUITY_PATTERNS = {
    "vague_pronouns": {
        "description": "ใช้สรรพนามคลุมเครือ ไม่ชัดว่าหมายถึงใคร",
        "example_cases": [
            {
                "text": "เขาทำร้ายเธอ และเธอก็ทำร้ายเขากลับ",
                "ambiguity": "ไม่ทราบว่า 'เขา'/'เธอ' คือใคร - คู่สมรส? พ่อแม่-ลูก?",
                "resolution": "requires_additional_context"
            },
            {
                "text": "รายนี้ถูกคนในครอบครัวทำร้าย",
                "ambiguity": "'คนในครอบครัว' กว้างเกินไป",
                "possible_codes": ["0102", "0206", "0204"],
                "resolution": "flag_for_L2_clarification"
            }
        ]
    },

    "cultural_euphemisms": {
        "description": "ใช้สำนวนหรือการพูดอ้อม ไม่กล้าพูดตรง",
        "example_cases": [
            {
                "text": "สามีชอบมีน้ำหนักมือ",
                "actual_meaning": "สามีทำร้ายร่างกาย",
                "should_detect": ["0102"],
                "requires": "euphemism_dictionary"
            },
            {
                "text": "ลูกชายทำตัวไม่เหมาะสม",
                "ambiguity": "'ไม่เหมาะสม' อาจหมายถึงอะไรก็ได้",
                "resolution": "too_vague_without_context"
            }
        ]
    }
}

# ==============================================================================
# PATTERN 5: CO-OCCURRING PROBLEMS (ปัญหาที่มักเกิดร่วมกัน)
# ==============================================================================

CO_OCCURRENCE_PATTERNS = {
    "domestic_violence_suicide": {
        "description": "ความรุนแรงในครอบครัว + คิดฆ่าตัวตาย",
        "typical_codes": ["0102", "X60-X84"],
        "example": "สามีทำร้าย ภรรยาคิดจะฆ่าตัวตายเพราะทนไม่ไหว",
        "validation": "both_should_be_detected_separately"
    },

    "poverty_health": {
        "description": "ปัญหาความยากจน + ปัญหาสุขภาพ",
        "typical_codes": ["0901", "F32", "I10"],
        "cascade_effect": "ยากจน → ไม่ได้รับการรักษา → สุขภาพแย่"
    }
}

# ==============================================================================
# VALIDATION STRATEGIES
# ==============================================================================

VALIDATION_STRATEGIES = {
    "temporal": {
        "markers_to_check": TEMPORAL_PATTERNS["past_resolved"]["markers"],
        "confidence_penalty": 0.85,
        "action": "filter_if_past_resolved"
    },

    "actor_relationship": {
        "parent_child_indicators": {
            "parents": ["พ่อ", "แม่", "บิดา", "มารดา", "ผู้ปกครอง", "พ่อเลี้ยง", "แม่เลี้ยง"],
            "children": ["ลูก", "บุตร", "ทารก", "เด็ก", "หลาน"]
        },
        "spouse_indicators": ["สามี", "ภรรยา", "คู่สมรส", "แฟน", "ผัว", "เมีย"],
        "action": "match_violence_to_relationship"
    },

    "evidence_triangulation": {
        "description": "ใช้หลักฐานจากหลายแหล่งมายืนยัน",
        "sources": ["verbal", "physical_exam", "document", "third_party"],
        "rules": [
            "ถ้าคำบอกเล่า + หลักฐานทางกาย ขัดแย้งกัน → เชื่อหลักฐานทางกาย",
            "ถ้าคำให้การ + บุคคลที่สาม ขัดแย้งกัน → ต้องการ L2 validation"
        ]
    }
}

def get_pattern_library() -> Dict[str, Any]:
    """Return all adversarial patterns for reference."""
    return {
        "temporal": TEMPORAL_PATTERNS,
        "actor": ACTOR_PATTERNS,
        "negation": NEGATION_PATTERNS,
        "ambiguity": AMBIGUITY_PATTERNS,
        "co_occurrence": CO_OCCURRENCE_PATTERNS,
        "validation_strategies": VALIDATION_STRATEGIES
    }

def generate_adversarial_test_cases() -> List[Dict[str, Any]]:
    """Generate test cases from all patterns."""
    test_cases = []

    # From temporal patterns
    for pattern_name, pattern_data in TEMPORAL_PATTERNS.items():
        for example in pattern_data.get("example_cases", []):
            test_cases.append({
                "case_id": f"ADV_TEMPORAL_{pattern_name.upper()}_{len(test_cases)+1}",
                "case_description": example["text"],
                "expected_to_avoid": example.get("should_not_detect", []),
                "expected_to_detect": example.get("should_detect", []),
                "pattern_type": "temporal",
                "pattern_name": pattern_name,
                "reason": example.get("reason", "")
            })

    # From actor patterns
    for pattern_name, pattern_data in ACTOR_PATTERNS.items():
        for example in pattern_data.get("example_cases", []):
            test_cases.append({
                "case_id": f"ADV_ACTOR_{pattern_name.upper()}_{len(test_cases)+1}",
                "case_description": example["text"],
                "expected_to_avoid": example.get("should_not_detect", []),
                "expected_to_detect": example.get("should_detect", []),
                "pattern_type": "actor",
                "pattern_name": pattern_name,
                "actors": example.get("actors", {})
            })

    return test_cases
