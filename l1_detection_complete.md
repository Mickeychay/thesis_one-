# การทำงานของระบบตรวจจับปัญหาระดับ L1 (L1 Detection)

## ภาพรวม

การตรวจจับปัญหาระดับ L1 (L1 Detection) เป็นชั้นแรกของกระบวนการตรวจจับปัญหาทางสังคมในระบบ H2L ซึ่งออกแบบมาเพื่อให้มีความรวดเร็วและประหยัดทรัพยากร โดยอาศัยเทคนิคการประมวลผลภาษาธรรมชาติเชิงกฎ (Rule-based NLP) และการวิเคราะห์บริบทเชิงภาษาศาสตร์ โดยไม่ต้องใช้โมเดลภาษาขนาดใหญ่ในขั้นตอนนี้

L1 Detection ประกอบด้วย **3 ขั้นตอนหลัก** ที่ทำงานต่อเนื่องกัน:

1. **Keyword Matching** (การจับคู่คำสำคัญ)
2. **Context Validation** (การตรวจสอบบริบท)
3. **Confidence Scoring** (การคำนวณคะแนนความเชื่อมั่น)

กระบวนการทั้งสามขั้นตอนถูก implement หลักใน module `h2l/detector.py` และทำงานร่วมกับ `h2l/negation_handler.py` สำหรับการตรวจจับประโยคปฏิเสธ

## ขั้นตอนที่ 1: Keyword Matching (การจับคู่คำสำคัญ)

### 1.1 วัตถุประสงค์

ขั้นตอนแรกมีเป้าหมายเพื่อค้นหาคำสำคัญ (keywords) ที่ปรากฏในข้อความของเคส โดยแต่ละรหัสปัญหาใน taxonomy จะมีชุดคำสำคัญที่กำหนดไว้ล่วงหน้า การค้นพบคำสำคัญเหล่านี้เป็นสัญญาณเบื้องต้นว่าอาจมีปัญหานั้นอยู่ในเคส

### 1.2 การตรวจสอบขอบเขตคำ (Word Boundary Detection)

ความท้าทายหลักของการจับคู่คำสำคัญในภาษาไทยคือการที่ภาษาไทยไม่มีการเว้นวรรคระหว่างคำ ทำให้การค้นหาแบบ substring ธรรมดาอาจให้ผลบวกปลอม (false positive) ได้ง่าย ตัวอย่างเช่น:

- ค้นหาคำ "ตาย" อาจพบใน "ฆ่าตัว**ตาย**" (ถูกต้อง) แต่ก็พบใน "เนื้อ**ตาย**" หรือ "อาการ**ตาย**ชา" (ไม่ถูกต้อง)
- ค้นหาคำ "สุรา" อาจพบใน "ดื่ม**สุรา**" (ถูกต้อง) แต่ก็พบใน "อา**สุรา**" หรือ "**สุรา**ษฎร์" (ไม่ถูกต้อง)

ระบบจึงใช้กลไกการตรวจสอบขอบเขตคำ (word boundary checking) เพื่อให้แน่ใจว่าคำสำคัญที่พบเป็นคำจริง ไม่ใช่เพียงส่วนหนึ่งของคำอื่น

#### การทำงานของ Word Boundary Detection

> **ที่มา**: `h2l/detector.py` บรรทัด 86-114

```python
def is_word_boundary_match(keyword: str, text: str, start: int) -> bool:
    """
    ตรวจว่า keyword ที่พบตำแหน่ง start เป็นคำจริง ไม่ใช่เศษกลางคำอื่น
    
    กฎการตรวจสอบ:
    - คำที่ไม่ใช่ภาษาไทย: ใช้ขอบเขตแบบ regex \\b
    - คำไทยสั้น (< 3 อักขระ): ต้องชนขอบโทเคนทั้งสองด้าน
    - คำไทยยาว (>= 3 อักขระ): ชนขอบด้านใดด้านหนึ่งก็พอ
    """
    if not keyword or start < 0:
        return False
    
    end = start + len(keyword)
    if end > len(text):
        return False
    
    # สำหรับคำที่ไม่ใช่ภาษาไทย (เช่น COPD, HIV)
    if not _contains_thai(keyword):
        left = text[start - 1] if start > 0 else " "
        right = text[end] if end < len(text) else " "
        left_ok = not (left.isascii() and left.isalnum())
        right_ok = not (right.isascii() and right.isalnum())
        return left_ok and right_ok
    
    # สำหรับคำภาษาไทย: ใช้ pythainlp tokenizer
    starts, ends = _token_boundaries(text)
    left_hard = start == 0 or not _contains_thai(text[start - 1])
    right_hard = end >= len(text) or not _contains_thai(text[end])
    
    # คำสั้น (< 3 อักขระ) ต้องชนขอบทั้งสองด้าน
    if len(keyword) < MIN_UNAMBIGUOUS_THAI_KEYWORD:  # = 3
        return (start in starts or left_hard) and (end in ends or right_hard)
    
    # คำยาว: ชนขอบด้านใดด้านหนึ่งก็พอ
    return (start in starts) or (end in ends) or left_hard or right_hard
```

**หลักการทำงาน**:

