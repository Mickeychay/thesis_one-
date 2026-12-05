import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

import pytest

from scripts.build_chapter4_evidence import EVIDENCE_SCOPE


ROOT = Path(__file__).resolve().parents[1]
CH4 = ROOT / "md_report/chapters/ch4_results.md"
CH5 = ROOT / "md_report/chapters/ch5_conclusion.md"
MASTER = ROOT / "md_report/THESIS_FULL_MASTER.md"
ACTIVE_CHAPTER5_FILES = (MASTER, CH5)
HISTORICAL_CHAPTER4_FILES = (
    ROOT / "md_report/thesis_full_ch4_results.md",
    ROOT / "md_report/thesis_ch4_verified_20260807.md",
)
STRATEGIES = {
    "bm25_only", "naive_rag", "hyde", "basic",
    "h2l-bm25", "h2l-naive_rag", "h2l-hyde", "h2l-hybrid",
    "expand-bm25", "expand-naive_rag", "expand-hyde", "expand-hybrid",
}


def _json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _csv(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def _plain(text):
    return text.replace("**", "").replace("`", "").strip()


def _table_rows(text):
    return [
        [_plain(cell) for cell in line.strip().strip("|").split("|")]
        for line in text.splitlines()
        if line.lstrip().startswith("|")
    ]


def _assert_row_values(text, label, values):
    """Match a named table row, so values elsewhere cannot mask stale cells."""
    rows = [r for r in _table_rows(text) if r[0] == label or r[0].startswith(label + " (")]
    rendered = [f"{value:.4f}" for value in values]
    assert any(row[1:1 + len(rendered)] == rendered for row in rows), (
        f"{label}: expected row cells {rendered}; found {rows}"
    )


def _section(text, start, end):
    assert start in text, f"missing section {start}"
    return text.split(start, 1)[1].split(end, 1)[0]


def _means(rows, column="variant"):
    groups = defaultdict(list)
    for row in rows:
        groups[row[column]].append(row)
    return groups


def test_active_chapter5_claims_do_not_restore_retracted_evidence():
    stale_claims = (
        "Holm p = 0.034", "Holm p = 0.019", "p >= 0.541", "p ≥ 0.541",
        "บนการรันประมวลผลซ้ำ 3 รอบ", "98.2%", "Production-Ready",
        "MAP = 0.2472", "MRR = 0.2781", "nDCG@10 = 0.2763",
        "Holm p = 0.0676", "Holm p = 0.3113", "Accuracy = 89.00%",
    )
    for path in ACTIVE_CHAPTER5_FILES:
        text = path.read_text(encoding="utf-8")
        for claim in stale_claims:
            assert claim not in text, f"{path} still carries retracted claim {claim!r}"


def test_chapter5_reports_the_current_twelve_strategy_benchmark():
    summary = _json("evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json")
    text = CH5.read_text(encoding="utf-8")
    assert set(summary["aggregates"]) == STRATEGIES
    assert summary["metadata"]["completed_strategy_count"] == 12
    assert summary["metadata"]["num_cases"] == 101
    for strategy in STRATEGIES:
        _assert_row_values(text, strategy, [
            summary["aggregates"][strategy][metric]["mean"]
            for metric in ("nDCG@5", "nDCG@10", "MAP", "MRR")
        ])
    for source in ("proper_eval_current_k15", "proper_eval_current_gold", "expand-hybrid"):
        assert source in text, f"chapter 5 lost {source} provenance/control"
    assert "12" in text and "1,212" in text
    assert "human judgment" in text
    assert "automated corpus qrels" in text


def test_master_contains_the_current_result_chapters():
    """Editing a chapter must also update the corresponding master content."""
    def normalized(text):
        # The master is one directory above chapters, so artifact links differ.
        text = text.replace("../../", "../")
        return re.sub(r"\s+", " ", text).strip()

    master = normalized(MASTER.read_text(encoding="utf-8"))
    for path in (CH4, CH5):
        assert normalized(path.read_text(encoding="utf-8")) in master, (
            f"{path.name} and THESIS_FULL_MASTER.md are out of sync"
        )


def test_current_dataset_counts_and_hashes_match_active_provenance():
    dataset = _json("data/expanded_ground_truth.json")
    cases = dataset["cases"]
    assert len(cases) == 226
    assert Counter(c["split"] for c in cases) == {"train": 125, "test": 101}
    for path in (CH4, CH5, MASTER):
        text = path.read_text(encoding="utf-8")
        for source in ("data/expanded_ground_truth.json", "data/problem_codes.json"):
            assert _digest(source)[:12] in text, f"{path.name} lost current {source} hash"
    # The pre-migration audit remains historical evidence; its findings do not
    # prove that the migrated file has the same bytes.
    audit = _json("evaluation_results/ground_truth_audit.json")
    assert audit["total_cases"] == len(cases)
    for field in ("cross_split_families", "exact_duplicates", "near_duplicates"):
        assert audit[field] == []


def test_chapter4_states_active_and_withdrawn_evidence_boundaries():
    text = CH4.read_text(encoding="utf-8")
    for source in (
        "proper_eval_current_k15", "l2_model_comparison_current.json",
        "polarity_gate_ablation_20261204.json", "rq1_current/rq1_results.csv",
        "ablation_current/rq6_results.csv", "sensitivity_results/",
    ):
        assert source in text, f"chapter 4 lost active source {source}"
    for table in ("4.11", "4.17"):
        assert f"ตารางที่ {table} ถูกถอนออก" in text
    assert "Qwen2.5" in text and "68" in text
    for fake in ("TEST_042", "TEST_067", "TEST_019"):
        assert fake not in text
    for claim in ("-14.2%", "-9.3%", "30/68 cases"):
        assert claim not in text


@pytest.mark.parametrize("run,cutoff,problem_source", [
    ("proper_eval_current_k5", 5, "detected"),
    ("proper_eval_current_k10", 10, "detected"),
    ("proper_eval_current_k15", 15, "detected"),
    ("proper_eval_current_k20", 20, "detected"),
    ("proper_eval_current_gold", 15, "gold"),
])
def test_all_current_benchmarks_complete_the_same_twelve_strategies(run, cutoff, problem_source):
    summary = _json(f"evaluation_results/{run}/proper_eval_latest_summary.json")
    cases = _json(f"evaluation_results/{run}/proper_eval_latest_cases.json")
    metadata = summary["metadata"]
    assert metadata["status"] == "complete"
    assert metadata["top_k"] == cutoff
    assert metadata["problem_source"] == problem_source
    assert metadata["pending_strategies"] == []
    assert metadata["completed_strategy_count"] == 12
    assert set(summary["aggregates"]) == STRATEGIES == set(cases["per_strategy"])
    expected_ids = {c["case_id"] for c in _json("data/expanded_ground_truth.json")["cases"] if c["split"] == "test"}
    for rows in cases["per_strategy"].values():
        assert len(rows) == 101
        assert {r["case_id"] for r in rows} == expected_ids
    for field, path in (
        ("ground_truth_sha256", "data/expanded_ground_truth.json"),
        ("taxonomy_sha256", "data/problem_codes.json"),
        ("qrels_sha256", "evaluation_results/automated_corpus_qrels_current.json"),
        ("h2l_core_sha256", "h2l/core.py"),
    ):
        assert metadata[field] == _digest(path), f"{run} has stale {field}"
    for strategy in ("hyde", "h2l-hyde", "expand-hyde"):
        generation = metadata["generation_integrity"][strategy]
        assert generation["integrity"] == "verified_all_generated"
        assert generation["generation_fallback_cases"] == 0
        assert generation["flag_recorded_cases"] == 101


def test_chapter4_all_twelve_retrieval_rows_match_current_artifact():
    text = _section(CH4.read_text(encoding="utf-8"), "**ตารางที่ 4.6:", "**ตารางที่ 4.6ข:")
    summary = _json("evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json")
    metrics = ("nDCG@5", "nDCG@10", "nDCG@15", "MAP", "MRR", "P@15", "R@15")
    for strategy in STRATEGIES:
        _assert_row_values(text, strategy, [summary["aggregates"][strategy][m]["mean"] for m in metrics])


def test_chapter4_scaling_and_gold_rows_match_their_own_runs():
    text = _section(CH4.read_text(encoding="utf-8"), "**ตารางที่ 4.6ข:", "### 4.3.2")
    for run, cutoff, marker in (
        ("proper_eval_current_k5", 5, "Top-5"),
        ("proper_eval_current_k10", 10, "Top-10"),
        ("proper_eval_current_k15", 15, "Top-15 (หลัก)"),
        ("proper_eval_current_k20", 20, "Top-20"),
        ("proper_eval_current_gold", 15, "gold"),
    ):
        aggregates = _json(f"evaluation_results/{run}/proper_eval_latest_summary.json")["aggregates"]
        rows = [r for r in _table_rows(text) if marker in r[0]]
        assert len(rows) == 1, f"missing/ambiguous scaling row {marker}"
        values = [aggregates[s][f"nDCG@{cutoff}"]["mean"] for s in ("basic", "h2l-hybrid", "expand-hybrid")]
        values += [aggregates[s]["MAP"]["mean"] for s in ("basic", "h2l-hybrid")]
        assert rows[0][1:6] == [f"{v:.4f}" for v in values]
        bm25 = aggregates["h2l-bm25"]
        assert rows[0][6] == f"{bm25[f'nDCG@{cutoff}']['mean']:.4f} / {bm25['MAP']['mean']:.4f}"


def test_chapter4_retrieval_significance_and_win_loss_match_current_pairs():
    text = CH4.read_text(encoding="utf-8")
    significance = _section(text, "**ตารางที่ 4.7:", "### 4.3.3")
    wins = _section(text, "**ตารางที่ 4.8:", "### 4.3.4")
    artifact = _json("evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json")
    for pair in artifact["pairs"]:
        label = f"{pair['baseline']} vs {pair['h2l']}"
        for metric, values in pair["significance"].items():
            rows = [r for r in _table_rows(significance) if r[0] == label and r[1] == metric]
            assert len(rows) == 1, f"missing {label} {metric} test row"
            row = rows[0]
            for cell, key in ((row[2], "raw_p"), (row[3], "holm_p")):
                assert float(cell) == pytest.approx(values[key], rel=0.001, abs=0.0000005)
            assert float(row[4].replace("−", "-")) == pytest.approx(values["effect_size_rank_biserial"], abs=0.0005)
            assert row[5] == ("✓" if values["significant_at_0.05"] else "✗")
        tally = pair["win_tie_loss"]["nDCG@10"]
        rows = [r for r in _table_rows(wins) if r[0] == pair["baseline"] or r[0].startswith(pair["baseline"] + " (")]
        assert len(rows) == 1
        assert rows[0][1:4] == [str(tally[k]) for k in ("win", "tie", "loss")]


def test_chapter4_rq6_rows_match_current_ablation_without_assuming_identical_metrics():
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.5.1", "### 4.5.2")
    groups = _means(_csv("evaluation_results/ablation_current/rq6_results.csv"))
    assert len(groups) == 8
    metrics = ("nDCG@5", "nDCG@10", "MAP", "MRR")
    for variant, rows in groups.items():
        assert len(rows) == 101
        _assert_row_values(text, variant, [fmean(float(r[m]) for r in rows) for m in metrics])
    # Margin activation now changes nDCG@10: the former all-identical assertion
    # would hide a real rerun result and is intentionally not carried forward.
    assert "candidate" in text.lower() and "retrieved_only" in text
    assert "ablation_current/rq6_results.csv" in text


def test_chapter4_case_examples_match_current_case_ids_and_metrics():
    text = _section(CH4.read_text(encoding="utf-8"), "## 4.6", "## 4.7")
    current = _json("evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json")
    by_strategy = {
        strategy: {row["case_id"]: row for row in rows}
        for strategy, rows in current["per_strategy"].items()
    }
    strategies = ("bm25_only", "h2l-bm25", "basic", "h2l-hybrid")
    for case_id in ("ADV_003", "ADV_004", "IMPLICIT_051F27", "FAMILY_001"):
        rows = [r for r in _table_rows(text) if r[0] == case_id]
        assert len(rows) == 1, f"missing/ambiguous current case example {case_id}"
        expected = [f"{by_strategy[s][case_id]['metrics']['nDCG@10']:.4f}" for s in strategies]
        assert rows[0][2:6] == expected, f"case-ID substitution or stale example for {case_id}"


def test_chapter4_adversarial_metrics_and_win_loss_use_the_current_run():
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.7.2", "## 4.8")
    artifact = _json("evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json")
    case_ids = {
        c["case_id"] for c in _json("data/expanded_ground_truth.json")["cases"]
        if c["split"] == "test" and c["case_id"].startswith("ADV_")
    }
    assert len(case_ids) == 21
    tallies = set()
    for baseline, h2l, end in (
        ("bm25_only", "h2l-bm25", "**basic →"),
        ("basic", "h2l-hybrid", "### 4.7.3"),
    ):
        section = _section(text, f"**{baseline} → {h2l}**", end)
        paired = {
            strategy: {r["case_id"]: r["metrics"] for r in artifact["per_strategy"][strategy] if r["case_id"] in case_ids}
            for strategy in (baseline, h2l)
        }
        for metric in ("nDCG@5", "nDCG@10", "MAP", "MRR"):
            _assert_row_values(section, metric, [fmean(paired[s][c][metric] for c in case_ids) for s in (baseline, h2l)])
        differences = [paired[h2l][c]["nDCG@10"] - paired[baseline][c]["nDCG@10"] for c in case_ids]
        tally = (sum(d > 1e-9 for d in differences), sum(abs(d) <= 1e-9 for d in differences), sum(d < -1e-9 for d in differences))
        assert " / ".join(map(str, tally)) in section
        tallies.add("/".join(map(str, tally)))
    # Retraction notes remain visible prose, so their summaries must also use
    # the current run rather than quietly preserving a contradictory tally.
    assert set(re.findall(r"\b\d+/\d+/\d+\b", text)) <= tallies


def test_chapter4_current_rq1_three_arm_table_and_detection_counts_match_csv():
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.5.2", "### 4.5.3")
    metadata = _json("evaluation_results/rq1_current/run_metadata.json")
    assert metadata["status"] == "complete"
    assert metadata["failed_experiments"] == {}
    assert metadata["detected_problems_cache"]["enabled"] is False
    assert metadata["ground_truth_sha256"] == _digest("data/expanded_ground_truth.json")
    groups = _means(_csv("evaluation_results/rq1_current/rq1_results.csv"))
    assert set(groups) == {"No detection", "L1-only detection", "L1+L2 detection"}
    metrics = ("P@5", "R@5", "F1@5", "nDCG@5", "nDCG@10", "P@10", "R@10", "F1@10", "MAP", "MRR")
    for variant, rows in groups.items():
        assert len(rows) == 101
        _assert_row_values(text, variant, [fmean(float(r[m]) for r in rows) for m in metrics])
        count = sum(int(float(r["n_problems"])) for r in rows)
        assert str(count) in text, f"RQ1 lost {variant} detected-problem count {count}"
    assert "rq1_current/rq1_results.csv" in text


def test_chapter4_current_rq1_reports_holm_corrected_findings():
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.5.2", "### 4.5.3")
    stats = _json("evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json")
    assert stats["family_tests"] == 30 == len(stats["results"])
    assert "Holm" in text and "30" in text
    for pair in {r["pair"] for r in stats["results"]}:
        results = [r for r in stats["results"] if r["pair"] == pair]
        rows = [r for r in _table_rows(text) if r[0] == pair]
        assert len(rows) == 1, f"missing current RQ1 comparison {pair}"
        significant = sum(r["significant_holm"] for r in results)
        assert rows[0][1] == f"{significant}/{len(results)}"
    l2 = [r for r in stats["results"] if r["reference"] == "L1-only detection"]
    assert not any(r["significant_holm"] for r in l2)
    assert "มีนัยสำคัญครบ 10" not in text
    assert "ไม่มี" in text and "นัยสำคัญ" in text


def test_chapter4_does_not_carry_the_fabricated_implicit_discovery_example():
    """The §4.4.3 example was invented: no case in the dataset contains it.

    It also mislabelled code 0801 (homelessness) as an education problem and
    0201 (parent/child behaviour) as child mental health. The correction note
    names the retracted strings so a reader can see what changed, so the guard
    checks the example is not *presented as data* — i.e. not inside a fenced
    code block, which is how §4.4.3 renders case material.
    """
    import json

    text = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")

    # Collect fenced-block content by tracking fence state line by line. A regex
    # over the whole document pairs the wrong fences, because the correction note
    # itself contains inline backticks.
    fenced_lines = []
    inside = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
            continue
        if inside:
            fenced_lines.append(line)
    fenced = "\n".join(fenced_lines)

    for invented in ("บิดาเลี้ยงดื่มสุรา", "ลูกชายขาดเรียนบ่อย", "ทำร้ายครอบครัว"):
        assert invented not in fenced, (
            f"fabricated example text {invented!r} is presented as case data again"
        )

    # The replacement examples must be real, cited cases.
    assert "IMPLICIT_051F27" in text
    assert "SUBSTANCE_003_PAR_01" in text

    # And confirm the phrases really are absent from the dataset, so this guard
    # keeps meaning something if the dataset is regenerated.
    cases = json.loads(
        (ROOT / "data/expanded_ground_truth.json").read_text(encoding="utf-8")
    )["cases"]
    corpus = "\n".join(c.get("case_description", "") for c in cases)
    for invented in ("บิดาเลี้ยงดื่มสุรา", "ลูกชายขาดเรียนบ่อย"):
        assert invented not in corpus


def test_implicit_discovery_distinguishes_case_success_from_code_precision():
    payload = _json("evaluation_results/model_comparison/l2_model_comparison_current.json")
    discovered = matched = cases_with_discovery = cases_with_match = 0
    for case in payload["per_case"]["h2l/typhoon2-8b-instruct:latest"]:
        codes = [p["code"] for p in case["detected_problems"]
                 if p.get("detection_level", "").startswith("L2")]
        hits = sum(code in case["expected_codes"] for code in codes)
        discovered += len(codes)
        matched += hits
        cases_with_discovery += bool(codes)
        cases_with_match += bool(hits)
    assert (discovered, matched, cases_with_discovery, cases_with_match) == (77, 4, 34, 4)
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.4.3", "### 4.4.4")
    assert f"{cases_with_match / cases_with_discovery:.1%}" in text
    assert f"code-level precision = {matched / discovered:.2%}" in text
    assert "ไม่ใช่ precision ระดับรหัส" in text


def test_chapter4_latency_and_model_comparison_claims_match_current_artifact():
    ch4 = CH4.read_text(encoding="utf-8")
    ch5 = CH5.read_text(encoding="utf-8")
    payload = _json("evaluation_results/model_comparison/l2_model_comparison_current.json")
    model_table = _section(ch4, "**ตารางที่ 4.10:", "### 4.4.3")
    models = ("h2l/typhoon2-8b-instruct:latest", "h2l/typhoon2.1-gemma3-4b:latest")
    aggregates = payload["aggregates"]
    for model in models:
        aggregate = aggregates[model]
        for key in ("macro_precision", "macro_recall", "macro_f1", "micro_f1", "exact_match_rate", "mean_jaccard"):
            assert f"{aggregate['all_cases'][key] * 100:.2f}%" in model_table
        seconds = aggregate["latency_ms"]["median_l2"] / 1000
        assert f"{seconds:.1f}" in model_table
    assert "median" in model_table.lower()
    assert payload["metadata"]["repeats"] == 1
    # The five case-level tests share one Holm family. Micro-F1 and latency
    # are descriptive rows and must not be mixed into that family.
    from scipy.stats import wilcoxon

    by_model = {
        model: {r["case_id"]: r["detector_metrics"] for r in payload["per_case"][model]}
        for model in models
    }
    labels = {
        "precision": "Macro Precision (Macro-P)",
        "recall": "Macro Recall (Macro-R)",
        "f1": "Macro F1-score (Macro-F1)",
        "exact_match": "Exact Match Rate",
        "jaccard": "Jaccard",
    }
    p_values = {}
    for metric in labels:
        case_ids = sorted(by_model[models[0]])
        a = [by_model[models[0]][c][metric] for c in case_ids]
        b = [by_model[models[1]][c][metric] for c in case_ids]
        p_values[metric] = float(wilcoxon(a, b, zero_method="wilcox").pvalue)
    adjusted = {}
    running = 0.0
    for index, metric in enumerate(sorted(p_values, key=p_values.get)):
        running = max(running, min(1.0, (len(p_values) - index) * p_values[metric]))
        adjusted[metric] = running
    for metric, label in labels.items():
        rows = [r for r in _table_rows(model_table) if r[0] == label]
        assert len(rows) == 1, f"missing L2 comparison row {label}"
        assert float(rows[0][5]) == pytest.approx(p_values[metric], abs=0.00005)
        assert float(rows[0][6]) == pytest.approx(adjusted[metric], abs=0.00005)
    assert "degraded" in ch4.lower() and "degraded" in ch5.lower()
    for row in _table_rows(ch4):
        assert "🏆" not in str(row) and "⚡" not in str(row)
    summary = _json("evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json")
    mean_seconds = summary["aggregates"]["h2l-hybrid"]["retrieval_time"]["mean"]
    assert f"{mean_seconds:.1f}" in ch5, "chapter 5 must use current measured mean retrieval latency"
    assert "mean" in ch5.lower() or "เฉลี่ย" in ch5
    for line in ch5.splitlines():
        if re.search(r"(?<![\d.])1\.04(?!\d)", line):
            assert "แก้ไข" in line or "ก่อนหน้า" in line


def test_chapters_disclose_current_denominators_and_circularity_threats():
    for path in (CH4, CH5):
        text = path.read_text(encoding="utf-8")
        for disclosure in ("automated corpus qrels", "human judgment", "circularity", "retrieved_only"):
            assert disclosure in text, f"{path.name} lost {disclosure} evidence boundary"
    current = _json("evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json")
    sources = {
        row["metrics"].get("total_relevant_source")
        for rows in current["per_strategy"].values() for row in rows
    }
    assert sources == {"corpus_qrels"}


def test_chapter4_current_rq2_to_rq5_artifacts_are_complete_and_cited():
    text = CH4.read_text(encoding="utf-8")
    metadata = _json("evaluation_results/ablation_current/run_metadata.json")
    assert metadata["status"] == "complete"
    assert metadata["failed_experiments"] == {}
    assert metadata["rq_filter"] == [2, 3, 4, 5, 6]
    assert metadata["ground_truth_sha256"] == _digest("data/expanded_ground_truth.json")
    assert metadata["h2l_core_sha256"] == _digest("h2l/core.py")
    assert metadata["corpus_qrels"]["sha256"] == _digest("evaluation_results/automated_corpus_qrels_current.json")
    for rq, columns, groups_expected in (
        (2, ("alpha",), 9),
        (3, ("variant",), 3),
        (4, ("variant",), 2),
        (5, ("base_strategy", "h2l_filter"), 8),
    ):
        source = f"evaluation_results/ablation_current/rq{rq}_results.csv"
        assert source in text, f"chapter 4 does not cite the current RQ{rq} result"
        groups = defaultdict(list)
        for row in _csv(source):
            groups[tuple(row[c] for c in columns)].append(row)
        assert len(groups) == groups_expected
        for rows in groups.values():
            assert len(rows) == 101
            assert len({r["case_id"] for r in rows}) == 101
    assert "oracle-stratified" in text, "RQ4 must disclose its gold-severity evaluation scope"


def test_chapter4_matching_and_filter_tables_match_current_csv_means():
    text = CH4.read_text(encoding="utf-8")
    matching = _section(text, "**RQ3 —", "**RQ4 —")
    for variant, rows in _means(_csv("evaluation_results/ablation_current/rq3_results.csv")).items():
        _assert_row_values(matching, variant, [
            fmean(float(r[metric]) for r in rows)
            for metric in ("nDCG@5", "nDCG@10", "MAP", "MRR")
        ])
    filters = _section(text, "**RQ5 —", "## 4.6")
    grouped = defaultdict(list)
    for row in _csv("evaluation_results/ablation_current/rq5_results.csv"):
        grouped[row["base_strategy"], row["h2l_filter"]].append(row)
    for strategy in ("bm25_only", "naive_rag", "hyde", "basic"):
        _assert_row_values(filters, strategy, [
            fmean(float(r[metric]) for r in grouped[strategy, toggle])
            for metric in ("nDCG@10", "MAP") for toggle in ("OFF", "ON")
        ])


def test_current_evidence_ledger_hashes_match_the_files_it_cites():
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.9.4", "## 4.10")
    ledger = [row for row in _table_rows(text) if len(row) == 3 and re.fullmatch(r"[0-9a-f]{12}", row[2])]
    assert len(ledger) >= 23, "the current evidence ledger lost an experiment source"
    assert len({row[1] for row in ledger}) == len(ledger)
    for label, path, digest in ledger:
        assert (ROOT / path).is_file(), f"{label} cites a missing artifact"
        assert _digest(path).startswith(digest), f"{label} has a stale evidence digest"


def test_chapter4_current_polarity_strata_and_errors_match_latest_artifact():
    payload = _json("evaluation_results/sentence_polarity_latest.json")
    text = _section(CH4.read_text(encoding="utf-8"), "## 4.2", "## 4.3")
    for label, values in payload["per_length_summary"].items():
        rows = [r for r in _table_rows(text) if r[0] == label]
        expected = [str(values["n_positive"]), str(values["n_negated"]), f"{values['ndr']:.4f}", f"{values['fpr']:.4f}"]
        assert any(r[1:5] == expected for r in rows), f"stale/missing polarity stratum {label}: {expected}"
    missed = {row["case_id"] for row in payload["per_case"] if row["is_negated"] and not row["negation_detected"]}
    assert len(missed) == 8
    for case_id in missed:
        assert any(r[0] == case_id for r in _table_rows(text)), f"missing actual polarity miss {case_id}"
    false_positive_ids = {row["case_id"] for row in payload["per_case"] if not row["is_negated"] and row["negation_detected"]}
    for case_id in false_positive_ids:
        assert case_id in text, f"polarity false positive {case_id} is not disclosed"


def test_chapter4_sensitivity_uses_all_current_score_function_parameters():
    metadata = _json("sensitivity_results/run_metadata.json")
    rows = _csv("sensitivity_results/sensitivity_raw.csv")
    text = _section(CH4.read_text(encoding="utf-8"), "### 4.5.3", "## 4.6")
    assert metadata["status"] == "complete"
    assert metadata["analysis_scope"] == "score_function_oat"
    assert metadata["scoring_assumptions"]["retrieval_executed"] is False
    assert metadata["parameter_count"] == 8
    assert metadata["configuration_rows"] == len(rows) == 44
    assert metadata["ground_truth_sha256"] == _digest("data/expanded_ground_truth.json")
    assert metadata["h2l_core_sha256"] == _digest("h2l/core.py")
    assert metadata["case_set_invariant_verified"] is True
    assert all(int(r["n_scored"]) == metadata["scored_cases"] for r in rows)
    for count in (metadata["selected_cases"], metadata["scored_cases"], metadata["skipped_empty_problem_lists"]):
        assert str(count) in text
    assert f"{metadata['baseline']['mean_score']:.6f}" in text
    assert "score_function_oat" in text
    labels = {p["name"]: p["label"].split(" (")[0] for p in metadata["parameters"]}
    for name, group in _means(rows, "parameter").items():
        deltas = [float(r["delta_score_pct"]) for r in group]
        label = labels[name]
        table_rows = [r for r in _table_rows(text) if any(r[0] == key or r[0].startswith(key + " (") for key in (name, label))]
        assert len(table_rows) == 1, f"missing/ambiguous sensitivity row {name}"
        for cell, value in ((table_rows[0][2], min(deltas)), (table_rows[0][3], max(deltas))):
            numeric = float(cell.replace("−", "-").removesuffix("%"))
            assert numeric == pytest.approx(value, abs=0.005)
    for name in metadata["scoring_assumptions"]["not_exercised_parameters"]:
        label = labels[name]
        row = next(r for r in _table_rows(text) if any(r[0] == key or r[0].startswith(key + " (") for key in (name, label)))
        assert "Not exercised" in row[-1], f"{name}'s zero delta must not be presented as low sensitivity"


def test_methodology_formula_matches_the_implemented_scoring():
    """Chapter 3 must describe the formula the code actually runs.

    ch3 documented an additive form —
    ``base × (1 + problem_boost + severity_weight + specificity_bonus +
    temporal_factor) × polarity_penalty`` — plus a four-level polarity_penalty
    lookup table. None of those terms exist anywhere in h2l/, eval/ or api/, and
    `temporal_factor` has no implementation at all. The implemented form is
    log-linear with five weighted features. A reader following ch3 would have
    been unable to reproduce or even locate the scoring path.

    The retracted names may still appear inside correction notes, so this checks
    they are not presented as the active formula.
    """
    import re

    ch3 = (ROOT / "md_report/chapters/ch3_methodology.md").read_text(encoding="utf-8")

    stale_terms = (
        "problem_boost",
        "severity_weight",
        "specificity_bonus",
        "temporal_factor",
        "polarity_penalty",
    )

    # 1. None of the stale terms exist in the code they claim to describe.
    for directory in ("h2l", "eval", "api"):
        for path in (ROOT / directory).rglob("*.py"):
            source = path.read_text(encoding="utf-8", errors="ignore")
            for term in stale_terms:
                assert term not in source, (
                    f"{term} now exists in {path.relative_to(ROOT)}; "
                    "ch3 may describe it as active again"
                )

    # 2. In ch3, each mention must sit inside a correction note (blockquote).
    for line_number, line in enumerate(ch3.splitlines(), start=1):
        if any(term in line for term in stale_terms):
            assert line.lstrip().startswith(">"), (
                f"ch3:{line_number} states a retracted formula term outside a "
                f"correction note: {line[:120]}"
            )

    # 3. The implemented formula and its feature weights must be present.
    for expected in ("S_final", "S_rerank", "log-linear", "calculate_final_score_probabilistic"):
        assert expected in ch3, f"ch3 lost the implemented formula marker {expected!r}"

    # 4. The weights in ch3 must match FEATURE_WEIGHTS in the code.
    sys.path.insert(0, str(ROOT))
    from h2l.core import DEFAULT_CONFIG_V3

    for feature, weight in DEFAULT_CONFIG_V3.FEATURE_WEIGHTS.items():
        rendered = f"{weight:.2f}"
        assert rendered in ch3, (
            f"ch3 does not state the {feature} weight {rendered} from FEATURE_WEIGHTS"
        )


def test_reproduction_guide_exists_and_its_commands_are_real():
    """Every command in the reproduction guide must resolve to a real script.

    The repo previously had no documented way to regenerate any chapter 4 table.
    A guide that drifts from the scripts is worse than none, so the paths and
    flags it cites are checked against the files.
    """
    guide_path = ROOT / "docs/REPRODUCING_RESULTS.md"
    assert guide_path.exists(), "docs/REPRODUCING_RESULTS.md is missing"
    guide = guide_path.read_text(encoding="utf-8")

    cited_scripts = {
        "scripts/ground_truth_audit.py",
        "evaluate_l1_variants.py",
        "eval/evaluate_sentence_polarity.py",
        "eval/evaluate_h2l_proper.py",
        "scripts/build_ch4_retrieval_tables.py",
        "scripts/compare_l2_models.py",
        "eval/ablation_study.py",
        "eval/sensitivity_analysis.py",
    }
    for script in cited_scripts:
        assert script in guide, f"the guide no longer documents {script}"
        assert (ROOT / script).exists(), f"the guide cites a missing script: {script}"

    # Flags the guide tells a reader to pass must actually be accepted.
    flag_requirements = {
        "eval/evaluate_h2l_proper.py": ("--top-k", "--problem-source", "--qrels-path"),
        "eval/ablation_study.py": ("--rq", "--split", "--top-k"),
        "eval/evaluate_sentence_polarity.py": ("--gate-ablation",),
        "scripts/compare_l2_models.py": ("--repeats", "--top-k"),
    }
    for script, flags in flag_requirements.items():
        source = (ROOT / script).read_text(encoding="utf-8")
        for flag in flags:
            assert f'"{flag}"' in source or f"'{flag}'" in source, (
                f"the guide tells readers to pass {flag} to {script}, which does not accept it"
            )

    # The guide must keep disclosing the limits that make a rerun differ.
    for disclosure in ("qrels", "Ollama tag", "CPU", "requirements.txt"):
        assert disclosure in guide, f"the guide dropped the {disclosure!r} caveat"


def test_polarity_ablation_artifact_is_regenerable_and_current():
    """Table 4.4's artifact had no generator and an orphan code hash.

    The two-arm capability existed but was unreachable from the CLI, so the table
    could not be regenerated. `--gate-ablation` now produces it; this guard keeps
    the chapter pointed at an artifact whose recorded h2l/core.py hash matches
    the current file.
    """
    import hashlib
    import json

    ch4 = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")

    # The generator flag must still exist.
    polarity_source = (ROOT / "eval/evaluate_sentence_polarity.py").read_text(encoding="utf-8")
    assert "--gate-ablation" in polarity_source
    assert "def run_gate_ablation" in polarity_source

    # Find the ablation artifact the chapter cites and check its provenance.
    artifacts = sorted((ROOT / "evaluation_results").glob("polarity_gate_ablation_*.json"))
    assert artifacts, "no polarity gate ablation artifact present"
    cited = [a for a in artifacts if a.name in ch4]
    assert cited, f"chapter 4 cites none of {[a.name for a in artifacts]}"

    payload = json.loads(cited[-1].read_text(encoding="utf-8"))
    recorded = payload["metadata"]["h2l_core_sha256"]
    current = hashlib.sha256((ROOT / "h2l/core.py").read_bytes()).hexdigest()
    assert recorded == current, (
        f"table 4.4's artifact was built from h2l/core.py {recorded[:12]} but the "
        f"file is now {current[:12]}; rerun "
        "`python eval/evaluate_sentence_polarity.py --gate-ablation`"
    )

    # Both arms must be present, and the chapter's headline figures must match.
    conditions = payload["conditions"]
    assert set(conditions) == {"no_gate", "with_gate"}
    no_gate = conditions["no_gate"]["overall"]
    with_gate = conditions["with_gate"]["overall"]
    assert f"{no_gate['accuracy'] * 100:.2f}%" in ch4
    assert f"{with_gate['accuracy'] * 100:.2f}%" in ch4
    assert with_gate["negation_detection_rate"] > no_gate["negation_detection_rate"]


def test_table42_exact_match_comes_from_the_artifact_not_a_literal():
    """Table 4.2's Exact Match column must be measured, not typed.

    Rows (1) and (2) carried 9.9% and 22.8% as literals in
    summarize_thesis_master_results.py because evaluate_l1_variants.py never
    computed exact match. The measured rates are 4.95% and 21.78%, so the first
    literal was about double the truth. Two scripts also wrote the same .tex
    file, so whichever ran last won and the stale figures could silently return.
    """
    import json

    artifact = json.loads(
        (ROOT / "evaluation_results/l1_variants_evaluation.json").read_text(encoding="utf-8")
    )

    # 1. The evaluator must emit exact match, with the same definition the L2
    #    comparison uses (fp == 0 and fn == 0). The stored rate is rounded to
    #    four decimals, so compare against the rounded quotient.
    for arm in ("baseline", "context_gated"):
        stored_rate = artifact[arm].get("exact_match_rate")
        assert stored_rate is not None, f"{arm} lost its exact_match_rate field"
        cases = artifact[arm]["exact_match_cases"]
        total = artifact[arm]["cases"]
        assert stored_rate == round(cases / total, 4), (
            f"{arm} exact_match_rate {stored_rate} does not match {cases}/{total}"
        )

    # 2. The summariser must read it rather than hardcode it.
    summariser = (ROOT / "summarize_thesis_master_results.py").read_text(encoding="utf-8")
    for literal in ("0.099", "0.228"):
        for line in summariser.splitlines():
            if literal in line:
                assert line.lstrip().startswith("#"), (
                    f"summarize_thesis_master_results.py states {literal} as a value again: {line}"
                )

    # 3. The chapter must show the measured percentages.
    ch4 = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")
    for arm in ("baseline", "context_gated"):
        rendered = f"{artifact[arm]['exact_match_rate'] * 100:.2f}%"
        assert rendered in ch4, f"table 4.2 does not state the measured {arm} exact match {rendered}"

    # 4. The stale literals must not be presented as findings anywhere in the
    #    report (correction notes may cite them).
    for document in (
        ROOT / "md_report/chapters/ch4_results.md",
        ROOT / "md_report/slides_h2l_presentation.md",
    ):
        if not document.exists():
            continue
        for line_number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
            if "9.9%" in line and "22.8%" in line:
                assert line.lstrip().startswith(">"), (
                    f"{document.name}:{line_number} restates the retracted exact-match figures"
                )

    # 5. The duplicate LaTeX writer must refuse to run rather than overwrite.
    legacy = (ROOT / "update_master_table.py").read_text(encoding="utf-8")
    assert "Deprecated" in legacy, "update_master_table.py can overwrite the .tex again"
    assert "SystemExit(1)" in legacy


def test_master_latex_table_matches_the_artifacts():
    """The generated .tex must agree with the artifacts it claims to summarise."""
    import json

    tex_path = ROOT / "evaluation_results/master_thesis_table.tex"
    if not tex_path.exists():
        import pytest

        pytest.skip("master_thesis_table.tex not generated")
    tex = tex_path.read_text(encoding="utf-8")

    l1 = json.loads(
        (ROOT / "evaluation_results/l1_variants_evaluation.json").read_text(encoding="utf-8")
    )
    for arm in ("baseline", "context_gated"):
        row = l1[arm]
        # Micro-F1 previously read 0.2310 / 0.3120 in the literal block against
        # artifact values of 0.1990 / 0.2579.
        assert f"{row['micro_f1']:.4f}" in tex, (
            f"the .tex does not carry the artifact Micro-F1 for {arm}"
        )
        assert f"{row['exact_match_rate']:.1%}".replace("%", "\\%") in tex, (
            f"the .tex does not carry the artifact exact match for {arm}"
        )
    for stale in ("0.2310", "0.3120", "9.9\\%"):
        assert stale not in tex, f"the .tex regained the stale value {stale}"


def test_thesis_markdown_code_fences_are_balanced():
    """An unclosed ``` swallows the prose that follows it.

    ch4_results.md shipped with two stray fences: one after the ADV_004
    provenance note and one after the IMPLICIT_051F27 explanation. Between them
    they turned roughly 80 lines of findings, tables and limitation notes into a
    code block, so a reader of the rendered chapter saw raw markup instead of
    the text — including the provenance footnotes that make the numbers
    traceable. Parity is the cheap invariant that catches it.
    """
    documents = sorted((ROOT / "md_report/chapters").glob("*.md"))
    documents.append(ROOT / "md_report/THESIS_FULL_MASTER.md")

    unbalanced = []
    for path in documents:
        if not path.exists():
            continue
        fences = [
            line_number
            for line_number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1
            )
            if line.lstrip().startswith("```")
        ]
        if len(fences) % 2:
            unbalanced.append((path.name, len(fences), fences[-1]))

    assert not unbalanced, (
        "unclosed code fence(s) — the prose after them renders as a code block: "
        + "; ".join(f"{name}: {count} fences, last at line {last}" for name, count, last in unbalanced)
    )


def test_archived_evidence_scope_is_declared():
    """The builder still targets the archived 95-case protocol; keep that visible."""
    assert EVIDENCE_SCOPE == "archived_historical_95_case"
    for path in HISTORICAL_CHAPTER4_FILES:
        # thesis_full_ch4_results.md was deleted in commit 88e116ab
        # ("remove outdated draft chapters"); skip files that no longer exist.
        if path.name == "ch4_results.md" or not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        assert "หลักฐานรองเชิงประวัติ" in text, path
