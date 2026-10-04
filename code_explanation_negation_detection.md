# การทำงานของโมดูลตรวจจับการปฏิเสธ (Negation Detection Module)

## ภาพรวม

โมดูลตรวจจับการปฏิเสธ (Negation Detection) เป็นส่วนสำคัญของระบบ L1 Detection ที่ช่วยกรองปัญหาที่ถูกปฏิเสธออกจากรายการ candidates เพื่อลดความคลาดเคลื่อนประเภท False Positive โมดูลนี้ถูก implement ในไฟล์ `h2l/negation_handler.py` และมีกลไกการทำงานที่ซับซ้อนสามประการหลัก ได้แก่ การใช้ตำแหน่ง Span ของคำสำคัญ การใช้หน้าต่างค้นหาย้อนกลับแบบปรับขนาดตามบริบท (Adaptive Backward Window) และการจำกัดขอบเขตการทำงานไม่ให้ข้ามอนุประโยค (Clause Boundaries)

## กลไกหลักของโมดูล

### 1. การใช้ตำแหน่ง Span ของคำสำคัญ

ฟังก์ชันหลัก `find_negation_context()` รับตำแหน่งที่แน่นอนของคำสำคัญที่ตรวจพบ (keyword position) เป็น parameter เพื่อใช้เป็นจุดอ้างอิงในการค้นหาคำปฏิเสธ:

```python
def find_negation_context(text: str, keyword: str, keyword_pos: int,
                          problem_code: str = None,
                          window: int = 5) -> Tuple[bool, str, str]:
    """
    ตรวจสอบว่ามี negation ใกล้ keyword หรือไม่
    
    Args:
        text: ข้อความเต็ม
        keyword: คำสำคัญที่ตรวจพบ
        keyword_pos: ตำแหน่งเริ่มต้นของคำสำคัญในข้อความ (character index)
        problem_code: รหัสปัญหา (สำหรับ context-specific rules)
        window: จำนวนคำที่มองรอบ ๆ (default 5 คำ)
    
    Returns:
        (is_negated, negation_type, negation_snippet)
    """
```

การรับค่า `keyword_pos` ที่เป็น character index ที่แน่นอนทำให้ระบบสามารถคำนวณหน้าต่างการค้นหาได้อย่างแม่นยำ โดยไม่ต้องพึ่งพาการค้นหาคำซ้ำในข้อความ ซึ่งอาจให้ผลลัพธ์ที่คลาดเคลื่อนหากคำสำคัญปรากฏหลายครั้ง

### 2. Adaptive Backward Window

ระบบใช้หน้าต่างค้นหาแบบปรับขนาดได้ตามบริบทของข้อความภาษาไทย โดยประมาณว่า 1 คำภาษาไทยเฉลี่ยประมาณ 6 อักขระ:

```python
# คำนวณขนาดหน้าต่างเป็นอักขระ (1 คำ ≈ 6 อักขระในภาษาไทย)
char_window = window * 6  # default: 5 คำ = 30 อักขระ
start = max(0, keyword_pos - char_window)
end = min(len(text), keyword_pos + len(keyword) + char_window)
```

การออกแบบนี้มีจุดเด่นหลายประการ:

- **ปรับตามภาษา**: ใช้การประมาณ 6 อักขระต่อคำที่เหมาะสมกับภาษาไทย ซึ่งแตกต่างจากภาษาอังกฤษที่อาจใช้ค่าอื่น
- **สมดุลระหว่างความครอบคลุมและความแม่นยำ**: หน้าต่าง 30 อักขระ (5 คำ) กว้างพอที่จะจับคำปฏิเสธส่วนใหญ่ แต่แคบพอที่จะไม่ข้ามไปยังประโยคอื่น
- **ค้นหาสองทิศทาง**: ค้นหาทั้งก่อนและหลังคำสำคัญเพื่อครอบคลุมรูปแบบการใช้ภาษาที่หลากหลาย

### 3. Clause Boundaries Detection

กลไกสำคัญที่สุดคือการจำกัดขอบเขตการค้นหาไม่ให้ข้ามอนุประโยค ระบบตรวจสอบว่าหน้าต่างที่คำนวณได้ข้ามขอบเขตประโยคหรือไม่ และปรับให้อยู่ภายในประโยคเดียวกัน:

```python
# ตรวจสอบว่าหน้าต่างข้ามขอบเขตประโยคหรือไม่
if crosses_sentence_boundary(text, start, end):
    # จำกัดหน้าต่างให้อยู่ในประโยคเดียวกัน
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

ฟังก์ชัน `crosses_sentence_boundary()` ตรวจสอบว่ามี sentence boundary markers (`.`, `!`, `?`, `\n`, double space) อยู่ในหน้าต่างหรือไม่:

```python
def crosses_sentence_boundary(text: str, start: int, end: int) -> bool:
    """ตรวจสอบว่าช่วงข้อความข้ามขอบเขตประโยคหรือไม่"""
    snippet = text[start:end]
    for marker in ['.', '!', '?', '\n', '  ']:
        if marker in snippet:
            return True
    return False
