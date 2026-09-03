#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gate Engine In-Depth Analysis & Ablation Study
Analyzes the 7 Gating Mechanisms:
1. G_neg (Explicit Negation)
2. G_temp (Temporal Past-Resolution)
3. G_actor (Actor-Target / Subject Scoping)
4. G_sub (Third-Party Informant Gating)
5. G_spec (Taxonomic Specificity / Redundancy Suppression)
6. G_coev (Co-evidence & Substring Suffix Protection)
7. G_counter (Counterfactual / Hypothetical Gating)
"""

import json
from pathlib import Path
from collections import Counter, defaultdict
from eval.evaluate_h2l_proper import load_test_cases_from_ground_truth
from h2l.detector import H2LDetectorV3

test_cases = load_test_cases_from_ground_truth("data/expanded_ground_truth.json")
with open("data/expanded_ground_truth.json", "r", encoding="utf-8") as f:
    full_data = json.load(f)
all_cases = full_data.get("cases", full_data)

detector = H2LDetectorV3(enable_l2=False)

def run_gate_audit(cases_subset, split_label):
    gate_trigger_counts = Counter()
    gate_reasons_sample = defaultdict(list)
    total_candidates_analyzed = 0
    total_filtered_by_gates = 0
    
    for case in cases_subset:
        text = case.get("case_description", "")
        res = detector.detect_with_metadata(text, use_l2=False, baseline_mode=False)
        
        filtered = res.get("filtered_out", [])
        total_candidates_analyzed += len(res.get("problems", [])) + len(filtered)
        total_filtered_by_gates += len(filtered)
        
        for item in filtered:
            reason = item.get("filter_reason") or item.get("reasoning") or item.get("validation_notes") or ""
            code = item.get("code", "")
            
            # Classify into 7 Gate categories
            if "ปฏิเสธ" in reason or "G_neg" in reason or "ไม่พบหลักฐาน" in reason or "G_polarity" in reason:
                gate_trigger_counts["G_neg (Negation & Polarity)"] += 1
                if len(gate_reasons_sample["G_neg (Negation & Polarity)"]) < 3:
                    gate_reasons_sample["G_neg (Negation & Polarity)"].append(f"[{code}] {reason}")
            elif "อดีต" in reason or "temporal" in reason.lower() or "เคย" in reason or "หายดี" in reason:
                gate_trigger_counts["G_temp (Temporal Past-Resolved)"] += 1
                if len(gate_reasons_sample["G_temp (Temporal Past-Resolved)"]) < 3:
                    gate_reasons_sample["G_temp (Temporal Past-Resolved)"].append(f"[{code}] {reason}")
            elif "คู่สมรส" in reason or "พ่อแม่-ลูก" in reason or "ตนเอง" in reason or "บุคคลที่เกี่ยวข้อง" in reason or "บริบท" in reason:
                gate_trigger_counts["G_actor (Actor-Target & Role Boundary)"] += 1
                if len(gate_reasons_sample["G_actor (Actor-Target & Role Boundary)"]) < 3:
                    gate_reasons_sample["G_actor (Actor-Target & Role Boundary)"].append(f"[{code}] {reason}")
            elif "รหัสเฉพาะกว่า" in reason or "ลดน้ำหนัก" in reason or "อื่นๆ" in reason:
                gate_trigger_counts["G_spec (Taxonomic Specificity & Redundancy)"] += 1
                if len(gate_reasons_sample["G_spec (Taxonomic Specificity & Redundancy)"]) < 3:
                    gate_reasons_sample["G_spec (Taxonomic Specificity & Redundancy)"].append(f"[{code}] {reason}")
            elif "suffix-match" in reason or "co-evidence" in reason or "P3" in reason or "ส่วนท้ายคำ" in reason:
                gate_trigger_counts["G_coev (Co-evidence & Substring Protection)"] += 1
                if len(gate_reasons_sample["G_coev (Co-evidence & Substring Protection)"]) < 3:
                    gate_reasons_sample["G_coev (Co-evidence & Substring Protection)"].append(f"[{code}] {reason}")
            elif "สมมติ" in reason or "ถ้า" in reason or "counterfactual" in reason.lower():
                gate_trigger_counts["G_counter (Counterfactual / Hypothetical)"] += 1
                if len(gate_reasons_sample["G_counter (Counterfactual / Hypothetical)"]) < 3:
                    gate_reasons_sample["G_counter (Counterfactual / Hypothetical)"].append(f"[{code}] {reason}")
            else:
                gate_trigger_counts["G_other (Contextual Filter)"] += 1
                if len(gate_reasons_sample["G_other (Contextual Filter)"]) < 3:
                    gate_reasons_sample["G_other (Contextual Filter)"].append(f"[{code}] {reason}")
                    
    return {
        "split": split_label,
        "total_cases": len(cases_subset),
        "total_candidates": total_candidates_analyzed,
        "total_filtered": total_filtered_by_gates,
        "filter_rate_percent": round(total_filtered_by_gates / max(1, total_candidates_analyzed) * 100, 2),
        "gate_counts": dict(gate_trigger_counts),
        "samples": dict(gate_reasons_sample)
    }

audit_test = run_gate_audit(test_cases, "Test Split (Held-Out & Adversarial)")
audit_all = run_gate_audit(all_cases, "Full Dataset (N=226 Cases)")

print("=" * 90)
print("🛡️ GATE ENGINE IN-DEPTH ABLATION & FILTERING REPORT")
print("=" * 90)
print(f"📊 Evaluated on: {audit_test['split']} (n = {audit_test['total_cases']} cases)")
print(f"   Total Raw Lexical Candidates : {audit_test['total_candidates']}")
print(f"   Candidates Filtered by Gates : {audit_test['total_filtered']} ({audit_test['filter_rate_percent']}% Filter Rate)")
print("-" * 90)
print(f"{'Gate Mechanism':<48} | {'Trigger Count':<14} | {'% of All Filters':<18}")
print("-" * 90)
for gate, count in sorted(audit_test['gate_counts'].items(), key=lambda x: x[1], reverse=True):
    pct = count / audit_test['total_filtered'] * 100
    print(f"{gate:<48} | {count:<14} | {pct:<17.1f}%")
print("=" * 90)

print("\n🔍 Clinical Reasoning Examples by Gate:")
for gate, samples in audit_test['samples'].items():
    print(f"\n▶ {gate}:")
    for s in samples:
        print(f"   • {s[:120]}...")

# Save detailed report
out_path = Path("evaluation_results/gate_engine_analysis.json")
out_path.parent.mkdir(parents=True, exist_ok=True)
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"test_split_audit": audit_test, "full_dataset_audit": audit_all}, f, ensure_ascii=False, indent=2)
print(f"\nGate Engine analysis saved to: {out_path}")
