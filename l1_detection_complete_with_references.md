# การทำงานของระบบตรวจจับปัญหาระดับ L1 (L1 Detection)

## ภาพรวม

การตรวจจับปัญหาระดับ L1 (L1 Detection) เป็นชั้นแรกของกระบวนการตรวจจับปัญหาทางสังคมในระบบ H2L ซึ่งออกแบบมาเพื่อให้มีความรวดเร็วและประหยัดทรัพยากร โดยอาศัยเทคนิคการประมวลผลภาษาธรรมชาติเชิงกฎ (Rule-based NLP) และการวิเคราะห์บริบทเชิงภาษาศาสตร์ โดยไม่ต้องใช้โมเดลภาษาขนาดใหญ่ในขั้นตอนนี้

L1 Detection ประกอบด้วย **3 ขั้นตอนหลัก** ที่ทำงานต่อเนื่องกัน:

1. **Keyword Matching** (การจับคู่คำสำคัญ)
2. **Context Validation** (การตรวจสอบบริบท)
3. **Confidence Scoring** (การคำนวณคะแนนความเชื่อมั่น)

กระบวนการทั้งสามขั้นตอนถูก implement หลักใน module `h2l/detector.py` และทำงานร่วมกับ `h2l/negation_handler.py` สำหรับการตรวจจับประโยคปฏิเสธ

---

## ขั้นตอนที่ 1: Keyword Matching (การจับคู่คำสำคัญ)

### 1.1 วัตถุประสงค์

ขั้นตอนแรกมีเป้าหมายเพื่อค้นหาคำสำคัญ (keywords) ที่ปรากฏในข้อความของเคส โดยแต่ละรหัสปัญหาใน taxonomy จะมีชุดคำสำคัญที่กำหนดไว้ล่วงหน้า การค้นพบคำสำคัญเหล่านี้เป็นสัญญาณเบื้องต้นว่าอาจมีปัญหานั้นอยู่ในเคส

### 1.2 การตรวจสอบขอบเขตคำ (Word Boundary Detection)

> **ที่มา**: `h2l/detector.py` บรรทัด 47-114

ความท้าทายหลักของการจับคู่คำสำคัญในภาษาไทยคือการที่ภาษาไทยไม่มีการเว้นวรรคระหว่างคำ ทำให้การค้นหาแบบ substring ธรรมดาอาจให้ผลบวกปลอม (false positive) ได้ง่าย ตัวอย่างเช่น:

- ค้นหาคำ "ตาย" อาจพบใน "ฆ่าตัว**ตาย**" (ถูกต้อง) แต่ก็พบใน "เนื้อ**ตาย**" หรือ "อาการ**ตาย**ชา" (ไม่ถูกต้อง)
- ค้นหาคำ "สุรา" อาจพบใน "ดื่ม**สุรา**" (ถูกต้อง) แต่ก็พบใน "อา**สุรา**" หรือ "**สุรา**ษฎร์" (ไม่ถูกต้อง)

ระบบจึงใช้กลไกการตรวจสอบขอบเขตคำ (word boundary checking) เพื่อให้แน่ใจว่าคำสำคัญที่พบเป็นคำจริง ไม่ใช่เพียงส่วนหนึ่งของคำอื่น

**หลักการทำงาน**:

1. **Token Boundary Caching** (`h2l/detector.py` บรรทัด 61-83): ระบบใช้ pythainlp's newmm tokenizer ตัดคำข้อความทั้งหมดและเก็บตำแหน่งเริ่มต้น-สิ้นสุดของแต่ละโทเคนไว้ใน cache

2. **Hard Boundaries**: ตรวจสอบว่าข้างซ้าย/ขวาของคำสำคัญเป็นอักขระที่ไม่ใช่ภาษาไทย (เช่น วรรคตอน ตัวเลข ภาษาอังกฤษ) ซึ่งถือเป็นขอบเขตคำที่ชัดเจน

