# แผนภาพ: หกกรณีตัวอย่างของ Context multiplier

ตัวอย่างต่อไปนี้ใช้สอนการอ่านกฎใน L1/L2 ไม่ใช่ผลเฉลี่ยจาก benchmark
การกรองจริงยังขึ้นกับจำนวนคำที่พบ การปฏิเสธ เวลา และคะแนน confidence ที่คำนวณจากข้อความเต็ม

## ภาพรวมทั้งหกกรณี

```mermaid
flowchart TD
    A["Context multiplier: ตัวอย่างตามกฎจริง"] --> B["0102\nพบคู่สมรส + ความรุนแรง\nผ่าน 1.0"]
    A --> C["0102\nไม่พบความสัมพันธ์คู่สมรส\nไม่ผ่าน 0.30"]
    A --> D["T74\nพบ ถูก/โดน\nผ่าน 1.0"]
    A --> E["T74\nไม่มี ถูก/โดน\nไม่ผ่าน 0.40"]
    A --> F["X60-X84\nคิดจะฆ่าตัวตาย\nผ่าน 1.0"]
    A --> G["F43.2\nเครียดอย่างเดียว\nไม่ผ่าน 0.35"]
```

## กรณีที่ 1–2: รหัส 0102 ความรุนแรงระหว่างคู่สมรส

```mermaid
flowchart LR
    A["ข้อความเคส"] --> B{"พบคำคู่สมรส\nในบริบทใกล้เคียงหรือไม่?"}
    B -->|"พบ"| C["เช่น สามีทำร้ายร่างกาย\nตรวจพบ spouse + violence\ncontext multiplier = 1.0\nมีโอกาสเป็น L1"]
    B -->|"ไม่พบ"| D["เช่น ถูกทำร้าย\nกฎไม่ยืนยันว่าเป็นคู่สมรส\ncontext multiplier = 0.30\nL1-NeedsValidation หรือคะแนนต่ำ"]
```

## กรณีที่ 3–4: รหัส T74 ต้องเป็นการถูกกระทำ

```mermaid
flowchart LR
    A["ข้อความเคส"] --> B{"พบ passive indicator\nถูก / โดน / ถูกทำร้าย หรือไม่?"}
    B -->|"พบ"| C["ถูกทำร้ายโดยเพื่อนบ้าน\ncontext multiplier = 1.0\nผ่านกฎ T74"]
    B -->|"ไม่พบ"| D["ทำร้ายร่างกาย\ncontext multiplier = 0.40\nส่งทบทวนหรือถูกกรองตามคะแนน"]
```

## กรณีที่ 5: รหัส X60-X84 การทำร้ายตนเอง

```mermaid
flowchart LR
    A["คิดจะฆ่าตัวตาย"] --> B["วลีนี้อยู่ใน suicide_keywords\nจึงเป็นหลักฐานการทำร้ายตนเองโดยนัย"]
    B --> C["context multiplier = 1.0\nผ่านกฎ self-reference\nจากนั้นตรวจ negation และ temporal context ต่อ"]
```

## กรณีที่ 6: รหัส F43.2 ความเครียด/การปรับตัว

```mermaid
flowchart LR
    A["รู้สึกเครียด"] --> B{"มี impact หรือ\nstressor/severity สนับสนุนหรือไม่?"}
    B -->|"ไม่มี"| C["signal_count ไม่ถึงเกณฑ์\ncontext multiplier = 0.35\nL1-NeedsValidation"]
    B -->|"มี impact"| D["เครียดจนทำงานไม่ได้\nผ่านทันที\ncontext multiplier = 1.0"]
    B -->|"มี stressor + severity"| E["มีเหตุเครียดและระดับความรุนแรง\nผ่านด้วย multiplier = 0.85"]
```

## การอ่านผลหลังคูณคะแนน

```mermaid
flowchart TD
    A["raw confidence จากคำที่พบ"] --> B["คูณ context multiplier"]
    B --> C["final confidence"]
    C --> D{"ผล L1"}
    D -->|"บริบทผ่าน และ multiplier ≥ 0.8"| E["L1"]
    D -->|"บริบทไม่ครบ/กำกวม"| F["L1-NeedsValidation"]
    D -->|"บริบทไม่ผ่าน และ confidence < 0.30"| G["L1-filtered"]
    C --> H{"หลัง H2L confidence ≥ 0.25 ?"}
    H -->|"ใช่"| I["เก็บในผลสุดท้าย"]
    H -->|"ไม่ใช่"| J["final filtered_out"]
```

**สรุป:** `is_valid=False` หมายถึงบริบทไม่ครบหรือไม่ตรงกฎในขั้น L1; ไม่ควรเขียนว่า “กรองออก” จนกว่าจะตรวจ threshold และผล L2 ตามลำดับจริง