1. **Token Boundary Caching** (`h2l/detector.py` บรรทัด 61-83): ระบบใช้ pythainlp's newmm tokenizer ตัดคำข้อความทั้งหมดและเก็บตำแหน่งเริ่มต้น-สิ้นสุดของแต่ละโทเคนไว้ใน cache

2. **Hard Boundaries**: ตรวจสอบว่าข้างซ้าย/ขวาของคำสำคัญเป็นอักขระที่ไม่ใช่ภาษาไทย (เช่น วรรคตอน ตัวเลข ภาษาอังกฤษ) ซึ่งถือเป็นขอบเขตคำที่ชัดเจน

3. **Ambiguous Keywords** (`h2l/detector.py` บรรทัด 137-141): คำที่มีความคลุมเครือสูง (เช่น "ตาย", "ร้าง") จะต้องมี co-evidence จากคำสำคัญอื่นของรหัสเดียวกัน

### 1.3 การค้นหาและบันทึกตำแหน่ง

> **ที่มา**: `h2l/detector.py` บรรทัด 117-127

ระบบค้นหาคำสำคัญทุกครั้งที่ปรากฏในข้อความและบันทึกตำแหน่งทั้งหมด:

```python
def find_word_boundary_occurrences(text: str, keyword: str) -> List[int]:
    """คืนทุกตำแหน่งของ keyword ที่ผ่านการตรวจขอบเขตคำ"""
    positions = []
    if not keyword:
        return positions
    
    start = text.find(keyword)
    while start >= 0:
        if is_word_boundary_match(keyword, text, start):
            positions.append(start)
        start = text.find(keyword, start + 1)
    
    return positions
```

**ข้อมูลที่บันทึก** สำหรับแต่ละคำสำคัญที่พบ:
- `keyword`: คำสำคัญที่พบ
- `positions`: รายการตำแหน่งทั้งหมดที่พบ (character indices)
- `context`: ข้อความรอบ ๆ แต่ละตำแหน่ง (สำหรับการตรวจสอบบริบทในขั้นถัดไป)

### 1.4 Output ของขั้นตอนที่ 1

ผลลัพธ์จากขั้นตอน Keyword Matching คือรายการ **raw candidates** ที่ประกอบด้วย:

```python
{
    "code": "1601",
    "name": "การใช้สุราและแอลกอฮอล์",
    "matched_keywords": ["สุรา", "ดื่มสุรา", "เหล้า"],
    "matched_spans": [
        {"keyword": "ดื่มสุรา", "start": 145, "end": 153},
        {"keyword": "เหล้า", "start": 278, "end": 282}
    ],
    "category": "16: ปัญหาสารเสพติด",
    "severity": 4
}
```

Candidates เหล่านี้จะถูกส่งต่อไปยังขั้นตอนที่ 2 เพื่อตรวจสอบบริบท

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

#### วัตถุประสงค์

การระบุว่าปัญหานั้นเกิดขึ้นกับใคร เป็นกลไกสำคัญที่ช่วยแยกแยะระหว่าง:
- ปัญหาของผู้รับบริการเอง (first-person problem)
- ปัญหาของบุคคลอื่นในครอบครัว (third-person problem)
- บริบทข้อมูลทั่วไป (informational context)

#### กลุ่มประธานที่ระบบตรวจจับ

> **ที่มา**: `h2l/detector.py` บรรทัด 176-190 (_THIRD_PERSON_ACTORS), บรรทัด 887 (SELF_REFERENCE_INDICATORS)

**Third-Person Actors** (บุคคลที่สาม):
```python
_THIRD_PERSON_ACTORS = {
    # สมาชิกในครอบครัว
    'สามี', 'ภรรยา', 'คู่สมรส', 'แฟน',
    'มารดา', 'บิดา', 'แม่', 'พ่อ',
    'ลูก', 'บุตร', 'ธิดา', 'ลูกสาว', 'ลูกชาย',
    'พี่', 'น้อง', 'ปู่', 'ย่า', 'ตา', 'ยาย', 'หลาน',
    'ญาติ',
    
    # บริบทข้อมูล
    'แผ่นพับ', 'โปสเตอร์', 'เอกสาร', 'บทความ',
}
```

**Self-Reference Indicators** (การอ้างอิงตนเอง):
```python
SELF_REFERENCE_INDICATORS = [
    "ตัวเอง", "ตนเอง", "ฉัน", "ผม", "ดิฉัน", 
    "ข้าพเจ้า", "ตน", "ตัวของตนเอง"
]
```

#### การทำงาน

ระบบค้นหา actor cues ในหน้าต่างรอบ ๆ คำสำคัญ (โดยทั่วไป 80-100 อักขระก่อนหน้า):

