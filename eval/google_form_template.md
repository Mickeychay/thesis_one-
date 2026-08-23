# Google Form Template for Human Evaluation

---

## Form 1: Case Annotation Form (Main)

**Title:** H2L System Evaluation - Case Annotation

**Description:**
```
ขอบคุณที่ร่วมประเมินระบบ H2L

คำแนะนำ:
1. อ่านบันทึกกรณีอย่างละเอียด
2. ระบุปัญหาทางสังคมทั้งหมดที่พบ
3. ให้คะแนน severity และ confidence
4. ประเมินผลลัพธ์จากระบบ

เวลาโดยประมาณ: 25-35 นาทีต่อเคส
```

---

### Section 1: Case Information

**Question 1:** รหัสผู้ประเมิน
- Type: Short answer
- Required: Yes
- Example: "E1", "E2", "E3"

**Question 2:** Case ID
- Type: Short answer  
- Required: Yes
- Pre-filled: [จะเติมเมื่อส่ง form]

---

### Section 2: Case Text

**Question 3:** บันทึกกรณี
- Type: Long answer (read-only, pre-filled)
- Content: [Case text here - will be different for each case]

```
Example:
"ผู้สูงอายุหญิง 78 ปี อาศัยอยู่ตามลำพัง ไม่มีญาติ 
นอนสถานีรถไฟมา 3 เดือน ไม่มีเอกสารแสดงตน 
บอกว่าหิวข้าว ไม่มีเงิน..."
```

**Question 4:** โปรดอ่านบันทึกข้างต้นอย่างละเอียดก่อนตอบคำถามต่อไป
- Type: Checkbox
- Options: ☐ ข้าพเจ้าได้อ่านบันทึกแล้ว
- Required: Yes

---

### Section 3: Problem Detection

**Question 5:** จากบันทึกข้างต้น ท่านพบปัญหาทางสังคมใดบ้าง? (เลือกได้มากกว่า 1 ข้อ)

**Format:** Checkboxes (multiple selection)

**Options grouped by category:**

```
☐ ไม่พบปัญหา (ถ้าเลือกข้อนี้ ข้ามไปส่วนที่ 4)

--- Child & Youth Issues ---
☐ [0206] การกระทำทารุณกรรมต่อบุตร/พ่อแม่
☐ [0201] ความขัดแย้งระหว่างพ่อแม่กับบุตร
☐ [1101] ปัญหาพฤติกรรมไม่สนใจเรียน
☐ [1102] ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง
☐ [1103] ปัญหาพัฒนาการล่าช้า

--- Family Relationships ---
☐ [0205] ความรุนแรงในครอบครัว
☐ [0301] ปัญหาการหย่าร้าง/แยกกันอยู่
☐ [0302] ปัญหาความสัมพันธ์สามีภรรยา
☐ [0303] การสูญเสียสมาชิกในครอบครัว

--- Elderly Care ---
☐ [0701] ภาระผู้ดูแลสูงอายุ/ผู้ป่วย
☐ [0702] ผู้สูงอายุถูกทอดทิ้ง/ละเลย
☐ [0703] ภาระในการดูแล อื่นๆ
☐ [1602] ปัญหาสุขภาพกายเรื้อรัง

--- Mental Health ---
☐ [F32] Major Depressive Disorder (ซึมเศร้า)
☐ [F41.1] Generalized Anxiety Disorder (วิตกกังวล)
☐ [F43.0] Acute Stress Reaction (เครียดเฉียบพลัน)
☐ [F43.2] Adjustment Disorder (ปรับตัวผิดปกติ)
☐ [X60-X84] พฤติกรรมทำร้ายตัวเอง/ฆ่าตัวตาย
☐ [F10] Alcohol Use Disorder (ติดเหล้า)
☐ [F11-F19] Substance Use Disorder (ยาเสพติด)

--- NCDs & Disabilities ---
☐ [E10-E14] Diabetes (เบาหวาน)
☐ [I10-I15] Hypertension (ความดันโลหิตสูง)
☐ [I20-I25] Coronary Heart Disease (หัวใจ)
☐ [I60-I69] Cerebrovascular Disease (หลอดเลือดสมอง)
☐ [N18] Chronic Kidney Disease (ไตวาย)
☐ [G20] Parkinson's Disease
☐ [F70-F79] ผู้บกพร่องทางสติปัญญา
☐ [F84.5] Asperger's Syndrome

--- Housing & Environment ---
☐ [0801] คนไร้บ้าน
☐ [0802] ปัญหาที่อยู่อาศัยไม่เหมาะสม
☐ [0803] ปัญหาสิ่งแวดล้อม

--- Economic Issues ---
☐ [1401] ปัญหาความยากจน
☐ [1402] ปัญหาหนี้สิน
☐ [1403] ปัญหาค่าใช้จ่ายด้านสุขภาพ
☐ [1404] ปัญหาการว่างงาน/มีงานไม่เต็มเวลา

--- Social Support ---
☐ [0103] ไม่มีเครือข่ายสนับสนุนทางสังคม
☐ [0104] แยกจากสังคม/โดดเดี่ยว
☐ [0902] ขาดเอกสารแสดงตน/เอกสารสิทธิ

☐ อื่นๆ (โปรดระบุ)
```

