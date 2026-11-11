# Visualization Redesign Proposal for Chapter 4
## H2L System Evaluation Results

**เป้าหมาย**: ออกแบบการแสดงผลที่มีความหมายทางคลินิกและเข้าใจง่าย โดยอิงหลักการจากมาตรฐานการแสดงผลข้อมูลทางการแพทย์

---

## 1. ปัญหาของ Radar Chart ปัจจุบัน

### ข้อจำกัด:
- **ซ้อนทับกันอ่านยาก** เมื่อมีหลายระบบ (BM25, Dense, HyDE, Hybrid, H2L)
- **ไม่มีบริบททางคลินิก** ไม่ชัดเจนว่าแต่ละ metric หมายถึงอะไรในการทำงานจริง
- **ไม่แสดง statistical significance** ไม่รู้ว่าความแตกต่างมีนัยสำคัญหรือไม่
- **Scale ไม่สม่ำเสมอ** metrics ต่างชนิดกันบีบอัดอยู่ใน polygon เดียว

### Clinical Grounding ที่ขาดหายไป:
- **nDCG@15** → "คุณภาพการจัดอันดับเอกสารทั้ง 15 อันดับแรก" (social worker มองเห็นกี่เอกสารที่เกี่ยวข้อง)
- **MAP@15** → "ความแม่นยำเฉลี่ยในทุกตำแหน่งที่พบเอกสารที่เกี่ยวข้อง" (ระบบหาเอกสารที่ถูกได้สม่ำเสมอแค่ไหน)
- **MRR** → "เอกสารที่เกี่ยวข้องอันดับแรกอยู่ที่อันดับเท่าไหร่โดยเฉลี่ย" (social worker ต้องเลื่อนกี่รายการจึงจะเจอเอกสารที่ใช้ได้)

---

## 2. ทางเลือกที่ 1: **Small Multiples with Clinical Annotations**

### แนวคิด:
แยกแต่ละ metric เป็นกราฟย่อย พร้อมเส้นอ้างอิง (reference line) และ confidence intervals

### โครงสร้าง:
```
┌─────────────────────────────────────────────────────┐
│  nDCG@15: Document Ranking Quality                  │
│  "คุณภาพการจัดอันดับเอกสาร (0=แย่ 1=สมบูรณ์)"      │
│                                                      │
│  1.0 ┤                                              │
│      │         ●━━━━━━━━ H2L (0.456 ±0.023)        │
│  0.8 ┤       ●━━━━━━━ Hybrid (0.438 ±0.019)        │
│      │     ●━━━━━ Dense (0.412 ±0.025)             │
│  0.6 ┤   ●━━━ BM25 (0.398 ±0.031)                  │
│      │                                              │
│  0.4 ┤─── Clinical Significance Threshold          │
│      │   "ต่ำกว่านี้ = ไม่เหมาะใช้งานจริง"           │
│  0.2 ┤                                              │
│      │                                              │
│  0.0 └──────────────────────────────────────        │
│                                                      │
│  📊 H2L ดีกว่า Hybrid: +4.1% (p < 0.05) ✓          │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│  MRR: First Relevant Result Position                │
│  "เอกสารแรกที่ใช้ได้อยู่อันดับที่เท่าไหร่"         │
│                                                      │
│  1.0 ┤                                              │
│      │       ●━━━━━━━━━ H2L (0.589 ±0.034)         │
│  0.8 ┤     ●━━━━━━━ Hybrid (0.556 ±0.029)          │
│      │   ●━━━━━ Dense (0.523 ±0.038)               │
│  0.6 ┤ ●━━━ BM25 (0.498 ±0.042)                    │
│      │                                              │
│  0.4 ┤                                              │
│      │                                              │
│  0.2 ┤                                              │
│  0.0 └──────────────────────────────────────        │
│                                                      │
│  💡 Interpretation: H2L ทำให้ worker เจอเอกสาร       │
│     ที่ใช้ได้ภายใน 1-2 รายการแรก (1/0.589 ≈ 1.7)   │
└─────────────────────────────────────────────────────┘

[ทำซ้ำสำหรับ MAP@15 และ metrics อื่น ๆ]
```

