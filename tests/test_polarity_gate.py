#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for sentence-polarity candidate gating."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.main import _apply_polarity_gate, _candidate_polarity_signal, _sentence_profile


class TestPolarityGate(unittest.TestCase):
    def test_negation_targets_self_harm_but_not_stress_clause(self):
        text = "ผู้ป่วยปฏิเสธการทำร้ายตัวเอง แต่ยอมรับว่ามีความเครียดสูงจากภาระหนี้สิน"
        profile = _sentence_profile(text)

        self_harm = {
            "code": "X60-X84",
            "confidence": 0.426,
            "matched_keywords": ["ทำร้ายตัวเอง"],
        }
        stress = {
            "code": "F43.2",
            "confidence": 0.2845,
            "matched_keywords": ["ความเครียด", "เครียด"],
        }

        self_harm_signal = _candidate_polarity_signal(self_harm, text, profile)
        stress_signal = _candidate_polarity_signal(stress, text, profile)

        self.assertTrue(self_harm_signal["negated"])
        self.assertEqual(self_harm_signal["gate"], 0.4)
        self.assertFalse(stress_signal["negated"])
        self.assertEqual(stress_signal["gate"], 1.0)

    def test_negated_passive_violence_is_filtered_but_stress_is_kept(self):
        text = "ผู้ป่วยไม่ได้ถูกทำร้าย แต่มีความเครียดสะสมจากหนี้สิน"
        profile = _sentence_profile(text)
        problems = [
            {
                "code": "T74",
                "name": "กลุ่มอาการจากการถูกทารุณกรรม",
                "confidence": 0.6557,
                "matched_keywords": ["ทำร้าย"],
                "context_valid": True,
            },
            {
                "code": "F43.2",
                "name": "Adjustment Disorder",
                "confidence": 0.6908,
                "matched_keywords": ["ความเครียด", "เครียด"],
                "context_valid": True,
            },
        ]

        kept, filtered = _apply_polarity_gate(text, problems, [], profile, enabled=True)

        kept_codes = [item["code"] for item in kept]
        filtered_codes = [item["code"] for item in filtered]

        self.assertEqual(kept_codes, ["F43.2"])
        self.assertIn("T74", filtered_codes)

    def test_positive_case_keeps_gate_at_one(self):
        text = "เด็กหญิงถูกแม่ดุด่าเป็นประจำ ครอบครัวรายได้น้อย เครียดมากและไม่อยากไปโรงเรียน"
        profile = _sentence_profile(text)
        item = {
            "code": "F43.2",
            "confidence": 0.7702,
            "matched_keywords": ["เครียดมาก", "เครียด"],
        }

        signal = _candidate_polarity_signal(item, text, profile)

        self.assertFalse(signal["negated"])
        self.assertEqual(signal["gate"], 1.0)

    def test_long_complement_wa_negation_blocks_substance_history(self):
        text = "ไม่พบหลักฐานว่าผู้รับบริการมีประวัติติดสารเสพติด"
        profile = _sentence_profile(text)
        item = {
            "code": "F19",
            "confidence": 0.7,
            "matched_keywords": ["ติดสารเสพติด"],
        }

        signal = _candidate_polarity_signal(item, text, profile)

        self.assertTrue(signal["negated"])
        self.assertEqual(signal["gate"], 0.4)

    def test_substance_denials_are_not_bypassed_by_hardship_list(self):
        text = "ผู้ดูแลยืนยันว่าไม่ดื่มสุราและไม่มีปัญหาแอลกอฮอล์"
        profile = _sentence_profile(text)
        item = {
            "code": "F10",
            "confidence": 0.7,
            "matched_keywords": ["ดื่มสุรา", "แอลกอฮอล์"],
        }

        signal = _candidate_polarity_signal(item, text, profile)

        self.assertTrue(signal["negated"])
        self.assertEqual(signal["gate"], 0.4)

    def test_newly_added_hardship_idioms_stay_unnegated(self):
        tuition_text = "ผู้ป่วยมีปัญหาการเงิน ไม่สามารถจ่ายค่าเล่าเรียนบุตรได้"
        tuition_signal = _candidate_polarity_signal(
            {"code": "1102", "category": "11: ปัญหาการศึกษา", "confidence": 0.7, "matched_keywords": ["ค่าเล่าเรียน"]},
            tuition_text,
            _sentence_profile(tuition_text),
        )
        self.assertFalse(tuition_signal["negated"])
        self.assertEqual(tuition_signal["gate"], 1.0)

        abuse_text = "ผู้เสียหายไม่กล้าแจ้งความเรื่องถูกทำร้าย"
        abuse_signal = _candidate_polarity_signal(
            {"code": "0206", "confidence": 0.7, "matched_keywords": ["ทำร้าย"]},
            abuse_text,
            _sentence_profile(abuse_text),
        )
        self.assertFalse(abuse_signal["negated"])
        self.assertEqual(abuse_signal["gate"], 1.0)

    def test_abstract_head_overlap_negates_positive_phrased_keyword(self):
        text = "ผู้ป่วยไม่มีปัญหาทางการเงิน"
        signal = _candidate_polarity_signal(
            {"code": "1001", "confidence": 0.7, "matched_keywords": ["มีปัญหาทางการเงิน"]},
            text,
            _sentence_profile(text),
        )
        self.assertTrue(signal["negated"])
        self.assertEqual(signal["gate"], 0.4)


if __name__ == "__main__":
    unittest.main()
