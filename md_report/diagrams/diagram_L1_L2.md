# แผนภาพ Mermaid: กลไกการตรวจจับปัญหา L1, Context Rules และ L2

## ภาพที่ 3.5 — Flow การตัดสินใจของชั้น L1 และ Context Rules

```mermaid
flowchart TD
    A["ข้อความกรณีศึกษาทางคลินิก<br/>(Clinical Case Narrative)"] --> B["Keyword Extraction & Pattern Matching<br/>(34 กลุ่ม · 202 รหัสย่อย)"]
    B --> C["คำนวณ Raw Confidence<br/>0.50 + S_match + S_cov + S_spec + S_phase + S_rep"]
    C --> D["ส่งเข้า Context Rules<br/>(actor, specificity, negation, temporal, subject, co-evidence, counterfactual)"]

    subgraph GATES["Context Rules (Deterministic Verification)"]
        G1["G_actor: ตรวจสอบความสัมพันธ์ผู้กระทำ-ผู้ถูกกระทำ"]
        G2["G_spec: ตัดรหัสกว้างซ้ำซ้อนเมื่อพบรหัสเฉพาะ"]
        G3["G_neg: กรองประโยคปฏิเสธ (ยกเว้น Tone Exceptions)"]
        G4["G_temp: กรองประวัติอดีตที่รักษาหายแล้ว"]
        G5["G_sub: ตรวจสอบแหล่งข้อมูลบุคคลที่สาม"]
        G6["G_coev: ป้องกัน False Positive จากคำพ้องท้าย"]
        G7["G_counter: กรองประโยคสมมติ/เงื่อนไข"]
    end
    D --> GATES

    GATES --> E{"ผลการประเมิน Gate"}
    E -->|Triggered Reject| F["กรองทิ้ง (Filtered Out)<br/>ระบุเหตุผลทางคลินิกชัดเจน"]
    E -->|Pass / High Conf ≥ 0.80| G["ยืนยันปัญหาชัดเจน (L1-Validated)<br/>ไม่ต้องเรียก L2"]
    E -->|Ambiguous / Dilemma| H["ส่งต่อ L2 (L1-NeedsValidation)<br/>เรียก LLM Selective Triage"]

    G --> Z["Final Problem Set"]
    H -.-> L2(("ชั้น L2"))

    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f;
    classDef drop fill:#fce8e6,stroke:#ea4335,color:#a50e0e;
    classDef wait fill:#fef7e0,stroke:#f9ab00,color:#7a5900;
    class G,Z keep;
    class F drop;
    class H,L2 wait;
```

## ภาพที่ 3.6 — Flow การทำงานของชั้น L2 (Selective Semantic Validation & Triage)

```mermaid
flowchart TD
    A["รหัส L1-NeedsValidation<br/>หรือมีข้อขัดแย้ง (Clinical Conflict)"] --> B{"เงื่อนไขเรียกใช้ L2 ?<br/>enable_l2=True · Model Ready<br/>(Typhoon2-8B / Gemma3-4B)"}
    B -->|ไม่เรียกใช้ / Timeout| Z["คงผลการตัดสินจาก Context-Gated L1"]
    B -->|เรียกใช้| C["Clinical Few-Shot Prompting<br/>+ LLM Semantic Reasoning"]

    C --> D{"L2 Adjudication Verdict"}
    D -->|Confirmed Valid| E{"บริบท L1 สอดคล้อง<br/>(context_valid) ?"}
    E -->|ใช่| F["เพิ่มความเชื่อมั่น × 1.2<br/>(cap 0.95) → Confirmed"]
    E -->|ไม่ใช่| G["จำกัดคะแนนความเชื่อมั่น ≤ 0.40"]

    D -->|Invalid / Refuted| H{"เข้าเกณฑ์ Safety Net ?<br/>(Severity ≥ 4 AND context_valid AND conf ≥ 0.5)"}
    H -->|ใช่| I["Safety Net Protection<br/>conf = max(0.40, เดิม × 0.6)"]
    H -->|ไม่ใช่| J["กรองทิ้งเป็นสัญญาณรบกวน (Filtered)"]

    C --> K["Implicit Problem Mining<br/>ตรวจจับปัญหาแฝงที่ไม่ได้เอ่ยคำตรงๆ<br/>(ต้องมี Anchor ใน Taxonomy)"]

    F --> Y["Final Problem Set"]
    G --> Y
    I --> Y
    K --> Y

    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f;
    classDef drop fill:#fce8e6,stroke:#ea4335,color:#a50e0e;
    classDef wait fill:#fef7e0,stroke:#f9ab00,color:#7a5900;
    class F,I,K,Y keep;
    class J,Z drop;
    class G wait;
```