3. **Ambiguous Keywords** (`h2l/detector.py` บรรทัด 137-141): คำที่มีความคลุมเครือสูง (เช่น "ตาย", "ร้าง") จะต้องมี co-evidence จากคำสำคัญอื่นของรหัสเดียวกัน

### 1.3 การค้นหาและบันทึกตำแหน่ง

> **ที่มา**: `h2l/detector.py` บรรทัด 117-127

ระบบค้นหาคำสำคัญทุกครั้งที่ปรากฏในข้อความและบันทึกตำแหน่งทั้งหมด โดยใช้ฟังก์ชัน `find_word_boundary_occurrences()` ที่คืนรายการตำแหน่งทั้งหมดที่ผ่านการตรวจสอบขอบเขตคำ

**ข้อมูลที่บันทึก** สำหรับแต่ละคำสำคัญที่พบ:
- `keyword`: คำสำคัญที่พบ
- `positions`: รายการตำแหน่งทั้งหมดที่พบ (character indices)
- `context`: ข้อความรอบ ๆ แต่ละตำแหน่ง (สำหรับการตรวจสอบบริบทในขั้นถัดไป)

### 1.4 Output ของขั้นตอนที่ 1

ผลลัพธ์จากขั้นตอน Keyword Matching คือรายการ **raw candidates** ที่ประกอบด้วยรหัสปัญหา, คำสำคัญที่ตรวจพบ, ตำแหน่งที่พบ, category และ severity

Candidates เหล่านี้จะถูกส่งต่อไปยังขั้นตอนที่ 2 เพื่อตรวจสอบบริบท

---

## ขั้นตอนที่ 2: Context Validation (การตรวจสอบบริบท)

### 2.1 วัตถุประสงค์

การพบคำสำคัญเพียงอย่างเดียวไม่เพียงพอที่จะสรุปว่ามีปัญหาจริง เพราะคำเดียวกันอาจใช้ในบริบทที่แตกต่างกัน ขั้นตอน Context Validation จึงถูกออกแบบมาเพื่อตรวจสอบว่าคำสำคัญที่พบนั้นปรากฏในบริบทที่บ่งบอกถึงปัญหาจริงหรือไม่

Context Validation ประกอบด้วย **5 กลไกหลัก**:

1. **Actor Identification** (การระบุประธาน)
2. **Negation Detection** (การตรวจจับประโยคปฏิเสธ)
3. **Temporal Context Analysis** (การวิเคราะห์บริบทเวลา)
4. **Informational Context Filtering** (การกรองบริบทข้อมูล)
5. **Problem-Specific Rules** (กฎเฉพาะรหัส)

### 2.2 Actor Identification (การระบุประธาน)

> **ที่มา**: `h2l/detector.py` บรรทัด 176-190 (_THIRD_PERSON_ACTORS), บรรทัด 887 (SELF_REFERENCE_INDICATORS)

#### วัตถุประสงค์

การระบุว่าปัญหานั้นเกิดขึ้นกับใคร เป็นกลไกสำคัญที่ช่วยแยกแยะระหว่าง:
- ปัญหาของผู้รับบริการเอง (first-person problem)
- ปัญหาของบุคคลอื่นในครอบครัว (third-person problem)
- บริบทข้อมูลทั่วไป (informational context)

#### การใช้ผลลัพธ์

- **Third-Person Medical Context** (`h2l/detector.py` บรรทัด 237-326): สำหรับปัญหาทางการแพทย์ (NCDs, โรคเรื้อรัง) ถ้าประธานเป็นบุคคลที่สาม จะถูกกรองออก
  
  ตัวอย่าง:
  - "**สามี**เป็นเบาหวาน" → กรองออก (ปัญหาของสามี ไม่ใช่ผู้รับบริการ)
  - "ผู้รับบริการเป็นเบาหวาน" → เก็บไว้ (ปัญหาของผู้รับบริการ)

