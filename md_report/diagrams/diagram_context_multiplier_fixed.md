# แผนภาพ: Context multiplier และการตัดสินผลของ L1

แผนภาพชุดนี้อธิบายกลไกที่มีอยู่ใน `h2l/detector.py` โดยใช้ตัวอย่างเพื่อให้เห็นว่า
กฎเฉพาะรหัสมีผลต่อคะแนนอย่างไร ตัวเลขคะแนนที่ยกในสูตรเป็นโครงสร้างการคำนวณ
ไม่ใช่ค่าเฉลี่ยจากชุด benchmark

## ภาพรวม: จากคำสำคัญไปสู่คะแนน

```mermaid
flowchart TD
    subgraph STAGE1["STAGE 1 · สกัดหลักฐานจากข้อความ"]
        A["ข้อความเคส"] --> B["จับคำสำคัญจาก taxonomy"]
        B --> C["เก็บข้อความรอบคำที่พบ<br/>และขอบเขตประโยค"]
    end
    subgraph STAGE2["STAGE 2 · ตรวจบริบทและคำนวณคะแนน"]
        C --> D["เลือกกฎเฉพาะรหัส<br/>หรือกฎของหมวดปัญหา"]
        D --> E["ตรวจบริบท<br/>ผู้กระทำ ความสัมพันธ์ การปฏิเสธ เวลา"]
        E --> F["ได้ is_valid และ context multiplier"]
        F --> G["คำนวณ raw confidence<br/>จากจำนวนคำ ความครอบคลุม ความจำเพาะ<br/>วลี และการกล่าวซ้ำ"]
        G --> H["final confidence<br/>= raw confidence × multiplier<br/>แล้วจำกัดให้อยู่ระหว่าง 0.05–0.95"]
    end
    subgraph STAGE3["STAGE 3 · ตัดสินผล L1"]
        H --> I{"ผล L1"}
        I -->|"บริบทผ่าน และ multiplier ≥ 0.8"| J["L1<br/>เก็บไว้โดยตรง"]
        I -->|"กำกวม หรือบริบทไม่ครบ"| K["L1-NeedsValidation<br/>ส่ง L2 เมื่อระบบพร้อม"]
        I -->|"บริบทไม่ผ่าน และ confidence < 0.30"| L["L1-filtered<br/>เก็บเหตุผลไว้ใน filtered_out"]
    end
    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef process fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef score fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:2px;
    classDef keep fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    classDef drop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px;
    class A input;
    class B,C,D,E process;
    class F,G,H score;
    class I review;
    class J keep;
    class K review;
    class L drop;
    style STAGE1 fill:#eff6ff,stroke:#2563eb,stroke-width:2px;
    style STAGE2 fill:#f5f3ff,stroke:#7c3aed,stroke-width:2px;
    style STAGE3 fill:#fffbeb,stroke:#d97706,stroke-width:2px;
```

`is_valid = False` ไม่ได้แปลว่าจะถูกลบทันทีทุกกรณี ระบบ L1 จะกรองทันทีเมื่อคะแนนต่ำกว่า 0.30
ส่วนผลหลัง H2L จะผ่านเกณฑ์สุดท้ายเมื่อ `confidence >= 0.25`

## กฎเฉพาะรหัสที่ใช้จริง

```mermaid
flowchart TB
    A["คำสำคัญตรงกับรหัส"] --> B{"รหัสมี context rule หรือไม่?"}
    B -->|"มี"| C["ตรวจ rule ของรหัสนั้น"]
    B -->|"ไม่มี"| D["ใช้กฎของหมวด<br/>และ polarity/temporal ที่เกี่ยวข้อง"]

    C --> E["0102: ต้องพบความสัมพันธ์คู่สมรส<br/>เช่น สามี/ภรรยา/แฟน<br/>และตรวจคำความรุนแรง"]
    C --> F["T74: ต้องพบรูปแบบถูกกระทำ<br/>เช่น ถูก/โดน/ถูกทำร้าย"]
    C --> G["X60-X84: ต้องสื่อการทำร้ายตนเอง<br/>วลี ฆ่าตัวตาย/คิดจะฆ่าตัวตาย<br/>ถือเป็นหลักฐานในตัวเอง"]
    C --> H["F43.2: ต้องมีความเครียด<br/>พร้อม impact หรือ stressor/severity<br/>อย่างน้อยตาม minimum_signal_count"]

    E --> I["is_valid + multiplier"]
    F --> I
    G --> I
    H --> I
    D --> I
    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef rule fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    class A input;
    class B decision;
    class C,D rule;
    class E,F,G,H,I output;
```

