import hashlib
import json
import sys
from pathlib import Path

from scripts.build_chapter4_evidence import EVIDENCE_SCOPE


ROOT = Path(__file__).resolve().parents[1]
ACTIVE_CHAPTER5_FILES = (
    ROOT / "md_report/THESIS_FULL_MASTER.md",
    ROOT / "md_report/chapters/ch5_conclusion.md",
    ROOT / "md_report/thesis_full_ch5_conclusion.md",
)
HISTORICAL_CHAPTER4_FILES = (
    ROOT / "md_report/chapters/ch4_results.md",
    ROOT / "md_report/thesis_full_ch4_results.md",
    ROOT / "md_report/thesis_ch4_verified_20260807.md",
)


def test_active_chapter5_claims_match_two_sided_single_run_evidence():
    """Chapter 5 must not carry retracted or untraceable retrieval claims.

    The frozen-matrix figures this test previously pinned (Holm p = 0.0676 /
    0.0379 and MAP 0.2472 / MRR 0.2781 / nDCG@10 0.2763) could not be traced to
    any artifact in the repository, so they were retracted on 2026-09-07 and
    replaced with the BM25 -> H2L-BM25 pair measured on the current taxonomy.
    """
    stale_claims = (
        "Holm p = 0.034",
        "Holm p = 0.019",
        "p >= 0.541",
        "p ≥ 0.541",
        "บนการรันประมวลผลซ้ำ 3 รอบ",
        "98.2%",
        "Production-Ready",
        # Retracted frozen-matrix figures with no source artifact
        "MAP = 0.2472",
        "MRR = 0.2781",
        "nDCG@10 = 0.2763",
        "Holm p = 0.0676",
        "Holm p = 0.3113",
        "Accuracy = 89.00%",
    )

    for path in ACTIVE_CHAPTER5_FILES:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for claim in stale_claims:
            assert claim not in text, f"{path} still carries retracted claim {claim!r}"


def test_chapter5_reports_verified_full_benchmark():
    """Chapter 5 must report the completed 8-strategy run, including its negative findings.

    The benchmark finished all 8 strategies x 101 cases on 2026-09-07. This guards
    both that the winning numbers are present and that the two honest caveats are
    not quietly dropped: H2L does not significantly help dense-only retrieval, and
    over-detection hurts when there is no cross-encoder reranker.
    """
    text = (ROOT / "md_report/chapters/ch5_conclusion.md").read_text(encoding="utf-8")

    # Current retrieval values come from shared automated corpus qrels.
    for value in ("0.1853", "0.3232", "0.4951", "0.3189"):
        assert value in text, f"missing h2l-hybrid value {value}"
    for value in ("0.0695", "0.1802", "0.1603", "0.3176"):
        assert value in text, f"missing BM25-pair value {value}"

    # provenance must point at the completed derived artifact.
    assert "retrieval_qrels_derived_20260912/retrieval_qrels_cases.json" in text
    assert "05d0937b2d90" in text

    # negative / limiting findings must survive
    assert "0.0627" in text, "Naive RAG MRR failing Holm correction must be stated"
    assert "automated corpus qrels" in text
    assert "human judgment" in text


def test_master_uses_current_polarity_strata_and_runtime_adversarial_metrics():
    text = (ROOT / "md_report/THESIS_FULL_MASTER.md").read_text(encoding="utf-8")

    assert "| unknown | 56 | 0 | 0.0000 | 0.0357 |" in text
    assert "| H2L-hybrid | 0.0500 | 0.0500 | 0.0574 | 0.0574 |" in text
    assert "การเปรียบเทียบรูปแบบ window หลายค่าที่เคยจัดทำ" in text


def test_current_ground_truth_audit_matches_226_case_dataset():
    audit_path = ROOT / "evaluation_results/ground_truth_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))

    assert audit["total_cases"] == 226
    assert audit["split_counts"] == {"train": 125, "test": 101}
    assert audit["augmentation_counts"]["original"] == 105
    assert audit["cross_split_families"] == []
    assert audit["exact_duplicates"] == []
    assert audit["near_duplicates"] == []

    digest = hashlib.sha256(audit_path.read_bytes()).hexdigest()[:12]
    master = (ROOT / "md_report/THESIS_FULL_MASTER.md").read_text(encoding="utf-8")
    assert f"| Ground-truth audit | evaluation_results/ground_truth_audit.json | {digest} |" in master


