# การออกแบบการแสดงผลใหม่สำหรับผลการประเมินระบบ H2L
## ฉบับสมบูรณ์จาก Workflow Analysis

**วันที่**: 5 ตุลาคม 2026  
**สถานะ**: Ready for implementation  
**ผู้วิเคราะห์**: Claude Opus 5.5 (Workflow: 7 agents, 324,652 tokens)

---

## 📊 สรุปปัญหาที่พบจากการวิเคราะห์เชิงลึก

### 1. Radar Chart
**ปัญหาหลัก**:
- 5 ระบบ × 3 metrics = 15 จุดข้อมูลบีบอัดในรูปหลายเหลี่ยมที่ซ้อนทับกัน
- เปรียบเทียบความแตกต่างเล็กน้อยยาก (nDCG 0.42 vs 0.44)
- การเติมสีปิดบังค่าจริง
- ไม่แสดง per-case variance
- **ไม่มี statistical significance indicators**

### 2. 2D Heatmap
**ปัญหาหลัก**:
- 101 cases × 5 systems = 505 cells; สีเดียวไม่สามารถสื่อความแตกต่างของการจัดอันดับ
- Linear color scale ทำให้ช่วง 0.3–0.5 nDCG (ที่ส่วนใหญ่อยู่) ดูแบนราบ
- **ไม่แสดงว่าทำไมระบบหนึ่งชนะ** (ปัญหาไหนที่ตรวจพบขับเคลื่อน boost)
- ไม่มีลิงก์ไปยัง detection snapshot หรือ H2L breakdown
- **ขาดเรื่องเล่าทางคลินิก**: problem categories ไหนทำให้ดีขึ้นหรือแย่ลง

### 3. Simulator/Sliders
**ปัญหาวิกฤต** (ค้นพบจากการวิเคราะห์โค้ด):
- `IDF_CORPUS_SIZE`, `EPSILON`, `L1_WEIGHT_BETA` ถูกประกาศแต่**ไม่มีโค้ดอ่านค่าเหล่านี้**
- Bayesian prior, IDF, polarity gate, KL penalty เป็นค่าคงที่ **per-problem** ไม่ใช่ per-document
  - การเปลี่ยนค่าเหล่านี้ shift ทุก documents เท่ากัน **ไม่เปลี่ยน ranking order**
- **มีเพียง P(d|p) และ α_eff เท่านั้น** ที่เป็น per-document และเปลี่ยน ranking จริง
- **Slider ที่แสดง score changes แต่ไม่เปลี่ยน rank = misleading**

---

## ✅ ทางเลือกที่ 1: Small Multiples แทน Radar Chart

### แนวคิด
แยกแต่ละ metric เป็นกราฟแท่งเฉพาะ พร้อม clinical threshold bands และ statistical annotations

### เหตุผลที่ดีกว่า
1. **Clarity**: แต่ละ metric มีพื้นที่เฉพาะ ไม่ซ้อนทับ
2. **Precision**: แสดงค่าแม่นยำพร้อม 95% CI error bars
3. **Clinical grounding**: threshold bands บอกว่าค่าแต่ละช่วงหมายถึงอะไร
4. **Statistical rigor**: ดาว (*, **, ***) แสดง significance level
5. **Medical standards**: ตรงตามหลักการ "one variable per axis"

### โครงสร้าง Visual

