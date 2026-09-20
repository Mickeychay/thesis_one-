# แผนภาพ: ภาพรวม H2L ที่ใช้จริง

**ภาพที่ 3.2 ภาพรวมขั้นตอนตั้งแต่ข้อความเคสจนถึงเอกสารที่ค้นคืน**

```mermaid
flowchart TB
    IN["ข้อความเคสภาษาไทย"] --> L1

    subgraph KB["STAGE 0 · ฐานความรู้และดัชนีข้อมูล"]
        TAX["taxonomy<br/>34 กลุ่ม · 202 รหัส"]
        DOCS["คลังเอกสาร<br/>896 chunks จาก 14 เอกสาร"]
        BM25IDX["ดัชนี BM25"]
        DENSEIDX["ดัชนีเวกเตอร์<br/>multilingual-e5-base"]
        DOCS --> BM25IDX
        DOCS --> DENSEIDX
    end

    subgraph DET["STAGE 1 · ตรวจจับและยืนยันปัญหา"]
        L1["L1: จับคำสำคัญ<br/>และตรวจบริบท"]
        L1 --> CHECK{"บริบทชัดหรือไม่?"}
        CHECK -->|"ชัด"| PROB["ชุดปัญหาที่ตรวจพบ"]
        CHECK -->|"กำกวม / ขัดแย้ง / ต้องหา implicit"| L2["L2: ให้ LLM ช่วยตรวจ<br/>เมื่อจำเป็น"]
        L2 --> PROB
    end
    TAX -.-> L1

    PROB --> EXPAND["ขยายคำค้น<br/>ข้อความเคส + ชื่อปัญหา + keywords"]

    subgraph RET["STAGE 2 · ค้นคืนและจัดอันดับเอกสาร"]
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

    subgraph EVAL["STAGE 3 · ประเมินผลแยกจาก runtime"]
        TOP --> AUTO["automated qrels<br/>ใช้ benchmark หลัก"]
        TOP -.-> HUMAN["human consensus qrels<br/>100/5,497 คู่<br/>ใช้ตรวจสอบความสอดคล้อง"]
    end

    classDef io fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:2px;
    classDef detect fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:2px;
    classDef decision fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px;
    classDef retrieval fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:2px;
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px;
    classDef output fill:#e0e7ff,stroke:#4f46e5,color:#312e81,stroke-width:2px;
    classDef kb fill:#f3e8ff,stroke:#9333ea,color:#581c87,stroke-width:2px;
    class IN io;
    class L1 detect;
    class PROB success;
    class CHECK,H2L decision;
    class L2,STRAT,BM25,DENSE,HYDE,HYBRID,RRF,BASE,SCORE retrieval;
    class TOP,AUTO,HUMAN output;
    class TAX,DOCS,BM25IDX,DENSEIDX kb;
    style KB fill:#faf5ff,stroke:#9333ea,stroke-width:2px;
    style DET fill:#eff6ff,stroke:#2563eb,stroke-width:2px;
    style RET fill:#f5f3ff,stroke:#7c3aed,stroke-width:2px;
    style EVAL fill:#eef2ff,stroke:#4f46e5,stroke-width:2px;
```

**คำบรรยายภาพ:** L1 ตรวจคำสำคัญและบริบทก่อน L2 จะถูกเรียกเฉพาะเมื่อจำเป็น จากนั้นชุดปัญหาจะใช้ขยายคำค้นและส่งเข้า strategy ที่เลือกไว้ ส่วน H2L scoring ใช้เฉพาะแขน H2L ไม่ใช่ทุก baseline. Human qrels เป็นการประเมินแยก ไม่ใช่ขั้นตอน runtime และไม่ใช่การสร้าง care plan หรือส่งข้อมูลเข้า HIS