- **Family Problem Context**: สำหรับปัญหาครอบครัว การระบุ actor ช่วยในการจำแนกประเภท
  
  ตัวอย่าง:
  - "**ลูก**ถูกทำร้าย" → รหัส 0206 (ปัญหาพฤติกรรมบุตร/การถูกทำร้าย)
  - "**สามี**ทำร้ายภรรยา" → รหัส 0102 (ความรุนแรงระหว่างคู่สมรส)

### 2.3 Negation Detection (การตรวจจับประโยคปฏิเสธ)

> **ที่มา**: `h2l/negation_handler.py` บรรทัด 100-179 (find_negation_context), บรรทัด 205-280 (filter_negated_problems)

การตรวจจับประโยคปฏิเสธเป็นกลไกสำคัญที่สุดในการลด false positive โดยโมดูล `negation_handler.py` รับผิดชอบในส่วนนี้ทั้งหมด

#### 2.3.1 หลักการทำงาน

Negation Detection ใช้เทคนิค **3 ประการหลัก** ที่ทำงานร่วมกัน:

**A. การใช้ตำแหน่ง Span ของคำสำคัญ**

ระบบรับตำแหน่งที่แน่นอน (character index) ของคำสำคัญจาก Keyword Matching เพื่อใช้เป็นจุดอ้างอิง ฟังก์ชัน `find_negation_context()` รับ parameter `keyword_pos` เป็น character index ที่แน่นอน

**B. Adaptive Backward Window (หน้าต่างค้นหาแบบปรับขนาดได้)**

ระบบคำนวณหน้าต่างการค้นหาตามภาษาไทย โดยประมาณว่า 1 คำไทย ≈ 6 อักขระ ดังนั้น default window ขนาด 5 คำ = 30 อักขระ

**C. Clause Boundaries Detection (การจำกัดขอบเขตอนุประโยค)**

> **ที่มา**: `h2l/negation_handler.py` บรรทัด 72-78

ระบบตรวจสอบว่าหน้าต่างข้ามขอบเขตประโยคหรือไม่ โดยใช้ฟังก์ชัน `crosses_sentence_boundary()` ที่ตรวจหา sentence boundary markers (`.`, `!`, `?`, `\n`, double space) ถ้าหน้าต่างข้ามขอบเขต ระบบจะปรับหน้าต่างให้อยู่ในประโยคเดียวกัน

#### 2.3.2 ระดับความแข็งแกร่งของคำปฏิเสธ

> **ที่มา**: `h2l/negation_handler.py` บรรทัด 17-30

**Strong Negation** (คำปฏิเสธแรง):
- 'ไม่เคย' (never)
- 'ปฏิเสธว่า' (deny that)
- 'ยืนยันว่าไม่' (confirm that not)
- 'แน่ใจว่าไม่' (certain that not)
- 'ไม่มีปัญหา' (no problem)

**Weak Negation** (คำปฏิเสธอ่อน):
- 'ไม่' (not)
- 'ไม่ได้' (didn't/can't)
- 'ไม่ใช่' (is not)

การตัดสินใจกรอง:
- **Strong negation**: กรองออกทันที (เชื่อถือได้)
- **Weak negation**: ต้องอยู่ภายใน 15 อักขระจาก keyword และพิจารณา context เพิ่มเติม

#### 2.3.3 กรณีพิเศษและข้อยกเว้น

> **ที่มา**: `h2l/negation_handler.py` บรรทัด 32-39 (FINANCIAL_RESOURCES), บรรทัด 41-63 (NEGATION_EXCEPTIONS), บรรทัด 65-70 (NEGATION_SENSITIVE_CATEGORIES)

**Financial Resource Exception** (`h2l/negation_handler.py` บรรทัด 81-98):

"ไม่มี" + ทรัพยากร = ปัญหา (ไม่ใช่การปฏิเสธ)

ตัวอย่าง:
- "ไม่มีเงิน" → ปัญหาการเงิน (รหัส 1001) ✓
- "ไม่มีปัญหาเรื่องเงิน" → การปฏิเสธ ✗