```
┌─────────────────────────────────────────────────────────────┐
│  nDCG@15: Document Ranking Quality                          │
│  "คุณภาพการจัดอันดับเอกสาร 15 อันดับแรก"                    │
├─────────────────────────────────────────────────────────────┤
│  1.0 ┤                                                       │
│      │                                                       │
│  0.8 ┤                                                       │
│      │                    ╭──────●━━━ H2L (0.50 ±0.03) ***  │
│  0.6 ┤                 ╭──● Hybrid (0.42 ±0.02)             │
│      │              ╭──● Dense (0.40 ±0.02) **              │
│  0.45├─────────────────── Good prioritization ─────────────  │
│      │           ╭──● BM25 (0.38 ±0.03) *                   │
│  0.35├─────────────────── Acceptable threshold ────────────  │
│      │                                                       │
│  0.2 ┤                                                       │
│      │                                                       │
│  0.0 └───────────────────────────────────────────────────   │
│                                                              │
│  💡 Clinical meaning: Worker preparing for home visit needs  │
│     most relevant protocols in top 5. H2L achieves "good    │
│     prioritization" (>0.45), meaning critical case studies  │
│     appear without scrolling.                               │
│                                                              │
│  📈 H2L vs Hybrid: +0.08 (+19%, p<0.001) — highly significant│
└─────────────────────────────────────────────────────────────┘

[ทำซ้ำสำหรับ MAP@15 และ MRR]
```

### Clinical Threshold Bands

| Metric | Poor | Acceptable | Good | Clinical Meaning |
|--------|------|------------|------|------------------|
| **nDCG@15** | <0.35 | 0.35–0.45 | >0.45 | Worker needs 3+ query refinements → 1–2 refinements → first query sufficient |
| **MAP@15** | <0.20 | 0.20–0.30 | >0.30 | Too much noise → usable → high precision for this dataset |
| **MRR** | <0.40 | 0.40–0.60 | >0.60 | First hit beyond rank 2.5 → within top 2-3 → consistently rank 1-2 |

### Interactive Features

1. **Hover bar** → Tooltip:
   ```
   H2L: 0.50 (95% CI: 0.47–0.53)
   *** p < 0.001 vs all baselines
   
   Clinical meaning: Good prioritization—first relevant 
   documents consistently in top 5. Worker finds critical 
   intervention guide within first screen.
   ```

2. **Click bar** → Drill-down panel slides in:
   - **Score Distribution**: Histogram showing per-case variance
   - **By Problem Category**: Grouped bars by substance abuse, depression, self-harm, etc.

3. **Click metric title** → Info modal:
   - Metric definition
   - Clinical scenario example
   - Threshold derivation methodology

4. **Toggle "Show only best baseline vs H2L"** → Simplify for presentations

5. **Export** → SVG (for IEEE paper) และ CSV (for statistical analysis)

### Tech Stack
- **Visualization**: Recharts (declarative bars/error bars) + D3.js v7 (scales, threshold bands)
- **Interaction**: React 18 + Zustand (state) + Framer Motion (animations)
- **Styling**: Tailwind CSS v3 + CSS Modules

### Implementation Priority: ⭐⭐⭐⭐⭐ (High - ทำก่อน)

---

## ✅ ทางเลือกที่ 2: Enhanced Heatmap with Clinical Context

### การปรับปรุงหลัก

#### 1. เปลี่ยนจาก Absolute nDCG → **ΔnDCG vs Baseline**
- **Blue** = improvement (ดีกว่า BM25)
- **White** = tie (ไม่แตกต่าง)
- **Red** = regression (แย่กว่า BM25)
- ทำให้เห็น **clinical impact** (ย้ายกี่ rank) ทันที ไม่ต้องลบในใจ

#### 2. จัดกลุ่ม Rows ตาม Severity (5→2)
- **High-severity cases** (self-harm, abuse, depression) ขึ้นก่อน
- ตรงกับ **clinical triage priority**
- Visual dividers แยก severity bands

#### 3. เพิ่ม Problem Category Section Headers
```
┌────────────────────────────────────────────────────┐
│ 🔴 Substance Abuse (18 cases): +0.18 avg boost    │
├────────────────────────────────────────────────────┤
│ CASE_001  [1601,1602]  ████  ████  ████  ████  ████│
│ CASE_005  [1601]       ███   ███   ███   ████  ████│
│ ...                                                 │
├────────────────────────────────────────────────────┤
│ 🟠 Depression (24 cases): +0.14 avg boost          │
├────────────────────────────────────────────────────┤
│ CASE_012  [F32]        ███   ███   ████  ████  ████│
│ ...                                                 │
└────────────────────────────────────────────────────┘
```