**Question 5b:** ถ้าเลือก "อื่นๆ" โปรดระบุรหัสและชื่อปัญหา
- Type: Short answer
- Show if: "อื่นๆ" selected
- Example: "[0xxx] ชื่อปัญหา"

---

### Section 4: Problem Details (Dynamic - for each selected problem)

**[This section repeats for EACH problem selected in Q5]**

**For example, if user selected [0206] and [1102], they see this section twice:**

---

#### Problem 1: [0206] การกระทำทารุณกรรมต่อบุตร/พ่อแม่

**Question 6a:** ระดับความรุนแรง (Severity)
- Type: Linear scale (1-5)
- Required: Yes
- Labels:
  - 1 = น้อยมาก/อาจไม่ถือเป็นปัญหา
  - 2 = เล็กน้อย
  - 3 = ปานกลาง
  - 4 = รุนแรง
  - 5 = ฉุกเฉิน/อันตราย

**Question 6b:** ระดับความมั่นใจ (Confidence)
- Type: Linear scale (1-5)
- Required: Yes
- Labels:
  - 1 = ไม่มั่นใจเลย
  - 2 = ไม่ค่อยมั่นใจ
  - 3 = ค่อนข้างมั่นใจ
  - 4 = มั่นใจ
  - 5 = มั่นใจมาก

**Question 6c:** เหตุผล/หลักฐาน (1-2 ประโยค)
- Type: Long answer (3-4 lines)
- Required: No (but encouraged)
- Helper text: "ข้อมูลใดในบันทึกที่ทำให้ท่านระบุปัญหานี้?"
- Example: "เด็กมีรอยช้ำหลายจุด + คำอธิบายของแม่ไม่สอดคล้อง + ครูสงสัย"

---

#### Problem 2: [1102] ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง

[Same structure as Problem 1]

---

### Section 5: System Output Evaluation

**Question 7:** ระบบ AI ตรวจพบปัญหาต่อไปนี้:

**Display (read-only):**
```
✓ [0206] การกระทำทารุณกรรมต่อบุตร/พ่อแม่
  - Severity: 5 (ฉุกเฉิน)
  - Confidence: 94%
  - Reasoning: "มีรอยบาดเจ็บเชิงกาย + พฤติกรรมของผู้ปกครองสงสัยได้"

✓ [1102] ปัญหาการเรียนจากความเจ็บป่วย/บกพร่อง
  - Severity: 3 (ปานกลาง)
  - Confidence: 67%
  - Reasoning: "เด็กมีปัญหาสุขภาพที่ส่งผลต่อการเรียน"
```