```python
def detect_actor(text: str, keyword_pos: int, window: int = 80) -> Dict:
    """
    ระบุประธานของปัญหาจากบริบทรอบ keyword
    
    Returns:
        {
            'actor_type': 'self' | 'third_person' | 'unknown',
            'actor': ชื่อประธานที่พบ (ถ้ามี),
            'confidence': ความเชื่อมั่นในการระบุ
        }
    """
    # ดูบริบทก่อนหน้า keyword
    start = max(0, keyword_pos - window)
    context = text[start:keyword_pos]
    
    # ตรวจหา third-person actors
    for actor in _THIRD_PERSON_ACTORS:
        if actor in context:
            # ตรวจสอบว่าเป็นประธานจริงหรือเป็นส่วนหนึ่งของประโยค
            return {
                'actor_type': 'third_person',
                'actor': actor,
                'confidence': 0.8
            }
    
    # ตรวจหา self-reference
    for ref in SELF_REFERENCE_INDICATORS:
        if ref in context:
            return {
                'actor_type': 'self',
                'actor': ref,
                'confidence': 0.9
            }
    
    # ไม่พบ actor ที่ชัดเจน
    return {
        'actor_type': 'unknown',
        'actor': None,
        'confidence': 0.5
    }
```

#### การใช้ผลลัพธ์

- **Third-Person Medical Context**: สำหรับปัญหาทางการแพทย์ (NCDs, โรคเรื้อรัง) ถ้าประธานเป็นบุคคลที่สาม จะถูกกรองออก
  
  ตัวอย่าง:
  - "**สามี**เป็นเบาหวาน" → กรองออก (ปัญหาของสามี ไม่ใช่ผู้รับบริการ)
  - "ผู้รับบริการเป็นเบาหวาน" → เก็บไว้ (ปัญหาของผู้รับบริการ)

- **Family Problem Context**: สำหรับปัญหาครอบครัว การระบุ actor ช่วยในการจำแนกประเภท
  
  ตัวอย่าง:
  - "**ลูก**ถูกทำร้าย" → รหัส 0206 (ปัญหาพฤติกรรมบุตร/การถูกทำร้าย)
  - "**สามี**ทำร้ายภรรยา" → รหัส 0102 (ความรุนแรงระหว่างคู่สมรส)

### 2.3 Negation Detection (การตรวจจับประโยคปฏิเสธ)

การตรวจจับประโยคปฏิเสธเป็นกลไกสำคัญที่สุดในการลด false positive โดยโมดูล `negation_handler.py` รับผิดชอบในส่วนนี้ทั้งหมด

#### 2.3.1 หลักการทำงาน

Negation Detection ใช้เทคนิค **3 ประการหลัก** ที่ทำงานร่วมกัน:

**A. การใช้ตำแหน่ง Span ของคำสำคัญ**

> **ที่มา**: `h2l/negation_handler.py` บรรทัด 100-179

ระบบรับตำแหน่งที่แน่นอน (character index) ของคำสำคัญจาก Keyword Matching เพื่อใช้เป็นจุดอ้างอิง:

```python
def find_negation_context(text: str, keyword: str, keyword_pos: int,
                          problem_code: str = None,
                          window: int = 5) -> Tuple[bool, str, str]:
    """
    ตรวจสอบว่ามี negation ใกล้ keyword หรือไม่
    
    Args:
        text: ข้อความเต็ม
        keyword: คำสำคัญที่ตรวจพบ
        keyword_pos: ตำแหน่งเริ่มต้นของ keyword (character index)
        problem_code: รหัสปัญหา
        window: จำนวนคำที่มองรอบ ๆ (default 5 คำ)
    
    Returns:
        (is_negated, negation_type, negation_snippet)
    """
```

**B. Adaptive Backward Window (หน้าต่างค้นหาแบบปรับขนาดได้)**

ระบบคำนวณหน้าต่างการค้นหาตามภาษาไทย:

```python
# คำนวณขนาดหน้าต่างเป็นอักขระ
# ประมาณ 1 คำไทย ≈ 6 อักขระ
char_window = window * 6  # default: 5 คำ = 30 อักขระ
start = max(0, keyword_pos - char_window)
end = min(len(text), keyword_pos + len(keyword) + char_window)
```

**C. Clause Boundaries Detection (การจำกัดขอบเขตอนุประโยค)**

> **ที่มา**: `h2l/negation_handler.py` บรรทัด 72-78

ระบบตรวจสอบว่าหน้าต่างข้ามขอบเขตประโยคหรือไม่:

```python
# ตรวจสอบว่าหน้าต่างข้ามขอบเขตประโยคหรือไม่
if crosses_sentence_boundary(text, start, end):
    # ปรับหน้าต่างให้อยู่ในประโยคเดียวกัน
    left_start = start
    for i in range(keyword_pos - 1, start - 1, -1):
        if text[i] in '.!?\n':
            left_start = i + 1
            break
    
    right_end = end
    for i in range(keyword_pos + len(keyword), end):
        if text[i] in '.!?\n':
            right_end = i
            break
    
    start, end = left_start, right_end
```

#### 2.3.2 ระดับความแข็งแกร่งของคำปฏิเสธ

**Strong Negation** (คำปฏิเสธแรง):
```python
STRONG_NEGATION = [
    'ไม่เคย',        # never
    'ปฏิเสธว่า',     # deny that
    'ยืนยันว่าไม่',   # confirm that not
    'แน่ใจว่าไม่',    # certain that not
    'ไม่มีปัญหา',    # no problem
]
```