#### 4. Case Difficulty Indicator (Left Margin)
- **Vertical bar** 8px wide
- Color gradient: 🟢 Green (easy) → 🟠 Orange (medium) → 🔴 Red (hard)
- Formula: `0.4×(1−gold_docs/10) + 0.3×keyword_idf/8 + 0.3×negation_density/0.5`
- แยกแยะระหว่าง **system failure** vs **intrinsically difficult case**

#### 5. Problem-Code Chips (Right Margin)
- Stacked colored rectangles (20px×16px)
- Color by severity: 2=🟢, 3=🟡, 4=🟠, 5=🔴
- **Hover chip** → highlight all rows ที่มี code นั้น (opacity 0.3 for others)
- เห็น **performance patterns** across problem types

#### 6. Detection Quality Glyphs (Cell Corner)
- ✓ (green): F1 ≥ 0.8 (detection ดี)
- ⚠ (yellow): 0.5 ≤ F1 < 0.8 (detection พอใช้)
- ✗ (red): F1 < 0.5 (detection แย่)
- **เชื่อมโยง detection quality → ranking performance**

#### 7. Statistical Significance Borders
- **2px cyan border** เมื่อ Δ > 0.05 AND p < 0.05
- ป้องกันการตีความผิดพลาด noise ในช่วง 0.3–0.5

#### 8. Perceptually Uniform Diverging Color Scale
- **CIELAB interpolation**: blue-white-red
- Midpoint anchor ที่ Δ=0
- เน้น **clinically meaningful lifts** (≥0.05)

### Interactive Features (9 แบบ)

| Trigger | Response | Clinical Value |
|---------|----------|----------------|
| **Hover cell** | Tooltip: nDCG, rank, Δ, detected codes, narrative excerpt | Rapid scanning without click |
| **Click cell** | Drill-down panel: full case, codes table, top-3 docs, explanation | Deep investigation |
| **Hover problem chip** | Highlight rows with that code (dim others to 0.3) | Pattern across problem types |
| **Filter by category** | Show only selected categories (multi-select) | Isolate specific problems |
| **Severity slider** | Filter ≥ selected severity | High-stakes cases only |
| **Sort control** | Severity-first / alphabetical / worst-to-best | Different analysis modes |
| **System comparison** | Switch to Δ (System A − System B) | Direct comparison |
| **Export filtered** | CSV of visible rows | Statistical analysis |
| **View L1 detection** | Sentence-level output | Audit false positives |

### Drill-Down Panel Content
```
┌──────────────────────────────────────────────────┐
│ CHILD_004 × H2L                       [✕ Close] │
├──────────────────────────────────────────────────┤
│ Performance: nDCG 0.72 | Δ +0.14 | Rank: 1/5 ✓  │
│                                                  │
│ Narrative Excerpt:                               │
│ "14-year-old with bruises and depressive        │
│  symptoms. Father drinks alcohol regularly."    │
│                                                  │
│ Detected Problems:                               │
│ • 1601: การใช้สุราและแอลกอฮอล์ (0.75) 🔴        │
│ • 0206: พฤติกรรมไม่เหมาะสม (0.60) 🟠           │
│ • T74: ถูกทารุณกรรม (0.25) 🔴                   │
│                                                  │
│ Top-3 Retrieved Documents:                       │
│ 1. doc_125 ⭐⭐ "แนวทางจัดการเด็กที่ถูก..."      │
│ 2. doc_089 ⭐⭐ "ปัญหาสุราในครอบครัว..."         │
│ 3. doc_201 ⭐   "การทารุณกรรมเด็ก..."            │
│                                                  │
│ Why H2L Improved:                                │
│ "Severity-4 codes (1601, T74) triggered high-   │
│  priority weighting → +0.12 boost. Detection    │
│  quality high (F1=0.82) → ranking reliable."    │
│                                                  │
│ [View Full L1 Detection →]                      │
└──────────────────────────────────────────────────┘
```

### Tech Stack
- **Visualization**: D3.js v7 (full control over heatmap rendering)
- **Interaction**: React 18 + TypeScript + Floating UI (tooltips)
- **Table**: AG Grid หรือ TanStack Table (advanced features)
- **Styling**: Tailwind CSS + CSS Modules

