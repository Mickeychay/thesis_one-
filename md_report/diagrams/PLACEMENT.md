# ตำแหน่งแนะนำของแผนภาพในวิทยานิพนธ์

ไฟล์แผนภาพทั้งหมดเป็นแหล่ง Mermaid แยกจากบทหลัก การแทรกใน DOCX ให้คัดลอกเฉพาะ code block ที่ระบุ
หรือสร้างภาพ raster จาก code block แล้ววางตามจุดต่อไปนี้

| ไฟล์ / ส่วนย่อย | บทและจุดแทรก | เหตุผล |
|:---|:---|:---|
| `diagram_h2l_architecture.md` | บทที่ 3 §3.3.1 หลัง Modular Pipeline | เห็นภาพรวม input, L1/L2, retrieval และ scoring ก่อนลงรายละเอียด |
| `diagram_L1_L2.md` ภาพ L1 | บทที่ 3 §3.6 หลัง §3.6.4 | เชื่อม keyword matching, context gate และระดับผลลัพธ์ L1 |
| `diagram_L1_L2.md` ภาพ L2 | บทที่ 3 §3.7.1 หลังเงื่อนไขเรียก L2 | แสดง selective validation, safety net และ implicit scan |
| `diagram_context_multiplier_fixed.md` ภาพ 1–4 | บทที่ 3 §3.6.2 | อธิบายกฎ self-reference, passive และ distress |
| `diagram_context_multiplier_fixed.md` ภาพ 5, 9–10 | บทที่ 3 §3.6.3–§3.6.4 | เชื่อม raw confidence, multiplier และ detection level |
| `diagram_context_multiplier_fixed.md` ภาพ 6–8 | บทที่ 3 §3.6.5 | ใช้เป็นกรณี valid, wrong actor และ missing actor |
| `diagram_6_cases_context_multiplier.md` overview | บทที่ 3 §3.6.5 ก่อนกรณีรายข้อ | เปรียบเทียบทั้งหกกรณีในภาพเดียว |
| `diagram_6_cases_context_multiplier.md` รายละเอียดทั้งหมด | ภาคผนวก ก | เก็บตัวอย่างเชิงสอนที่ยาวเกินเนื้อหาหลัก |

บทที่ 4 ใช้ภาพเฉพาะผลการทดลองหรือ case study และบทที่ 5 ไม่จำเป็นต้องทำซ้ำภาพระบบ