**Weak Negation** (คำปฏิเสธอ่อน):
```python
WEAK_NEGATION = [
    'ไม่',          # not
    'ไม่ได้',       # didn't/can't
    'ไม่ใช่',       # is not
]
```

การตัดสินใจกรอง:
- **Strong negation**: กรองออกทันที (เชื่อถือได้)
- **Weak negation**: ต้องอยู่ภายใน 15 อักขระจาก keyword และพิจารณา context เพิ่มเติม

#### 2.3.3 กรณีพิเศษและข้อยกเว้น

**Financial Resource Exception**:
```python
# "ไม่มี" + ทรัพยากร = ปัญหา (ไม่ใช่การปฏิเสธ)
FINANCIAL_RESOURCES = [
    'เงิน', 'รายได้', 'งาน', 'ที่อยู่', 'บ้าน',
    'อาหาร', 'น้ำ', 'ไฟฟ้า', 'ประกัน'
]

# ตัวอย่าง:
# "ไม่มีเงิน" → ปัญหาการเงิน (รหัส 1001) ✓
# "ไม่มีปัญหาเรื่องเงิน" → การปฏิเสธ ✗
```

**Negation Exceptions**:
```python
NEGATION_EXCEPTIONS = [
    # Double negation
    r'ไม่ใช่ว่าไม่มี',
    r'ไม่ได้ไม่มี',
    
    # Uncertainty  
    r'ไม่แน่ใจว่า(ไม่|ไม่มี)',
    r'ไม่รู้ว่า(ไม่|ไม่มี)',
    
    # Conditional
    r'ถ้า(ไม่|ไม่มี)',
    r'หาก(ไม่|ไม่มี)',
]
```

**Negation-Sensitive Categories**:
```python
# ปัญหาที่การปฏิเสธอาจไม่น่าเชื่อถือ
NEGATION_SENSITIVE_CATEGORIES = {
    'crisis',      # X60-X84: suicide/self-harm
    'violence',    # Abuse cases
    'substance',   # F10-F19: substance abuse
}

# สำหรับ categories เหล่านี้
# ใช้ strong negation เท่านั้น และเฉพาะเมื่อ confidence < 0.5
```

### 2.4 Temporal Context Analysis (การวิเคราะห์บริบทเวลา)

#### วัตถุประสงค์

การแยกแยะระหว่างปัญหาที่:
- เกิดขึ้นในปัจจุบันและยังคงดำเนินอยู่ (current/ongoing)
- เคยเกิดขึ้นในอดีตแต่ได้รับการแก้ไขแล้ว (past/resolved)
- อาจเกิดขึ้นในอนาคต (future/potential)

#### Temporal Markers

ระบบใช้ **5 แกน (axes)** ของ temporal markers:

**Axis 1: Past-Time Reference** (อ้างอิงเวลาอดีต - ไม่บ่งบอกการแก้ไข):
```python
PAST_TIME_MARKERS = [
    "เคย", "เมื่อก่อน", "ในอดีต", "อดีต", "สมัยก่อน", "แต่ก่อน",
    "ปีที่แล้ว", "ปีก่อน", "เดือนที่แล้ว", "เดือนก่อน",
    "สัปดาห์ที่แล้ว", "สัปดาห์ก่อน"
]
```

**Axis 2: Recent-Past Reference** (อดีตใกล้ - ยังถือว่าปัจจุบัน):
```python
RECENT_PAST_MARKERS = [
    "เมื่อคืน", "คืนนี้", "เมื่อวาน", "เมื่อวานนี้", 
    "เมื่อเช้า", "เช้านี้", "วันนี้", 
    "เมื่อสักครู่", "เพิ่ง", "เพิ่งจะ", "ล่าสุด"
]
```

**Axis 3: Explicit Resolution** (การแก้ไขที่ชัดเจน):
```python
RESOLUTION_MARKERS = [
    # Recovery
    "หายแล้ว", "หายดีแล้ว", "ดีขึ้นแล้ว", "รักษาจนหาย",
    
    # Relationship ended  
    "หย่ากันแล้ว", "แยกทางกันแล้ว", "เลิกกันแล้ว",
    "เสียชีวิตแล้ว",
    
    # Action stopped
    "หยุดทำแล้ว", "เลิกทำแล้ว", "เลิกดื่มแล้ว",
    "ไม่ได้ทำอีกแล้ว",
    
    # Generic closure
    "แก้ไขแล้ว", "คลี่คลายแล้ว", "ยุติแล้ว"
]
```

**Axis 4: Present Deictic** (ชี้เวลาปัจจุบัน - เป็นกลาง):
```python
PRESENT_DEICTIC_MARKERS = [
    "ปัจจุบัน", "ตอนนี้", "ขณะนี้", 
    "ทุกวันนี้", "เวลานี้"
]
```

**Axis 5: Ongoing Aspect** (ด้านที่ดำเนินอยู่):
```python
ONGOING_MARKERS = [
    "กำลัง", "อยู่ในขณะนี้", "ยังคง", "ยัง", 
    "ต่อเนื่อง", "เรื่อยมา",
    "ทุกวัน", "เสมอ", "เป็นประจำ", 
    "บ่อยครั้ง", "ซ้ำ ๆ", "ตลอดมา"
]
```