**Negation Exceptions**:

รูปแบบประโยคที่ไม่ควรถูกตีความเป็นการปฏิเสธอย่างง่าย เช่น double negation, uncertainty, conditional

**Negation-Sensitive Categories**:

ปัญหาที่การปฏิเสธอาจไม่น่าเชื่อถือ:
- 'crisis' (X60-X84: suicide/self-harm)
- 'violence' (Abuse cases)
- 'substance' (F10-F19: substance abuse)

สำหรับ categories เหล่านี้ ใช้ strong negation เท่านั้น และเฉพาะเมื่อ confidence < 0.5

### 2.4 Temporal Context Analysis (การวิเคราะห์บริบทเวลา)

> **ที่มา**: `h2l/detector.py` บรรทัด 809-869

#### วัตถุประสงค์

การแยกแยะระหว่างปัญหาที่:
- เกิดขึ้นในปัจจุบันและยังคงดำเนินอยู่ (current/ongoing)
- เคยเกิดขึ้นในอดีตแต่ได้รับการแก้ไขแล้ว (past/resolved)
- อาจเกิดขึ้นในอนาคต (future/potential)

#### Temporal Markers

ระบบใช้ **5 แกน (axes)** ของ temporal markers:

**Axis 1: Past-Time Reference** (บรรทัด 809-817):
- "เคย", "เมื่อก่อน", "ในอดีต", "อดีต", "สมัยก่อน", "แต่ก่อน"
- "ปีที่แล้ว", "ปีก่อน", "เดือนที่แล้ว", "เดือนก่อน"

**Axis 2: Recent-Past Reference** (บรรทัด 818-824):
- "เมื่อคืน", "คืนนี้", "เมื่อวาน", "เมื่อวานนี้"
- "เมื่อเช้า", "เช้านี้", "วันนี้"
- "เพิ่ง", "เพิ่งจะ", "ล่าสุด"

**Axis 3: Explicit Resolution** (บรรทัด 826-843):
- Recovery: "หายแล้ว", "หายดีแล้ว", "ดีขึ้นแล้ว", "รักษาจนหาย"
- Relationship ended: "หย่ากันแล้ว", "แยกทางกันแล้ว", "เลิกกันแล้ว", "เสียชีวิตแล้ว"
- Action stopped: "หยุดทำแล้ว", "เลิกทำแล้ว", "เลิกดื่มแล้ว"
- Generic closure: "แก้ไขแล้ว", "คลี่คลายแล้ว", "ยุติแล้ว"

**Axis 4: Present Deictic** (บรรทัด 847):
- "ปัจจุบัน", "ตอนนี้", "ขณะนี้", "ทุกวันนี้", "เวลานี้"

**Axis 5: Ongoing Aspect** (บรรทัด 850-854):
- "กำลัง", "อยู่ในขณะนี้", "ยังคง", "ยัง"
- "ต่อเนื่อง", "เรื่อยมา", "ทุกวัน", "เสมอ", "เป็นประจำ"

#### กฎการตัดสิน

> **ที่มา**: `h2l/detector.py` บรรทัด 330-364 (is_temporal_resolved_context)

ระบบตรวจหา marker combination เพื่อจำแนกสถานะเวลา:
- Resolution + Past → 'past_resolved'
- Recent Past → 'recent' (ยังถือว่าปัจจุบัน)
- Ongoing → 'ongoing'
- Present + Positive State → 'past_resolved'
- Default → 'current'

**ตัวอย่างการใช้งาน**:

"สามีเคยดื่มสุรา แต่เลิกได้แล้ว 2 ปี"
→ PAST_TIME ("เคย") + RESOLUTION ("เลิกได้แล้ว")
→ temporal_status = 'past_resolved'
→ ลดความเชื่อมั่นลง หรือกรองออก