---

**For EACH system detection:**

**Question 8a:** [0206] ทารุณกรรม - ท่านเห็นด้วยกับการตรวจพบนี้หรือไม่?
- Type: Multiple choice
- Required: Yes
- Options:
  - ✅ ถูกต้อง - เป็นปัญหาจริงและความรุนแรงเหมาะสม
  - 🟡 ถูกต้องบางส่วน - เป็นปัญหาจริงแต่ความรุนแรงไม่เหมาะสม
  - ❌ ไม่ถูกต้อง - ไม่ใช่ปัญหาหรือตรวจพบผิด

**Question 8b:** ถ้าเลือก "ถูกต้องบางส่วน" หรือ "ไม่ถูกต้อง" โปรดอธิบาย
- Type: Long answer
- Show if: Not "ถูกต้อง"
- Example: "ไม่ใช่ทารุณกรรม แต่เป็นการอบรมที่หนักไปหน่อย"

---

**Question 9:** ระบบมีปัญหาที่พลาดไปหรือไม่?
- Type: Multiple choice
- Required: Yes
- Options:
  - ไม่มี - ระบบตรวจพบครบแล้ว
  - มี - ระบบพลาดปัญหาบางอย่าง

**Question 9b:** ถ้ามี โปรดระบุปัญหาที่ระบบพลาด
- Type: Long answer
- Show if: "มี" selected
- Example: "[0701] ภาระผู้ดูแล - เห็นจากประโยค 'ลูกบอกว่าเหนื่อย'"

---

**Question 10:** ท่านคิดว่าระบบนี้มีประโยชน์ในการทำงานจริงหรือไม่?
- Type: Linear scale (1-5)
- Required: Yes
- Labels:
  - 1 = ไม่มีประโยชน์เลย
  - 3 = มีประโยชน์พอสมควร
  - 5 = มีประโยชน์มาก

**Question 11:** ความคิดเห็นเพิ่มเติมเกี่ยวกับระบบ
- Type: Long answer
- Required: No
- Helper text: "จุดแข็ง? จุดอ่อน? ข้อเสนอแนะ?"

---

### Section 6: Optional Feedback

**Question 12:** ความคิดเห็นเกี่ยวกับเคสนี้
- Type: Long answer
- Required: No
- Helper text: "เคสนี้ยากไหม? มีอะไรที่ไม่ชัดเจน? คำถามอื่นๆ?"

**Question 13:** เวลาที่ใช้ประมาณเท่าไหร่? (นาที)
- Type: Short answer (number)
- Required: No

---

## Form Settings

**Response settings:**
- ✅ Limit to 1 response
- ✅ Allow response editing (can go back and change)
- ✅ Show progress bar
- ✅ Shuffle question order: NO
- ✅ Require sign-in: NO (for anonymity)

**Confirmation message:**
```
✅ บันทึกการประเมินเรียบร้อยแล้ว

ขอบคุณสำหรับเวลาและความเชี่ยวชาญของท่าน

Case ที่เสร็จแล้ว: [X]/30

Next step: [Link to next case form or "All done!"]

ติดต่อ: [email/Line]
```

---

## How to Generate Multiple Forms

### Option 1: Manual (30 forms)
- Duplicate form 30 times
- Change Case ID + Case text for each
- Send individual links

### Option 2: Pre-fill Links (Recommended)
```python
# Python script to generate 30 pre-filled links
base_url = "https://docs.google.com/forms/d/e/[FORM_ID]/viewform"

cases = [
    {"id": "EVAL_001", "text": "ผู้สูงอายุ..."},
    {"id": "EVAL_002", "text": "เด็กชาย..."},
    # ... 30 cases
]

for case in cases:
    # Pre-fill Case ID (Question 2) and Case Text (Question 3)
    url = f"{base_url}?entry.123456={case['id']}&entry.789012={case['text']}"
    print(f"{case['id']}: {url}")
```