### Interactive Features:
1. **Hover**: แสดงค่าแม่นยำ + confidence interval + จำนวนเคสที่ใช้คำนวณ
2. **Click system name**: highlight ระบบนั้นในทุก subplot
3. **Toggle baseline**: แสดง/ซ่อน baseline systems เพื่อเปรียบเทียบเฉพาะที่สนใจ
4. **Export button**: ส่งออกเป็น SVG/PNG สำหรับใส่ในเอกสาร

### Implementation:
- **Library**: D3.js หรือ Recharts (React)
- **Layout**: CSS Grid 2 columns × N rows (responsive)
- **Color scheme**: 
  - H2L: `#0EA5E9` (sky blue - prominent)
  - Hybrid: `#8B5CF6` (violet)
  - Dense: `#10B981` (emerald)
  - BM25: `#6B7280` (gray - baseline)
  - Threshold line: `#EF4444` (red dashed)

---

## 3. ทางเลือกที่ 2: **Grouped Bar Chart with Error Bars**

### แนวคิด:
แท่งกลุ่มสำหรับแต่ละ metric พร้อม error bars และ significance markers

### โครงสร้าง:
```
System Performance Across Metrics
(Higher is better for all metrics)

nDCG@15    MAP@15     MRR       Precision@5  Recall@15
  │          │          │           │            │
  │  ▓▓▓▓    │  ▓▓▓▓    │   ▓▓▓▓    │   ▓▓▓▓     │  ▓▓▓▓
  │  ▓▓▓▓    │  ▓▓▓▓    │   ▓▓▓▓    │   ▓▓▓▓     │  ▓▓▓▓  ← H2L ***
  │  ▓▓▓▓    │  ▓▓▓▓    │   ▓▓▓▓    │   ▓▓▓▓     │  ▓▓▓▓
0.5├──────────┼──────────┼───────────┼────────────┼────────
  │  ████    │  ████    │   ████    │   ████     │  ████
  │  ████    │  ████    │   ████    │   ████     │  ████  ← Hybrid **
  │  ████    │  ████    │   ████    │   ████     │  ████
0.4├──────────┼──────────┼───────────┼────────────┼────────
  │  ░░░░    │  ░░░░    │   ░░░░    │   ░░░░     │  ░░░░
  │  ░░░░    │  ░░░░    │   ░░░░    │   ░░░░     │  ░░░░  ← Dense *
  │  ░░░░    │  ░░░░    │   ░░░░    │   ░░░░     │  ░░░░
0.3├──────────┼──────────┼───────────┼────────────┼────────
  │  ▒▒▒▒    │  ▒▒▒▒    │   ▒▒▒▒    │   ▒▒▒▒     │  ▒▒▒▒
  │  ▒▒▒▒    │  ▒▒▒▒    │   ▒▒▒▒    │   ▒▒▒▒     │  ▒▒▒▒  ← BM25
  │  ▒▒▒▒    │  ▒▒▒▒    │   ▒▒▒▒    │   ▒▒▒▒     │  ▒▒▒▒
  └──────────┴──────────┴───────────┴────────────┴────────

Legend: *** p < 0.001  ** p < 0.01  * p < 0.05
Error bars show 95% confidence intervals
```

### Interactive Features:
1. **Hover bar**: แสดง tooltip พร้อม
   - ค่าแม่นยำ
   - Confidence interval
   - จำนวนเคสที่ improve/degrade/tie vs baseline
   - Clinical interpretation
   
2. **Click metric**: ขยายเป็น detailed view แสดง per-case breakdown
3. **Filter by problem severity**: เลือกดูเฉพาะ high-severity cases
4. **Toggle significance markers**: แสดง/ซ่อน p-value annotations

---

## 4. Heatmap Redesign: **Interactive Case-System Matrix with Problem Context**

### ปัญหาเดิม:
- แสดงแค่ตัวเลข performance ไม่มีบริบท
- ไม่รู้ว่าแต่ละ case มีปัญหาอะไร
- ไม่เห็น pattern ว่าระบบไหนเหมาะกับปัญหาประเภทไหน

### การปรับปรุง:

