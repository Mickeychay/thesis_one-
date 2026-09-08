# คำเตือน: ไฟล์บางส่วนในไดเรกทอรีนี้มาจากการรันที่ไม่สมบูรณ์

**วันที่บันทึก**: 7 กันยายน 2569

## ไฟล์ที่ไม่สมบูรณ์ (timestamp 08:12) — ห้ามนำไปอ้างอิงเป็นผลการวิจัย

- `baseline_results.csv` — มีข้อมูลเพียงกลยุทธ์ `basic` เท่านั้น (101 แถว) เพราะการรันถูกหยุดกลางทาง
  การเปรียบเทียบ baseline ที่สมบูรณ์ต้องมีทุกกลยุทธ์
- `baseline_comparison.png`, `advanced_bootstrap_ci.png` — สร้างจากข้อมูลบางส่วนข้างต้น
- `ABLATION_STUDY_REPORT.md` (ฉบับ 08:12) — **ไม่มีผล RQ6** เพราะ RQ6 ล้มเหลวก่อนเริ่มด้วย
  `TypeError: EvaluationRunner.detect_problems() got an unexpected keyword argument 'use_l2'`

## สาเหตุและการแก้ไข

`eval/ablation_study.py` เรียก `detect_problems(..., use_l2=...)` เพื่อสร้างเงื่อนไข L1-only
แต่ `EvaluationRunner.detect_problems()` ใน `eval/evaluate_h2l_proper.py` ไม่รับพารามิเตอร์นี้
และไม่ส่งต่อไปยัง `H2LDetectorV3.detect_problems()` ที่รองรับอยู่แล้ว

แก้เมื่อ 7 กันยายน 2569 โดยเพิ่ม `use_l2: bool = True` ให้ wrapper และส่งต่อไปยัง detector
การแก้นี้ไม่เปลี่ยนพฤติกรรมของเส้นทางเริ่มต้น (ค่าเริ่มต้นตรงกันทั้งสองชั้น) แต่ทำให้ค่า
SHA-256 ของ `eval/evaluate_h2l_proper.py` เปลี่ยนจาก `28f4d2261f01...` เป็น `d65b929607fa...`
ซึ่งบันทึกไว้ในบทที่ 4 หัวข้อ 4.3 แล้ว

## ผลที่ใช้อ้างอิงได้

ผล RQ6 ที่สมบูรณ์จะเขียนทับไฟล์ในไดเรกทอรีนี้เมื่อการรันรอบใหม่เสร็จสิ้น
ให้ตรวจ `run_metadata.json` ว่า `status` เป็น `complete` และ `rq_filter` ครอบ RQ6 ก่อนนำไปใช้