"สามีทำร้ายเมื่อคืนนี้"
→ RECENT_PAST ("เมื่อคืนนี้")
→ temporal_status = 'recent'
→ ยังถือว่าเป็นปัญหาปัจจุบัน

"สามีดื่มสุราเป็นประจำ"
→ ONGOING ("เป็นประจำ")
→ temporal_status = 'ongoing'
→ เป็นปัญหาที่ดำเนินอยู่

### 2.5 Informational Context Filtering

> **ที่มา**: `h2l/detector.py` บรรทัด 396-437

#### วัตถุประสงค์

กรองกรณีที่คำสำคัญปรากฏในบริบทข้อมูล/สื่อ ไม่ใช่ปัญหาจริงของผู้รับบริการ

#### Informational Markers (บรรทัด 396-413)

- Media consumption: 'อ่านข่าว', 'ดูข่าว', 'ฟังข่าว', 'ดูหนัง', 'ดูละคร'
- Educational materials: 'เรียน', 'บทเรียน', 'หลักสูตร', 'คอร์ส'
- Research/work: 'ค้นคว้า', 'วิจัย', 'ศึกษา', 'งานวิจัย'
- Screening/assessment: 'แบบคัดกรอง', 'แบบสอบถาม', 'แบบประเมิน', 'มีคำถามว่า'
- Media/games: 'เกม', 'เล่นเกม', 'ฉาก', 'มีฉาก'

#### การทำงาน (บรรทัด 415-437)

ฟังก์ชัน `is_informational_context()` ดูบริบทก่อนหน้า keyword 80 อักขระ และตรวจสอบว่ามี informational marker หรือไม่

**ตัวอย่าง**:
"ผู้รับบริการเข้าร่วมอบรมเรื่องการป้องกันยาเสพติด"
→ มี "อบรม" → informational context → กรองออก

"ผู้รับบริการติดยาเสพติด"
→ ไม่มี informational marker → เก็บไว้

### 2.6 Problem-Specific Rules

> **ที่มา**: `h2l/detector.py` บรรทัด 876-892

นอกจากกลไกทั่วไปแล้ว แต่ละรหัสปัญหาหรือหมวดหมู่อาจมีกฎเฉพาะ:

#### Self-Harm Problems (X60-X84)

ต้องมี self-reference (`SELF_REFERENCE_INDICATORS` บรรทัด 887) หรือไม่มีการระบุผู้อื่น

#### Substance Abuse (F10-F19, 1601-1602)

> **ที่มา**: `h2l/detector.py` บรรทัด 444-477

เฝ้าระวัง occupational context (`_OCCUPATIONAL_MARKERS` บรรทัด 444-454, ฟังก์ชัน `is_occupational_context()` บรรทัด 456-477)

#### Parent-Child Problems (02: ปัญหาระหว่างบิดา มารดา บุตร)

> **ที่มา**: `h2l/detector.py` บรรทัด 876-882

ต้องมี actor จากทั้งสองฝ่าย (`PARENT_CHILD_ACTORS` บรรทัด 876-880)

### 2.7 Context Confidence Multiplier

หลังจากผ่านการตรวจสอบบริบททั้งหมด ระบบจะคำนวณ `context_multiplier` เพื่อปรับค่าความเชื่อมั่น โดยพิจารณาจาก:

- **Negation**: strong negation multiplier × 0.1, weak negation × 0.4
- **Actor**: third-person × 0.5-0.7 (ขึ้นกับ severity), self × 1.2
- **Temporal**: past_resolved × 0.3, ongoing × 1.3, recent × 1.1
- **Informational**: × 0.2
- **Problem-specific**: occupational × 0.2, media × 0.2

จำกัดค่าให้อยู่ในช่วง 0.1 - 2.0

### 2.8 Output ของขั้นตอนที่ 2

ผลลัพธ์จากขั้นตอน Context Validation ประกอบด้วย:
- `context_valid`: True/False (ผ่านการตรวจสอบบริบทหรือไม่)
- `context_multiplier`: ค่าคูณ (0.1-2.0)
- `context_details`: รายละเอียดการตรวจสอบแต่ละด้าน (negation, actor, temporal, informational)