def test_chapter4_states_its_evidence_status_and_provenance():
    """ch4_results.md is the working chapter 4 again as of 2026-09-07.

    It was previously banner-marked as historical secondary evidence because its
    numbers came from a different taxonomy revision. Those numbers have since
    been rebuilt from current artifacts (or retracted where no artifact existed),
    so what this guards now is that the chapter states its provenance and that
    the still-unsourced tables stay labelled as retracted.

        Tables 4.12 (RQ6) and 4.13 (RQ1) were rebuilt from real ablation artifacts
        on 2026-09-12 and 2026-09-08, so they are no longer retracted; the
        assertions below pin them to their source CSVs instead. 4.14 and 4.17
        have no artifact yet.
    """
    ch4 = ROOT / "md_report/chapters/ch4_results.md"
    text = ch4.read_text(encoding="utf-8")

    # provenance of the current dataset and taxonomy must be stated up front
    assert "581ae6ec8c40" in text
    assert "05d0937b2d90" in text

    # tables with no source artifact must remain marked as retracted
    for table in ("4.11", "4.14", "4.17"):
        assert f"ตารางที่ {table} ถูกถอนออก" in text, f"table {table} lost its retraction notice"

    # 4.11's retraction must name why, not just that it is gone: it cited models
    # (Qwen2.5 7B/14B) that are not in L2_MODEL_OPTIONS and a 68-case protocol
    # that matches no artifact. A silent gap in the numbering reads as a
    # formatting accident rather than a withdrawal of evidence.
    assert "Qwen2.5" in text, "table 4.11's retraction must name the models it cited"
    assert "68" in text, "table 4.11's retraction must name the case count it claimed"

    # rebuilt tables must cite the artifact they were regenerated from
    assert "evaluation_results/rq6_scorefix_20260912_v3/rq6_results.csv" in text, "table 4.12 lost its artifact citation"
    assert "ablation_results/rq1_results.csv" in text, "table 4.13 lost its artifact citation"

    # fabricated case IDs must not come back
    for fake in ("TEST_042", "TEST_067", "TEST_019"):
        assert fake not in text, f"{fake} does not exist in the dataset"

    # the retracted ablation percentages must not be restated as findings
    for claim in ("-14.2%", "-9.3%", "30/68 cases"):
        assert claim not in text, f"retracted ablation claim {claim!r} is back"


def test_chapter4_rebuilt_ablation_tables_match_their_artifacts():
    """Tables 4.12 and 4.13 must keep matching the CSVs they were built from.

    Both were fabricated once and retracted, so the guard is now numeric: if a
    rerun changes the artifact, the chapter has to be regenerated rather than
    left carrying figures that no longer trace back.
    """
    import csv
    from statistics import fmean

    text = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")

    def column_means(path, metrics):
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        by_variant = {}
        for row in rows:
            by_variant.setdefault(row["variant"], []).append(row)
        return {
            variant: {m: fmean(float(r[m]) for r in group) for m in metrics}
            for variant, group in by_variant.items()
        }

    # Table 4.12 — RQ6 metrics collapse onto Full V6 for every variant.
    # NOTE: the cause is NOT the cross-encoder reranker (H2L scoring runs after
    # it and overwrites its score). Four of the seven components are per-problem
    # factors in a multiplicative formula, so they rescale every document by the
    # same constant and cannot reorder; the other three do reorder, but only
    # among documents sharing a relevance grade, which nDCG's 0/1/2 scale cannot
    # see. See the ch4 §4.5.1 note.
    rq6 = column_means(
        ROOT / "ablation_results/rq6_results.csv",
        ("nDCG@5", "nDCG@10", "MAP", "MRR"),
    )
    assert len(rq6) == 8, "RQ6 should cover 8 configurations"
    full_v6 = rq6["Full V6"]
    for variant, means in rq6.items():
        for metric, value in means.items():
            assert round(value, 4) == round(full_v6[metric], 4), (
                f"{variant} {metric} diverged from Full V6; table 4.12 needs regeneration"
            )
    for value in ("0.3734", "0.4654", "0.4354", "0.4951"):
        assert value in text, f"table 4.12 lost artifact value {value}"

    # Table 4.13 — every reported aggregate must appear verbatim in the chapter.
    rq1 = column_means(
        ROOT / "ablation_results/rq1_results.csv",
        ("P@5", "R@5", "F1@5", "nDCG@5", "nDCG@10", "P@10", "R@10", "F1@10", "MAP", "MRR"),
    )
    with_l2 = rq1["L1+L2 detection"]
    without_l2 = rq1["L1-only detection"]
    for metric, value in with_l2.items():
        assert value >= without_l2[metric], f"L2 no longer improves {metric}"
        assert f"{value:.4f}" in text, f"table 4.13 lost L1+L2 {metric} = {value:.4f}"
        assert f"{without_l2[metric]:.4f}" in text, f"table 4.13 lost L1-only {metric}"