### Implementation Priority: ⭐⭐⭐⭐ (High - ทำต่อ)

---

## ⚠️ ทางเลือกที่ 3: Parameter Simulator **ต้องแก้ไขหนัก**

### ปัญหาวิกฤตที่ค้นพบ

จากการวิเคราะห์โค้ดพบว่า **simulator ปัจจุบันมี fundamental flaw**:

1. **Parameters ที่ไม่มีผล**:
   - `IDF_CORPUS_SIZE` = ประกาศแต่ไม่มีโค้ดอ่าน
   - `EPSILON` = ใช้ค่า inline แทน
   - `L1_WEIGHT_BETA` = legacy, ไม่ถูกใช้งาน

2. **Parameters ที่เป็น Per-Problem Constants**:
   - Bayesian prior `P(p)`
   - IDF specificity
   - Polarity gates `G_polarity`
   - KL penalty
   
   **ปัญหา**: เปลี่ยนค่าเหล่านี้ → ทุก documents ถูก shift เท่ากัน → **ranking order ไม่เปลี่ยน**

3. **Parameters ที่แท้จริงมีผล** (เพียง 2 ตัว):
   - `P(d|p)` — document-problem semantic match
   - `α_eff` — adaptive boost strength

### การออกแบบใหม่ที่ถูกต้อง

#### Layout
```
┌──────────────────────────────────────────────────────────────┐
│ H2L Parameter Explorer                    [Conservative ▼]   │
├─────────────────────┬────────────────────────────────────────┤
│ Parameters          │ Real-Time Performance                  │
│ (Only those that    │                                        │
│  actually change    │ nDCG@15:  0.456 → 0.482 (+5.7%) ↗     │
│  ranking)           │ MAP@15:   0.378 → 0.391 (+3.4%) ↗     │
│                     │ MRR:      0.589 → 0.601 (+2.0%) ↗     │
│ 🎯 Detection        │                                        │
│                     │ [Live chart showing metric changes]   │
│ Min Confidence      │                                        │
│ [════●═══] 0.25     │     0.5 ┤    current ●               │
│                     │         │         ╱                    │
│ ⚡ Boost Strength   │     0.4 ┤      ●  baseline           │
│ [══════●══] 1.5     │         │    ╱                        │
│ (α_eff)             │     0.3 ┤  ●                         │
│                     │         └──────────                   │
│ 🔍 Semantic Match   │                                        │
│                     │ Typical Case: CHILD_004                │
│ Mode: [soft ▼]      │ Input: "เด็กถูกทำร้าย..."             │
│                     │                                        │
│ Margin M            │ Before: doc_089 (rank 3)              │
│ [═══●════] 0.30     │ After:  doc_089 (rank 1) ✓           │
│                     │                                        │
│ 🚫 Negation         │ Boost breakdown:                       │
│                     │ • T74 (severity 4): +0.35             │
│ NEG_LAMBDA          │ • F32 (severity 4): +0.28             │
│ [═══●════] 0.60     │ • 1601 (severity 4): +0.19            │
│                     │                                        │
│ Adaptive Window     │ ⚠️ Note: Prior/IDF/Polarity are       │
│ Mode: [balanced ▼]  │    per-problem constants and don't    │
│                     │    change relative ranking            │
│ [Reset] [Export]    │                                        │
└─────────────────────┴────────────────────────────────────────┘
```

#### Parameter Groups (จริงที่มีผล)

| Group | Parameters | Impact on Ranking |
|-------|-----------|-------------------|
| **Detection** | Min confidence threshold | Filter candidates → fewer/more problems detected |
| **Boost** | α_eff (base + adaptive) | Strength of problem-driven boost |
| **Semantic** | MATCHING_MODE, MARGIN_M, MARGIN_TAU | P(d\|p) calculation → which docs match which problems |
| **Negation** | NEG_LAMBDA, window mode | G_neg → dampens false positives |