หากไม่ผ่าน จะมี `filtered_reason` และ `negation_snippet` (ถ้าเป็นกรณี negation)

---

## ขั้นตอนที่ 3: Confidence Scoring (การคำนวณคะแนนความเชื่อมั่น)

### 3.1 วัตถุประสงค์

ขั้นตอนสุดท้ายคือการรวมหลักฐานทั้งหมดจากขั้นตอนที่ 1 และ 2 เพื่อคำนวณคะแนนความเชื่อมั่น (confidence score) ที่สะท้อนความน่าเชื่อถือของการตรวจจับ

### 3.2 กระบวนการคำนวณ

Confidence Scoring ประกอบด้วย **5 ขั้นตอนย่อย**:

#### ขั้นที่ 1: รวมหลักฐานเบื้องต้น

รวบรวมหลักฐานทั้งหมดจาก candidate:
- นับ keyword ที่ไม่ซ้ำ (unique_keywords)
- นับจำนวนครั้งที่พบทั้งหมด (total_occurrences)
- ประเมินคุณภาพ keyword (keyword_quality)
- คำนวณความครอบคลุม (coverage = unique_keywords / all_keywords_for_code)

#### ขั้นที่ 2: ประเมินคุณภาพหลักฐาน

ประเมินคุณภาพของ keywords โดยพิจารณา:
- **Specificity**: ความจำเพาะ (คำยาว ≥6 อักขระ → 0.4, ≥4 → 0.3, อื่น ๆ → 0.2)
- **Phrase Quality**: เป็นวลี (มีช่องว่าง) → +0.3
- **Ambiguity**: keyword ใน `SUFFIX_AMBIGUOUS_KEYWORDS` → -0.2

เฉลี่ยและ normalize ให้ไม่เกิน 1.0

#### ขั้นที่ 3: คำนวณ Base Confidence

```
BASE_CONFIDENCE = 0.50

evidence_boost:
  - 3+ keywords → 0.25
  - 2 keywords → 0.15
  - 1 keyword → 0.05

quality_factor = 
  keyword_quality × 0.4 + 
  coverage × 0.3 + 
  min(1.0, total_occurrences / 3) × 0.3

base_confidence = BASE_CONFIDENCE + (evidence_boost × quality_factor)
```

#### ขั้นที่ 4: ปรับด้วย Context Multiplier

```
adjusted_confidence = base_confidence × context_multiplier
```

#### ขั้นที่ 5: Clamp และ Normalize

```
confidence = max(0.05, min(0.95, adjusted_confidence))

ถ้า severity ≥ 4 และ confidence ≥ 0.6:
  confidence = min(0.95, confidence × 1.05)
```

### 3.3 Detection Levels

หลังจากคำนวณ confidence แล้ว ระบบจะกำหนด `detection_level`:

- **L1**: confidence ≥ 0.60 และ context_multiplier ≥ 0.80 → ผ่าน L1 โดยตรง
- **L1-NeedsValidation**: confidence ≥ 0.25 → ต้องการ L2 validation
- **L1-Negated**: ไม่ผ่าน context และ context_multiplier ≤ 0.30 → ถูกปฏิเสธชัดเจน
- **L1-Filtered**: confidence < 0.25 หรือไม่ผ่านกฎอื่น → กรองออก

### 3.4 ตัวอย่างการคำนวณจาก Candidate จริง

**ตัวอย่างที่ 1: High Confidence Case**

Input: รหัส 1601 พบ 3 keywords ("สุรา", "ดื่มสุรา", "เหล้า"), 3 occurrences

