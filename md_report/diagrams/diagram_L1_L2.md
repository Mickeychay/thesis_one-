# แผนภาพ: การตรวจปัญหา L1 และ L2

## ภาพที่ 3.5 — L1 ตรวจคำสำคัญและบริบท

```mermaid
flowchart TD
    A["ข้อความเคส"] --> B["จับคำสำคัญจาก taxonomy<br/>34 กลุ่ม · 202 รหัส"]
    B --> C["ดูบริบทใกล้คำที่พบ<br/>ประมาณ 40 ตัวอักษรและขอบเขตประโยค"]
    C --> G["context gate"]

    subgraph RULES["กฎที่ใช้ตรวจ"]
        R1["ผู้กระทำ / ผู้ถูกกระทำ"]
        R2["คำปฏิเสธและ polarity"]
        R3["อดีตที่คลี่คลายแล้ว"]
        R4["ความเฉพาะของรหัส<br/>และหลักฐานร่วม"]
        R5["บริบทหมวดปัญหา<br/>เช่น คู่สมรส การเงิน อาชีพ"]
    end
    G --> RULES
    RULES --> D{"ผล L1"}
    D -->|"บริบทผ่าน<br/>confidence พอ"| E["L1<br/>เก็บไว้"]
    D -->|"กำกวม / conflict"| F["L1-NeedsValidation<br/>ส่ง L2 เมื่อพร้อม"]
    D -->|"บริบทปฏิเสธชัด<br/>และคะแนนต่ำ"| X["กรองออก"]
    E --> Z["ชุดปัญหาจาก L1"]
    F --> Z

    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f;
    classDef drop fill:#fce8e6,stroke:#ea4335,color:#a50e0e;
    classDef wait fill:#fef7e0,stroke:#f9ab00,color:#7a5900;
    class E,Z keep;
    class X drop;
    class F,D wait;
```

## ภาพที่ 3.6 — L2 ตรวจเฉพาะกรณีที่ต้องทบทวน

```mermaid
flowchart TD
    A["รหัสที่ L1 ทำเครื่องหมายไว้<br/>NeedsValidation / conflict"] --> B{"L2 พร้อมและควรเรียกหรือไม่?"}
    B -->|"ไม่พร้อม / timeout"| F["ใช้ผล L1 ตามกฎ fallback<br/>และลดความเชื่อมั่นเมื่อจำเป็น"]
    B -->|"พร้อมและเข้าเงื่อนไข"| C["LLM อ่านเคส<br/>พร้อมข้อมูลรหัสจาก taxonomy"]
    C --> D{"ผลการทบทวน"}
    D -->|"ยืนยัน"| E["L1-Validated<br/>เพิ่มความเชื่อมั่นได้ถึง cap"]
    D -->|"ไม่ยืนยัน แต่ L1 มีหลักฐาน"| R["L1-L2Disagreed<br/>เก็บไว้ให้ทบทวน"]
    D -->|"ปฏิเสธและมีเหตุยกเว้นชัด"| X["กรองออก"]
    C --> I["ค้นหาปัญหาแฝง<br/>รับเฉพาะรหัสใน taxonomy"]
    I --> J{"หลักฐานอ้างในข้อความได้หรือไม่?"}
    J -->|"ได้"| K["L2<br/>หรือ L2-NeedsReview"]
    J -->|"ไม่ได้"| X2["ไม่รับข้อเสนอแฝง"]
    E --> Z["ผลหลัง L2"]
    R --> Z
    K --> Z
    F --> Z
    Z --> Q["ตัดผลที่ confidence < 0.25"]

    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f;
    classDef drop fill:#fce8e6,stroke:#ea4335,color:#a50e0e;
    classDef wait fill:#fef7e0,stroke:#f9ab00,color:#7a5900;
    class E,R,K,Z,Q keep;
    class X,X2 drop;
    class B,F wait;
```

**คำบรรยายภาพ:** L2 เป็นชั้นตรวจสอบแบบเลือกใช้ ไม่ได้แทน L1 ทุกกรณี หาก L2 ไม่พร้อม ระบบมี fallback และบันทึกสถานะ degraded ได้ ข้อเสนอปัญหาแฝงต้องเป็นรหัสใน taxonomy และต้องมีหลักฐานหรือ topical anchor ในข้อความก่อนเข้าสู่ผลลัพธ์
