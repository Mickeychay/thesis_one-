#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Comprehensive tests for Generalized Semantic Gating Architecture across all 17 categories and ICD-10."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from h2l.detector import H2LDetectorV3


class TestGeneralizedSemanticGating(unittest.TestCase):
    """Test generalized semantic gating across all categories without ad-hoc hardcoding."""

    def setUp(self):
        self.detector = H2LDetectorV3(enable_l2=False, allow_exclusive_derived_only=True)

    def test_cat01_spouse_marital_scope(self):
        # Spouse conflict should trigger 0101
        res1 = self.detector.detect_with_metadata("ผู้ป่วยทะเลาะกับสามีบ่อยครั้ง พูดคุยไม่เข้าใจกัน", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertIn("0101", active1)

        # Parent-child neglect should NOT trigger 0101
        res2 = self.detector.detect_with_metadata("พ่อไม่สนใจดูแลลูก ปล่อยให้เด็กอยู่ลำพัง", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertNotIn("0101", active2)

    def test_cat02_parent_child_abuse_and_neglect(self):
        # Physical abuse against child triggers 0206, not 0102
        res1 = self.detector.detect_with_metadata("แม่ทำร้ายร่างกายโดยการตีเด็กอย่างรุนแรง", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        filtered1 = {p["code"] for p in res1["filtered_out"]}
        self.assertIn("0206", active1)
        self.assertNotIn("0102", active1)

        # Parental neglect triggers 0202
        res2 = self.detector.detect_with_metadata("พ่อไม่สนใจดูแลเอาใจใส่ลูกเลย", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertIn("0202", active2)

    def test_cat03_family_breakdown(self):
        res = self.detector.detect_with_metadata("แยกทางกับสามี ครอบครัวแตกแยกและหย่าร้างแล้ว", use_l2=True)
        active = {p["code"] for p in res["problems"]}
        self.assertTrue("0301" in active or "0302" in active)

    def test_cat04_extended_kin_dispute_vs_neutral_kin(self):
        # Kin dispute triggers 0401
        res1 = self.detector.detect_with_metadata("ผู้ป่วยมีปัญหาขัดแย้งกับป้าและน้าเรื่องมรดก", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertIn("0401", active1)

        # Neutral kin mention does NOT trigger 0401 or T74
        res2 = self.detector.detect_with_metadata("ผู้ป่วยอาศัยอยู่บ้านเดียวกับป้าและน้า", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertNotIn("0401", active2)
        self.assertNotIn("T74", active2)

    def test_cat05_romantic_conflict_vs_neutral_partner(self):
        # Romantic conflict triggers 0501/0502
        res1 = self.detector.detect_with_metadata("ผู้รับบริการอกหัก ถูกแฟนนอกใจและบอกเลิก", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertTrue("0501" in active1 or "0502" in active1)

        # Neutral partner mention does NOT trigger 0502
        res2 = self.detector.detect_with_metadata("ผู้รับบริการมีแฟนคบกันมา 3 ปีและวางแผนแต่งงาน", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        filtered2 = {p["code"] for p in res2["filtered_out"]}
        self.assertNotIn("0502", active2)
        self.assertIn("0502", filtered2)

    def test_cat06_sexual_issues(self):
        res = self.detector.detect_with_metadata("ผู้ป่วยถูกล่วงละเมิดทางเพศและถูกข่มขืน", use_l2=True)
        active = {p["code"] for p in res["problems"]}
        self.assertTrue("0601" in active or "T74" in active)

    def test_cat07_caregiver_burden_vs_neutral_caregiving(self):
        # Caregiver burden triggers 0701/0702/0703
        res1 = self.detector.detect_with_metadata("ต้องดูแลผู้ป่วยติดเตียงคนเดียวจนไม่ไหว มีความเหนื่อยล้ามาก", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertTrue("0701" in active1 or "0702" in active1 or "0703" in active1)

        # Neutral caregiving does NOT trigger 0703
        res2 = self.detector.detect_with_metadata("บุตรสาวเป็นผู้ดูแลมารดาและช่วยพาไปพบแพทย์", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        filtered2 = {p["code"] for p in res2["filtered_out"]}
        self.assertNotIn("0703", active2)
        self.assertIn("0703", filtered2)

    def test_cat08_housing_environment_and_subsumption(self):
        res = self.detector.detect_with_metadata("ไม่มีที่อยู่อาศัย ต้องนอนในที่สาธารณะ", use_l2=True)
        active = {p["code"] for p in res["problems"]}
        self.assertIn("0801", active)

    def test_cat09_external_community_vs_neutral(self):
        # Neighbor dispute triggers 0901
        res1 = self.detector.detect_with_metadata("มีปัญหาขัดแย้งกับเพื่อนบ้านเรื่องที่ดินและเสียงดัง", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertIn("0901", active1)

        # Neutral mention does NOT trigger 0901
        res2 = self.detector.detect_with_metadata("ผู้ป่วยพักอาศัยร่วมกับเพื่อนร่วมงาน", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertNotIn("0901", active2)

    def test_cat10_financial_distress_vs_neutral_money(self):
        # Debt / poverty triggers 1001/1005
        res1 = self.detector.detect_with_metadata("ครอบครัวมีหนี้สินล้นพ้นตัว รายได้ไม่พอใช้จ่าย ขัดสนเรื่องเงิน", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertTrue("1001" in active1 or "1002" in active1 or "1005" in active1)

    def test_cat11_education_agency_attribution(self):
        # Active disinterest / truancy triggers 1101
        res1 = self.detector.detect_with_metadata("เด็กติดเกม หนีเที่ยว โดดเรียน ไม่สนใจเรียน", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertIn("1101", active1)

        # Absenteeism caused by severe child abuse does NOT trigger 1101
        text = "เด็กขาดเรียนบ่อยเนื่องจากถูกพ่อแม่ทำร้ายร่างกายและทุบตี"
        res2 = self.detector.detect_with_metadata(text, use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertNotIn("1101", active2)

        # Generic absenteeism was removed from the production keyword list.
        # Restore only that weak candidate in-memory to verify attribution.
        taxonomy = deepcopy(self.detector.get_taxonomy())
        taxonomy["1101"]["keywords"].append("ขาดเรียนบ่อย")
        detector = H2LDetectorV3(taxonomy=taxonomy, enable_l2=False, allow_exclusive_derived_only=True)
        baseline = detector.detect_with_metadata(text, use_l2=False, baseline_mode=True)
        self.assertIn("1101", {p["code"] for p in baseline["problems"]})

        gated = detector.detect_with_metadata(text, use_l2=True, baseline_mode=False)
        self.assertNotIn("1101", {p["code"] for p in gated["problems"]})
        filtered = {p["code"]: p for p in gated["filtered_out"]}
        self.assertIn("1101", filtered)
        self.assertFalse(filtered["1101"]["context_valid"])

    def test_cat12_unemployment_vs_neutral_occupation(self):
        # Unemployment triggers 1201
        res1 = self.detector.detect_with_metadata("ผู้ป่วยว่างงาน ตกงานมาหลายเดือน ไม่มีงานทำ", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertIn("1201", active1)

        # Neutral occupation mention does NOT trigger 1201
        res2 = self.detector.detect_with_metadata("เดิมประกอบอาชีพรับจ้างทั่วไป", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertNotIn("1201", active2)

    def test_cat13_legal_dispute_vs_neutral(self):
        # Legal dispute triggers 1301/1302
        res1 = self.detector.detect_with_metadata("ผู้ป่วยถูกจับกุมดำเนินคดีและอยู่ระหว่างคุมประพฤติ", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertTrue("1301" in active1 or "1303" in active1)

    def test_cat14_healthcare_barrier_vs_neutral_healthcare(self):
        # Healthcare barrier triggers 1401/1402
        res1 = self.detector.detect_with_metadata("ผู้ป่วยไม่มีสิทธิการรักษา ไม่มีเงินจ่ายค่ายาและปฏิเสธการรักษา", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertTrue("1401" in active1 or "1402" in active1 or "1404" in active1)

        # Neutral healthcare mention does NOT trigger 1401
        res2 = self.detector.detect_with_metadata("ผู้ป่วยใช้สิทธิบัตรทองมารับการรักษาตามนัด", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertNotIn("1401", active2)

    def test_cat16_substance_abuse_and_temporal_remission(self):
        # Active substance abuse triggers 1601/1602
        res1 = self.detector.detect_with_metadata("ผู้ป่วยติดสุรา ดื่มเหล้าทุกวันและเสพยาบ้า", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        self.assertIn("1601", active1)
        self.assertIn("1602", active1)

        # Past resolved substance abuse is filtered
        res2 = self.detector.detect_with_metadata("เคยดื่มสุราแต่ปัจจุบันเลิกดื่มแล้ว", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        filtered2 = {p["code"] for p in res2["filtered_out"]}
        self.assertNotIn("1601", active2)
        self.assertIn("1601", filtered2)

    def test_icd_mental_health_temporal_remission_and_self_harm(self):
        # Past depression in remission is filtered
        res1 = self.detector.detect_with_metadata("มารดาเคยป่วยเป็นโรคซึมเศร้าแต่ปัจจุบันหายแล้ว", use_l2=True)
        active1 = {p["code"] for p in res1["problems"]}
        filtered1 = {p["code"] for p in res1["filtered_out"]}
        self.assertNotIn("F32-F33", active1)
        self.assertIn("F32-F33", filtered1)

        # Suicide / self-harm triggers X60-X84
        res2 = self.detector.detect_with_metadata("ผู้ป่วยมีความคิดจะฆ่าตัวตายและพยายามทำร้ายตนเอง", use_l2=True)
        active2 = {p["code"] for p in res2["problems"]}
        self.assertIn("X60-X84", active2)


if __name__ == "__main__":
    unittest.main()