```
ขั้นที่ 1-2: รวมหลักฐาน
  unique_keywords = 3
  keyword_quality = 0.75 (คำยาว + มีวลี)
  coverage = 0.33 (3/9 keywords ของรหัส 1601)

ขั้นที่ 3: คำนวณ base confidence
  evidence_boost = 0.25 (มี 3 keywords)
  quality_factor = 0.75×0.4 + 0.33×0.3 + 1.0×0.3 = 0.699
  base_confidence = 0.50 + (0.25 × 0.699) = 0.675

ขั้นที่ 4: ปรับด้วย context
  context_multiplier = 1.2 (actor=self, temporal=ongoing)
  adjusted_confidence = 0.675 × 1.2 = 0.810

ขั้นที่ 5: Finalize
  confidence = 0.810 × 1.05 = 0.851 (boost จาก severity=4)
  
Output: confidence = 0.851, detection_level = "L1"
```

**ตัวอย่างที่ 2: Negated Case**

Input: รหัส X60 พบ 1 keyword ("ฆ่าตัวตาย"), strong negation detected

```
ขั้นที่ 1-3: Base confidence
  base_confidence = 0.50 + 0.05 = 0.55 (มี 1 keyword)

ขั้นที่ 4: ปรับด้วย context
  context_multiplier = 0.1 (strong negation)
  adjusted_confidence = 0.55 × 0.1 = 0.055

ขั้นที่ 5: Clamp
  confidence = max(0.05, 0.055) = 0.055

Output: confidence = 0.055, detection_level = "L1-Negated"
```

### 3.5 Final Output Structure

ผลลัพธ์สุดท้ายจาก L1 Detection รวมข้อมูลจากทั้ง 3 ขั้นตอน:

- จาก Keyword Matching: matched_keywords, matched_spans
- จาก Context Validation: context_valid, context_multiplier, context_details
- จาก Confidence Scoring: confidence, detection_level, evidence_quality

---

## การส่งต่อไปยัง L2

Candidates จะถูกส่งไปยัง L2 Validation เมื่อ:

1. **detection_level = "L1-NeedsValidation"**
   - confidence อยู่ระหว่าง 0.25-0.60
   - หรือ context_multiplier < 0.80

2. **มี conflict หรือความคลุมเครือ**
   - หลาย candidates มี keywords ที่ทับซ้อนกัน
   - บริบทไม่ชัดเจน

3. **เป็นปัญหาที่มีความอ่อนไหว (sensitive categories)**
   - X60-X84 (self-harm)
   - Violence/abuse cases
   - Substance abuse

Candidates ที่มี detection_level = "L1" และ confidence ≥ 0.60 อาจถูกใช้โดยตรงหรือส่ง L2 เพื่อค้นหา implicit problems เพิ่มเติม

---

## สรุป

L1 Detection เป็นกระบวนการสามขั้นตอนที่ทำงานต่อเนื่องและเสริมกันเพื่อให้ได้ผลลัพธ์ที่แม่นยำ:

1. **Keyword Matching** (`h2l/detector.py` บรรทัด 47-169) ค้นหาคำสำคัญด้วยการตรวจสอบขอบเขตคำอย่างเข้มงวด ลด false positive จากการ substring matching

2. **Context Validation** (`h2l/detector.py` บรรทัด 176-892, `h2l/negation_handler.py`) ตรวจสอบบริบทหลายมิติ รวมถึง actor identification, negation detection, temporal analysis, informational filtering และ problem-specific rules เพื่อยืนยันว่าคำสำคัญที่พบบ่งบอกถึงปัญหาจริง

3. **Confidence Scoring** รวมหลักฐานทั้งหมดและคำนวณคะแนนความเชื่อมั่นที่สะท้อนคุณภาพของการตรวจจับ พร้อมกำหนด detection level เพื่อตัดสินว่าควรใช้ผลโดยตรงหรือส่งต่อไปยัง L2

การออกแบบนี้ช่วยให้ L1 Detection มีความรวดเร็ว (ไม่ต้องใช้ LLM) แต่ยังคงความแม่นยำสูงและสามารถจัดการกับความซับซ้อนของภาษาไทยได้อย่างมีประสิทธิภาพ