```

การออกแบบนี้ป้องกันการตีความผิดจากกรณีที่คำปฏิเสธอยู่ในประโยคข้าง ๆ แต่ไม่ได้ปฏิเสธคำสำคัญในประโยคปัจจุบัน

## ระดับความแข็งแกร่งของคำปฏิเสธ

โมดูลแบ่งคำปฏิเสธเป็นสองระดับตามความแข็งแกร่งและความชัดเจน:

### Strong Negation (คำปฏิเสธแรง)

คำปฏิเสธที่มีความชัดเจนและแข็งแกร่ง มีความน่าเชื่อถือสูงในการบ่งบอกว่าปัญหาไม่มีอยู่จริง:

```python
STRONG_NEGATION = [
    'ไม่เคย',        # never
    'ปฏิเสธว่า',     # deny that
    'ยืนยันว่าไม่',   # confirm that not
    'แน่ใจว่าไม่',    # certain that not
    'ไม่มีปัญหา',    # no problem
]
```

คำปฏิเสธแรงมีขอบเขตการค้นหาที่กว้างขึ้น (ภายในหน้าต่างทั้งหมด 30 อักขระ) เพราะแม้จะอยู่ห่างจากคำสำคัญก็ยังมีอิทธิพลชัดเจน

### Weak Negation (คำปฏิเสธอ่อน)

คำปฏิเสธพื้นฐานที่อาจมีความหมายที่คลุมเครือขึ้นอยู่กับบริบท:

```python
WEAK_NEGATION = [
    'ไม่',          # not
    'ไม่ได้',       # didn't/can't
    'ไม่ใช่',       # is not
]
```

คำปฏิเสธอ่อนต้องอยู่ใกล้กับคำสำคัญมาก (ภายใน 15 อักขระ) จึงจะถูกนับว่าเป็นการปฏิเสธ:

```python
# ตรวจสอบ weak negation (ต้องใกล้มากกว่า)
for marker in WEAK_NEGATION:
    marker_pos = context.find(marker)
    if marker_pos == -1:
        continue
    
    keyword_rel_pos = context.find(keyword)
    distance = abs(marker_pos - keyword_rel_pos)
    
    # ต้องอยู่ภายใน 15 อักขระสำหรับ weak negation
    if distance <= 15:
        return True, 'weak', snippet
```

การแบ่งระดับนี้ช่วยให้ระบบสามารถตัดสินใจได้อย่างมีเหตุผลว่าควรกรองปัญหาออกหรือไม่ โดยใช้ฟังก์ชัน `is_negation_reliable()` ที่พิจารณาทั้งความแข็งแกร่งของคำปฏิเสธ ประเภทของปัญหา และระดับความเชื่อมั่นเดิม

## กรณีพิเศษและข้อยกเว้น

### 1. Financial Resource Exception

ระบบตรวจจับกรณีพิเศษที่ "ไม่มี" + คำทรัพยากรถือเป็นการระบุปัญหา ไม่ใช่การปฏิเสธ:

```python
FINANCIAL_RESOURCES = [
    'เงิน', 'รายได้', 'งาน', 'ที่อยู่', 'บ้าน', 'ที่พัก',
    'อาหาร', 'ข้าว', 'น้ำ', 'ไฟฟ้า', 'ประกัน'
]

def is_financial_resource_problem(text: str, keyword: str, 
                                  keyword_pos: int) -> bool:
    """
    ตรวจสอบว่า 'ไม่มี' + keyword เป็นการระบุปัญหา ไม่ใช่การปฏิเสธ
    ตัวอย่าง: "ไม่มีเงิน" = มีปัญหาทางการเงิน (ไม่ใช่ negation)
    """
    window = text[max(0, keyword_pos - 20):keyword_pos + len(keyword) + 20]
    
    if 'ไม่มี' not in window:
        return False
    
    for resource in FINANCIAL_RESOURCES:
        if resource in window:
            return True
    
    return False
