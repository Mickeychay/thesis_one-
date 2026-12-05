# บทที่ 5: สรุปผล อภิปราย และข้อเสนอแนะ (Conclusions, Discussion, and Future Work)

> **สถานะหลักฐาน (ปรับปรุง 5 ธันวาคม 2569):** สรุปผลจากการรันวันที่ 2–4 ธันวาคม 2569 บน ground truth SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...` และ automated corpus qrels SHA-256 `41b116add167...` ผลหลักครบ **12 กลยุทธ์ × 101 เคส (1,212 case-evaluations)** ใช้ `problem_source=detected`, `top_k=15` พร้อมผลเสริม `top_k=5,10,20`, gold-problem reference, RQ1–RQ6, L2, polarity และ sensitivity โดยแยกขอบเขตการวัดของแต่ละการทดลอง

---

## 5.1 สรุปผลการตอบโจทย์วิจัย (Summary of Findings)

วิทยานิพนธ์ฉบับนี้พัฒนาระบบ **H2L (A Two-Level Hierarchical Retrieval-Augmented Generation Approach with Polarity Gates for Screening and Differential Diagnosis of Social Problems)** เพื่อวิเคราะห์ข้อความกรณีศึกษาทางสังคมสงเคราะห์และสุขภาวะ โดยเชื่อมการตรวจจับรหัสปัญหาตาม taxonomy, การควบคุมขอบเขตคำปฏิเสธและผู้ประสบเหตุ, การค้นคืนเอกสาร และการอธิบายเหตุผลเข้าด้วยกัน ผลการประเมินหลักใช้ test split 101 เคสจากข้อมูลรวม 226 เคส แยกจาก train split 125 เคส ชุดทดสอบรวมเคสปฏิเสธ 18 เคส เคส adversarial 21 เคส และ implicit reasoning 5 เคส กลุ่มเหล่านี้เป็นมิติการวิเคราะห์และไม่ควรบวกจำนวนเข้าด้วยกันโดยถือว่าเป็นกลุ่มที่ไม่ซ้อนกัน

### 5.1.1 H2L ให้ผลด้าน Retrieval แตกต่างจาก Baseline และ Expansion Control อย่างไร?

ผลหลักครบ 12 กลยุทธ์ประกอบด้วย baseline 4 กลยุทธ์, H2L 4 กลยุทธ์ และแขนควบคุมที่ขยายคำค้นอย่างเดียว (`expand-*`) 4 กลยุทธ์ ใช้ automated corpus qrels ชุดเดียวกันทั้ง 896 chunks ต่อ query มีคู่เกี่ยวข้อง 992 คู่ และมี 18 เคสที่ไม่มี qrels บวก การประเมินนี้ **ไม่ใช่ human judgment**

| กลยุทธ์ | nDCG@5 | nDCG@10 | MAP | MRR |
| :--- | ---: | ---: | ---: | ---: |
| `bm25_only` | 0.1261 | 0.1380 | 0.0611 | 0.2606 |
| `naive_rag` | 0.0975 | 0.1189 | 0.0622 | 0.2539 |
| `hyde` | 0.0124 | 0.0206 | 0.0086 | 0.0302 |
| `basic` | 0.1841 | 0.1978 | 0.1122 | 0.3614 |
| `h2l-bm25` | 0.2438 | 0.2738 | 0.1508 | 0.3968 |
| `h2l-naive_rag` | 0.1388 | 0.1545 | 0.0763 | 0.2937 |
| `h2l-hyde` | 0.0118 | 0.0127 | 0.0073 | 0.0161 |
| `h2l-hybrid` | 0.2636 | 0.2917 | 0.1717 | 0.4495 |
| `expand-bm25` | 0.2105 | 0.2381 | 0.1300 | 0.3469 |
| `expand-naive_rag` | 0.1135 | 0.1276 | 0.0613 | 0.2576 |
| `expand-hyde` | 0.0064 | 0.0115 | 0.0052 | 0.0164 |
| `expand-hybrid` | 0.2636 | 0.2912 | 0.1717 | 0.4495 |

`h2l-hybrid` มี MAP สูงสุดที่ **0.1717** และ nDCG@10 สูงสุดที่ **0.2917** แต่ใกล้เคียง `expand-hybrid` มาก ซึ่งได้ 0.1717 และ 0.2912 ตามลำดับ เมื่อคำนวณก่อนปัดเศษ ความต่างเท่ากับ **0.000037** สำหรับ MAP และ **0.000437** สำหรับ nDCG@10 ส่วน nDCG@5 และ MRR เท่ากัน จึงไม่ควรนำความต่างระหว่าง `basic` กับ `h2l-hybrid` ทั้งหมดไปอ้างเป็นผลของ H2L scoring โดยเฉพาะ ผลส่วนใหญ่ของแขน hybrid รอบนี้เกิดขึ้นแล้วในแขน expansion control

การทดสอบ paired two-sided Wilcoxon signed-rank ระหว่าง baseline กับ H2L ของ backbone เดียวกัน ใช้ Holm–Bonferroni family 16 การทดสอบ พบความแตกต่างที่มีนัยสำคัญ **11 จาก 16 การทดสอบ**: คู่ BM25 และ hybrid ผ่านครบ 4 metrics หลัก ส่วน dense ผ่าน nDCG@5, nDCG@10 และ MAP แต่ MRR ไม่ผ่าน (`p_Holm=0.231927`) คู่ HyDE ไม่ผ่านทั้ง 4 metrics ค่าเฉลี่ยของ `h2l-hyde` ต่ำกว่า `hyde` จึงไม่สนับสนุนข้ออ้างว่า H2L เพิ่มประสิทธิภาพทุก backbone การทดสอบ family นี้ไม่ได้รวมการเปรียบเทียบ H2L กับ `expand-*` จึงยังไม่มีข้อสรุปนัยสำคัญสำหรับความต่างเล็กน้อยระหว่างแขนเหล่านั้น

ผลรายเคสยังมีทั้งผลบวกและผลลบ: ที่ nDCG@10 คู่ BM25 มีชนะ/เสมอ/แพ้ **58/36/7** เคส และคู่ hybrid มี **49/31/21** เคส การดีขึ้นของค่าเฉลี่ยจึงไม่รับประกันการดีขึ้นของทุกเคส

> **ที่มา**: [`proper_eval_latest_summary.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json), [`proper_eval_latest_cases.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json) และ [`ch4_retrieval_tables.json`](../../evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json)

### 5.1.2 การส่งผลตรวจจับเข้าสู่ Retrieval และประโยชน์ส่วนเพิ่มของ L2

RQ1 รอบปัจจุบันใช้ 3 แขนครบแขนละ 101 เคส รวม 303 แถว โดยไม่มี detection cache ในการทดลองนี้

| แขนทดลอง | nDCG@5 | nDCG@10 | MAP | MRR |
| :--- | ---: | ---: | ---: | ---: |
| No detection | 0.1841 | 0.1978 | 0.1122 | 0.3614 |
| L1-only detection | 0.2422 | 0.2680 | 0.1543 | 0.4390 |
| L1+L2 detection | 0.2636 | 0.2917 | 0.1717 | 0.4495 |

หลัง Holm–Bonferroni บน family **30 การทดสอบ** การเทียบ `No detection` กับ `L1-only` ผ่าน **3 จาก 10 metrics** ได้แก่ nDCG@10, R@10 และ MAP ส่วนการเทียบ `No detection` กับ `L1+L2` ผ่าน **6 จาก 10 metrics** ได้แก่ nDCG@5, nDCG@10, P@10, R@10, F1@10 และ MAP การเพิ่ม L2 จาก L1-only ไม่ผ่านนัยสำคัญทั้ง 10 metrics แม้ค่าเฉลี่ยดีขึ้น จึงสนับสนุนการใช้สัญญาณปัญหาใน retrieval ของชุดนี้ แต่ยังไม่ยืนยันประโยชน์ส่วนเพิ่มของ L2 อย่างมีนัยสำคัญ ไม่ควรใช้ raw p จากรายงานอัตโนมัติมาแทนผลหลัง correction

> **ที่มา**: [`rq1_results.csv`](../../evaluation_results/rq1_current/rq1_results.csv), [`run_metadata.json`](../../evaluation_results/rq1_current/run_metadata.json) และ [`rq1_pairwise_wilcoxon_holm.json`](../../evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json)

### 5.1.3 Polarity Gate ลดความผิดพลาดจากบริบทได้เพียงใด?

ผลเปิด/ปิด $G_{neg}$ บน test split 101 เคสให้ Accuracy **88.12%** เทียบกับ **82.18%** เมื่อปิด gate เพิ่มขึ้น **5.94 จุดร้อยละ** ค่า NDR เท่ากับ **55.56%** (10/18), FPR **4.82%** (4/83), Precision **71.43%** และ F1 **0.6250** ตัวชี้วัดชุดนี้ประเมินการตรวจจับการปฏิเสธ ค่า FPR จึงหมายถึงการลด gate ผิดในเคส affirmative ไม่ใช่อัตราการวินิจฉัยรหัสปัญหาผิดของระบบทั้งหมด

ระบบยังพลาดเคสปฏิเสธ 8 จาก 18 เคส โดยผล artifact บันทึกค่า gate ของรหัสที่นำมาวัดเป็น 1.00 ในเคสเหล่านั้น การมีหลายปัญหาและผู้ประสบเหตุในข้อความเดียวเป็นความท้าทายต่อการระบุขอบเขตการปฏิเสธ ผลระดับเคสนี้ยังไม่เพียงพอสำหรับอ้างว่า L2 แก้ข้อผิดพลาดดังกล่าวได้ครบถ้วน

บน adversarial slice 21 เคส `target_preservation_rate` เท่ากับ **95.24%** (20/21) แต่ `false_trigger_contextual_suppression_rate` เท่ากับ **20.00%** (4/20) และ `joint_pass_rate` เพียง **15.00%** (3/20) จึงต้องรายงานทั้งการรักษารหัสเป้าหมายและการยับยั้งรหัสลวงร่วมกัน การรักษารหัสเป้าหมายได้มากไม่ได้แปลว่ากรองรหัสลวงได้ดี

> **ที่มา**: [`polarity_gate_ablation_20261204.json`](../../evaluation_results/polarity_gate_ablation_20261204.json) และ [`sentence_polarity_latest.json`](../../evaluation_results/sentence_polarity_latest.json) รัน 4 ธันวาคม 2569 บน ground truth และ taxonomy ชุดปัจจุบัน

### 5.1.4 ข้อค้นพบจาก RQ2–RQ6 และ Sensitivity

RQ2–RQ6 ใช้ detection cache จาก Typhoon2-8B ชุดเดียวกันครบ 101 เคส การทดลองแต่ละข้อแยกขอบเขตดังนี้

| การทดลอง | ผลที่ตรวจสอบได้ | ขอบเขตของข้อสรุป |
| :--- | :--- | :--- |
| RQ2: alpha | ค่า 0, 0.01, 0.25 ให้ MAP 0.171679; ค่า 0.5–1.5 ให้ 0.171716; ค่า 2 ให้ 0.171574 | ค่า alpha=0 ยังใช้คำค้นที่ขยายแล้ว จึงไม่ใช่ `basic` ที่ไม่มี H2L layer; ยังไม่มีหลักฐานว่า alpha=1 เป็นค่าที่เหมาะที่สุดทั่วไป |
| RQ3: matching | Soft/Graded/Hard ให้ nDCG@10 เท่ากับ 0.291654/0.293197/0.296248 และ MAP 0.171716/0.173861/0.176201 | nDCG@5 ไม่ผ่านนัยสำคัญทั้ง 3 คู่; nDCG@10 ผ่านทั้ง 3 คู่หลัง Holm ต่อ metric และ Hard มีค่าเฉลี่ยสูงกว่า จึงไม่สนับสนุนข้ออ้างว่า Soft เหนือกว่าในทุกกรณี |
| RQ4: prior | Severity และ Uniform ให้ nDCG@10 0.291654 และ MAP 0.171716 เท่ากัน | เป็น oracle-stratified evaluation เท่านั้น ไม่ใช่ deployment rule และไม่พิสูจน์ว่าการใช้ severity ไม่มีผลในทุกข้อมูล |
| RQ5: filter toggle | ให้ค่าเดียวกับ baseline–H2L ทั้ง 4 backbone ของผลหลัก | แขนเปิด filter รวมทั้ง expansion และ scoring จึงไม่ใช่ผลบริสุทธิ์ของ filter เพียงส่วนเดียว |
| RQ6: component ablation | 8 variants × 101 เคส; nDCG@5 เท่ากันทุก variant; การปิด Margin เปลี่ยน nDCG@10 เพียง 2 เคส; ไม่ผ่าน Holm ทั้ง 14 การทดสอบ | เป็นการจัดอันดับ candidate pool คงที่ 45 chunks ต่อเคส และใช้ relevance/ตัวหารภายในผลที่คืน (`retrieved_only`) ไม่ใช่ corpus-level metrics ของผลหลัก |

RQ6 มี Full V6 nDCG@10 **0.421877** และ MAP **0.376534** ส่วน `w/o Margin Activation` เท่ากับ **0.420496** และ **0.376621** ตามลำดับ ตัวเลขนี้เทียบข้ามกับ nDCG@10 0.291654 และ MAP 0.171716 ของ benchmark หลักไม่ได้ เพราะเส้นทาง RQ6 เรียก `judge_relevance()` และ `compute_all_metrics()` โดยไม่ได้ส่ง corpus-level total/grades แม้ run metadata ระบุว่าเปิด corpus qrels คะแนน top-5 ของ variant เปลี่ยนในหลายเคส แต่การเปลี่ยนคะแนนไม่จำเป็นต้องเปลี่ยนอันดับหรือตัวชี้วัด จึงยังไม่ควรจัดอันดับความสำคัญของ component จากผลนี้

Sensitivity เป็น **score-function one-at-a-time analysis** บน train split: เลือก 125 เคส คำนวณ 115 เคส และข้าม 10 เคสที่ problem list ว่าง ได้ baseline score **1.482063** และ boost **3.2935** ค่า `ALPHA` เปลี่ยนคะแนนเฉลี่ยสูงสุด **227.26%** และ `CALIBRATION_T_BASE` **17.92%** จัดเป็นความไวสูงในช่วงที่ทดสอบ ส่วน `MARGIN_M` และ `L1_WEIGHT_BETA` ไม่ถูกกระตุ้นภายใต้การตั้งค่านี้ ค่า delta เป็นศูนย์จึงไม่ใช่หลักฐานว่าความไวต่ำ การทดลองนี้ไม่ได้รัน retrieval, detection, reranker หรือ embedding model และไม่ใช่หลักฐานความเสถียรของระบบทั้งหมด

> **ที่มา**: [`ablation_current/`](../../evaluation_results/ablation_current/), โดยเฉพาะ `rq2_results.csv`–`rq6_results.csv`, `rq3_significance.csv`, `rq6_significance.csv` และ [`sensitivity_report.md`](../../sensitivity_results/sensitivity_report.md), [`run_metadata.json`](../../sensitivity_results/run_metadata.json)

### 5.1.5 จำนวนเอกสารที่คืนและ Gold-Problem Reference

การปรับ `top_k` ของ `h2l-hybrid` แสดงการแลกเปลี่ยนระหว่าง precision กับ recall โดยต้องอ่าน cutoff ให้ตรงกับแต่ละรอบ

| top_k | P@K | R@K | F1@K | MAP |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 0.2436 | 0.1665 | 0.1587 | 0.1189 |
| 10 | 0.2168 | 0.2588 | 0.1884 | 0.1537 |
| 15 | 0.1894 | 0.3179 | 0.1916 | 0.1717 |
| 20 | 0.1703 | 0.3703 | 0.1921 | 0.1837 |

ค่า MAP เพิ่มเมื่อคืนรายการยาวขึ้นภายใต้ qrels ชุดนี้ แต่ยังไม่ใช่หลักฐานว่า K=20 เหมาะที่สุดต่อผู้ใช้จริง การเลือกรายการยาวต้องคำนึงถึงภาระการทบทวนด้วย ไม่ควรเรียกค่า P@15, R@15 และ F1@15 ของรอบหลักว่า P@10, R@10 และ F1@10

เมื่อใช้ `problem_source=gold`, `top_k=15` ค่า `h2l-hybrid` nDCG@10 เพิ่มเป็น **0.375836** และ MAP **0.245003** เทียบกับ detected **0.291654** และ **0.171716** เป็น reference ที่ชี้ว่ายังมีช่องว่างจากการตรวจจับปัญหา แต่ gold labels มาจากชุดข้อมูลที่ผู้ประเมินมีอยู่แล้ว จึงไม่ใช่ผลของระบบที่นำไปใช้กับเคสใหม่ และไม่ใช่เพดานเชิงทฤษฎีของ retrieval

> **ที่มา**: `proper_eval_latest_summary.json` ใน [`proper_eval_current_k5/`](../../evaluation_results/proper_eval_current_k5/), [`k10/`](../../evaluation_results/proper_eval_current_k10/), [`k15/`](../../evaluation_results/proper_eval_current_k15/), [`k20/`](../../evaluation_results/proper_eval_current_k20/) และ [`gold/`](../../evaluation_results/proper_eval_current_gold/)

---

## 5.2 อภิปรายผลเชิงวิชาการและกรณีศึกษาเชิงลึก (Academic Discussion & Case-Based Evidence)

### 5.2.1 ความท้าทายของการตรวจจับปัญหาภาษาไทย

ปัญหาทางสังคมสงเคราะห์ต้องแยกทั้งอาการที่ยืนยัน อดีตที่สิ้นสุดแล้ว เหตุการณ์ของบุคคลอื่น และปัญหาที่แฝงอยู่ในข้อความเดียวกัน ความถูกต้องของรหัสจึงไม่อาจประเมินจากการพบคำสำคัญเพียงอย่างเดียว ผล L2 รอบปัจจุบันของ Typhoon2-8B ให้ macro precision **40.47%**, macro recall **48.73%**, macro-F1 **42.45%** และ Exact Match **24.75%** บน test split 101 เคส ผลนี้ยังมีทั้งรหัสขาดและรหัสเกิน และไม่สนับสนุนการแทนการวินิจฉัยของผู้เชี่ยวชาญ

ตารางพัฒนาการ detector v0–v4 เดิมถูกถอนจากบทที่ 4 เนื่องจากไม่มี artifact รายเคสและคู่ discordant รองรับ จึงไม่ใช้ยืนยันผลสุดท้ายหรือแนวโน้มของระบบปัจจุบัน

### 5.2.2 H2L ในฐานะ Scoring and Safety Control Layer

ผลปัจจุบันสนับสนุนการออกแบบให้ตรวจสอบเส้นทางจากข้อความไปยังรหัสปัญหา คำค้นที่ขยาย และเอกสารที่คืนได้ แต่หลักฐานด้าน retrieval และ safety ต้องตีความแยกกัน ผล hybrid ที่เหนือ baseline อย่างมีนัยสำคัญรวมทั้งผลของ expansion และ scoring ขณะที่แขน expansion control ให้ค่าใกล้ H2L-hybrid มาก จึงลดน้ำหนักคำอธิบายเดิมที่ยกผลส่วนใหญ่ให้ scoring หรือ reranker เพียงองค์ประกอบเดียว

ระบบจึงควรนำเสนอรหัสที่ตรวจจับได้พร้อมบริบท เหตุผลของ gate และสถานะให้ผู้ปฏิบัติงานทบทวน การเรียกสถานะว่า `confirmed`, `needs_review`, `verify_documents` หรือ `filtered` เป็นกลไกจัดงานให้ผู้ใช้ ไม่ใช่หลักฐานว่าความถูกต้องเชิงคลินิกของสถานะนั้นผ่านการรับรองแล้ว

### 5.2.3 กรณีศึกษาจากผลปัจจุบัน

ตารางต่อไปแสดง nDCG@10 จากรอบเดียวกับผลหลัก โดยจำนวนรหัสเป็นจำนวนที่ส่งเข้าสู่แขน H2L-hybrid ใน artifact รอบนี้ ไม่ใช่จำนวน raw L1 candidates จากรอบเก่า

| Case ID | รหัสตรวจจับ | BM25 | H2L-BM25 | Basic hybrid | Expand-hybrid | H2L-hybrid |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `IMPLICIT_051F27` | 1 | 0.0000 | 0.0000 | 0.1528 | 0.0544 | 0.0544 |
| `ADV_004` | 1 | 0.0000 | 0.0000 | 0.7654 | 0.0000 | 0.0000 |
| `ADV_009` | 1 | 0.0000 | 0.3040 | 0.0000 | 0.1383 | 0.1383 |
| `ADV_001` | 1 | 0.0000 | 0.1524 | 0.0000 | 0.5524 | 0.5524 |
| `FAMILY_001` | 6 | 0.5841 | 0.3951 | 0.3049 | 0.3254 | 0.3254 |
| `DISABLED_006` | 4 | 0.2153 | 0.2424 | 0.1017 | 0.1925 | 0.1925 |
| `TINY_ABUSE_01` | 2 | 0.4968 | 0.5421 | 0.4113 | 0.5909 | 0.5909 |

`IMPLICIT_051F27` ไม่ได้แสดงการพลิกผลดีขึ้นตามบทวิเคราะห์รอบเก่า: รอบนี้ H2L-BM25 ยังได้ศูนย์ และ H2L-hybrid ต่ำกว่า basic hybrid ส่วน `ADV_004` แขน H2L-hybrid ลดจาก 0.7654 เป็นศูนย์ แม้ค่าเฉลี่ยทั้ง benchmark ดีขึ้น จึงไม่ควรใช้เคส implicit หรือ adversarial เป็นตัวอย่างความสำเร็จทั่วไปโดยไม่อ่านผลใหม่

`ADV_009` และ `ADV_001` แสดงผลบวกในบาง backbone แต่คะแนน H2L-hybrid เท่ากับ Expand-hybrid ในสองเคสนี้ จึงยังแยกเครดิตให้ scoring ไม่ได้ สำหรับ `FAMILY_001` H2L-BM25 ต่ำกว่า BM25 แต่แขน hybrid ดีขึ้นเล็กน้อย ขณะที่ `DISABLED_006` และ `TINY_ABUSE_01` ดีขึ้นจาก baseline ทั้งสอง backbone ผลเหล่านี้แสดงความแตกต่างรายเคส แต่ยังไม่พิสูจน์เหตุเชิงกลไก เช่น prior dilution หรือประโยชน์จำเพาะของ reranker โดยลำพัง

> **ที่มา**: [`proper_eval_latest_cases.json`](../../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json) ฟิลด์ `per_strategy` และ `metrics.num_detected_problems`

### 5.2.4 การเปรียบเทียบแบบจำลอง L2: Typhoon2-8B และ Typhoon2.1-Gemma3-4B

การเปรียบเทียบปัจจุบันรันโมเดลละหนึ่งรอบบน 101 เคส โดย `with_retrieval=false` จึงวัดการตรวจจับและ latency ของ L2 ไม่ใช่คุณภาพ retrieval ข้ามโมเดล

| ตัวชี้วัด | Typhoon2-8B | Typhoon2.1-Gemma3-4B |
| :--- | ---: | ---: |
| Macro precision | 40.47% | 37.43% |
| Macro recall | 48.73% | 46.67% |
| Macro-F1 | 42.45% | 39.74% |
| Exact Match | 24.75% | 16.83% |
| Micro-F1 | 41.29% | 43.60% |
| Median L2 latency | 25.882 วินาที | 14.148 วินาที |
| p95 L2 latency | 91.043 วินาที | 28.019 วินาที |

Typhoon2-8B มีค่าเฉลี่ย macro-F1 และ Exact Match สูงกว่า แต่ Gemma3-4B มี micro-F1 สูงกว่าและ median latency ต่ำกว่าประมาณ 45.34% ทั้งสองโมเดลเรียก L2 ใน 88/101 เคส โดย Typhoon2-8B มี degraded calls 2 ครั้ง ส่วน Gemma3-4B ไม่มี ผลจับคู่รายเคสมี Typhoon2-8B F1 สูงกว่า 18 เคส, Gemma3-4B สูงกว่า 11 เคส และเสมอ 72 เคส เมื่อคำนวณ paired two-sided Wilcoxon จาก `per_case[model][].detector_metrics` ของ artifact ปัจจุบันและปรับ Holm บน family 5 metrics ตามตาราง 4.10 พบ Exact Match (`p_holm = 0.0234`) และ Jaccard (`0.0392`) ผ่านเกณฑ์ แต่ Macro-F1 (`0.1707`), Macro-P (`0.1707`) และ Macro-R (`0.2393`) ไม่ผ่าน ตัวเลขนี้เป็นการคำนวณจากรอบปัจจุบัน ไม่ใช้ p-value ของรอบเก่า และหนึ่งรอบยังไม่เพียงพอสำหรับข้อสรุปเรื่องความเสถียรของ LLM

> **ที่มา**: [`l2_model_comparison_current.json`](../../evaluation_results/model_comparison/l2_model_comparison_current.json) ฟิลด์ `aggregates`, `paired_comparisons` และ `metadata`

---

## 5.3 ข้อจำกัดของการวิจัย (Limitations)

1. **ขนาดและความสมดุลของคลังเอกสาร:** คลังมีเอกสารต้นทาง 14 ฉบับ รวม 896 chunks โดย 861 chunks (96.1%) มาจากเพียง 3 ฉบับ ข้อจำกัดด้านความครอบคลุมและการกระจายเอกสารกระทบทั้งโอกาสพบเอกสารและคะแนนที่วัดได้ การมี 18 เคสที่ไม่มี qrels บวกยังทำให้คะแนนศูนย์บางส่วนตีความได้ต่างจากการจัดอันดับเอกสารที่มีอยู่แล้วผิด
2. **แหล่งที่มาของกรณีศึกษา:** ข้อมูลรวม 226 เคสมีทั้งบันทึกเดิมและ augmentation; ตัวนับตาม audit rule จัดเป็น original/no-tag 105 และ augmentation 121 เคส โดย no-tag ไม่ยืนยันว่าเป็นเคสภาคสนามทั้งหมด จึงยังไม่ใช่ตัวแทนภาษาบันทึกทุกหน่วยงาน ภาษาเฉพาะถิ่น คำสแลง และโครงสร้างเรื่องเล่าที่ยาวกว่าชุดนี้ต้องได้รับการประเมินเพิ่มเติม
3. **หน่วยเวลาที่วัดต่างกัน:** `retrieval_time` ของ H2L-hybrid เฉลี่ย 19.8 วินาที (ก่อนปัดเศษ 19.788 วินาที; median 20.412 วินาที) เทียบกับ basic 18.289 วินาที และ BM25 0.003 วินาที แต่ evaluator ตรวจจับและ cache problems ก่อนเริ่มจับเวลา retrieval ค่านี้จึง **ไม่รวม L1/L2 detection** และไม่ใช่ latency ตั้งแต่ผู้ใช้ส่งข้อความจนได้คำตอบ ตัวเลข L2 ในหัวข้อ 5.2.4 เป็นการวัดแยกต่างหาก ไม่ควรนำค่ากลางมาบวกแล้วถือเป็น end-to-end measurement
4. **ขอบเขตของ qrels:** ผลหลักใช้ automated keyword matching ของ taxonomy แม้ใช้ตัวหาร corpus เดียวกันครบ 12 กลยุทธ์แล้ว ก็ยังมี circularity และยังไม่ใช่หลักฐานคุณภาพหรือความปลอดภัยทางคลินิก
5. **Human relevance judgment มี coverage จำกัด:** artifact การประเมินผู้เชี่ยวชาญเดิมมี 3 คนตัดสิน 100 คู่จาก pool 5,497 คู่ (1.82%) ได้ Fleiss' κ = 0.5089, unanimous agreement 56% และ pairwise Cohen's kappa 0.4941–0.6729 เป็นการตัดสินความเกี่ยวข้องของเอกสารใน pool เดิม ไม่ใช่ detector-label agreement และยังไม่ได้ rerun ให้ครอบคลุม 12 กลยุทธ์ของผลล่าสุด จึงไม่ใช่ human ceiling ของ Exact Match หรือ macro-F1
6. **ขอบเขตของ ablation:** RQ1 ไม่พบประโยชน์ส่วนเพิ่มของ L2 หลัง correction, RQ4 ใช้ oracle stratification, RQ6 ใช้ตัวหารภายในรายการที่คืน และ sensitivity วัดเฉพาะ score function ข้อจำกัดเหล่านี้ทำให้ไม่สามารถจัดอันดับความสำคัญของทุก component หรืออ้างความเสถียรทั้งระบบจากตัวเลขชุดเดียวได้
7. **การรันซ้ำและทรัพยากร:** benchmark และ L2 comparison ใช้หนึ่งรอบ การทำงานของ LLM มี timeout/retry/degraded path และเครื่องที่ใช้ embedding บน MPS กับ reranker บน CPU ผลเวลาและความแปรปรวนจึงยังไม่แทนสภาพแวดล้อม production

> **ที่มา**: [`metadata.json`](../../data/vector_db_lancedb/metadata.json), metadata ของผลปัจจุบัน, [`relevance_judgment_agreement.json`](../../evaluation_results/relevance_judgment_agreement.json) และ [`corpus_qrels_human.json`](../../evaluation_results/corpus_qrels_human.json)

---

## 5.4 ภัยคุกคามต่อความเที่ยงตรงของงานวิจัย (Threats to Validity)

### 5.4.1 Internal Validity

Detector error สามารถเปลี่ยนทั้งคำค้นที่ขยายและน้ำหนัก H2L จึงอาจทำให้ค่าเฉลี่ยดีขึ้นพร้อมกับบางเคสแย่ลง การใช้ detection ชุดเดียวกันใน baseline–expansion–H2L ของรอบเดียวช่วยควบคุมความต่างนี้ แต่ผล top_k และ gold reference เป็นคนละ run จึงควรอ่าน provenance ของแต่ละรอบก่อนอ้างการเปลี่ยนแปลงว่าเกิดจากตัวแปรเดียว RQ2–RQ6 ใช้ detection cache ส่วน RQ1 รันตรวจจับโดยตรง ข้อสรุปของสองกลุ่มจึงมีเงื่อนไขต่างกัน

### 5.4.2 Construct Validity

การใช้ [`automated_corpus_qrels_current.json`](../../evaluation_results/automated_corpus_qrels_current.json) ทำให้ตัวหาร total relevant, AP และ IDCG ของ benchmark หลักเป็นระดับ corpus และเหมือนกันทุกกลยุทธ์ แต่ยังตัดสินจากคำสำคัญของ gold taxonomy ขณะเดียวกัน `expand_query_with_problems()` เติมชื่อและคำสำคัญจาก taxonomy เข้าสู่ query ความคล้ายกันของสัญญาณทั้งสองฝั่งอาจเอื้อให้แขน expansion และ H2L ได้คะแนนสูงโดยยังไม่ยืนยันว่าตอบโจทย์ผู้ใช้ได้ดีขึ้น

รอบปัจจุบันเพิ่ม `expand-*` ครบ 4 backbone แล้ว จึงมีแขนควบคุมสำหรับแยกผลการขยายคำค้นในระดับพรรณนา ผล `expand-hybrid` ที่ใกล้ `h2l-hybrid` ชี้ว่าคำอธิบายเชิง scoring ต้องระมัดระวังขึ้น แต่ยังต้องมีการทดสอบจับคู่ระหว่างสองแขนและ qrels ที่เป็นอิสระจาก taxonomy เพื่อยืนยันผล การเพิ่มแขนควบคุมไม่ได้ลบ circularity ของตัวผู้ตัดสิน relevance

Retrieval metrics, polarity metrics และ detector metrics วัดคนละสิ่งกัน ค่า nDCG/MAP สูงจึงไม่ทดแทนความถูกต้องของรหัสหรือการยับยั้งรหัสลวง ค่า RQ6 และ score-function sensitivity ยังต้องแยกจาก corpus-level retrieval ด้วย

### 5.4.3 External Validity

ชุดทดสอบ 101 เคสและคลัง 14 ฉบับสนับสนุนข้อสรุปเฉพาะสภาพการทดลองนี้ การย้ายหน่วยงานหรือกฎระเบียบอาจเปลี่ยนทั้งภาษา taxonomy และเอกสารอ้างอิง ต้องประเมินกับเคสภาคสนามใหม่โดยผู้เชี่ยวชาญและกำหนด human review ก่อนใช้ช่วยตัดสินใจ

---

## 5.5 ข้อเสนอแนะสำหรับการวิจัยในอนาคต (Future Work)

1. **ขยาย independent human qrels:** สร้าง pool ที่ครอบคลุมผลทั้ง 12 กลยุทธ์และเคสใหม่ ใช้ผู้ประเมินหลายคนพร้อมเกณฑ์ล่วงหน้า แล้วรัน corpus-level retrieval ซ้ำบน qrels ที่ coverage เพียงพอและเป็นอิสระจาก taxonomy keywords
2. **ทดสอบผลส่วนเพิ่มเหนือ expansion:** เปรียบเทียบ `expand-*` กับ `h2l-*` แบบจับคู่โดยกำหนด family ของการทดสอบไว้ล่วงหน้า รายงานขนาดผลและช่วงความเชื่อมั่นเพื่อแยกความต่างเล็กน้อยออกจากประโยชน์ที่มีความหมายต่อผู้ใช้
3. **พัฒนาการตรวจจับและขอบเขตบริบท:** ประเมิน code-level negation, ผู้ประสบเหตุ และเวลา โดยเฉพาะเคส partial negation และ adversarial ที่ต้องรักษารหัสจริงพร้อมยับยั้งรหัสลวง ควรวัด detector-label agreement โดยตรง
4. **ทำ ablation ให้เทียบกันได้:** ปรับเส้นทาง RQ6 ให้ใช้ corpus qrels และตัวหารเดียวกับ benchmark หลักก่อนตีความขนาดผลข้ามการทดลอง แล้วประเมิน prior และ parameter sensitivity ผ่าน retrieval จริงเพิ่มจาก score-function OAT
5. **รัน L2 ซ้ำและวัด workflow จริง:** เปรียบเทียบหลาย repeats รวม degraded calls วัด end-to-end latency บนฮาร์ดแวร์เป้าหมาย และทดสอบ selective triage หรือ asynchronous processing กับภาระงานพร้อมกัน
6. **ขยายคลังและประเมินผลต่อผู้ใช้:** ปรับสมดุลเอกสารกฎหมายและคู่มือเฉพาะกลุ่ม แล้ววัดความถูกต้องของการอ้างอิง ภาระการทบทวน และประโยชน์ต่อการตัดสินใจของนักสังคมสงเคราะห์

---

## 5.6 บทสรุปสุดท้าย (Final Concluding Remarks)

H2L เชื่อมการตรวจจับปัญหา การควบคุมบริบท และการค้นคืนเอกสารให้ตรวจสอบย้อนหลังได้ ผลล่าสุดครบ **12 กลยุทธ์ × 101 เคส** ให้ `h2l-hybrid` MAP **0.1717** และ nDCG@10 **0.2917** โดยเหนือ basic hybrid อย่างมีนัยสำคัญทั้ง 4 metrics หลัก แต่ expansion control ให้ผลใกล้กันมาก จึงยังไม่ควรให้เครดิตส่วนต่างทั้งหมดแก่ H2L scoring ส่วนคู่ HyDE ไม่พบประโยชน์ที่มีนัยสำคัญ และ RQ1 ยังไม่ยืนยันประโยชน์ส่วนเพิ่มของ L2 เหนือ L1-only หลัง correction

Polarity gate ให้ Accuracy **88.12%**, NDR **55.56%**, Precision **71.43%**, F1 **0.6250** และ FPR **4.82%** พร้อม joint pass เพียง **15.00%** บน adversarial cases ที่ประเมินร่วมได้ ผลจึงสนับสนุนการพัฒนาต่อในฐานะ **ระบบช่วยตัดสินใจที่มีมนุษย์กำกับ** การนำไปใช้จริงยังต้องอาศัย independent human qrels ที่ครอบคลุมขึ้น การประเมินรหัสปัญหาและบริบทโดยตรง การรันซ้ำ และการตรวจ workflow ภาคสนาม

---

## 5.7 เอกสารอ้างอิงประจำบทที่ 5 (References - APA 7th Edition)

กระทรวงการพัฒนาสังคมและความมั่นคงของมนุษย์. (2560). *ระเบียบกระทรวงการพัฒนาสังคมและความมั่นคงของมนุษย์ ว่าด้วยการสงเคราะห์ครอบครัวผู้มีรายได้น้อยและผู้ไร้ที่พึ่ง พ.ศ. 2560*. ราชกิจจานุเบกษา เล่ม 134 ตอนพิเศษ 171 ง. หน้า 10–13.

กระทรวงสาธารณสุข. (2563). *คู่มือมาตรฐานการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์ (Medical Social Work Practice Standards)*. กรมการแพทย์ กระทรวงสาธารณสุข.

Chapman, W. W., Bridewell, W., Hanbury, P., Cooper, G. F., & Buchanan, B. G. (2001). A simple algorithm for identifying negated findings and diseases in discharge summaries. *Journal of Biomedical Informatics*, 34(5), 301–310. https://doi.org/10.1006/jbin.2001.1029

Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. In *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 758–759). https://doi.org/10.1145/1571941.1572114

Harkema, H., Dowling, J. N., Thornblade, T., & Chapman, W. W. (2009). ConText: An algorithm for determining negation, experiencer, and temporality in clinical notes. *Journal of Biomedical Informatics*, 42(5), 839–851. https://doi.org/10.1016/j.jbi.2009.05.002

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems*, 33, 9459–9474.

Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). Effective convolutional attention network for multi-label clinical document classification. In *Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing* (pp. 5941–5953). https://doi.org/10.18653/v1/2021.emnlp-main.481

Mullenbach, J., Wiegreffe, S., Duke, J., Sun, J., & Eisenstein, J. (2018). Explainable prediction of medical codes from clinical text. In *Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long Papers)* (pp. 1101–1111). https://doi.org/10.18653/v1/N18-1100

Pipatanakul, K., Pora, P., Siripornpibul, P., Suwannagate, S., & Chuangsuwanich, E. (2024). Typhoon: Thai large language models. *arXiv preprint arXiv:2412.13702*.

World Health Organization. (2019). *International statistical classification of diseases and related health problems (11th ed.)*. World Health Organization. https://icd.who.int/