#### 5 Clinical Presets

1. **🎯 Balanced** (default production)
2. **⚡ High-Risk Priority** (α=2.0, threshold=0.15, boost high-severity)
3. **🔍 Precision Mode** (α=1.0, threshold=0.50, strict validation)
4. **🔬 Research/Audit** (α=2.5, threshold=0.10, maximum coverage)
5. **🛡️ Conservative** (NEG_LAMBDA=0.8, strict negation, avoid false positives)

#### Real-Time Feedback (7 แบบ)

1. **Live metric chart**: nDCG/MAP/MRR update as sliders move
2. **Top-5 documents preview**: with H2L breakdown per doc
3. **Per-problem contribution bar**: ที่ปัญหาไหนขับเคลื่อน boost
4. **Score trace waterfall**: rerank → ×boost → ×prior → final
5. **Negation heatmap**: highlight terms ที่ถูก negate
6. **Detection confidence curve**: raw → calibrated by severity
7. **Alert indicators**: เตือนเมื่อพารามิเตอร์ผิดปกติ

#### Clinical Scenarios (5 แบบ)

| Scenario | Parameters | Expected Behavior |
|----------|-----------|-------------------|
| **High-severity single** | α_eff↑, NEG_LAMBDA↑ | Severe problem dominates, negation blocks false+ |
| **Multi-problem complex** | Adaptive α, entropy↑ | Balance multiple problems without collapse |
| **Negation-heavy** | NEG_LAMBDA=0.8, safety mode | Catch all negations, avoid false+ |
| **Low-confidence** | Prior weight↑, IDF↑ | Graceful degradation when detection uncertain |
| **Conservative vs Aggressive** | Compare two presets | Visualize precision-recall trade-off |

### Tech Stack
- **UI**: React 18 + shadcn/ui (Radix primitives)
- **Charts**: Recharts 2.x (real-time updates)
- **State**: Zustand (parameter store)
- **Sliders**: @radix-ui/react-slider
- **Tooltips**: @radix-ui/react-tooltip

### ⚠️ Implementation Priority: ⭐⭐⭐ (Medium - แก้ไขก่อนใช้)

**ข้อแนะนำ**: ต้อง**รื้อและสร้างใหม่** ไม่ใช่แค่ปรับปรุง เพราะ architecture เดิมมี fundamental flaw

---

## 🎨 Design Principles (ตามมาตรฐานทางการแพทย์)

### 1. Clarity over Aesthetics
- Typography ชัดเจน (sans-serif, ≥12pt)
- Color contrast ≥ 4.5:1 (WCAG AA)
- หลีกเลี่ยง 3D effects และ decorations ที่ไม่จำเป็น

### 2. Clinical Significance Markers
- Threshold lines บนกราฟ
- Significance annotations (p-values, stars)
- Confidence intervals

### 3. Context Provision
- ทุก metric มี plain-language explanation
- แสดง sample size และ confidence
- อธิบาย trade-offs

### 4. Actionable Information
- แนะนำว่าควรใช้ระบบไหนเมื่อไหร่
- Highlight improvements ที่มีนัยสำคัญ
- Parameter settings สำหรับ use cases ต่าง ๆ

### 5. Traceability
- จาก aggregate metric → drill down ไปยัง case-level
- จาก performance → ดู detection quality
- Export ได้สำหรับ further analysis

---

## 📋 Implementation Roadmap

### Phase 1: Foundation (Week 1-2)
- [ ] Setup React + TypeScript + Tailwind
- [ ] Install Recharts, D3.js, shadcn/ui
- [ ] Create data preprocessing scripts
- [ ] Export `retrieval_metrics_viz.json` และ `heatmap_data.json`

### Phase 2: Small Multiples (Week 3-4) ⭐ Priority
- [ ] Build `RetrievalMetricsSmallMultiples` component
- [ ] Implement threshold bands และ error bars
- [ ] Add hover tooltips และ drill-down
- [ ] Test with real data (101 test cases)
- [ ] Export SVG/CSV functionality

