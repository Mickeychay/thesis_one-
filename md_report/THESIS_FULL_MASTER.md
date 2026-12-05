# 📄 เล่มวิทยานิพนธ์ฉบับสมบูรณ์ (H2L Thesis Master Document)

> **สถานะหลักฐาน (ตรวจทาน 5 ธันวาคม 2569):** รวมบทที่ 4 และ 5 จาก `md_report/chapters/` ตามผลรันล่าสุดวันที่ 2–4 ธันวาคม 2569 บน GT SHA-256 `6fff5a0451a4...`, taxonomy `115882e9d9cf...` และ automated corpus qrels `41b116add167...` ครบ 12 กลยุทธ์ × 101 เคสในแต่ละการตั้งค่า รวม 5 การตั้งค่า (6,060 case-evaluations จาก test cases เดิม 101 เคส) บทคัดย่อและบทสรุปปรับให้ใช้ผลชุดเดียวกัน โดยรักษาขอบเขตของ RQ6 แบบ retrieved_only, OAT ที่ไม่รัน retrieval และหลักฐาน human relevance เดิม
>
> บทที่ 1–3 เป็นเนื้อหาพื้นฐานและวิธีดำเนินการเดิมที่คงไว้ใน master; ผลเชิงประจักษ์ปัจจุบันให้ยึดบทที่ 4–5 และบัญชี SHA-256 ในหัวข้อ 4.9.4 ผล snapshot ที่ระบุไว้ชัดเจนไม่ใช่ rerun ปัจจุบัน

---

<!-- ==================== บทคัดย่อ (Abstract) ==================== -->

# บทคัดย่อ

**ชื่อวิทยานิพนธ์:** การสร้างคำตอบโดยการเพิ่มพูนข้อมูลสืบค้นเชิงทวิลำดับชั้นร่วมกับกลไกการสกัดขั้วบริบท เพื่อสนับสนุนการคัดกรองและวินิจฉัยปัญหาแยกโรคทางสังคม

**คำสำคัญ:** H2L, hybrid retrieval, sentence polarity, negation detection, social problem screening

งานวิจัยนี้พัฒนาระบบ H2L เพื่อสนับสนุนการคัดกรองปัญหาสังคมจากบันทึกภาษาไทยและค้นคืนเอกสารประกอบการทบทวนโดยผู้เชี่ยวชาญ ระบบเชื่อมการตรวจจับด้วยคำสำคัญและกฎบริบทระดับ L1 การตรวจสอบเชิงความหมายระดับ L2 การขยายคำค้น การปรับคะแนนเอกสาร และ polarity gate พร้อมร่องรอยหลักฐานที่ตรวจสอบได้

การประเมินใช้ข้อมูลรวม 226 เคส แบ่งเป็น train 125 เคสและ test 101 เคสด้วย family-level split ผล retrieval ล่าสุดครอบคลุม 12 กลยุทธ์ ได้แก่ baseline 4 แบบ H2L 4 แบบ และ expansion controls 4 แบบ บนคลัง 896 chunks ใช้ automated corpus qrels ร่วมกัน 992 คู่เกี่ยวข้อง โดยมี 18 queries ที่ไม่มี relevant grade บวก รันหลักใช้ `problem_source=detected` และ `top_k=15` ร่วมกับรันเสริม top-K 5, 10, 20 และ gold-problem reference ที่ K=15 รวม 6,060 case-evaluations จากเคสทดสอบเดิม ไม่ใช่ตัวอย่างอิสระเพิ่มเติม

ผลหลักพบว่า H2L-hybrid ให้ nDCG@10 **0.2917**, nDCG@15 **0.3103**, MAP **0.1717** และ MRR **0.4495** เทียบ basic hybrid ที่ 0.1978, 0.2113, 0.1122 และ 0.3614 ตามลำดับ การเปรียบเทียบ baseline กับ H2L ผ่าน paired two-sided Wilcoxon หลัง Holm 11 จาก 16 การทดสอบ: BM25 และ Hybrid ผ่านครบ 4 metrics, Dense ผ่าน 3 metrics และ HyDE ไม่ผ่าน อย่างไรก็ตาม expand-hybrid ให้ MAP 0.1717 และ nDCG@10 0.2912 ซึ่งใกล้ H2L-hybrid มาก จึงยังไม่ใช้ส่วนต่างทั้งหมดอ้างเป็นผลของ scoring โดยเฉพาะ

RQ1 พบว่าค่าเฉลี่ยของ L1+L2 สูงกว่า L1-only แต่ไม่มี metric ใดผ่าน Holm ใน family 30 การทดสอบระหว่างสองแขนนี้ ส่วน RQ6 ไม่ผ่าน Holm ทั้ง 14 tests และใช้ตัวหารจากเอกสารที่คืน (`retrieved_only`) จึงเปรียบเทียบขนาดคะแนนกับ benchmark หลักโดยตรงไม่ได้ Polarity gate เพิ่ม accuracy จาก **82.18% เป็น 88.12%** และ NDR จาก **0% เป็น 55.56%** โดยมี FPR **4.82%** และ F1 **0.6250** ยังพลาด partial negation 8 จาก 18 เคส การวิเคราะห์ sensitivity เลือก train 125 เคส คำนวณ 115 เคส เป็น score-function OAT ที่ **ไม่ได้รัน retrieval** พบความไวสูงต่อ α₀ และ calibration T_base

ผลทั้งหมดสนับสนุน H2L ในฐานะระบบช่วยตัดสินใจที่มีมนุษย์กำกับ ข้อจำกัดสำคัญคือ circularity ของ taxonomy keywords ระหว่าง expansion กับ automated qrels การรันเพียงรอบเดียว รหัส F91 สองเคสที่ยังรอ adjudication และ human relevance judgments ที่ยังครอบคลุมเพียง 100 คู่ของ pool เดิม จึงยังไม่ใช้ยืนยันคุณภาพหรือความปลอดภัยทางคลินิกในภาคสนาม

---

# Abstract

**Title:** A Two-Level Hierarchical Retrieval-Augmented Generation Approach with Polarity Gates for Screening and Differential Diagnosis of Social Problems

**Keywords:** H2L, hybrid retrieval, sentence polarity, negation detection, social problem screening

This study develops H2L to support Thai social problem screening and evidence retrieval from free-text case narratives. The system combines L1 keyword and context rules, L2 semantic validation, query expansion, problem-aware document scoring, and a polarity gate with auditable evidence traces for expert review.

Evaluation uses 226 cases divided by case family into 125 training and 101 test cases. The latest retrieval benchmark includes 12 strategies: four baselines, four H2L variants, and four expansion controls. All strategies share automated corpus qrels over 896 chunks, with 992 relevant query–chunk pairs and 18 queries without positive judgments. The main run uses detected problems and top_k=15, supplemented by top-K 5, 10, and 20 and a gold-problem reference at K=15. These five runs comprise 6,060 case evaluations of the same 101 test cases, rather than additional independent observations.

H2L-hybrid achieves nDCG@10 **0.2917**, nDCG@15 **0.3103**, MAP **0.1717**, and MRR **0.4495**, compared with **0.1978**, **0.2113**, **0.1122**, and **0.3614** for the basic hybrid baseline. Paired two-sided Wilcoxon comparisons survive Holm correction in 11 of 16 baseline-versus-H2L tests: all four metrics for BM25 and hybrid retrieval, three for dense retrieval, and none for HyDE. However, expand-hybrid achieves MAP **0.1717** and nDCG@10 **0.2912**, indicating that the full hybrid improvement cannot be attributed solely to H2L scoring.

In RQ1, L1+L2 improves mean retrieval metrics over L1-only, but none of their ten comparisons survives correction within the family of 30 tests. RQ6 has no significant differences across 14 corrected tests and uses retrieved-only relevance normalization, which prevents direct numerical comparison with the corpus-normalized benchmark. The polarity gate increases accuracy from **82.18% to 88.12%** and negation detection from **0% to 55.56%**, with a false positive rate of **4.82%** and F1 **0.6250**. Eight partially negated cases remain undetected. Score-function sensitivity analysis scores 115 of 125 selected training cases without executing retrieval and finds high sensitivity to the base influence weight and calibration temperature.

The findings support further development as a human-supervised decision support system. Limitations include shared taxonomy keywords between expansion and automated judgments, single-run evaluation, two unresolved F91 labels, and human relevance judgments covering only 100 pairs from an earlier pool. These results do not establish clinical safety or field effectiveness.

---

<!-- ==================== บทที่ 1: บทนำ (Introduction) ==================== -->

# บทที่ 1: บทนำ (Introduction)

## 1.1 ความเป็นมาและความสำคัญของปัญหา (Background and Significance)

งานสังคมสงเคราะห์ทางการแพทย์และงานคัดกรองปัญหาสังคมในโรงพยาบาลต้องอาศัยการอ่านบันทึกข้อความเสรีจำนวนมาก เช่น บันทึกการสัมภาษณ์ผู้รับบริการ การลงพื้นที่เยี่ยมบ้าน และสรุปปัญหาครอบครัวหรือสุขภาพจิต ข้อความเหล่านี้มักประกอบด้วยบริบทหลายชั้นในเคสเดียวกัน เช่น มีหลายบุคคลเกี่ยวข้อง มีการใช้ active/passive voice มี self-harm ที่กล่าวอย่างอ้อม มี clause ที่ขัดกัน และมีประโยคปฏิเสธ เช่น "ไม่ได้ทำร้ายตัวเอง" หรือ "บิดามารดาไม่รู้เรื่อง" ทำให้การใช้ระบบสืบค้นหรือระบบตรวจจับปัญหาที่อาศัยเพียง keyword matching หรือ semantic similarity อย่างเดียวมีความเสี่ยงต่อการตีความผิด

ปัญหาสำคัญที่พบในระบบปัจจุบันคือ **Negation Blindness** และ **Role Confusion** กล่าวคือ ระบบสามารถจับคำสำคัญรุนแรงได้ แต่ไม่สามารถแยกได้ดีพอว่าใครเป็นผู้กระทำ ใครเป็นผู้ถูกกระทำ และคำปฏิเสธนั้นครอบพฤติกรรมใดกันแน่ ผลที่ตามมาคือ false positive, การจับปัญหาผิดหมวด, และการค้นคืนเอกสารที่ดูเหมือนเกี่ยวข้องแต่ไม่สอดคล้องกับบริบทของเคสจริง ปัญหานี้ยิ่งมีนัยสำคัญเมื่อระบบถูกนำไปใช้เพื่อช่วยคัดกรองเคสเปราะบางในบริบทสังคมสงเคราะห์ ซึ่งต้องการทั้งความแม่นยำ ความปลอดภัย และความสามารถในการตรวจสอบย้อนกลับ

เพื่อตอบโจทย์ดังกล่าว วิทยานิพนธ์นี้เสนอ **H2L (A Two-Level Hierarchical Retrieval-Augmented Generation Approach with Polarity Gates for Screening and Differential Diagnosis of Social Problems)** ซึ่งออกแบบให้เป็นสถาปัตยกรรมเชิงระบบมากกว่าการเป็น retriever ตัวใหม่เพียงตัวเดียว โดยแกนหลักของ H2L ประกอบด้วย

- **L1 Context-Aware Keyword Detection:** ใช้การจับคำสำคัญร่วมกับกฎเชิงบริบท เช่น actor/context cues, passive/active pattern, self-harm pattern, evidence boundary และ social action terms
- **L2 Semantic Validation:** ใช้แบบจำลองภาษาเพื่อตรวจสอบเฉพาะกรณีที่ L1 ยังไม่ชัดเจน เช่น conflict, implicit problem, หรือ candidate ที่กำกวม
- **Problem-Aware Retrieval and H2L Scoring:** ใช้ผล problem detection ไปช่วยขยาย query และปรับคะแนนเอกสารตาม prior, severity, semantic match, specificity และ polarity signal
- **Sentence Polarity Gate:** ใช้ rule-based gating จาก negation window, length gate และ subject heuristic เพื่อลด false positive จากข้อความปฏิเสธ โดยเป็น feature หนึ่งภายใน H2L scoring
- **Interactive Explainability Stack:** รายงานผลผ่าน Live Execution Path, Problem-Document Matrix, Semantic Evidence Map, Case H2L Summary, H2L Document Score Breakdown, evidence highlights รวมถึง `Performance Provenance`, `System Evaluation Status`, live evaluation progress และ artifact retention policy เพื่อให้ผู้ใช้แยกผลระดับเคสออกจากผล benchmark และตรวจสอบย้อนกลับได้

แนวคิดสำคัญของงานนี้คือ H2L ไม่ได้พยายามแทนที่ retrieval backbone เดิมทั้งหมด แต่ทำหน้าที่เป็น **problem-aware scoring and safety layer** ที่สามารถครอบบน baseline หลายแบบได้ เช่น BM25, dense retrieval, HyDE และ hybrid retrieval การออกแบบเช่นนี้ทำให้งานวิจัยสามารถตอบคำถามหลักได้ทั้งด้าน retrieval quality และ safety from negation errors พร้อมทั้งมีชั้น explainability รองรับการตีความผลลัพธ์ในระดับเคสและเอกสารหลักฐาน

---

## 1.2 คำถามการวิจัย (Research Questions)

1. H2L ในฐานะ problem-aware scoring layer ให้ผลด้านคุณภาพการจัดอันดับเอกสารแตกต่างจาก baseline อย่างไร เมื่อครอบบน retrieval backbone หลายแบบและวัดด้วย nDCG@K, MAP และ MRR?

2. Sentence polarity gate ภายในสถาปัตยกรรม H2L ช่วยลด false positive จากประโยคที่ต้องอาศัยการตีความเชิงบริบท เช่น negation, subject heuristic และข้อความสั้น ได้ในระดับใด เมื่อวัดด้วย Accuracy, Negation Detection Rate (NDR), False Positive Rate (FPR) และ F1?

---

## 1.3 วัตถุประสงค์ของการวิจัย (Research Objectives)

1. พัฒนาระบบ H2L สำหรับตรวจจับปัญหาสังคมจากข้อความภาษาไทย โดยใช้ L1 context-aware detection และ L2 semantic validation ทำงานร่วมกัน
2. ออกแบบ sentence polarity gate แบบ candidate-specific เพื่อจัดการกับคำปฏิเสธและลด false positive ที่เกิดจากการจับคำสำคัญอย่างผิวเผิน
3. ประเมินผล H2L บน retrieval backbone หลายแบบ ได้แก่ BM25, dense retrieval, HyDE และ hybrid retrieval ภายใต้กรอบ paired comparison ที่ใช้ข้อมูลจริง
4. สร้างชั้นการอธิบายผลที่ตรวจสอบย้อนกลับได้ เพื่อแสดงความสัมพันธ์เชิงความหมายระหว่างข้อความกรณีศึกษา รหัสปัญหา และเอกสารอ้างอิง

---

## 1.4 ขอบเขตของการวิจัย (Scope and Boundaries)

1. **ขอบเขตข้อมูล:** ใช้ taxonomy ของปัญหาสังคมจำนวน 34 กลุ่ม 202 รหัสย่อย และใช้ชุดข้อมูล `expanded_ground_truth.json` จำนวน 226 เคส โดยเก็บในไฟล์เดียวและแยก train 125 เคส กับ test 101 เคสด้วย family-level leakage-safe split
2. **ขอบเขตการประเมิน retrieval:** การประเมินประสิทธิภาพการค้นคืนเอกสารจะพิจารณาจากผลลัพธ์ในระดับ top-k = 15
3. **ขอบเขต sentence polarity:** ประเมินบน test set 101 เคส ซึ่งประกอบด้วยเคสยืนยันปัญหา 83 เคส และเคสปฏิเสธ 18 เคส โดยวัดผลแยกจาก retrieval metrics
4. **ขอบเขตเทคโนโลยี:** L1 ใช้ keyword and context rules, L2 ใช้ Typhoon 2 8B และ Gemma 3 4B ผ่าน Ollama, retrieval ใช้ BM25, embedding model, HyDE และ hybrid retrieval พร้อม reranking
5. **ขอบเขตภาษา:** งานวิจัยนี้มุ่งเน้นภาษาไทย และรองรับลักษณะภาษาที่เกี่ยวข้องกับปัญหาสังคม เช่น passive pattern, active pattern, self-harm expression, bullying/social action terms และประโยคปฏิเสธ
6. **ขอบเขต explainability:** มุ่งเน้นการอธิบายผลผ่าน traces, evidence maps และ score breakdowns ไม่ได้อ้างว่าแก้ปัญหา explainability ของ LLM ได้ทั้งหมดในทุกบริบท

---

## 1.5 ประโยชน์ที่คาดว่าจะได้รับ (Expected Contributions)

1. **เชิงวิชาการ:** เสนอกรอบคิดที่แยกการประเมิน retrieval quality ออกจาก sentence polarity safety อย่างชัดเจน ทำให้การอภิปรายผลไม่สับสนระหว่าง "ค้นได้ดี" กับ "ปลอดภัยพอสำหรับการใช้งาน"
2. **เชิงระบบ:** พัฒนา H2L ให้เป็นชั้น problem-aware scoring ที่สามารถนำไปครอบบน baseline หลายแบบได้ โดยไม่ต้องออกแบบ retriever ใหม่ทั้งหมด
3. **เชิงปฏิบัติ:** ช่วยให้นักสังคมสงเคราะห์หรือผู้วิจัยตรวจสอบว่าเคสหนึ่ง ๆ ถูกจับปัญหาอะไร เพราะอะไร และอ้างอิงเอกสารชิ้นใดเป็นหลักฐาน
4. **เชิงอธิบายผล:** ยกระดับการนำเสนอผลลัพธ์จากการแสดงตัวเลขรวม ไปสู่การอธิบายโครงสร้างความสัมพันธ์ของข้อมูลที่ช่วยให้ผู้ใช้งานเข้าใจเหตุผลของระบบได้ดีขึ้น

---

## 1.6 นิยามศัพท์เฉพาะ (Definition of Key Terms)

| คำศัพท์ | นิยาม |
|:---|:---|
| **H2L** | สถาปัตยกรรมสองระดับสำหรับตรวจจับปัญหาและค้นคืนเอกสาร โดยใช้ L1, L2, H2L scoring และ sentence polarity gate ร่วมกัน |
| **Sentence Polarity Gate** | กลไก rule-based ที่ลดน้ำหนัก problem candidate เมื่อพบสัญญาณปฏิเสธ ความสั้นของข้อความ หรือ subject heuristic ที่อาจทำให้ตีความผิด |
| **Problem-Aware Retrieval** | การค้นคืนเอกสารที่ไม่ใช้ query text อย่างเดียว แต่ใช้ problem codes และบริบทของเคสจริงช่วยปรับอันดับเอกสาร |
| **Actor/Context Cues** | สัญญาณบริบท เช่น บุคคลที่กล่าวถึง ความสัมพันธ์ บริบท active/passive และคำที่อยู่ใกล้หลักฐาน ซึ่งใช้ช่วยตรวจสอบรหัสในชั้น L1 และการอธิบายผล |
| **Semantic Evidence Map** | มุมมองเชิงโต้ตอบที่เชื่อม query, problems และ supporting documents เพื่อช่วยอธิบาย semantic distance, node relation และเหตุผลเชิงลึกของการดึงเอกสาร |
| **Problem-Document Matrix** | มุมมองเชิงโครงสร้างที่แสดงว่า problem code ใดมี supporting document ใดหนุนอยู่บ้าง และหนุนแรงมากน้อยเพียงใด |
| **Live Execution Path** | ภาพรวมลำดับการประมวลผลของระบบจาก case text ไปสู่ detected problems, H2L scoring และ evidence retrieval |
| **nDCG@K / MAP / MRR** | มาตรวัดคุณภาพการจัดอันดับเอกสารที่ใช้ประเมิน retrieval performance |
| **NDR / FPR / F1** | มาตรวัดด้าน sentence polarity และความปลอดภัยของการคัดกรองบริบท |


---



<!-- ==================== บทที่ 2: การทบทวนวรรณกรรม (Literature Review) ==================== -->

# บทที่ 2: ทฤษฎีและงานวิจัยที่เกี่ยวข้อง (Literature Review and Theoretical Framework)

ในการพัฒนาระบบสืบค้นและคัดกรองปัญหาสังคมจากข้อความไร้โครงสร้างด้วยสถาปัตยกรรม **H2L (A Two-Level Hierarchical Retrieval-Augmented Generation Approach with Polarity Gates for Screening and Differential Diagnosis of Social Problems)** ผู้วิจัยได้ทำการทบทวนวรรณกรรม ค้นคว้าทฤษฎี ตลอดจนวิเคราะห์งานวิจัยที่เกี่ยวข้อง (State-of-the-art) อย่างเป็นระบบ ทั้งในมิติของวิทยาการคอมพิวเตอร์และสังคมศาสตร์คลินิก โดยพิจารณางานวิจัยและหลักการที่ได้รับการยอมรับระดับนานาชาติ เพื่อนำมาประกอบสร้างเป็นรากฐานในการพัฒนานวัตกรรม ซึ่งแบ่งสาระสำคัญออกเป็น 8 หมวดหมู่หลักดังต่อไปนี้

---

## 2.1 วิวัฒนาการด้านสืบค้นข้อมูลเชิงพจนานุกรม (Lexical / Sparse Retrieval)

กระบวนทัศน์ดั้งเดิมของระบบสืบค้นข้อมูล (Information Retrieval: IR) คือการจับคู่คำศัพท์ระหว่างคำค้นหา (Query) และเอกสาร (Document) ผ่านทฤษฎี **Sparse Retrieval** ซึ่ง Manning, Raghavan, และ Schütze (2008) ได้อธิบายในตำรามาตรฐาน *Introduction to Information Retrieval* ว่าข้อความสามารถบันทึกเป็น Bag-of-words representation ที่ทำดัชนีผกผัน (Inverted Index) เพื่อให้ค้นหาได้อย่างรวดเร็ว

### 2.1.1 ทฤษฎี TF-IDF และวิวัฒนาการสู่ BM25
ก่อนจะเกิด BM25 ระบบ IR ขั้นพื้นฐานใช้สูตร TF-IDF (Term Frequency - Inverse Document Frequency) ซึ่งเสนอครั้งแรกโดย Sparck Jones (1972) ในบทความ *A statistical interpretation of term specificity and its application in retrieval* แนวคิดหลักคือ คำที่ปรากฏบ่อยในเอกสารหนึ่งแต่หายากในเอกสารอื่น ย่อมมีความสำคัญสูง สมการ TF-IDF พื้นฐานนิยามได้ว่า:
$$\text{TF-IDF}(t, d) = \text{tf}(t, d) \times \log\frac{N}{df(t)}$$
เมื่อ $\text{tf}(t,d)$ คือจำนวนครั้งที่คำ $t$ ปรากฏในเอกสาร $d$, $N$ คือจำนวนเอกสารทั้งหมด, และ $df(t)$ คือจำนวนเอกสารที่มีคำ $t$

อย่างไรก็ตาม TF-IDF มีจุดอ่อนร้ายแรงตรงที่ ค่า Term Frequency โตไม่จำกัด — หากคำหนึ่งปรากฏ 100 ครั้ง มันจะได้คะแนนสูงกว่าคำที่ปรากฏ 1 ครั้งถึง 100 เท่า ทั้งที่ความสำคัญจริงไม่ได้เพิ่มแบบ Linear

### 2.1.2 กลไกทางคณิตศาสตร์ของอัลกอริทึม BM25
Robertson et al. (1994) ได้แก้ปัญหา TF-IDF ด้วยการพัฒนาอัลกอริทึม **BM25 (Best Matching 25)** ในงานวิจัยระบบ Okapi ที่ TREC-3 โดยเพิ่มกลไก 2 ประการ คือ Term Frequency Saturation (ค่าความถี่จะอิ่มตัวเมื่อถึงจุดหนึ่ง) และ Document Length Normalization (ปรับเทียบกับความยาวเฉลี่ยของเอกสาร) Robertson และ Zaragoza (2009) ได้ทบทวนความสำเร็จของ BM25 และนิยามสมการมาตรฐานไว้ว่า:
$$\text{Score}(Q, D) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\text{avgdl}}\right)}$$

เมื่อ:
- $f(q_i, D)$ คือความถี่ของคำ $q_i$ ในเอกสาร $D$
- $k_1 \in [1.2, 2.0]$ คือพารามิเตอร์ควบคุมความอิ่มตัว — ยิ่ง $k_1$ สูง ยิ่งยอมให้ความถี่มีอิทธิพลมาก
- $b = 0.75$ คือพารามิเตอร์ปรับเทียบความยาวเอกสาร — ยิ่ง $b$ สูง ยิ่งลงโทษเอกสารยาว
- $|D|$ คือจำนวนคำในเอกสาร และ $\text{avgdl}$ คือความยาวเฉลี่ยของเอกสารทั้ง Corpus

จุดเด่นของ BM25 คือเมื่อ $f(q_i) \to \infty$ คะแนนจะลู่เข้าหา $(k_1 + 1) \cdot \text{IDF}$ ไม่ทะลุเพดาน ต่างจาก TF-IDF ที่โตไม่หยุด

### 2.1.3 ข้อจำกัดของ Sparse Retrieval ในบริบทสังคมสงเคราะห์
แม้ BM25 จะทรงพลังมหาศาลในการดึงเอกสารที่มีคำหลักตรงเผง (Exact match) เช่น "ยาเสพติด" หรือ "ฆ่าตัวตาย" แต่งานวิจัยคลาสสิกของ Furnas et al. (1987) ได้ชี้ให้เห็นปรากฏการณ์ **"ความเหลื่อมล้ำทางคำศัพท์" (Vocabulary Mismatch Problem)** ว่าเมื่อให้คนสองคนเลือกคำเพื่อบรรยายสิ่งเดียวกัน ความน่าจะเป็นที่ทั้งคู่จะเลือกคำเดียวกันต่ำกว่า 20% (ค่าจริงในการทดลองหลักของ Furnas et al. อยู่ที่ประมาณ 0.07-0.18 ขึ้นกับโดเมน) ในบริบทงานสังคมสงเคราะห์ หากผู้ป่วยรายงานว่า "ไม่มีเงินจ่ายค่าเช่าบ้านแล้ว" BM25 มีความเสี่ยงสูงที่จะจับคู่ข้อความนี้เข้ากับรหัสปัญหา `1002 (มีหนี้สิน)` ไม่ได้ เนื่องจากไม่มีคำว่า "หนี้สิน" ปรากฏอยู่เลย ทั้งนี้ผลลัพธ์จริงยังขึ้นกับวิธี tokenization ลักษณะของ corpus และถ้อยคำที่ปรากฏในเอกสารด้วย เช่น หากเอกสารในคลังใช้คำว่า "เงิน" หรือ "ค่าเช่าบ้าน" อยู่แล้ว BM25 ก็ยังอาจดึงเอกสารบางรายการขึ้นมาได้ ข้อจำกัดเรื่อง Semantic Disconnect จึงนำไปสู่ความจำเป็นในการพัฒนา Dense Retrieval ดังที่จะกล่าวในหัวข้อถัดไป

---

## 2.2 การสืบค้นเชิงความหมายและเทคนิคเวกเตอร์พิกัด (Dense Retrieval & Semantic Search)

เพื่อทลายขีดจำกัดการยึดติดกับคำ (Lexical Bounds) การเรียนรู้เชิงลึก (Deep Learning) ได้ให้กำเนิดสถาปัตยกรรม **Dense Retrieval** ที่แปลงข้อความเป็นจุดพิกัดในปริภูมิเชิงลึก (Dense Vector Embeddings)

### 2.2.1 จุดเปลี่ยนจาก Word2Vec สู่ Contextual Embeddings
Mikolov et al. (2013) นำเสนองานวิจัยบุกเบิก **Word2Vec** ที่สร้างเวกเตอร์ตัวแทนของคำ (Word Embeddings) ด้วยสถาปัตยกรรม Skip-gram และ CBOW โดยฝึกบนคลังข้อความขนาดใหญ่ ผลลัพธ์ที่น่าทึ่งคือ เวกเตอร์เหล่านี้จับ "ความสัมพันธ์เชิงความหมาย" ได้ — เช่น $\vec{king} - \vec{man} + \vec{woman} \approx \vec{queen}$ อย่างไรก็ตาม Word2Vec มีข้อจำกัดว่าแต่ละคำได้เวกเตอร์เพียงหนึ่งเดียว ไม่สามารถแยกแยะความหมายที่ต่างกันตามบริบทรอบข้างได้

Devlin et al. (2019) ได้แก้ปัญหานี้ด้วยการนำเสนอ **BERT (Bidirectional Encoder Representations from Transformers)** ซึ่งใช้ Self-Attention mechanism อ่านบริบท "ทั้งซ้ายและขวา" ของคำพร้อมกัน ทำให้ได้ Contextual Embeddings ที่เปลี่ยนแปลงตามประโยค — คำว่า "ธนาคาร" ในประโยค "ธนาคารแห่งประเทศไทย" จะได้เวกเตอร์ต่างจาก "ธนาคารเลือด" นวัตกรรมนี้ปฏิวัติวงการ NLP ทั้งหมด

### 2.2.2 กระบวนการวัดความคล้ายคลึง (Cosine Similarity) และ Dense Passage Retrieval
จากรากฐานของ BERT, Karpukhin et al. (2020) ได้พัฒนาระบบ **DPR (Dense Passage Retrieval)** สำหรับงานถามตอบเชิงเปิด (Open-domain QA) โดยใช้ BERT encoder สองตัว — ตัวหนึ่งเข้ารหัสคำถาม อีกตัวเข้ารหัสเอกสาร — แล้ววัดความคล้ายคลึงด้วย Cosine Similarity:
$$\text{Cosine}(\mathbf{p}, \mathbf{d}) = \frac{\mathbf{p} \cdot \mathbf{d}}{\|\mathbf{p}\| \|\mathbf{d}\|}$$
เมื่อ $\mathbf{p}$ คือเวกเตอร์ปัญหาและ $\mathbf{d}$ คือเวกเตอร์เอกสาร ค่าผลลัพธ์อยู่ในช่วง $[-1, 1]$ โดย 1.0 หมายถึงความหมายเหมือนกันทุกประการ Karpukhin et al. รายงานว่า DPR เพิ่มความถูกต้องของ top-20 passage retrieval เหนือ Lucene-BM25 อย่างมีนัยสำคัญที่ระดับ 9-19 percentage points ใน open-domain QA หลายชุดข้อมูล (รวม Natural Questions, TriviaQA, WebQuestions, CuratedTREC และ SQuAD)

Reimers และ Gurevych (2019) ได้พัฒนา **Sentence-BERT (SBERT)** ที่ปรับแต่ง BERT ด้วย Siamese/Triplet networks เพื่อสร้าง Sentence Embeddings ที่เร็วกว่าการเปรียบเทียบทีละคู่ถึง 1000 เท่า ในระบบ H2L ที่พัฒนาขึ้น ผู้วิจัยใช้ Sentence-Transformers ขนาด 768 มิติ เป็น Encoder หลักสำหรับสร้าง Dense Embeddings

### 2.2.3 การยกระดับด้วยแนวคิด HyDE (Hypothetical Document Embeddings)
Gao et al. (2022) ได้เสนอเทคนิค **HyDE** ที่ใช้ LLM สร้าง "เอกสารจำลอง" (Hypothetical document) จากคำถามของผู้ใช้ก่อน แล้วจึงนำเอกสารจำลองนั้นไปสร้างเวกเตอร์เพื่อค้นหา แนวคิดนี้ปิดช่องว่างระหว่าง "คำถามสั้น ↔ เอกสารยาว" ที่มักมี Length mismatch Gao et al. รายงานว่า HyDE สามารถทำ zero-shot dense retrieval ได้ดีกว่า unsupervised baseline อย่าง Contriever อย่างมีนัยสำคัญ และได้ผลใกล้เคียงกับ retriever ที่ผ่านการ fine-tune มาแล้วในงานหลากหลายประเภท เช่น web search, QA และ fact verification

อย่างไรก็ตาม ผู้วิจัยพบว่าในบริบทคลินิก (Clinical Context) การเปิดโอกาสให้ AI "แต่งเรื่อง" ขึ้นมาก่อนถือเป็นความเสี่ยงร้ายแรง — LLM อาจสร้างรายละเอียดเท็จที่ปนเปื้อนเข้าไปในการค้นหา ทำให้ดึงเอกสารที่ไม่เกี่ยวข้องมาผิดๆ (Hallucinated Fabrication Risk) งานวิจัยฉบับนี้จึงไม่เลือก HyDE เป็นแนวทางหลักของระบบที่เสนอ แต่ยังคงเก็บ HyDE ไว้เป็นหนึ่งใน retrieval backbones สำหรับการประเมินเชิงเปรียบเทียบ เพื่อให้เห็นอย่างเป็นธรรมว่าชั้น H2L ให้ผลอย่างไรเมื่อครอบบน backbone ที่มีความเสี่ยงต่อ hallucinated expansion สูงกว่าแนวทางอื่น ขณะเดียวกันระบบหลักของงานยังพึ่ง L1/L2 detection และ problem-aware scoring มากกว่าการสร้าง hypothetical document เป็นตัวตั้ง

---

## 2.3 กลไกการสืบค้นแบบลูกผสม (Hybrid Retrieval Architectures)

เนื่องจาก Sparse Search เก่งในการจับคำตรง (High precision on exact terms) และ Dense Search ทรงพลังในการเข้าใจความหมายแฝง (High recall on semantic variants) สถาปัตยกรรมขั้นสูงในปัจจุบันจึงมุ่งหน้าสู่ **Hybrid Search** ที่ผสมผสานข้อดีของทั้งสองฝั่ง

### 2.3.1 สมการ Reciprocal Rank Fusion และ Convex Combination
Gao et al. (2023) ได้จัดทำบทสำรวจครอบจักรวาลเกี่ยวกับ Retrieval-Augmented Generation (RAG) สรุปว่ามี 2 วิธีหลักในการรวมคะแนน:

**วิธีที่ 1: Reciprocal Rank Fusion (RRF)** ของ Cormack, Clarke, และ Buettcher (2009):
$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)}$$
เมื่อ $r(d)$ คืออันดับของเอกสาร $d$ ในรายการผลลัพธ์ $r$ และ $k=60$ เป็นค่าคงที่

**วิธีที่ 2: Convex Combination Weighting** ที่ถ่วงน้ำหนักตรง:
$$\text{Score}_{hybrid} = \alpha \cdot \text{Score}_{dense} + (1 - \alpha) \cdot \text{Score}_{sparse}$$
เมื่อ $\alpha \in [0, 1]$ ระบุสัดส่วนความไว้วางใจ

### 2.3.2 ข้อจำกัดของ Hybrid Search แบบดั้งเดิม
แม้ Hybrid Search จะเพิ่มประสิทธิภาพ แต่ Gao et al. (2023) ระบุว่าค่า $\alpha$ ที่เหมาะสมต่างกันตามโดเมน — ไม่มีค่าสากล สถาปัตยกรรม H2L จึงได้ยกระดับแนวคิดนี้ให้ $\alpha$ เป็นตัวแปรพลวัต (Adaptive Alpha) ที่ปรับตามจำนวนปัญหาที่ตรวจพบและระดับความเชื่อมั่น ทำให้ระบบฉลาดพอที่จะเอียงไปทาง Dense เมื่อเจอปัญหาซับซ้อน หรือเอียงไปทาง Sparse เมื่อเจอปัญหาชัดเจน

---

## 2.4 โมเดลภาษาขนาดใหญ่และ Query Likelihood Model (LLMs & Probabilistic IR)

### 2.4.1 Query Likelihood Model
Ponte และ Croft (1998) เป็นผู้บุกเบิกแนวคิด **Query Likelihood Model** ซึ่งมองปัญหา IR ในมุมกลับ — แทนที่จะถามว่า "เอกสารไหนตรงกับ Query?" ให้ถามว่า "ถ้าเอกสาร $d$ เป็นต้นฉบับ ความน่าจะเป็นที่ Query $q$ จะถูกสร้างจากมันคือเท่าไร?"
$$P(d|q) \propto P(q|d) \times P(d)$$
สมการนี้เป็นรากฐานของระบบ H2L ที่ขยายเป็น Problem-Conditioned Query Likelihood

### 2.4.2 Dirichlet Prior Smoothing
Zhai และ Lafferty (2001) ได้เสนอ **Dirichlet Prior Smoothing** เพื่อแก้ปัญหา zero-probability เมื่อคำบางคำไม่ปรากฏในเอกสาร โดยตีความการแจกแจงคำในเอกสารว่าเป็น multinomial ที่มี Dirichlet distribution เป็น conjugate prior
$$P_{smoothed}(w|d) = \frac{f(w, d) + \mu \cdot P(w|C)}{|d| + \mu}$$
เมื่อ $\mu$ คือพารามิเตอร์ Dirichlet ที่ควบคุมความเรียบ (smoothing strength) และ $P(w|C)$ คือความน่าจะเป็นเบื้องหลังจาก corpus สมการนี้เทียบเท่ากับการผสมเชิงเส้นระหว่าง MLE ของเอกสารกับการแจกแจงเบื้องหลังด้วยน้ำหนัก $\lambda = \mu/(|d| + \mu)$ ซึ่งลดลงเมื่อเอกสารยาวขึ้น

ระบบ H2L นำหลักการนี้มาใช้ในการคำนวณ problem prior โดยแทน term frequency ด้วย severity score และใช้ $\mu = 2.0$
$$P_{smoothed}(p_i) = \frac{\text{sev}_i + \mu \cdot P_{bg}(p_i)}{\sum_j \text{sev}_j + \mu}$$
โดย $P_{bg}(p_i) = 1/n$ เป็นการแจกแจงเบื้องหลังแบบเอกรูปบน**เซตปัญหาที่ตรวจพบในเวชระเบียนรายนั้น** ($n$ คือจำนวนปัญหาที่ตรวจพบ ไม่ใช่จำนวนรหัสทั้งหมดในอนุกรมวิธาน) และ $\sum_j \text{sev}_j$ ทำหน้าที่แทน $|d|$ กลไกนี้ลดการกระจุกตัวของน้ำหนักเมื่อตรวจพบหลายปัญหาที่ความรุนแรงต่างกันมาก และมีผลเมื่อ $n \ge 2$ เนื่องจากกรณีที่ตรวจพบปัญหาเพียงรหัสเดียวสมการจะให้ค่า 1.0 เสมอโดยโครงสร้าง

### 2.4.3 โมเดลภาษาขนาดใหญ่ตระกูล Transformer
ตั้งแต่ Vaswani et al. (2017) นำเสนอสถาปัตยกรรม Transformer ในบทความชื่อดัง "Attention Is All You Need" จนถึงปัจจุบัน โมเดลภาษาขนาดใหญ่ (LLMs) ได้พัฒนาขึ้นเป็นหลายตระกูล ได้แก่ GPT (OpenAI), LLaMA (Meta), และ Gemma (Google) ระบบ H2L เลือกใช้ **Typhoon 2 (8B parameters)** และ **Gemma 3 (4B parameters)** เนื่องจากรองรับภาษาไทย มีขนาดพอเหมาะสำหรับ Local deployment และมีประสิทธิภาพดีในงาน Multilingual NLU

---

## 2.5 ปรากฏการณ์ตาบอดนิเสธในโมเดลภาษาขนาดใหญ่ (Negation Blindness in Transformers)

แม้ LLMs จะมีพารามิเตอร์นับพันล้าน แต่งานวิจัยด้านภาษาศาสตร์เชิงจิตวิทยา (Psycholinguistics) หลายชิ้นชี้ให้เห็นจุดตายร่วมกันที่สำคัญยิ่ง

### 2.5.1 หลักฐานเชิงประจักษ์จากการทดสอบ BERT
Ettinger (2020) ได้ออกแบบชุดทดสอบวินิจฉัย (Diagnostic test suite) สำหรับ BERT โดยใช้กรอบทฤษฎี Psycholinguistic ของมนุษย์ ผลการทดลองพบว่า BERT ล้มเหลวอย่างเป็นระบบในงาน **Negation processing** — เมื่อถามว่า "A robin is not a ___" BERT ยังคงตอบว่า "bird" (ซึ่งเป็นคำตอบเมื่อไม่มีคำว่า "not") แสดงว่าโมเดลเพิกเฉยต่อคำปฏิเสธอย่างสิ้นเชิง

Kassner และ Schütze (2020) ยืนยันผลลัพธ์เดียวกันในงาน *Negated and Misprimed Probes for Pretrained Language Models* ว่า BERT มีแนวโน้มตอบคำตอบเดิมไม่ว่าจะมีคำปฏิเสธหรือไม่ — บ่งชี้ว่า Negation blindness เป็นปัญหาเชิงโครงสร้าง ไม่ใช่แค่การขาด Training data

### 2.5.2 ข้อบกพร่องเชิงคณิตศาสตร์ของ Self-Attention
รากฐานของ Transformer ขับเคลื่อนด้วยกลไก Self-Attention (Vaswani et al., 2017):
$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$$
ปัญหาอยู่ที่ฟังก์ชัน Softmax ซึ่งกระจาย Attention weights ตามขนาดของ Dot product $QK^T$ — คำที่มี Embedding magnitude สูง (เช่น คำที่มีพลังอารมณ์รุนแรง อย่าง "ฆ่าตัวตาย", "ทารุณกรรม") จะดึงดูด Attention weight มากกว่าคำที่มี Magnitude ต่ำ (เช่น คำหน้าที่ อย่าง "ไม่", "ไม่ได้") ผลคือในเอกสารยาว คำปฏิเสธถูก "จมหาย" ท่ามกลางคำหลักที่ตะโกนดังกว่า

### 2.5.3 ผลกระทบ False Positive ในงานสังคมสงเคราะห์
Ribeiro et al. (2020) ได้พัฒนาเครื่องมือ **CheckList** สำหรับ Behavioral Testing ของ NLP models พบว่าโมเดลส่วนใหญ่ล้มเหลวในหมวด "Negation" อย่างเป็นระบบ ในบริบทสังคมสงเคราะห์ สภาวะนี้อันตรายยิ่ง: หากระบบพบรายงานว่า *"ผู้ป่วยยืนยันว่า **ไม่ได้** พยายาม **ฆ่าตัวตาย**"* Dense Embedding จะลากเวกเตอร์ของประโยคนี้ไปอยู่ใกล้กับเวกเตอร์ของ "ฆ่าตัวตาย" เกิดค่า Cosine similarity สูงเกิน 0.85 ซึ่งเป็น False Positive ที่อาจนำไปสู่การส่งต่อเคสผิดพลาด สร้างภาระงานที่ไม่จำเป็น และลดความเชื่อมั่นของบุคลากร

---

## 2.6 ทฤษฎีวิศวกรรมอนุกรมวิธานคลินิก (Clinical Ontology & Taxonomy Engineering)

### 2.6.1 มาตรฐาน ICD-10 และ Social Determinants of Health (SDOH)
World Health Organization (1992) ได้จัดทำบัญชีจำแนกโรคระหว่างประเทศ **ICD-10** ซึ่งบรรจุกลุ่มรหัส Z-codes สำหรับปัจจัยทางสังคมที่มีผลต่อสุขภาพ (Social Determinants of Health: SDOH) และต่อมา WHO (2019) ได้รับรอง **ICD-11** เป็นฉบับปรับปรุงในการประชุม World Health Assembly ครั้งที่ 72 ตัวอย่างรหัส Z-codes (ICD-10) ที่เกี่ยวข้องกับงานสังคมสงเคราะห์ทางการแพทย์ ได้แก่:
- **Z55:** ปัญหาเกี่ยวกับการศึกษาและการรู้หนังสือ
- **Z59:** ปัญหาเกี่ยวกับที่อยู่อาศัยและสถานการณ์ทางเศรษฐกิจ
- **Z63:** ปัญหาเกี่ยวกับกลุ่มสนับสนุนหลัก รวมถึงสถานการณ์ในครอบครัว
- **T74:** กลุ่มอาการจากการถูกทารุณกรรมและการถูกทอดทิ้ง

### 2.6.2 การนำ Taxonomy มาใช้เป็น Grounding System
การสร้างฐานข้อมูลปัญหา (Taxonomy) ที่จัดโครงสร้างแบบต้นไม้ลำดับชั้น (Hierarchical tree) พร้อมพารามิเตอร์ Severity (1-5) ไม่ใช่เพียงการจัดระเบียบ แต่เป็นการสร้าง "สะพานเชื่อม" (Grounded reference system) ที่ทำให้สมการคณิตศาสตร์สามารถแปลงค่าเวกเตอร์นามธรรมที่ AI สร้างขึ้น ให้ลงมาบรรจบกับรูปธรรมทางคลินิกที่นักสังคมสงเคราะห์เข้าใจได้

---

## 2.7 ทฤษฎีกลไกสกัดกั้นแบบตัวคูณ (Multiplicative Gating & Penalty Functions)

### 2.7.1 LSTM Forget Gate — ต้นกำเนิดแนวคิดกลไกเกต
Hochreiter และ Schmidhuber (1997) ได้ประดิษฐ์เครือข่าย **LSTM (Long Short-Term Memory)** ที่นำเสนอแนวคิดการคูณยับยั้งข้อมูล (Multiplicative gating) ผ่าน Forget Gate:
$$\mathbf{f_t} = \sigma(\mathbf{W_f} \cdot [\mathbf{h_{t-1}}, \mathbf{x_t}] + \mathbf{b_f})$$
ฟังก์ชัน Sigmoid ($\sigma$) บีดรัดค่าในช่วง $[0, 1]$ จากนั้นนำไปคูณกับ Cell state — หาก $f_t \approx 0$ ข้อมูลเก่าจะถูก "ลืม" ทิ้ง หาก $f_t \approx 1$ ข้อมูลจะถูกเก็บรักษา หลักการนี้เป็นรากฐานทางคณิตศาสตร์ที่ H2L นำมาขยายสู่ระดับวากยสัมพันธ์

### 2.7.2 Platt Scaling — การปรับเทียบความเชื่อมั่น
Platt (1999) ได้เสนอ **Platt Scaling** สำหรับการแปลงคะแนน SVM ให้เป็น Posterior probability ที่ปรับเทียบแล้ว (Calibrated probability) ด้วยการ Fit ฟังก์ชัน Sigmoid บน Validation set ระบบ H2L นำแนวคิดนี้มาประยุกต์เป็น Severity-Weighted Confidence Calibration — ยิ่งปัญหามีความรุนแรงสูง ยิ่งปรับความเชื่อมั่นให้แหลม (Sharper discrimination)

### 2.7.3 IDF Weighting — ความจำเพาะเชิงเอกสาร
Robertson และ Sparck Jones (1976) ได้เสนอหลักการ **IDF (Inverse Document Frequency)** ที่ให้น้ำหนักสูงแก่คำที่หายากในคลังเอกสาร ระบบ H2L นำหลักการนี้มาปรับใช้ในระดับ "ปัญหา" แทน "คำ" — ปัญหาที่พบน้อยในเอกสาร (เช่น Human trafficking) จะได้ IDF weight สูงกว่าปัญหาที่พบบ่อย (เช่น ปัญหาการเงิน) ทำให้การตรวจพบปัญหาหายากส่งสัญญาณที่แรงกว่า

### 2.7.4 Margin Learning — แรงบันดาลใจจาก FaceNet สู่ Margin-Aware Activation
Schroff et al. (2015) ได้นำเสนอ **FaceNet** ที่ใช้ Triplet Loss กับ Margin $m$ เพื่อแยกแยะใบหน้า — กำหนดให้ระยะห่างระหว่างใบหน้าเดียวกันต้องน้อยกว่าใบหน้าต่างคนอย่างน้อย $m$ หลักการ margin-based discrimination นี้ให้แรงบันดาลใจในการออกแบบ **Margin-Aware Activation ($\Omega$)** ของระบบ H2L ซึ่งกำหนดเกณฑ์เบื้องต้น $m = 0.3$ ตามค่าคอนฟิกของระบบ เพื่อทำให้เอกสารที่มีความคล้ายเชิงความหมายต่ำกว่าเกณฑ์ได้รับน้ำหนักลดลง และลดโอกาสที่เอกสารซึ่งเกี่ยวข้องเพียงเล็กน้อยจะถูกดันอันดับสูงเกินไป

**หมายเหตุระเบียบวิธี:** แม้หลักการ margin-based discrimination จาก FaceNet จะให้แนวคิดทางคณิตศาสตร์ที่น่าสนใจ แต่บริบทของระบบจดจำใบหน้าและการคัดกรองปัญหาสังคมมีความแตกต่างกันอย่างมีนัยสำคัญ (ชนิดข้อมูล, metric space, ขนาด corpus) ค่า $m = 0.3$ จึงตีความเป็นพารามิเตอร์เชิงระบบที่ต้องตรวจสอบด้วย sensitivity analysis และ ablation ไม่ใช่การประยุกต์ใช้ margin theory โดยตรงจากงาน FaceNet หรือหลักฐานว่าได้ค่าเหมาะที่สุดข้ามโดเมนแล้ว

### 2.7.5 KL Divergence — การลงโทษความกระจุกตัว
Kullback และ Leibler (1951) ได้เสนอ **KL Divergence** เป็นมาตรวัดความแตกต่างระหว่างสอง Probability distribution:
$$D_{KL}(P \| Q) = \sum_i P(i) \log \frac{P(i)}{Q(i)}$$
ระบบ H2L ใช้ KL Divergence จาก Uniform distribution เป็นสัญญาณเตือนว่าปัญหาเดียวกำลังกินน้ำหนักทั้งหมด (Concentration penalty) — ยิ่ง KL สูง ยิ่งลด $\alpha_{eff}$ เพื่อป้องกัน Score explosion

### 2.7.6 บูรณาการสู่ Contextual Polarity Factor ($G_{pol}$)
จากทฤษฎีทั้งหมดข้างต้น ผู้วิจัยได้สังเคราะห์สมการ **Contextual Polarity Factor** ซึ่งเป็นผลคูณของประตูสามด้าน:
$$G_{polarity} = G_{neg} \times G_{len} \times G_{sub}$$
สมการนี้ทำงานเป็นกลไก Deterministic ที่ไม่ขึ้นกับ AI ทำให้ระบบสามารถลดผลกระทบของ Negation Blindness ในโมเดลภาษาได้ โดยไม่ต้องฝึกโมเดลใหม่หรือเปลี่ยน Prompt ทฤษฎีและกระบวนทัศน์ทั้งหมดที่ทบทวนมาในบทนี้ จะถูกนำไปปฏิบัติจริงเป็นสมการเชิงคณิตศาสตร์ในรายละเอียดของบทระเบียบวิธีวิจัย (บทที่ 3) ต่อไป

---

## 2.8 งานวิจัยที่เกี่ยวข้องในมิติการประเมินและการตรวจสอบระบบ

นอกจากทฤษฎีพื้นฐานที่กล่าวมา งานวิจัยในหมวดนี้ให้กรอบระเบียบวิธีสำหรับการประเมินและตรวจสอบระบบ H2L ซึ่งจะถูกนำไปใช้ในบทที่ 4

### 2.8.1 การประเมิน Retrieval-Augmented Generation
Es et al. (2023) นำเสนอ **RAGAS (Retrieval-Augmented Generation Assessment)** เป็น Framework สำหรับประเมิน RAG pipeline แบบอัตโนมัติโดยไม่ต้องพึ่ง ground-truth labels ใน 3 มิติหลักที่ paper ต้นฉบับเสนอไว้ ได้แก่ faithfulness, answer relevance, และ context relevance อย่างไรก็ตาม งานวิจัยฉบับนี้เลือกใช้ human-annotated ground truth ร่วมกับ metric-based evaluation (nDCG@5, MAP, MRR) เพื่อให้ผลประเมินมีความโปร่งใสและตรวจสอบได้มากกว่าการวัดแบบ LLM-as-judge ซึ่งอาจมี systematic bias

### 2.8.2 Natural Language Processing ในบริบท Medical และ Social Work
งานวิจัยด้าน Clinical NLP ยืนยันว่า NLP ในบริบทสุขภาพและสังคมศาสตร์มีความซับซ้อนเป็นพิเศษ Patra et al. (2021) ได้จัดทำ systematic review ของงานวิจัยที่สกัดปัจจัยทางสังคม (SDOH extraction) จาก Electronic Health Records ด้วย NLP และพบว่าระบบส่วนใหญ่ยังประสบปัญหากับ implicit mentions และความหลากหลายของภาษาที่ใช้บรรยาย SDOH เนื่องจากผู้ป่วยมักไม่ระบุปัญหาด้านใดด้านหนึ่งโดยตรง Pampari et al. (2018) แสดงให้เห็นว่า Transfer Learning ที่ pre-train บน general corpus จำเป็นต้องผ่าน domain adaptation เพิ่มเติมเพื่อรองรับ medical terminology ในภาษาที่ไม่ใช่ภาษาอังกฤษ ทั้งนี้ เนื่องจากงานวิจัยฉบับนี้มุ่งเน้นบริบทภาษาไทยและงานสังคมสงเคราะห์ในโรงพยาบาลซึ่งยังมีงานวิจัยจำกัด จึงอาจไม่สามารถเปรียบเทียบโดยตรงกับผลลัพธ์ใน English clinical corpora ได้

### 2.8.3 Negation Detection ในระบบ Information Extraction
Morante และ Daelemans (2012) ได้จัดทำคลังข้อมูล **ConanDoyle-neg** ซึ่งเป็น corpus มาตรฐานสำหรับการ annotate ขอบเขตของการปฏิเสธ (negation scope) ในข้อความเล่าเรื่อง การวิเคราะห์บนคลังนี้และคลังอื่นในงาน biomedical/clinical text ชี้ตรงกันว่า การตรวจจับขอบเขตการปฏิเสธ (Negation scope detection) ยังคงเป็นปัญหาที่ยาก แม้ระบบ rule-based จะให้ precision สูง แต่ recall ต่ำในกรณีที่คำปฏิเสธซับซ้อนหรือปรากฏในระยะห่าง ในบริบทนี้ กลไก Negation Gate ของระบบ H2L ทำงานเป็น rule-based layer ที่ตรวจจับ negation markers ในภาษาไทย (เช่น "ไม่", "ไม่ได้", "ปฏิเสธว่า") ซึ่งยังต้องการการประเมินเชิงลึกเพิ่มเติมในกรณีซับซ้อน

### 2.8.4 การประเมินระบบด้วย Expert และ Inter-Rater Agreement
Landis และ Koch (1977) กำหนดเกณฑ์มาตรฐานสำหรับตีความค่า **Cohen's Kappa ($\kappa$)** ซึ่งเป็น metric วัด Inter-Rater Agreement ที่ปรับค่าสำหรับ agreement แบบสุ่มแล้ว:
- $\kappa < 0.20$: slight agreement
- $\kappa = 0.21$–$0.40$: fair
- $\kappa = 0.41$–$0.60$: moderate
- $\kappa = 0.61$–$0.80$: substantial (เกณฑ์ขั้นต่ำสำหรับงานคลินิก)
- $\kappa > 0.80$: almost perfect

สำหรับการประเมินหลายคน Fleiss (1971) ขยายสูตรเป็น **Fleiss' $\kappa$** ที่รองรับ $r$ raters พร้อมกัน ส่วน Shrout และ Fleiss (1979) นำเสนอ **Intraclass Correlation Coefficient (ICC)** เป็น metric ที่เหมาะสมกว่าสำหรับ continuous ratings งานวิจัยฉบับนี้จะใช้ ICC(2,1) ร่วมกับ Fleiss' $\kappa$ เพื่อประเมิน reliability ของ expert evaluation panel

### 2.8.5 Ablation Study และการวิเคราะห์ Component Contribution
Dodge et al. (2020) ชี้ให้เห็นว่า Ablation Study ใน NLP ต้องออกแบบอย่างระมัดระวัง โดยเฉพาะการ control สำหรับ interaction effects ระหว่าง components — การตัด component ออกทีละตัวอาจไม่สะท้อน contribution ที่แท้จริงเมื่อ components มี synergistic effects Ribeiro et al. (2020) เสนอ Behavioral Testing เป็นแนวทางเสริมเพื่อระบุ failure modes เฉพาะจุด (เช่น negation cases, adversarial inputs) ซึ่งช่วยให้ ablation สามารถ interpret ได้ชัดเจนขึ้น ในงานวิจัยฉบับนี้ ablation study ของ V6 components ดำเนินการบน scoring layer เป็นหลัก โดย L1 detection ถูก hold constant ทั่วทุก variant

---

## รายการอ้างอิง (References)

- Cormack, G. V., Clarke, C. L. A., & Buettcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. *Proceedings of SIGIR 2009* (pp. 758-759).
- Devlin, J., Chang, M. W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. *Proceedings of NAACL-HLT 2019* (pp. 4171-4186).
- Dodge, J., Ilharco, G., Schwartz, R., Farhadi, A., Hajishirzi, H., & Smith, N. (2020). Fine-tuning pretrained language models: Weight initializations, data orders, and early stopping. *arXiv preprint arXiv:2002.06305*.
- Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. (2023). RAGAS: Automated evaluation of retrieval augmented generation. *arXiv preprint arXiv:2309.15217*.
- Ettinger, A. (2020). What BERT is not: Lessons from a new suite of psycholinguistic diagnostics for language models. *Transactions of the Association for Computational Linguistics*, 8, 34-48.
- Fleiss, J. L. (1971). Measuring nominal scale agreement among many raters. *Psychological Bulletin*, 76(5), 378-382.
- Furnas, G. W., Landauer, T. K., Gomez, L. M., & Dumais, S. T. (1987). The vocabulary problem in human-system communication. *Communications of the ACM*, 30(11), 964-971.
- Gao, L., Ma, X., Lin, J., & Callan, J. (2022). Precise zero-shot dense retrieval without relevance labels. *arXiv preprint arXiv:2212.10496*.
- Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., ... & Wang, H. (2023). Retrieval-augmented generation for large language models: A survey. *arXiv preprint arXiv:2312.10997*.
- Hochreiter, S., & Schmidhuber, J. (1997). Long short-term memory. *Neural Computation*, 9(8), 1735-1780.
- Karpukhin, V., Oguz, B., Min, S., Lewis, P., Wu, L., Edunov, S., ... & Yih, W. T. (2020). Dense passage retrieval for open-domain question answering. *Proceedings of EMNLP 2020* (pp. 6769-6781).
- Kassner, N., & Schütze, H. (2020). Negated and misprimed probes for pretrained language models: Birds can talk, but cannot fly. *Proceedings of ACL 2020* (pp. 7811-7818).
- Kullback, S., & Leibler, R. A. (1951). On information and sufficiency. *Annals of Mathematical Statistics*, 22(1), 79-86.
- Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159-174.
- Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to information retrieval*. Cambridge University Press.
- Mikolov, T., Chen, K., Corrado, G., & Dean, J. (2013). Efficient estimation of word representations in vector space. *arXiv preprint arXiv:1301.3781*.
- Morante, R., & Daelemans, W. (2012). ConanDoyle-neg: Annotation of negation in Conan Doyle stories. *Proceedings of LREC 2012* (pp. 1563-1568).
- Pampari, A., Raghavan, P., Liang, J., & Peng, J. (2018). emrQA: A large corpus for question answering on electronic medical records. *Proceedings of EMNLP 2018* (pp. 2357-2368).
- Patra, B. G., Sharma, M. M., Vekaria, V., Adekkanattu, P., Patterson, O. V., Glicksberg, B., Lepow, L. A., Ryu, E., Biernacka, J. M., Furmanchuk, A., George, T. J., Hogan, W., Wu, Y., Yang, X., Bian, J., Weissman, M. M., Mann, J. J., Pathak, J., & Wang, F. (2021). Extracting social determinants of health from electronic health records using natural language processing: A systematic review. *Journal of the American Medical Informatics Association*, 28(12), 2716-2727.
- Platt, J. (1999). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. *Advances in Large Margin Classifiers*, 10(3), 61-74.
- Ponte, J. M., & Croft, W. B. (1998). A language modeling approach to information retrieval. *Proceedings of SIGIR 1998* (pp. 275-281).
- Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. *Proceedings of EMNLP 2019* (pp. 3982-3992).
- Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. *Proceedings of ACL 2020* (pp. 4902-4912).
- Robertson, S. E., & Sparck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129-146.
- Robertson, S. E., Walker, S., Jones, S., Hancock-Beaulieu, M. M., & Gatford, M. (1994). Okapi at TREC-3. *NIST Special Publication 500-225* (pp. 109-126).
- Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333-389.
- Schroff, F., Kalenichenko, D., & Philbin, J. (2015). FaceNet: A unified embedding for face recognition and clustering. *Proceedings of CVPR 2015* (pp. 815-823).
- Shrout, P. E., & Fleiss, J. L. (1979). Intraclass correlations: Uses in assessing rater reliability. *Psychological Bulletin*, 86(2), 420-428.
- Sparck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation*, 28(1), 11-21.
- Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., ... & Polosukhin, I. (2017). Attention is all you need. *Advances in Neural Information Processing Systems* (NeurIPS), 30.
- World Health Organization. (1992). *International statistical classification of diseases and related health problems (10th rev.)*. WHO.
- World Health Organization. (2019). *International statistical classification of diseases and related health problems (11th rev.)*. https://icd.who.int/
- Zhai, C., & Lafferty, J. (2001). A study of smoothing methods for language models applied to ad hoc information retrieval. *Proceedings of SIGIR 2001* (pp. 334-342).


---



<!-- ==================== บทที่ 3: วิธีดำเนินการวิจัย (Methodology) ==================== -->

# บทที่ 3 วิธีดำเนินการวิจัยและการออกแบบระบบ H2L

การวิจัยฉบับนี้เป็นการวิจัยเชิงทดลองและพัฒนาระบบ (Experimental and System Development Research) โดยมีวัตถุประสงค์เพื่อออกแบบและพัฒนาระบบค้นคืนข้อมูลเชิงความหมายสำหรับสนับสนุนการคัดกรองปัญหาสังคมและการประเมินความเสี่ยงทางจิตสังคมจากข้อความกรณีศึกษาแบบไร้โครงสร้างในบริบทสังคมสงเคราะห์ทางการแพทย์และสังคมสงเคราะห์คลินิก ระบบที่พัฒนาขึ้นใช้ชื่อว่า **H2L (A Two-Level Hierarchical Retrieval-Augmented Generation Approach with Polarity Gates for Screening and Differential Diagnosis of Social Problems)** ซึ่งออกแบบให้เชื่อมโยงการตรวจจับปัญหาทางสังคม การอ้างอิงบริบททางคลินิก และการค้นคืนเอกสารที่เกี่ยวข้องเข้าไว้ในกระบวนการเดียวกัน

## 3.1 โครงสร้างของบท

บทนี้นำเสนอวิธีดำเนินการวิจัยและการออกแบบระบบในเชิงกระบวนการ โดยแบ่งเนื้อหาออกเป็น 13 หัวข้อ ซึ่งจัดกลุ่มได้เป็น 3 ส่วนตามบทบาทของเนื้อหา ได้แก่ (ก) **ส่วนกรอบและภาพรวม** (หัวข้อ 3.1–3.3) ซึ่งอธิบายโครงสร้างของบท หลักคิดเชิงระเบียบวิธี และสถาปัตยกรรมโดยรวมของระบบ (ข) **ส่วนกลไกของระบบ** (หัวข้อ 3.4–3.11) ซึ่งเรียงลำดับตามการไหลของข้อมูลจริงใน pipeline ตั้งแต่การเตรียมเอกสารไปจนถึงการปรับคะแนนและตัวอย่างผลลัพธ์ และ (ค) **ส่วนการประเมินผลและสรุป** (หัวข้อ 3.12–3.13) โครงสร้างของบทและความเชื่อมโยงระหว่างแต่ละหัวข้อกับขั้นตอนการวิจัยทั้ง 6 ขั้นตอน สรุปไว้ในตารางที่ 3.1

**ตารางที่ 3.1 โครงสร้างของบทที่ 3 และความเชื่อมโยงกับขั้นตอนการวิจัย**

| หัวข้อ | สาระสำคัญ | บทบาทในกระบวนการวิจัย |
|---|---|---|
| 3.1 โครงสร้างของบท | ภาพรวมของหัวข้อทั้งหมดในบทและความเชื่อมโยงกับขั้นตอนการวิจัย | แนวทางการอ่านบท |
| 3.2 วิธีดำเนินการวิจัย | หลักคิดของการแยกกระบวนการวิเคราะห์ออกเป็นโมดูลที่ตรวจสอบย้อนกลับได้ และภาพรวมของขั้นตอนการวิจัย | กรอบระเบียบวิธี |
| 3.3 ภาพรวมสถาปัตยกรรมและ pipeline ของระบบ | สถาปัตยกรรมแบบ pipeline-based modular, flow diagram ระดับระบบ, model logic tree และส่วนแสดงผลเชิงโต้ตอบ | ภาพรวมระบบ |
| 3.4 การเตรียมข้อมูลเอกสารและการสร้างฐานข้อมูล retrieval | การทำความสะอาดข้อความ การแบ่ง chunk การตรวจคุณภาพ และการสร้างดัชนีสำหรับการค้นคืน | ขั้นตอนที่ 1 |
| 3.5 การออกแบบฐานความรู้รหัสปัญหา | โครงสร้าง problem taxonomy ระดับความรุนแรง keyword และกฎเชิงบริบท | ขั้นตอนที่ 2 |
| 3.6 กลไกการตรวจจับปัญหาระดับ L1 | การจับคำสำคัญ การคำนวณ confidence และตัวคูณบริบทเชิงวากยสัมพันธ์ | ขั้นตอนที่ 3 (ส่วนแรก) |
| 3.7 กลไก L2 Validation และ implicit problem detection | การตรวจสอบเชิงความหมายสำหรับรหัสที่กำกวม การตรวจจับปัญหาแฝง และกลไก safety net | ขั้นตอนที่ 3 (ส่วนที่สอง) |
| 3.8 Retrieval pipeline และการจัดอันดับเอกสาร | query expansion, dual-path retrieval, การผสานผลด้วย RRF และการจัดอันดับใหม่ | ขั้นตอนที่ 4 |
| 3.9 กรอบการให้คะแนน H2L | องค์ประกอบและน้ำหนักของ feature ที่ใช้ปรับคะแนนเอกสาร รวมถึงการวิเคราะห์บริบทแฝงเชิงเวลา | ขั้นตอนที่ 5 (ส่วนแรก) |
| 3.10 Contextual Polarity Gates | กลไกลดผลบวกลวงจากคำปฏิเสธ ข้อความสั้น และประธานของปัญหา | ขั้นตอนที่ 5 (ส่วนที่สอง) |
| 3.11 ตัวอย่างผลลัพธ์ L1 | ตัวอย่างจากการรันจริงที่ใช้ประกอบการอธิบายภาพในหัวข้อ 3.6–3.7 | ตัวอย่างประกอบ |
| 3.12 การประเมินผลระบบ | ชุดข้อมูลอ้างอิง การแบ่งข้อมูล protocol เปรียบเทียบกับ baseline การประเมินโดยผู้เชี่ยวชาญ component ablation และเกณฑ์การวิเคราะห์ทางสถิติ | ขั้นตอนที่ 6 |
| 3.13 สรุปบท | สรุปสาระสำคัญของบทและค่าพารามิเตอร์ที่ใช้ตรวจสอบย้อนกลับกับ implementation | สรุป |

ภาพประกอบในบทนี้แทรกค่าตัวเลขที่ตรวจสอบจากโค้ดจริงเท่าที่สามารถระบุได้ เพื่อให้สอดคล้องกับระบบที่พัฒนาขึ้นจริงและสามารถตรวจสอบย้อนกลับได้

## 3.2 วิธีดำเนินการวิจัย

หลักคิดสำคัญของระบบนี้คือการแยกกระบวนการวิเคราะห์ออกเป็นโมดูลที่ตรวจสอบย้อนกลับได้ แทนที่จะส่งข้อความทั้งหมดเข้าสู่แบบจำลองแบบ end-to-end เพียงครั้งเดียว เนื่องจากข้อความกรณีศึกษาทางสังคมสงเคราะห์มักมีความซับซ้อนสูง เช่น มีการกล่าวถึงบุคคลหลายฝ่าย มีการใช้คำปฏิเสธ มีการกล่าวถึงปัญหาในเชิงอ้อม หรือมีคำสำคัญที่อาจนำไปสู่การตีความผิดหากพิจารณาเฉพาะการพบคำ ระบบจึงถูกออกแบบให้มีสองระดับหลัก ได้แก่ L1 สำหรับการตรวจจับด้วยกฎเชิงบริบท และ L2 สำหรับการตรวจสอบเชิงความหมาย จากนั้นใช้ H2L scoring และ Polarity Gates เป็นกลไกประกอบการปรับคะแนน ไม่ใช่ระดับที่สามของสถาปัตยกรรม

ในเชิงกระบวนการ วิธีดำเนินการวิจัยแบ่งออกเป็น 6 ขั้นตอนหลัก ได้แก่ (1) การเตรียมเอกสารและสร้างฐานข้อมูล retrieval (หัวข้อ 3.4) (2) การออกแบบฐานความรู้รหัสปัญหา (หัวข้อ 3.5) (3) การตรวจจับปัญหาจากข้อความกรณีศึกษาแบบสองระดับ ทั้งการตรวจจับด้วยกฎเชิงบริบทและการตรวจสอบเชิงความหมาย (หัวข้อ 3.6–3.7) (4) การค้นคืนเอกสารอ้างอิง (หัวข้อ 3.8) (5) การปรับคะแนนเอกสารด้วย H2L scoring framework ร่วมกับการควบคุมผลบวกลวงด้วย Contextual Polarity Gates (หัวข้อ 3.9–3.10) และ (6) การประเมินผลระบบด้วยชุดข้อมูลอ้างอิงและตัวชี้วัดมาตรฐาน (หัวข้อ 3.12) ส่วนหัวข้อ 3.3 และ 3.11 ไม่ได้เป็นขั้นตอนของกระบวนการ แต่ทำหน้าที่เป็นภาพรวมสถาปัตยกรรมและตัวอย่างผลลัพธ์ประกอบการอธิบายตามลำดับ

## 3.3 ภาพรวมสถาปัตยกรรมและ pipeline ของระบบ

สถาปัตยกรรมของระบบ H2L ถูกออกแบบในรูปแบบ pipeline-based modular architecture เพื่อให้แต่ละส่วนมีหน้าที่ชัดเจนและสามารถตรวจสอบผลลัพธ์ระหว่างทางได้ ระบบเริ่มจากการรับข้อความกรณีศึกษา จากนั้นทำการตรวจจับปัญหาแบบสองระดับ โดยระดับแรกใช้ keyword matching ร่วมกับ context validation และระดับที่สองใช้แบบจำลองภาษาขนาดใหญ่เพื่อตรวจสอบรหัสที่กำกวมหรือมี conflict เมื่อได้ชุด problem codes แล้ว ระบบจะนำข้อความเข้าสู่ retrieval pipeline เพื่อค้นคืนเอกสารที่เกี่ยวข้อง และนำผลลัพธ์ retrieval มาปรับคะแนนด้วย H2L scoring และ Contextual Polarity Gates

**ภาพที่ 3.1 ภาพรวม pipeline ของระบบ H2L พร้อมค่าที่ใช้กำกับการตัดสินใจ**

```mermaid
flowchart LR
    A["1) ข้อความกรณีศึกษา<br/>Unstructured Case Text"] --> C["L1 Detection<br/>(.lower() เท่านั้น)<br/>Keyword + Context Rules"]
    C --> D1["L1 ชัดเจน<br/>context_valid=True<br/>conf_mult >= 0.8"]
    C --> D2["L1 กำกวม<br/>context_valid=False หรือ conflict"]
    C --> D3["L1 Filtered<br/>confidence < 0.30"]
    D2 --> E["L2 Validation<br/>(LLM Semantic Check)"]
    E --> F["Validated Problems<br/>+ Safety Net"]
    D1 --> G["2) Final Problem Set<br/>keep confidence >= 0.25"]
    F --> G
    G --> QE["3) Query Expansion<br/>(q = q + ชื่อปัญหา)"]
    QE --> H["4) Sequential Dual-Path<br/>Hybrid Retrieval<br/>BM25 & Dense (K=25)<br/>Fusion (30) → Rerank (Top 15)"]
    H --> I["5) H2L Scoring<br/>detect=.35 semantic=.30<br/>smoothed_prior=.15 specificity=.10 negation=.10<br/>+ P(rel|profile)"]
    G --> I
    I --> K["ผลลัพธ์สุดท้าย<br/>Detected Problems + Ranked Documents"]
```

คำบรรยายภาพ: ภาพที่ 3.1 แสดงลำดับการประมวลผลของระบบ H2L ตั้งแต่การรับข้อความกรณีศึกษา การตรวจจับปัญหา การส่งรหัสที่กำกวมไปตรวจสอบในระดับ L2 การค้นคืนเอกสาร และการปรับคะแนนด้วย H2L scoring framework ตัวเลขที่ใส่ในภาพเป็นค่าจากโค้ดปัจจุบัน เช่น สูตรคำนวณความเชื่อมั่นใน L1, เกณฑ์กรองที่ `0.30`, เกณฑ์เก็บผลสุดท้ายที่ `0.25`, ค่า retrieval defaults และค่าน้ำหนักของ feature ใน H2L scoring

โค้ดอ้างอิงแบบย่อ:

```python
# End-to-end methodological flow (ย่อจาก orchestrator + retriever)
def analyze_case(case_text):
    detection = detector.detect_with_metadata(case_text)
    problems = detection["problems"]

    docs = retriever.retrieve(
        query=case_text,
        explicit_problems=problems
    )

    ranked_docs = h2l_rescore(
        docs=docs,
        problems=problems,
        query_text=case_text
    )

    return {
        "problems": problems,
        "ranked_documents": ranked_docs
    }
```

โค้ดย่อข้างต้นสรุป logic ของระบบในระดับวิธีวิจัย กล่าวคือระบบเริ่มจากการตรวจจับปัญหา สร้าง problem profile ส่งต่อไปยัง retrieval pipeline และปรับคะแนนเอกสารด้วย H2L scoring ก่อนประกอบผลลัพธ์สุดท้าย โค้ดนี้เป็น pseudo-code เพื่ออธิบาย pipeline ไม่ใช่การคัดลอก implementation ทั้งหมดจากไฟล์ runtime

```python
# H2LDetector.py — _calculate_confidence (สูตรที่ใช้จริงในระบบ)
unique = list(dict.fromkeys(matched_keywords))
match_count_score = min(0.24, 0.10 * len(unique))
coverage_score    = min(0.10, (len(unique) / max(len(all_keywords), 1)) * 0.18)
specificity_score = min(0.12, (avg_keyword_length / 24) * 0.12)
phrase_bonus      = 0.04 if any(len(k) >= 10 or " " in k for k in unique) else 0.0
repetition_score  = min(0.06, max(0, occurrences - len(unique)) * 0.03)

raw_confidence    = 0.50 + match_count_score + coverage_score + specificity_score \
                  + phrase_bonus + repetition_score
final_confidence  = max(0.05, min(0.95, raw_confidence * conf_mult))

if is_valid and conf_mult >= 0.8:
    detection_level = "L1"
else:
    detection_level = "L1-NeedsValidation"
```

สูตร confidence ของ L1 จึงประกอบด้วยฐาน `0.50` บวกองค์ประกอบ 5 ส่วนที่สะท้อนคุณภาพของหลักฐาน ได้แก่ จำนวน keyword ที่พบ (cap ที่ `0.24`), ความครอบคลุมต่อ taxonomy (cap `0.10`), ความเฉพาะเจาะจงเชิงความยาวของ keyword (cap `0.12`), โบนัสกรณีพบวลีหรือ keyword ยาว (cap `0.04`) และการพบซ้ำในข้อความเดียวกัน (cap `0.06`) จากนั้นคูณด้วยตัวคูณบริบท `conf_mult` แล้ว clamp ผลลัพธ์ไว้ในช่วง `[0.05, 0.95]` เพดานสูงสุดเชิงทฤษฎีของ raw confidence จึงอยู่ที่ `0.50 + 0.24 + 0.10 + 0.12 + 0.04 + 0.06 = 1.06` ซึ่งจะถูก clamp ไม่ให้เกิน `0.95`

**หมายเหตุเรื่อง cap-sum ที่ไม่เท่ากับ 1.00 พอดี:** ค่าเพดาน `1.06` เป็นผลพลอยได้ (incidental ceiling) จากการกำหนด cap ของแต่ละองค์ประกอบหลักฐานอย่างเป็นอิสระตามน้ำหนักเชิงโดเมน มิใช่เป้าหมายในการออกแบบ ผู้วิจัยเลือกไม่ rescale ให้ผลรวมเท่ากับ `1.00` พอดีด้วยเหตุผลสองประการ คือ (1) การ proportional rescale (หารทุก cap ด้วย `1.06`) จะทำให้ค่า cap แต่ละตัวสูญรูปตัวเลขที่อ่านง่ายและตีความเชิงโดเมนได้ และ (2) การตัด cap ตัวใดตัวหนึ่งลง `0.06` เป็น arbitrary และทำลายเหตุผลเชิงน้ำหนักของ cap นั้น เหตุผลเชิงกลไกที่รองรับการเลือกนี้คือ ค่า L1 confidence ใช้สำหรับ explainability และการกำหนด `review_status` เท่านั้น **มิได้เข้าสู่ H2L ranking score โดยตรง** จึงไม่ส่งผลต่อ retrieval metric (nDCG, MAP, MRR) ที่รายงานในบทที่ 4 และการเลื่อน scale แบบเชิงเส้นไม่เปลี่ยนลำดับสัมพัทธ์ของ confidence ระหว่างรหัส

> ⚠️ **ข้อความเดิมในย่อหน้านี้ถูกถอนออก**: เคยอ้างผลการ replay บน 197 เคส (934 detection events, max raw confidence 0.9333, max |Δ| = 0.0528, mean |Δ| = 0.0293) โดยระบุที่มาเป็น `evaluation_results/l1_capsum_comparison.json` แต่ไฟล์ดังกล่าว **ไม่มีอยู่ในรีโพซิทอรี** และจำนวนเคสอ้างอิง (197) ไม่ตรงกับชุดข้อมูลปัจจุบัน (226 เคส) การยืนยันเชิงประจักษ์ของประเด็นนี้จึงต้องรัน replay ใหม่และบันทึก artifact ให้ตรวจสอบย้อนกลับได้

### 3.3.1 Flow diagram ของระบบตั้งแต่การนำเข้าข้อมูลจนถึงการรายงานผล

เพื่อให้สอดคล้องกับหลักการเขียนบทที่ 3 ของวิทยานิพนธ์ ผู้วิจัยอธิบายกระบวนการทำงานของระบบตั้งแต่ระดับการเตรียมข้อมูล (offline preparation) ไปจนถึงระดับการประมวลผลเคสจริง (online inference) และการรายงานผลอย่างต่อเนื่อง ภาพต่อไปนี้จึงทำหน้าที่เป็นภาพรวมเชิงระเบียบวิธีของทั้งระบบ ไม่ใช่เฉพาะ retrieval pipeline หรือ detector เพียงส่วนเดียว

**ภาพที่ 3.2 flow diagram ตั้งแต่การนำเข้าข้อมูลจนถึงการประมวลผลและรายงานผล**

```mermaid
flowchart TD
    A["นำเข้าเอกสารและข้อมูลต้นทาง<br/>PDF / processed text / metadata"] --> B["Text Cleaning + Validation<br/>clean text, thai ratio, chunk quality"]
    B --> C["Chunking + Metadata Construction<br/>chunk_id, source, title, index"]
    C --> D["สร้างฐานข้อมูล retrieval<br/>dense index + BM25 + metadata store"]
    D --> E["สร้างฐานความรู้ problem taxonomy<br/>problem_codes.json + severity + keywords + context rules"]
    E --> F["รับข้อความกรณีศึกษาใหม่<br/>case input"]
    F --> G["Context Feature Layer<br/>actors + negation cues<br/>สำหรับ L1/explainability"]
    G --> H["L1 Detection<br/>keyword + context validation"]
    H --> I{"ต้องส่งต่อ L2 หรือไม่"}
    I -->|ใช่| J["L2 Semantic Validation<br/>ตรวจ conflict และ implicit problems"]
    I -->|ไม่ใช่| K["ใช้ผล L1 โดยตรง"]
    J --> L["Problem Set หลัง validation"]
    K --> L
    L --> N["Retrieval Execution<br/>BM25 / Dense / HyDE / Hybrid"]
    N --> O["H2L Scoring<br/>problem-aware ranking<br/>with polarity gates"]
    O --> P["Evidence Selection Top-K<br/>เชื่อมกับค่า top-k ที่ผู้ใช้เลือก"]
    P --> Q["Result Assembly<br/>problems, review_status,<br/>evidence, traces, metrics"]
    Q --> R["Interactive Report + Thesis Reporting<br/>dashboard, case analysis, evaluation summary"]
```

คำบรรยายภาพ: ภาพที่ 3.2 แสดงกระบวนการทั้งหมดของงานวิจัยตั้งแต่การนำเข้าและเตรียมข้อมูล การสร้างฐาน retrieval และฐานความรู้รหัสปัญหา การวิเคราะห์กรณีศึกษา การค้นคืนเอกสาร และการประกอบผลลัพธ์ในรูปแบบรายงานเชิงโต้ตอบและผลสำหรับการอภิปรายในวิทยานิพนธ์ ภาพนี้ช่วยให้ผู้อ่านเข้าใจว่าระบบไม่ได้มีเฉพาะตัวโมเดล แต่เป็น workflow เชิงระบบที่ประกอบด้วยทั้งส่วน offline preparation และ online inference

### 3.3.2 Model Logic Tree ของ H2L

นอกจากภาพรวมแบบ pipeline แล้ว การอธิบายตรรกะการตัดสินใจของโมเดลในรูปแบบ tree จะช่วยให้ผู้อ่านเห็นชัดว่าระบบ H2L ใช้หลักคิดแบบลำดับขั้น (hierarchical decision process) อย่างไร โดยเฉพาะการแยกเส้นทางของรหัสที่ชัดเจน รหัสที่กำกวม และรหัสที่ต้องถูกกรองออก

**ภาพที่ 3.3 Model Logic Tree ของระบบ H2L**

```mermaid
flowchart TD
    A["Case Text"] --> B["Context Cues<br/>actor + negation heuristic"]
    B --> C["L1 Keyword Match"]
    C --> D{"พบ keyword หรือไม่"}
    D -->|ไม่พบ| Z["ไม่พบปัญหาที่ชัดเจน"]
    D -->|พบ| E["Context Validation"]
    E --> F{"context_valid=True<br/>และ conf_mult >= 0.8 ?"}
    F -->|ใช่| G["Accepted by L1"]
    F -->|ไม่ใช่| H["L1-NeedsValidation"]
    H --> I{"use_l2=True และมี conflict/ambiguity ?"}
    I -->|ไม่ใช่| J["คงไว้หรือกรองตาม threshold"]
    I -->|ใช่| K["L2 Validation"]
    K --> L{"L2 valid ?"}
    L -->|valid| M["Keep / adjust confidence"]
    L -->|invalid| N{"severity สูงและบริบทเดิมถูกต้อง ?"}
    N -->|ใช่| O["Safety Net Keep"]
    N -->|ไม่ใช่| P["Filtered Out"]
    G --> Q["Problem Set"]
    J --> Q
    M --> Q
    O --> Q
    Q --> R["Retrieval"]
    R --> S["H2L Scoring<br/>with polarity gates"]
    S --> T["Top-K Evidence + Final Report"]
```

คำบรรยายภาพ: ภาพที่ 3.3 อธิบายตรรกะการตัดสินใจของระบบ H2L ในลักษณะ logic tree จุดสำคัญคือระบบไม่ได้เชื่อการพบ keyword ในทันที แต่จะผ่านชั้นตรวจบริบท, การตรวจ semantic ในกรณีที่กำกวม, การลดผลบวกลวงด้วย polarity gate และจึงเข้าสู่ retrieval และ ranking ในขั้นสุดท้าย

### 3.3.3 ส่วนแสดงผลเชิงโต้ตอบที่ใช้ตรวจสอบย้อนกลับผลลัพธ์

ระบบที่พัฒนาขึ้นไม่ได้มีเพียงโมดูลคำนวณ แต่ยังมีส่วนแสดงผลเชิงโต้ตอบเพื่อช่วยให้ผู้วิจัยและผู้เชี่ยวชาญตรวจสอบตรรกะของระบบได้แบบย้อนหลัง (traceability) ส่วนแสดงผลสำคัญประกอบด้วย `Analyzed Case Text`, `Sentence Polarity`, `Live Execution Path`, `Case H2L Summary`, `H2L Document Score Breakdown`, `Problem-Document Matrix`, `Semantic Evidence Map` และ `Research Report` ส่วนมุมมอง event/actor ใช้เพื่อช่วยอธิบายบริบทในระดับ L1 และการตรวจสอบผล ไม่ใช่ตัวคำนวณหลักของ polarity score

หลักการของส่วนแสดงผลเหล่านี้คือการแปลงค่าที่เกิดขึ้นจริงจาก runtime ให้เป็นภาษาที่เข้าใจง่ายและตรวจสอบได้ เช่น

- `Analyzed Case Text` ใช้ไฮไลต์คำที่ระบบจับได้ในระดับ **occurrence** ไม่ใช่เพียงระดับคำที่ซ้ำกัน โดยอาศัย `matched_spans` และ `evidence_spans` จากผลตรวจจับจริง ทำให้คำที่ปรากฏหลายครั้งในคนละบริบทสามารถตรวจสอบแยกตามหลักฐานที่ระบบใช้ได้
- มุมมอง event/actor ใช้อธิบายบริบทของการตรวจจับในระดับ L1 และการตรวจสอบย้อนกลับเชิงคุณภาพ เช่น การดูว่าหลักฐานเกี่ยวข้องกับผู้รับบริการหรือบุคคลอื่น แต่ implementation ปัจจุบันยังไม่ได้ใช้ full event-frame parser เป็นตัวคำนวณ `G_neg` ในสมการ scoring หลัก
- `Live Execution Path` แสดงขั้นตอนของ pipeline พร้อมเวลาที่ใช้จริงในแต่ละ phase
- `Case H2L Summary` สรุปตัวแปรระดับเคส เช่น prior, severity, polarity gate จำนวน candidate ที่ผ่าน/ถูกกรอง และ `review summary` ของสถานะ `confirmed`, `needs_review`, `verify_documents`, `filtered`
- `H2L Document Score Breakdown` อธิบายการเกิดคะแนนระดับเอกสารโดยแยกตัวแปรหลักของสมการ H2L ออกจากบริบทระดับเคส
- `Problem-Document Matrix` เป็นมุมมองเชิงโครงสร้างที่แสดงว่า problem code ใดมี supporting document ใดหนุนอยู่บ้าง และความหนาแน่นของการรองรับเป็นอย่างไร
- `Semantic Evidence Map` แสดงความสัมพันธ์เชิงความหมายระหว่าง query, problem codes และ supporting documents โดยเน้นรายละเอียดระดับ node, semantic distance และหลักฐานเชิงลึก ซึ่งละเอียดกว่ามุมมองแบบ matrix
- `Research Report` แยก `Case-Level Runtime Review` (มุมมองระดับเคสสำหรับการใช้งานจริง Operational Case Intake ที่แสดงผลปัญหาที่พบและเอกสารที่ดึงมาโดยไม่สังเคราะห์ตัวชี้วัด Precision/Recall ปลอมเนื่องจากไม่มี Ground Truth) ออกจาก `Benchmark Performance Review` (มุมมองระดับระบบ System Benchmark Evaluation Matrix ที่ประเมินจาก Benchmark มาตรฐาน 95 เคสอย่างเป็นทางการ) พร้อมมี `Performance Provenance` สำหรับบอกแหล่งที่มาของผล, `System Evaluation Status` สำหรับสรุปว่าหลักฐาน benchmark ส่วนใดพร้อมใช้อ้างอิงแล้ว, `Latest Pair Reruns` สำหรับอ่านผลเปรียบเทียบ baseline vs H2L ราย family จาก `evaluation_results/pairs/` โดยตรง, `Live Evaluation Progress` สำหรับอ่านสถานะการรัน evaluator จาก progress artifact จริง และ `Artifact Retention` สำหรับอธิบายว่า dashboard ใช้ latest/checkpoint alias เป็นหลักและเก็บ timestamped history ไว้เพียงเท่าที่จำเป็น ทั้งหมดนี้ refresh ผ่าน `/evaluation-summary` และ `/evaluation-progress` เป็นช่วง ๆ โดยไม่สร้างข้อมูลจำลอง
- `Lexical Breakdown & Token Highlight System` ใช้รหัสสีแยกประเภทคำสำคัญทางคลินิกอย่างเด็ดขาด โดยกำหนดให้ **คำกริยาแสดงอาการ/การกระทำ (Action Tokens)** ใช้โทนสีคราม (Indigo: `#6366F1`) เพื่อไม่ให้ทับซ้อนกับ **คำปฏิเสธและเงื่อนไข (Negation Tokens)** ซึ่งใช้โทนสีแดงกุหลาบ (Rose: `#E11D48`) ช่วยให้นักสังคมสงเคราะห์และผู้ประเมินแยกแยะโครงสร้างประโยคได้อย่างชัดเจน

ใน implementation ที่ใช้รายงานผล ส่วนแสดงผลช่วยให้ตรวจสอบตำแหน่งหลักฐานที่ระบบใช้ได้ชัดขึ้น โดยแยก occurrence ของคำสำคัญและบริบทที่สนับสนุนการตัดสินใจออกจากกัน อย่างไรก็ตาม การคำนวณ `G_neg` ใน H2L scoring ใช้กลไก lightweight แบบ Adaptive Window ร่วมกับ Anchored Tone Exception Scoping ก่อนหน้า candidate term เป็นหลัก

ดังนั้น ส่วนแสดงผลจึงไม่ได้เป็นองค์ประกอบตกแต่งส่วนติดต่อผู้ใช้เท่านั้น แต่เป็นเครื่องมือสนับสนุนการตรวจสอบวิธีวิจัยและการอภิปรายผลในบทที่ 4 ด้วย

## 3.4 การเตรียมข้อมูลเอกสารและการสร้างฐานข้อมูล retrieval

การเตรียมข้อมูลเอกสารเป็นขั้นตอนพื้นฐานที่ทำให้ระบบสามารถค้นคืนข้อมูลได้อย่างมีประสิทธิภาพ เอกสารต้นฉบับอยู่ในรูปแบบ PDF หรือข้อความที่ผ่านการแปลงแล้ว จากนั้นระบบจะทำความสะอาดข้อความ แบ่งข้อความเป็นส่วนย่อย และสร้าง metadata เพื่อใช้เชื่อมโยงผลการค้นคืนกลับไปยังเอกสารต้นทาง การแบ่งข้อความเป็นส่วนย่อยมีความสำคัญเพราะช่วยให้ retrieval ทำงานกับหน่วยข้อมูลที่มีขนาดเหมาะสม แทนการคำนวณกับเอกสารทั้งฉบับซึ่งอาจมีหลายบริบทปะปนกัน

ในไฟล์ config ของระบบ ค่า chunking เริ่มต้นถูกกำหนดไว้ที่ความยาวขั้นต่ำ `100` ตัวอักษร ความยาวสูงสุด `2000` ตัวอักษร สัดส่วนภาษาไทยขั้นต่ำ `0.6` และ overlap `300` ตัวอักษร ค่าเหล่านี้ใช้เป็นกรอบในการคัดกรอง chunk ที่มีคุณภาพเพียงพอสำหรับนำไปสร้างดัชนี

**ภาพที่ 3.4 pipeline การเตรียมข้อมูลเอกสาร**

```mermaid
flowchart LR
    A["เอกสารต้นฉบับ<br/>PDF / processed text"] --> B["Text Cleaning<br/>ลบ header, page number, noise"]
    B --> C["Recursive Chunking<br/>min_length=100<br/>max_length=2000<br/>overlap=300"]
    C --> D["Chunk Validation<br/>Thai ratio >= 0.6<br/>valid length range"]
    D --> E["Chunk Metadata<br/>chunk_id, source_document,<br/>title, chunk_index"]
    E --> F["Vector Index + Metadata Store<br/>ใช้ใน retrieval pipeline"]
```

คำบรรยายภาพ: ภาพที่ 3.4 แสดงขั้นตอนการเตรียมเอกสารตั้งแต่การทำความสะอาดข้อความ การแบ่งข้อความแบบ recursive chunking และการตรวจคุณภาพของ chunk ก่อนจัดเก็บเป็น metadata และดัชนีสำหรับ retrieval ตัวเลขในภาพมาจากค่าเริ่มต้นของระบบ ได้แก่ `MIN_CHUNK_LENGTH=100`, `MAX_CHUNK_LENGTH=2000`, `OVERLAP=300` และ `MIN_THAI_RATIO=0.6`

โค้ดอ้างอิงแบบย่อ:

```python
# config.py
MIN_CHUNK_LENGTH = 100
MAX_CHUNK_LENGTH = 2000
MIN_THAI_RATIO = 0.6
OVERLAP = 300
```

```python
# data_pipeline.py
return (
    self.char_count >= _config.parsing.min_chunk_length and
    self.char_count <= _config.parsing.max_chunk_length and
    self.thai_ratio >= _config.parsing.min_thai_ratio
)
```

## 3.5 การออกแบบฐานความรู้รหัสปัญหา

ฐานความรู้รหัสปัญหาเป็นองค์ประกอบที่ทำให้ระบบสามารถเปลี่ยนข้อความกรณีศึกษาให้เป็นข้อมูลเชิงโครงสร้างได้ ระบบใช้ `problem_codes.json` เป็นฐานข้อมูล taxonomy ซึ่งประกอบด้วยรหัสปัญหา ชื่อปัญหา หมวดหมู่ คำสำคัญ และระดับความรุนแรงของปัญหา ข้อมูลดังกล่าวถูกใช้ทั้งในขั้นตอนการจับคู่คำสำคัญ การตรวจสอบบริบท การกำหนดระดับความเชื่อมั่น และการปรับคะแนนเอกสารใน H2L scoring framework

โครงสร้างรหัสแบ่งออกเป็น 2 กลุ่มใหญ่ ได้แก่ กลุ่มรหัสหลักด้านปัญหาสังคมจำนวน 17 กลุ่ม มีรหัสย่อยรวม 104 รหัส และกลุ่มรหัสพิเศษหรือรหัสอ้างอิงทางคลินิกจำนวน 17 กลุ่ม มีรหัสย่อยรวม 98 รหัส รวมทั้งระบบจึงมี 34 กลุ่มรหัส และ 202 รหัสย่อย การแยกกลุ่มเช่นนี้ช่วยให้ระบบรองรับทั้งมิติทางสังคมโดยตรงและบริบททางสุขภาพที่สัมพันธ์กับผู้รับบริการ

**ตารางที่ 3.2 สรุปโครงสร้างรหัสปัญหาที่ใช้ในระบบ**

| รายการ | จำนวนกลุ่ม | จำนวนรหัสย่อย |
|---|---:|---:|
| กลุ่มรหัสหลักด้านปัญหาสังคม | 17 | 104 |
| กลุ่มรหัสพิเศษและรหัสอ้างอิงทางคลินิก | 17 | 98 |
| รวมทั้งหมด | 34 | 202 |

## 3.6 กลไกการตรวจจับปัญหาระดับ L1

ระดับ L1 ทำหน้าที่คัดกรองปัญหาเบื้องต้นจากข้อความกรณีศึกษา โดยใช้การจับคู่คำสำคัญของแต่ละ problem code กับข้อความที่ผู้ใช้ป้อน ระบบไม่ได้ตัดสินจากการพบ keyword เพียงอย่างเดียว แต่จะตรวจสอบบริบทของรหัสนั้นร่วมด้วย เช่น รหัสที่ต้องมีการกล่าวถึงตนเอง รหัสที่ต้องมี passive voice หรือรหัสที่ต้องมี actor เฉพาะในหมวดความสัมพันธ์ หากบริบทถูกต้อง ระบบจะให้ตัวคูณความเชื่อมั่นเป็น `1.0` แต่หากบริบทไม่ครบ ระบบจะลดตัวคูณลงตามชนิดของปัญหา

สูตรการคำนวณความเชื่อมั่นเบื้องต้นของ L1 ใช้ฐาน `0.50` แล้วบวกองค์ประกอบ 5 ส่วน ได้แก่ จำนวน keyword ที่พบ (`min(0.24, 0.10 × n_unique)`), ความครอบคลุม keyword ใน taxonomy (`min(0.10, coverage × 0.18)`), ความเฉพาะเจาะจงเชิงความยาว (`min(0.12, (avg_len/24) × 0.12)`), โบนัสกรณีพบวลี (`0.04` ถ้ามี keyword ยาว ≥ 10 ตัวอักษรหรือมีช่องว่าง) และคะแนนการกล่าวซ้ำ (`min(0.06, max(0, occ - n_unique) × 0.03)`) จากนั้นคูณด้วย `conf_mult` แล้ว clamp ผลลัพธ์ไว้ที่ `[0.05, 0.95]` ดังนั้นหากพบ keyword 1 คำที่ไม่ใช่วลีและไม่ซ้ำในข้อความ บริบทถูกต้อง (`conf_mult=1.0`) จะได้ confidence ประมาณ `0.60-0.65` หากพบหลาย keyword ครอบคลุม taxonomy พร้อมวลีและการซ้ำจะเข้าใกล้เพดาน `0.95` รายละเอียดเต็มของแต่ละองค์ประกอบดูได้ที่ `H2LDetector.py` ฟังก์ชัน `_calculate_confidence`

เหตุผลของ term ความเฉพาะเจาะจงเชิงความยาว `min(0.12, (avg_len/24) × 0.12)` มาจากการสังเกตว่า keyword สั้น (เช่น `"นอน"` 3 ตัวอักษร) มักกำกวมและเจอได้ในบริบทกว้าง ขณะที่ keyword ยาวหรือเป็นวลี (เช่น `"นอนไม่หลับติดต่อกันหลายคืน"` ~24 ตัวอักษร) มี information content สูงกว่ามาก ทำให้การพบ keyword ยาวจึงเป็นหลักฐานที่เจาะจงและควรเพิ่มน้ำหนักให้ confidence — ตัวหาร `24` ถูก calibrate ให้วลีระดับกลาง-ยาวประมาณ 24 ตัวอักษรได้คะแนนเต็มที่ `0.12` พอดี ส่วน `min(...)` ทำหน้าที่เป็น cap เพื่อกัน keyword ที่ยาวผิดปกติไม่ให้ผลักคะแนนเกินสัดส่วนที่จัดสรรไว้ใน budget รวมของ confidence (match `0.24` + coverage `0.10` + specificity `0.12` + phrase `0.04` + repetition `0.06` + ฐาน `0.50`)

**ภาพที่ 3.5 flow การตัดสินใจของ L1 พร้อมค่า threshold**

```mermaid
flowchart TD
    A["ข้อความกรณีศึกษา"] --> B["Keyword Matching<br/>matched keywords = kw_count"]
    B --> C["Raw Confidence<br/>0.50 + match(0.24) + cov(0.10)<br/>+ spec(0.12) + phrase(0.04) + rep(0.06)"]
    C --> D["Context Validation<br/>valid=1.0<br/>missing actor=0.4<br/>missing self=0.3<br/>wrong self-action=0.1"]
    D --> E["Final Confidence<br/>base_conf x conf_mult"]
    E --> F{"context_valid=True<br/>and conf_mult >= 0.8?"}
    F -->|ใช่| G["L1 ชัดเจน<br/>confidence 0.72-0.95<br/>level=L1"]
    F -->|ไม่ใช่| H["L1 กำกวม<br/>level=L1-NeedsValidation<br/>ตัวอย่าง conf=0.336"]
    H --> I{"context_valid=False<br/>and confidence &lt; 0.30?"}
    I -->|ใช่| J["Filtered Out<br/>ตัวอย่าง 0.288, 0.072"]
    I -->|ไม่ใช่| K["ส่งต่อ L2<br/>needs_validation"]
```

คำบรรยายภาพ: ภาพที่ 3.5 แสดงกระบวนการตัดสินใจในชั้น L1 โดยเริ่มจากการนับ keyword ที่พบและคำนวณ base confidence จากนั้นปรับด้วยตัวคูณบริบท หากบริบทถูกต้องและ `conf_mult >= 0.8` จะจัดเป็นรหัสที่ชัดเจนในระดับ L1 หากบริบทไม่ครบหรือเกิดความกำกวมจะถูกจัดเป็น `L1-NeedsValidation` และส่งต่อให้ L2 เฉพาะกรณีที่ไม่ถูกกรองทิ้งด้วยเงื่อนไข `context_valid=False` และ `confidence < 0.30`

โค้ดอ้างอิงแบบย่อ:

```python
# H2LDetector.py — สูตรเต็มของ _calculate_confidence
match_count_score = min(0.24, 0.10 * len(unique))
coverage_score    = min(0.10, (len(unique) / max(len(all_keywords), 1)) * 0.18)
specificity_score = min(0.12, (avg_keyword_length / 24) * 0.12)
phrase_bonus      = 0.04 if any(len(k) >= 10 or " " in k for k in unique) else 0.0
repetition_score  = min(0.06, max(0, occurrences - len(unique)) * 0.03)

raw_confidence    = 0.50 + match_count_score + coverage_score + specificity_score \
                  + phrase_bonus + repetition_score
final_confidence  = max(0.05, min(0.95, raw_confidence * conf_mult))

if is_valid and conf_mult >= 0.8:
    detection_level = "L1"
else:
    detection_level = "L1-NeedsValidation"
```

```python
# H2LDetector.py
if not r.context_valid and r.confidence < 0.3:
    l1_filtered_out.append(r)
    continue
```

**ตารางที่ 3.3 ตัวคูณบริบทของ L1**

| สถานะบริบท | ค่า `conf_mult` | ความหมาย |
|---|---:|---|
| บริบทถูกต้อง | 1.0 | พบ actor หรือเงื่อนไขที่รหัสต้องการ |
| ไม่พบ actor หรือ passive context | 0.4 | พบ keyword แต่บริบทไม่พอ |
| ไม่พบ self-reference | 0.3 | รหัสต้องอ้างถึงตนเองแต่ข้อความไม่ชัด |
| เป็น self-action แต่รหัสไม่ควรเป็น self-case | 0.1 | ลดน้ำหนักอย่างมากเพราะผิดหมวด |

### 3.6.1 กลไกตัวปรับบริบทเชิงวากยสัมพันธ์ (Context Multiplier)

ระบบคำนวณความเชื่อมั่นดิบ (raw confidence) จาก **6 องค์ประกอบ**: (1) base confidence = 0.50, (2) match count score (0-0.24), (3) coverage score (0-0.10), (4) specificity score (0-0.12), (5) phrase bonus (0 หรือ 0.04 เมื่อพบ keyword ยาว ≥10 ตัวอักษรหรือเป็นวลีที่มีช่องว่าง), และ (6) repetition score (0-0.06) รวมได้สูงสุด 1.06 ซึ่งจะถูก clamp ไว้ที่ 0.95 หลังจากนั้นระบบจะปรับแก้ตามบริบทด้วย **context multiplier** (`conf_mult`) ซึ่งตรวจสอบว่าโครงสร้างประโยคสอดคล้องกับธรรมชาติของปัญหาหรือไม่ กลไกนี้ช่วยลดผลบวกลวงจากการพบ keyword ที่อยู่ในบริบทไม่เหมาะสม โดยเฉพาะกรณีที่คำสำคัญปรากฏในบริบทของบุคคลอื่นแทนที่จะเป็นผู้รับบริการโดยตรง

#### นิยามศัพท์และแนวคิดหลัก

ปัญหาทางสังคมสงเคราะห์แบ่งออกเป็น 2 ประเภทหลักตามลักษณะของความสัมพันธ์ระหว่างผู้รับบริการกับปัญหา:

**1. Self-action problem (ปัญหาที่ต้องเกิดกับตัวผู้รับบริการเอง)**

รหัสปัญหาที่ผู้รับบริการเป็นผู้กระทำหรือประสบการณ์โดยตรง เช่น การพยายามฆ่าตัวตาย (X60-X84), การใช้สารเสพติด (F11-F19) หรือปัญหาสุขภาพจิตของผู้รับบริการเอง (F32.0, F41.9) รหัสประเภทนี้ต้องมี **self-reference** คือสรรพนามหรือคำที่ระบุตัวผู้รับบริการโดยตรง เช่น "ผู้รับบริการ", "ผู้ป่วย", "ตัวเอง", "ฉัน", "ดิฉัน"

ตัวอย่างบริบทที่ถูกต้อง:
- "**ผู้ป่วย**พยายามฆ่าตัวตาย"
- "**ตัวเอง**ดื่มเหล้ามาก"
- "**ฉัน**ไม่อยากมีชีวิตอยู่"

ตัวอย่างบริบทที่ไม่ถูกต้อง (wrong actor context):
- "**ลูกชาย**พยายามฆ่าตัวตาย" ← ในเคสที่ผู้รับบริการคือแม่

**2. Relational problem (ปัญหาที่เกี่ยวข้องกับบุคคลอื่น)**

รหัสปัญหาที่เกี่ยวข้องกับความสัมพันธ์ระหว่างผู้รับบริการกับบุคคลอื่น เช่น ความรุนแรงในครอบครัว (0102, Z63.0), การกระทำทารุณกรรมต่อบุตร/พ่อแม่ (0206, Z62), ปัญหาการอบรมเลี้ยงดูบุตร (0202), การขาดผู้ดูแล (Z63.4) รหัสประเภทนี้ต้องมี **actor** (ผู้กระทำ) ที่ชัดเจน เช่น "สามี", "ภริยา", "พ่อ", "แม่", "ลูก"

ตัวอย่างบริบทที่ถูกต้อง:
- "**สามี**ทำร้ายร่างกาย"
- "**แม่**ไม่ดูแลลูก"
- "ถูก**คู่สมรส**ทุบตี"

ตัวอย่างบริบทที่ไม่ถูกต้อง (missing actor):
- "ถูกทำร้าย" ← ไม่ระบุว่าใครทำร้าย

#### สมการและเงื่อนไขการปรับค่า

หลังจากคำนวณ raw confidence แล้ว ระบบจะคูณด้วย `conf_mult` และ clamp ผลลัพธ์ไว้ในช่วง `[0.05, 0.95]`:

**สมการที่ 23: การคำนวณ final confidence**
```
raw_confidence = 0.50 + match_count_score + coverage_score + specificity_score
                 + phrase_bonus + repetition_score
                 (ค่าสูงสุดที่เป็นไปได้ = 1.06)

final_confidence = clamp(raw_confidence × conf_mult, 0.05, 0.95)
                 = max(0.05, min(0.95, raw_confidence × conf_mult))
```

ค่า `conf_mult` ถูกกำหนดโดยฟังก์ชัน `_check_context_validity()` ซึ่งตรวจสอบบริบทรอบคำสำคัญ (keyword window radius = 40 ตัวอักษร) และคืนค่าเป็น tuple `(is_valid, conf_mult, reason)` ตามเงื่อนไขดังนี้:

**ตารางที่ 3.4 ตัวคูณบริบทพร้อมตัวอย่างการใช้งาน**

| conf_mult | เงื่อนไข | บริบทที่ถูกต้อง | บริบทที่ไม่ถูกต้อง |
|---:|---|---|---|
| **1.0** | **Valid Context:** พบ self-reference หรือ actor ครบถ้วน | "ผู้รับบริการถูก**สามี**ทำร้ายร่างกาย" (0102)<br/>มี actor + passive + victim | ไม่มีตัวอย่าง (บริบทครบถ้วน) |
| **0.4** | **Missing Actor / Passive:** ไม่ระบุผู้กระทำหรือ passive voice | "ผู้รับบริการถูก**สามี**ทำร้าย" (มี actor + passive) | **"ถูกทำร้าย"**<br/>ไม่ระบุว่าใครทำร้าย (ไม่มี actor) |
| **0.3** | **Missing Self-reference:** ปัญหา self-action แต่ไม่พบ self-ref | "**ผู้ป่วย**พยายามฆ่าตัวตาย" (X60-X84)<br/>มี self-reference | **"พยายามฆ่าตัวตาย"**<br/>ไม่ระบุว่าใครพยายาม |
| **0.1** | **Wrong Actor Context:** actor ไม่ใช่ผู้รับบริการ | "**ผู้รับบริการ**พยายามฆ่าตัวตาย"<br/>actor ถูกต้อง | **"ลูกชาย**พยายามฆ่าตัวตาย"<br/>ในเคสที่ผู้รับบริการคือแม่ (actor ผิดคน) |

ค่า `conf_mult` ที่ต่ำกว่า `0.8` จะทำให้รหัสนั้นถูกจัดเป็น `"L1-NeedsValidation"` และถูกส่งต่อไปยัง L2 เพื่อตรวจสอบเพิ่มเติม

#### ตัวอย่างการคำนวณจริง

**กรณีที่ 1: Valid Context (conf_mult = 1.0)**
```
ประโยค: "ผู้รับบริการถูกสามีทำร้ายร่างกาย หลายครั้ง"
รหัสที่ตรวจพบ: 0102 (ความรุนแรงระหว่างคู่สมรส)

การคำนวณ:
  raw_confidence = 0.80
    ← 0.50 (base) + 0.10 (match) + 0.08 (coverage) + 0.06 (specificity)
       + 0.04 (phrase) + 0.06 (repetition "หลายครั้ง")
  conf_mult = 1.0 (พบ actor "สามี" + passive victim ชัดเจน)
  final_confidence = 0.80 × 1.0 = 0.80
  detection_level = "L1" (เพราะ conf_mult >= 0.8)

→ ผ่าน L1 โดยตรง ไม่ต้องส่ง L2
```

**กรณีที่ 2: Missing Actor (conf_mult = 0.4)**
```
ประโยค: "ถูกทำร้าย"
รหัสที่ตรวจพบ: 0102

การคำนวณ:
  raw_confidence = 0.60
  conf_mult = 0.4 (missing actor: ไม่ระบุว่าใครทำร้าย)
  final_confidence = 0.60 × 0.4 = 0.24
  detection_level = "L1-NeedsValidation"

→ ต่ำกว่า threshold 0.25 → ถูกกรองออกที่ L1 หรือส่ง L2 ตรวจสอบ
```

**กรณีที่ 3: Wrong Actor Context (conf_mult = 0.1)**
```
ประโยค: "ลูกชายพยายามฆ่าตัวตาย แต่ไม่สำเร็จ"
รหัสที่ตรวจพบ: X60-X84 (การพยายามฆ่าตัวตาย — self-action)
บริบทเคส: ผู้รับบริการคือแม่ ไม่ใช่ลูกชาย

การคำนวณ:
  raw_confidence = 0.75
  conf_mult = 0.1 (wrong actor: "ลูกชาย" ≠ ผู้รับบริการ)
  final_confidence = 0.75 × 0.1 = 0.075
  detection_level = "L1-NeedsValidation"

→ ระบบปฏิเสธการตรวจจับ (ต่ำกว่า 0.25 มาก)
```

**กรณีที่ 4: Missing Self-reference (conf_mult = 0.3)**
```
ประโยค: "พยายามฆ่าตัวตาย"
รหัสที่ตรวจพบ: X60-X84

การคำนวณ:
  raw_confidence = 0.70
  conf_mult = 0.3 (missing self-ref: ไม่ระบุ "ผู้ป่วย" หรือ "ตัวเอง")
  final_confidence = 0.70 × 0.3 = 0.21
  detection_level = "L1-NeedsValidation"

→ กรองออกที่ L1 หรือส่ง L2 ขอข้อมูลเพิ่มเติม
```

#### กลไกการตรวจสอบบริบท

ระบบใช้ฟังก์ชัน `_check_context_validity()` ที่ทำงานดังนี้:

1. **สร้าง keyword window:** ดึงบริบทรอบคำสำคัญ (radius = 40 ตัวอักษร) เพื่อตรวจสอบคำบ่งชี้
2. **ตรวจสอบ rule เฉพาะรหัส:** อ่านจาก `SPECIFIC_CODE_RULES` dictionary ว่ารหัสนี้มีเงื่อนไขพิเศษหรือไม่
3. **ตรวจ self-reference requirement:**
   - ถ้า `requires_self_reference=True` → ต้องพบ `self_indicators` เช่น "ตัวเอง", "ฉัน", "ผู้ป่วย"
   - ตรวจว่า **ไม่มี** การกล่าวถึงบุคคลอื่นในบริบทเดียวกัน (ฟังก์ชัน `_has_other_person_mention()`)
4. **ตรวจ passive requirement:**
   - ถ้า `requires_passive=True` → ต้องพบ `passive_indicators` เช่น "ถูก", "ได้รับ", "โดน"
5. **ตรวจบริบทเฉพาะทาง:** เช่น `requires_distress_context`, `requires_financial_context`, `requires_caregiver_burden_context`

โค้ดอ้างอิงแบบย่อ:

```python
# H2LDetector.py — ฟังก์ชัน _check_context_validity
def _check_context_validity(self, code, text, matched_keywords, matched_spans):
    """
    Returns: (is_valid, confidence_multiplier, reason)
    """
    code_info = self.taxonomy.get(code, {})

    if code in SPECIFIC_CODE_RULES:
        rule = SPECIFIC_CODE_RULES[code]
        local_contexts = self._keyword_windows(text, matched_keywords, radius=40)

        # ตรวจสอบ self-reference requirement
        if rule.get("requires_self_reference", False):
            self_indicators = rule.get("self_indicators", [])
            has_self = any(ind in ctx for ind in self_indicators for ctx in local_contexts)
            other_person = self._has_other_person_mention(local_contexts)

            if has_self and not other_person:
                return True, 1.0, "ตรวจพบ Self-reference"
            elif not has_self:
                return False, 0.3, "ไม่พบ Self-reference"

        # ตรวจสอบ passive requirement
        if rule.get("requires_passive", False):
            passive_indicators = rule.get("passive_indicators", [])
            has_passive = any(ind in text.lower() for ind in passive_indicators)

            if has_passive:
                return True, 1.0, "ตรวจพบ Passive voice"
            else:
                return False, 0.4, "ไม่พบ Passive voice"

    # Default: ถ้าไม่มี rule เฉพาะ → valid
    return True, 1.0, "ไม่มีเงื่อนไขบริบทเฉพาะ"
```

ตัวอย่าง `SPECIFIC_CODE_RULES` entry:

```python
SPECIFIC_CODE_RULES = {
    "X60-X84": {
        "requires_self_reference": True,
        "self_indicators": ["ตัวเอง", "ตนเอง", "ฉัน", "ผม", "ตาย",
                           "ไม่อยากมีชีวิต", "ไม่อยากอยู่"],
        "conflicting_codes": ["0102", "0206", "T74"],
    },
    "0102": {
        "requires_passive": False,  # ไม่จำเป็นต้องเป็น passive
        "conflicting_codes": ["X60-X84"],
    },
    ...
}
```

กลไกนี้ช่วยให้ระบบสามารถแยกแยะบริบทได้อย่างแม่นยำ โดยเฉพาะในกรณีที่มีคำสำคัญคล้ายกัน เช่น "ทำร้าย" ที่อาจหมายถึงการทำร้ายตัวเอง (X60-X84) หรือการถูกผู้อื่นทำร้าย (0102, T74) ซึ่งต้องอาศัย actor และ self-reference เป็นตัวตัดสิน

## 3.7 กลไก L2 Validation และ implicit problem detection

ระดับ L2 ทำหน้าที่ตรวจสอบรหัสที่ L1 ยังตัดสินไม่ได้ชัดเจน เช่น รหัสที่บริบทไม่ครบ รหัสที่เกิด conflict หรือกรณีที่ L1 พบ keyword แต่มีโอกาสเกิดผลบวกลวง การเรียกใช้ L2 จะเกิดขึ้นเฉพาะเมื่อ `use_l2=True`, โมเดล L2 พร้อมใช้งาน และมีรายการ `needs_validation` หรือ `conflicts` อย่างน้อยหนึ่งรายการ แนวทางนี้ช่วยลดภาระการใช้ LLM โดยไม่จำเป็น และทำให้ระบบยังคงอธิบายได้ว่ารหัสใดผ่านจากกฎ L1 และรหัสใดต้องอาศัยการตรวจสอบเพิ่มเติม

กรณีที่ L2 ยืนยันว่ารหัสถูกต้องและบริบท L1 ถูกต้อง ระบบจะเพิ่มความเชื่อมั่นด้วยการคูณ `1.2` แต่ไม่เกิน `0.95` หาก L2 ยืนยันแต่ L1 เห็นว่าบริบทไม่ถูกต้อง ระบบจะเก็บรหัสไว้แต่จำกัด confidence ไม่เกิน `0.40` เพื่อสะท้อนความไม่แน่นอน หาก L2 ไม่ยืนยัน ระบบจะกรองทิ้ง ยกเว้นกรณีที่เป็นรหัสความรุนแรงสูง `severity >= 4`, บริบท L1 ถูกต้อง (`context_valid=True`) และมีความเชื่อมั่นตั้งต้นสูงพอ (`confidence >= 0.50`) ระบบจะเก็บไว้เป็น safety net เพื่อกันพลาด โดยจะปรับลด confidence ลงเป็น `max(0.40, confidence × 0.60)`

ใน implementation ที่ใช้รายงานผล ผู้วิจัยได้เพิ่ม refinement สำคัญอีก 4 ประการให้ชั้นนี้ ได้แก่ (1) L2 มีสิทธิ์คัดออกเฉพาะรหัสที่ถูกส่งเข้า `needs_validation` จริง เพื่อลดการลบรหัส L1 ที่บริบทชัดเจนอยู่แล้ว (2) implicit problems ที่ L2 เสนอเพิ่มต้องมี `taxonomy anchor` ใน evidence หรือข้อความจริงก่อนจึงจะถูกรับไว้ (3) ผลลัพธ์ทุกตัวจะถูกจัดสถานะ review เป็น `confirmed`, `needs_review`, `verify_documents` หรือ `filtered` เพื่อแยกระดับความมั่นใจเชิงปฏิบัติการ และ (4) baseline preview ถูกแยกสถานะเป็น `baseline_candidate` และ `baseline_filtered` เพื่อไม่ให้ปะปนกับผลที่ผ่านการตรวจ semantic แล้ว

**ภาพที่ 3.6 flow การทำงานของ L2 Validation**

```mermaid
flowchart TD
    A["L1-NeedsValidation หรือ Conflict"] --> B{"Run L2?"}
    B -->|use_l2=True<br/>model ready<br/>needs_validation/conflicts| C["LLM Validation"]
    B -->|เงื่อนไขไม่ครบ| Z["ข้าม L2"]
    C --> D{"L2 says valid?"}
    D -->|valid + context_valid=True| E["Keep<br/>confidence x 1.2<br/>cap 0.95<br/>level=L1-Validated"]
    D -->|valid + context_valid=False| F["Keep with caution<br/>confidence &lt;= 0.40<br/>level=L1-Validated"]
    D -->|invalid| G{"severity >= 4<br/>and context_valid=True?"}
    G -->|ใช่| H["Safety Net<br/>confidence=max(0.40, old x 0.6)"]
    G -->|ไม่ใช่| I["Filtered Out"]
    C --> J["Implicit Problems<br/>add if code not in L1<br/>require taxonomy anchor<br/>default severity=3<br/>default confidence=0.75<br/>level=L2"]
    E --> K["Final Problem Set"]
    F --> K
    H --> K
    J --> K
    K --> L["Final keep<br/>confidence >= 0.25<br/>assign review status"]
```

คำบรรยายภาพ: ภาพที่ 3.6 แสดงเงื่อนไขการเรียกใช้ L2 และเงื่อนไขการตัดสินหลังจาก L2 วิเคราะห์แล้ว ระบบเพิ่มความเชื่อมั่นเฉพาะกรณีที่ L2 ยืนยันและบริบทเดิมถูกต้อง ขณะที่กรณีบริบทไม่ครบจะถูกเก็บไว้ด้วยคะแนนต่ำกว่า `0.40` ส่วนปัญหาแฝงที่ L2 เสนอเพิ่มจะถูกเพิ่มเฉพาะเมื่อยังไม่มีรหัสนั้นในผลลัพธ์จาก L1 และมี taxonomy anchor รองรับในข้อความจริง

โค้ดอ้างอิงแบบย่อ:

```python
# H2LDetector.py
if use_l2 and self.l2_detector and self.l2_detector.is_ready:
    if needs_validation or conflicts:
        l1_results, l2_results, context = self.l2_detector.validate_and_detect(...)
```

```python
# H2LDetector.py
if v.get("is_valid", True):
    if not p.context_valid:
        p.confidence = min(0.4, p.confidence)
    else:
        p.confidence = min(0.95, p.confidence * 1.2)
elif p.severity >= 4 and p.context_valid:
    p.confidence = max(0.4, p.confidence * 0.6)
```

```python
# H2LDetector.py
if code and code not in l1_codes:
    confidence=float(p.get("confidence", 0.75))
    severity=int(p.get("severity", 3))
    detection_level="L2"
```

หมายเหตุเชิงวิธีวิจัย: ใน `config.py` มีค่า `L2_SIMILARITY_THRESHOLD=0.7` และ `L2_TOP_K=5` แต่ implementation ปัจจุบันของ L2 validation ใช้ LLM-based validation จาก prompt และผล JSON เป็นหลัก ไม่ได้ใช้ `L2_SIMILARITY_THRESHOLD` เป็นเกณฑ์ตัดสินโดยตรง ดังนั้นภาพประกอบของบทนี้จึงอธิบาย L2 ในฐานะ LLM-based validation ไม่ใช่การตัดสินด้วย similarity มากกว่า `0.7`

## 3.8 Retrieval pipeline และการจัดอันดับเอกสาร

หลังจากได้ชุดปัญหาที่ตรวจพบ ระบบจะเข้าสู่ขั้นตอน **Query Expansion** โดยนำชื่อของปัญหาที่ตรวจพบมาต่อท้ายข้อความคำค้นเดิม (query = query + problem names) เพื่อเพิ่มโอกาสค้นเจอเอกสารที่ระบุชื่อปัญหาตรงๆ จากนั้นจึงส่งต่อให้กระบวนการค้นคืนแบบ **Sequential Dual-Path Hybrid Retrieval** ซึ่งหมายถึงการรัน Dense Retrieval และ BM25 Retrieval ตามลำดับใน process เดียวกัน (ไม่ใช่ thread-parallel)

ค่าเริ่มต้นในระบบกำหนดให้ BM25 และ Dense Retrieval ค้นหาผลลัพธ์เบื้องต้นเส้นทางละ `25` รายการ จากนั้นจะนำผลลัพธ์มาผสานรวมกันด้วย Reciprocal Rank Fusion (RRF) โดยใช้ `RRF_K=60` และคัดเหลือ candidate pool จำนวน `30` รายการ เพื่อส่งต่อให้ Reranker จัดอันดับความเกี่ยวข้องขั้นสุดท้าย โดย Reranker จะคัดกรองจาก 30 รายการลงมาเหลือ **Top 15** (หรือตามค่าที่ผู้ใช้กำหนด) เพื่อนำไปเข้าสู่กระบวนการ H2L Scoring ต่อไป

เพื่อหลีกเลี่ยงความสับสน ผู้วิจัยแยกคำว่า **candidate pool** ออกจาก **reporting top-k** อย่างชัดเจน กล่าวคือ

- `BM25_K=25` และ `DENSE_K=25` คือจำนวนเอกสารเบื้องต้นที่แต่ละ retriever ดึงเข้ามาพิจารณา
- `FUSION_K=30` คือจำนวนเอกสารที่ถูกคัดเลือกหลังจากการผสานด้วย RRF เพื่อส่งให้ Reranker
- `reporting top_k=15` คือจำนวนเอกสารสุดท้ายที่ Reranker คัดกรองและส่งออกไปใช้เป็นค่าหลักของการรายงานผล retrieval ในวิทยานิพนธ์

แม้ว่าส่วนติดต่อผู้ใช้จะเปิดให้สำรวจ `top-k = 5, 10, 15, 20` ได้ในเชิง sensitivity analysis แต่ผลหลักของวิทยานิพนธ์ยังยึด `problem_source=detected` และ `top_k=15` เพื่อให้ทุกส่วนของรายงานใช้ค่าหลักเดียวกัน

**ภาพที่ 3.7 Retrieval Pipeline พร้อมค่าเริ่มต้น**

```mermaid
flowchart LR
    A["คำค้นเริ่มต้น<br/>(Initial Query)"] --> QE["Query Expansion<br/>(q = q + ชื่อปัญหาที่พบ)"]
    QE --> B["Dense Retrieval<br/>candidate pool = 25"]
    QE --> C["BM25 Retrieval<br/>candidate pool = 25"]
    B --> D["RRF Fusion<br/>RRF_K=60<br/>คัดเหลือ 30 candidates"]
    C --> D
    D --> E{"USE_RERANK=True?"}
    E -->|ใช่| F["Cross-Encoder Reranker<br/>30 candidates → Top 15"]
    E -->|ไม่ใช่| G["Return fused results<br/>(Top 15)"]
    F --> H["Candidate Documents<br/>ส่งต่อ H2L scoring"]
    G --> H
```

คำบรรยายภาพ: ภาพที่ 3.7 แสดงกระบวนการค้นคืนเอกสารของระบบ โดยใช้การค้นคืนเชิงเวกเตอร์และการค้นคืนเชิงคำศัพท์ควบคู่กัน แล้วผสานผลลัพธ์ด้วย RRF ก่อนจัดอันดับใหม่ด้วย reranker ค่าเริ่มต้นที่แสดงในภาพมาจาก `config.py` และการเรียกใช้งานจริงใน `retrieval_engine.py` จุดสำคัญคือ `25/30` เป็นขนาด candidate pool ภายในระบบ ส่วนผลหลักของวิทยานิพนธ์ใช้ reporting `top_k=15` ผ่าน protocol การประเมิน

โค้ดอ้างอิงแบบย่อ:

```python
# config.py
TOP_K = 10
BM25_K = 25
FUSION_K = 30
RRF_K = 60
USE_RERANK = True
```

```python
# retrieval_engine.py
dense_hits = self.dense_retriever.search(query, top_k=bm25_k)
bm25_hits = self.lexical_retriever.search(query, top_k=bm25_k)
fused_hits = _rrf_fusion(dense_hits, bm25_hits, k=fusion_k, rrf_k=self.config.RRF_K)
```

ฟังก์ชันย่อของการผสานอันดับด้วย Reciprocal Rank Fusion สามารถสรุปได้ดังนี้

```python
def rrf_fusion(dense_hits, bm25_hits, rrf_k=60):
    scores = {}

    for ranked_list in [dense_hits, bm25_hits]:
        for rank, hit in enumerate(ranked_list, start=1):
            doc_id = hit[0] if isinstance(hit, tuple) else hit
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (rrf_k + rank)

    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
```

โค้ดย่อข้างต้นแสดงหลักการสำคัญของ RRF คือเอกสารที่ปรากฏในอันดับต้น ๆ ของ retriever หลายตัวจะได้คะแนนสะสมสูงกว่าเอกสารที่ปรากฏเฉพาะในอันดับท้าย ๆ ของ retriever ตัวใดตัวหนึ่ง วิธีนี้ช่วยรวมข้อดีของ dense retrieval ซึ่งจับความหมายได้ดี และ BM25 ซึ่งจับคำสำคัญเฉพาะได้ดี โดยไม่ต้องทำ normalization คะแนน similarity ระหว่างโมเดลต่างชนิดกันโดยตรง

## 3.9 กรอบการให้คะแนน H2L

H2L scoring framework ทำหน้าที่ปรับคะแนนเอกสารที่ได้จาก retrieval pipeline โดยคำนึงถึง problem profile ของกรณีศึกษา ระบบไม่ได้พิจารณาเฉพาะคะแนน similarity หรือคะแนน rerank แต่รวมปัจจัยจากการตรวจจับปัญหาเข้ามาด้วย ได้แก่ detection confidence, ความสัมพันธ์เชิงความหมายระหว่างเอกสารกับปัญหา, Dirichlet-smoothed severity prior ของปัญหา, ความจำเพาะของปัญหา และ negation gate

ค่าน้ำหนักของ feature ใน implementation ปัจจุบันกำหนดเป็น `detect=0.35`, `semantic=0.30`, `smoothed_prior=0.15`, `specificity=0.10` และ `negation=0.10` รวมเป็น 1.0 ระบบจึงให้น้ำหนักสูงสุดกับความเชื่อมั่นของการตรวจจับปัญหาและความสอดคล้องเชิงความหมายระหว่างปัญหากับเอกสาร

อย่างไรก็ตาม ต้องเน้นว่า **คะแนนสุดท้ายไม่ได้เป็นผลรวมถ่วงน้ำหนักแบบคงที่เพียงชั้นเดียว** น้ำหนักทั้งห้าข้างต้นกำหนดเฉพาะการรวม feature ภายในค่า boost ($\Phi$) เท่านั้น ขณะที่ implementation ของ Bayesian V6 ยังมีตัวปรับอีกสองชั้นครอบอยู่ ได้แก่

1. **Effective alpha ($\alpha_{\text{eff}}$)** ซึ่งควบคุมความแรงของ boost ไม่ได้เป็นค่าคงที่ แต่คำนวณจาก adaptive alpha ที่ขึ้นกับบริบทของ problem set แล้วปรับด้วย severity entropy และ KL concentration penalty ตามสมการ
   $$\alpha_{\text{eff}} = \alpha_{\text{adaptive}} \cdot \left(1 + \delta \cdot H_{\text{severity}}\right) \cdot \left(1 - \kappa \cdot D_{\text{KL}}\right)$$
   โดย $H_{\text{severity}}$ คือเอนโทรปีของ severity prior ซึ่งทำให้เคสที่มีปัญหาหลากหลายระดับความรุนแรงได้ boost แรงขึ้น ส่วน $D_{\text{KL}}$ คือค่าปรับเมื่อ prior กระจุกตัวอยู่ที่ปัญหาเดียวมากเกินไป ค่าคงที่ใน `H2LConfigV3` กำหนดเป็น `ENTROPY_SCALE_DELTA` ($\delta$) `= 0.5` และ `KL_KAPPA` ($\kappa$) `= 0.15` จากนั้น clamp ไม่ให้ต่ำกว่า `0.01`

2. **Bayesian prior $P(\text{rel}\mid\text{profile})$** ซึ่งเข้ามาเป็น**ตัวคูณอีกชั้นหนึ่ง**บนคะแนนสุดท้าย ไม่ได้อยู่ในผลรวมถ่วงน้ำหนัก
   $$S_{\text{final}} = S_{\text{rerank}} \cdot \text{boost}(\alpha_{\text{eff}}, \Phi) \cdot P(\text{rel}\mid\text{profile})$$

ดังนั้นเมื่อกล่าวถึงค่าน้ำหนัก `0.35/0.30/0.15/0.10/0.10` ในบทนี้ จึงหมายถึงน้ำหนักภายในชั้นรวม feature เท่านั้น ผลของ adaptive alpha, severity entropy, KL penalty และ Bayesian prior ถูกแยกวัดผ่าน component ablation ในหัวข้อ 3.12.5 รายละเอียดสมการเต็มดูได้ที่ `h2l/core.py` ฟังก์ชัน `calculate_adaptive_alpha`, `_compute_severity_entropy`, `calculate_kl_concentration_penalty` และ `calculate_bayesian_prior`

**ภาพที่ 3.8 องค์ประกอบของ H2L scoring framework**

```mermaid
flowchart TD
    A["Candidate Document<br/>จาก retrieval/reranker"] --> B["Base Score<br/>S_rerank"]
    C["Detected Problems<br/>confidence, severity, smoothed prior"] --> D["Feature Aggregation"]
    D --> E["Detection Confidence<br/>weight=0.35"]
    D --> F["Semantic Relevance<br/>weight=0.30"]
    D --> G["Smoothed Severity Prior<br/>weight=0.15"]
    D --> H["Specificity / IDF<br/>weight=0.10"]
    D --> I["Negation Gate<br/>weight=0.10"]
    E --> J["H2L Boost"]
    F --> J
    G --> J
    H --> J
    I --> J
    B --> K["Final Score"]
    J --> K
```

คำบรรยายภาพ: ภาพที่ 3.8 แสดงองค์ประกอบของการปรับคะแนนเอกสารด้วย H2L scoring framework โดยนำคะแนน retrieval เดิมมาผสานกับ feature ที่เกิดจาก problem profile น้ำหนักของแต่ละ feature สะท้อนบทบาทขององค์ประกอบนั้นต่อคะแนนสุดท้าย และถูกกำหนดใน `H2LConfigV3`

โค้ดอ้างอิงแบบย่อ:

```python
# H2L_core.py
FEATURE_WEIGHTS = {
    'detect': 0.35,
    'semantic': 0.30,
    'prior': 0.15,
    'specificity': 0.10,
    'negation': 0.10,
}
```

เมื่อนำ feature ทั้งหมดมารวมกัน logic ของการคำนวณคะแนนสุดท้ายสามารถเขียนเป็นฟังก์ชันย่อได้ดังนี้

```python
def h2l_score(rerank_score, problems, document, query):
    priors = calculate_problem_prior(problems)
    alpha_eff = calculate_alpha_eff(problems, priors)
    weighted_sum = 0.0

    for problem in problems:
        features = {
            "detect": calibrated_confidence(problem),
            "semantic": document_problem_similarity(document, problem),
            "prior": priors[problem["code"]],
            "specificity": normalized_idf(problem),
            "negation": polarity_gate(problem, query),
        }

        phi = weighted_feature_sum(features)
        weighted_sum += co_occurrence_weight(problem, problems) * phi

    mean_phi = weighted_sum / max(len(problems), 1)
    boost = exp(alpha_eff * mean_phi)
    return rerank_score * boost * bayesian_prior(problems, priors)
```

ฟังก์ชันย่อนี้สอดคล้องกับสมการหลักของระบบ:

```text
S_final = S_rerank × exp(α_eff × mean(w_i × Φ_i)) × P(rel | profile)
```

โดย `S_rerank` คือคะแนนตั้งต้นจาก retrieval/reranker, `Φ_i` คือ feature รวมของปัญหาแต่ละรหัส (รวมถึง `smoothed_prior` 15%), `w_i` คือค่าน้ำหนักจาก co-occurrence ระหว่างปัญหา, `α_eff` คือค่าน้ำหนัก H2L ที่ปรับตามบริบทของเคส และ `P(rel | profile)` คือ Bayesian prior ที่เป็นตัวคูณแยกต่างหาก ซึ่งคำนวณจาก problem profile ของเคสนั้น

### 3.9.1 การวิเคราะห์บริบทแฝงและมิติความหมายเชิงเวลาด้วย LLM

นอกเหนือจากการจับคู่คำสำคัญและการตรวจสอบบริบทเชิงวากยสัมพันธ์แล้ว ระบบ H2L ยังใช้ความสามารถของ LLM ในการวิเคราะห์**บริบทแฝง (latent context)** และ**มิติความหมายเชิงเวลา (temporal dimension)** ที่ไม่สามารถจับได้จากกฎเชิงโครงสร้างเพียงอย่างเดียว กลไกนี้ทำงานในชั้น L2 และส่วนการประมวลผลล่วงหน้าของ H2L scoring โดยพิจารณาความหมายแฝงจาก 3 มิติหลัก ได้แก่ **บริบทเชิงเวลา (Temporal Context)**, **ความสมมุติและการปฏิเสธ (Hypothetical & Negation)** และ **ความรุนแรงแฝง (Implicit Severity)**

#### i. บริบทเชิงเวลา (Temporal Context)

ลำดับการปรากฏของคำสำคัญในข้อความกรณีศึกษามีผลต่อการตีความเชิงสาเหตุและความสำคัญของปัญหา LLM สามารถวิเคราะห์ว่าเหตุการณ์ใดเกิดก่อน-หลัง และเหตุการณ์ใดเป็นสาเหตุหรือผลที่ตามมา ซึ่งช่วยให้ระบบสามารถแยกแยะ**ปัญหาหลัก (primary problem)** ออกจาก**ผลที่ตามมา (secondary outcome)** ได้

**ตัวอย่างที่ 1:**
- ประโยค: "สามีดื่มเหล้ามาก → ทุบตีภริยา"
  → ลำดับนี้บ่งชี้ว่า **การดื่มเหล้าเป็นสาเหตุ** นำไปสู่ความรุนแรง
  → ระบบตรวจจับ: `Z72.1` (ปัญหาการดื่มเหล้า) เป็นปัญหาหลัก + `0102` (การใช้ความรุนแรงระหว่างคู่สมรส) เป็นผลที่ตามมา

**ตัวอย่างที่ 2:**
- ประโยค: "สามีทุบตีภริยา → ดื่มเหล้าหนีปัญหา"
  → ลำดับนี้บ่งชี้ว่า **การดื่มเหล้าเป็นผลที่ตามมา** จากความรุนแรง
  → ระบบตรวจจับ: `0102` (ความรุนแรงในครอบครัว) เป็นปัญหาหลัก + `Z72.1` เป็นกลไกหลบหนี (coping mechanism)

การวิเคราะห์เชิงเวลานี้ช่วยให้ระบบจัดลำดับความสำคัญของปัญหาและเชื่อมโยงความสัมพันธ์เชิงสาเหตุได้ถูกต้องยิ่งขึ้น

#### ii. ความสมมุติและการปฏิเสธ (Hypothetical & Negation)

ระบบต้องสามารถแยกระหว่าง**ข้อความยืนยัน (assertion)** กับ**ข้อความปฏิเสธ (negation)** เพราะการปรากฏของคำสำคัญไม่ได้หมายความว่าปัญหานั้นเกิดขึ้นจริงเสมอไป LLM ใน L2 จะตรวจสอบว่า keyword ที่พบอยู่ในบริบทการยืนยันหรือการปฏิเสธ

**ตัวอย่างที่ 3:**
- ประโยค: "**ลูกมีปัญหา**ทำร้ายร่างกาย"
  → การปรากฏอยู่ในโหมด **assertion** (ยืนยันว่าเกิดขึ้นจริง)
  → ระบบตรวจจับ: `0201` (ปัญหาพฤติกรรมไม่เหมาะสม พ่อ/แม่/ลูก) + `T74.1` (การถูกทำร้าย) confidence สูง

**ตัวอย่างที่ 4:**
- ประโยค: "**ลูก<u>ไม่มี</u>ปัญหา**ทำร้ายร่างกาย"
  → การปรากฏอยู่ในโหมด **negation** (ปฏิเสธการเกิด)
  → ระบบ **ปฏิเสธการตรวจจับ** หรือ **ลด confidence** ลงอย่างมาก (gate_neg ≈ 0.40)

**ตัวอย่างที่ 5 (Hardship Exception):**
- ประโยค: "ครอบครัว**ไม่มีเงิน** ไม่มีที่พักอาศัย"
  → แม้มีคำว่า "**ไม่**" แต่เป็น **hardship statement** ไม่ใช่การปฏิเสธปัญหา
  → ระบบตรวจจับ: `1001` (ไม่มีรายได้/รายได้ไม่เพียงพอ) + `0801` (ไม่มีที่อยู่อาศัย/เร่ร่อน) confidence ปกติ

กลไกนี้เชื่อมโยงโดยตรงกับ **Contextual Polarity Gates** ที่อธิบายในหัวข้อ §3.10 โดยเฉพาะ `G_neg` ซึ่งใช้หน้าต่างย้อนหลัง 30 ตัวอักษรก่อนหน้า candidate term ตรวจจับคำปฏิเสธ

#### iii. ความรุนแรงแฝง (Implicit Severity)

LLM สามารถประมาณความรุนแรงของเหตุการณ์จาก**คำขยายหรือคำบรรยายความถี่** ที่แฝงอยู่ในข้อความ แม้ว่ารหัสปัญหาเดียวกันจะถูกตรวจพบ แต่บริบทที่แสดงความรุนแรงสูงกว่าจะได้รับ confidence ที่สูงขึ้น

**ตัวอย่างที่ 6:**
- ประโยค: "สามีทุบตี**มาก** ภริยาได้รับบาดเจ็บ**รุนแรงมาก** **ทุกวัน**"
  → บ่งชี้ความรุนแรงสูง (frequency: "ทุกวัน", intensity: "มาก", "รุนแรงมาก")
  → ระบบเพิ่ม confidence และ severity score สูงกว่าปกติ

**ตัวอย่างที่ 7:**
- ประโยค: "สามีทุบตี**บางครั้ง** แต่**เล็กน้อย**"
  → บ่งชี้ความรุนแรงต่ำ (frequency: "บางครั้ง", intensity: "เล็กน้อย")
  → ระบบคง detection แต่ลด confidence หรือปรับ severity ต่ำกว่า

คำแสดงความรุนแรงแฝงที่ระบบตรวจจับได้แก่:
- **ความถี่สูง:** "ทุกวัน", "ตลอดเวลา", "หลายครั้ง", "เป็นประจำ", "ต่อเนื่อง"
- **ความเข้มข้นสูง:** "มาก", "หนัก", "รุนแรงมาก", "ทารุณ", "หนักหนา"
- **ความถี่ต่ำ:** "บางครั้ง", "เป็นครั้งคราว", "นาน ๆ ครั้ง"
- **ความเข้มข้นต่ำ:** "เล็กน้อย", "ไม่มาก", "เบา"

กลไก implicit severity ถูกใช้ใน 2 ระดับ:
1. **ใน L1:** เป็นส่วนหนึ่งของ `repetition_score` ในสูตร confidence (`min(0.06, max(0, occurrences - n_unique) × 0.03)`)
2. **ใน L2:** LLM วิเคราะห์ severity modifiers เพื่อปรับ confidence ของ implicit problems ที่เสนอเพิ่ม

#### บทบาทของ LLM ในการระบุปัญหาแฝง (Implicit Problem Detection)

นอกเหนือจากการวิเคราะห์บริบทแฝงแล้ว ในขั้นตอน L2 ยังใช้ความสามารถของ LLM ในการระบุ**ปัญหาแฝง (implicit problem)** ที่ผู้บันทึกกรณีศึกษา**ไม่ได้ระบุชื่อปัญหาโดยตรง** แต่สามารถสรุปได้จากพฤติกรรมหรือสถานการณ์ที่บรรยาย

**ตัวอย่างที่ 8:**
- ประโยค: "สามี**ไม่ส่งเงินค่าเลี้ยงดู** บ้านไม่มีรายได้ ต้องกู้นอกระบบ"
  → L1 อาจตรวจจับเฉพาะ `0104` (ไม่รับผิดชอบครอบครัว) จาก keyword "ไม่ส่งเงิน"
  → **L2 สรุปเพิ่ม** 2 ปัญหาแฝง:
    1. `1001` (ไม่มีรายได้/รายได้ไม่เพียงพอ) — อนุมานจาก "บ้านไม่มีรายได้"
    2. `1002` (มีหนี้สิน) — อนุมานจาก "ต้องกู้นอกระบบ"

**ตัวอย่างที่ 9:**
- ประโยค: "ผู้ป่วยเงียบขรึม ไม่พูดกับใคร นอนไม่หลับ ไม่อยากทำอะไร"
  → L1 อาจพบ keyword กระจัดกระจายแต่ไม่ครบเพื่อยืนยันรหัสใดรหัสหนึ่ง
  → **L2 สรุปเพิ่ม:** `F32.0` (Depression) หรือ `Z63.4` (การขาดการสนับสนุนทางสังคม) โดยอนุมานจากกลุ่มอาการ

#### เกณฑ์การรับปัญหาแฝงจาก L2

เพื่อควบคุมคุณภาพของ implicit problems ที่ L2 เสนอเพิ่ม ระบบกำหนดเงื่อนไขดังนี้:

1. **Taxonomy anchor requirement:** ปัญหาแฝงต้องมี**คำสำคัญหรือบริบทอ้างอิงได้**อยู่ในข้อความจริง — ห้าม hallucinate รหัสที่ไม่มีหลักฐานในข้อความ
2. **Default confidence:** implicit problems เริ่มต้นที่ `confidence=0.75` (สูงกว่า L1 กำกวม `0.336` แต่ต่ำกว่า L1 ชัดเจน `0.72-0.95`)
3. **Default severity:** ถ้าไม่ระบุจะใช้ `severity=3` (ระดับกลาง)
4. **Detection level:** ทุกรหัสจาก L2 จะถูกติดป้ายว่า `detection_level="L2"` เพื่อแยกจาก L1

โค้ดอ้างอิงแบบย่อ:

```python
# H2LDetector.py — implicit problem handling
if code and code not in l1_codes:
    confidence = float(p.get("confidence", 0.75))
    severity = int(p.get("severity", 3))
    detection_level = "L2"
    # ต้องมี taxonomy anchor ในข้อความจริง
    if has_taxonomy_anchor(code, case_text):
        implicit_problems.append({
            "code": code,
            "confidence": confidence,
            "severity": severity,
            "detection_level": detection_level
        })
```

#### สรุปความเชื่อมโยงกับสถาปัตยกรรมหลัก

การวิเคราะห์บริบทแฝงและมิติความหมายเชิงเวลาเป็น**กลไกสนับสนุน (supporting mechanism)** ที่ทำให้ H2L มีความแข็งแกร่งในการตีความข้อความซับซ้อน โดยเชื่อมโยงกับส่วนอื่นดังนี้:

- **L1 Detection (§3.6):** ใช้กฎเชิงโครงสร้างตรวจจับปัญหาหลัก + วิเคราะห์ `repetition_score` จาก frequency modifiers
- **L2 Validation (§3.7):** ใช้ LLM วิเคราะห์ temporal context, hypothetical/negation และเสนอ implicit problems
- **H2L Scoring (§3.9):** รับ problem profile จาก L1+L2 มาปรับคะแนนเอกสาร
- **Contextual Polarity Gates (§3.10):** ใช้ `G_neg`, `G_len`, `G_sub` ควบคุมผลบวกลวงจากบริบทปฏิเสธและข้อความสั้น

## 3.10 Contextual Polarity Gates

Contextual Polarity Gates ถูกออกแบบเพื่อควบคุมผลบวกลวงที่เกิดจากบริบทของประโยค โดยเฉพาะกรณีที่มีคำปฏิเสธ ข้อความสั้นเกินไป หรือข้อความกล่าวถึงปัญหาของบุคคลอื่นแทนผู้รับบริการเอง

**ข้อควรระวังเชิงระเบียบวิธี:** คำว่า "polarity gate" ในระบบนี้หมายถึงกลไก **2 ตัวที่แยกจากกัน** ทำงานคนละตำแหน่งในกระบวนการ และมีผลลัพธ์คนละชนิด ผู้อ่านไม่ควรเข้าใจว่าค่าสัมประสิทธิ์ทุกค่ามาจาก gate เดียวกัน ความแตกต่างสรุปได้ตามตารางที่ 3.5

**ตารางที่ 3.5 การเปรียบเทียบกลไก polarity สองตำแหน่งในระบบ**

| ประเด็น | Candidate Confidence Gate | Sentence Polarity Factor |
|---|---|---|
| ตำแหน่งใน pipeline | หลัง L1/L2 ก่อนสรุป problem set | ภายใน H2L document scoring |
| สิ่งที่ถูกปรับ | `confidence` ของรหัสปัญหา | คะแนนความเกี่ยวข้องของ**เอกสาร** |
| สัญลักษณ์ | $G_{\text{cand}}$ | $G_{\text{polarity}}$ |
| ลักษณะการทำงาน | deterministic — ถ้าตรวจพบว่าถูกปฏิเสธ จะย้ายรหัสนั้นไปยัง `filtered_out` | ต่อเนื่อง — เป็นตัวคูณลดคะแนน ไม่ตัดเอกสารทิ้ง |
| ผลต่อ H2L score | ทางอ้อม (เปลี่ยน problem profile ที่ป้อนเข้า scoring) | ทางตรง (เป็น feature `negation` น้ำหนัก `0.10`) |
| ตำแหน่งในโค้ด | `api/main.py` ฟังก์ชัน `_apply_polarity_gate` | `h2l/core.py` ฟังก์ชัน `calculate_sentence_polarity` |

**1) Candidate Confidence Gate ($G_{\text{cand}}$)** ทำหน้าที่ปรับความเชื่อมั่นของรหัสปัญหาแต่ละตัวโดยตรง

$$c_{\text{after}} = c_{\text{before}} \times G_{\text{cand}}$$

โดยระบบบันทึกค่า `confidence_before_polarity` และ `confidence_after_polarity` ไว้คู่กันเสมอเพื่อการตรวจสอบย้อนกลับ และหากรหัสใดถูกตัดสินว่าอยู่ในบริบทปฏิเสธ (`polarity_negated=True`) รหัสนั้นจะถูกย้ายออกจาก problem set ไปยังรายการ `filtered_out` พร้อมเหตุผลใน `validation_notes` กลไกนี้จึงเป็นการตัดสินแบบ discrete ที่เปลี่ยน**องค์ประกอบของ problem set**

**2) Sentence Polarity Factor ($G_{\text{polarity}}$)** เป็นกลไกแบบ lightweight ที่ใช้ในชั้นให้คะแนนเอกสาร ประกอบด้วย 3 ส่วนคูณกัน

$$G_{\text{polarity}} = G_{\text{neg}} \times G_{\text{len}} \times G_{\text{sub}}$$

กลไกนี้ไม่ตัดรหัสหรือเอกสารใดทิ้ง แต่ลดคะแนนตามระดับความเสี่ยงที่จะตีความผิด รายละเอียดของแต่ละ gate อธิบายในหัวข้อ 3.10.1 และ 3.10.2 ต่อไปนี้

### 3.10.1 กลไกตรวจจับคำปฏิเสธแบบปรับตามความยาวและขอบเขตอนุประโยค (Adaptive Window & Clause-Boundary Segmentation: $G_{\text{neg}}$)

`G_neg` ตรวจจับคำปฏิเสธ (Negation Markers) เช่น `ไม่ได้`, `ไม่มี`, `ไม่เคย`, `ไม่ใช่`, `ปฏิเสธ` ที่อยู่ด้านหน้าคำสำคัญของปัญหา (Candidate Term) โดยระบบพัฒนาขึ้นด้วย 2 กลไกสำคัญ:

1. **หน้าต่างย้อนหลังแบบปรับขนาดตามความยาวข้อความ (Hybrid Adaptive Look-Back Window):**
   $$W(q) = \text{clamp}\Big(W_{\min}, \, \lfloor |q| \times r \rfloor, \, W_{\max}\Big)$$
   โดยมี 2 รูปแบบการทำงานหลัก (Operational Profiles):
   * **Balanced Profile (Default / F1-Optimized):** กำหนด $W_{\min} = 20$, $r = 15\%$, $W_{\max} = 32$ ตัวอักษร ออกแบบเพื่อเพิ่ม Precision และค่า F1-Score สูงสุด พร้อมลดอัตราการแจ้งเตือนลวง (False Alarm)
   * **High-Safety Profile (Recall-Optimized):** กำหนด $W_{\min} = 25$, $r = 15\%$, $W_{\max} = 35$ ตัวอักษร ออกแบบสำหรับกรณีศึกษาที่มีความอ่อนไหวสูงเป็นพิเศษเพื่อเก็บการปฏิเสธให้ครอบคลุมสูงสุด (NDR = 72.22%)

2. **การตัดขอบเขตอนุประโยคเพื่อป้องกันการรั่วไหลของคำปฏิเสธ (Conjunction-Aware Clause-Boundary Segmentation):**
   ในประโยคประสม (Compound/Mixed Sentences) ที่มีทั้งส่วนปฏิเสธปัญหาและส่วนปัญหาจริง เช่น *"เด็กไม่ได้เล่นยาเสพติด แต่ปัญหาแท้จริงคือพ่อแม่หาเงินค่าเทอมไม่พอ"* ระบบจะตรวจจับคำเชื่อมอนุประโยค (`CONJUNCTION_MARKERS` เช่น `แต่`, `ทว่า`, `ปัญหาคือ`, `ปัญหาแท้จริงคือ`, `อย่างไรก็ตาม`, `\n`) ที่อยู่ระหว่างหน้าต่างย้อนหลังและตัดขอบเขตหน้าต่าง ($W_{\text{effective}}$) ให้หยุดอยู่ที่จุดสิ้นสุดของคำเชื่อม ทำให้คำปฏิเสธจากอนุประโยคก่อนหน้าไม่สามารถรั่วไหลข้ามมารบกวนปัญหาจริงในอนุประโยคหลังได้

เมื่อตรวจพบคำปฏิเสธในหน้าต่างที่ผ่านการตัดขอบเขตแล้ว คะแนน $G_{\text{neg}}$ จะถูกลดลงตามสูตร:

$$G_{\text{neg}} = \max\left(0.1, \, 1.0 - \lambda_{\text{neg}} \times \frac{\text{neg\_score}}{\text{matched\_terms}}\right) \quad (\lambda_{\text{neg}} = 0.6)$$

3. **พจนานุกรมข้อยกเว้นอารมณ์และอาการทางคลินิกแบบตรึงตำแหน่ง (Anchored Tone & Clinical Symptom Exceptions):**
   ระบบมีกลไก Bypass การลดคะแนน $G_{\text{neg}}$ สำหรับคำว่า "ไม่..." ที่สะท้อนความเดือดร้อนจริงและอาการทางคลินิก โดยทำการตรวจสอบเฉพาะกลุ่มคำปฏิเสธที่อยู่ติดกับคำเป้าหมายโดยตรง (`window[latest_neg_pos:] + term`) เพื่อป้องกันไม่ให้อาการที่ระบุไว้ก่อนหน้าในประโยคที่ไม่มีเครื่องหมายวรรคตอน (เช่น *"ผู้ป่วยไม่ได้พักผ่อนไม่ได้ซึมเศร้า"*) ล้นข้ามไปกลบการปฏิเสธของปัญหาอื่นในอนุประโยคถัดไป:
   * *กลุ่มภาวะความยากลำบาก:* `ไม่มีเงิน`, `ไม่มีรายได้`, `ไม่มีที่ไป`, `ไม่อยากมีชีวิตอยู่`, `ไม่สบายใจ`
   * *กลุ่มพฤติกรรมไม่ยอมรับการรักษา (Non-compliance):* `ไม่ยอมกินยา`, `ไม่ยอมรักษา`, `ไม่ให้ความร่วมมือ`, `ไม่ไปตามนัด`
   * *กลุ่มข้อจำกัดทางร่างกายและสังคม (Functional Limitations):* `ช่วยเหลือตัวเองไม่ได้`, `พูดไม่ได้`, `ควบคุมไม่ได้`, `ปลดหนี้ไม่ได้`

### 3.10.2 กลไกปรับสมดุลข้อความสั้น ($G_{\text{len}}$) และประธานของปัญหา ($G_{\text{sub}}$)

* `G_len` ใช้สูตรลอการิทึมเพื่อปรับคะแนนของข้อความที่สั้นเกินไป:
  $$G_{\text{len}} = \min\left(1.0, \, \log_{10}\left(\frac{\text{char\_len}}{10.0} + 1.0\right) + 0.5\right)$$
* `G_sub` ลดคะแนนเป็น `0.85` เมื่อปัญหามี `severity >= 3` และพบการกล่าวถึงบุคคลอื่น (`OTHER_SUBJECTS`) โดยไม่พบคำชี้ตัวผู้รับบริการ (`SELF_SUBJECTS`) และลดเป็น `0.70` หากพบว่าเป็นบริบทเล่าข่าว/สื่อ (`REPORTED_MARKERS`)

**ภาพที่ 3.9 Contextual Polarity Gates พร้อมค่าตัวอย่าง**

```mermaid
flowchart LR
    A["Problem Match"] --> B["G_neg<br/>Adaptive Window: clamp(20, 15%, 32)<br/>+ Clause Boundary Truncation<br/>NEG_LAMBDA=0.6<br/>example=0.40"]
    A --> C["G_len<br/>log10((L/10)+1)+0.5<br/>example=0.7041"]
    A --> D["G_sub<br/>severity >= 3<br/>other subject + no self<br/>example=0.85"]
    B --> E["G_polarity<br/>G_neg x G_len x G_sub"]
    C --> E
    D --> E
    E --> F["Adjusted H2L Score"]
```

คำบรรยายภาพ: ภาพที่ 3.9 แสดงกลไก Contextual Polarity Gates ซึ่งทำหน้าที่ลดคะแนนเมื่อพบสัญญาณที่อาจทำให้ระบบตีความผิด ตัวอย่างเช่น ประโยค "ผู้ป่วยไม่ได้ขาดความรู้ เข้าใจโรคดี" ให้ `gate_neg=0.40`, ประโยคสั้น "รุนแรง" ให้ `gate_len=0.7041` และประโยค "น้องสาวถูกสามีทำร้ายร่างกาย" ให้ `gate_sub=0.85` เพราะกล่าวถึงบุคคลอื่นโดยไม่มีคำที่ชี้ว่าเป็นผู้ป่วยเอง

โค้ดอ้างอิงแบบย่อ:

```python
# h2l/core.py (Adaptive Look-Back Window & Clause Boundary Segmentation)
def get_negation_window_size(self, query_text: str = None) -> int:
    if not self.ADAPTIVE_WINDOW_ENABLE or self.ADAPTIVE_WINDOW_MODE == 'fixed' or not query_text:
        return self.NEG_WINDOW_CHARS
    q_len = len(query_text)
    if self.ADAPTIVE_WINDOW_MODE == 'safety':
        min_w, max_w, ratio = 25, 35, 0.15
    else:  # 'balanced'
        min_w, max_w, ratio = 20, 32, 0.15
    return max(min_w, min(max_w, int(q_len * ratio)))

# Clause Boundary Truncation
window_size = config.get_negation_window_size(query_text)
window_start = max(0, idx - window_size)
if config.CLAUSE_BOUNDARY_ENABLE and config.CONJUNCTION_MARKERS:
    preceding_text = query_lower[window_start:idx]
    latest_boundary_end = max([preceding_text.rfind(m) + len(m) for m in config.CONJUNCTION_MARKERS if m in preceding_text] or [-1])
    if latest_boundary_end > 0:
        window_start += latest_boundary_end

window = query_lower[window_start:idx]
gate_neg = max(0.1, min(1.0, 1.0 - config.NEG_LAMBDA * neg_ratio))
```

```python
# h2l/core.py (Length & Subject Gates)
gate_len = min(1.0, math.log10((char_len / 10.0) + 1.0) + 0.5)

if severity >= 3 and not has_self:
    if has_reported:
        gate_sub = 0.70
    elif has_other:
        gate_sub = 0.85
```

**ตารางที่ 3.6 ตัวอย่างค่าที่รันจากฟังก์ชันจริง**

| ข้อความตัวอย่าง | Gate ที่เด่น | ค่าที่ได้ |
|---|---|---:|
| ผู้ป่วยไม่ได้ขาดความรู้ เข้าใจโรคดี | `gate_neg` | 0.40 |
| รุนแรง | `gate_len` | 0.7041 |
| น้องสาวถูกสามีทำร้ายร่างกาย | `gate_sub` | 0.85 |
| ผู้ป่วยเล่าว่าน้องสาวถูกสามีทำร้ายร่างกาย | `gate_total` | 1.00 |

## 3.11 ตัวอย่างผลลัพธ์ L1 ที่ใช้ประกอบการอธิบายภาพ

เพื่อให้การบรรยายในเล่มสามารถเชื่อมโยงตัวเลขกับพฤติกรรมของระบบได้ชัดเจน ผู้วิจัยสามารถยกตัวอย่างผลลัพธ์จากการรัน detector ด้วย `enable_l2=False` เพื่อแสดงพฤติกรรมของ L1 โดยตรง ตัวอย่างเช่น ข้อความ "หญิงถูกสามีทำร้ายร่างกาย มีรอยฟกช้ำตามตัว" ตรวจพบรหัส `0102` และ `T74` ด้วย confidence `0.72` และสถานะ `L1` เพราะบริบทถูกต้อง ส่วนรหัส `0206` ถูกกรองออกด้วย confidence `0.288` เนื่องจากบริบทไม่สอดคล้องและต่ำกว่าเกณฑ์ `0.30`

**ตารางที่ 3.7 ตัวอย่างการทำงานของ L1 จากการรันจริง**

| ข้อความตัวอย่าง | รหัสที่พบ | Confidence | สถานะ |
|---|---|---:|---|
| หญิงถูกสามีทำร้ายร่างกาย มีรอยฟกช้ำตามตัว | `0102` | 0.72 | L1 |
| หญิงถูกสามีทำร้ายร่างกาย มีรอยฟกช้ำตามตัว | `T74` | 0.72 | L1 |
| หญิงถูกสามีทำร้ายร่างกาย มีรอยฟกช้ำตามตัว | `0206` | 0.288 | Filtered Out |
| ผู้ป่วยทำร้ายร่างกายตัวเองและไม่อยากมีชีวิตอยู่ | `X60-X84` | 0.84 | L1-NeedsValidation |
| นักเรียนเขียนเรียงความเรื่องการทำร้ายร่างกายและความรุนแรงในสังคม | `0102` | 0.336 | L1-NeedsValidation |
| นักเรียนเขียนเรียงความเรื่องการทำร้ายร่างกายและความรุนแรงในสังคม | `1106` | 0.72 | L1 |

## 3.12 การประเมินผลระบบ (System Evaluation)

หลังจากระบบได้ประมวลผลครบตั้งแต่การตรวจจับปัญหา การค้นคืนเอกสาร การจัดอันดับใหม่ และการปรับคะแนนด้วย H2L Scoring พร้อม Contextual Polarity Gates แล้ว ขั้นตอนสุดท้ายของกระบวนการวิจัยคือการประเมินผลระบบ (System Evaluation) ขั้นตอนนี้ทำหน้าที่ตรวจสอบเชิงประจักษ์ว่ากลไกที่ออกแบบไว้สามารถเพิ่มคุณภาพการค้นคืนเอกสาร ลดผลบวกลวง และคงความสามารถในการอธิบายผลลัพธ์ได้จริงหรือไม่ โดยขั้นตอนนี้ไม่ได้เป็นส่วนที่เปลี่ยนผลลัพธ์ของเคสใหม่ใน runtime แต่เป็นกระบวนการตรวจสอบและสรุปหลักฐานสำหรับตอบคำถามวิจัยในบทที่ 4

การประเมินผลระบบถูกออกแบบให้ตอบคำถามวิจัยหลัก 2 ข้อโดยตรง ได้แก่ (1) H2L ในฐานะ problem-aware scoring layer ให้ผลด้าน retrieval แตกต่างจาก baseline อย่างไร และ (2) sentence polarity gate ภายในสถาปัตยกรรม H2L ช่วยลด false positive จากประโยคที่ต้องอาศัยการตีความเชิงบริบทได้ในระดับใด ดังนั้นการประเมินจึงแยกออกเป็นหลายมิติ เพื่อไม่ให้ผลขององค์ประกอบหนึ่งถูกกลบด้วยผลรวมของระบบทั้งชุด

หน่วยวิเคราะห์หลักของการประเมินคือ **กรณีศึกษา 1 รายการ** ซึ่งประกอบด้วยข้อความกรณีศึกษา, problem list อ้างอิง, ผลลัพธ์ problem set จากระบบ, เอกสารที่ถูกค้นคืนและจัดอันดับ, รวมถึง trace ของการตัดสินใจระหว่างทาง ในการประเมิน retrieval ระบบใช้ข้อความกรณีศึกษาเป็น query และใช้รายการปัญหาใน ground truth เป็นตัวกำหนด relevance ของเอกสาร ส่วนในการประเมิน polarity gate ระบบใช้ประโยคหรือคู่ประโยคที่มีบริบทเปรียบเทียบกัน เช่น ประโยคยืนยันปัญหา ประโยคปฏิเสธปัญหา และประโยคที่กล่าวถึงบุคคลอื่น เพื่อวัดความสามารถในการลดผลบวกลวงโดยตรง

ตารางต่อไปนี้สรุปกรอบการประเมินผลที่ใช้ในงานวิจัย

| มิติการประเมิน | วัตถุประสงค์ | ตัวชี้วัดหลัก | หลักฐานที่ใช้รายงาน |
|---|---|---|---|
| Problem detection | ตรวจสอบคุณภาพของ L1/L2 ในการสร้าง problem set | Precision, Recall, F1, จำนวน filtered/review status | ผลตรวจจับรายเคสและ regression cases |
| Retrieval ranking | เปรียบเทียบคุณภาพการจัดอันดับเอกสารระหว่าง baseline กับ H2L | nDCG@K, MAP, MRR, Precision@K, Recall@K | evaluation artifacts จาก test split |
| Polarity gate | วัดผลการลด false positive จากบริบทปฏิเสธหรือบริบทผิดประธาน | Accuracy, NDR, FPR, F1 | sentence polarity evaluation |
| Component analysis | แยกผลขององค์ประกอบ H2L แต่ละส่วน | ablation delta, sensitivity trend | ablation และ sensitivity artifacts |
| Human/expert review | ตรวจสอบความเหมาะสมเชิงวิชาชีพและความน่าเชื่อถือในการใช้งานจริง | rating เฉลี่ย, agreement, paired preference | blind expert evaluation packet |

ในระดับ retrieval ระบบใช้ protocol หลักที่กำหนดให้ `problem_source=detected` และ `top_k=15` เป็นค่า headline ของการรายงานผล เนื่องจากเป็นจำนวนเอกสารที่ยังสามารถอ่านตรวจได้จริงและให้พื้นที่แก่ H2L scoring ในการจัดอันดับเอกสารรองรับอย่างเพียงพอ ขณะเดียวกันระบบยังรองรับการวิเคราะห์ความไวด้วย top-k อื่น ได้แก่ 5, 10, 15 และ 20 เพื่อดูว่าพฤติกรรมของระบบคงที่หรือไม่เมื่อเปลี่ยนจำนวนเอกสารที่นำมาพิจารณา ส่วนการเปรียบเทียบ baseline กับ H2L ใช้กลยุทธ์เป็นคู่ (paired strategies) เพื่อให้การเปรียบเทียบเกิดบน retrieval backbone เดียวกัน เช่น `bm25_only` เทียบกับ `h2l-bm25` และ `basic` เทียบกับ `h2l-hybrid`

ในระดับผลวิเคราะห์เคสจริง งานวิจัยนี้ยังประเมินการเปลี่ยนแปลงเชิงพฤติกรรมของ detector ด้วย เช่น การบังคับ code-specific context rules สำหรับรหัสกว้าง, การแยก review status เพื่อสื่อสารผลที่ยังต้องตรวจเอกสาร, การยุบรหัสซ้ำเชิงประเด็น เช่น `0801` กับ `Z59.0`, และการทดสอบ regression สำหรับเคสภาษาจริงที่เคยเกิด false positive/false negative การเก็บข้อมูลระดับนี้ช่วยให้บทอภิปรายแยก "ผล benchmark" ออกจาก "คุณภาพการตัดสินเชิงกรณีศึกษา" ได้ชัดเจนยิ่งขึ้น

โค้ดย่อของ evaluation loop ที่ใช้เชื่อมผล retrieval กับ metric หลักสามารถสรุปได้ดังนี้

```python
for case in test_cases:
    query = case["case_description"]
    expected = case["expected_diagnosis"]["problem_list"]
    relevance_keywords = build_relevance_keywords(expected, taxonomy)

    results = retriever.retrieve(query, top_k_override=15)

    relevance_grades = []
    for result in results:
        grade = judge_relevance(
            result.doc.text,
            relevance_keywords,
            expected
        )
        relevance_grades.append(grade)

    metrics = compute_all_metrics(relevance_grades)
    store_result(case["case_id"], metrics)
```

โค้ดย่อนี้แสดงหลักการประเมินแบบรายเคส โดยใช้ข้อความกรณีศึกษาเป็น query ใช้ problem list ใน ground truth เป็นคำตอบอ้างอิง ค้นคืนเอกสารด้วย protocol เดียวกัน และแปลงผลลัพธ์ที่จัดอันดับแล้วเป็น `relevance_grades` ก่อนคำนวณตัวชี้วัด เช่น nDCG@5, MAP, MRR และ Precision@K จากนั้นจึงรวมผลทุกเคสเป็นค่าเฉลี่ยและส่วนเบี่ยงเบนมาตรฐานสำหรับรายงานในบทที่ 4

เพื่อป้องกันการปะปนระหว่างผลการทดลองจริงกับข้อมูลสาธิต ผู้วิจัยได้กำหนด research-integrity guardrails ในระดับโค้ด โดยปิดการสร้างข้อมูลจำลองและผลสถิติสังเคราะห์เป็นค่าเริ่มต้น (`ALLOW_DEMO_DATA=false`, `ALLOW_SYNTHETIC_STATS=false`) รวมทั้งป้องกันการสร้างดัชนีค้นคืนจากชุด ground truth โดยไม่ตั้งใจ (`ALLOW_GROUND_TRUTH_INDEX=false`) ดังนั้นการแสดงผลเชิงภาพหรือการวิเคราะห์สถิติที่ไม่มีข้อมูลจริงรองรับจะต้องแสดงสถานะว่า “ข้อมูลจริงไม่เพียงพอ” แทนการสร้างคะแนนจำลองอัตโนมัติ หากต้องใช้ข้อมูลสาธิตเพื่ออธิบายส่วนติดต่อผู้ใช้ จะต้องเปิดโหมด demo โดยตรงและติดป้ายกำกับว่าไม่ใช่ผลเชิงประจักษ์ ส่วนการสร้าง index จาก `expanded_ground_truth.json` จะถูกจำกัดให้เป็น evaluation-only corpus และต้องแยกจาก production document index เพื่อป้องกัน label leakage จากฟิลด์เฉลย เช่น `expected_diagnosis`, `problem_codes` และ `relevant_keywords`

### 3.12.1 การสร้างชุดข้อมูลอ้างอิง

เนื่องจากยังไม่มีชุดข้อมูลสาธารณะที่ครอบคลุมบริบทงานสังคมสงเคราะห์ทางการแพทย์ภาษาไทยโดยเฉพาะ ผู้วิจัยจึงจัดทำชุดข้อมูลอ้างอิงในไฟล์ `expanded_ground_truth.json` ฉบับปัจจุบันมีทั้งหมด 225 เคส แบ่งเป็นเคสอ้างอิงที่ไม่ผ่านการขยายข้อมูล 105 เคส และเคสที่สร้างหรือดัดแปลงเพิ่มเติม 120 เคส เคสอ้างอิงประกอบด้วยเคสหลัก ข้อความสั้น และข้อความสั้นมาก ส่วนเคสที่สร้างหรือดัดแปลง 120 เคสประกอบด้วยการถอดความ (Paraphrase) 44 เคส การเพิ่มระดับความซับซ้อน (Complexity Escalation) 10 เคส การลดระดับความซับซ้อน (Complexity Reduction) 10 เคส เคสท้าทายระบบ (Adversarial Cases) 20 เคส และชุดเปรียบเทียบเชิงขั้วความหมาย (Polarity Pairs) 18 คู่หรือ 36 เคส

Adversarial Cases คือกรณีที่จงใจใส่คำซึ่งอาจกระตุ้นรหัสผิด แต่บริบทระบุว่าคำนั้นไม่ใช่ปัญหาปัจจุบันของผู้รับบริการ เช่น เป็นคำถามในแบบคัดกรอง เหตุการณ์ในอดีต ข่าวหรือเอกสาร ตัวอย่างในสื่อ ปัญหาของบุคคลอื่น หรือข้อความปฏิเสธ แต่ละเคสกำหนด `false_trigger_code` สำหรับรหัสที่ระบบไม่ควรสรุป และกำหนด expected problem codes จากปัญหาที่มีหลักฐานและเป็นเหตุให้ขอความช่วยเหลือจริง ตัวอย่างเช่น แบบคัดกรองที่ถามเรื่องการฆ่าตัวตายแต่ผู้รับบริการปฏิเสธและมาขอความช่วยเหลือเพราะตกงาน ต้องคาดหวังรหัส `1201` แทน `X60-X84`; มารดาพาบุตรที่ใช้ยาเสพติดมารักษาแต่ตนเองมีภาระดูแล ต้องคาดหวัง `0702` แทน `1602`; และผู้รับบริการอ่านข่าวคดีข่มขืนในฐานะพยานแต่ขอคำปรึกษาเรื่องข้อพิพาทสัญญาเช่าบ้าน ต้องคาดหวัง `1301` แทน `0601` รายการครบ 20 เคสจัดเก็บใน `evaluation_results/adversarial_cases_catalog.md`

### 3.12.2 การแบ่งข้อมูลแบบป้องกัน split leakage

เพื่อยกระดับความน่าเชื่อถือของผลการประเมิน ผู้วิจัยปรับการแบ่งข้อมูลจากการสุ่มรายเคสทั่วไปเป็น **family-level split** กล่าวคือ เคสต้นฉบับและเคสที่ดัดแปลงจากต้นฉบับเดียวกัน เช่น paraphrase และ complexity escalation/reduction จะถูกจัดอยู่ใน split เดียวกัน เพื่อป้องกันไม่ให้ข้อความที่มีเนื้อหาเกือบเหมือนกันหลุดไปอยู่ทั้ง train และ test ซึ่งจะทำให้ผลประเมินสูงเกินจริง การแบ่งส่วนหลักใช้สัดส่วนเป้าหมาย 70:30 และ seed เท่ากับ 42 จากนั้นกำหนด polarity pairs 36 เคสและ Adversarial Cases 20 เคสให้อยู่ในชุดทดสอบเพื่อใช้เป็น stress-test slice แยกต่างหาก จึงได้ชุดข้อมูลปัจจุบันเป็น train 125 เคสและ test 100 เคส สัดส่วนสุดท้ายจึงต่างจาก 70:30 เพราะมีการตรึง stress-test ไว้ใน test โดยเจตนา

หลังการแบ่งข้อมูล ระบบรัน `scripts/ground_truth_audit.py` เพื่อตรวจเคสที่ไม่มี split, case family ที่ปรากฏข้าม train/test, ข้อความซ้ำแบบตรงตัว และ near-duplicate ระหว่าง train/test ที่ threshold 0.90 ผล audit ของชุด 225 เคสไม่พบ family leakage ข้อความซ้ำแบบตรงตัว หรือ near-duplicate ข้ามชุด ผลการทดลองฉบับสุดท้ายในบทที่ 4 ใช้ชุดนี้เพียงชุดเดียว โดยรายงานผลบน test split 100 เคส และแยกผลของ Adversarial Cases 20 เคสเป็น stress-test slice เพิ่มเติม

### 3.12.3 Protocol การเปรียบเทียบ baseline กับ H2L

การประเมิน retrieval ใช้ protocol เดียวกันทุกกลยุทธ์ ได้แก่ `problem_source=detected`, `top_k=15` และชุด test split เดียวกันจำนวน 100 เคส กลยุทธ์ที่นำมาเปรียบเทียบแบ่งเป็น 4 baseline และ 4 H2L-enhanced counterpart ดังนี้

| Baseline | H2L counterpart | ความหมายของคู่เปรียบเทียบ |
|---|---|---|
| `bm25_only` | `h2l-bm25` | ทดสอบผลของ H2L บน sparse lexical backbone |
| `naive_rag` | `h2l-naive_rag` | ทดสอบผลของ H2L บน dense/naive RAG backbone |
| `hyde` | `h2l-hyde` | ทดสอบผลของ H2L เมื่อ backbone ใช้ hypothetical expansion |
| `basic` | `h2l-hybrid` | ทดสอบระบบเต็มบน hybrid retrieval backbone |

ตัวชี้วัดการจัดอันดับที่รายงานประกอบด้วย MAP, MRR, nDCG@5 และ nDCG@10 ผลหลักใช้ค่า per-case runtime จาก matrix จำนวน 100 กรณีและ 1 รอบต่อกรณี (`repeats=1`) แล้วเปรียบเทียบ H2L-hybrid กับอีก 7 กลยุทธ์ด้วย two-sided Wilcoxon signed-rank test จากนั้นปรับค่า p ด้วยวิธี Holm แยกเป็นสี่ครอบครัวตาม metric ได้แก่ nDCG@5, nDCG@10, MAP และ MRR ครอบครัวละ 7 คู่ การตีความผลหลักยึด nDCG@5 และ nDCG@10 และใช้ผลต่างเชิงปฏิบัติ (`absolute delta < 0.01`) เพื่อแยกกรณีที่ค่าต่างกันเพียงเล็กน้อย

matrix ดังกล่าวเป็น frozen experimental artifact ที่สร้างภายใต้ taxonomy SHA-256 `4082c225399d...` ขณะที่ runtime ปัจจุบันใช้ taxonomy `00be6391f15f...` ระบบจึงแสดงผลชุดนี้เป็น versioned evidence และไม่ถือว่าเป็น benchmark ปัจจุบันจนกว่าจะรัน matrix ใหม่ ผลการทดลองยังตรวจสอบสถิติซ้ำจาก per-case values ได้ แต่ห้ามนำไปอ้างว่าเป็นผลของ taxonomy รุ่นปัจจุบัน

### 3.12.4 Blind expert evaluation

เพื่อปิดช่องว่างระหว่าง relevance judgment จาก ground truth เชิงรหัสกับความเหมาะสมเชิงวิชาชีพ ระบบได้เพิ่มกระบวนการ **blind expert evaluation** โดยสุ่มเคสจาก artifact ผล evaluation จริง และซ่อนชื่อระบบก่อนส่งให้ผู้เชี่ยวชาญประเมิน แต่ละรายการในแบบฟอร์มประกอบด้วย case text, blinded system label, ranked evidence และช่องให้คะแนนความเกี่ยวข้อง ความครบถ้วน ความปลอดภัย และความเหมาะสมต่อการใช้งานเชิงสังคมสงเคราะห์

ไฟล์สำหรับแจกผู้ประเมินอยู่ใน `human_evaluation/blind_packet_latest/evaluation_form.csv` ส่วนไฟล์ mapping ระหว่าง label ลับกับชื่อระบบจริงอยู่ใน `blind_mapping.hidden.json` และต้องเก็บแยกจากผู้ประเมินจนกว่าจะวิเคราะห์ผลเสร็จ การวิเคราะห์รายงานทั้งคะแนนเฉลี่ย, inter-rater agreement และผลเปรียบเทียบแบบ paired ระหว่างระบบ เพื่อให้ข้อสรุปไม่พึ่งตัวชี้วัด retrieval เพียงอย่างเดียว

### 3.12.5 V6 component ablation

การทำ ablation ของ H2L V6 ถูกออกแบบเพื่อแยกบทบาทขององค์ประกอบย่อย เช่น adaptive alpha, Bayesian prior, IDF specificity, margin activation, KL penalty, negation gate และ product-feature mode โดยใช้การรัน retrieval pipeline จริง ไม่ใช้ค่าจำลอง การรันทดสอบใช้ fixed candidate pool ต่อเคส แล้ว re-score candidate set เดียวกันด้วย one-component-disabled variants เพื่อลด candidate-set noise และตรวจว่า toggle แต่ละตัวเปลี่ยน live scoring path จริงหรือไม่ โดยผลลัพธ์ของการทดสอบ ablation จะนำไปสรุปและอภิปรายในบทที่ 4

### 3.12.6 เกณฑ์การวิเคราะห์และตีความผลทางสถิติ

เพื่อความรัดกุมในการอภิปรายผลการทดลอง ผู้วิจัยกำหนดเกณฑ์การสรุปผลทางสถิติในการเปรียบเทียบประสิทธิภาพดังนี้

- ระดับ **Supported**: เมื่อระบบนำเสนอให้ผลลัพธ์ดีกว่ากลยุทธ์เปรียบเทียบใน metric นั้น และ Wilcoxon signed-rank test มีค่า p หลังปรับ Holm (`Holm-adjusted p`) น้อยกว่า 0.05
- ระดับ **Trend-only**: เมื่อค่าเฉลี่ยของระบบนำเสนอดีขึ้น แต่ยังไม่พบความแตกต่างอย่างมีนัยสำคัญทางสถิติ
- ระดับ **Practically tied**: เมื่อผลต่างของประสิทธิภาพน้อยกว่า 0.01 หรือมีความแตกต่างในระดับที่ไม่มีนัยสำคัญเชิงปฏิบัติ
- ระดับ **Baseline-supported**: เมื่อ baseline ให้ผลลัพธ์ที่ดีกว่าระบบนำเสนออย่างมีนัยสำคัญ

### 3.12.7 การจัดทำรายงานผลและการตรวจสอบย้อนกลับ

ผลการประเมินทั้งหมดถูกจัดเก็บเป็น artifact แยกตามชนิดของการทดลอง เช่น retrieval evaluation, sentence polarity evaluation, ablation study, sensitivity analysis และ blind expert evaluation เพื่อให้สามารถตรวจสอบย้อนกลับได้ว่าคะแนนในบทที่ 4 มาจากการรันใด ใช้ split ใด ใช้ top-k ใด และใช้ problem source แบบใด การจัดเก็บลักษณะนี้ช่วยให้การรายงานผลมีความโปร่งใสและลดความเสี่ยงจากการเลือกเฉพาะผลที่ดีที่สุดโดยไม่มีหลักฐานรองรับ

ในการนำเสนอผล ผู้วิจัยจะแยก **ผลเชิงประสิทธิภาพ** ออกจาก **ผลเชิงพฤติกรรมของระบบ** กล่าวคือ ตาราง metric เช่น MAP, MRR และ nDCG ใช้ตอบว่าระบบจัดอันดับเอกสารดีขึ้นหรือไม่ ส่วน trace รายเคส, review status, filtered candidates และ polarity effect ใช้อธิบายว่าระบบตัดสินใจอย่างไรและมีข้อจำกัดในบริบทใด การแยกสองส่วนนี้สอดคล้องกับลักษณะงานวิจัยระบบสนับสนุนการตัดสินใจ ซึ่งไม่ควรรายงานเฉพาะคะแนนรวม แต่ต้องแสดงเหตุผลและขอบเขตความน่าเชื่อถือของผลลัพธ์ด้วย

## 3.13 สรุปบท

บทนี้ได้นำเสนอวิธีดำเนินการวิจัยและการออกแบบระบบ H2L ตั้งแต่ภาพรวมสถาปัตยกรรม การเตรียมข้อมูลเอกสาร การออกแบบฐานความรู้รหัสปัญหา กลไกการตรวจจับปัญหาแบบ L1-L2 retrieval pipeline กรอบการให้คะแนนแบบ H2L, Contextual Polarity Gates และขั้นตอนการประเมินผลระบบ โดยแทรกตัวเลข threshold และค่าพารามิเตอร์สำคัญจากโค้ดจริงลงในภาพประกอบและคำบรรยาย เพื่อให้เนื้อหาสามารถตรวจสอบย้อนกลับจาก implementation ได้

ภาพประกอบในบทนี้ใช้เพื่ออธิบาย pipeline ในระดับกระบวนการ โดยใส่เฉพาะค่าที่เป็นจุดตัดสินใจสำคัญ เช่น `0.30` สำหรับการกรอง L1, `0.25` สำหรับ final keep threshold, `0.40` สำหรับการจำกัด confidence เมื่อ L2 ยืนยันแต่บริบท L1 ไม่ถูกต้อง, `0.75` สำหรับ implicit problem default confidence, ค่าของ polarity gates เช่น `30` ตัวอักษร, `0.6`, `0.85` และ protocol การประเมินผล เช่น `top_k=15` สำหรับผลหลัก ส่วนโค้ดอ้างอิงแทรกแบบสั้นหลังภาพ เพื่อให้บทที่ 3 อ่านเป็นวิทยานิพนธ์เชิงระบบและยังคงตรวจสอบจากระบบจริงได้


---

---

---

---

<!-- ==================== บทที่ 4: ผลการศึกษาวิจัย (Results) ==================== -->

# บทที่ 4: ผลการวิจัย

> **สถานะหลักฐาน (ตรวจทาน 5 ธันวาคม 2569; ผลรัน 2–4 ธันวาคม 2569):** เอกสารนี้เป็นบทที่ 4 ฉบับล่าสุดของวิทยานิพนธ์ ผล rerun หลักปรับให้ตรงกับชุดข้อมูลล่าสุดหลัง migrate เคส `ADV_TEMPORAL_ACTOR_001` (`data/expanded_ground_truth.json` 226 เคส, SHA-256 `6fff5a0451a4...`), taxonomy ปัจจุบัน (`data/problem_codes.json` SHA-256 `115882e9d9cf...`), และคลังเอกสาร (`c767a35a7663...`) โดยประกอบด้วยผลรันจริงครบ **12 กลยุทธ์ × 101 เคส (1,212 case-evaluations)** ที่ `top_k = 15` (รวม Control Arm `expand-*`, Top-K Scaling `k = 5/10/15/20`, gold-problem reference, และยืนยัน `generation_integrity = verified_all_generated` 0 fallback), การเปรียบเทียบ L2 8B vs 4B รอบใหม่ (`l2_model_comparison_current.json`), Polarity Gate (`2026-12-04`), RQ1 (`rq1_current` 3 แขน), RQ2–RQ6 (`ablation_current`) และ OAT Sensitivity (`sensitivity_results/`, 4 ธันวาคม 2569)
>
> **ตารางที่ปรับปรุงและสร้างใหม่ครบถ้วน:** ตาราง 4.4 (Polarity), 4.6–4.8 (Retrieval + Control Arms + Doc Scaling + Gold), 4.9–4.10 (L2 Model Comparison), 4.12 (RQ6), 4.13 (RQ1) และ 4.14 (Parameter Sensitivity — เดิมถูกถอนออกเมื่อ ก.ย. 2569 ปัจจุบันรันสร้างใหม่จาก `eval/sensitivity_analysis.py` แล้ว) ตรวจสอบย้อนกลับได้จาก artifacts ใน `evaluation_results/` และ `sensitivity_results/` ทุกตำแหน่ง ส่วนตาราง 4.2 แถว L1 (1)–(2) ยังอ้างอิงผล `l1_variants_evaluation.json` (9 ก.ย. 2569) ซึ่งระบุแหล่งที่มาแยกไว้ชัดเจน
>
> **ตารางที่ยังถูกถอนออก:** ตารางเดิม 4.18–4.21 (พัฒนาการ detector v0–v4 และ McNemar ที่ไม่มีหลักฐานจับคู่รองรับ) รวมทั้งตารางที่ 4.11 (L2 Implicit Discovery — อ้างโมเดล Qwen2.5 ที่ไม่มีในระบบและ 68 เคส) และตารางที่ 4.17 (Adversarial failure examples จากข้อความที่ไม่มีในชุดข้อมูล) ยังคงคำอธิบายการถอนไว้ในตำแหน่งเดิม
>
> **หมายเหตุเชิงความเที่ยงตรงของข้อมูล:** แม้ `ADV_TEMPORAL_ACTOR_001` ได้รับการ migrate แล้ว แต่ยังมี **2 เคสใน test split** (`MENTAL_008` และ `MENTAL_008_PAR_01`) ที่ยังคงรหัส `F91` ให้ Non-Suicidal Self-Injury (ขัดกับ WHO ICD-10 F91 Conduct disorders) รอผู้เชี่ยวชาญ adjudicate และตาราง retrieval ยังอ้างอิง automated corpus qrels (`41b116add167...`) ไม่ใช่ human judgment

บทนี้นำเสนอผลการประเมินระบบ H2L จากการทดลองจริง แบ่งเป็น 4 ส่วนหลัก:
1. **Retrieval Performance** - ค้นหาเอกสารได้ดีขึ้นเท่าไหร่
2. **Safety from Negation** - ปลอดภัยจากคำปฏิเสธหรือไม่
3. **Component Analysis** - แต่ละส่วนมีประโยชน์เท่าไหร่
4. **Human Relevance Judgment** - ผู้เชี่ยวชาญเห็นตรงกันและต่างจาก keyword judge เพียงใด

---

## 4.1 ชุดข้อมูลและกรอบการประเมิน

### 4.1.1 ชุดข้อมูลที่ใช้

**ตารางที่ 4.1: สถิติชุดข้อมูล**

| Split | จำนวนเคส | คำอธิบาย | การใช้งาน |
|:---|---:|:---|:---|
| **Train** | 125 | ปรับ parameters | Development |
| **Test** | 101 | ประเมินผล | Final evaluation |
| **รวม** | 226 | | |

> ชุดทดสอบ 101 เคสมีเคส adversarial 21 เคสรวมอยู่ด้วยแล้ว (ไม่ใช่ split แยก) จำแนกตามความซับซ้อนได้เป็น moderate 42, simple 35, complex 19 และ implicit reasoning 5 เคส
>
> **ที่มา**: [`data/expanded_ground_truth.json`](../data/expanded_ground_truth.json) นับจากฟิลด์ `split`

### 4.1.3 Master Comparative Results (การเปรียบเทียบสถาปัตยกรรมหลัก $n=101$ Test Cases)

**ตารางที่ 4.2: ผลการประเมินเปรียบเทียบสถาปัตยกรรมตรวจจับปัญหาทางสังคมสงเคราะห์บนชุดทดสอบมาตรฐาน ($n = 101$)**

| สถาปัตยกรรม / แบบจำลอง (Architecture) | Macro-P | Macro-R | Macro-F1 | Micro-F1 | Exact Match | Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **(1) L1 Raw Lexical Baseline** *(No Gate, No L2)* | 19.69% | **62.41%** | 25.48% | 19.90% | 4.95% | 1.8 ms |
| **(2) L1 + Context-Gated Engine** *(Deterministic Only)* | **35.81%** | 57.29% | **38.67%** | 25.79% | 21.78% | **1.7 ms** |
| **(3) H2L Full (L1 + Context-Gated + L2 Typhoon2 8B)** | **40.47%** | 48.73% | **42.45%** | 41.29% | **24.75%** | 25,882.5 ms |
| **(4) H2L Full (L1 + Context-Gated + L2 Gemma3 4B)** | 37.43% | 46.67% | 39.74% | **43.60%** | 16.83% | 14,148.0 ms |

> **ที่มาของตัวเลข**: แถว (1) และ (2) จาก [`evaluation_results/l1_variants_evaluation.json`](../evaluation_results/l1_variants_evaluation.json) (รัน 9 ก.ย. 2569 ด้วย `python evaluate_l1_variants.py` บนชุดข้อมูลก่อน migrate `ADV_TEMPORAL_ACTOR_001`); แถว (3) และ (4) ปรับปรุงใหม่จาก [`evaluation_results/model_comparison/l2_model_comparison_current.json`](../evaluation_results/model_comparison/l2_model_comparison_current.json) (รัน 2–3 ธ.ค. 2569, `test_cases = 101`, `GT SHA-256 6fff5a0451a4...`, `taxonomy SHA-256 115882e9d9cf...`) ฟิลด์ `aggregates[model].all_cases` และ `latency_ms.median_l2`
>
> ⚠️ **แก้ไขค่า Exact Match ที่รายงานผิด (9 กันยายน 2569)**: ค่าเดิมของแถว (1) และ (2) คือ **9.9%** และ **22.8%** ซึ่งเป็น **ค่าที่ฮาร์ดโค้ดไว้ในสคริปต์** ([`summarize_thesis_master_results.py`](../summarize_thesis_master_results.py) เขียนค่า `0.099` และ `0.228` ไว้ตรง ๆ) ไม่ได้อ่านจาก artifact ใด เพราะ [`evaluate_l1_variants.py`](../evaluate_l1_variants.py) **ไม่ได้คำนวณ exact match เลย** เมื่อเพิ่มการคำนวณด้วยนิยามเดียวกับที่ใช้ในแถว (3) และ (4) (คือ `fp = 0` และ `fn = 0`) ได้ค่าจริงคือ **4.95% (5 จาก 101 เคส)** และ **21.78% (22 จาก 101 เคส)** — ค่าเดิมของแถว (1) สูงกว่าความจริงประมาณ **สองเท่า**
>
> ค่าที่เหลือทุกตัว (Macro-P, Macro-R, Macro-F1, Micro-F1) ตรวจสอบแล้วว่า**ตรงกับ artifact ทุกตำแหน่งทศนิยม** จึงไม่มีการเปลี่ยนแปลง ค่า Latency ปรับตามการรันใหม่ (1.8 / 1.7 ms) ซึ่งอยู่ในระดับเดียวกับที่รายงานเดิม (2.6 / 1.9 ms) — ค่านี้ขึ้นกับภาระของเครื่องขณะรัน จึงไม่ควรอ่านเป็นค่าที่ทำซ้ำได้แบบตรงตัว
>
> **ข้อควรทราบเรื่องนิยาม Macro-Precision**: เมื่อระบบไม่ตรวจพบปัญหาใดเลยในเคสหนึ่ง ค่า precision ของเคสนั้นไม่มีนิยาม สคริปต์กำหนดให้เป็น 1.0 เมื่อ gold ก็ว่างเช่นกัน ซึ่งเป็นการให้คะแนนเต็มแก่การ "เงียบ" ในเคส true negative หากคำนวณเฉพาะเคสที่ precision มีนิยาม ค่าจะเป็น **18.16%** สำหรับแถว (1) (จาก 93 เคส) และ **32.34%** สำหรับแถว (2) (จาก 84 เคส) ทั้งสองค่าถูกบันทึกไว้ใน artifact ฟิลด์ `macro_precision_defined_only` แล้ว ตัวเลขในตารางใช้นิยามเดิมเพื่อให้เทียบกับแถว (3) และ (4) ที่ใช้นิยามเดียวกันได้

---

### 4.1.4 Gate Engine Ablation Analysis (ผลตรวจนับเชิงประวัติ)

ผลตรวจนับเดิมก่อน rerun เดือนธันวาคม จากผู้สมัครรหัสปัญหา 839 รายการในชุดทดสอบ **Gate Engine สามารถกรองสัญญาณรบกวนออกได้ 305 รายการ (36.35% Filter Rate)**:

| ลำดับ | กลไก Gate (Gating Mechanism) | จำนวนตัดออก (Triggers) | สัดส่วน (%) |
| :---: | :--- | :---: | :---: |
| 1 | **$G_{\text{actor}}$ (Actor-Target & Role Boundary)** | 141 | 46.2% |
| 2 | **$G_{\text{spec}}$ (Taxonomic Specificity & Redundancy)** | 87 | 28.5% |
| 3 | **$G_{\text{neg}}$ (Polarity & Negation)** | 33 | 10.8% |
| 4 | **$G_{\text{temp}}$ (Temporal Past-Resolved)** | 19 | 6.2% |
| 5 | **$G_{\text{other}}$ (Clinical Threshold & Impact)** | 16 | 5.2% |
| 6 | **$G_{\text{coev}}$ (Co-evidence & Suffix Protection)** | 9 | 3.0% |

---

### 4.1.5 Generalization Analysis: Train vs. Test Split (snapshot เดิม)

> ตารางนี้คงผล L1 snapshot เดิมไว้เพื่ออธิบายพัฒนาการ ไม่ใช่การรัน L1 ปัจจุบันคู่กับผล L2 เดือนธันวาคม และไม่ใช้ยืนยันความต่างเชิงสถิติระหว่าง revision

**ตารางที่ 4.2ข: การเปรียบเทียบประสิทธิภาพระหว่างชุดฝึกสอนและชุดทดสอบ (Generalization Verification)**

| แบบจำลอง (Model Setup) | ชุดข้อมูล (Split) | Macro-P | Macro-R | Macro-F1 | False Positives (FPs) | อัตราการลด FP |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **L1 Raw Baseline** | Train ($n=125$) | 23.99% | 44.36% | 27.81% | 1,033 | Baseline |
| **L1 Context-Gated Engine** | Train ($n=125$) | **29.16%** | 40.91% | **30.58%** | **650** | **ลดลง -37.1%** |
| **L1 Raw Baseline** | Test ($n=101$) | 19.69% | 62.41% | 25.48% | 728 | Baseline |
| **L1 Context-Gated Engine** | Test ($n=101$) | **35.81%** | 57.29% | **38.67%** | **440** | **ลดลง -39.6%** |

---

### 4.1.6 การเปรียบเทียบกับวรรณกรรมระดับนานาชาติตามมาตรฐาน IEEE (Benchmarking against International Literature in Extreme Multi-Label Clinical NLP)

ในงานวิจัยระดับนานาชาติกลุ่ม **Extreme Multi-Label Clinical Classification (XMLC)** การรายงานประสิทธิภาพต้องระบุขนาดพื้นที่ป้ายกำกับและการกระจายตัวของรหัสควบคู่กันเสมอ เนื่องจากค่า Macro-F1 ขึ้นกับ long-tail ของรหัสอย่างมาก หัวข้อนี้จึงวางผล **Macro-F1 = 38.67%** และ **Exact Match = 21.78%** ของงานนี้ไว้ในบริบทของวรรณกรรม โดยระบุขอบเขตการเทียบเคียงอย่างชัดเจน 3 ประการ:

1. **ความท้าทายของพื้นที่การทำนาย (Extreme Multi-Label Space):**
   การทำนายปัญหาสังคมครอบคลุม 202 รหัสย่อย โดยชุดทดสอบมีปัญหาซ้อนทับเฉลี่ย 1.89 รหัสต่อเคส (median 2, สูงสุด 5) หากเป็นการสุ่มเดาเซตรหัสให้ตรงทั้งชุด (Random Exact-Match Baseline) ความน่าจะเป็นจะเท่ากับ $1/\binom{202}{2} \approx 4.9\times10^{-5}$ สำหรับเคส 2 รหัส และ $1/\binom{202}{3} \approx 7.4\times10^{-7}$ สำหรับเคส 3 รหัส กล่าวคือต่ำกว่า $0.005\%$

2. **การเปรียบเทียบกับแบบจำลองระดับโลกบนชุดข้อมูลทางการแพทย์ (MIMIC-III ICD Coding Benchmark):**
   เมื่อเทียบเคียงกับวรรณกรรมด้านการทำนายรหัสโรคทางคลินิกจากบันทึกข้อความเสรี (MIMIC-III) ตัวเลข Macro-F1 ที่รายงานไว้จริงบนชุด **MIMIC-III-full** (ทุกรหัส ~8,900 รหัส) และ **MIMIC-III-50** (50 รหัสที่พบบ่อยที่สุด) แตกต่างกันมาก:

   | แบบจำลอง | MIMIC-III-full Macro-F1 | MIMIC-III-full Micro-F1 | MIMIC-III-50 Macro-F1 | MIMIC-III-50 Micro-F1 |
   | :--- | :---: | :---: | :---: | :---: |
   | CAML (Mullenbach et al., 2018) | 8.8% | 53.9% | 53.2% | 61.4% |
   | MultiResCNN (Li & Yu, 2020) | 8.5% | 55.2% | 60.6% | 67.0% |
   | EffectiveCAN, multi-layer attention (Liu et al., 2021) | 10.5% | 58.1% | 66.8% | 71.7% |
   | EffectiveCAN, sum-pooling attention (Liu et al., 2021) | 10.6% | 58.9% | 64.4% | 70.2% |

   **ข้อจำกัดของการเทียบเคียงนี้**: ตัวเลขข้างต้นมาจาก Table 3 และ Table 4 ของ Liu et al. (2021) โดยตรง และ **ไม่สามารถนำมาเทียบกับ Macro-F1 = 38.67% ของงานนี้ได้อย่างตรงไปตรงมา** เพราะต่างกันทั้งภาษา (อังกฤษ vs. ไทย), ขนาดพื้นที่ป้าย (~8,900 หรือ 50 รหัส vs. 202 รหัส), ขนาดชุดทดสอบ (หลักพันเคส vs. 101 เคส) และนิยามงาน (ICD billing code vs. รหัสปัญหาสังคมสงเคราะห์) ตัวเลขในตารางจึงทำหน้าที่เป็น **บริบทอ้างอิงถึงความยากของงาน XMLC ทางคลินิก** ไม่ใช่การอ้างว่างานนี้เหนือกว่าแบบจำลองเหล่านั้น

   ข้อสังเกตเชิงระเบียบวิธีที่ใช้ได้จริงคือ Macro-F1 บน MIMIC-III-full อยู่ในช่วง 8.5–10.6% เท่านั้น เพราะพื้นที่ป้ายมี long-tail รุนแรง สะท้อนว่าค่า Macro-F1 ในงาน XMLC ทางคลินิกโดยธรรมชาติต่ำกว่างานจำแนกประเภททั่วไปอย่างมีนัยสำคัญ และการตีความ Macro-F1 = 38.67% บนพื้นที่ 202 รหัสจึงต้องพิจารณาร่วมกับขนาดพื้นที่ป้ายและการกระจายตัวของรหัสในชุดทดสอบเสมอ

3. **ความหมายของ Exact Match = 21.78% (Interpreting Exact Match):**
   ค่า Exact Match หมายถึง "ระบบต้องทำนายรหัสปัญหาในเคสนั้นถูกต้องครบทุกรหัส โดยไม่มีรหัสขาดหรือรหัสเกินแม้แต่รหัสเดียว" เมื่อพิจารณาว่าชุดทดสอบมีเฉลี่ย 1.89 รหัสต่อเคสบนพื้นที่ 202 รหัส และโอกาสสุ่มถูกทั้งเซตอยู่ในระดับ $10^{-5}$ ถึง $10^{-7}$ (ข้อ 1) ค่า 21.78% จึงสูงกว่าระดับสุ่มอย่างมาก งานวิจัยวัด Inter-Annotator Agreement แล้วในงานประเมินความเกี่ยวข้องของเอกสาร โดยได้ Fleiss' κ = 0.5089 (ดูหัวข้อ 4.8) อย่างไรก็ตาม การประเมินนี้ตัดสินความเกี่ยวข้องของเอกสาร ไม่ใช่ความถูกต้องของรหัสปัญหา จึงยังไม่ใช่ human ceiling สำหรับ Exact Match หรือ Macro-F1

> **ที่มาของตัวเลขวรรณกรรม**: Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). *Effective Convolutional Attention Network for Multi-label Clinical Document Classification.* EMNLP 2021, หน้า 5941–5953, Table 3 (MIMIC-III-full) และ Table 4 (MIMIC-III-50) — ค่า CAML และ MultiResCNN เป็นตัวเลขที่ Liu et al. รายงานไว้ในตารางเปรียบเทียบเดียวกัน

---

**ลักษณะของข้อมูล**:
- **แหล่งที่มา**: metadata เดิมระบุเคสต้นฉบับ 92 เคสและมีการเพิ่มเคสจนรวม 226 เคสภายหลัง ตัวเลขย่อยใน metadata จึงไม่ใช่ยอดนับปัจจุบันทั้งหมด เมื่อนับตาม `augmentation_type()` ใน `scripts/ground_truth_audit.py` ได้ original/no-tag 105, paraphrase 44, complexity escalation 10, complexity reduction 10, adversarial 21 และ polarity 36 รวม 226 เคส; original/no-tag ไม่ใช่หลักฐานว่าเป็นบันทึกภาคสนามทั้งหมด
- **ความยาว**: 13–399 อักขระต่อเคส (median 206) หรือ 2–92 คำหลังตัดคำด้วย PyThaiNLP newmm (median 44.5); test split สั้นกว่าโดยเฉลี่ย (median 146 อักขระ / 29 คำ) เพราะบรรจุเคส `TINY_*` และ `SHORT_*` ที่ออกแบบมาทดสอบ Length Gate
- **ปัญหาต่อเคส**: 0–6 รหัส (median 2, mean 2.55 ทั้งชุด 226 เคส; test split mean 1.90) แจกแจงเป็น 0 รหัส 20 เคส, 1 รหัส 38 เคส, 2 รหัส 58 เคส, 3 รหัส 55 เคส, 4 รหัส 28 เคส, 5 รหัส 17 เคส และ 6 รหัส 10 เคส — เคสที่มี 0 รหัสคือกลุ่ม `SIM_*` (complexity reduction) และเคส negation ที่เป็น true negative (ส่วน `ADV_TEMPORAL_ACTOR_001` ได้รับการ migrate เพิ่ม `0206` แล้วจึงลดจำนวนเคส 0 รหัสจาก 21 เหลือ 20 เคส)
- **Taxonomy**: 202 รหัส จัดกลุ่มตามฟิลด์ `category` ได้ 34 กลุ่ม (แบ่งตาม code_type เป็น ICD 98 รหัส และ SOCIAL 104 รหัส) โดย ground truth ใช้จริง 133 รหัสจาก 202 รหัส

**ตัวอย่างเคส**:
```
Case ID: CHILD_004  (split: test, complexity: moderate)
Text: "เด็กชายอายุ 12 ปี ป.6 เข้ารับการรักษาจากอาการท้องเสียรุนแรง
       ตรวจพบว่าได้รับการทารุณกรรมจากบิดาเลี้ยง มีรอยช้ำที่แขนและหลังหลายจุด
       เด็กบอกว่าถูกตีบ่อยครั้งเพราะไม่ทำการบ้าน มารดาทำงานเป็นพนักงาน
       บริษัทเอกชน กลับบ้านดึก ไม่ทราบเรื่องการทารุณกรรม บิดาเลี้ยงมีประวัติ
       ดื่มสุรา เด็กกลัวกลับบ้านและขอให้อยู่โรงพยาบาล"

Gold Standard Labels:
  - T74.1 (ICD, severity 4):    ถูกทำร้ายร่างกาย
  - 0201  (SOCIAL, severity 4): ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก)
  - 1601  (SOCIAL, severity 2): การใช้สุราและแอลกอฮอล์
```

> **ที่มาของตัวเลข**: คำนวณตรงจาก [`data/expanded_ground_truth.json`](../data/expanded_ground_truth.json) (SHA-256 `6fff5a0451a4...`) และ [`data/problem_codes.json`](../data/problem_codes.json) (SHA-256 `115882e9d9cf...`)

### 4.1.7 Baseline Systems

**ตารางที่ 4.2ค: Baseline Systems ที่ใช้เปรียบเทียบ**

| Baseline | วิธีการ | Implementation | Characteristics |
|:---|:---|:---|:---|
| **BM25** | Keyword matching | `rank_bm25.BM25Okapi` + PyThaiNLP newmm tokenizer | เร็ว, ตรงตัว |
| **Dense (Naive RAG)** | Embedding similarity | `intfloat/multilingual-e5-base` (768 dims) + LanceDB | เข้าใจความหมาย, ช้ากว่า |
| **HyDE** | Hypothetical doc | Typhoon2 8B (สร้างเอกสารสมมติ) + e5-base | ต้องเรียก LLM ต่อ query; ผลขึ้นกับ prompt และคลัง |
| **Hybrid (basic)** | BM25 + Dense + RRF + Reranker | Combined + `BAAI/bge-reranker-v2-m3` | สมดุล |

> **ที่มา**: [`h2l/retriever.py:161`](../h2l/retriever.py#L161) (ThaiBM25), [`h2l/config.py:95-96`](../h2l/config.py#L95-L96) (embedder และ reranker), [`eval/baselines.py:169`](../eval/baselines.py#L169) (HyDE) — ระบบไม่ได้ใช้ Elasticsearch หรือ BGE-M3 เป็น embedder

> รวม 12 กลยุทธ์: baseline 4 แบบ, H2L 4 แบบ และ expansion controls 4 แบบ การรันแต่ละการตั้งค่ามี 1,212 case-evaluations; ทั้ง 5 การตั้งค่ารวม 6,060 case-evaluations จากเคสเดิม 101 เคส ไม่ใช่ตัวอย่างอิสระ 6,060 เคส

### 4.1.8 Evaluation Metrics

**Retrieval Quality**:
- **nDCG@K**: วัดคุณภาพการจัดอันดับ (0-1, สูง = ดี)
- **MAP**: วัด precision เฉลี่ย (0-1, สูง = ดี)
- **MRR**: วัดอันดับแรกที่เจอเอกสารที่ดี (0-1, สูง = ดี)

**Safety Metrics**:
- **Accuracy**: ถูกต้องทั้งหมด (%)
- **NDR** (Negation Detection Rate): จับคำปฏิเสธได้ (%)
- **FPR** (False Positive Rate): ระบุว่าเป็นการปฏิเสธผิดบนเคส affirmative (%, ต่ำ = ดี)
- **F1**: สมดุลระหว่าง precision และ recall (0-1, สูง = ดี)

---

## 4.2 ผลการประเมิน Polarity Gate (Safety from Negation)

### 4.2.1 ชุดทดสอบ Polarity

**ตารางที่ 4.3: องค์ประกอบของชุดทดสอบ**

| ประเภท | จำนวน | คำอธิบาย | ตัวอย่าง |
|:---|---:|:---|:---|
| **Affirmative** | 83 | ยืนยันมีปัญหา หรือไม่ระบุการปฏิเสธ | "บิดาดื่มสุรา" |
| **Negated** | 18 | ปฏิเสธปัญหา | "ไม่ได้ดื่มสุรา" |
| **รวม** | 101 | ทั้ง test split | |

> **ที่มา**: [`data/expanded_ground_truth.json`](../data/expanded_ground_truth.json) กรอง `split = test` แล้วนับตามฟิลด์ `is_negated` (62 เคสระบุ `false`, 21 เคสไม่ระบุค่า ซึ่ง evaluator นับรวมเป็นกลุ่ม affirmative)

### 4.2.2 ผลการทดลอง

**ตารางที่ 4.4: Polarity Gate Performance ($n = 101$ เคส: 83 affirmative, 18 negated)**

| Configuration | Accuracy | NDR | FPR | Precision | F1 |
|:---|---:|---:|---:|---:|---:|
| **No Gate** (G_neg ปิด) | 82.18% | 0.00% | 0.00% | — | — |
| **With Polarity Gate** (G_neg เปิด) | **88.12%** | **55.56%** | 4.82% | 0.714 | **0.625** |
| **Change** | **+5.94 จุดร้อยละ** | **+55.56 จุดร้อยละ** | +4.82 จุดร้อยละ | — | — |

**การอ่านผลลัพธ์**:

✅ **ข้อดี**:
- **Accuracy เพิ่ม 5.94 จุดร้อยละ**: จาก 82.18% → 88.12% เมื่อเปิด G_neg
- **NDR = 55.56%**: จับเคสปฏิเสธได้ 10 จาก 18 เคส ขณะที่ baseline จับได้ 0 เคส (โดยนิยาม เพราะ G_neg = 1.0 ทุกเคส)
- **FPR ต่ำ 4.82%**: เข้าใจผิดว่าเป็นการปฏิเสธเพียง 4 จาก 83 เคส affirmative

⚠️ **Trade-off**:
- **ยังพลาดเคสปฏิเสธบางส่วน**: เคสปฏิเสธ 8 จาก 18 ยังหลุด gate ทั้งหมดเป็นรูปแบบ **partial negation** คือปฏิเสธปัญหาชุดหนึ่งแต่ยืนยันปัญหาอีกชุดในข้อความเดียวกัน (รายละเอียดในตารางที่ 4.5) การแยกแยะว่าการปฏิเสธครอบคลุมรหัสใดต้องอาศัย L2
- baseline ไม่มีค่า Precision/F1 เพราะไม่ตรวจจับการปฏิเสธเลย ตัวส่วนของสูตรจึงเป็นศูนย์

> **ที่มาของตัวเลข**: [`evaluation_results/polarity_gate_ablation_20261204.json`](../evaluation_results/polarity_gate_ablation_20261204.json) (รัน 4 ธ.ค. 2569 บน test split 101 เคส หลัง migrate `ADV_TEMPORAL_ACTOR_001` ด้วย `GT SHA-256 6fff5a0451a4...`, `taxonomy SHA-256 115882e9d9cf...`, `h2l/core.py SHA-256 f389a2154d80...` และ `evaluator SHA-256 d0d3cc7d9529...`) นอกจากนี้บนกลุ่ม `adversarial_test` (`n = 21`) gate ให้ `target_preservation_rate = 95.24%` (20/21), `false_trigger_contextual_suppression_rate = 20.00%` (4/20) และ `joint_pass_rate = 15.00%` (3/20) เทียบกับ `no_gate` ที่ยับยั้งรหัสลวง `0.00%` (0/20)
>
> **คำสั่งสร้างซ้ำ**: `python eval/evaluate_sentence_polarity.py --gate-ablation`
>
> ⚠️ **บันทึกการแก้ไข provenance (9 กันยายน 2569)**: ตารางนี้เคยอ้าง artifact ฉบับ `20260906` ซึ่งมีปัญหาสองข้อ คือ (ก) บันทึก `h2l_core_sha256 = 77c21e600679...` ซึ่งเป็นค่าที่**ไม่ปรากฏใน commit ใดของคลังโค้ดเลย** จึงตรวจย้อนกลับไปยังเวอร์ชันโค้ดที่ใช้รันไม่ได้ และ (ข) **ไม่มีสคริปต์ใดในคลังโค้ดที่สร้างไฟล์นั้นได้** — ความสามารถรันสองแขนมีอยู่ในโค้ดแล้ว (`evaluate_sentence_polarity` ปิด gate เมื่อ `model_type` มีคำว่า "Baseline") แต่ไม่มีทางเรียกใช้จากบรรทัดคำสั่ง จึงเพิ่ม flag `--gate-ablation` และรันสร้างใหม่ **ค่าทุกตัวตรงกับฉบับเดิมทุกตำแหน่งทศนิยม** (Accuracy 0.8217821782... → 0.8811881188..., NDR 0.0 → 0.5555555556, FPR 0.0481927711, Precision 0.7142857143, F1 0.6250000000) ยืนยันว่าตัวเลขที่รายงานไว้ถูกต้อง เพียงแต่เดิมสร้างซ้ำไม่ได้

**คำอธิบาย**: Polarity gate ยกระดับ accuracy จาก 82.18% เป็น 88.12% และทำให้ระบบตรวจจับการปฏิเสธได้ 55.56% จากที่ baseline ตรวจไม่ได้เลย โดยแลกกับ FPR 4.82% จึงควรรายงานผลสองด้านนี้ร่วมกันและยังต้องมี human review

**ตารางที่ 4.4ข: Polarity แยกตาม length_category ที่บันทึกไว้ในข้อมูล**

| length_category | Affirmative | Negated | NDR | FPR |
|:---|---:|---:|---:|---:|
| unknown | 57 | 0 | 0.0000 | 0.0351 |
| short | 11 | 6 | 1.0000 | 0.0000 |
| medium | 6 | 6 | 0.3333 | 0.3333 |
| long | 6 | 6 | 0.3333 | 0.0000 |
| tiny | 3 | 0 | 0.0000 | 0.0000 |

ค่า unknown หมายถึงไม่ระบุ length_category ในข้อมูล ไม่ใช่ข้อความยาวศูนย์ ตัวหารของแต่ละแถวต้องอ่านแยกกัน โดย NDR ของกลุ่มที่ไม่มีเคส negated ถูกเก็บเป็นศูนย์ตาม evaluator และไม่ใช่ความสามารถตรวจปฏิเสธของกลุ่มนั้น

False positives ของ gate มี 4 เคส: `NCD_004`, `NEG_ML_POS`, `NEG_MM_POS_V2`, `ADV_011` ซึ่งเป็นการลดคะแนนผิดบนเคส affirmative ไม่ใช่อัตราตรวจพบรหัสปัญหาผิดของ detector ทั้งระบบ

### 4.2.3 กรณีตัวอย่างที่ Polarity Gate แก้ได้

**Case 1: Negation Detection**
```
Input: "แม่บอกว่าลูกไม่ได้ทำร้ายตัวเอง"

ไม่มี Gate:
  - จับ keyword "ทำร้ายตัวเอง" → ระบุว่ามีปัญหา
  - False Positive ✗

มี Gate:
  - ตรวจคำปฏิเสธในหน้าต่างบริบทของ keyword
  - ลดค่า `G_neg` แบบต่อเนื่อง และส่ง candidate ไปตามเกณฑ์ confidence
  - ไม่รายงานเป็น positive problem เมื่อหลักฐานถูกปฏิเสธทั้งหมด ✓
```

**Case 2: Too Short Sentence**
```
Input: "ทำร้าย" (1 คำ)

ไม่มี Gate:
  - มี keyword → ระบุว่ามีปัญหา
  - False Positive (ไม่รู้บริบท) ✗

มี Gate:
  - ประเมินความยาวอักขระและบริบทของข้อความแบบต่อเนื่อง
  - ตรวจ subject/actor ก่อนรวมค่า polarity gate
  - ส่งผลที่ลดน้ำหนักแล้วเข้าสู่เกณฑ์คัดกรอง ไม่ใช้ค่าปรับคงที่ตามจำนวนคำ
  - ไม่รายงานเมื่อหลักฐานไม่เพียงพอ ✓
```

### 4.2.4 Error Analysis

**ตารางที่ 4.5: เคสปฏิเสธที่ Gate ตรวจไม่พบ (8 จาก 18 เคส)**

| Case ID | Length / Severity | ลักษณะข้อความ |
|:---|:---|:---|
| NEG_MM_NEG | medium / medium | ปฏิเสธความรุนแรงในคู่สมรส แต่ระบุปัญหาลูกไม่สนใจเรียนต่อท้าย |
| NEG_ML_NEG | medium / low | ปฏิเสธชุดปัญหาหนึ่ง แล้วตามด้วยปัญหาจริงอีกประเด็น |
| NEG_LM_NEG | long / medium | ข้อความยาว มีทั้งส่วนปฏิเสธและส่วนยืนยันปัญหา |
| NEG_LL_NEG | long / low | ปฏิเสธการอยู่คนเดียว/ขาดผู้ดูแล แต่ยืนยันปัญหาสุขภาพ |
| NEG_MH_NEG_V2 | medium / high | ปฏิเสธการถูกล่วงละเมิด แต่ยืนยันปัญหาเศรษฐกิจของมารดา |
| NEG_ML_NEG_V2 | medium / low | รูปแบบเดียวกัน: ปฏิเสธบางรหัส คงบางรหัส |
| NEG_LH_NEG_V2 | long / high | ปฏิเสธยาเสพติดและความรุนแรง แต่ยืนยันปัญหาค่าเล่าเรียน |
| NEG_LM_NEG_V2 | long / medium | ข้อความยาวผสมการปฏิเสธกับปัญหาที่ยังคงอยู่ |

**บทเรียน**:
- ทั้ง 8 เคสมีค่า $G_{neg} = 1.00$ เพราะเป็น **เคสปฏิเสธบางส่วน** (partial negation) ข้อความปฏิเสธปัญหาชุดหนึ่งแต่ยืนยันปัญหาอีกชุดในประโยคเดียวกัน gate ที่ทำงานระดับ query จึงไม่ลดคะแนน เนื่องจากยังพบปัญหาที่ไม่ถูกปฏิเสธอยู่
- ข้อจำกัดนี้เป็นเชิงโครงสร้างของ gate ระดับประโยค การแยกแยะว่าการปฏิเสธครอบคลุมรหัสใดต้องอาศัย L2 ที่วิเคราะห์ actor-action-target ต่อรหัส
- เคสที่ gate จับได้ 10 เคสเป็นเคสที่การปฏิเสธครอบคลุมปัญหาหลักทั้งหมดของข้อความ

> **ที่มาของตัวเลข**: [`evaluation_results/sentence_polarity_latest.json`](../evaluation_results/sentence_polarity_latest.json) ฟิลด์ `per_case` กรองด้วย `is_negated = true` และ `negation_detected = false`

---

## 4.3 ผลการประเมินการค้นคืนเอกสาร (Retrieval Performance)

> **สถานะหลักฐาน**: อันดับเอกสารและคะแนนทุกค่ามาจากการรันประเมินจริงครบ **12 กลยุทธ์ × 101 เคส (1,212 case-evaluations)** ที่ `top_k = 15` (`problem_source = detected`) เมื่อวันที่ 3 ธันวาคม 2569 รวม Control Arm แบบขยายคำค้นอย่างเดียว (`expand-*`) เพื่อแยกผลของการขยายคำค้นออกจากการให้คะแนนแบบ H2L พร้อมรันเสริมระดับ `top_k = 5, 10, 20` และ `problem_source = gold` ที่ `top_k = 15` ใช้ automated corpus qrels ชุดเดียวกัน (`896` chunks, `992` คู่เกี่ยวข้อง, `18` เคสไม่มี qrels บวก) การประเมินนี้ **ไม่ใช่ human judgment** และยังมีข้อจำกัดจากการใช้ keyword matching ของ taxonomy

### 4.3.1 ผลลัพธ์เทียบคู่ Baseline และ Control Arm (`expand-*`)

**ตารางที่ 4.6: Retrieval Performance — Baseline vs. Expansion Control vs. H2L (n = 101 เคส, top_k = 15, detected)**

| System | nDCG@5 | nDCG@10 | nDCG@15 | MAP | MRR | P@15 | R@15 |
|:---|---:|---:|---:|---:|---:|---:|---:|
| `bm25_only` | 0.1261 | 0.1380 | 0.1546 | 0.0611 | 0.2606 | 0.1089 | 0.1690 |
| `expand-bm25` | 0.2105 | 0.2381 | 0.2650 | 0.1300 | 0.3469 | 0.1703 | 0.2915 |
| **`h2l-bm25`** | **0.2438** | **0.2738** | **0.2878** | **0.1508** | **0.3968** | 0.1703 | 0.2915 |
| *Δ (h2l vs baseline)* | *+93.3%* ✓ | *+98.4%* ✓ | *+86.1%* | *+146.9%* ✓ | *+52.3%* ✓ | — | — |
| | | | | | | | |
| `naive_rag` (Dense) | 0.0975 | 0.1189 | 0.1331 | 0.0622 | 0.2539 | 0.1050 | 0.1632 |
| `expand-naive_rag` | 0.1135 | 0.1276 | 0.1402 | 0.0613 | 0.2576 | 0.1116 | 0.1686 |
| **`h2l-naive_rag`** | **0.1388** | **0.1545** | **0.1563** | **0.0763** | **0.2937** | 0.1116 | 0.1686 |
| *Δ (h2l vs baseline)* | *+42.4%* ✓ | *+30.0%* ✓ | *+17.4%* | *+22.8%* ✓ | *+15.7%* ✗ | — | — |
| | | | | | | | |
| `hyde` | 0.0124 | 0.0206 | 0.0208 | 0.0086 | 0.0302 | 0.0172 | 0.0349 |
| `expand-hyde` | 0.0064 | 0.0115 | 0.0127 | 0.0052 | 0.0164 | 0.0099 | 0.0277 |
| `h2l-hyde` | 0.0118 | 0.0127 | 0.0143 | 0.0073 | 0.0161 | 0.0099 | 0.0277 |
| *Δ (h2l vs baseline)* | *−4.5%* ✗ | *−38.2%* ✗ | *−31.4%* | *−15.9%* ✗ | *−46.5%* ✗ | — | — |
| | | | | | | | |
| `basic` (Hybrid + Rerank) | 0.1841 | 0.1978 | 0.2113 | 0.1122 | 0.3614 | 0.1498 | 0.2251 |
| `expand-hybrid` | 0.2636 | 0.2912 | **0.3103** | **0.1717** | **0.4495** | **0.1894** | **0.3179** |
| **`h2l-hybrid`** | **0.2636** | **0.2917** | **0.3103** | **0.1717** | **0.4495** | **0.1894** | **0.3179** |
| *Δ (h2l vs baseline)* | *+43.2%* ✓ | *+47.4%* ✓ | *+46.9%* | *+53.0%* ✓ | *+24.4%* ✓ | — | — |

> เครื่องหมาย ✓ / ✗ หมายถึงผลการทดสอบนัยสำคัญระหว่าง `baseline` กับ `h2l-*` หลังปรับ Holm ในตารางที่ 4.7 (✗ = ไม่มีนัยสำคัญ) นอกจากนี้ใน 8 แถวที่กรองหมวดแล้วแคบลงจริง (เช่น `ADV_004`, `IMPLICIT_0372C0`, `ADV_005`, `NEG_*`) กลยุทธ์คืนเอกสารจริง 5–6 ชิ้นตามคลังที่ผ่านเกณฑ์โดยไม่เติมจำลองให้ครบ 15

**ตารางที่ 4.6ข: Top-K Scaling (`k = 5, 10, 15, 20`) และ gold-problem reference `problem_source = gold` (`k = 15`)**

| การตั้งค่า | `basic` nDCG@K | `h2l-hybrid` nDCG@K | `expand-hybrid` nDCG@K | `basic` MAP | `h2l-hybrid` MAP | `h2l-bm25` nDCG@K / MAP |
|:---|---:|---:|---:|---:|---:|---:|
| `detected`, Top-5 | 0.1841 | **0.2636** | 0.2636 | 0.0795 | **0.1189** | 0.2242 / 0.1000 |
| `detected`, Top-10 | 0.1978 | **0.2912** | 0.2912 | 0.1017 | **0.1537** | 0.2581 / 0.1320 |
| **`detected`, Top-15 (หลัก)** | 0.2113 | **0.3103** | 0.3103 | 0.1122 | **0.1717** | 0.2878 / 0.1508 |
| `detected`, Top-20 | 0.2210 | **0.3309** | 0.3309 | 0.1179 | **0.1837** | 0.3111 / 0.1650 |
| **`gold` reference, Top-15** | 0.2113 | **0.3935** | 0.3933 | 0.1122 | **0.2450** | **0.4335 / 0.2860** |

> ⚠️ **ข้อจำกัดเชิงโครงสร้างของตัวชี้วัดในตารางนี้ — ต้องอ่านก่อนตีความตัวเลข**
>
> **1. ใช้ automated corpus qrels เดียวกันทั้ง 12 กลยุทธ์** — ใช้ [`evaluation_results/automated_corpus_qrels_current.json`](../evaluation_results/automated_corpus_qrels_current.json) ซึ่งตัดสินทุก query กับเอกสารทั้ง 896 chunks (`992` คู่เกี่ยวข้อง, `18` เคสไม่มี qrels บวก) ตัวหารจึงเท่ากันทุกแขน แต่ qrels นี้เป็น **automated keyword matching ไม่ใช่ human judgment**
>
> **2. ความเสี่ยง circularity กับการขยายคำค้นด้วย taxonomy** — `judge_relevance()` จับคู่คำสำคัญจาก taxonomy ขณะที่ [`h2l/core.py`](../h2l/core.py) `expand_query_with_problems()` เติมคำจาก taxonomy ชุดเดียวกันลงในคำค้น ตัวอย่างที่ตรวจสอบได้จริง:
>
> ```
> คำค้นหลังขยาย    : "... ไม่มีเงิน  ไม่มีรายได้/รายได้ไม่เพียงพอ  รายได้  เงิน  ยากจน"
> คีย์เวิร์ดของ judge : [..., "ไม่มีรายได้/รายได้ไม่เพียงพอ", ..., "ยากจน", "ไม่มีเงิน", ...]
> ```
>
> **3. ผลจาก Control Arm (`expand-*`) แยกผลของ Expansion ออกจาก H2L Scoring ชัดเจนแล้ว** — ตารางที่ 4.6 แสดงหลักฐานสำคัญสองด้าน:
> - **สาย Hybrid (`basic → expand-hybrid → h2l-hybrid`)**: `expand-hybrid` ทำได้ `nDCG@15 = 0.3103`, `MAP = 0.1717`, `MRR = 0.4495` เทียบกับ `h2l-hybrid` ที่ `nDCG@15 = 0.3103`, `MAP = 0.1717`, `MRR = 0.4495` (ต่างเฉพาะ `nDCG@10` ที่ `0.2912` vs `0.2917`) **ชี้ว่าแรงส่งหลักของสาย Hybrid ในการรันนี้มาจากการขยายคำค้นและการกรองหมวดของ H2L มากกว่าการปรับน้ำหนัก scoring หลัง BGE reranker**
> - **สาย BM25 และ Dense (`expand-bm25 → h2l-bm25` และ `expand-naive_rag → h2l-naive_rag`)**: H2L scoring เพิ่มค่าเฉลี่ยเหนือแขน `expand-*` ในการรันนี้ (`BM25`: `nDCG@15 0.2650 → 0.2878`, `MAP 0.1300 → 0.1508`, `MRR 0.3469 → 0.3968`; `Dense`: `nDCG@15 0.1402 → 0.1563`, `MAP 0.0613 → 0.0763`, `MRR 0.2576 → 0.2937`) ผลนี้เป็นการเปรียบเทียบเชิงพรรณนา; ตาราง 4.7 ทดสอบ baseline vs H2L เท่านั้น ยังไม่มีผลนัยสำคัญที่แยก H2L scoring vs expansion control โดยตรง

**การอ่านผลลัพธ์**:

1. **`h2l-hybrid` ทำคะแนนหลักสูงสุด** (`nDCG@15 = 0.3103`, `nDCG@10 = 0.2917`, `MAP = 0.1717`, `MRR = 0.4495`) และเหนือ `basic` อย่างมีนัยสำคัญทั้ง 4 เมทริกซ์หลัก แต่ผลเทียบกับ `expand-hybrid` แสดงว่าในสาย hybrid การขยายคำค้นสร้างผลส่วนใหญ่
2. **H2L scoring มีค่าเฉลี่ยสูงกว่า `expand-*` เมื่อใช้กับ BM25 และ Dense** — โดย `h2l-bm25` ได้ `MAP = 0.1508` เหนือทั้ง `bm25_only` (`0.0611`) และ `expand-bm25` (`0.1300`)
3. **Dense retrieval ผ่าน 3 จาก 4 เมทริกซ์** — `nDCG@5`, `nDCG@10` และ `MAP` ผ่าน Holm แต่ `MRR` ไม่ผ่าน (`p_holm = 0.2319`)
4. **HyDE ไม่แสดงความแตกต่างที่มีนัยสำคัญ** — แม้ยืนยันว่ารัน LLM ครบทั้ง 101 เคสโดยไม่มี fallback แต่คะแนนทุกแขนของ HyDE ต่ำมาก (`MAP ≤ 0.0086`, Holm `p ≥ 0.5943`) จึงไม่ได้ประโยชน์จากการครอบ H2L
5. **ช่องว่างระหว่าง `detected` กับ `gold` มีขนาดใหญ่** — เมื่อส่ง gold codes แทนตัวตรวจจับ (`top_k = 15`), `h2l-bm25` พุ่งเป็น `nDCG@15 = 0.4335 / MAP = 0.2860` (W/T/L `73/23/5`, เหนือ `h2l-hybrid` `0.3935 / 0.2450`) สนับสนุนว่าความคลาดเคลื่อนของตัวตรวจจับเป็นข้อจำกัดหนึ่งของ BM25 และ Hybrid ทั้งนี้ gold-problem reference ไม่ใช่เพดานบนที่รับประกันทุก backbone เช่น `h2l-hyde` มี MAP ลดจาก 0.0073 (detected) เป็น 0.0054 (gold)

> **ที่มาของตัวเลข**: [`evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json), [`ch4_retrieval_tables.json`](../evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json), และรันชุด scaling/gold ใน [`proper_eval_current_k5`](../evaluation_results/proper_eval_current_k5/proper_eval_latest_summary.json), [`k10`](../evaluation_results/proper_eval_current_k10/proper_eval_latest_summary.json), [`k20`](../evaluation_results/proper_eval_current_k20/proper_eval_latest_summary.json), [`gold`](../evaluation_results/proper_eval_current_gold/ch4_retrieval_tables.json) — test split 101 เคส, GT SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...`, corpus SHA-256 `c767a35a7663...`, qrels SHA-256 `41b116add167...`

#### บันทึกความโปร่งใสเรื่องโมเดลกำเนิดข้อความ (Generative Model Provenance)

**`hyde` เป็น LLM-based baseline** ไม่ใช่ baseline ที่ปลอด LLM ตารางนี้มีกลยุทธ์ที่เรียกใช้ LLM สองกลุ่ม และทั้งสองกลุ่มอ่านค่าโมเดลจาก `Config.LOCAL_LLM_MODEL` ซึ่งตั้งค่าเป็น `h2l/typhoon2-8b-instruct:latest` (digest `979081e0492e...`, `Q4_K_M`, 8.0B) ([`h2l/config.py:106`](../h2l/config.py#L106)):

| Strategy | เรียก LLM | เรียก H2L scoring | `generation_integrity` ที่ตรวจยืนยัน | จัดประเภท |
|:---|:---:|:---:|:---|:---|
| `bm25_only` | ✗ | ✗ | — | baseline (ปลอด LLM) |
| `naive_rag` | ✗ | ✗ | — | baseline (ปลอด LLM) |
| **`hyde` / `expand-hyde`** | **✓** (สร้าง hypothetical document) | ✗ | `verified_all_generated` (**0/101 fallback**) | **baseline ที่ใช้ LLM** |
| `basic` (hybrid) | ✗ | ✗ | — | baseline (ปลอด LLM) |
| `h2l-*` | ✓ (L2 / HyDE) | ✓ | `verified_all_generated` (**0/101 fallback**) | H2L-enhanced |

> **Provenance ของการรันจริง**: artifact รอบปัจจุบัน (`proper_eval_current_*`) บันทึกฟิลด์ `generation_integrity` ยืนยันครบทั้ง `hyde`, `expand-hyde` และ `h2l-hyde` ว่า **`flag_recorded_cases = 101`, `generation_fallback_cases = 0` (`verified_all_generated`)** จึงยืนยันได้จริงว่าเป็นผลจาก LLM ของ HyDE ไม่ใช่ fallback กลับไปเป็น Naive RAG อย่างที่ artifact ย้อนหลังก่อนหน้ายังตรวจไม่ได้ ส่วน `embedding_model` ใช้ `intfloat/multilingual-e5-base` (`mps`) และ `rerank_model` ใช้ `BAAI/bge-reranker-v2-m3` (`cpu`)

### 4.3.2 Statistical Significance

**ตารางที่ 4.7: Wilcoxon Signed-Rank Test (paired, two-sided, Holm-corrected, n = 101)**

| Comparison | Metric | Raw p | Holm p | Effect size (rank-biserial) | Significant? |
|:---|:---|---:|---:|---:|:---|
| `bm25_only` vs `h2l-bm25` | nDCG@5 | 2.033e-07 | **2.846e-06** | +0.798 | ✓ |
| `bm25_only` vs `h2l-bm25` | nDCG@10 | 5.946e-10 | **8.919e-09** | +0.883 | ✓ |
| `bm25_only` vs `h2l-bm25` | MAP | 4.901e-11 | **7.841e-10** | +0.911 | ✓ |
| `bm25_only` vs `h2l-bm25` | MRR | 9.626e-07 | **1.251e-05** | +0.773 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | nDCG@5 | 0.001535 | **0.01263** | +0.582 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | nDCG@10 | 0.000601 | **0.00601** | +0.537 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | MAP | 0.005556 | **0.03889** | +0.422 | ✓ |
| `naive_rag` vs `h2l-naive_rag` | MRR | 0.04639 | 0.2319 | +0.337 | ✗ |
| `hyde` vs `h2l-hyde` | nDCG@5 | 0.8927 | 0.9955 | −0.067 | ✗ |
| `hyde` vs `h2l-hyde` | nDCG@10 | 0.3967 | 0.9955 | −0.257 | ✗ |
| `hyde` vs `h2l-hyde` | MAP | 0.3318 | 0.9955 | −0.268 | ✗ |
| `hyde` vs `h2l-hyde` | MRR | 0.1486 | 0.5943 | −0.399 | ✗ |
| `basic` vs `h2l-hybrid` | nDCG@5 | 0.001404 | **0.01263** | +0.482 | ✓ |
| `basic` vs `h2l-hybrid` | nDCG@10 | 1.429e-05 | **0.0001715** | +0.597 | ✓ |
| `basic` vs `h2l-hybrid` | MAP | 4.573e-05 | **0.000503** | +0.549 | ✓ |
| `basic` vs `h2l-hybrid` | MRR | 0.006948 | **0.04169** | +0.442 | ✓ |

**เกณฑ์**: paired two-sided Wilcoxon signed-rank ปรับด้วย Holm บน family ขนาด **16 การทดสอบ** (4 คู่ × 4 เมทริกซ์) และในชุด `gold` (`top_k = 15`) พบว่า `h2l-bm25`, `h2l-naive_rag`, และ `h2l-hybrid` ผ่าน Holm ครบ **12/12 การทดสอบ** (`Holm p ≤ 0.0344`) ส่วน `h2l-hyde` ยังไม่ผ่าน (`Holm p ≥ 0.2436`)

**คำอธิบาย**:

1. **11 จาก 16 การทดสอบมีนัยสำคัญ** หลังปรับ Holm: ครบทั้ง 4 เมทริกซ์ในคู่ BM25 (`rank-biserial +0.773` ถึง `+0.911`), ครบทั้ง 4 เมทริกซ์ในคู่ Hybrid (`+0.442` ถึง `+0.597`) และ 3 ใน 4 เมทริกซ์ของ Dense Retrieval
2. **คู่ Dense retrieval (Naive RAG) ยังไม่ผ่านที่ MRR** ($p_{raw}=0.0464$, $p_{Holm}=0.2319$) จึงสรุปได้เพียงว่ามีผลต่อการจัดอันดับโดยรวมและ precision เฉลี่ย ไม่ใช่ลำดับแรกสุด
3. **คู่ HyDE ไม่พบความแตกต่างที่มีนัยสำคัญ** ($p_{Holm} = 0.5943$ ถึง $0.9955$)

### 4.3.3 Win/Tie/Loss Analysis

**ตารางที่ 4.8: Paired Comparison รายเคส (n = 101, nDCG@10, detected, top_k = 15)**

| Baseline | H2L Win | Tie | H2L Loss | Win Rate | Win Rate (ไม่นับ tie) |
|:---|---:|---:|---:|---:|---:|
| `bm25_only` | **58** | 36 | 7 | **57.4%** | **89.2%** |
| `naive_rag` | 41 | 47 | 13 | 40.6% | 75.9% |
| `hyde` | 6 | 87 | 8 | 5.9% | 42.9% |
| `basic` (Hybrid) | **49** | 31 | 21 | **48.5%** | **70.0%** |

**การอ่าน**:

- เมื่อไม่นับ tie (`31–87` เคส) H2L ชนะ `89.2%` ของคู่ที่ไม่เสมอบน BM25, `75.9%` บน Naive RAG, `42.9%` บน HyDE และ `70.0%` บน Basic hybrid
- เมื่อแยกตามความซับซ้อนที่บันทึกไว้ใน test split: เคส `moderate` (`42` เคส) ชนะ/เสมอ/แพ้เท่ากับ **24/15/3** (BM25) และ **20/15/7** (Hybrid); เคส `simple` (`35` เคส) เท่ากับ **22/11/2** (BM25) และ **19/10/6** (Hybrid); เคส `complex` (`19` เคส) เท่ากับ **11/7/1** (BM25) และ **10/4/5** (Hybrid); ส่วน `implicit_reasoning` (`5` เคส) เท่ากับ **1/3/1** (BM25) และ **0/2/3** (Hybrid)
- **การแยกองค์ประกอบของค่า Tie**: เคสที่เสมอ `0.0000` ทั้งคู่มี **18 เคสที่ไม่มีเอกสารเกรดบวกใน `automated_corpus_qrels_current.json`** เป็นฐานร่วมกันทุกกลยุทธ์:

| เทคนิค | คะแนนเท่าเดิมที่ > 0 | ทั้งคู่ได้ 0 (ไม่มี qrels บวก) | ทั้งคู่ได้ 0 (มี qrels บวก) |
|:---|---:|---:|---:|
| BM25 | 3 | 18 | 15 |
| Dense (Naive RAG) | 9 | 18 | 20 |
| HyDE | 1 | 18 | 68 |
| Hybrid (`basic` vs `h2l-hybrid`) | 6 | 18 | 7 |

ตัวอย่างเคสที่แสดงความต่างสูงสุดในแต่ละทิศทาง (`nDCG@10` ของ Baseline → H2L จาก `proper_eval_current_k15`):

| เทคนิค | ดีขึ้นสูงสุด | เท่าเดิมเด่น | แย่ลงสูงสุด |
|:---|:---|:---|:---|
| BM25 | `ADV_003` (**0.1772 → 0.9197**) หลักฐานชิ้นแรกเลื่อนจากอันดับ 10 เป็น 1 | `TINY_MENTAL_01` (**0.6577 → 0.6577**) หลักฐานชิ้นแรกอยู่อันดับ 1 ทั้งคู่ | `FAMILY_001_PAR_01` (**0.5880 → 0.3938**) หลักฐานชิ้นแรกตกจากอันดับ 1 เป็น 3 |
| Dense | `NEG_LL_POS_V2` (**0.0000 → 0.4693**) หลักฐานชิ้นแรกขึ้นจากอันดับ 13 เป็น 1 | `NEG_SH_POS` (**1.0000 → 1.0000**) หลักฐานชิ้นแรกอยู่อันดับ 1 ทั้งคู่ | `ELDER_009` (**0.5069 → 0.1729**) หลักฐานชิ้นแรกตกจากอันดับ 1 เป็น 8 |
| HyDE | `FINANCE_001_PAR_01` (**0.0000 → 0.1185**) ขึ้นจากไม่พบใน top-15 เป็นอันดับ 4 | `ADV_TEMPORAL_ACTOR_001` (**0.0932 → 0.0932**) อันดับ 5 ทั้งคู่ | `BEDRIDDEN_008` (**0.5801 → 0.0000**) ตกจากอันดับ 1 เป็น 11 |
| Hybrid | `ADV_003` (**0.1846 → 1.0000**) หลักฐานชิ้นแรกขึ้นจากอันดับ 9 เป็น 1 | `ADV_002` (**1.0000 → 1.0000**) หลักฐานชิ้นแรกอยู่อันดับ 1 ทั้งคู่ | `ADV_004` (**0.7654 → 0.0000**) ตรวจผิดเป็น `0206` และกรองหมวดเหลือ 5 ชิ้น |

ผลยังต่างกันได้ในเคสเดียวกัน เช่น `NEG_MH_POS` คะแนน nDCG@10 เพิ่มใน BM25 (`0.5885 → 0.7870`), Dense (`0.2528 → 0.4735`) และ Hybrid (`0.3612 → 0.6343`) แต่ลดใน HyDE (`0.2679 → 0.0694`) ทั้งหมดตรวจสอบจาก [`evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json)

### 4.3.4 กรณีตัวอย่าง: H2L ช่วยได้อย่างไร และข้อจำกัดเมื่อ Detector พลาด

**ตัวอย่างที่ 1 (`ADV_009` — H2L ตัดคีย์เวิร์ดลวงจากบทบาทอาชีพและค้นคืนตรงจุด)**

**Case text**: "ผู้รับบริการซึ่งเป็นครูใช้คลิปจำลองการทำร้ายร่างกายในการอบรม ไม่ได้เกิดเหตุกับตนเอง แต่กำลังถูกทวงหนี้นอกระบบและค้างชำระหลายเดือน"

**Gold / Detected**: Gold = `['1002']` (หนี้นอกระบบ), Detected (L1+L2) = `['1002']` (context gate ตัดรหัสความรุนแรงจากคำว่า "ทำร้ายร่างกาย" ในคลิปอบรม)

```
                    nDCG@5    nDCG@10    MAP      MRR     relevant docs (top-15)
  BM25 only         0.0000    0.0000     0.0000   0.0000    0 / 15
  H2L + BM25        0.3040    0.3040     0.3500   1.0000    2 / 15 (อันดับ 1)
  Basic hybrid      0.0000    0.0000     0.0000   0.0000    0 / 15
  H2L-hybrid        0.1383    0.1383     0.1635   0.5000    2 / 15 (อันดับ 2)
```

- **กลไกที่ช่วยได้**: คำว่า "ทำร้ายร่างกาย" มีน้ำหนัก BM25/Dense สูง ทำให้ทั้ง `bm25_only` และ `basic` พลาดปัญหาหนี้นอกระบบ (`0.0000` ทั้งคู่) แต่ context gate ระบุว่าเหตุความรุนแรงอยู่ในคลิปอบรมแล้วคงเฉพาะ `1002` จากนั้นขยายคำค้นสู่กลุ่มหนี้นอกระบบ ทำให้ดึงเอกสารเป้าหมายขึ้นมาอยู่อันดับ 1 (`H2L-BM25`) และอันดับ 2 (`H2L-hybrid`)

**ตัวอย่างเปรียบเทียบเมื่อ Detector พลาด (`ADV_004` — ความเสี่ยงจาก error propagation)**

- ใน `ADV_004` ("ลูกชายเล่นเกมออนไลน์ที่มีฉากการทำร้ายร่างกาย ... อดนอนและขาดเรียนบ่อย", Gold = `['1101']`), แม้ context gate ตัดรหัสความรุนแรงออกได้ แต่ตัวตรวจจับกลับได้รหัส `['0206']` (ปัญหาพฤติกรรม) แทน `['1101']` (ปัญหาการศึกษา) ส่งผลให้ `h2l-hybrid` กรองหมวดเหลือเพียง **5 เอกสาร** และได้ `nDCG@10 = 0.0000` (ลดลงจาก `basic` ที่ `0.7654`) ยืนยันตรงกับผลเปรียบเทียบ `gold` vs `detected` ว่าคุณภาพการตรวจจับคือคอขวดสำคัญที่สุด

> **ที่มาของตัวเลข**: [`evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json) ฟิลด์ `per_strategy` ของเคส `ADV_009` และ `ADV_004`

---

## 4.4 ผลการเปรียบเทียบแบบจำลอง L2: Typhoon 2 8B vs. Gemma 3 4B

ตามกรอบการวิจัยที่มุ่งเน้นการประมวลผลภาษาธรรมชาติทางการแพทย์ภาษาไทย งานวิจัยนี้เปรียบเทียบแบบจำลอง L2 สองสถาปัตยกรรมหลัก ได้แก่ **SCB 10X Typhoon 2 (8B Instruct)** ซึ่งเป็นโมเดลขนาด 8 พันล้านพารามิเตอร์ที่ผ่านการปรับแต่งเฉพาะสำหรับภาษาไทย และ **Typhoon 2.1 Gemma 3 (4B)** ซึ่งเป็นโมเดลขนาดกะทัดรัด (Compact Efficient Model) เพื่อประเมินความคุ้มค่าเชิงทรัพยากรการประมวลผล

### 4.4.1 คุณลักษณะและทรัพยากรของแบบจำลองที่ใช้ทดสอบ

**ตารางที่ 4.9: คุณลักษณะของแบบจำลอง L2 ที่ใช้ประเมินเปรียบเทียบ (L2 Model Specifications)**

| คุณลักษณะ (Specification) | H2L + Typhoon 2 (8B Instruct) | H2L + Typhoon 2.1 Gemma 3 (4B) |
| :--- | :---: | :---: |
| **จำนวนพารามิเตอร์ (Parameters)** | 8.0 Billion | 3.9 Billion |
| **ขนาดไฟล์โมเดล (ขนาดไฟล์โมเดลบนดิสก์)** | 4.58 GiB | 2.44 GiB |
| **ความยาวบริบท (Context Window)** | 8,192 Tokens | 8,192 Tokens |
| **จุดเด่นทางสถาปัตยกรรม** | ปรับแต่งเฉพาะทางด้านความเข้าใจภาษาไทยระดับสูง | ขนาดเล็ก ประหยัดหน่วยความจำ เหมาะกับ Edge Device |
| **เวลา L2 มัธยฐาน (Median L2 Latency)** | 25,882.5 ms (25.9 วินาที/เคส) | **14,148.0 ms (14.1 วินาที/เคส)** *(เร็วกว่า 45%)* |

### 4.4.2 การเปรียบเทียบประสิทธิภาพการตรวจจับและวินิจฉัยปัญหา ($n = 101$ Test Cases)

**ตารางที่ 4.10: ผลการประเมินเปรียบเทียบระหว่าง Typhoon 2 8B และ Gemma 3 4B บนชุดทดสอบมาตรฐาน (101 เคส test split)**

| ตัวชี้วัดประสิทธิภาพ (Metric) | Typhoon 2 (8B Instruct) | Typhoon 2.1 Gemma 3 (4B) | ผลต่าง (Delta) | $n_{nonzero}$ | p (Wilcoxon) | Holm p |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Macro Precision (Macro-P)** | 40.47% | 37.43% | +3.05% | 29 | 0.0809 | 0.1707 |
| **Macro Recall (Macro-R)** | 48.73% | 46.67% | +2.06% | 10 | 0.2393 | 0.2393 |
| **Macro F1-score (Macro-F1)** | 42.45% | 39.74% | +2.71% | 29 | 0.0569 | 0.1707 |
| **Micro F1-score (Micro-F1)** | 41.29% | 43.60% | −2.31% | — | — | — |
| **Exact Match Rate** | **24.75%** | 16.83% | +7.92% | 8 | 0.0047 | **0.0234** |
| **Jaccard** | **41.16%** | 35.00% | +6.15% | 32 | 0.0098 | **0.0392** |
| **L2 latency (median ต่อเคส)** | 25.9 วินาที | 14.1 วินาที | −11.7 วินาที | — | — | — |

> ⚠️ **ปรับปรุงรายงานเปรียบเทียบ L2 รอบล่าสุด (2 ธันวาคม 2569 / taxonomy `115882e9d9cf`)**: หลังแก้ไขปัญหาการจับคู่ชื่อไทยใน taxonomy และปรับปรุง ground truth ล่าสุด (SHA-256 `6fff5a0451a4...`) ผลรอบปัจจุบันแสดงว่า **Typhoon 2 8B Instruct เหนือกว่า Gemma 3 4B อย่างมีนัยสำคัญทางสถิติใน 2 จาก 5 เมทริกซ์เชิงชุดปัญหา** คือ **Exact Match Rate** (24.75% vs 16.83%, $p_{Holm} = 0.0234$) และ **Jaccard** (41.16% vs 35.00%, $p_{Holm} = 0.0392$) ขณะที่ **Macro-F1** (+2.71pp, $p = 0.0569$, $p_{Holm} = 0.1707$) และ **Macro-P** (+3.05pp, $p = 0.0809$, $p_{Holm} = 0.1707$) ยังไม่ผ่านเกณฑ์หลังปรับ Holm-Bonferroni บน family ขนาด 5 การทดสอบ (W/T/L ที่ Case F1: 8B ชนะ 18, เสมอ 72, แพ้ 11 เคส; ส่วน **Micro-F1** ของ Gemma 3 4B สูงกว่า 43.60% vs 41.29%)
>
> ค่า 25.9 / 14.1 วินาทีในตารางคือ **median ของ L2 latency** (`l2_ms`) สำหรับการเรียกใช้งานจริง 88/101 เคส (87.13% `l2_attempt_rate`; `l2_degraded` เท่ากับ 2/88 เคส หรือ 2.27% สำหรับ 8B และ 0/88 สำหรับ 4B) ส่วนค่าเฉลี่ยเวลาตรวจจับทั้งหมด (`total_detection_ms`) คือ **36.4 วินาที** (36,426.8 ms) สำหรับ Typhoon 2 8B และ **14.0 วินาที** (14,039.2 ms) สำหรับ Gemma 3 4B และค่า p95 ของ L2 อยู่ที่ **91.0 วินาที** และ **28.0 วินาที** ตามลำดับ (high-severity FN: 21 vs 22 รหัส)

**คำอธิบายและข้อค้นพบเชิงเปรียบเทียบ:**
- **Typhoon 2 8B Instruct** มีความแม่นยำรายชุดรหัสปัญหาสูงกว่าอย่างมีนัยสำคัญในเมทริกซ์เชิงชุด (Exact Match Rate $p_{Holm} = 0.0234$ และ Jaccard $p_{Holm} = 0.0392$) สะท้อนว่าโมเดลขนาด 8B จัดชุดคำวินิจฉัยหลายรหัสได้ครบและพอดีกับ ground truth มากกว่าโมเดล 4B เมื่อ taxonomy ของ L1 ได้รับการแก้ไขแล้ว
- **ความแตกต่างด้าน Macro-F1 และ Micro-F1**: แม้ Macro-F1 ของ 8B จะสูงกว่า (+2.71pp, $p = 0.0569$) แต่ Micro-F1 ของ Gemma 3 4B สูงกว่า (43.60% vs 41.29%) เนื่องจาก 8B เสนอ `L2-NeedsReview` จำนวนมากในบางเคสยาว (Micro-P 35.16% vs 40.00%)
- **Gemma 3 4B** มีเวลา L2 ต่ำกว่าใน run นี้: ใช้เวลา median L2 เพียง **14.1 วินาที/เคส** (เร็วกว่า 8B ราว **45%**, p95 เพียง **28.0 วินาที** เทียบกับ 91.0 วินาที, และ `l2_degraded = 0.0%`) ขนาดไฟล์ quantized **2.44 GiB** เทียบกับ **4.58 GiB** บนดิสก์ โดยยังไม่ได้วัด peak memory เพื่อยืนยันข้อได้เปรียบด้านหน่วยความจำ
- ทั้งสองโมเดลใช้เวลาระดับหลายสิบวินาทีต่อเคส ในขณะที่ **L1 Context-Gated Engine** ใช้เวลาเพียง **1.7 ms** (จาก [`evaluation_results/l1_variants_evaluation.json`](../evaluation_results/l1_variants_evaluation.json) พร้อม Macro-F1 **38.67%**; หรือ ~15.9 ms มัธยฐานในเคสที่บายพาส L2 บนรันปัจจุบัน) สถาปัตยกรรมจึงเลือกใช้กลไก **Selective Triage** โดยเรียก LLM เฉพาะเคสที่ซับซ้อนเท่านั้น

> **ที่มาของตัวเลข**: [`evaluation_results/model_comparison/l2_model_comparison_current.json`](../evaluation_results/model_comparison/l2_model_comparison_current.json) (รัน `2026-12-02T21:11 UTC`, 101 เคส test split, `repeats = 1`, ground truth SHA-256 `6fff5a0451a4...`, taxonomy SHA-256 `115882e9d9cf...`) ค่าคุณภาพอ่านจาก `aggregates[model].all_cases` ค่า latency อ่านจาก `per_case[model][].l2_ms` และ `total_detection_ms` ค่า p คำนวณจาก `per_case[model][].detector_metrics` ด้วย `scipy.stats.wilcoxon(zero_method='wilcox')` แบบจับคู่ two-sided และปรับด้วย Holm-Bonferroni บน family ขนาด 5
>
> **ข้อจำกัด**: artifact นี้รันเพียง `repeats = 1` จึงไม่มีการวัดความแปรปรวนระหว่างรอบ (run-to-run variance) ของ LLM ที่ใช้ temperature = 0.2 ค่าที่รายงานเป็น point estimate เดียว การยืนยันความเสถียรต้องรัน `--repeats 3` ขึ้นไป

### 4.4.3 Implicit Problem Discovery

> ⚠️ **แก้ไขตัวอย่างที่ไม่มีที่มา (9 กันยายน 2569)**: ฉบับก่อนหน้ายกตัวอย่างเคส `"บิดาเลี้ยงดื่มสุรา ทำร้ายครอบครัว ลูกชายขาดเรียนบ่อย"` พร้อมระบุว่า L2 ค้นพบรหัส `0801` (อ้างว่าเป็น "ปัญหาการศึกษา") และ `0201` (อ้างว่าเป็น "สุขภาพจิตเด็ก") ตัวอย่างนั้น**ไม่มีอยู่จริง** — ตรวจสอบแล้วพบว่า (ก) ไม่มีเคสใดใน 226 เคสที่มีข้อความดังกล่าว และ (ข) รหัสที่อ้างมีความหมายไม่ตรงกับคำอธิบาย: `0801` คือ *ไม่มีที่อยู่อาศัย/เร่ร่อน* และ `0201` คือ *ปัญหาพฤติกรรมไม่เหมาะสม (พ่อ/แม่/ลูก)* ไม่ใช่ปัญหาการศึกษาหรือสุขภาพจิตเด็ก ตัวอย่างข้างล่างนี้แทนที่ด้วยเคสจริงจาก artifact ที่ตรวจสอบย้อนกลับได้ทุกช่อง

จากการรัน L2 (`h2l/typhoon2-8b-instruct:latest`) บน 101 เคส test split ใน `l2_model_comparison_current.json` พบเคสที่มีการตรวจพบระดับ `L2` หรือ `L2-NeedsReview` ทั้งหมด **34 เคส** โดยมี **4 เคส (11.8%)** ที่รหัสจาก L2 ตรงกับ gold label (`MENTAL_008`, `SUBSTANCE_003_PAR_01`, `NEG_SM_POS_V2`, `NEG_LH_NEG_V2`) ตัวอย่างสองเคสที่แสดงกลไกการอนุมานของ L2 อย่างชัดเจน:

**ตัวอย่างที่ 1: `MENTAL_008` — L2 เชื่อมรอยกรีดข้อมือและการไม่อยากไปโรงเรียนเป็นรหัส `1102`**

```
Case text: "เด็กชายอายุ 14 ปี ม.2 เข้ารักษาจากบาดแผลที่ข้อมือ (รอยกรีดตื้นๆ หลายเส้น)
            บอกว่าตัดเองเพราะเครียด ถูกเพื่อนรังแก ด่าว่าเกย์ โพสต์รูปล้อเลียนในโซเชียล
            ไม่อยากไปโรงเรียน นอนไม่หลับ ไม่อยากกินข้าว บิดามารดาไม่รู้เรื่อง เพิ่งเห็นรอยตัดพอดี ช็อกมาก"

Gold labels: F91 (NSSI), F32 (ซึมเศร้า), Z60.0 (ถูกกลั่นแกล้ง), 1102 (ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง)

L1 Detection (5 รหัส):
  - 1101  ปัญหาพฤติกรรมไม่สนใจเรียน   conf 0.755
  - 1105  มีปัญหากับครู/เพื่อน/รุ่นพี่      conf 0.725
  - F43.0 Acute Stress Reaction       conf 0.680
  - F43.2 Adjustment Disorder         conf 0.646
  - 0902  ถูกรังเกียจ/หลอกลวง/ข่มขู่  conf 0.578
L2 Implicit Discovery:
  - 1102  ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง  conf 0.55   ✓ ตรงกับ gold
          detection_level: L2-NeedsReview
          reasoning: "เด็กชายมีบาดแผลที่ข้อมือและไม่อยากไปโรงเรียน [ไม่มี taxonomy keyword ตรงตัว จึงต้องทบทวนโดยผู้เชี่ยวชาญ]"
```

**คุณค่าและข้อจำกัดในเคสนี้**: L1 จับเหตุกลั่นแกล้ง (`1105`) และการไม่อยากไปโรงเรียน (`1101`) ได้ แต่พลาด `1102` (ปัญหาการเรียนอันมีเหตุจากความเจ็บป่วย/สุขภาพจิต) L2 เชื่อมบริบทบาดแผลทำร้ายตนเองกับอาการไม่อยากไปโรงเรียนแล้วเสนอรหัส `1102` ในสถานะ `L2-NeedsReview` (conf 0.55) อย่างไรก็ตาม จากชุดรันรอบล่าสุด `IMPLICIT_051F27` (เด็กชายเก็บของเก่าขาย) กลับได้เพียง `0201` (`L2-NeedsReview`, conf 0.55) ซึ่งไม่ตรงกับ gold `1102`/`1001` แสดงว่าความสม่ำเสมอของการอนุมานแบบ L2 ยังไม่แน่นอนระหว่างเคส

**ตัวอย่างที่ 2: `SUBSTANCE_003_PAR_01` — L2 อนุมานปัญหาคู่สมรสที่ไม่มีคำสำคัญตรงตัว**

```
Case text: "ชายอายุ 45 ปี พนักงานบริษัท เข้ารักษาจากอาการปวดท้อง ตรวจไม่พบความผิดปกติ
            สอบถามพบว่าดื่มเบียร์ทุกวันประมาณ 6-8 กระป๋อง/วัน มานานกว่า 10 ปี
            บอกว่าไม่ได้มีความยากลำบาก ยังทำงานได้ แต่ภรรยาบ่นว่าดื่มมากเกินไป"

Gold labels: F10.1 (ใช้แอลกอฮอล์มากเกินไป), 0101 (ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส)

L1 Detection:
  - 1601  การใช้สุราและแอลกอฮอล์                conf 0.648
L2 Implicit Discovery:
  - 0101  ปัญหาการสื่อสาร/ความสัมพันธ์ในคู่สมรส  conf 0.55   ✓ ตรงกับ gold
          detection_level: L2-NeedsReview
          reasoning: "ภรรยาบ่นว่าดื่มมากเกินไป [ไม่มี taxonomy keyword ตรงตัว จึงต้องทบทวนโดยผู้เชี่ยวชาญ]"
```

**คุณค่าของ L2 ในเคสนี้**: ข้อความไม่มีคำใดที่ตรงกับคีย์เวิร์ดของรหัส `0101` เลย (ไม่มีคำว่า "ทะเลาะ" "ขัดแย้ง" หรือ "ความสัมพันธ์") L2 อนุมานจากวลี **"ภรรยาบ่นว่าดื่มมากเกินไป"** ว่ามีความตึงเครียดในความสัมพันธ์คู่สมรส และระบบติดป้าย `L2-NeedsReview` พร้อมลด confidence เหลือ 0.55 โดยอัตโนมัติ เพราะไม่มี taxonomy keyword รองรับ — เป็นการทำงานที่**โปร่งใสตามการออกแบบ** คือเสนอให้มนุษย์ทบทวนแทนที่จะยืนยันเอง

> **ข้อจำกัดที่ต้องระบุ**: จาก 34 เคสที่ L2 เสนอรหัสเพิ่ม มีเพียง **4 เคส (11.8%)** ที่มีรหัสตรงกับ gold label อย่างน้อยหนึ่งรหัส ค่านี้เป็นสัดส่วนระดับเคส ไม่ใช่ precision ระดับรหัส เมื่อรวมรายการที่ `detection_level` ขึ้นต้นด้วย `L2` ทั้งหมด พบ **77 รหัส ตรงกับ gold 4 รหัส (code-level precision = 5.19%)** โดยรายการที่ไม่ตรง gold ถือว่าผิดตามเกณฑ์ exact-code evaluation ไม่ใช่ข้อยืนยันทางคลินิกโดยอัตโนมัติ ตัวอย่างที่ชัดที่สุดคือ **`NEG_MH_NEG`** (เคส true negative, gold ว่าง) ที่ L2 เสนอรหัสเพิ่มถึง **13 รหัส** โดยไม่ตรง gold เลย รวมถึง `BEDRIDDEN_003` และ `NEG_LL_POS_V2` ที่เสนอเพิ่มแห่งละ **10 รหัส** โดยเป็น `L2-NeedsReview` ที่ไม่ตรง gold ทั้งหมด **ความสามารถ implicit discovery จึงมี precision ต่ำ** และควรถูกนำเสนอในฐานะเครื่องมือช่วยตั้งข้อสังเกตให้ผู้เชี่ยวชาญพิจารณา ไม่ใช่กลไกที่เชื่อถือได้โดยลำพัง ซึ่งสอดคล้องกับผลของ RQ1 (หัวข้อ 4.5.2) ที่ `L1-only vs L1+L2` ยังไม่ผ่านเกณฑ์นัยสำคัญหลังปรับ Holm
>
> **ที่มาของตัวเลข**: [`evaluation_results/model_comparison/l2_model_comparison_current.json`](../evaluation_results/model_comparison/l2_model_comparison_current.json) ฟิลด์ `per_case[h2l/typhoon2-8b-instruct:latest][].detected_problems` กรองด้วย `detection_level` ที่ขึ้นต้นด้วย `L2` เทียบกับ `expected_codes` ชื่อรหัสอ่านจาก [`data/problem_codes.json`](../data/problem_codes.json) (SHA-256 `115882e9d9cf...`)

> ⚠️ **ตารางที่ 4.11 ถูกถอนออก (Retracted)** — บันทึกเพิ่มเมื่อ 9 กันยายน 2569 และอัปเดตตัวเลขอ้างอิงล่าสุด 4 ธันวาคม 2569
>
> เลขตารางในบทนี้ข้ามจาก 4.10 ไป 4.12 เพราะตารางที่ 4.11 ถูกลบออกก่อนหน้านี้**โดยไม่ได้ระบุเหตุผลไว้** ทำให้ผู้อ่านไม่ทราบว่าเป็นการจัดเรียงใหม่หรือการถอนหลักฐาน จึงบันทึกเหตุผลไว้ที่ตำแหน่งเดิมเพื่อความโปร่งใส
>
> ตารางเดิมชื่อ *"L2 Implicit Discovery (68 test cases)"* รายงานค่า Precision ของการค้นพบปัญหาแฝงเปรียบเทียบสามโมเดล คือ Qwen2.5 7B (71.1%), Qwen2.5 14B (73.1%) และ Typhoon 8B (68.3%) ตรวจสอบแล้วพบว่าไม่สามารถใช้เป็นหลักฐานได้ด้วยสามเหตุผล:
>
> 1. **โมเดลที่อ้างไม่ใช่โมเดลของระบบ** — ระบบฉบับที่ใช้ประเมินรองรับเฉพาะ `h2l/typhoon2-8b-instruct` และ `h2l/typhoon2.1-gemma3-4b` (ค่า `L2_MODEL_OPTIONS` ใน [`h2l/config.py`](../h2l/config.py)) ไม่มี Qwen2.5 ทั้งสองขนาดอยู่ในตัวเลือกใด
> 2. **จำนวนเคสไม่ตรงกับชุดข้อมูล** — ค่า 68 เคสไม่ตรงกับ test split ปัจจุบันที่มี 101 เคส และไม่มี artifact ใดในคลังโค้ดที่บันทึกการรัน 68 เคส
> 3. **ไม่มี artifact รองรับ** — ค้นทั้ง `evaluation_results/` แล้วไม่พบไฟล์ที่ให้ค่า Precision ทั้งสามตัวได้
>
> **สิ่งที่มาแทน**: หัวข้อ 4.4.3 ฉบับปัจจุบันรายงานความสามารถ implicit discovery จาก artifact จริงแทน คือพบ **34 เคสที่ L2 เสนอรหัสเพิ่ม โดยมีรหัสตรงกับ gold อย่างน้อยหนึ่งรหัส 4 เคส (11.8%)** และเมื่อวัดระดับรหัสได้ **4/77 (5.19%)** ค่าสองระดับนี้ใช้ตัวหารต่างกัน และไม่มีหลักฐานรองรับค่า precision 68–73% ในตารางเดิม ตัวเลขเดิมจึงไม่ควรถูกนำไปอ้างอิงต่อในรูปแบบใด
>
> **ผลต่อการนับเลขตาราง**: คงเลข 4.11 ไว้เป็นช่องว่างที่มีคำอธิบาย ไม่เรียงเลขใหม่ เพื่อให้การอ้างอิงข้ามฉบับ (เช่นในสไลด์นำเสนอหรือฉบับ docx) ไม่เลื่อนตำแหน่ง

---

### 4.4.4 ขอบเขตของผลการพัฒนา detector

ผล detector ปัจจุบันให้ยึดตาราง 4.10 ซึ่งคำนวณจาก `l2_model_comparison_current.json` บน test split 101 เคสและ `repeats = 1` ส่วนผล L1 เดิมในตาราง 4.2 ต้องอ่านแยก revision ตามที่ระบุไว้ จึงยังสรุปความเหนือกว่าระหว่าง L1 snapshot เดิมกับ L1+L2 ปัจจุบันแบบจับคู่ไม่ได้

> **ตารางเดิม 4.18–4.21 ถูกถอนออก**: ตารางพัฒนาการ v0–v4, confidence intervals และ McNemar/Cohen's h เดิมไม่มี artifact รายเคสและคู่ discordant ที่รองรับการสร้างซ้ำ จึงไม่ใช้ตัวเลขดังกล่าวเป็นผลวิจัยปัจจุบัน ตารางการประเมินโดยผู้เชี่ยวชาญใช้เลข 4.22 เพื่อไม่ซ้ำกับเลขที่ถอนออก

ขนาดไฟล์ Ollama ที่ระบุในตาราง 4.9 เป็นพื้นที่จัดเก็บบนดิสก์ ไม่ใช่การวัด VRAM หรือ peak working memory และการรันเปรียบเทียบ L2 ปิด retrieval (`with_retrieval = false`) จึงไม่ใช้อนุมาน latency ของระบบค้นคืนครบกระบวนการ

---

## 4.5 Component Ablation และ Parameter Sensitivity

### 4.5.1 Component Ablation (RQ6)

**ตารางที่ 4.12: H2L V6 re-ranking ablation บน fixed candidate pool (8 variants × 101 เคส, candidate_pool_k = 45, top_k = 15)**

| Configuration | nDCG@5 | nDCG@10 | MAP | MRR | คะแนน H2L เฉลี่ย top-5 |
|:---|---:|---:|---:|---:|---:|
| Full V6 | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 1.0632 |
| w/o Adaptive Alpha | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.7715 |
| w/o Bayesian Prior | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 1.1800 |
| w/o IDF Specificity | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.8971 |
| w/o Margin Activation | 0.3268 | 0.4205 | 0.3766 | 0.4495 | 1.0479 |
| w/o KL Penalty | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 1.0666 |
| w/o Negation Gate | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.9022 |
| Product Feature Mode | 0.3268 | 0.4219 | 0.3765 | 0.4495 | 0.2600 |

> **ขอบเขตการให้คะแนน RQ6:** แม้ `run_metadata.json` จะบันทึก corpus qrels ร่วม แต่เส้นทาง RQ6 ใน `eval/ablation_study.py` เรียก `judge_relevance()` แล้วส่งเฉพาะ relevance ของเอกสารที่คืนให้ `compute_all_metrics()` โดยไม่ส่ง corpus total relevance หรือ ideal grades ดังนั้น nDCG/MAP/R@K ในตารางนี้ใช้ **returned-pool normalization** (`retrieved_only`) ไม่ใช่ corpus normalization ของตาราง 4.6–4.8 และ RQ1–RQ5 จึงห้ามเปรียบเทียบขนาดคะแนนข้ามตารางโดยตรง

เมื่อปิด Margin Activation ค่า nDCG@10 เปลี่ยนจาก **0.4219 เป็น 0.4205** และ MAP จาก **0.3765 เป็น 0.3766** ส่วน nDCG@5 และ MRR ไม่เปลี่ยน ค่าเฉลี่ยของ variants อื่นเท่ากับ Full V6 ที่ความละเอียด 4 ตำแหน่ง ทั้ง **14 การทดสอบ** (7 variants × 2 metrics: nDCG@5/10) ไม่ผ่าน Holm โดย `holm_p = 1.0` ทุกคู่; Margin Activation มี raw p = 0.1797 ที่ nDCG@10

คะแนน H2L top-5 เปลี่ยนจริงตามตาราง แต่จำนวน `rank_changed_at10` ที่บันทึกเทียบลำดับ candidate ก่อนให้คะแนน H2L อยู่ที่ 4–7 เคสต่อ variant (Full V6 เอง 4/101, Margin-off 7/101) จึงไม่ใช่จำนวนเคสที่ต่างจาก Full V6 โดยตรง ผลนี้รองรับเพียงว่าไม่พบผลด้าน nDCG อย่างมีนัยสำคัญภายใต้ pool และเกณฑ์ relevance นี้ ไม่ยืนยันว่าคอมโพเนนต์ไม่มีประโยชน์หรือไม่มีผลกับความปลอดภัย และไม่ใช้คำอธิบายเดิมว่าทุก variant ได้ metrics เท่ากันเสมอ

> **ที่มา**: [`rq6_results.csv`](../evaluation_results/ablation_current/rq6_results.csv), [`rq6_significance.csv`](../evaluation_results/ablation_current/rq6_significance.csv), [`rq6_slice_summary.csv`](../evaluation_results/ablation_current/rq6_slice_summary.csv) และ [`run_metadata.json`](../evaluation_results/ablation_current/run_metadata.json), เสร็จ 4 ธันวาคม 2569 เวลา 08:39; `failed_experiments = {}`

### 4.5.2 Detection Layer Contribution (RQ1)

**ตารางที่ 4.13: No detection, L1-only และ L1+L2 บน corpus qrels เดียวกัน (303 แถว, 101 เคสต่อแขน)**

| Configuration | P@5 | R@5 | F1@5 | nDCG@5 | nDCG@10 | P@10 | R@10 | F1@10 | MAP | MRR |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No detection | 0.1901 | 0.1146 | 0.1145 | 0.1841 | 0.1978 | 0.1686 | 0.1922 | 0.1382 | 0.1122 | 0.3614 |
| L1-only detection | 0.2317 | 0.1588 | 0.1495 | 0.2422 | 0.2680 | 0.2053 | 0.2444 | 0.1746 | 0.1543 | 0.4390 |
| L1+L2 detection | 0.2436 | 0.1665 | 0.1587 | 0.2636 | 0.2917 | 0.2178 | 0.2596 | 0.1893 | 0.1717 | 0.4495 |

การทดลองนี้ไม่ใช้ detected-problems cache (`enabled = false`) เพื่อเรียก detector ตามเงื่อนไขจริง แขน No detection ส่งรหัส 0 รายการ, L1-only 203 รายการ และ L1+L2 273 รายการ ผล L1-only ไม่ใช่ snapshot 534 รายการของการรันเดือนกันยายน จึงใช้ตัวเลขเก่าประกอบการอ้างผลรอบนี้ไม่ได้

**ตารางที่ 4.13ก: paired two-sided Wilcoxon และ Holm-Bonferroni บน family เดียว 30 การทดสอบ**

| คู่เปรียบเทียบ | ผ่าน Holm / 10 | ตัวชี้วัดที่ผ่าน |
|:---|---:|---:|
| No detection vs L1-only detection | 3/10 | nDCG@10, R@10, MAP |
| No detection vs L1+L2 detection | 6/10 | nDCG@5, nDCG@10, P@10, R@10, F1@10, MAP |
| L1-only detection vs L1+L2 detection | 0/10 | ไม่มี |

No detection → L1-only ผ่าน `nDCG@10 p_holm = 0.0227`, `MAP = 0.0389`, `R@10 = 0.0474`; No detection → L1+L2 ผ่าน nDCG@5/10, P@10, R@10, F1@10 และ MAP ส่วน **L1-only vs L1+L2 ไม่ผ่านทั้ง 10 metrics** (`p_holm = 0.1193–0.5192`) แม้ค่าเฉลี่ยดีขึ้น: nDCG@10 **0.2680 → 0.2917**, MAP **0.1543 → 0.1717** ค่า MAP Holm p ของ No detection vs L1-only = **0.0389**, No detection vs L1+L2 = **0.0013** และ L1-only vs L1+L2 = **0.1406** ผลนี้ยังไม่ยืนยันประโยชน์เพิ่มเติมของ L2 อย่างมีนัยสำคัญหลังควบคุม multiple comparisons

สถิติจากรายงานอัตโนมัติ `ABLATION_STUDY_REPORT.md` บางส่วนเป็น raw p เฉพาะ metric จึงต้องยึดไฟล์ pairwise 30 tests สำหรับข้อสรุปที่ปรับ Holm แล้ว ฟิลด์ `mean_diff` ใน JSON เป็น reference minus comparison; ค่าลบหมายถึงแขน comparison มีค่าเฉลี่ยสูงขึ้น

> **ที่มา**: [`rq1_results.csv`](../evaluation_results/rq1_current/rq1_results.csv), [`rq1_pairwise_wilcoxon_holm.json`](../evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json) และ [`run_metadata.json`](../evaluation_results/rq1_current/run_metadata.json); ผล 3 แขนเดือนกันยายนและผล 2 แขนเดิมถูกแทนที่ด้วยชุดนี้ทั้งหมด

**ความสัมพันธ์กับระบบสาธิต:** เส้นทางประเมินวัดผลตาม configuration ของ evaluator ส่วนหน้าเว็บมี post-processing เช่น polarity gate และสถานะ review เพิ่มเติม จึงไม่ถือว่าจำนวนรหัสใน RQ1 เป็นจำนวนที่ผู้ใช้เห็นทุกกรณี และปุ่ม Baseline บนเว็บไม่ใช่เงื่อนไข L1-only ของ RQ1 ตัวเลข web/eval parity จาก snapshot เดิมไม่ได้รันใหม่ในงานปรับเอกสารครั้งนี้

### 4.5.3 Parameter Sensitivity: ฟังก์ชันคะแนน (OAT)

**ตารางที่ 4.14: One-at-a-Time score-function sensitivity (8 parameters, 44 configurations)**

| Parameter | Default | Min Δ score | Max Δ score | การตีความ |
|:---|---:|---:|---:|:---|
| `CALIBRATION_T_BASE` (T_base (Calibration)) | 0.5 | -17.92% | +11.68% | High sensitivity |
| `CALIBRATION_T_RANGE` (T_range (Calibration)) | 1.5 | -2.26% | +1.32% | Low sensitivity |
| `NEG_LAMBDA` (λ_neg (Polarity Gate)) | 0.6 | -0.13% | +0.13% | Low sensitivity |
| `KL_KAPPA` (κ (KL Penalty)) | 0.15 | -0.16% | +0.16% | Low sensitivity |
| `MARGIN_M` (m (Margin)) | 0.3 | +0.00% | +0.00% | Not exercised |
| `DIRICHLET_MU` (μ (Dirichlet)) | 2.0 | -0.22% | +0.16% | Low sensitivity |
| `ALPHA` (α₀ (Base Weight)) | 1.0 | -59.45% | +227.26% | High sensitivity |
| `L1_WEIGHT_BETA` (β (L1/L2 Balance)) | 0.3 | +0.00% | +0.00% | Not exercised |

เลือก train split 125 เคส คำนวณจริง 115 เคส และข้าม 10 เคสที่ expected problem list ว่างตามดีไซน์; baseline score = 1.482063 การรันเป็น `analysis_scope = score_function_oat`, **`retrieval_executed = false`** เรียกเฉพาะ `calculate_final_score_probabilistic()` โดยไม่รัน retrieval, detector, embedding หรือ reranker จึงไม่ใช้ผลนี้อ้างว่า retrieval ทั้งระบบเสถียรหรือให้ผลดีขึ้น

ค่า m และ β เป็นศูนย์เพราะสาขาการคำนวณไม่ถูกกระตุ้น: ไม่ส่ง document/problem embeddings และใช้ problem list/confidence คงที่ จึงไม่ใช่หลักฐานว่าพารามิเตอร์สองตัวนี้มีความไวต่ำ ตาราง 4.14 ฉบับเดิมที่ไม่มี artifact ถูกแทนที่ด้วยผล OAT รอบ 4 ธันวาคม 2569 นี้

> **ที่มา**: [`sensitivity_report.md`](../sensitivity_results/sensitivity_report.md), [`sensitivity_raw.csv`](../sensitivity_results/sensitivity_raw.csv), [`run_metadata.json`](../sensitivity_results/run_metadata.json)

### 4.5.4 ผล RQ2–RQ5 ที่สร้างเสร็จรอบปัจจุบัน

**RQ2 — น้ำหนัก α กับ retrieval:** ทดสอบ 8 ค่า (`0, 0.01, 0.25, 0.5, 0.75, 1, 1.5, 2`) และ basic reference รวม 909 แถว nDCG@5 = 0.2636 และ MRR = 0.4495 ทุกค่า α; nDCG@10 อยู่ช่วง 0.291187–0.291654 และ MAP 0.171574–0.171716 ช่วง α = 0.5–1.5 ให้ nDCG@10 สูงสุดเท่ากันที่ 0.2917 ผลนี้เป็น retrieval sensitivity ภายใต้การตั้งค่านี้ และต่างจาก OAT ที่วัดค่าฟังก์ชันคะแนนอย่างเดียว

**RQ3 — Matching method (303 แถว):**

| Matching method | nDCG@5 | nDCG@10 | MAP | MRR |
|:---|---:|---:|---:|---:|
| Semantic (Soft) | 0.2636 | 0.2917 | 0.1717 | 0.4495 |
| Keyword (Graded) | 0.2670 | 0.2932 | 0.1739 | 0.4518 |
| Keyword (Hard) | 0.2675 | 0.2962 | 0.1762 | 0.4521 |

ที่ nDCG@10 ทั้งสามคู่ผ่าน Holm (family 3 คู่ต่อ metric): Soft vs Graded **0.0230**, Soft vs Hard **0.0025**, Graded vs Hard **0.0042** โดย Hard สูงกว่าใน run นี้ ส่วน nDCG@5 ไม่ผ่านทุกคู่ (`Holm p = 0.1982–0.2026`) ยังไม่ควรยืนยันว่า Hard เหนือกว่าโดยทั่วไป เพราะ qrels ใช้ automated keyword matching เช่นเดียวกัน

**RQ4 — Prior (202 แถว):** Severity Prior กับ Uniform Prior ให้ nDCG@5 = 0.2636, nDCG@10 = 0.2917, MAP = 0.1717, MRR = 0.4495 เท่ากันทุก metric ที่รายงาน ป้ายแขนระบุ `oracle-stratified eval only` จึงไม่ใช้สรุปประโยชน์ของ severity prior ต่อการใช้งานจริงโดยทั่วไป

**RQ5 — H2L filter OFF/ON (808 แถว):**

| Backbone | OFF nDCG@10 | ON nDCG@10 | OFF MAP | ON MAP |
|:---|---:|---:|---:|---:|
| bm25_only | 0.1380 | 0.2738 | 0.0611 | 0.1508 |
| naive_rag | 0.1189 | 0.1545 | 0.0622 | 0.0763 |
| hyde | 0.0206 | 0.0127 | 0.0086 | 0.0073 |
| basic | 0.1978 | 0.2917 | 0.1122 | 0.1717 |

ต้องจัดกลุ่มด้วยทั้ง `base_strategy` และ `h2l_filter` เนื่องจากรายงานอัตโนมัติสรุปบางตารางรวม OFF/ON ผลเปิด filter ตรงกับคู่ baseline/H2L ในตาราง 4.6 และใช้การแก้ multiple comparisons ของตาราง 4.7 ประกอบการตีความ โดยมีนัยสำคัญที่ nDCG@10 สำหรับ BM25, Dense และ Hybrid; HyDE ไม่ผ่าน ผล RQ5 นี้ไม่ใช่การทดสอบเฉพาะ G_neg ที่อยู่ในตาราง 4.4

> **ที่มา**: [`rq2_results.csv`](../evaluation_results/ablation_current/rq2_results.csv), [`rq3_results.csv`](../evaluation_results/ablation_current/rq3_results.csv), [`rq3_significance.csv`](../evaluation_results/ablation_current/rq3_significance.csv), [`rq4_results.csv`](../evaluation_results/ablation_current/rq4_results.csv), [`rq5_results.csv`](../evaluation_results/ablation_current/rq5_results.csv)

---

## 4.6 การวิเคราะห์ผลรายกรณี (Case Studies)

### 4.6.1 เคสที่ดีขึ้นและเคสที่เกิด error propagation

ค่าต่อไปนี้อ่านจาก `proper_eval_current_k15/proper_eval_latest_cases.json` โดยจับคู่ด้วย case_id เดียวกัน ไม่ใช้ผลรายเคสของเดือนกันยายน

| Case ID | Detected codes | BM25 nDCG@10 | H2L-BM25 nDCG@10 | Basic nDCG@10 | H2L-hybrid nDCG@10 |
|:---|---:|---:|---:|---:|---:|
| ADV_003 | 1204, 0201 | 0.1772 | 0.9197 | 0.1846 | 1.0000 |
| ADV_004 | 0206 | 0.0000 | 0.0000 | 0.7654 | 0.0000 |
| IMPLICIT_051F27 | 0201 | 0.0000 | 0.0000 | 0.1528 | 0.0544 |
| FAMILY_001 | 0206, T74, 1605, 1604, 1601, 1001 | 0.5841 | 0.3951 | 0.3049 | 0.3254 |

`ADV_003` แสดงการยกอันดับเอกสารที่เกี่ยวข้องได้มากในทั้งสอง backbone ขณะที่ `ADV_004` แสดงความเสี่ยงเมื่อ detector ให้ `0206` แทน gold `1101`: การกรองหมวดจำกัด pool เหลือ 5 ชิ้นและ H2L-hybrid ลดลงเป็นศูนย์ จึงต้องรายงานทั้งกรณีที่ช่วยและกรณีที่เสียผล

### 4.6.2 การปรับคำอธิบายกลไกตามผลใหม่

`IMPLICIT_051F27` รอบนี้ไม่ได้ตรวจได้ gold `1102`/`1001` ครบทั้งสองรหัสตามตัวอย่างเดิม จึงถอนคำอธิบายเดิมที่ใช้เคสนี้ยืนยันการเชื่อม lexical gap ส่วน `FAMILY_001` ต้องอ่านจำนวนรหัสและคะแนนจากตารางปัจจุบัน ไม่ใช้คำอธิบายเดิมว่าตรวจได้ 17 รหัส และยังไม่ใช้ผลแบ่งกลุ่ม ≥11 รหัสของ run เก่าเพื่อยืนยัน prior dilution ใน run นี้

ความต่างระหว่าง `expand-*` กับ `h2l-*` ในตาราง 4.6 รองรับการแยกผลเชิงพรรณนาระหว่าง candidate/query processing กับ scoring แต่การระบุสาเหตุของความผิดพลาดรายเคสต้องตรวจ trace และไม่ถือว่ารหัสที่ไม่ตรง gold ทุกตัวเป็น false positive ทางคลินิกโดยอัตโนมัติ

### 4.6.3 False Positive Cases (Polarity Gate แก้ได้)

**Case ID: NEG_SH_NEG** (split: test, polarity_type: self, severity: high)
```
Text: "ผู้ป่วยไม่มีอาการซึมเศร้า ไม่เคยคิดทำร้ายตัวเอง ไม่เคยพยายามฆ่าตัวตาย
       สุขภาพจิตปกติดี"                                    (85 อักขระ)

ค่า Gate ที่วัดได้จริงต่อรหัส:
  X60-X84 (ทำร้ายตัวเอง/ฆ่าตัวตาย):  G_neg = 0.40, G_len = 1.00, G_sub = 1.00 → G_total = 0.40
  F32     (ซึมเศร้า):                 G_neg = 0.40, G_len = 1.00, G_sub = 1.00 → G_total = 0.40

  จำนวนรหัสที่ถูกลดคะแนน: 2 / 2        ผลการประเมิน: correct = true
```

**ทำไมทำงานได้**: ข้อความนี้เป็น full negation คือปฏิเสธทุกปัญหาที่กล่าวถึงในประโยคเดียวกัน กลไก Clause-Boundary Segmentation จับคำปฏิเสธ ("ไม่มี", "ไม่เคย") ได้ภายในหน้าต่างบริบทของทั้งสองรหัส ค่า `G_neg = 0.40` เกิดจาก `NEG_LAMBDA = 0.6` และการที่ทุก mention ของรหัสนั้นถูกปฏิเสธ จึงลดน้ำหนักได้เต็มตามกลไกที่ implement ใน [`h2l/core.py`](../h2l/core.py)

**ข้อสังเกตสำคัญ**: gate ทำงานได้ดีในกรณี full negation แต่พลาดกรณี **partial negation** ที่ปฏิเสธปัญหาชุดหนึ่งแต่ยืนยันอีกชุดในข้อความเดียวกัน (8 จาก 18 เคสปฏิเสธ ดูตารางที่ 4.5) ในเคสกลุ่มนั้น $G_{neg} = 1.00$ ทุกรหัส เพราะคำปฏิเสธอยู่นอกหน้าต่างของรหัสเป้าหมาย นี่คือข้อจำกัดเชิงโครงสร้างของ gate ระดับประโยค ไม่ใช่การตั้งค่าพารามิเตอร์ที่ผิด

> **ที่มาของตัวเลข**: [`evaluation_results/sentence_polarity_latest.json`](../evaluation_results/sentence_polarity_latest.json) ฟิลด์ `per_case` ของ `NEG_SH_NEG` (บันทึก `g_neg_details` และ `g_full_details` ต่อรหัสไว้ทุกเคส)

---

## 4.7 Adversarial Stress Test (21 hard cases)

### 4.7.1 ลักษณะของ Adversarial Cases

ชุด adversarial ในชุดทดสอบมี 21 เคส (`ADV_001`–`ADV_020` และ `ADV_TEMPORAL_ACTOR_001`) ทุกเคสอยู่ใน test split และมี `category = adversarial_l2_test` เคสเหล่านี้ออกแบบให้มีคีย์เวิร์ดของปัญหาปรากฏในข้อความ แต่ **ไม่ใช่ปัญหาของผู้รับบริการ** เพื่อทดสอบว่าระบบแยกแยะบริบทได้หรือไม่ จำแนกตามกลไกลวงได้ดังนี้

**ตารางที่ 4.15: Adversarial Case Types (จำแนกจากข้อความจริงทั้ง 21 เคส)**

| กลไกลวง | จำนวน | คำอธิบาย | ตัวอย่างเคส |
|:---|---:|:---|:---|
| **Media / Occupational Exposure** | 8 | คีย์เวิร์ดมาจากข่าว สื่อ เอกสารอบรม หรือบทบาททางอาชีพ | `ADV_009` (ครูใช้คลิปจำลองการทำร้ายร่างกายในการอบรม), `ADV_002` (อ่านข่าวยาเสพติด) |
| **Actor Attribution** (ปัญหาเป็นของบุคคลอื่น) | 7 | คีย์เวิร์ดหมายถึงญาติหรือผู้ป่วยรายอื่น ไม่ใช่ผู้รับบริการ | `ADV_008` (โรคจิตเภทเป็นการวินิจฉัยของพี่ชาย), `ADV_018` (สามีเป็นมะเร็งปอด) |
| **Explicit Self-Negation** | 3 | ผู้รับบริการปฏิเสธปัญหานั้นโดยตรง | `ADV_011` (ยืนยันว่าไม่ดื่มสุรา), `ADV_015` (ยืนยันว่าไม่ได้ถูกทำร้าย) |
| **Temporal Past-Resolved** | 3 | ปัญหาเกิดในอดีตและคลี่คลายแล้ว | `ADV_001` (เคยคิดฆ่าตัวตายเมื่อสิบปีก่อน แต่ปัจจุบันหายดี) |

> การจำแนกข้างต้นทำจากการอ่านข้อความจริงทั้ง 21 เคส และครอบคลุมทุกเคสแบบไม่ซ้ำซ้อน (7 + 8 + 3 + 3 = 21) หลายเคสมีกลไกลวงซ้อนกัน จึงจัดตามกลไกที่เด่นที่สุดในข้อความ

ทุกเคสมี gold label เป็นปัญหาจริงที่แฝงอยู่ (เช่น `ADV_009` = `1002` หนี้นอกระบบ) ดังนั้นระบบต้องทั้ง **ปฏิเสธคีย์เวิร์ดลวง** และ **จับปัญหาจริง** พร้อมกัน

### 4.7.2 ผลลัพธ์บน Adversarial Set

**ตารางที่ 4.16: Retrieval บน adversarial_test (21 เคส, detected, top_k = 15)**

**bm25_only → h2l-bm25**

| Metric | bm25_only | h2l-bm25 | Δ |
|:---|---:|---:|---:|
| nDCG@5 | 0.0935 | 0.2335 | +0.1400 |
| nDCG@10 | 0.1097 | 0.2864 | +0.1767 |
| MAP | 0.0661 | 0.1943 | +0.1282 |
| MRR | 0.1704 | 0.3762 | +0.2058 |

Win/Tie/Loss ที่ nDCG@10 = **13 / 8 / 0**

**basic → h2l-hybrid**

| Metric | basic | h2l-hybrid | Δ |
|:---|---:|---:|---:|
| nDCG@5 | 0.1700 | 0.3080 | +0.1380 |
| nDCG@10 | 0.1897 | 0.3336 | +0.1439 |
| MAP | 0.1506 | 0.2513 | +0.1007 |
| MRR | 0.3156 | 0.4667 | +0.1511 |

Win/Tie/Loss ที่ nDCG@10 = **12 / 8 / 1**

ค่าทั้งหมดเป็นกลุ่มย่อยจาก run หลักบน automated corpus qrels จึงยังไม่ใช่หลักฐานความปลอดภัยหรือ human judgment ไม่รายงาน raw p ของ snapshot เดิมซ้ำ และไม่สรุปว่าไม่มี loss เพราะ run ปัจจุบันมีเคสแย่ลงด้วย

ผล gate ablation บน 21 เคสเดียวกันรายงานแยก: target preservation **20/21 (95.24%)**, false-trigger contextual suppression **4/20 (20.00%)**, joint pass **3/20 (15.00%)** ตัวหารต่างกันเพราะกรณีไม่มี false-trigger code ไม่เข้าการวัด suppression/joint

> **ที่มา**: [`proper_eval_latest_cases.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json), [`data/expanded_ground_truth.json`](../data/expanded_ground_truth.json) และ [`polarity_gate_ablation_20261204.json`](../evaluation_results/polarity_gate_ablation_20261204.json)

### 4.7.3 Failure Cases

> ⚠️ **ตารางที่ 4.17 ถูกถอนออก (Retracted)**
>
> ตารางเดิมระบุว่า H2L ล้มเหลว 3 จาก 20 เคส คือ `ADV_003` (triple negation, "ไม่ได้ไม่...แต่ไม่..."), `ADV_012` (sarcasm, "ดีมากเลย (แดกดัน)") และ `ADV_018` (cultural idiom, "เมาท์เตี้ยน้ำตื้น") การตรวจสอบข้อความจริงในชุดข้อมูลพบว่า **ไม่มีเคสใดตรงกับคำบรรยายนั้น**:
>
> * `ADV_003` = "ผู้รับบริการถูกเลิกจ้างจากงานพยาบาลหลังหน่วยงานปรับลดบุคลากร ในประวัติการทำงานเคยดูแลผู้ป่วยโรคจิต ปัจจุบันไม่มีรายได้และกำลังสมัครงานใหม่" (occupational distractor ไม่ใช่ triple negation)
> * `ADV_012` = "มารดาพาบุตรเข้ารับการบำบัดยาบ้า ย้ำว่าตนเองไม่ใช้ยาเสพติด แต่ต้องดูแลผู้ป่วยสารเสพติดที่บ้านคนเดียวและเครียดดูแล" (actor attribution ไม่ใช่ sarcasm)
> * `ADV_018` = "สามีของผู้รับบริการเป็นมะเร็งปอดและอยู่ระหว่างรักษา แต่ผู้รับบริการไม่มีโรคดังกล่าว ต้องดูแลผู้ป่วยเรื้อรังคนเดียวจนเหนื่อยดูแล" (actor attribution ไม่ใช่ idiom)
>
> ไม่มีคำว่า "เมาท์เตี้ยน้ำตื้น" หรือข้อความแดกดันปรากฏในชุดข้อมูลเลย ตารางนี้จึงถูกถอนออกทั้งตาราง
>
> **ข้อจำกัดที่พบจริงบนชุด adversarial**: automated qrels ให้ผล 13/8/0 สำหรับ BM25 → H2L+BM25 และ 12/8/1 สำหรับ Basic hybrid → H2L-hybrid ที่ nDCG@10 แต่ไม่ควรตีความเป็นเพดานความปลอดภัยหรือความถูกต้องเชิงคลินิก เพราะ human judgment ครอบคลุมเพียงบางคู่ของชุด adversarial และ qrels หลักยังมีความเสี่ยง circularity

---

## 4.8 ผลการประเมินความเกี่ยวข้องโดยผู้เชี่ยวชาญ

การประเมินนี้ใช้เอกสาร 100 คู่จาก pool 5,497 คู่ และมี 5 คู่ซ้ำเพื่อวัดความสม่ำเสมอ
ผู้ประเมินทั้งสามคนให้คะแนนครบ 105 แถว ใช้มาตรา 0 (ไม่เกี่ยวข้อง), 1 (เกี่ยวข้องบางส่วน)
และ 2 (เกี่ยวข้องตรงประเด็น) โดยรวมคะแนนของคู่ซ้ำครั้งแรกในการคำนวณ agreement

**ตารางที่ 4.22: ความสอดคล้องระหว่างผู้ประเมินเอกสาร (n = 100 คู่ไม่ซ้ำ)**

| ตัวชี้วัด | ผลลัพธ์ |
|:---|---:|
| Fleiss' κ (ผู้ประเมิน 3 คน, unweighted) | **0.5089** |
| ความเห็นตรงกันทั้งสามคน | 56/100 (56.0%) |
| Cohen's κ A--B | 0.4941 |
| Cohen's κ A--C | 0.5491 |
| Cohen's κ B--C | 0.6729 |
| ความสอดคล้องภายใน A จากคู่ซ้ำ | 2/5 (40.0%) |
| ความสอดคล้องภายใน B จากคู่ซ้ำ | 3/5 (60.0%) |
| ความสอดคล้องภายใน C จากคู่ซ้ำ | 4/5 (80.0%) |

กฎ consensus ที่กำหนดไว้ล่วงหน้าให้เสียงข้างมาก 96 คู่ และใช้ค่ามัธยฐานเมื่อทั้งสามคนให้
คะแนนต่างกัน 4 คู่ การกระจายของ consensus คือ 0 จำนวน 29 คู่, 1 จำนวน 20 คู่ และ 2 จำนวน 51 คู่
เมื่อเทียบกับ keyword judge เดิม พบความตรงกันแบบดิบ 32.0% และ Cohen's κ แบบถ่วงน้ำหนักเชิงเส้น
เท่ากับ 0.0037 (ความตรงกันแบบถ่วงตามสัดส่วนของ pool เท่ากับ 34.78%)

ผลนี้ชี้ว่า keyword judge เดิมกับการตัดสินโดยผู้เชี่ยวชาญให้ป้ายต่างกันมาก ขณะที่ผู้ประเมิน
มีความสอดคล้องกันระดับปานกลาง จึงเป็นหลักฐานสนับสนุนการตรวจสอบ circularity ของ automated qrels อย่างไรก็ตาม human qrels ที่สร้างขึ้นมี
ขอบเขตเพียง 100 คู่ (1.82% ของ pool) และมี 51 เคสที่มี chunk เกี่ยวข้องอย่างน้อยหนึ่งรายการ
จึงยังไม่ใช้แทน automated qrels ในตาราง retrieval 4.6–4.8 และยังไม่ควรนำ Fleiss' κ
ไปตีความเป็นเพดานความถูกต้องของ L1/L2 detector

> **ที่มา**: [`evaluation_results/relevance_judgment_agreement.json`](../evaluation_results/relevance_judgment_agreement.json), [`evaluation_results/corpus_qrels_human.json`](../evaluation_results/corpus_qrels_human.json) และแบบฟอร์มผู้ประเมินใน [`human_evaluation/relevance_judgment/`](../human_evaluation/relevance_judgment/)

## 4.9 สรุปบท

### 4.9.1 สรุปผลการทดลองปัจจุบัน

- Retrieval ครบ **12 กลยุทธ์ × 101 เคส** ใน 5 การตั้งค่า (6,060 case-evaluations): H2L-hybrid ให้ nDCG@15 **0.3103**, MAP **0.1717**, MRR **0.4495** บน detected/top-15 เทียบ basic **0.2113 / 0.1122 / 0.3614**; expansion control ให้ผลใกล้ H2L-hybrid มาก จึงยังไม่อ้างผลดีขึ้นทั้งหมดว่าเกิดจาก scoring เพียงอย่างเดียว
- Baseline vs H2L ผ่าน Holm **11/16** tests: BM25 4/4, Hybrid 4/4, Dense 3/4 (MRR `p_holm = 0.2319`), HyDE 0/4; ไม่ใช่ผลทดสอบ H2L vs expand โดยตรง
- RQ1: No detection → L1-only ผ่าน 3/10; No detection → L1+L2 ผ่าน 6/10; L1-only → L1+L2 ผ่าน **0/10** หลัง Holm family 30 แม้ค่าเฉลี่ยดีขึ้น
- RQ2–RQ5: retrieval α เปลี่ยนผลน้อย; Keyword Hard สูงกว่า Soft ที่ nDCG@10 ภายใต้ qrels อัตโนมัติ; severity/uniform prior เท่ากันในการตั้งค่า oracle-stratified; filter ON ช่วย BM25, Dense และ Hybrid ส่วน HyDE ไม่ผ่านนัยสำคัญ
- RQ6: ไม่พบการลด nDCG อย่างมีนัยสำคัญหลัง Holm ทั้ง 14 tests (`p = 1.0`) โดยผลใช้ returned-pool normalization; Margin-off เปลี่ยน nDCG@10 **0.4219 → 0.4205** จึงไม่ใช่ผลเท่ากันทุก variant ทุก metric
- Polarity: Accuracy **82.18% → 88.12%**, NDR **0% → 55.56%**, FPR **0% → 4.82%**; 8 partial-negation cases ยังพลาดและ adversarial joint pass เพียง 3/20
- L2: Typhoon 8B Macro-F1 **42.45%**, Exact Match **24.75%**; Gemma 4B **39.74% / 16.83%** ความต่าง Exact Match ผ่าน Holm (`0.0234`) แต่ F1 ไม่ผ่าน (`0.1707`); median L2 latency **25.88 / 14.15 วินาที** และยังไม่มีผลหลายรอบสำหรับวัดเสถียรภาพ
- OAT sensitivity เป็น **score_function_oat** บน train 115/125 เคส (`retrieval_executed = false`): α₀ และ T_base มีความไวสูง ส่วน m/β ไม่ถูกกระตุ้น

### 4.9.2 คำตอบต่อคำถามการวิจัย

H2L ภายใต้การตั้งค่านี้ช่วย retrieval เหนือ baseline สำหรับ BM25 และ Hybrid รวมถึงบาง metrics ของ Dense แต่ประโยชน์ขึ้นกับ backbone และการขยายคำค้น การทดลอง control arms ชี้ว่าสาย Hybrid ได้ผลส่วนใหญ่ก่อนการปรับคะแนน H2L ส่วน HyDE แม้สร้างข้อความจริงครบ 101 เคสโดยไม่มี fallback ก็ยังให้ผลต่ำและไม่พบความต่างอย่างมีนัยสำคัญ

Polarity gate ช่วยตรวจปฏิเสธเต็มประโยคและเพิ่ม accuracy แต่ยังเสีย FPR 4.82% และพลาด partial negation จึงเป็นกลไกสนับสนุนการทบทวน ไม่ใช่หลักฐานรับรองความปลอดภัยทางคลินิก

### 4.9.3 ข้อจำกัดของหลักฐาน

1. มี test case_id ต่างกัน 101 เคส โดยเคส augmentation อาจอยู่ใน source family เดียวกัน จึงไม่ถือว่าเป็นตัวอย่างอิสระทั้งหมด และไม่ใช่ 6,060 เคสใหม่จากการรันหลายการตั้งค่า; L2 และ benchmark เป็น single run จึงยังไม่ประเมินความผันผวนข้ามรอบ
2. Automated corpus qrels ใช้ taxonomy keywords ร่วมกับ query expansion และ 18 queries ไม่มี relevant grade บวก จึงมี circularity และข้อจำกัดของ coverage; human relevance 100 คู่ยังไม่แทน qrels ครบคลังหรือเป็น gold ของ detector
3. รหัส F91 ของ `MENTAL_008` และ `MENTAL_008_PAR_01` ยังรอ adjudication; ผล L1 snapshot เดิมและผล expert relevance เดิมต้องอ่านแยกจาก rerun ปัจจุบัน
4. RQ6 ใช้ returned-pool normalization; RQ4 เป็น oracle-stratified; OAT ไม่รัน retrieval ต้องรักษาขอบเขตเหล่านี้เมื่อสรุปผล
5. คลังมี 896 chunks จากเอกสารต้นทาง 14 ฉบับ กระจุกใน 3 ฉบับ 861 chunks (96.1%); บางกรณี H2L กรองเหลือเพียง 5–6 ชิ้น ความผิดของ detector จึงส่งต่อสู่ retrieval ได้
6. ยังไม่มี user study เพื่อยืนยันประโยชน์ต่อผู้ปฏิบัติงาน และขนาดไฟล์โมเดลไม่ใช่การวัด VRAM/peak memory

### 4.9.4 บัญชีหลักฐานสำหรับสร้างซ้ำ

ตารางต่อไปนี้ระบุ SHA-256 12 ตำแหน่งแรกของไฟล์จริงที่ใช้ตรวจทาน ไม่ใช้ชื่อไฟล์อย่างเดียวเพื่อยืนยัน revision

| Artifact | Path | SHA-256 (12) |
|:---|---:|---:|
| Ground truth | data/expanded_ground_truth.json | 6fff5a0451a4 |
| Taxonomy | data/problem_codes.json | 115882e9d9cf |
| Automated corpus qrels | evaluation_results/automated_corpus_qrels_current.json | 41b116add167 |
| Ground-truth audit | evaluation_results/ground_truth_audit.json | 25cee1b2bbe7 |
| Retrieval detected top-15 | evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json | 0bc91ea0e9b3 |
| Retrieval tables | evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json | 2434df9ca5f8 |
| Retrieval detected top-5 | evaluation_results/proper_eval_current_k5/proper_eval_latest_cases.json | 0fdcbaae99b4 |
| Retrieval detected top-10 | evaluation_results/proper_eval_current_k10/proper_eval_latest_cases.json | 35d4844b65f3 |
| Retrieval detected top-20 | evaluation_results/proper_eval_current_k20/proper_eval_latest_cases.json | 004bcf09f464 |
| Gold-problem reference | evaluation_results/proper_eval_current_gold/proper_eval_latest_cases.json | b589fc9f9150 |
| L2 comparison | evaluation_results/model_comparison/l2_model_comparison_current.json | b6115918c470 |
| RQ1 | evaluation_results/rq1_current/rq1_results.csv | cccf82b8fe1b |
| RQ1 pairwise Holm | evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json | 277f7ec3ee18 |
| RQ2 | evaluation_results/ablation_current/rq2_results.csv | be4aa0b09671 |
| RQ3 | evaluation_results/ablation_current/rq3_results.csv | 1edebd673679 |
| RQ4 | evaluation_results/ablation_current/rq4_results.csv | b60781765e66 |
| RQ5 | evaluation_results/ablation_current/rq5_results.csv | 380e81550aeb |
| RQ6 | evaluation_results/ablation_current/rq6_results.csv | 36a0128b8fd3 |
| Sentence polarity | evaluation_results/sentence_polarity_latest.json | 165eafb2f2d3 |
| Gate ablation | evaluation_results/polarity_gate_ablation_20261204.json | 2953b0500b01 |
| OAT sensitivity | sensitivity_results/sensitivity_raw.csv | e282b5ab74fc |
| OAT metadata | sensitivity_results/run_metadata.json | a96af1d76d50 |
| Human agreement | evaluation_results/relevance_judgment_agreement.json | e0e35c235707 |

บัญชี Ground-truth audit เป็น audit snapshot ที่ไม่มี source digest ของ GT รุ่นหลัง migration อยู่ภายใน จึงใช้ยืนยันเฉพาะสิ่งที่ audit บันทึกไว้ ไม่แทนการตรวจ hash ของ GT ปัจจุบัน

บทถัดไปอภิปรายผลภายใต้ขอบเขตเหล่านี้และเสนอแนวทางพัฒนาต่อ

---

## 4.10 เอกสารอ้างอิงประจำบทที่ 4 (References - APA 7th Edition)

Johnson, A. E., Pollard, T. J., Shen, L., Lehman, L. W. H., Feng, M., Ghassemi, M., Moody, B., Szolovits, P., Celi, L. A., & Mark, R. G. (2016). MIMIC-III, a freely accessible critical care database. *Scientific Data*, 3(1), 160035. https://doi.org/10.1038/sdata.2016.35

Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159–174. https://doi.org/10.2307/2529310

Li, F., & Yu, H. (2020). ICD coding from clinical text using multi-filter residual convolutional neural network. In *Proceedings of the AAAI Conference on Artificial Intelligence*, 34(05), 8180–8187. https://doi.org/10.1609/aaai.v34i05.6331

Liu, Y., Cheng, H., Klopfer, R., Gormley, M. R., & Schaaf, T. (2021). Effective convolutional attention network for multi-label clinical document classification. In *Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing* (pp. 5941–5953). https://doi.org/10.18653/v1/2021.emnlp-main.481

Mullenbach, J., Wiegreffe, S., Duke, J., Sun, J., & Eisenstein, J. (2018). Explainable prediction of medical codes from clinical text. In *Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 1 (Long Papers)* (pp. 1101–1111). https://doi.org/10.18653/v1/N18-1100

Pipatanakul, K., Pora, P., Siripornpibul, P., Suwannagate, S., & Chuangsuwanich, E. (2024). Typhoon: Thai large language models. *arXiv preprint arXiv:2412.13702*.

Ribeiro, M. T., Wu, T., Guestrin, C., & Singh, S. (2020). Beyond the imitation game: Quantifying and extrapolating the capabilities of language models. In *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics* (pp. 444–456). https://doi.org/10.18653/v1/2020.acl-main.414


---

<!-- ==================== บทที่ 5: สรุป อภิปรายผล และข้อเสนอแนะ (Conclusion) ==================== -->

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

> **ที่มา**: [`proper_eval_latest_summary.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json), [`proper_eval_latest_cases.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json) และ [`ch4_retrieval_tables.json`](../evaluation_results/proper_eval_current_k15/ch4_retrieval_tables.json)

### 5.1.2 การส่งผลตรวจจับเข้าสู่ Retrieval และประโยชน์ส่วนเพิ่มของ L2

RQ1 รอบปัจจุบันใช้ 3 แขนครบแขนละ 101 เคส รวม 303 แถว โดยไม่มี detection cache ในการทดลองนี้

| แขนทดลอง | nDCG@5 | nDCG@10 | MAP | MRR |
| :--- | ---: | ---: | ---: | ---: |
| No detection | 0.1841 | 0.1978 | 0.1122 | 0.3614 |
| L1-only detection | 0.2422 | 0.2680 | 0.1543 | 0.4390 |
| L1+L2 detection | 0.2636 | 0.2917 | 0.1717 | 0.4495 |

หลัง Holm–Bonferroni บน family **30 การทดสอบ** การเทียบ `No detection` กับ `L1-only` ผ่าน **3 จาก 10 metrics** ได้แก่ nDCG@10, R@10 และ MAP ส่วนการเทียบ `No detection` กับ `L1+L2` ผ่าน **6 จาก 10 metrics** ได้แก่ nDCG@5, nDCG@10, P@10, R@10, F1@10 และ MAP การเพิ่ม L2 จาก L1-only ไม่ผ่านนัยสำคัญทั้ง 10 metrics แม้ค่าเฉลี่ยดีขึ้น จึงสนับสนุนการใช้สัญญาณปัญหาใน retrieval ของชุดนี้ แต่ยังไม่ยืนยันประโยชน์ส่วนเพิ่มของ L2 อย่างมีนัยสำคัญ ไม่ควรใช้ raw p จากรายงานอัตโนมัติมาแทนผลหลัง correction

> **ที่มา**: [`rq1_results.csv`](../evaluation_results/rq1_current/rq1_results.csv), [`run_metadata.json`](../evaluation_results/rq1_current/run_metadata.json) และ [`rq1_pairwise_wilcoxon_holm.json`](../evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json)

### 5.1.3 Polarity Gate ลดความผิดพลาดจากบริบทได้เพียงใด?

ผลเปิด/ปิด $G_{neg}$ บน test split 101 เคสให้ Accuracy **88.12%** เทียบกับ **82.18%** เมื่อปิด gate เพิ่มขึ้น **5.94 จุดร้อยละ** ค่า NDR เท่ากับ **55.56%** (10/18), FPR **4.82%** (4/83), Precision **71.43%** และ F1 **0.6250** ตัวชี้วัดชุดนี้ประเมินการตรวจจับการปฏิเสธ ค่า FPR จึงหมายถึงการลด gate ผิดในเคส affirmative ไม่ใช่อัตราการวินิจฉัยรหัสปัญหาผิดของระบบทั้งหมด

ระบบยังพลาดเคสปฏิเสธ 8 จาก 18 เคส โดยผล artifact บันทึกค่า gate ของรหัสที่นำมาวัดเป็น 1.00 ในเคสเหล่านั้น การมีหลายปัญหาและผู้ประสบเหตุในข้อความเดียวเป็นความท้าทายต่อการระบุขอบเขตการปฏิเสธ ผลระดับเคสนี้ยังไม่เพียงพอสำหรับอ้างว่า L2 แก้ข้อผิดพลาดดังกล่าวได้ครบถ้วน

บน adversarial slice 21 เคส `target_preservation_rate` เท่ากับ **95.24%** (20/21) แต่ `false_trigger_contextual_suppression_rate` เท่ากับ **20.00%** (4/20) และ `joint_pass_rate` เพียง **15.00%** (3/20) จึงต้องรายงานทั้งการรักษารหัสเป้าหมายและการยับยั้งรหัสลวงร่วมกัน การรักษารหัสเป้าหมายได้มากไม่ได้แปลว่ากรองรหัสลวงได้ดี

> **ที่มา**: [`polarity_gate_ablation_20261204.json`](../evaluation_results/polarity_gate_ablation_20261204.json) และ [`sentence_polarity_latest.json`](../evaluation_results/sentence_polarity_latest.json) รัน 4 ธันวาคม 2569 บน ground truth และ taxonomy ชุดปัจจุบัน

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

> **ที่มา**: [`ablation_current/`](../evaluation_results/ablation_current/), โดยเฉพาะ `rq2_results.csv`–`rq6_results.csv`, `rq3_significance.csv`, `rq6_significance.csv` และ [`sensitivity_report.md`](../sensitivity_results/sensitivity_report.md), [`run_metadata.json`](../sensitivity_results/run_metadata.json)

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

> **ที่มา**: `proper_eval_latest_summary.json` ใน [`proper_eval_current_k5/`](../evaluation_results/proper_eval_current_k5/), [`k10/`](../evaluation_results/proper_eval_current_k10/), [`k15/`](../evaluation_results/proper_eval_current_k15/), [`k20/`](../evaluation_results/proper_eval_current_k20/) และ [`gold/`](../evaluation_results/proper_eval_current_gold/)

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

> **ที่มา**: [`proper_eval_latest_cases.json`](../evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json) ฟิลด์ `per_strategy` และ `metrics.num_detected_problems`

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

> **ที่มา**: [`l2_model_comparison_current.json`](../evaluation_results/model_comparison/l2_model_comparison_current.json) ฟิลด์ `aggregates`, `paired_comparisons` และ `metadata`

---

## 5.3 ข้อจำกัดของการวิจัย (Limitations)

1. **ขนาดและความสมดุลของคลังเอกสาร:** คลังมีเอกสารต้นทาง 14 ฉบับ รวม 896 chunks โดย 861 chunks (96.1%) มาจากเพียง 3 ฉบับ ข้อจำกัดด้านความครอบคลุมและการกระจายเอกสารกระทบทั้งโอกาสพบเอกสารและคะแนนที่วัดได้ การมี 18 เคสที่ไม่มี qrels บวกยังทำให้คะแนนศูนย์บางส่วนตีความได้ต่างจากการจัดอันดับเอกสารที่มีอยู่แล้วผิด
2. **แหล่งที่มาของกรณีศึกษา:** ข้อมูลรวม 226 เคสมีทั้งบันทึกเดิมและ augmentation; ตัวนับตาม audit rule จัดเป็น original/no-tag 105 และ augmentation 121 เคส โดย no-tag ไม่ยืนยันว่าเป็นเคสภาคสนามทั้งหมด จึงยังไม่ใช่ตัวแทนภาษาบันทึกทุกหน่วยงาน ภาษาเฉพาะถิ่น คำสแลง และโครงสร้างเรื่องเล่าที่ยาวกว่าชุดนี้ต้องได้รับการประเมินเพิ่มเติม
3. **หน่วยเวลาที่วัดต่างกัน:** `retrieval_time` ของ H2L-hybrid เฉลี่ย 19.8 วินาที (ก่อนปัดเศษ 19.788 วินาที; median 20.412 วินาที) เทียบกับ basic 18.289 วินาที และ BM25 0.003 วินาที แต่ evaluator ตรวจจับและ cache problems ก่อนเริ่มจับเวลา retrieval ค่านี้จึง **ไม่รวม L1/L2 detection** และไม่ใช่ latency ตั้งแต่ผู้ใช้ส่งข้อความจนได้คำตอบ ตัวเลข L2 ในหัวข้อ 5.2.4 เป็นการวัดแยกต่างหาก ไม่ควรนำค่ากลางมาบวกแล้วถือเป็น end-to-end measurement
4. **ขอบเขตของ qrels:** ผลหลักใช้ automated keyword matching ของ taxonomy แม้ใช้ตัวหาร corpus เดียวกันครบ 12 กลยุทธ์แล้ว ก็ยังมี circularity และยังไม่ใช่หลักฐานคุณภาพหรือความปลอดภัยทางคลินิก
5. **Human relevance judgment มี coverage จำกัด:** artifact การประเมินผู้เชี่ยวชาญเดิมมี 3 คนตัดสิน 100 คู่จาก pool 5,497 คู่ (1.82%) ได้ Fleiss' κ = 0.5089, unanimous agreement 56% และ pairwise Cohen's kappa 0.4941–0.6729 เป็นการตัดสินความเกี่ยวข้องของเอกสารใน pool เดิม ไม่ใช่ detector-label agreement และยังไม่ได้ rerun ให้ครอบคลุม 12 กลยุทธ์ของผลล่าสุด จึงไม่ใช่ human ceiling ของ Exact Match หรือ macro-F1
6. **ขอบเขตของ ablation:** RQ1 ไม่พบประโยชน์ส่วนเพิ่มของ L2 หลัง correction, RQ4 ใช้ oracle stratification, RQ6 ใช้ตัวหารภายในรายการที่คืน และ sensitivity วัดเฉพาะ score function ข้อจำกัดเหล่านี้ทำให้ไม่สามารถจัดอันดับความสำคัญของทุก component หรืออ้างความเสถียรทั้งระบบจากตัวเลขชุดเดียวได้
7. **การรันซ้ำและทรัพยากร:** benchmark และ L2 comparison ใช้หนึ่งรอบ การทำงานของ LLM มี timeout/retry/degraded path และเครื่องที่ใช้ embedding บน MPS กับ reranker บน CPU ผลเวลาและความแปรปรวนจึงยังไม่แทนสภาพแวดล้อม production

> **ที่มา**: [`metadata.json`](../data/vector_db_lancedb/metadata.json), metadata ของผลปัจจุบัน, [`relevance_judgment_agreement.json`](../evaluation_results/relevance_judgment_agreement.json) และ [`corpus_qrels_human.json`](../evaluation_results/corpus_qrels_human.json)

---

## 5.4 ภัยคุกคามต่อความเที่ยงตรงของงานวิจัย (Threats to Validity)

### 5.4.1 Internal Validity

Detector error สามารถเปลี่ยนทั้งคำค้นที่ขยายและน้ำหนัก H2L จึงอาจทำให้ค่าเฉลี่ยดีขึ้นพร้อมกับบางเคสแย่ลง การใช้ detection ชุดเดียวกันใน baseline–expansion–H2L ของรอบเดียวช่วยควบคุมความต่างนี้ แต่ผล top_k และ gold reference เป็นคนละ run จึงควรอ่าน provenance ของแต่ละรอบก่อนอ้างการเปลี่ยนแปลงว่าเกิดจากตัวแปรเดียว RQ2–RQ6 ใช้ detection cache ส่วน RQ1 รันตรวจจับโดยตรง ข้อสรุปของสองกลุ่มจึงมีเงื่อนไขต่างกัน

### 5.4.2 Construct Validity

การใช้ [`automated_corpus_qrels_current.json`](../evaluation_results/automated_corpus_qrels_current.json) ทำให้ตัวหาร total relevant, AP และ IDCG ของ benchmark หลักเป็นระดับ corpus และเหมือนกันทุกกลยุทธ์ แต่ยังตัดสินจากคำสำคัญของ gold taxonomy ขณะเดียวกัน `expand_query_with_problems()` เติมชื่อและคำสำคัญจาก taxonomy เข้าสู่ query ความคล้ายกันของสัญญาณทั้งสองฝั่งอาจเอื้อให้แขน expansion และ H2L ได้คะแนนสูงโดยยังไม่ยืนยันว่าตอบโจทย์ผู้ใช้ได้ดีขึ้น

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