```

ตัวอย่างการใช้งาน:
- "ผู้รับบริการไม่มีเงิน" → ถือเป็นปัญหาการเงิน (รหัส 1001)
- "ผู้รับบริการไม่มีปัญหาเรื่องเงิน" → ถือเป็นการปฏิเสธปัญหา

### 2. Negation Exceptions

ระบบรู้จักรูปแบบประโยคที่มีโครงสร้างซับซ้อนซึ่งไม่ควรถูกตีความเป็นการปฏิเสธอย่างง่าย:

```python
NEGATION_EXCEPTIONS = [
    # Double negation (การปฏิเสธซ้อน)
    r'ไม่ใช่ว่าไม่มี',
    r'ไม่ใช่ว่าไม่',
    r'ไม่ได้ไม่มี',
    
    # Uncertainty (ความไม่แน่ใจ)
    r'ไม่แน่ใจว่า(ไม่|ไม่มี)',
    r'ไม่รู้ว่า(ไม่|ไม่มี)',
    
    # Conditional (เงื่อนไข)
    r'ถ้า(ไม่|ไม่มี)',
    r'หาก(ไม่|ไม่มี)',
    
    # Past negation (อาจมีปัญหาในปัจจุบัน)
    r'เคย(ไม่|ไม่มี)',
    r'แต่ก่อน(ไม่|ไม่มี)',
]
```

ตัวอย่าง:
- "ไม่ใช่ว่าไม่มีปัญหา แต่ไม่รุนแรง" → ไม่ถือเป็นการปฏิเสธปัญหา
- "ไม่แน่ใจว่าไม่มีปัญหา" → แสดงความไม่แน่ใจ ไม่ใช่การยืนยันว่าไม่มีปัญหา

### 3. Negation-Sensitive Categories

สำหรับปัญหาบางประเภทที่การปฏิเสธอาจไม่น่าเชื่อถือ (เช่น substance abuse ที่ผู้ใช้มักปฏิเสธ) ระบบจะใช้ความระมัดระวังพิเศษ:

```python
NEGATION_SENSITIVE_CATEGORIES = {
    'crisis',      # X60-X84: suicide/self-harm
    'violence',    # Abuse cases - victim may deny
    'substance',   # F10-F19: substance abuse - denial is common
}

def is_negation_reliable(problem_code: str, problem_category: str,
                         negation_type: str, confidence: float) -> bool:
    """
    ตัดสินว่าควรใช้ negation filter หรือไม่
    
    Conservative approach: ใช้ strong negation เท่านั้น
    และสำหรับ sensitive categories ใช้เฉพาะเมื่อ confidence ต่ำ
    """
    # ใช้เฉพาะ strong negation
    if negation_type != 'strong':
        return False
    
    # สำหรับ sensitive categories ใช้ความระมัดระวังพิเศษ
    if problem_category in NEGATION_SENSITIVE_CATEGORIES:
        return confidence < 0.5
    
    # Default: เชื่อถือ strong negation
    return True
```

## กระบวนการตัดสินใจ

กระบวนการกรองปัญหาที่ถูกปฏิเสธทำงานดังนี้:

1. **ค้นหาคำปฏิเสธ**: สำหรับแต่ละ keyword (สูงสุด 3 keywords แรก) ใช้ `find_negation_context()` ตรวจหาคำปฏิเสธ

2. **ประเมินความน่าเชื่อถือ**: หากพบคำปฏิเสธ ใช้ `is_negation_reliable()` ตัดสินว่าควรใช้ filter หรือไม่ โดยพิจารณา:
   - ความแข็งแกร่งของคำปฏิเสธ (strong vs weak)
   - ประเภทของปัญหา (sensitive categories)
   - ระดับความเชื่อมั่นเดิม

3. **กรองหรือเก็บไว้**: ถ้าการปฏิเสธน่าเชื่อถือ ย้ายปัญหาไปยัง `negated` list และเพิ่ม validation note มิฉะนั้นเก็บไว้ใน `kept` list

```python
def filter_negated_problems(problems: List, text: str, 
                           verbose: bool = False) -> Tuple[List, List]:
    """
    กรองปัญหาที่มี negation
    
    Returns:
        (kept_problems, negated_problems)
    """
    kept = []
    negated = []
    
    for problem in problems:
        is_negated = False
        negation_evidence = []
        
        # ตรวจสอบ keywords (สูงสุด 3 ตัว)
        for keyword in problem.matched_keywords[:3]:
            keyword_pos = text.find(keyword)
            if keyword_pos == -1:
                continue
            
            # ตรวจหา negation
            has_negation, neg_type, snippet = find_negation_context(
                text, keyword, keyword_pos, problem.code
            )
            
            if has_negation:
                # ตัดสินว่าควร filter หรือไม่
                reliable = is_negation_reliable(
                    problem.code, problem.category,
                    neg_type, problem.confidence
                )
                
                if reliable:
                    is_negated = True
                    negation_evidence.append({
                        'keyword': keyword,
                        'type': neg_type,
                        'snippet': snippet
                    })
                    break
        
        if is_negated:
            negated.append(problem)
        else:
            kept.append(problem)
    
    return kept, negated