## ตัวอย่างบริบทของแต่ละรหัส

```mermaid
flowchart TD
    A["ตัวอย่างข้อความ"] --> B{"กฎที่ตรงกับรหัส"}

    B -->|"0102"| C["สามีทำร้ายร่างกาย<br/>พบ spouse + violence<br/>ผ่าน: multiplier = 1.0"]
    B -->|"0102"| D["ถูกทำร้าย<br/>ไม่พบ spouse ในบริบทใกล้เคียง<br/>ไม่ผ่าน: multiplier = 0.30<br/>ส่ง L2/ลดคะแนน"]

    B -->|"T74"| E["ถูกทำร้ายโดยเพื่อนบ้าน<br/>พบ passive indicator<br/>ผ่าน: multiplier = 1.0"]
    B -->|"T74"| F["ทำร้ายร่างกาย<br/>ไม่พบ ถูก/โดน<br/>ไม่ผ่าน: multiplier = 0.40"]

    B -->|"X60-X84"| G["คิดจะฆ่าตัวตาย<br/>วลีระบุการทำร้ายตนเองโดยนัย<br/>ผ่าน: multiplier = 1.0"]
    B -->|"F43.2"| H["รู้สึกเครียด<br/>ไม่มีผลกระทบ เหตุเครียด หรือระดับความรุนแรง<br/>ไม่ผ่าน: multiplier = 0.35"]
    B -->|"F43.2"| I["เครียดจนทำงานไม่ได้<br/>พบ impact<br/>ผ่าน: multiplier = 1.0"]
    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef pass fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    class A input;
    class B decision;
    class C,E,G,I pass;
    class D,F,H review;
```

## สูตรคะแนนที่ใช้ในโค้ด

```mermaid
flowchart TB
    A["matched keywords<br/>หลังตัดคำที่ถูกปฏิเสธ"] --> B["match_count_score<br/>สูงสุด 0.24"]
    A --> C["coverage_score<br/>สูงสุด 0.10"]
    A --> D["specificity_score<br/>สูงสุด 0.12"]
    A --> E["phrase bonus<br/>0.04 เมื่อเป็นวลียาว"]
    A --> F["repetition score<br/>สูงสุด 0.06"]
    G["base = 0.50"] --> H["raw confidence<br/>base + คะแนนย่อย"]
    B --> H
    C --> H
    D --> H
    E --> H
    F --> H
    I["context multiplier"] --> J["raw × multiplier"]
    H --> J
    J --> K["clamp เป็น 0.05–0.95<br/>= final confidence"]
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef feature fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef aggregate fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:2px;
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    class A,G,I source;
    class B,C,D,E,F feature;
    class H,J aggregate;
    class K output;
```

## หลัง L1: L2 และเกณฑ์ผลสุดท้าย

```mermaid
flowchart TD
    A["L1-NeedsValidation"] --> B{"L2 พร้อมหรือไม่?"}
    B -->|"ไม่พร้อม/timeout"| C["ใช้ fallback ของ L1<br/>และบันทึกสถานะ degraded"]
    B -->|"พร้อม"| D{"ผล L2"}
    D -->|"ยืนยัน"| E["L1-Validated<br/>ถ้า L1 ไม่ผ่านบริบท จะ cap confidence ≤ 0.40"]
    D -->|"ไม่ยืนยัน แต่ L1 มีบริบทถูกต้อง<br/>และไม่มี hard exclusion"| F["L1-L2Disagreed<br/>เก็บไว้ให้ทบทวน"]
    D -->|"พบ hard exclusion<br/>เช่น ปฏิเสธชัด/อดีตที่จบแล้ว"| G["กรองออก"]
    C --> H{"confidence ≥ 0.25 ?"}
    E --> H
    F --> H
    H -->|"ใช่"| I["ผลลัพธ์สุดท้าย"]
    H -->|"ไม่ใช่"| J["final filtered_out"]
    classDef source fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef review fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px;
    classDef keep fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef drop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px;
    class A source;
    class B,D,H decision;
    class C,F review;
    class E,I keep;
    class G,J drop;
```

**ข้อควรอ่าน:** multiplier เป็นตัวลดหรือคงน้ำหนักของหลักฐานตามบริบท ไม่ใช่ผลการตัดสินจากผู้ประเมินมนุษย์ และตัวอย่างข้างต้นไม่แทนค่าผลการทดลองในบทที่ 4
