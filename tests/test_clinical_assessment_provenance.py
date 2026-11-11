"""Clinical measurements must never be inferred from retrieval taxonomy priors."""

from api.main import _apply_review_status, _build_social_work_care_plan, _calculate_metrics, _clinical_coding_warnings, _detection_flow, _polarity_effect, _recommend_tools, _score_components, _vector_space


def _plan(problems):
    return _build_social_work_care_plan(problems, [], "ข้อความเคส", [])


def test_no_findings_are_not_a_normal_clinical_assessment():
    plan = _plan([])
    assert plan["social_diagnosis_and_risk"]["risk_code"] == "NOT_ASSESSED"
    assert plan["social_diagnosis_and_risk"]["strengths_and_resources"] == []
    assert plan["discharge_planning"]["home_readiness"] == "ยังไม่ได้ประเมิน"
    assert plan["discharge_planning"]["financial_medical_coverage"] == "ยังไม่ได้ตรวจสอบสิทธิ"


def test_high_taxonomy_prior_does_not_establish_current_clinical_crisis():
    plan = _plan([{"code": "1601", "name": "การใช้สุรา", "severity": 4}])
    assert plan["social_diagnosis_and_risk"]["risk_code"] == "NOT_ASSESSED"
    assert plan["provenance"]["source"] == "rule_based_draft"


def test_his_export_preserves_draft_and_unmeasured_provenance():
    plan = _plan([{"code": "F91", "name": "Non-Suicidal Self-Injury (NSSI)"}])
    exported = plan["his_json_export"]
    assert exported["status"] == "draft_requires_professional_review"
    assert exported["provenance"] == plan["provenance"]
    assert exported["provenance"]["clinical_scale_results_available"] is False
    assert exported["provenance"]["diagnosis_confirmed"] is False
    assert exported["provenance"]["clinical_coding_warnings"][0]["code"] == "F91"


def test_scale_results_require_responses_even_when_suicide_code_is_detected():
    plan = _plan([{"code": "X60-X84", "name": "ทำร้ายตนเอง", "severity": 5}])
    tools = plan["his_json_export"]["assessment_tools"]
    assert tools["functional_status_adl"]["score_or_level"] is None
    assert tools["functional_status_adl"]["dependency_category"] is None
    assert tools["caregiver_burden"]["strain_level"] is None
    assert tools["caregiver_burden"]["burnout_risk"] is None
    assert tools["psychosocial_screening"]["depression_risk_2q_9q"] is None
    assert tools["psychosocial_screening"]["suicide_risk_8q"] is None
    assert tools["psychosocial_screening"]["cognitive_status"] is None
    assert tools["family_network_ecomap"]["strong_supports"] == []
    assert plan["social_diagnosis_and_risk"]["safety_alerts"]


def test_parenting_concerns_do_not_automatically_trigger_abuse_response():
    plan = _plan([{"code": "0202", "name": "ปัญหาการอบรมเลี้ยงดูบุตร", "severity": 3}])
    assert not any("ตำรวจ" in item for item in plan["short_term_plan"]["referral_networks"])
    assert not plan["social_diagnosis_and_risk"]["safety_alerts"]


def test_trauma_and_drug_subcategories_have_relevant_recommendations():
    trauma_plan = _plan([{"code": "T74.2", "name": "ถูกล่วงละเมิดทางเพศ", "severity": 4}])
    assert any("OSCC" in item for item in trauma_plan["short_term_plan"]["referral_networks"])
    substance_tools = _recommend_tools([{"code": "F15.2", "severity": 3}])
    assert any(item["category"] == "Substance Abuse" for item in substance_tools)


def test_recommendations_have_no_claimed_completed_score():
    for tool in _recommend_tools([{"code": "F32-F33", "severity": 4}]):
        assert tool["assessment_status"] == "not_administered"
        assert tool["score"] is None


def test_score_components_preserve_observed_units_and_do_not_claim_specificity():
    components = {item["id"]: item for item in _score_components(
        [{"severity": 4, "confidence": 0.8, "matched_keywords": ["a", "b", "c"]}],
        [{"code": "excluded"}],
        [{"h2l_final_score": -2.0}, {"h2l_final_score": 6.0}],
    )}
    assert components["retrieval_evidence"]["value"] == 2.0
    assert components["keyword_coverage"]["value"] == 3.0
    assert components["specificity"]["value"] == 4.0
    assert components["specificity"]["label"] != "Specificity"
    assert components["polarity_gate"]["value"] == 0.5


def test_unobserved_values_stay_null():
    assert all(item["value"] is None for item in _score_components([], [], []))


def test_empty_case_has_zero_counts_but_no_measured_means_or_ratios():
    metrics = _calculate_metrics([], [], [])
    assert metrics["problems_found"] == 0
    assert metrics["filtered_count"] == 0
    assert metrics["avg_detection_confidence"] is None
    assert metrics["max_severity"] is None
    assert metrics["filtered_ratio"] is None


def test_polarity_trace_preserves_a_measured_zero_gate():
    trace = _polarity_effect([], [{
        "code": "T74", "confidence": 0.8, "polarity_gate": 0.0,
        "polarity_negated_terms": ["ทำร้าย"],
    }], {"has_negation": True})
    row = trace["rows"][0]
    assert row["gate"] == 0.0
    assert row["after_polarity_gate"] == 0.0
    assert row["decision"] == "filtered"
    assert "คงน้ำหนัก" not in row["explanation"]


