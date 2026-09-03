# แผนภาพ Mermaid: ภาพรวมสถาปัตยกรรมระบบ H2L ฉบับสมบูรณ์

**ภาพที่ 3.2 ภาพรวมสถาปัตยกรรมระบบ H2L (Three-Tier Hierarchical RAG with 7-Gate Context Engine & Clinical Care Plan Synthesis)**

```mermaid
flowchart TB
    IN["1) ข้อความกรณีศึกษาทางคลินิก (Clinical Case Text)<br/>Unstructured Thai Narrative"] --> L1

    subgraph KB["ฐานความรู้มาตรฐาน 896 เอกสารย่อย — Standard Knowledge Base"]
        TAX["Problem Taxonomy<br/>34 กลุ่ม · 202 รหัสย่อย"]
        DOCS["คลังแนวปฏิบัติและกฎหมาย 896 Chunks<br/>• พ.ร.บ. สุขภาพจิต 2551/2562 (ม.22)<br/>• ประมวลกฎหมายยาเสพติด 2564 (CBTx)<br/>• พ.ร.บ. คุ้มครองเด็ก 2546 / วัยรุ่น 2559<br/>• ระเบียบ พม. เงินสงเคราะห์ 2560<br/>• เครื่องมือ ADL / CSI / 2Q-9Q / D-METHOD"]
        IDX["LanceDB Vector Store (768d)<br/>intfloat/multilingual-e5-base"]
        BM25_IDX["BM25 Inverted Index<br/>PyThaiNLP Tokenizer (newmm)"]
        DOCS --> IDX
        DOCS --> BM25_IDX
    end

    subgraph TIER1["Tier 1: การตรวจจับและคัดกรองสัญญาณรบกวน (Latency: 1.9 ms)"]
        L1["L1 Context-Aware Lexical Detector<br/>Rule-based Keyword & Context Matching"]
        TAX -.-> L1
        L1 --> CAND["Candidate Problems (Confidence Baseline)"]
        
        subgraph GATE_ENGINE["7-Gate Context Engine (Noise Reduction: 36.35%)"]
            direction TB
            G_ACT["G_actor: Role & Target Boundary Gate (46.2%)"]
            G_SPEC["G_spec: Taxonomic Redundancy & Specificity (28.5%)"]
            G_NEG["G_neg: Morphological Polarity & Negation (10.8%)"]
            G_TEMP["G_temp: Temporal Past-Resolved Gate (6.2%)"]
            G_OTHER["G_other: Clinical Threshold & Impact (5.2%)"]
            G_COEV["G_coev: Co-evidence Suffix Protection (3.0%)"]
            G_COUNT["G_counter: Counterfactual Condition Gate"]
        end
        CAND --> GATE_ENGINE
        GATE_ENGINE --> GATED_SET["Context-Gated Problem Set<br/>(Macro-P: 35.81%, FPs: -39.6%)"]
    end

    subgraph TIER2["Tier 2: การวินิจฉัยเชิงลึกแบบเลือกเฉพาะ (Selective L2 Semantic Validation)"]
        TRIAGE{"Triage Decision<br/>(ความขัดแย้ง/คลุมเครือ?)"}
        GATED_SET --> TRIAGE
        TRIAGE -->|"ชัดเจน (Clear Conf ≥ 0.80)"| CONFIRMED["Confirmed Problems"]
        TRIAGE -->|"คลุมเครือ / ขัดแย้ง"| L2_LLM["L2 Local LLM (Typhoon2-8B / Gemma3-4B)<br/>Few-shot Semantic Reasoning<br/>& Implicit Problem Mining"]
        L2_LLM --> CONFIRMED
    end

    subgraph TIER3["Tier 3: การสืบค้นเอกสารหลักฐานและการให้คะแนน (Hybrid Retrieval & Gated Scoring)"]
        QE["Query Expansion<br/>q' = q ⊕ รหัสและชื่อปัญหาที่ผ่านการคัดกรอง"]
        CONFIRMED --> QE
        QE --> DENSE["Dense Retrieval<br/>Cosine Sim (K=25)"]
        QE --> BM25["ThaiBM25 Retrieval<br/>Term Overlap (K=25)"]
        IDX --> DENSE
        BM25_IDX --> BM25
        DENSE --> RRF["Reciprocal Rank Fusion (k=60)<br/>Top-30 Candidate Documents"]
        BM25 --> RRF
        RRF --> RERANK["Cross-Encoder Reranker<br/>bge-reranker-v2-m3 → Top-15"]
        
        H2L_SCORE["H2L Problem-Gated Scoring<br/>Score = F(Relevance, Problem_Prior, G_neg)"]
        RERANK --> H2L_SCORE
        CONFIRMED --> H2L_SCORE
    end

    subgraph OUT_TIER["Tier 4: การสังเคราะห์แผนการช่วยเหลือและส่งออกข้อมูล (Care Plan & HIS Export)"]
        CARE_PLAN["Social Work Care Plan Generator<br/>• การวินิจฉัยและระดับความเสี่ยง (Crisis/High/Medium)<br/>• แผนระยะสั้น (0–3 เดือน: Safety Plan, OSCC, พมจ.)<br/>• แผนระยะยาว (6–12 เดือน: กองทุน, ฝึกอาชีพ, D-METHOD)<br/>• สหวิชาชีพ MDT Matrix 5 มิติ"]
        HIS["HIS / EMR Integration<br/>Standard JSON Schema Export"]
        H2L_SCORE --> CARE_PLAN
        CONFIRMED --> CARE_PLAN
        CARE_PLAN --> HIS
    end

    classDef io fill:#e8f0fe,stroke:#1a73e8,color:#174ea6,stroke-width:2px;
    classDef gate fill:#fce8e6,stroke:#ea4335,color:#a50e0e,stroke-width:1px;
    classDef keep fill:#e6f4ea,stroke:#34a853,color:#0b6b2f,stroke-width:2px;
    classDef llm fill:#fef7e0,stroke:#f9ab00,color:#7a5900,stroke-width:2px;
    classDef kb fill:#f3e8fd,stroke:#9334e8,color:#581c87,stroke-width:1px;

    class IN,HIS io;
    class G_ACT,G_SPEC,G_NEG,G_TEMP,G_OTHER,G_COEV,G_COUNT gate;
    class CONFIRMED,CARE_PLAN keep;
    class L2_LLM,TRIAGE llm;
    class TAX,DOCS,IDX,BM25_IDX kb;
```

**คำบรรยายภาพ:** แผนภาพแสดงสถาปัตยกรรม 3 ระดับ (3-Tier) ของ H2L เชื่อมโยงตั้งแต่ (1) Tier 1: L1 Context-Aware Detector ร่วมกับ 7-Gate Context Engine ซึ่งทำหน้าที่กรองคำลวงและสัญญาณรบกวนออก 36.35% ด้วยความเร็ว 1.9 ms (2) Tier 2: การคัดกรองส่งต่อ L2 Semantic LLM เฉพาะเคสที่ซับซ้อน (Triage Paradigm) (3) Tier 3: การค้นคืนเอกสารแบบผสม (Sequential Dual-Path Dense + BM25) ผสานด้วย RRF และ Cross-Encoder Reranker ก่อนปรับคะแนนด้วย H2L Gated Scoring และ (4) Tier 4: การสังเคราะห์แผนการช่วยเหลือทางสังคมสงเคราะห์ 4 มิติ พร้อมส่งออกข้อมูลมาตรฐาน HIS JSON Schema เข้าสู่ระบบเวชระเบียนโรงพยาบาล