### Phase 3: Enhanced Heatmap (Week 5-7) ⭐ Priority
- [ ] Build `ClinicalRetrievalHeatmap` component
- [ ] Implement diverging color scale
- [ ] Add difficulty bars, problem chips, detection glyphs
- [ ] Build drill-down side panel
- [ ] Implement all 9 interactive features
- [ ] Filter และ sort functionality

### Phase 4: Parameter Simulator (Week 8-10) ⚠️ Major Refactor
- [ ] **Audit codebase** for actual parameter usage
- [ ] Remove non-functional sliders
- [ ] Rebuild with only P(d|p) and α_eff controls
- [ ] Add warning labels for per-problem constants
- [ ] Implement 5 clinical presets
- [ ] Real-time metric updates
- [ ] Document breakdown panels

### Phase 5: Integration & Testing (Week 11-12)
- [ ] Integrate into thesis Chapter 4
- [ ] User testing with 3 social workers
- [ ] Iterate based on feedback
- [ ] Performance optimization
- [ ] Accessibility audit (WCAG AA)
- [ ] Final documentation

---

## 🎯 Success Criteria

### For Small Multiples
✅ ผู้อ่านเข้าใจได้ภายใน 30 วินาทีว่า H2L ดีกว่า baselines อย่างไร  
✅ สามารถอธิบายความหมายทางคลินิกของแต่ละ metric ได้  
✅ ตรวจสอบ statistical significance ได้ทันที

### For Enhanced Heatmap
✅ เห็น pattern ว่าระบบไหนเหมาะกับปัญหาประเภทไหน  
✅ แยกแยะได้ระหว่าง detection errors vs ranking errors  
✅ Drill down จาก aggregate ไปยัง individual case ได้ภายใน 2 คลิก

### For Parameter Simulator
✅ ผู้ใช้เข้าใจว่าพารามิเตอร์ไหนส่งผลจริง  
✅ เห็นผลกระทบต่อ metrics แบบ real-time  
✅ สามารถเปรียบเทียบ conservative vs aggressive modes ได้

---

## 📚 Technical References

### Data Sources
- `detection_snapshot_typhoon8b_20260911.json` — L1/L2 detection results
- `retrieval_qrels_cases.json` — retrieval performance per case
- `evaluation_results_*.json` — benchmark metrics
- `sentence_polarity_latest.json` — negation detection

### Color Palette (Design Sense)
```css
--navy-900: #0B0E14;
--navy-800: #0F172A;
--navy-700: #111827;
--slate-200: #F8FAFC;
--cyan-400: #22D3EE;
--sky-500: #38BDF8;
--orange-500: #F97316;
--amber-500: #F59E0B;
--emerald-500: #10B981;
--red-500: #EF4444;
```

### Typography
- **Body**: Inter, 13-14px, line-height 1.6
- **Headings**: Inter Semibold, 16-24px
- **Monospace**: IBM Plex Mono (for metrics, code)
- **Tabular numerals**: font-variant-numeric: tabular-nums

---

## 💡 Key Insights from Workflow Analysis

1. **Radar charts are fundamentally wrong** for this data
   - Overlapping polygons obscure small but meaningful differences
   - Area encoding hides exact values
   - Medical viz standards demand clarity

2. **Heatmap needs clinical story**, not just numbers
   - Users need to know **why** a system won
   - Connection to problem categories is critical
   - Detection quality must be visible

3. **Current simulator is misleading**
   - Most sliders don't change ranking
   - Per-problem constants shift all documents equally
   - Need honest labeling of what actually matters

4. **Clinical grounding is non-negotiable**
   - Every metric must translate to workflow impact
   - Threshold bands must derive from real usage
   - Explanations in social worker terms, not ML jargon

---

**พร้อมสำหรับ implementation แล้วครับ!** 🚀

ขอแนะนำเริ่มจาก Small Multiples (Phase 2) เพราะมี impact สูงและ implement ได้เร็ว จากนั้นค่อยทำ Enhanced Heatmap ส่วน Parameter Simulator ต้องรอแก้ไข architecture ก่อน