Send each expert:
```
Expert 1:
  - Case EVAL_001: [pre-filled link 1]
  - Case EVAL_002: [pre-filled link 2]
  ...
```

### Option 3: Google Sheet + Apps Script (Advanced)
- Cases in Sheet → Auto-generate forms
- Responses → Auto-collect to analysis sheet
- [Can provide script if needed]

---

## Form 2: Post-Evaluation Survey (After all 30 cases)

**Title:** H2L System - Overall Feedback

**Questions:**

1. หลังจากประเมิน 30 เคส ท่านคิดอย่างไรกับระบบโดยรวม? (1-5)
   - Usefulness
   - Accuracy
   - Speed
   - Trust

2. ท่านจะใช้ระบบนี้ในงานจริงหรือไม่?
   - ใช่
   - ไม่ใช่
   - อาจจะ

3. จุดแข็งของระบบ? (open-ended)

4. จุดอ่อน/ข้อควรปรับปรุง? (open-ended)

5. ข้อเสนอแนะอื่นๆ? (open-ended)

---

## Response Analysis Template

### Excel/Sheets Structure

**Sheet 1: Annotations**
```
| Expert | CaseID | ProblemCode | Severity | Confidence | Reasoning |
|--------|--------|-------------|----------|------------|-----------|
| E1     | EVAL_001 | 0206      | 5        | 5          | "รอย..." |
| E1     | EVAL_001 | 1102      | 3        | 4          | "เด็ก..."|
...
```

**Sheet 2: System Evaluation**
```
| Expert | CaseID | SystemProblem | Agreement | Comment |
|--------|--------|---------------|-----------|---------|
| E1     | EVAL_001 | 0206        | ถูกต้อง   | -       |
| E1     | EVAL_001 | 1102        | ไม่ถูก    | "ไม่..." |
```

**Sheet 3: Usefulness Ratings**
```
| Expert | CaseID | Usefulness_Rating | Comments |
|--------|--------|-------------------|----------|
| E1     | EVAL_001 | 4               | "ดี..."  |
```

**Sheet 4: Pivot Analysis**
```
Inter-rater agreement (Krippendorff α)
System vs Expert agreement
Error breakdown
```

---

## Timeline for Data Collection

**Week 1:**
- Setup forms (2-3 hours)
- Test with 1 case yourself
- Send pilot cases (5 cases)

**Week 2:**
- Collect pilot responses
- Check inter-rater agreement
- Adjust if needed

**Week 3-6:**
- Release 7-8 cases/week
- Monitor completion rate
- Send reminders if needed

**Week 7:**
- Collect all responses
- Calculate metrics
- Write up results

---

## Tips for Smooth Data Collection

1. **Pre-test everything:**
   - Fill out form yourself
   - Check logic flow
   - Ensure pre-fills work

2. **Clear communication:**
   - Weekly reminder emails
   - Progress updates ("15/30 done!")
   - Quick response to questions

3. **Batch releases:**
   - Don't send all 30 at once
   - 7-8 cases/week = manageable

4. **Thank experts:**
   - Weekly appreciation messages
   - Share interesting findings
   - Final thank you + certificate

5. **Backup plan:**
   - If someone drops out, have backup expert
   - If technology fails, have PDF version

---

## Budget: ฿0 (Volunteer basis)

**Alternative compensation:**
- Co-authorship (if they contribute substantially)
- Certificate of Expert Evaluator
- Early access to tool
- Full research report
- LinkedIn/CV endorsement

**Realistic expectation:**
- ~50-70% completion rate
- Some may not finish all 30
- Focus on quality > quantity

**If you get 25-30 cases × 3 experts = 75-90 annotations:**
- Still acceptable for publication
- Report actual n in paper
- Discuss limitation honestly
