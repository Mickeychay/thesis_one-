# แผนภาพ Mermaid: ภาพรวมสถาปัตยกรรม H2L ที่ใช้ใน benchmark

**ภาพที่ 3.2 ภาพรวม pipeline H2L สำหรับการตรวจจับปัญหาและค้นคืนเอกสาร**

```mermaid
flowchart TB
    IN["ข้อความกรณีศึกษา q<br/>Unstructured Thai Narrative"] --> L1

    subgraph KB["ฐานความรู้ที่ใช้จริง"]
        TAX["Problem Taxonomy<br/>34 กลุ่ม · 202 รหัส"]
        DOCS["คลังเอกสาร 896 chunks<br/>จากเอกสารต้นทาง 14 ฉบับ"]
        IDX["LanceDB<br/>multilingual-e5-base · 768d"]
        BM25_IDX["BM25 index<br/>PyThaiNLP newmm"]
        DOCS --> IDX
        DOCS --> BM25_IDX
    end

    subgraph DET["Problem detection"]
        L1["L1 lexical detector<br/>keyword matching + context rules"]
        TAX -.-> L1
        CAND["Candidate problems<br/>confidence + evidence spans"]
        L1 --> CAND
        TRIAGE{"ต้องตรวจเชิงความหมายหรือไม่?"}
        CAND --> TRIAGE
        L2["L2 selective validation<br/>Typhoon 2 8B / Gemma 3 4B"]
        TRIAGE -->|"ไม่ต้อง / ผ่าน L1"| PROB["Problem set"]
        TRIAGE -->|"คลุมเครือ / conflict / implicit scan"| L2
        L2 --> PROB
    end

    PROB --> QE["Query expansion<br/>q' = q + ชื่อปัญหา + keywords"]

    subgraph RET["Retrieval and ranking"]
        QE --> B["BM25 top-25"]
        QE --> D["Dense top-25"]
        QE -.-> H["HyDE (optional baseline)"]
        BM25_IDX --> B
        IDX --> D
        IDX --> H
        B --> RRF["RRF fusion, k=60<br/>candidate สูงสุด 30"]
        D --> RRF
        RRF --> RR["Cross-encoder reranker<br/>bge-reranker-v2-m3"]
        RR --> SCORE["H2L scoring<br/>problem features + polarity gate"]
        PROB --> SCORE
        SCORE --> OUT["Top-15 documents<br/>score breakdown + provenance"]
    end

    subgraph EVAL["การประเมินแยกจาก runtime"]
        OUT --> AUTO["Automated corpus qrels<br/>ใช้ benchmark หลัก"]
        OUT --> HUMAN["Human consensus qrels<br/>100/5,497 คู่; ใช้ตรวจสอบความสอดคล้อง"]
    end

    classDef io fill:#e8f0fe,stroke:#1a73e8,color:#174ea6,stroke-width:2px;
    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f,stroke-width:2px;
    classDef llm fill:#fef7e0,stroke:#f9ab00,color:#7a5900,stroke-width:2px;
    classDef kb fill:#f3e8fd,stroke:#9334e8,color:#581c87,stroke-width:1px;
    class IN,OUT io;
    class PROB,SCORE keep;
    class L2,TRIAGE llm;
    class TAX,DOCS,IDX,BM25_IDX kb;
```

**คำบรรยายภาพ:** แผนภาพแสดง pipeline ที่ใช้จริง ตั้งแต่ L1 lexical detector และ context rules,
การส่งเฉพาะกรณีคลุมเครือไปยัง L2, การขยายคำค้น, การค้นคืน BM25/dense/HyDE,
การรวมผลด้วย RRF, การ rerank และ H2L scoring จนได้เอกสาร Top-15 พร้อม breakdown
การประเมิน human relevance เป็นแขนตรวจสอบแยกต่างหาก ไม่ใช่ขั้นตอน runtime และไม่ใช่ care-plan หรือ HIS export
ในขอบเขต benchmark นี้