#### กฎการตัดสิน

```python
def classify_temporal_status(text: str, keyword_pos: int) -> str:
    """
    จำแนกสถานะเวลาของปัญหา
    
    Returns: 'current' | 'past_resolved' | 'recent' | 'ongoing' | 'unknown'
    """
    context = get_context_window(text, keyword_pos, window=100)
    
    # ตรวจหา Resolution + Past → ปัญหาที่แก้ไขแล้ว
    if any(m in context for m in RESOLUTION_MARKERS):
        if any(m in context for m in PAST_TIME_MARKERS):
            return 'past_resolved'
    
    # ตรวจหา Recent Past → ยังถือว่าปัจจุบัน
    if any(m in context for m in RECENT_PAST_MARKERS):
        return 'recent'
    
    # ตรวจหา Ongoing → ดำเนินอยู่
    if any(m in context for m in ONGOING_MARKERS):
        return 'ongoing'
    
    # ตรวจหา Present + Positive State → แก้ไขแล้ว
    if any(m in context for m in PRESENT_DEICTIC_MARKERS):
        if any(m in context for m in POSITIVE_STATE_TERMS):
            return 'past_resolved'
    
    # Default: ถือว่าเป็นปัจจุบัน
    return 'current'
```

**ตัวอย่างการใช้งาน**:

```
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
```

### 2.5 Informational Context Filtering

#### วัตถุประสงค์

กรองกรณีที่คำสำคัญปรากฏในบริบทข้อมูล/สื่อ ไม่ใช่ปัญหาจริงของผู้รับบริการ

#### Informational Markers

```python
_INFORMATIONAL_MARKERS = [
    # Media consumption
    'อ่านข่าว', 'ดูข่าว', 'ฟังข่าว', 'ข่าว', 'รายงานข่าว',
    'ดูหนัง', 'ดูละคร', 'ดูซีรีย์',
    
    # Educational materials
    'เรียน', 'บทเรียน', 'หลักสูตร', 'คอร์ส',
    
    # Research/work
    'ค้นคว้า', 'วิจัย', 'ศึกษา', 'งานวิจัย',
    
    # Screening/assessment
    'แบบคัดกรอง', 'แบบสอบถาม', 'แบบประเมิน',
    'มีคำถามว่า', 'ถามว่า',
    
    # Witnessing/testimony
    'พยาน', 'เตรียมให้ปากคำ',
    
    # Media/games
    'เกม', 'เล่นเกม', 'ฉาก', 'มีฉาก',
    
    # Writing assignments
    'เขียนเรียงความ', 'เรียงความ', 'การบ้าน',
]
```

#### การทำงาน

```python
def is_informational_context(keyword: str, text: str, start: int) -> bool:
    """
    ตรวจว่า keyword อยู่ในบริบท informational หรือไม่
    
    Examples:
    - "อ่านข่าวยาเสพติดระบาด" → True (informational)
    - "แบบคัดกรองมีคำถามว่าเคยคิดฆ่าตัวตายหรือไม่" → True
    - "เล่นเกมที่มีฉากทำร้าย" → True  
    - "ใช้ยาเสพติดจริง" → False (ปัญหาจริง)
    """
    # ดู context ก่อนหน้า keyword (80 อักขระ)
    window_start = max(0, start - 80)
    context = text[window_start:start + len(keyword)]
    
    return any(marker in context for marker in _INFORMATIONAL_MARKERS)
```

**ตัวอย่าง**:
```
"ผู้รับบริการเข้าร่วมอบรมเรื่องการป้องกันยาเสพติด"
→ มี "อบรม" → informational context
→ กรองออก

"ผู้รับบริการติดยาเสพติด"
→ ไม่มี informational marker
→ เก็บไว้
```

### 2.6 Problem-Specific Rules

นอกจากกลไกทั่วไปแล้ว แต่ละรหัสปัญหาหรือหมวดหมู่อาจมีกฎเฉพาะ:

#### Self-Harm Problems (X60-X84)

```python
# ต้องมี self-reference หรือไม่มีการระบุผู้อื่น
if problem_code in ['X60', 'X64', 'X84']:
    has_self_ref = any(ref in context for ref in SELF_REFERENCE_INDICATORS)
    has_other_ref = any(actor in context for actor in _THIRD_PERSON_ACTORS)
    
    if has_other_ref and not has_self_ref:
        # "ลูกคิดฆ่าตัวตาย" → ไม่ใช่ปัญหาของผู้รับบริการโดยตรง
        context_valid = False
```

#### Substance Abuse (F10-F19, 1601-1602)

```python
# เฝ้าระวัง occupational context
occupational_phrases = [
    'เคยทำงาน', 'ในประวัติการทำงาน',
    'เคยดูแล', 'เคยดูแลผู้ป่วย'
]

if any(phrase in context for phrase in occupational_phrases):
    # "เคยดูแลผู้ป่วยติดสุราในประวัติการทำงาน" → occupational
    context_valid = False
```

#### Parent-Child Problems (02: ปัญหาระหว่างบิดา มารดา บุตร)

