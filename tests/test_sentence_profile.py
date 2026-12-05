#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for sentence actor/target/action extraction."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.main import _sanitize_pii, _sentence_profile


class TestSentenceProfile(unittest.TestCase):
    def test_peer_bullying_does_not_promote_later_parents_to_agents(self):
        text = (
            "[PERSON] 14 ปี ม.2 เข้ารักษาจากบาดแผลที่ข้อมือ "
            "(รอยกรีดตื้นๆ หลายเส้น) บอกว่าตัดเองเพราะเครียด "
            "ถูกเพื่อนรังแก ด่าว่าเกย์ โพสต์รูปล้อเลียนในโซเชียล "
            "ไม่อยากไป[LOCATION] ไม่อยากกินข้าว บิดามารดาไม่รู้เรื่อง "
            "เพิ่งเห็นรอยตัดพอดี ช็อกมาก"
        )

        roles = _sentence_profile(text)["actor_roles"]

        self.assertEqual(roles["agents"], ["เพื่อน"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("รังแก", roles["actions"])
        self.assertIn("ด่าว่า", roles["actions"])
        self.assertIn("โพสต์รูปล้อเลียน", roles["actions"])
        self.assertNotIn("บิดา", roles["agents"])
        self.assertNotIn("มารดา", roles["agents"])

    def test_parent_abuse_keeps_parent_as_agent(self):
        roles = _sentence_profile("เด็กถูกแม่ดุด่าเป็นประจำ")["actor_roles"]

        self.assertEqual(roles["agents"], ["แม่"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("ดุด่า", roles["actions"])

    def test_pii_sanitizer_preserves_passive_child_abuse_clause(self):
        text = "เด็กหญิงถูกแม่ดุด่าเป็นประจำ ครอบครัวรายได้น้อย เครียดมากและไม่อยากไปโรงเรียน"
        sanitized, count = _sanitize_pii(text)
        roles = _sentence_profile(sanitized)["actor_roles"]

        self.assertEqual(count, 0)
        self.assertIn("เด็กหญิงถูกแม่ดุด่า", sanitized)
        self.assertEqual(roles["agents"], ["แม่"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("ดุด่า", roles["actions"])

    def test_pii_sanitizer_redacts_explicit_named_child_without_losing_context(self):
        sanitized, count = _sanitize_pii("เด็กหญิง สมศรี ถูกแม่ดุด่าเป็นประจำ")
        roles = _sentence_profile(sanitized)["actor_roles"]

        self.assertEqual(count, 1)
        self.assertIn("[PERSON] ถูกแม่ดุด่า", sanitized)
        self.assertEqual(roles["agents"], ["แม่"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("ดุด่า", roles["actions"])

    def test_common_passive_and_active_patterns(self):
        cases = [
            ("ภรรยาถูกสามีทำร้ายร่างกาย", ["สามี"], ["ภรรยา"], "ทำร้าย"),
            ("พ่อทำร้ายลูก", ["พ่อ"], ["ลูก"], "ทำร้าย"),
            ("ลูกทำร้ายแม่", ["ลูก"], ["แม่"], "ทำร้าย"),
            ("ผู้สูงอายุโดนลูกทอดทิ้งไม่ดูแล", ["ลูก"], ["ผู้สูงอายุ"], "ทอดทิ้ง"),
            ("นักเรียนถูกครูตีหน้าชั้นเรียน", ["ครู"], ["ผู้รับบริการ/เด็ก"], "ตี"),
        ]

        for text, expected_agents, expected_targets, expected_action in cases:
            with self.subTest(text=text):
                roles = _sentence_profile(text)["actor_roles"]
                self.assertEqual(roles["agents"], expected_agents)
                self.assertEqual(roles["targets"], expected_targets)
                self.assertIn(expected_action, roles["actions"])

    def test_self_harm_maps_subject_without_external_agent(self):
        roles = _sentence_profile("เด็กกรีดข้อมือตัวเองเพราะเครียด")["actor_roles"]

        self.assertEqual(roles["agents"], ["ตนเอง"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("กรีดข้อมือ", roles["actions"])

    def test_context_only_family_mentions_are_not_agents(self):
        roles = _sentence_profile("บิดามารดาไม่รู้เรื่อง เพิ่งเห็นรอยตัดพอดี ช็อกมาก")["actor_roles"]

        self.assertEqual(roles["agents"], [])
        self.assertEqual(roles["targets"], [])
        self.assertEqual(roles["actions"], [])

    def test_pronoun_reference_resolves_to_previous_parent(self):
        roles = _sentence_profile("มารดาเครียดมาก. เขาดุด่าเด็กเป็นประจำ")["actor_roles"]

        self.assertEqual(roles["agents"], ["มารดา"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("ดุด่า", roles["actions"])

    def test_pronoun_reference_resolves_to_previous_partner(self):
        roles = _sentence_profile("ผู้ป่วยมีสามี. เขาทุบตีภรรยาหลายครั้ง")["actor_roles"]

        self.assertEqual(roles["agents"], ["สามี"])
        self.assertEqual(roles["targets"], ["ภรรยา"])
        self.assertIn("ทุบตี", roles["actions"])

    def test_reporting_clause_prefers_sentence_subject_for_pronoun(self):
        roles = _sentence_profile("บิดาบอกมารดาว่า เขาดุด่าเด็กเป็นประจำ")["actor_roles"]

        self.assertEqual(roles["agents"], ["บิดา"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("ดุด่า", roles["actions"])

    def test_repeated_parent_mentions_do_not_merge_into_same_abuse_event(self):
        text = (
            "มารดามีโรคประจำตัว มารดาเคยตีเด็กหลายครั้งเพราะเครียด "
            "มารดาคนที่สามมาดูแลเรื่องอาหารและไม่เคยกล่าวถึงการตีเด็ก"
        )

        profile = _sentence_profile(text)
        roles = profile["actor_roles"]
        violence_events = [event for event in profile["events"] if event["event_type"] == "violence"]

        self.assertEqual(roles["agents"], ["มารดา"])
        self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
        self.assertIn("ตี", roles["actions"])
        self.assertEqual(len(violence_events), 1)
        self.assertEqual(violence_events[0]["target"], "ผู้รับบริการ/เด็ก")

    def test_actor_mentions_track_distinct_entity_instances_and_reference_links(self):
        profile = _sentence_profile("มารดาเครียดมาก. เขาดุด่าเด็กเป็นประจำ มารดาคนถัดมามาเยี่ยม")
        mentions = profile["actor_roles"]["mentions"]

        first_mother = next(mention for mention in mentions if mention["text"] == "มารดา" and mention["start"] == 0)
        pronoun = next(mention for mention in mentions if mention["text"] == "เขา")
        later_mother = next(mention for mention in mentions if mention["text"] == "มารดา" and mention["start"] > pronoun["start"])

        self.assertEqual(pronoun["entity_instance_id"], first_mother["entity_instance_id"])
        self.assertNotEqual(later_mother["entity_instance_id"], first_mother["entity_instance_id"])
        self.assertTrue(first_mother["mention_id"].startswith("m"))
        self.assertTrue(later_mother["mention_id"].startswith("m"))

    def test_event_keeps_support_mentions_and_action_spans(self):
        profile = _sentence_profile("มารดาดุด่าเด็กเป็นประจำ")
        event = next(event for event in profile["events"] if event["event_type"] == "emotional_abuse")

        self.assertEqual(event["agent_mentions"][0]["label"], "มารดา")
        self.assertEqual(event["target_mentions"][0]["label"], "ผู้รับบริการ/เด็ก")
        self.assertEqual(event["action_mentions"][0]["label"], "ดุด่า")
        self.assertTrue(any(span["kind"] == "action" for span in event["support_spans"]))

    def test_connected_parent_cluster_is_kept_without_pulling_earlier_unrelated_actor(self):
        profile = _sentence_profile("ยายมาหา พ่อกับแม่ดุด่าเด็กเป็นประจำ")
        event = next(event for event in profile["events"] if event["event_type"] == "emotional_abuse")

        self.assertEqual(event["agents"], ["พ่อ", "แม่"])
        self.assertEqual([mention["label"] for mention in event["agent_mentions"]], ["พ่อ", "แม่"])

    def test_reporter_informant_clause_attributes_perpetrator_not_reporter(self):
        cases = (
            (
                "เด็กถูกทำร้ายร่างกาย พยาบาลพบบาดแผล ญาติแจ้งว่าพ่อทำ พ่อเด็กมีประวัติใช้สารเสพติดร่วมด้วย",
                "พ่อ",
                ["ญาติ"],
                ["พยาบาล", "ญาติ"],
            ),
            (
                "นักเรียนถูกล่วงละเมิด เพื่อนแจ้งว่าครูฝึกทำ",
                "ครูฝึก",
                ["เพื่อน"],
                ["เพื่อน"],
            ),
        )
        for text, expected_agent, expected_speakers, expected_non_agents in cases:
            with self.subTest(text=text):
                profile = _sentence_profile(text)
                roles = profile["actor_roles"]
                self.assertEqual(roles["agents"], [expected_agent])
                self.assertEqual(roles["targets"], ["ผู้รับบริการ/เด็ก"])
                by_text = {mention["text"]: mention for mention in roles["mentions"]}
                for speaker_term in expected_speakers:
                    self.assertIn(speaker_term, by_text)
                    self.assertTrue(by_text[speaker_term]["is_reporter"])
                for non_agent in expected_non_agents:
                    self.assertIn(non_agent, by_text)
                    self.assertIn("reporter", by_text[non_agent]["roles"])
                    self.assertNotIn(non_agent, roles["agents"])

    def test_reporting_clause_pronoun_never_resolves_to_reporter(self):
        profile = _sentence_profile("ญาติแจ้งว่าพ่อทำร้ายเด็ก จากนั้นเขาหนีไป")
        roles = profile["actor_roles"]
        mentions = roles["mentions"]
        reporter = next(mention for mention in mentions if mention["text"] == "ญาติ")
        pronoun = next(mention for mention in mentions if mention["text"] == "เขา")

        self.assertEqual(roles["agents"], ["พ่อ"])
        self.assertTrue(reporter["is_reporter"])
        self.assertNotEqual(pronoun["entity_instance_id"], reporter["entity_instance_id"])

    def test_mutual_conflict_keeps_symmetric_participants_without_agent_target(self):
        profile = _sentence_profile("ภรรยาทะเลาะกับสามี")
        roles = profile["actor_roles"]
        mutual_events = [event for event in profile["events"] if event.get("pattern") == "mutual"]

        self.assertEqual(len(mutual_events), 1)
        self.assertEqual(roles["voice"], "mutual")
        self.assertEqual(roles["participants"], ["ภรรยา", "สามี"])
        self.assertEqual(roles["agents"], [])
        self.assertEqual(roles["targets"], [])

    def test_extended_kinship_and_non_child_client_subjects(self):
        kin_profile = _sentence_profile("ลุงล่วงละเมิดหลาน แม่แจ้งความ")
        self.assertEqual(kin_profile["actor_roles"]["agents"], ["ลุง"])
        self.assertEqual(kin_profile["actor_roles"]["targets"], ["หลาน"])

        elder_profile = _sentence_profile("ผู้สูงอายุถูกทอดทิ้ง ไม่มีคนดูแล")
        self.assertEqual(elder_profile["actor_roles"]["targets"], ["ผู้สูงอายุ"])
        self.assertIn("ทอดทิ้ง", elder_profile["actor_roles"]["actions"])

    def test_clause_scoped_self_or_harm_distinguishes_self_from_perpetrator(self):
        profile = _sentence_profile("เด็กเคยทำร้ายตัวเอง ต่อมาถูกพ่อกรีดแขน")
        events_by_pattern = {event["pattern"]: event for event in profile["events"]}

        self.assertEqual(profile["actor_roles"]["agents"], ["พ่อ"])
        self.assertIn("passive", events_by_pattern)
        self.assertEqual(events_by_pattern["passive"]["agents"], ["พ่อ"])
        self.assertEqual(events_by_pattern["passive"]["actions"], ["กรีด"])
        self.assertIn("self", events_by_pattern)
        self.assertEqual(events_by_pattern["self"]["actions"], ["ทำร้ายตัวเอง"])

    def test_thai_word_boundaries_prevent_compound_false_positives(self):
        for text in ("พยาบาลบรรยายอาการให้ญาติฟัง", "พ่อทำงานและทำอาหาร"):
            with self.subTest(text=text):
                profile = _sentence_profile(text)
                self.assertEqual(profile["events"], [])
                self.assertEqual(profile["actor_roles"]["agents"], [])
                self.assertEqual(profile["actor_roles"]["actions"], [])


class TestPiiSanitizerPreservesEvidence(unittest.TestCase):
    """Thai has no word spaces, so a greedy facility regex used to swallow the
    clause after the facility noun and silently drop clinical evidence. These
    cases pin the boundary: the facility noun and the following clause stay,
    only an actual proper name is masked.
    """

    def test_facility_noun_followed_by_clause_is_untouched(self):
        cases = (
            "ชายอายุ 70 ปี ติดเตียง ไม่มีญาติ ค้างโรงพยาบาล ต้องการการดูแลแบบประคับประคอง",
            "เด็กอายุ 10 ปี ไปโรงเรียน ไม่ได้หนีออกจากบ้าน และ ไม่ได้ไม่เรียนหนังสือ",
            "สอบถามพบว่าไม่ได้ไปโรงเรียนมาสองปีแล้ว เพราะตอนกลางวันต้องออกไปช่วยครอบครัว",
            "นายจ้างพาส่งโรงพยาบาลแล้วทิ้งไว้ ไม่กลับมารับ",
            "ไม่อยากไปโรงเรียน นอนไม่หลับ ไม่อยากกินข้าว",
            "มาผิดโรงพยาบาล (ไม่ใช่ รพ.ประจำ) ต้องจ่ายเงินเอง",
        )
        for text in cases:
            with self.subTest(text=text):
                sanitized, count = _sanitize_pii(text)
                self.assertEqual(sanitized, text)
                self.assertEqual(count, 0)

    def test_quantities_after_facility_noun_are_not_names(self):
        for text in ("มาโรงพยาบาล 3 แผนก เดือนละ 6 ครั้ง", "ห่างโรงพยาบาล 80 กิโลเมตร"):
            with self.subTest(text=text):
                sanitized, count = _sanitize_pii(text)
                self.assertEqual(sanitized, text)
                self.assertEqual(count, 0)

    def test_real_facility_names_are_still_masked(self):
        cases = (
            ("ผู้ป่วยรักษาที่โรงพยาบาลศิริราช อาการทรงตัว", "โรงพยาบาล[LOCATION]"),
            ("เด็กเรียนที่โรงเรียนสวนกุหลาบ ผลการเรียนตกต่ำ", "โรงเรียน[LOCATION]"),
            ("รักษาที่ รพ.รามาธิบดี ต่อเนื่อง", "รพ.[LOCATION]"),
        )
        for text, expected_fragment in cases:
            with self.subTest(text=text):
                sanitized, count = _sanitize_pii(text)
                self.assertEqual(count, 1)
                self.assertIn(expected_fragment, sanitized)

    def test_masking_keeps_the_facility_noun_as_retrievable_evidence(self):
        sanitized, _ = _sanitize_pii("เด็กเรียนที่โรงเรียนสวนกุหลาบ ผลการเรียนตกต่ำ")

        self.assertIn("โรงเรียน", sanitized)
        self.assertIn("ผลการเรียนตกต่ำ", sanitized)
        self.assertNotIn("สวนกุหลาบ", sanitized)

    def test_title_followed_by_clause_is_not_treated_as_a_name(self):
        text = "นายจ้างไม่รับผิดชอบ ค้างโรงพยาบาล 2 เดือน ไม่มีเงินค่ารักษา"
        sanitized, count = _sanitize_pii(text)

        self.assertEqual(sanitized, text)
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