def test_known_coding_conflicts_warn_without_recoding_findings():
    findings = [
        {"code": "F91", "name": "Non-Suicidal Self-Injury (NSSI)", "confidence": 0.9, "detection_level": "L1"},
        {"code": "F14.2", "name": "ติดยาเสพติด (ยาบ้า)"},
        {"code": "F32-F33", "name": "ซึมเศร้ารุนแรงมีอาการจิต"},
    ]
    warnings = _clinical_coding_warnings(findings)
    assert [warning["code"] for warning in warnings] == ["F91", "F14.2", "F32-F33"]
    assert all(warning["source_url"].startswith("https://icd.who.int/") for warning in warnings)
    annotated, _ = _apply_review_status(findings, [])
    assert annotated[0]["code"] == findings[0]["code"]
    assert annotated[0]["name"] == findings[0]["name"]
    assert annotated[0]["review_status"] == "confirmed"
    assert annotated[0]["review_label"] == "พบโดยระบบ"
    assert annotated[0]["coding_warning"]["code"] == "F91"
    assert "coding_warning" not in findings[0]


def test_coding_warning_is_specific_to_conflicting_code_name_pairs():
    assert _clinical_coding_warnings([
        {"code": "F91", "name": "Conduct disorders"},
        {"code": "F14.2", "name": "Cocaine dependence"},
        {"code": "F32-F33", "name": "Depressive disorders"},
        {"code": "F15.2", "name": "ติดเมทแอมเฟตามีน"},
    ]) == []


def test_local_self_injury_keeps_safety_review_without_diagnosing_suicidality():
    finding = {"code": "LOCAL_NSSI", "name": "รายงานพฤติกรรมทำร้ายตนเอง", "severity": 4}
    plan = _plan([finding])
    risk = plan["social_diagnosis_and_risk"]
    assert risk["risk_code"] == "NOT_ASSESSED"
    assert risk["safety_alerts"][0]["source_codes"] == ["LOCAL_NSSI"]
    assert "เจตนา" in risk["safety_alerts"][0]["message"]
    assert any(item["category"] == "Mental Health & Crisis" for item in _recommend_tools([finding]))
    assert plan["his_json_export"]["assessment_tools"]["psychosocial_screening"]["suicide_risk_8q"] is None


def test_reported_stimulant_use_receives_assessment_without_dependence_diagnosis():
    finding = {"code": "LOCAL_STIMULANT_USE", "name": "รายงานการใช้สารกระตุ้น", "severity": 3}
    assert any(item["category"] == "Substance Abuse" for item in _recommend_tools([finding]))
    assert any("คัดกรอง" in item for item in _plan([finding])["short_term_plan"]["action_items"])


def test_finding_and_his_provenance_distinguish_local_concepts_and_code_ranges():
    findings, _ = _apply_review_status([
        {"code": "LOCAL_NSSI", "name": "รายงานพฤติกรรมทำร้ายตนเอง"},
        {"code": "F32-F33", "name": "Depressive disorders"},
        {"code": "1001", "name": "ปัญหารายได้"},
    ], [])
    assert findings[0]["coding_system"] == "local"
    assert findings[0]["code_scope"] == "local_concept"
    assert findings[1]["code_scope"] == "category_range"
    assert findings[2]["coding_system"] == "social_work_taxonomy"
    assert all(item["diagnosis_confirmed"] is False for item in findings)
    assert all(item["coding_note"] for item in findings)
    exported = _plan(findings)["his_json_export"]["provenance"]["source_codings"]
    assert exported[0]["code"] == "LOCAL_NSSI"
    assert exported[0]["coding_system"] == "local"
    assert exported[0]["diagnosis_confirmed"] is False


def test_vector_document_scores_preserve_zero_negative_and_absent_measurements():
    import numpy as np

    class Embedder:
        def encode(self, texts, **kwargs):
            return np.eye(len(texts))

    class Runtime:
        def embedder(self):
            return Embedder()

    result = _vector_space("case", [], [
        {"id": "zero", "h2l_final_score": 0.0, "final_score": 9.0},
        {"id": "negative", "h2l_final_score": -2.0},
        {"id": "missing"},
        {"id": 0, "score": 0.25},
    ], Runtime())
    assert result["embedding_status"] == "ready"
    scores = {row["doc_id"]: row["score"] for row in result["nodes"] if row["type"] == "document"}
    assert scores == {"zero": 0.0, "negative": -2.0, "missing": None, "0": 0.25}


def test_l2_flow_status_tracks_execution_even_when_no_problem_was_added():
    completed = _detection_flow({"l2_attempted": True, "l2_count": 0}, [], [])
    assert completed["steps"][2]["status"] == "complete"
    degraded = _detection_flow({"l2_attempted": True, "l2_degraded": True}, [], [])
    assert degraded["steps"][2]["status"] == "degraded"
    skipped = _detection_flow({"l2_attempted": False}, [], [])
    assert skipped["steps"][2]["status"] == "not-run"