```python
# ต้องมี actor จากทั้งสองฝ่าย
parent_actors = PARENT_CHILD_ACTORS["parent"]
child_actors = PARENT_CHILD_ACTORS["child"]

has_parent = any(actor in context for actor in parent_actors)
has_child = any(actor in context for actor in child_actors)

if not (has_parent and has_child):
    # ต้องมีทั้งพ่อ/แม่ และ ลูก ในบริบทเดียวกัน
    confidence_multiplier *= 0.7
```

### 2.7 Context Confidence Multiplier

หลังจากผ่านการตรวจสอบบริบททั้งหมด ระบบจะคำนวณ `context_multiplier` เพื่อปรับค่าความเชื่อมั่น:

```python
def calculate_context_multiplier(candidate: Dict, 
                                 context_checks: Dict) -> float:
    """
    คำนวณ confidence multiplier จากผลการตรวจสอบบริบท
    
    Args:
        candidate: ข้อมูล candidate
        context_checks: ผลการตรวจสอบแต่ละด้าน
            {
                'negation': {'detected': bool, 'type': str},
                'actor': {'type': str, 'confidence': float},
                'temporal': {'status': str},
                'informational': bool,
                'problem_specific': Dict
            }
    
    Returns:
        multiplier: ค่าคูณความเชื่อมั่น (0.1 - 2.0)
    """
    multiplier = 1.0
    
    # Negation
    if context_checks['negation']['detected']:
        if context_checks['negation']['type'] == 'strong':
            multiplier *= 0.1  # ลดลงมาก
        else:  # weak
            multiplier *= 0.4
    
    # Actor
    actor = context_checks['actor']
    if actor['type'] == 'third_person':
        # ปัญหาของบุคคลอื่น
        if candidate['severity'] >= 4:
            multiplier *= 0.7  # ยังคงสำคัญ
        else:
            multiplier *= 0.5
    elif actor['type'] == 'self':
        multiplier *= 1.2  # เพิ่มความเชื่อมั่น
    
    # Temporal
    temporal = context_checks['temporal']['status']
    if temporal == 'past_resolved':
        multiplier *= 0.3  # ปัญหาที่แก้ไขแล้ว
    elif temporal == 'ongoing':
        multiplier *= 1.3  # ปัญหาที่ดำเนินอยู่
    elif temporal == 'recent':
        multiplier *= 1.1  # ยังถือว่าปัจจุบัน
    
    # Informational
    if context_checks['informational']:
        multiplier *= 0.2  # บริบทข้อมูล ไม่ใช่ปัญหาจริง
    
    # Problem-specific adjustments
    if context_checks['problem_specific'].get('occupational'):
        multiplier *= 0.2
    
    if context_checks['problem_specific'].get('media'):
        multiplier *= 0.2
    
    # จำกัดค่าให้อยู่ในช่วง
    multiplier = max(0.1, min(2.0, multiplier))
    
    return multiplier
```

### 2.8 Output ของขั้นตอนที่ 2

ผลลัพธ์จากขั้นตอน Context Validation:

```python
{
    "code": "1601",
    "name": "การใช้สุราและแอลกอฮอล์",
    "matched_keywords": ["สุรา", "ดื่มสุรา"],
    "matched_spans": [...],
    "context_valid": True,  # ผ่านการตรวจสอบบริบท
    "context_multiplier": 1.2,  # ค่าปรับจากบริบท
    "context_details": {
        "negation": {"detected": False},
        "actor": {"type": "self", "confidence": 0.9},
        "temporal": {"status": "ongoing"},
        "informational": False
    }
}
```

หรือในกรณีที่ไม่ผ่าน:

```python
{
    "code": "1601",
    "matched_keywords": ["สุรา"],
    "context_valid": False,
    "context_multiplier": 0.2,
    "filtered_reason": "negation_strong",
    "negation_snippet": "...ไม่เคยดื่มสุรา..."
}
```

## ขั้นตอนที่ 3: Confidence Scoring (การคำนวณคะแนนความเชื่อมั่น)

### 3.1 วัตถุประสงค์

ขั้นตอนสุดท้ายคือการรวมหลักฐานทั้งหมดจากขั้นตอนที่ 1 และ 2 เพื่อคำนวณคะแนนความเชื่อมั่น (confidence score) ที่สะท้อนความน่าเชื่อถือของการตรวจจับ

### 3.2 กระบวนการคำนวณ

Confidence Scoring ประกอบด้วย **5 ขั้นตอนย่อย**:

#### ขั้นที่ 1: รวมหลักฐานเบื้องต้น

```python
def collect_evidence(candidate: Dict) -> Dict:
    """
    รวบรวมหลักฐานทั้งหมดจาก candidate
    
    Returns:
        {
            'unique_keywords': List[str],
            'total_occurrences': int,
            'keyword_quality': float,
            'coverage': float
        }
    """
    # นับ keyword ที่ไม่ซ้ำ
    unique_keywords = list(set(candidate['matched_keywords']))
    
    # นับจำนวนครั้งที่พบทั้งหมด
    total_occurrences = sum(
        len(span['positions']) 
        for span in candidate['matched_spans']
    )
    
    # ประเมินคุณภาพ keyword
    keyword_quality = assess_keyword_quality(unique_keywords)
    
    # คำนวณความครอบคลุม
    all_keywords_for_code = get_all_keywords(candidate['code'])
    coverage = len(unique_keywords) / len(all_keywords_for_code)
    
    return {
        'unique_keywords': unique_keywords,
        'total_occurrences': total_occurrences,
        'keyword_quality': keyword_quality,
        'coverage': coverage
    }
```