```

## ตัวอย่างการทำงานจริง

### ตัวอย่างที่ 1: Strong Negation

**Input**: "ผู้รับบริการไม่เคยคิดทำร้ายตัวเอง"

**การทำงาน**:
1. ตรวจพบ keyword "ทำร้ายตัวเอง" สำหรับรหัส X60-X84
2. keyword_pos = 21
3. หน้าต่างค้นหา: keyword_pos ± 30 อักขระ
4. ตรวจพบ "ไม่เคย" (strong negation) ภายในหน้าต่าง
5. ระยะห่าง: ~9 อักขระจาก keyword
6. ไม่ข้าม sentence boundary
7. `is_negation_reliable()` return `True` (strong negation)
8. **ผลลัพธ์**: กรองปัญหานี้ออก (เพิ่มเข้า negated list)

### ตัวอย่างที่ 2: Financial Resource Problem

**Input**: "ผู้รับบริการไม่มีเงินส่งลูกเรียน"

**การทำงาน**:
1. ตรวจพบ keyword "เงิน" สำหรับรหัส 1001
2. ตรวจพบ "ไม่มี" ใกล้ keyword
3. `is_financial_resource_problem()` return `True`
4. ไม่ถือเป็น negation (เป็น exception)
5. **ผลลัพธ์**: เก็บปัญหานี้ไว้ (ถือเป็นปัญหาทางการเงินจริง)

### ตัวอย่างที่ 3: Weak Negation ห่างเกินไป

**Input**: "สามีดื่มสุรา แต่ผู้รับบริการไม่ได้มีปัญหา"

**การทำงาน**:
1. ตรวจพบ keyword "สุรา" สำหรับรหัส 1601 (ตำแหน่งที่ 1)
2. ตรวจพบ "ไม่" ในหน้าต่าง (ตำแหน่งที่ 2)
3. ระยะห่าง: > 15 อักขระ
4. Weak negation ต้องอยู่ภายใน 15 อักขระ → ไม่ถือว่าเป็น negation
5. **ผลลัพธ์**: เก็บปัญหานี้ไว้ (คำปฏิเสธอยู่ห่างเกินไป)

### ตัวอย่างที่ 4: Cross Sentence Boundary

**Input**: "ผู้รับบริการมีปัญหาครอบครัว. ไม่มีปัญหาสุขภาพ"

**การทำงาน**:
1. ตรวจพบ keyword "ครอบครัว" ในประโยคแรก
2. หน้าต่างเริ่มต้นครอบคลุมทั้งสองประโยค
3. `crosses_sentence_boundary()` return `True` (พบ ".")
4. ปรับหน้าต่างให้อยู่ในประโยคแรกเท่านั้น
5. ไม่พบคำปฏิเสธในประโยคแรก
6. **ผลลัพธ์**: เก็บปัญหานี้ไว้ (คำปฏิเสธอยู่คนละประโยค)

## การบูรณาการกับระบบหลัก

โมดูล Negation Handler ถูกเรียกใช้ในกระบวนการ L1 Detection หลังจากการ keyword matching และ context validation เสร็จสิ้น:

1. Keyword Matching → ได้ raw candidates
2. Context Validation → ตรวจสอบบริบทเบื้องต้น
3. **Negation Handler** → กรองปัญหาที่ถูกปฏิเสธ
4. Confidence Scoring → คำนวณคะแนนสุดท้าย

ผลลัพธ์จาก Negation Handler จะถูกบันทึกใน detection result พร้อมกับ:
- `negation_detected`: True/False
- `negation_type`: 'strong'/'weak'/''
- `negation_snippet`: ข้อความตัวอย่างที่มีคำปฏิเสธ
- `validation_notes`: "P5-Negation: filtered due to {type} negation"

ข้อมูลเหล่านี้มีประโยชน์สำหรับการตรวจสอบย้อนกลับและการวิเคราะห์ว่าเหตุใดปัญหาบางอย่างจึงถูกกรองออก

## สรุป

โมดูลตรวจจับการปฏิเสธเป็นกลไกที่ซับซ้อนและมีความละเอียดสูง ออกแบบมาเพื่อจัดการกับความหลากหลายและความคลุมเครือของภาษาไทย การใช้ตำแหน่ง Span ที่แม่นยำ หน้าต่างค้นหาแบบ Adaptive และการจำกัดขอบเขตที่ clause boundaries ทำให้ระบบสามารถแยกแยะระหว่างการปฏิเสธที่แท้จริงกับการกล่าวถึงปัญหาได้อย่างมีประสิทธิภาพ ซึ่งเป็นปัจจัยสำคัญที่ช่วยลด False Positive Rate และเพิ่มความแม่นยำโดยรวมของระบบการตรวจจับปัญหา