```
┌─────────────────────────────────────────────────────────────┐
│ Case-System Performance Matrix (nDCG@15)                    │
│                                                              │
│ Filter: [All Cases ▼] [Severity: All ▼] [Sort by: Δ H2L ▼] │
└─────────────────────────────────────────────────────────────┘

Case ID   Problems Detected        BM25  Dense  Hybrid   H2L   Δ
─────────────────────────────────────────────────────────────────
CHILD_004 🔴 1601,0206,T74          0.42   0.51   0.58   0.72  +0.14
          [Severity: 4] [3 codes]                         ✓ Best
          
FAMILY_001 ⚫ 17 codes detected     0.31   0.28   0.30   0.21  -0.09
          [Prior dilution issue]                          ⚠ Worse
          
MENTAL_006 🟠 F50.0                 0.58   0.61   0.63   0.68  +0.05
          [Severity: 3] [1 code]                          ✓ Better
          
ADV_003   🟡 1204                  0.45   0.43   0.46   0.49  +0.03
          [Severity: 2] [1 code]                          ≈ Tie

[... 96 more cases ...]

─────────────────────────────────────────────────────────────────
Summary: H2L improves 68/101 cases, degrades 18/101, ties 15/101
```

### Color Coding:
- **Cell background**: สีแสดง performance (gradient จาก red 0.0 → green 1.0)
- **Problem severity icon**:
  - 🔴 Severity 5 (ต้องแทรกแซงทันที)
  - 🟠 Severity 4 (รุนแรงสูง)
  - 🟡 Severity 3 (ปานกลาง)
  - 🟢 Severity 1-2 (ต่ำ)
  - ⚫ Detection issue (over-detection, negation failure)

### Interactive Features:

1. **Hover on cell**: แสดง
   ```
   ┌─────────────────────────────────────┐
   │ CHILD_004 × H2L                     │
   │ nDCG@15: 0.7234                     │
   │                                     │
   │ Detected Problems:                  │
   │ • 1601: การใช้สุราและแอลกอฮอล์ (0.75)│
   │ • 0206: พฤติกรรมไม่เหมาะสม (0.60)   │
   │ • T74: ถูกทารุณกรรม (0.25)          │
   │                                     │
   │ Top 3 Retrieved Documents:          │
   │ 1. doc_125: "แนวทางจัดการเด็กที่..." │
   │ 2. doc_089: "ปัญหาสุราในครอบครัว..." │
   │ 3. doc_201: "การทารุณกรรมเด็ก..."    │
   │                                     │
   │ [Click to see full case analysis]   │
   └─────────────────────────────────────┘
   ```

2. **Click on row**: ขยายเป็น detailed view แสดง
   - เนื้อหา case เต็ม (ย่อ)
   - ปัญหาที่ตรวจพบทั้งหมด + confidence
   - เอกสารที่ retrieve มาจากแต่ละระบบ
   - การเปรียบเทียบ relevance judgment

3. **Filter by problem category**: 
   - เลือก "16: ปัญหาสารเสพติด" → แสดงเฉพาะ cases ที่มีรหัส 16xx
   - ดู pattern ว่า H2L ทำงานดีกับปัญหาประเภทไหน

4. **Sort options**:
   - Sort by Δ (improvement): เรียงจากที่ H2L ดีขึ้นมากสุด
   - Sort by severity: high-severity cases ก่อน
   - Sort by problem count: cases ที่ตรวจพบหลายปัญหา

5. **Group by severity**: แบ่ง heatmap เป็น sections ตาม severity bands

### Implementation:
- **Library**: React + AG Grid (หรือ TanStack Table) สำหรับ advanced table features
- **Visualization**: D3.js สำหรับ heatmap cells
- **Data**: ดึงจาก `detection_snapshot` + `retrieval_qrels_cases.json`

---

## 5. Simulator Redesign: **Interactive Parameter Explorer with Clinical Scenarios**

### ปัญหาเดิม:
- Sliders มากเกินไปทำให้งง
- ไม่รู้ว่าแต่ละ parameter ส่งผลอย่างไร
- ไม่มี preset configurations ให้ทดลอง

### การปรับปรุง:

### Layout Mockup:
```
┌──────────────────────────────────────────────────────────────┐
│ H2L Parameter Explorer                                       │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│ Clinical Scenarios (Presets):                                │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│ │ 🎯 Balanced │ │ ⚡ High-Risk │ │ 🔍 Precision│  [Custom]  │
│ │  (Default)  │ │   Priority   │ │   Mode      │            │
│ └─────────────┘ └─────────────┘ └─────────────┘            │
│                                                               │
├───────────────────────────┬───────────────────────────────────┤
│ Detection Parameters      │ Real-time Performance             │
│                           │                                   │
│ 🔍 Detection Confidence   │ nDCG@15: 0.456 (±0.023)          │
│ [════════●═══] 0.25       │ MAP@15:  0.378 (±0.019)          │
│ Min threshold to report   │ MRR:     0.589 (±0.034)          │
│                           │                                   │
│ 🚫 Negation Strength      │ [Performance chart showing        │
│ [═══●════════] 0.60       │  impact of current settings]      │
│ How aggressively filter   │                                   │
│ negated problems          │     0.5 ┤      ●                 │
│                           │         │    ╱                    │
│ H2L Scoring Parameters    │     0.4 ┤  ●                     │
│                           │         │╱                        │
│ ⚡ Boost Strength (α_eff) │     0.3 ┤●                       │
│ [══════●══════] 1.5       │         └─────────────            │
│ How much detection        │          BM25  Hybrid  H2L        │
│ influences ranking        │                                   │
│                           │                                   │
│ Feature Weights:          │ Typical Case Example:             │
│ • Confidence:   0.35      │                                   │
│   [███████░░░]            │ Input: "ผู้รับบริการติดสุราและ..." │
│ • Semantic:     0.30      │                                   │
│   [██████░░░░]            │ Detected: 1601 (conf: 0.75)      │
│ • Prior:        0.15      │                                   │
│   [███░░░░░░░]            │ Top result changed:               │
│ • IDF:          0.10      │ Before: doc_089 (rank 3)          │
│   [██░░░░░░░░]            │ After:  doc_089 (rank 1) ✓       │
│ • Polarity:     0.10      │                                   │
│   [██░░░░░░░░]            │                                   │
│                           │                                   │
│ [Reset to Default]        │ [Export Configuration]            │
└───────────────────────────┴───────────────────────────────────┘
```

### Preset Configurations:

#### 1. **🎯 Balanced (Default)**
- Detection threshold: 0.25
- NEG_LAMBDA: 0.60
- α_eff: 1.5
- Feature weights: default (0.35/0.30/0.15/0.10/0.10)
- **Use case**: ใช้งานทั่วไป สมดุลระหว่าง precision และ recall

#### 2. **⚡ High-Risk Priority**
- Detection threshold: 0.15 (ต่ำกว่า → จับได้มากขึ้น)
- NEG_LAMBDA: 0.40 (น้อยกว่า → อ่อนต่อการปฏิเสธ)
- α_eff: 2.0 (สูงกว่า → boost แรงขึ้น)
- Severity weighting: ×2 for severity ≥ 4
- **Use case**: เน้นไม่พลาดปัญหารุนแรง (ยอมรับ false positive บ้าง)

#### 3. **🔍 Precision Mode**
- Detection threshold: 0.50 (สูงกว่า → เลือกเฉพาะมั่นใจ)
- NEG_LAMBDA: 0.80 (สูงกว่า → กรองประโยคปฏิเสธเข้มงวด)
- α_eff: 1.0 (ต่ำกว่า → boost อ่อนลง)
- L2 validation: required
- **Use case**: ต้องการความแม่นยำสูง ยอมให้พลาดบ้างแต่ไม่เอา false positive

#### 4. **🔬 Research/Audit Mode**
- Detection threshold: 0.10 (เก็บเกือบทุกอย่าง)
- NEG_LAMBDA: 0.30
- α_eff: 2.5
- Output all candidates + breakdown
- **Use case**: การวิจัยหรือตรวจสอบ ต้องการความครอบคลุมสูงสุด

### Interactive Behavior:

1. **Slider movement**:
   - Debounce 300ms แล้วคำนวณ metrics ใหม่
   - Update real-time chart ด้านขวา
   - แสดง "+/- change from baseline" ด้านล่างแต่ละ metric

2. **Preset button click**:
   - Animate sliders ไปยังค่า preset
   - แสดง explanation modal:
     ```
     "High-Risk Priority mode prioritizes sensitivity over 
      precision. Best for:
      • Emergency services
      • Child protection cases
      • High-stakes decision support
     
      Trade-offs:
      ✓ Catches more serious problems (↑ recall)
      ⚠ More false positives (↓ precision)
      ⚠ Higher computational cost"
     ```

3. **Feature weight adjustment**:
   - สามารถลาก weights แต่ผลรวมต้องเท่ากับ 1.0
   - แสดง warning ถ้าปรับที่ละมากเกินไป (>50% change)
   - แสดง tooltip อธิบายว่าแต่ละ feature ทำอะไร