#### ขั้นที่ 2: ประเมินคุณภาพหลักฐาน

```python
def assess_keyword_quality(keywords: List[str]) -> float:
    """
    ประเมินคุณภาพของ keywords
    
    พิจารณา:
    - Specificity: ความจำเพาะ (คำยาวมีคุณภาพสูงกว่า)
    - Phrase Quality: เป็นวลีหรือคำประกอบ
    - Ambiguity: ความคลุมเครือ
    """
    quality_score = 0.0
    
    for keyword in keywords:
        # ความยาว → ความจำเพาะ
        if len(keyword) >= 6:
            quality_score += 0.4
        elif len(keyword) >= 4:
            quality_score += 0.3
        else:
            quality_score += 0.2
        
        # เป็นวลี (มีช่องว่าง) → คุณภาพสูง
        if ' ' in keyword:
            quality_score += 0.3
        
        # ตรวจสอบความคลุมเครือ
        if keyword in SUFFIX_AMBIGUOUS_KEYWORDS:
            quality_score -= 0.2
    
    # เฉลี่ยและ normalize
    return min(1.0, quality_score / len(keywords))
```

#### ขั้นที่ 3: คำนวณ Base Confidence

```python
def calculate_base_confidence(evidence: Dict, 
                              candidate: Dict) -> float:
    """
    คำนวณความเชื่อมั่นพื้นฐานจากหลักฐาน
    
    Formula:
    base = BASE_CONF + (evidence_boost * quality_factor)
    """
    BASE_CONFIDENCE = 0.50  # จุดเริ่มต้น
    
    # Evidence boost จากจำนวน keywords
    evidence_boost = 0.0
    n_keywords = len(evidence['unique_keywords'])
    
    if n_keywords >= 3:
        evidence_boost = 0.25
    elif n_keywords == 2:
        evidence_boost = 0.15
    elif n_keywords == 1:
        evidence_boost = 0.05
    
    # Quality factor
    quality_factor = (
        evidence['keyword_quality'] * 0.4 +
        evidence['coverage'] * 0.3 +
        min(1.0, evidence['total_occurrences'] / 3) * 0.3
    )
    
    base_confidence = BASE_CONFIDENCE + (evidence_boost * quality_factor)
    
    return base_confidence
```

#### ขั้นที่ 4: ปรับด้วย Context Multiplier

```python
def apply_context_adjustment(base_confidence: float,
                            context_multiplier: float) -> float:
    """
    ปรับความเชื่อมั่นด้วย context multiplier
    """
    adjusted_confidence = base_confidence * context_multiplier
    return adjusted_confidence
```

#### ขั้นที่ 5: Clamp และ Normalize

```python
def finalize_confidence(confidence: float,
                       candidate: Dict) -> float:
    """
    จำกัดค่าให้อยู่ในช่วงที่เหมาะสม และปรับตาม severity
    """
    # Clamp ให้อยู่ใน 0.05-0.95
    confidence = max(0.05, min(0.95, confidence))
    
    # ปรับเล็กน้อยตาม severity (สำหรับปัญหาร้ายแรง)
    if candidate['severity'] >= 4 and confidence >= 0.6:
        confidence = min(0.95, confidence * 1.05)
    
    return confidence
```

### 3.3 Detection Levels

หลังจากคำนวณ confidence แล้ว ระบบจะกำหนด `detection_level`:

```python
def assign_detection_level(confidence: float,
                          context_valid: bool,
                          context_multiplier: float) -> str:
    """
    กำหนดระดับการตรวจจับ
    
    Returns:
        'L1' | 'L1-NeedsValidation' | 'L1-Negated' | 'L1-Filtered'
    """
    # กรณีถูกปฏิเสธหรือไม่ผ่าน context
    if not context_valid:
        if context_multiplier <= 0.3:
            return 'L1-Negated'  # ถูกปฏิเสธชัดเจน
        else:
            return 'L1-Filtered'  # ไม่ผ่านกฎอื่น
    
    # กรณีความเชื่อมั่นสูง และ context ชัดเจน
    if confidence >= 0.60 and context_multiplier >= 0.80:
        return 'L1'  # ผ่าน L1 โดยตรง
    
    # กรณีคลุมเครือ ต้องส่ง L2
    if confidence >= 0.25:
        return 'L1-NeedsValidation'  # ต้องการ L2 validation
    
    # ความเชื่อมั่นต่ำเกินไป
    return 'L1-Filtered'
```

### 3.4 ตัวอย่างการคำนวณจาก Candidate จริง

**ตัวอย่างที่ 1: High Confidence Case**

