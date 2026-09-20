# แผนภาพ: หกกรณีตัวอย่างของ Context multiplier

ตัวอย่างต่อไปนี้ใช้สอนการอ่านกฎใน L1/L2 ไม่ใช่ผลเฉลี่ยจาก benchmark
การกรองจริงยังขึ้นกับจำนวนคำที่พบ การปฏิเสธ เวลา และคะแนน confidence ที่คำนวณจากข้อความเต็ม

## ภาพรวมทั้งหกกรณี

```mermaid
flowchart TD
    subgraph STAGE1["STAGE 1 · ตัวอย่างตามกฎบริบท"]
        A["Context multiplier: ตัวอย่างตามกฎจริง"] --> B["0102<br/>พบคู่สมรส + ความรุนแรง<br/>ผ่าน 1.0"]
        A --> C["0102<br/>ไม่พบความสัมพันธ์คู่สมรส<br/>ไม่ผ่าน 0.30"]
        A --> D["T74<br/>พบ ถูก/โดน<br/>ผ่าน 1.0"]
        A --> E["T74<br/>ไม่มี ถูก/โดน<br/>ไม่ผ่าน 0.40"]
        A --> F["X60-X84<br/>คิดจะฆ่าตัวตาย<br/>ผ่าน 1.0"]
        A --> G["F43.2<br/>เครียดอย่างเดียว<br/>ไม่ผ่าน 0.35"]
    end
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    class A source;
    class B,D,F pass;
    class C,E,G review;
    style STAGE1 fill:#eff6ff,stroke:#2563eb,stroke-width:2px;
```

## กรณีที่ 1–2: รหัส 0102 ความรุนแรงระหว่างคู่สมรส

```mermaid
flowchart TB
    A["ข้อความเคส"] --> B{"พบคำคู่สมรส<br/>ในบริบทใกล้เคียงหรือไม่?"}
    B -->|"พบ"| C["เช่น สามีทำร้ายร่างกาย<br/>ตรวจพบ spouse + violence<br/>context multiplier = 1.0<br/>มีโอกาสเป็น L1"]
    B -->|"ไม่พบ"| D["เช่น ถูกทำร้าย<br/>กฎไม่ยืนยันว่าเป็นคู่สมรส<br/>context multiplier = 0.30<br/>L1-NeedsValidation หรือคะแนนต่ำ"]
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    class A source;
    class B decision;
    class C pass;
    class D review;
```

## กรณีที่ 3–4: รหัส T74 ต้องเป็นการถูกกระทำ

```mermaid
flowchart TB
    A["ข้อความเคส"] --> B{"พบ passive indicator<br/>ถูก / โดน / ถูกทำร้าย หรือไม่?"}
    B -->|"พบ"| C["ถูกทำร้ายโดยเพื่อนบ้าน<br/>context multiplier = 1.0<br/>ผ่านกฎ T74"]
    B -->|"ไม่พบ"| D["ทำร้ายร่างกาย<br/>context multiplier = 0.40<br/>ส่งทบทวนหรือถูกกรองตามคะแนน"]
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    class A source;
    class B decision;
    class C pass;
    class D review;
```

## กรณีที่ 5: รหัส X60-X84 การทำร้ายตนเอง

```mermaid
flowchart TB
    A["คิดจะฆ่าตัวตาย"] --> B["วลีนี้อยู่ใน suicide_keywords<br/>จึงเป็นหลักฐานการทำร้ายตนเองโดยนัย"]
    B --> C["context multiplier = 1.0<br/>ผ่านกฎ self-reference<br/>จากนั้นตรวจ negation และ temporal context ต่อ"]
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef process fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    class A source;
    class B process;
    class C pass;
```

## กรณีที่ 6: รหัส F43.2 ความเครียด/การปรับตัว

```mermaid
flowchart TB
    A["รู้สึกเครียด"] --> B{"มี impact หรือ<br/>stressor/severity สนับสนุนหรือไม่?"}
    B -->|"ไม่มี"| C["signal_count ไม่ถึงเกณฑ์<br/>context multiplier = 0.35<br/>L1-NeedsValidation"]
    B -->|"มี impact"| D["เครียดจนทำงานไม่ได้<br/>ผ่านทันที<br/>context multiplier = 1.0"]
    B -->|"มี stressor + severity"| E["มีเหตุเครียดและระดับความรุนแรง<br/>ผ่านด้วย multiplier = 0.85"]
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    class A source;
    class B decision;
    class D,E pass;
    class C review;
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
    classDef process fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    classDef drop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px;
    class A,B,C process;
    class D,H decision;
    class E,I pass;
    class F review;
    class G,J drop;
```

**สรุป:** `is_valid=False` หมายถึงบริบทไม่ครบหรือไม่ตรงกฎในขั้น L1; ไม่ควรเขียนว่า “กรองออก” จนกว่าจะตรวจ threshold และผล L2 ตามลำดับจริง
