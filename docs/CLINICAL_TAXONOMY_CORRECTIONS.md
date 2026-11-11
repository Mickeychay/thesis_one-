# Clinical taxonomy corrections

Reviewed 2026-10-13. These changes correct specific terminology and coding errors in the live detector. They do not establish clinical validation of the system or replace assessment by a qualified professional.

## Live behavior

- **F91** now means **Conduct disorders**, consistent with WHO ICD-10. Reported NSSI/self-injury is represented by **LOCAL_NSSI**, a local behavior concept. Its label requires assessment of intent; a generic self-injury report does not establish either suicidal or non-suicidal intent.
- **F14.2** now means cocaine dependence. Explicit reported yaba/methamphetamine dependence maps to **F15.2**, a diagnostic candidate requiring confirmation.
- **F15.1** is harmful use of other stimulants, requiring evidence of damage to health. Plain reports of using yaba/methamphetamine map to **LOCAL_STIMULANT_USE**, which establishes neither harmful use nor dependence.
- **F32-F33** is labeled depressive episode/recurrent depressive disorder. A range cannot establish severe depression or psychotic features; those require assessment and a supported subcode.
- **M.S.C.A.** is Mental Self Care Assessment, distinct from the **Zarit Burden Interview (ZBI)**. Instrument recommendation metadata now keeps them separate. No questionnaire scores, response collection, or scoring thresholds were added.

Corrected entries carry `coding_system`, `concept_status`, `coding_note`, and `source_url`. Local codes are explicitly non-ICD concepts. Existing `severity` values remain retrieval taxonomy priors, not measured symptom severity. A detected term/code remains a system finding, not a confirmed diagnosis. Historical API findings with the former F91/NSSI, F14.2/yaba, and F32-F33/severe-psychosis pairings retain explicit coding warnings.

Explicit self-directed cutting phrases (for example, `กรีดข้อมือตัวเอง` and `ตัดข้อมือตนเอง`) can trigger the local safety concept with self-reference and temporal validation. Wounds plus an ambiguous statement such as `ตัดเอง` require contextual/semantic review; the deterministic keyword layer does not assume self-injury or intent from that phrase alone. Absence of a detector finding is not evidence of absence of a safety concern. In particular, the two legacy `MENTAL_008` narratives describe wrist wounds and `ตัดเอง` indirectly, so the limited L1-only operational audit does not demonstrate safety sensitivity for those cases.

## Historical data requiring adjudication

Neither `data/expanded_ground_truth.json` nor `data/expanded_ground_truth_rq6_95protocol.json` was rewritten. Both files contain the same affected IDs:

- F91 labeled NSSI: **MENTAL_008**, **MENTAL_008_PAR_01** (test); **LOVE_003** (train).
- F14.2 labeled yaba: **HOMELESS_002**, **HOMELESS_002_PAR_01** (train).
- F15.1 labeled plain yaba use: **SUBSTANCE_005**, **HIV_TB_005**, **HIV_TB_005_PAR_01** (train). Harmful-use criteria need review of the actual clinical evidence; they must not be inferred solely from the old label.
- F15.2 occurs in **SUBSTANCE_001**, **REHAB_003**, **REHAB_003_PAR_01** (train). The latter two describe a history/in-remission context and warrant review of time/status when migrating; the stimulant family itself is appropriate.

Thus **2 of the existing 101 test cases contain the F91/NSSI coding conflict**; none of these F14.2/F15.1/F15.2 examples is in that test split. Other gold issues were not exhaustively adjudicated by this targeted correction.

Saved evaluation artifacts remain historical observations under their recorded taxonomy, gold, qrels, and settings. Changing the live taxonomy changes its hash. Do not rewrite stored scores or relabel historical outputs to imply a rerun. A current detector execution on 101 cases can demonstrate operational behavior; quality scores against the unadjudicated legacy labels cannot establish current clinical coding accuracy. A future quality benchmark needs versioned, professionally adjudicated gold and regenerated qrels, with new run metadata and artifacts kept alongside the originals.

The [2026-10-13 operational audit](../evaluation_results/clinical_runtime_audit_20261013.json) completed all 101 test narratives with the current taxonomy, `use_l2=False`, and `baseline_mode=False` (L1 with context gating). It records actual detected/filtered codes, execution times, and input hashes. It does not compute quality scores or test L2, dense retrieval, or reranking.

## Primary references and local source

- [WHO ICD-10 F91 — Conduct disorders](https://icd.who.int/browse10/2019/en#/F91).
- [WHO ICD-10 F14 — cocaine](https://icd.who.int/browse10/2019/en#/F14), with fourth-character `.2` dependence syndrome.
- [WHO ICD-10 F15 — other stimulants, including caffeine](https://icd.who.int/browse10/2019/en#/F15), with `.1` harmful use and `.2` dependence syndrome. The shared F10-F19 modifiers define harmful use as a pattern causing damage to physical or mental health, and dependence as a cluster of behavioral, cognitive, and physiological phenomena after repeated use.
- [WHO ICD-10 F32 — Depressive episode](https://icd.who.int/browse10/2019/en#/F32) and [F33 — Recurrent depressive disorder](https://icd.who.int/browse10/2019/en#/F33). The definitions distinguish mild/moderate/severe episodes and severe episodes with versus without psychotic symptoms.
- Local corpus: `data/processed/ เครื่องมือการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์_compressed_typhoon.txt`, M.S.C.A. section at line 1326, and original `docs/ เครื่องมือการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์_compressed.pdf`. The self-care questionnaire is separate from caregiver-burden measurement. The local source identity does not validate an automated scoring implementation.

WHO definitions were fetched from the WHO browser on the review date. Regression coverage in `tests/test_clinical_taxonomy.py` verifies the specific live mappings, explicit-code behavior, separation of plain use from diagnoses, negation, non-psychotic depression-group labeling, and distinct instrument identities.