```python
# Input Candidate
candidate = {
    "code": "1601",
    "name": "การใช้สุราและแอลกอฮอล์",
    "matched_keywords": ["สุรา", "ดื่มสุรา", "เหล้า"],
    "matched_spans": [
        {"keyword": "ดื่มสุรา", "positions": [145]},
        {"keyword": "เหล้า", "positions": [278, 312]}
    ],
    "severity": 4
}

# ขั้นที่ 1: รวมหลักฐาน
evidence = {
    'unique_keywords': 3,
    'total_occurrences': 3,
    'keyword_quality': 0.75,  # คำยาว + มีวลี
    'coverage': 0.33  # 3/9 keywords ของรหัส 1601
}

# ขั้นที่ 2-3: คำนวณ base confidence
evidence_boost = 0.25  # มี 3 keywords
quality_factor = 0.75 * 0.4 + 0.33 * 0.3 + 1.0 * 0.3 = 0.699
base_confidence = 0.50 + (0.25 * 0.699) = 0.675

# ขั้นที่ 4: ปรับด้วย context
context_multiplier = 1.2  # actor=self, temporal=ongoing
adjusted_confidence = 0.675 * 1.2 = 0.810

# ขั้นที่ 5: Finalize
final_confidence = 0.810 * 1.05 = 0.851  # boost จาก severity=4

# Output
{
    "code": "1601",
    "confidence": 0.851,
    "detection_level": "L1",
    "context_valid": True
}
```

**ตัวอย่างที่ 2: Negated Case**

```python
# Input Candidate
candidate = {
    "code": "X60",
    "name": "พยายามฆ่าตัวตาย",
    "matched_keywords": ["ฆ่าตัวตาย"],
    "matched_spans": [{"keyword": "ฆ่าตัวตาย", "positions": [156]}]
}

# Context checks พบ strong negation
context_checks = {
    'negation': {'detected': True, 'type': 'strong'},
    'negation_snippet': "...ไม่เคยคิดฆ่าตัวตาย..."
}

# ขั้นที่ 1-3: Base confidence
base_confidence = 0.50 + 0.05 = 0.55  # มี 1 keyword

# ขั้นที่ 4: ปรับด้วย context
context_multiplier = 0.1  # strong negation
adjusted_confidence = 0.55 * 0.1 = 0.055

# ขั้นที่ 5: Clamp
final_confidence = max(0.05, 0.055) = 0.055

# Output
{
    "code": "X60",
    "confidence": 0.055,
    "detection_level": "L1-Negated",
    "context_valid": False,
    "filtered_reason": "negation_strong"
}
```

### 3.5 Final Output Structure

ผลลัพธ์สุดท้ายจาก L1 Detection:

```python
{
    "code": "1601",
    "name": "การใช้สุราและแอลกอฮอล์",
    "category": "16: ปัญหาสารเสพติด",
    "severity": 4,
    
    # จาก Keyword Matching
    "matched_keywords": ["สุรา", "ดื่มสุรา", "เหล้า"],
    "matched_spans": [
        {
            "keyword": "ดื่มสุรา",
            "start": 145,
            "end": 153,
            "context": "...บิดาของผู้รับบริการดื่มสุราเป็นประจำ..."
        }
    ],
    
    # จาก Context Validation
    "context_valid": True,
    "context_multiplier": 1.2,
    "context_details": {
        "negation": {
            "detected": False
        },
        "actor": {
            "type": "third_person",
            "actor": "บิดา",
            "confidence": 0.8
        },
        "temporal": {
            "status": "ongoing",
            "markers_found": ["เป็นประจำ"]
        },
        "informational": False,
        "problem_specific": {}
    },
    
    # จาก Confidence Scoring
    "confidence": 0.746,
    "detection_level": "L1",
    "evidence_quality": {
        "unique_keywords": 3,
        "keyword_quality": 0.75,
        "coverage": 0.33
    }
}
```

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

Candidates ที่มี detection_level = "L1" และ confidence >= 0.60 อาจถูกใช้โดยตรงหรือส่ง L2 เพื่อค้นหา implicit problems เพิ่มเติม

## สรุป

L1 Detection เป็นกระบวนการสามขั้นตอนที่ทำงานต่อเนื่องและเสริมกันเพื่อให้ได้ผลลัพธ์ที่แม่นยำ:

1. **Keyword Matching** ค้นหาคำสำคัญด้วยการตรวจสอบขอบเขตคำอย่างเข้มงวด ลด false positive จากการ substring matching

2. **Context Validation** ตรวจสอบบริบทหลายมิติ รวมถึง actor identification, negation detection, temporal analysis, informational filtering และ problem-specific rules เพื่อยืนยันว่าคำสำคัญที่พบบ่งบอกถึงปัญหาจริง

3. **Confidence Scoring** รวมหลักฐานทั้งหมดและคำนวณคะแนนความเชื่อมั่นที่สะท้อนคุณภาพของการตรวจจับ พร้อมกำหนด detection level เพื่อตัดสินว่าควรใช้ผลโดยตรงหรือส่งต่อไปยัง L2

การออกแบบนี้ช่วยให้ L1 Detection มีความรวดเร็ว (ไม่ต้องใช้ LLM) แต่ยังคงความแม่นยำสูงและสามารถจัดการกับความซับซ้อนของภาษาไทยได้อย่างมีประสิทธิภาพ