def test_chapter4_rq1_per_case_table_matches_the_artifact_row_by_row():
    """Table 4.13.1's per-case numbers must come from the case it names.

    This guard exists because the table shipped once with NEG_MM_NEG's values
    filed under NEG_MM_NEG_V2 (4 and 6 detections, MAP 0.4250) when the real
    _V2 row is 0 and 1 detections with MAP 0.0000, and with NEG_SM_NEG's L1+L2
    count listed as 3 instead of 1. Aggregate-level guards cannot catch a
    base-vs-_V2 case-ID substitution, so the per-case values are pinned here.
    """
    import csv
    import re

    text = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")
    with (ROOT / "ablation_results/rq1_results.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    by_case = {}
    for row in rows:
        by_case.setdefault(row["case_id"], {})[row["variant"]] = row

    # The table's selection rule: L1-only detected nothing, L1+L2 detected something.
    gained = sorted(
        case_id
        for case_id, arms in by_case.items()
        if int(float(arms["L1-only detection"]["n_problems"])) == 0
        and int(float(arms["L1+L2 detection"]["n_problems"])) > 0
    )
    assert gained == ["ADV_016", "MENTAL_009", "NEG_MM_NEG_V2", "NEG_SM_NEG"], (
        f"the set of coverage-gain cases changed to {gained}; table 4.13.1 needs regeneration"
    )

    # Each case must appear in a markdown row carrying its own artifact values.
    for case_id in gained:
        arms = by_case[case_id]
        l1 = arms["L1-only detection"]
        l2 = arms["L1+L2 detection"]
        row_match = re.search(rf"^\|\s*{re.escape(case_id)}\s*\|.*$", text, re.MULTILINE)
        assert row_match, f"{case_id} has no row in table 4.13.1"
        row_text = row_match.group(0)

        for label, value in (
            ("L1-only detections", int(float(l1["n_problems"]))),
            ("L1+L2 detections", int(float(l2["n_problems"]))),
        ):
            assert f"| {value} |" in row_text, (
                f"{case_id}: {label} = {value} not present in its table row: {row_text}"
            )
        for label, value in (("L1-only MAP", l1["MAP"]), ("L1+L2 MAP", l2["MAP"])):
            assert f"{float(value):.4f}" in row_text, (
                f"{case_id}: {label} = {float(value):.4f} not present in its table row"
            )

    # The two negation cases are true negatives; the chapter must say so rather
    # than presenting the extra detections as a coverage benefit.
    for case_id in ("NEG_MM_NEG_V2", "NEG_SM_NEG"):
        row_text = re.search(rf"^\|\s*{re.escape(case_id)}\s*\|.*$", text, re.MULTILINE).group(0)
        assert "true negative" in row_text, (
            f"{case_id} is a true-negative case; its row must label it as such"
        )


def test_chapter4_reports_rq1_significance_not_just_deltas():
    """A null result must not be presented as an improvement.

    Every RQ1 metric has p >= 0.055 (paired two-sided Wilcoxon, n=101), so the
    chapter has to carry the p-values and say the result is not significant.
    """
    import csv
    from statistics import fmean

    try:
        from scipy.stats import wilcoxon
    except ImportError:  # pragma: no cover - scipy is a hard dependency here
        import pytest

        pytest.skip("scipy unavailable")

    text = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")

    with (ROOT / "ablation_results/rq1_results.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_case = {}
    for row in rows:
        by_case.setdefault(row["case_id"], {})[row["variant"]] = row
    case_ids = sorted(by_case)

    significant = []
    for metric in ("P@5", "nDCG@5", "nDCG@10", "P@10", "MAP", "MRR"):
        a = [float(by_case[c]["L1+L2 detection"][metric]) for c in case_ids]
        b = [float(by_case[c]["L1-only detection"][metric]) for c in case_ids]
        if not any(x != y for x, y in zip(a, b)):
            continue
        p = wilcoxon(a, b, zero_method="wilcox").pvalue
        if p < 0.05:
            significant.append((metric, p))

    assert not significant, (
        f"RQ1 now has significant metrics {significant}; the chapter's null-result "
        "framing must be updated"
    )
    # The chapter must disclose the test rather than reporting deltas alone.
    assert "0.0551" in text, "P@10 p-value missing from chapter 4"
    assert "0.5663" in text, "nDCG@5 p-value missing from chapter 4"
    assert "ไม่มีเมทริกซ์ใดถึงระดับนัยสำคัญ" in text, (
        "chapter 4 must state that no RQ1 metric reaches significance"
    )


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


def test_chapter4_latency_and_model_comparison_claims_match_the_artifact():
    """Table 4.10 must not crown a winner without a test, and latency labels
    must match what was actually measured.

    The row read "Throughput (average per case) 26.5s / 15.8s" while the
    artifact records those as median L2 latency; the means are 39.5s and 20.9s.
    Chapter 5 separately claimed h2l-hybrid runs at ~1.04 s/case when the
    measured mean is 25.5 s/case.
    """
    import json
    import re

    ch4 = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")
    ch5 = (ROOT / "md_report/chapters/ch5_conclusion.md").read_text(encoding="utf-8")

    comparison = ROOT / "evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json"
    if comparison.exists():
        aggregates = json.loads(comparison.read_text(encoding="utf-8"))["aggregates"]
        typhoon = aggregates["h2l/typhoon2-8b-instruct:latest"]["latency_ms"]
        gemma = aggregates["h2l/typhoon2.1-gemma3-4b:latest"]["latency_ms"]
        # Values quoted in the chapter are the medians, so the chapter must say so.
        assert round(typhoon["median_l2"] / 1000, 1) == 26.5
        assert round(gemma["median_l2"] / 1000, 1) == 15.9
        assert "median" in ch4.lower(), "table 4.10 must label its latency as median"

    # No winner trophies inside table rows. The correction note may mention the
    # symbol to explain what was removed, so only table rows are checked.
    table_rows = [line for line in ch4.splitlines() if line.lstrip().startswith("|")]
    for row in table_rows:
        assert "🏆" not in row, f"table row still crowns a winner: {row}"
        assert "⚡" not in row, f"table row still crowns a winner: {row}"

    # The retracted 1.04 s/case figure must not be stated as a finding. The
    # correction note cites it as retracted, so bare numeric use is what fails.
    for line in ch5.splitlines():
        if "1.04" in line:
            assert "แก้ไข" in line or "ก่อนหน้า" in line, (
                f"the retracted 1.04 s/case latency claim is presented as fact: {line}"
            )

    latest_cases = ROOT / "evaluation_results/proper_eval_latest_cases.json"
    if latest_cases.exists():
        rows = json.loads(latest_cases.read_text(encoding="utf-8"))["per_strategy"]["h2l-hybrid"]
        times = [
            r["metrics"]["retrieval_time"]
            for r in rows
            if isinstance(r.get("metrics"), dict) and r["metrics"].get("retrieval_time")
        ]
        mean_seconds = sum(times) / len(times)
        assert 20 < mean_seconds < 32, f"h2l-hybrid latency moved to {mean_seconds:.1f}s"
        assert f"{mean_seconds:.1f}" in ch5, (
            f"chapter 5 must state the measured latency {mean_seconds:.1f} s/case"
        )


def test_chapters_disclose_the_metric_denominator_and_circularity_threats():
    """Reported IR metrics use a retrieved-only denominator and taxonomy-derived
    relevance labels; both must be disclosed where the numbers appear.
    """
    import json

    ch4 = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")
    ch5 = (ROOT / "md_report/chapters/ch5_conclusion.md").read_text(encoding="utf-8")

    for text, where in ((ch4, "chapter 4"), (ch5, "chapter 5")):
        assert "automated corpus qrels" in text, (
            f"{where} must disclose the corpus qrels source"
        )
        assert "human judgment" in text, (
            f"{where} must disclose that qrels are not human judgment"
        )
        assert "circularity" in text.lower(), (
            f"{where} must disclose the relevance-label circularity"
        )

    # Confirm the condition still holds in the artifact behind tables 4.6-4.8.
    latest = ROOT / "evaluation_results/proper_eval_latest_cases.json"
    if latest.exists():
        per_strategy = json.loads(latest.read_text(encoding="utf-8"))["per_strategy"]
        sources = {
            row["metrics"].get("total_relevant_source")
            for rows in per_strategy.values()
            for row in rows
            if isinstance(row.get("metrics"), dict)
        }
        assert sources == {"retrieved_only"}, (
            "The legacy artifact is retained for historical provenance; the active "
            "derived artifact is validated separately."
        )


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
    for expected in ("S_{final}", "S_{rerank}", "log-linear"):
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
