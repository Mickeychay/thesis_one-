# Pseudocode Captures สำหรับบทที่ 3

ภาพในโฟลเดอร์นี้เป็น pseudocode ที่ย่อจาก implementation จริง เพื่ออธิบายขั้นตอนวิจัยในเล่ม ไม่ใช่ source code ที่นำไปรันได้ ตัวเลขบรรทัดในช่อง `implementation basis` ใช้ตรวจสอบย้อนกลับไปยังโค้ดต้นฉบับ

| ภาพ | Stage | จุดแนะนำให้แทรก | Implementation basis |
|---|---|---|---|
| `01_ingest_chunking.png` | เตรียมเอกสารและแบ่ง chunk | §3.4.3 | `h2l/ingest.py:138-181, 223-264` |
| `02_l1_detection.png` | L1 keyword/context detection | §3.6.1–§3.6.4 | `h2l/detector.py:3333-3449` |
| `03_l2_validation.png` | L2 semantic validation | §3.7.1–§3.7.3 | `h2l/detector.py:3829-4045` |
| `04_hybrid_retrieval.png` | BM25 + dense + RRF + reranking | §3.8.2–§3.8.3 | `h2l/retriever.py:49-58, 306-340` |
| `05_h2l_scoring.png` | H2L problem-aware scoring | §3.9.1–§3.9.3 | `h2l/core.py:1358-1438, 1525-1593` |
| `06_polarity_gate.png` | Negation/length/subject gates | §3.10.1–§3.10.3 | `h2l/core.py:995-1120` |
| `07_evaluation.png` | Metrics และ H2L post-filter | §3.12.3–§3.12.5 | `eval/run_benchmark.py:353-380, 964-1045` |

คำบรรยายใต้ภาพที่สร้างไว้ในไฟล์ PNG ใช้เป็นต้นแบบได้ โดยแทน `ภาพที่ 3.x` ด้วยเลขภาพจริงตามลำดับการจัดหน้าในเล่ม
