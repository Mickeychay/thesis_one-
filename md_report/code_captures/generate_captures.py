#!/usr/bin/env python3
"""Render thesis-ready pseudocode derived from the H2L implementation."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

FONT_CODE = "/System/Library/Fonts/Supplemental/Courier New.ttf"
FONT_UI = "/System/Library/Fonts/Supplemental/Tahoma.ttf"
FONT_UI_BOLD = "/System/Library/Fonts/Supplemental/Tahoma Bold.ttf"

CODE_SIZE = 22
LINE_HEIGHT = 34
PAD_X = 42
CODE_X = 128
WIDTH = 2400

COLORS = {
    "bg": "#0B1220", "header": "#111C2F", "footer": "#101A2C",
    "line_a": "#0F1A2C", "line_b": "#122038", "line_no": "#718096",
    "text": "#D6DEEB", "keyword": "#C792EA", "comment": "#6A9955",
    "accent": "#38BDF8", "string": "#C3E88D",
}

KEYWORDS = {
    "INPUT", "OUTPUT", "FOR", "EACH", "IF", "ELSE", "THEN", "END", "RETURN",
    "WHILE", "CALL", "TRY", "CATCH", "ON", "ERROR", "AND", "OR", "NOT", "IN",
}


CAPTURES = [
    {
        "id": "01_ingest_chunking",
        "stage": "STAGE 1 | การเตรียมเอกสารและแบ่ง chunk",
        "title": "Pseudocode: recursive chunking and validation",
        "source": "h2l/ingest.py:138-181, 223-264",
        "placement": "บทที่ 3 §3.4.3 หลังย่อหน้าพารามิเตอร์การแบ่ง chunks",
        "caption": "ภาพที่ 3.x Pseudocode ขั้นตอนทำความสะอาด แบ่งข้อความแบบ recursive และคัดเลือก chunk ที่ผ่านเกณฑ์",
        "lines": [
            "INPUT: processed text documents",
            "FOR EACH document DO",
            "    text <- CLEAN(document.text)",
            "    paragraphs <- SPLIT(text, blank_line)",
            "    sub_chunks <- []",
            "    FOR EACH paragraph IN paragraphs DO",
            "        parts <- RECURSIVE_SPLIT(paragraph, max_length, overlap)",
            "        APPEND parts TO sub_chunks",
            "    END FOR",
            "",
            "    valid_chunks <- []",
            "    FOR EACH (content, index) IN sub_chunks DO",
            "        chunk <- CREATE_CHUNK(content, index)",
            "        chunk.content <- NORMALIZE(chunk.content)",
            "        chunk.id <- HASH(source, content, index)",
            "        IF chunk.char_count AND thai_ratio PASS threshold THEN",
            "            APPEND chunk TO valid_chunks",
            "        END IF",
            "    END FOR",
            "    SAVE valid_chunks AS JSON",
            "END FOR",
            "",
            "MERGE all chunk JSON files",
            "NORMALIZE each record to {chunk_id, text, metadata}",
            "OUTPUT: chunks.json for indexing",
        ],
    },
    {
        "id": "02_l1_detection",
        "stage": "STAGE 2 | L1 keyword + context detection",
        "title": "Pseudocode: L1 evidence, context gate, and confidence",
        "source": "h2l/detector.py:3333-3449",
        "placement": "บทที่ 3 §3.6.1–§3.6.4 หลังคำอธิบาย L1 detection levels",
        "caption": "ภาพที่ 3.x Pseudocode ของ L1 ตั้งแต่ keyword matching, negation filter, context validation จนถึง detection level",
        "lines": [
            "INPUT: case_text, taxonomy",
            "IF case_text is empty OR taxonomy is unavailable THEN RETURN empty result",
            "results <- [] ; needs_l2 <- []",
            "FOR EACH (code, rule) IN taxonomy DO",
            "    matched <- FIND_WORD_BOUNDARY_KEYWORDS(case_text, rule.keywords)",
            "    spans <- RECORD_EVIDENCE_SPANS(case_text, matched)",
            "    IF matched is empty THEN CONTINUE",
            "",
            "    IF matched contains only broad derived keywords",
            "       AND no exclusive curated anchor exists THEN CONTINUE",
            "    END IF",
            "",
            "    valid, context_multiplier, reason <- CHECK_CONTEXT(code, case_text, spans)",
            "    surviving <- REMOVE_NEGATED_KEYWORDS(matched, spans, case_text)",
            "    IF surviving is empty THEN CONTINUE",
            "",
            "    confidence <- CALCULATE_CONFIDENCE(surviving, rule.keywords, context_multiplier)",
            "    IF valid AND context_multiplier >= 0.80 THEN",
            "        level <- L1",
            "    ELSE",
            "        level <- L1-NeedsValidation",
            "        APPEND code TO needs_l2",
            "    END IF",
            "",
            "    APPEND candidate(code, confidence, level, reason, spans) TO results",
            "END FOR",
            "",
            "results <- RESOLVE_CONFLICTS_AND_DEDUPLICATE(results)",
            "results <- FILTER_NEGATED_PROBLEMS(results, case_text)",
            "metadata <- {needs_l2, conflicts, filtered_out}",
            "OUTPUT: results, metadata",
        ],
    },
    {
        "id": "03_l2_validation",
        "stage": "STAGE 3 | L2 semantic validation",
        "title": "Pseudocode: selective L2 validation and grounded JSON",
        "source": "h2l/detector.py:3829-4045",
        "placement": "บทที่ 3 §3.7.1–§3.7.3 หลังเงื่อนไขเรียก L2 และรูปแบบ JSON",
        "caption": "ภาพที่ 3.x Pseudocode การส่ง candidate ให้ LLM ตรวจสอบ การค้นหาปัญหาแฝง และการใช้ fallback เมื่อไม่มี verdict",
        "lines": [
            "INPUT: case_text, L1_candidates, needs_l2, conflicts, taxonomy",
            "IF L2 is not ready THEN RETURN L1_candidates, [], {}",
            "",
            "prompt_context <- FORMAT_L1_CONTEXT(L1_candidates, needs_l2, conflicts, taxonomy)",
            "prompt <- SYSTEM_RULES + JSON_SCHEMA + case_text + prompt_context",
            "response <- CALL_LLM(prompt, temperature=0.3, response_format=JSON)",
            "",
            "IF response is truncated OR schema is invalid THEN",
            "    response <- RETRY_ONCE_WITH_CORRECTIVE_INSTRUCTION(response)",
            "END IF",
            "",
            "IF response remains unusable THEN",
            "    RETURN UNADJUDICATED_FALLBACK(L1_candidates, needs_l2, reason)",
            "END IF",
            "",
            "validated_data <- response.validated_codes",
            "implicit_data <- response.implicit_problems",
            "validated <- PROCESS_VALIDATION(L1_candidates, validated_data, case_text)",
            "implicit <- PROCESS_IMPLICIT(implicit_data, L1_candidates, taxonomy)",
            "context <- response.context_analysis",
            "",
            "RETURN validated, implicit, context",
            "",
            "JSON_SCHEMA (ย่อ):",
            "    validated_codes: [{code, is_valid, reason}]",
            "    implicit_problems: [{code, confidence, evidence}]",
            "    context_analysis: {actor, target, relationship, demographic_group}",
        ],
    },
    {
        "id": "04_hybrid_retrieval",
        "stage": "STAGE 4 | Retrieval pipeline",
        "title": "Pseudocode: BM25 + dense search + RRF + reranking",
        "source": "h2l/retriever.py:49-58, 306-340",
        "placement": "บทที่ 3 §3.8.2–§3.8.3 หลังคำอธิบาย dual-path retrieval",
        "caption": "ภาพที่ 3.x Pseudocode การค้นคืนสองเส้นทาง การรวมอันดับด้วย RRF และการจัดอันดับซ้ำด้วย cross-encoder",
        "lines": [
            "FUNCTION RETRIEVE(query, top_k) DO",
            "    IF query is empty THEN RETURN []",
            "    dense_hits <- DENSE_INDEX.SEARCH(query, bm25_k)",
            "    bm25_hits <- THAI_BM25.SEARCH(query, bm25_k)",
            "",
            "    IF dense_hits AND bm25_hits THEN",
            "        fused <- RRF_FUSION(dense_hits, bm25_hits, fusion_k, rrf_k)",
            "    ELSE IF bm25_hits THEN",
            "        fused <- FIRST(bm25_hits, fusion_k)",
            "    ELSE",
            "        fused <- FIRST(dense_hits, fusion_k)",
            "    END IF",
            "",
            "    candidates <- LOOKUP_DOCUMENTS(fused)",
            "    IF candidates is empty THEN RETURN []",
            "",
            "    IF reranker is enabled THEN",
            "        ranked <- CROSS_ENCODER_RERANK(query, candidates, top_k)",
            "        results <- ATTACH(base_score, rerank_score, ranked)",
            "    ELSE",
            "        results <- BUILD_RESULTS(candidates, fused, top_k)",
            "    END IF",
            "    RETURN results",
            "END FUNCTION",
            "",
            "RRF score(doc) <- SUM over rankings of 1 / (rrf_k + rank(doc))",
        ],
    },
    {
        "id": "05_h2l_scoring",
        "stage": "STAGE 5 | H2L scoring",
        "title": "Pseudocode: problem-aware scoring and breakdown",
        "source": "h2l/core.py:1358-1438, 1525-1593",
        "placement": "บทที่ 3 §3.9.1–§3.9.3 ก่อนตัวอย่าง breakdown",
        "caption": "ภาพที่ 3.x Pseudocode การรวม feature ต่อปัญหา การคำนวณ boost และคะแนนสุดท้ายของเอกสาร",
        "lines": [
            "FUNCTION H2L_SCORE(rerank_score, problems, document, query) DO",
            "    IF problems is empty THEN RETURN rerank_score, no_problem_breakdown",
            "    priors <- DIRICHLET_SMOOTHED_PRIOR(problems)",
            "    entropy <- SEVERITY_ENTROPY(priors)",
            "    kl_penalty <- KL_CONCENTRATION_PENALTY(priors)",
            "    alpha <- ADAPTIVE_ALPHA(problems) * REGULARIZE(entropy, kl_penalty)",
            "",
            "    weighted_sum <- 0 ; factors <- []",
            "    FOR EACH problem p IN problems DO",
            "        detect <- CALIBRATED_DETECTION_CONFIDENCE(p)",
            "        semantic <- DOCUMENT_PROBLEM_SIMILARITY(document, p)",
            "        prior <- priors[p.code] ; specificity <- IDF(p)",
            "        polarity <- SENTENCE_POLARITY_GATE(p, query)",
            "        phi <- WEIGHTED_FEATURE_SUM(detect, semantic, prior, specificity, polarity)",
            "        contribution <- CO_OCCURRENCE_WEIGHT(p) * phi",
            "        weighted_sum <- weighted_sum + contribution",
            "        APPEND feature breakdown TO factors",
            "    END FOR",
            "",
            "    mean_contribution <- weighted_sum / MAX(count(problems), 1)",
            "    boost <- EXP(CLAMP(alpha * mean_contribution, -3, 3))",
            "    final_score <- rerank_score * boost * BAYESIAN_RELEVANCE_PRIOR(problems)",
            "    RETURN final_score, {alpha, factors, boost, final_score}",
            "END FUNCTION",
        ],
    },
    {
        "id": "06_polarity_gate",
        "stage": "STAGE 5 | Contextual polarity gates",
        "title": "Pseudocode: negation, length, and subject gates",
        "source": "h2l/core.py:995-1120",
        "placement": "บทที่ 3 §3.10.1–§3.10.3 หลังคำอธิบาย G_neg, G_len และ G_sub",
        "caption": "ภาพที่ 3.x Pseudocode การคำนวณ polarity gates จากการปฏิเสธ ความยาวข้อความ และ subject/actor",
        "lines": [
            "FUNCTION SENTENCE_POLARITY(problem, query) DO",
            "    IF polarity gate is disabled OR query is empty THEN RETURN all gates = 1.0",
            "    terms <- problem.keywords + problem.name",
            "",
            "    negated <- 0 ; matched <- 0",
            "    FOR EACH term IN terms DO",
            "        IF term not found in query THEN CONTINUE",
            "        matched <- matched + 1",
            "        window <- ADAPTIVE_LOOKBACK(query, term)",
            "        window <- CUT_AT_CLAUSE_BOUNDARY(window)",
            "        IF latest negation marker exists AND no tone exception THEN",
            "            negated <- negated + 1",
            "        END IF",
            "    END FOR",
            "    G_neg <- CLAMP(1 - NEG_LAMBDA * negated / MAX(matched, 1), 0.1, 1.0)",
            "",
            "    length <- CHARACTER_LENGTH(query)",
            "    G_len <- MIN(1.0, LOG10(length / 10 + 1) + 0.5)",
            "",
            "    G_sub <- 1.0 ; severity <- problem.severity",
            "    IF severity >= subject_threshold AND query refers to others THEN",
            "        G_sub <- reported_lambda IF reported framing ELSE subject_lambda",
            "    END IF",
            "",
            "    G_total <- G_neg * G_len * G_sub",
            "    RETURN {G_total, G_neg, G_len, G_sub, window_size}",
            "END FUNCTION",
        ],
    },
    {
        "id": "07_evaluation",
        "stage": "STAGE 6 | Evaluation",
        "title": "Pseudocode: rank metrics and H2L post-filter evaluation",
        "source": "eval/run_benchmark.py:353-380, 964-1045",
        "placement": "บทที่ 3 §3.12.3–§3.12.5 หลัง metrics และ paired comparison",
        "caption": "ภาพที่ 3.x Pseudocode การคำนวณ metrics และการประเมิน baseline เทียบกับ H2L ในรูปแบบ post-filter",
        "lines": [
            "FUNCTION COMPUTE_METRICS(relevance_grades, K = {3,5,10,15}) DO",
            "    total_relevant <- COUNT(grade > 0)",
            "    metrics <- {MAP, MRR, total_docs, total_relevant}",
            "    FOR EACH k IN K DO",
            "        metrics[P@k] <- PRECISION_AT_K(grades, k)",
            "        metrics[R@k] <- RECALL_AT_K(grades, k, total_relevant)",
            "        metrics[F1@k] <- F1_AT_K(grades, k, total_relevant)",
            "        metrics[nDCG@k] <- NDCG_AT_K(grades, k)",
            "        metrics[MAP@k] <- MAP(grades[1:k])",
            "        metrics[MRR@k] <- MRR(grades[1:k])",
            "    END FOR",
            "    RETURN metrics",
            "END FUNCTION",
            "",
            "FUNCTION H2L_POST_FILTER(base_retriever, query, explicit_problems) DO",
            "    results <- base_retriever.RETRIEVE(query)",
            "    IF results is empty OR explicit_problems is empty THEN RETURN results",
            "    FOR EACH result IN results DO",
            "        result.final_score <- H2L_SCORE(result.rerank_score, explicit_problems, result.doc)",
            "    END FOR",
            "    SORT results BY final_score DESCENDING",
            "    RETURN results",
            "END FUNCTION",
            "",
            "FOR EACH query DO",
            "    baseline <- BASELINE_RETRIEVAL(query)",
            "    h2l <- H2L_POST_FILTER(baseline, query, detected_problems)",
            "    grades <- APPLY_QRELS(h2l)",
            "    REPORT COMPUTE_METRICS(grades)",
            "END FOR",
        ],
    },
]


def load_font(path: str, size: int):
    return ImageFont.truetype(path, size)


def draw_text_runs(draw, x, y, text, code_font, thai_font, color):
    run = ""
    run_is_thai = None
    for char in text:
        char_is_thai = "\u0e00" <= char <= "\u0e7f"
        if run and char_is_thai != run_is_thai:
            selected = thai_font if run_is_thai else code_font
            draw.text((x, y), run, font=selected, fill=color)
            x += draw.textlength(run, font=selected)
            run = ""
        run += char
        run_is_thai = char_is_thai
    if run:
        selected = thai_font if run_is_thai else code_font
        draw.text((x, y), run, font=selected, fill=color)


def draw_pseudocode_line(draw, y, number, text, code_font, thai_font):
    draw.text((PAD_X, y), f"{number:>2}", font=code_font, fill=COLORS["line_no"])
    # Keep the pseudocode compact while highlighting control words.
    x = CODE_X
    for index, word in enumerate(text.split(" ")):
        if index:
            word = " " + word
        upper = word.strip().upper().strip(":")
        color = COLORS["keyword"] if upper in KEYWORDS else COLORS["text"]
        if word.lstrip().startswith("#"):
            color = COLORS["comment"]
        draw_text_runs(draw, x, y, word, code_font, thai_font, color)
        selected = thai_font if any("\u0e00" <= char <= "\u0e7f" for char in word) else code_font
        x += draw.textlength(word, font=selected)


def render(item):
    code_font = load_font(FONT_CODE, CODE_SIZE)
    thai_font = load_font(FONT_UI, CODE_SIZE)
    ui_font = load_font(FONT_UI, 26)
    ui_bold = load_font(FONT_UI_BOLD, 32)
    small = load_font(FONT_UI, 22)
    header_h, footer_h = 134, 94
    height = header_h + len(item["lines"]) * LINE_HEIGHT + footer_h
    image = Image.new("RGB", (WIDTH, height), COLORS["bg"])
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, header_h), fill=COLORS["header"])
    draw.rectangle((0, 0, 18, header_h), fill=COLORS["accent"])
    draw.text((PAD_X, 22), item["stage"], font=ui_font, fill=COLORS["accent"])
    draw.text((PAD_X, 62), item["title"], font=ui_bold, fill="#F8FAFC")
    source_w = draw.textlength(item["source"], font=small)
    draw.text((WIDTH - PAD_X - source_w, 28), item["source"], font=small, fill="#A7B5C9")

    y = header_h
    for index, line in enumerate(item["lines"], start=1):
        draw.rectangle((0, y, WIDTH, y + LINE_HEIGHT), fill=COLORS["line_a"] if index % 2 else COLORS["line_b"])
        draw_pseudocode_line(draw, y + 5, index, line, code_font, thai_font)
        y += LINE_HEIGHT

    draw.rectangle((0, y, WIDTH, y + footer_h), fill=COLORS["footer"])
    draw.text((PAD_X, y + 20), "PSEUDOCODE | สรุปเชิงวิธีวิจัย ไม่ใช่ source code ที่นำไปรันได้", font=small, fill="#A7B5C9")
    draw.text((PAD_X, y + 54), item["caption"], font=small, fill="#E2E8F0")
    path = OUT / f"{item['id']}.png"
    image.save(path, format="PNG", dpi=(300, 300), optimize=True)
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for item in CAPTURES:
        path = render(item)
        manifest.append({
            "file": path.name,
            "type": "pseudocode",
            "stage": item["stage"],
            "implementation_basis": item["source"],
            "placement": item["placement"],
            "caption": item["caption"],
        })
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"created {len(manifest)} pseudocode captures in {OUT}")


if __name__ == "__main__":
    main()
