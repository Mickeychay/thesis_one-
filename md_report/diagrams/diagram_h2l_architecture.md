# แผนภาพ: ภาพรวม H2L ที่ใช้จริง

**ภาพที่ 3.2 ภาพรวมขั้นตอนตั้งแต่ข้อความเคสจนถึงเอกสารที่ค้นคืน**

```mermaid
flowchart TB
    IN["ข้อความเคสภาษาไทย"] --> L1

    subgraph KB["ข้อมูลที่ระบบใช้"]
        TAX["taxonomy<br/>34 กลุ่ม · 202 รหัส"]
        DOCS["คลังเอกสาร<br/>896 chunks จาก 14 เอกสาร"]
        BM25IDX["ดัชนี BM25"]
        DENSEIDX["ดัชนีเวกเตอร์<br/>multilingual-e5-base"]
        DOCS --> BM25IDX
        DOCS --> DENSEIDX
    end

    subgraph DET["1. ตรวจหาปัญหา"]
        L1["L1: จับคำสำคัญ<br/>และตรวจบริบท"]
        L1 --> CHECK{"บริบทชัดหรือไม่?"}
        CHECK -->|"ชัด"| PROB["ชุดปัญหาที่ตรวจพบ"]
        CHECK -->|"กำกวม / ขัดแย้ง / ต้องหา implicit"| L2["L2: ให้ LLM ช่วยตรวจ<br/>เมื่อจำเป็น"]
        L2 --> PROB
    end
    TAX -.-> L1

    PROB --> EXPAND["ขยายคำค้น<br/>ข้อความเคส + ชื่อปัญหา + keywords"]

    subgraph RET["2. ค้นคืนและจัดอันดับ"]
        EXPAND --> STRAT{"เลือก strategy"}
        STRAT --> BM25["BM25"]
        STRAT --> DENSE["Dense retrieval"]
        STRAT --> HYDE["HyDE<br/>เฉพาะแขนที่กำหนด"]
        STRAT --> HYBRID["Hybrid<br/>BM25 + Dense"]
        BM25IDX --> BM25
        DENSEIDX --> DENSE
        BM25IDX --> HYBRID
        DENSEIDX --> HYBRID
        HYBRID --> RRF["รวมอันดับด้วย RRF<br/>แล้ว rerank เมื่อ strategy เปิดใช้"]
        RRF --> BASE["คะแนนจัดอันดับฐาน"]
        BM25 --> BASE
        DENSE --> BASE
        HYDE --> BASE
        BASE --> H2L{"เป็นแขน H2L หรือไม่?"}
        H2L -->|"ไม่"| TOP["ผลลัพธ์ Top-k"]
        H2L -->|"ใช่"| SCORE["H2L scoring<br/>problem features + polarity"]
        PROB --> SCORE
        SCORE --> TOP
    end

    subgraph EVAL["3. การประเมินแยกจากการทำงานของระบบ"]
        TOP --> AUTO["automated qrels<br/>ใช้ benchmark หลัก"]
        TOP -.-> HUMAN["human consensus qrels<br/>100/5,497 คู่<br/>ใช้ตรวจสอบความสอดคล้อง"]
    end

    classDef io fill:#e8f0fe,stroke:#1a73e8,color:#174ea6,stroke-width:2px;
    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f,stroke-width:2px;
    classDef llm fill:#fef7e0,stroke:#f9ab00,color:#7a5900,stroke-width:2px;
    classDef kb fill:#f3e8fd,stroke:#9334e8,color:#581c87,stroke-width:1px;
    class IN,TOP io;
    class PROB,SCORE keep;
    class L2,CHECK,H2L llm;
    class TAX,DOCS,BM25IDX,DENSEIDX kb;
```

**คำบรรยายภาพ:** L1 ตรวจคำสำคัญและบริบทก่อน L2 จะถูกเรียกเฉพาะเมื่อจำเป็น จากนั้นชุดปัญหาจะใช้ขยายคำค้นและส่งเข้า strategy ที่เลือกไว้ ส่วน H2L scoring ใช้เฉพาะแขน H2L ไม่ใช่ทุก baseline. Human qrels เป็นการประเมินแยก ไม่ใช่ขั้นตอน runtime และไม่ใช่การสร้าง care plan หรือส่งข้อมูลเข้า HIS