4. **Example case selector**:
   - Dropdown เลือกเคสตัวอย่าง (CHILD_004, FAMILY_001, ...)
   - แสดงว่า parameter set ปัจจุบันส่งผลต่อเคสนั้นอย่างไร
   - เปรียบเทียบ "before/after" การปรับ parameter

### Implementation:
- **UI Library**: React + Material-UI (sliders) หรือ shadcn/ui
- **Chart**: Recharts สำหรับ real-time performance chart
- **State Management**: Zustand หรือ Redux (เก็บ parameter state)
- **Computation**: 
  - Pre-compute performance for common parameter combinations
  - Cache ใน IndexedDB เพื่อ offline access
  - WebWorker สำหรับ on-the-fly calculation

### Explanation Overlay:

เมื่อ hover บน slider หรือ feature name แสดง tooltip:

```
┌─────────────────────────────────────────────────┐
│ Detection Confidence Threshold                  │
│                                                  │
│ ค่า confidence ต่ำสุดที่จะถือว่าเป็นปัญหาจริง  │
│                                                  │
│ • Higher (0.5+): เลือกเฉพาะมั่นใจสูง            │
│   → Precision ดีขึ้น แต่อาจพลาดปัญหาบางอย่าง    │
│                                                  │
│ • Lower (0.15-0.25): รับทั้งที่มั่นใจน้อย       │
│   → Recall ดีขึ้น แต่มี false positive มากขึ้น  │
│                                                  │
│ Clinical impact: ค่าต่ำเกินไปทำให้ social       │
│ worker เห็นปัญหาที่ไม่มีจริงและเสียเวลาตรวจสอบ  │
└─────────────────────────────────────────────────┘
```

---

## 6. สรุปหลักการออกแบบ

### Medical Visualization Standards ที่นำมาใช้:

1. **Clarity over aesthetics**: ความชัดเจนสำคัญกว่าสวยงาม
   - ใช้ typography ชัดเจน (sans-serif, ≥12pt)
   - Color contrast ratio ≥ 4.5:1 (WCAG AA)
   - หลีกเลี่ยง 3D effects และ unnecessary decorations

2. **Clinical significance markers**: แสดงเกณฑ์ทางคลินิก
   - Threshold lines บนกราฟ
   - Significance annotations (p-values)
   - Confidence intervals

3. **Context provision**: ให้บริบทเสมอ
   - แต่ละ metric มี plain-language explanation
   - แสดง sample size และ confidence
   - อธิบาย trade-offs ของแต่ละ configuration

4. **Actionable information**: ช่วยตัดสินใจได้
   - แสดงว่าควรใช้ระบบไหนเมื่อไหร่
   - Highlight improvements ที่มีนัยสำคัญ
   - แนะนำ parameter settings สำหรับ use cases ต่าง ๆ

5. **Traceability**: ตรวจสอบย้อนกลับได้
   - จาก metric → ลงไปดู case-level details
   - จาก aggregate → ดู per-problem-category breakdown
   - Export ข้อมูลได้สำหรับ further analysis

---

## 7. Implementation Priority

### Phase 1: ทำก่อน (High Impact, Achievable)
1. ✅ **Small Multiples** แทน Radar Chart
2. ✅ **Enhanced Heatmap** ที่มี problem context

### Phase 2: ทำต่อ (High Value, More Complex)  
3. ⏳ **Parameter Explorer** พร้อม presets
4. ⏳ **Detailed per-case drill-down**

### Phase 3: ขยายผล (Nice to Have)
5. ⏸ **Automated report generation** จาก configuration
6. ⏸ **A/B testing dashboard** เปรียบเทียบ parameter sets

---

## 8. Next Steps

1. **Review designs** กับที่ปรึกษา/ผู้เชี่ยวชาญ
2. **Choose implementation approach**:
   - Static images สำหรับ PDF thesis (D3.js → SVG export)
   - Interactive web app สำหรับ supplementary materials
3. **Pilot implementation**: เริ่มจาก Small Multiples
4. **User testing**: ทดสอบกับ social workers / domain experts
5. **Iterate** based on feedback

---

**ผู้เขียน**: Claude (Opus 5.5)  
**วันที่**: 5 ตุลาคม 2026  
**Status**: Preliminary proposal, pending workflow completion
