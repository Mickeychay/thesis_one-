# แผนภาพ: การตรวจปัญหา L1 และ L2

## ภาพที่ 3.5 — L1 ตรวจคำสำคัญและบริบท

```mermaid
flowchart TD
    subgraph STAGE1["STAGE 1 · สกัดสัญญาณจากเคส"]
        A["ข้อความเคส"] --> B["จับคำสำคัญจาก taxonomy<br/>34 กลุ่ม · 202 รหัส"]
        B --> C["ดูบริบทใกล้คำที่พบ<br/>ประมาณ 40 ตัวอักษรและขอบเขตประโยค"]
        C --> G["context gate"]
    end

    subgraph STAGE2["STAGE 2 · ตรวจบริบทและตัดสินผล L1"]
        subgraph RULES["กฎบริบทที่ใช้ตรวจ"]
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
    end

    subgraph STAGE3["STAGE 3 · ส่งต่อผลตรวจจับ"]
        E --> Z["ชุดปัญหาจาก L1"]
        F --> Z
    end

    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef process fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef rule fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef keep fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef drop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px;
    class A input;
    class B,C,G process;
    class R1,R2,R3,R4,R5 rule;
    class D,F decision;
    class E,Z keep;
    class X drop;
    style STAGE1 fill:#eff6ff,stroke:#2563eb,stroke-width:2px;
    style STAGE2 fill:#fffbeb,stroke:#d97706,stroke-width:2px;
    style STAGE3 fill:#f0fdf4,stroke:#16a34a,stroke-width:2px;
    style RULES fill:#fff7ed,stroke:#ea580c,stroke-width:1px;
```

## ภาพที่ 3.6 — L2 ตรวจเฉพาะกรณีที่ต้องทบทวน

```mermaid
flowchart TD
    subgraph STAGE1["STAGE 1 · คัดเลือกเคสที่ต้องตรวจ"]
        A["รหัสที่ L1 ทำเครื่องหมายไว้<br/>NeedsValidation / conflict"] --> B{"L2 พร้อมและควรเรียกหรือไม่?"}
        B -->|"ไม่พร้อม / timeout"| F["ใช้ผล L1 ตามกฎ fallback<br/>และลดความเชื่อมั่นเมื่อจำเป็น"]
        B -->|"พร้อมและเข้าเงื่อนไข"| C["LLM อ่านเคส<br/>พร้อมข้อมูลรหัสจาก taxonomy"]
    end

    subgraph STAGE2["STAGE 2 · ตรวจสอบเชิงความหมาย"]
        C --> D{"ผลการทบทวน"}
        D -->|"ยืนยัน"| E["L1-Validated<br/>เพิ่มความเชื่อมั่นได้ถึง cap"]
        D -->|"ไม่ยืนยัน แต่ L1 มีหลักฐาน"| R["L1-L2Disagreed<br/>เก็บไว้ให้ทบทวน"]
        D -->|"ปฏิเสธและมีเหตุยกเว้นชัด"| X["กรองออก"]
    end

    subgraph STAGE3["STAGE 3 · ค้นหาปัญหาแฝงและตรวจหลักฐาน"]
        C --> I["ค้นหาปัญหาแฝง<br/>รับเฉพาะรหัสใน taxonomy"]
        I --> J{"หลักฐานอ้างในข้อความได้หรือไม่?"}
        J -->|"ได้"| K["L2<br/>หรือ L2-NeedsReview"]
        J -->|"ไม่ได้"| X2["ไม่รับข้อเสนอแฝง"]
    end

    subgraph STAGE4["STAGE 4 · รวมผลและใช้เกณฑ์สุดท้าย"]
        E --> Z["ผลหลัง L2"]
        R --> Z
        K --> Z
        F --> Z
        Z --> Q["ตัดผลที่ confidence < 0.25"]
    end

    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef process fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef keep fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    classDef drop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px;
    class A input;
    class C,I,K process;
    class B,D,J decision;
    class E,R,Z,Q keep;
    class F review;
    class X,X2 drop;
    style STAGE1 fill:#eff6ff,stroke:#2563eb,stroke-width:2px;
    style STAGE2 fill:#f5f3ff,stroke:#7c3aed,stroke-width:2px;
    style STAGE3 fill:#fffbeb,stroke:#d97706,stroke-width:2px;
    style STAGE4 fill:#f0fdf4,stroke:#16a34a,stroke-width:2px;
```

**คำบรรยายภาพ:** L2 เป็นชั้นตรวจสอบแบบเลือกใช้ ไม่ได้แทน L1 ทุกกรณี หาก L2 ไม่พร้อม ระบบมี fallback และบันทึกสถานะ degraded ได้ ข้อเสนอปัญหาแฝงต้องเป็นรหัสใน taxonomy และต้องมีหลักฐานหรือ topical anchor ในข้อความก่อนเข้าสู่ผลลัพธ์
