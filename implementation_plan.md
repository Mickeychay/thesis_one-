# Implementation Plan

## Overview

ยกระดับส่วน **"อ่านหลักฐานให้เห็นภาพรวม" (Evidence Atlas)** ในหน้า Visualizations ให้ดูพรีเมียมและอลังการขึ้นด้วย **framer-motion** (มีอยู่แล้วใน `frontend/package.json`) — เพิ่มเอฟเฟกต์เรืองแสง/aurora ทั้งแผง, animation ตอนสลับแท็บ, เคาน์เตอร์ค่าแบบ count-up, ป้ายค่ากำกับอัตโนมัติบนกราฟ (data labels ถาวร), KPI cards และการ์ดสรุปค่าด้านข้าง — โดยยังรักษาสัญญาข้อมูลเดิมทั้งหมด: ค่าทุกตัวมาจาก artifact ที่บันทึกจริง ("Recorded data only"), ช่องที่ไม่มีข้อมูลต้องแสดงเป็น `—` และห้ามเติม 0 แทนค่าที่ขาด, พฤติกรรม responsive, การเข้าถึง (aria/keyboard), และสัญญาทดสอบที่มีอยู่ (`#ea-title`, `.ea-view-tabs button` ชื่อไทย 4 แท็บ, `.ea-chart-stage svg`, การทดสอบ `node --test` เรื่องพิกัด inspection และ missing values)

ขอบเขต: แก้เฉพาะแผง Atlas (`frontend/src/visualizations/AdvancedEvidenceAtlas.*` + ไฟล์คู่คู่ที่ผูกพิกัด/ค่าคำนวณ) ไม่แตะ `VisualizationDashboard` ชุดอื่น ๆ (Radar/Heatmap/Comparison) และไม่แตะ `CaseOutcomeExplorer`

## Types

ไฟล์นี้เป็น plain JS (JSX) ไม่มี TypeScript ดังนั้น "types" คือ data contract ที่ต้องกำหนดใหม่/รักษาไว้:

1. **`AtlasGeometry` (ใหม่)** — `frontend/src/visualizations/atlasGeometry.js`
   ```js
   export const ATLAS_GEOMETRY = {
     parallel:     { x0: 178, x1: 930, y0: 76,  y1: 365, width: 1000, height: 440 },
     paired:       { x0: 178, x1: 768, y0: 55,  rowStep: 86, rowTop: 92, width: 1000 },
     distribution: { x0: 220, x1: 930, y0: 38,  rowStep: 68, rowTop: 70, width: 1000 },
     frontier:     { x0: 105, x1: 895, y0: 70,  y1: 385, width: 1000, height: 480 },
   };
   ```
   ค่าต้องตรงกับพิกัดปัจจุบันเป๊ะ เพื่อไม่ให้ `frontend/tests/atlasInspection.test.mjs` (assert `x=178,y=365` และ `x=930,y=163`) ล้ม

2. **`MetricStat` (ใหม่)** — ผลลัพธ์ของ helper ใหม่ `metricStats(data, metricId)`
   `{ metricId, n, values: number[], min, max, mean, bestSystemId, bestValue, worstSystemId, worstValue }` ทุก field คำนวณจาก `data.aggregates` ที่ `isRecorded === true` เท่านั้น (ถ้าไม่มีค่าเลย → `values: []`, ตัวอื่นเป็น `null`)

3. **`DeltaReading` (ใหม่)** — `{ before: number|null, after: number|null, delta: number|null, deltaPct: number|null, direction: 'up'|'down'|'flat'|'unknown' }` โดย `deltaPct` คำนวณเฉพาะเมื่อ `before` บันทึกจริงและ `!== 0` มิฉะนั้นเป็น `null` (ห้ามแสดงเปอร์เซ็นต์จากฐานที่เป็น 0 หรือขาด)

4. **`KpiCardModel` (ใหม่)** — `{ id: 'systems'|'samples'|'dimensions'|'improving', label, value: number|null, format: 'int'|'score4', caption, icon: string }`

5. **`AtlasMotion` (ใหม่)** — `{ reduced: boolean }` มาจาก `useReducedMotion()` ของ framer-motion; เมื่อ `reduced === true` ต้องปิด count-up, path-draw, aurora drift และ tab transition ทั้งหมด

6. **รูปแบบ `data` เดิมไม่เปลี่ยน** (มาจาก `frontend/src/services/evaluationData.js`):
   `{ systems: [{id, name}], metrics: [{id, label, bounded, description, ...}], aggregates: [{systemId, metricId, value, n, min, max}], cases: [{id, values: {[systemId]: {[metricId]: number|null}}}], source: {datasetSize, topK, relevance, ...}, warnings: string[] }`

## Files

### ไฟล์ใหม่
| Path | วัตถุประสงค์ |
|---|---|
| `frontend/src/visualizations/atlasGeometry.js` | แหล่งพิกัดเดียวของทั้ง 4 กราฟ + ฟังก์ชันแปลงค่า→พิกัด (`parallelX/parallelY/pairedX/...`) ใช้ร่วมกันโดย chart และ `atlasInspection.js` |
| `frontend/src/visualizations/atlasDisplay.js` | helper ผลลัพธ์บริสุทธิ์สำหรับการแสดงผล: `formatScore`, `formatSigned`, `formatPct`, `metricStats`, `familyDelta`, `kpiCards`, `improvingFamilies` — ห้าม import React เพื่อให้ทดสอบด้วย `node:test` ได้ |
| `frontend/src/visualizations/atlasMotion.js` | framer-motion variants + hook `useCountUp(value, {digits, duration, reduced})` และ `atlasTransition` สำหรับแท็บ/การ์ด |
| `frontend/src/visualizations/atlasDisplay.test.mjs` | ยูนิตเทสต์ `atlasDisplay.js` (missing → null, deltaPct กับฐาน 0, การจัดรูปแบบ) |
| `frontend/src/visualizations/AtlasKpiCards.jsx` | แถว KPI cards (framer-motion stagger + count-up + icon) |
| `frontend/src/visualizations/AtlasKpiCards.css` | สไตล์การ์ด (glass, glow border, gradient number) |

### ไฟล์ที่แก้
| Path | การเปลี่ยนแปลง |
|---|---|
| `frontend/src/visualizations/AdvancedEvidenceAtlas.jsx` | รื้อการเรนเดอร์แผง: aurora backdrop, KPI cards, AnimatePresence ตอนสลับแท็บ, ป้ายค่าถาวรบนกราฟทั้ง 4 ตัว, การ์ด reading พร้อม count-up + delta badge + mini progress, ตารางค่าพร้อมคอลัมน์ delta/เกณฑ์ดีสุด — **คง `#ea-title`, ข้อความ h2/p เดิม, `.ea-view-tabs` 4 ปุ่มชื่อไทย + `aria-pressed`, `.ea-chart-stage svg`, `.ea-reading`, `.ea-values` ไว้ครบ** |
| `frontend/src/visualizations/AdvancedEvidenceAtlas.css` | ยกระดับภาพ: ตัวแปรสีใหม่ (`--ea-glow-*`), aurora/gradient backdrop, glow filter สำหรับเส้น/จุด, สไตล์ KPI card, delta badge pill, ป้ายค่า, gradient tab, animated shimmer บนหัวข้อ และขยาย `@media (prefers-reduced-motion: reduce)` ให้ครอบคลุมแอนิเมชันใหม่ |
| `frontend/src/visualizations/atlasInspection.js` | เปลี่ยนพิกัด hardcoded `178 + index * 752 / …`, `365 - value * 289`, `178 + value * 590`, `220 + value * 710`, `105 + time / maxTime * 790` ให้อ้าง `ATLAS_GEOMETRY` — **ค่าตัวเลขเดิมต้องคงไว้** |
| `frontend/src/visualizations/evidenceAtlasData.js` | (เล็กน้อย) ส่งออก `ATLAS_PAIRS` สีใหม่/gradient token หากต้องการ — พฤติกรรม `atlasValue/atlasMetrics/pairedChanges/paretoPoints/distributionSummary/distributionDensity` ห้ามเปลี่ยน |
| `frontend/tests/atlasInspection.test.mjs` | แก้เฉพาะเมื่อ geometry ค่าเปลี่ยน (แผนนี้ **ไม่เปลี่ยนค่า** → ไม่ต้องแก้) |
| `frontend/src/visualizations/evidenceAtlasData.test.mjs` | คงไว้ ต้องผ่านเหมือนเดิม |

### ไฟล์ที่ห้ามแตะ
- `frontend/scripts/verify-ui-cdp.mjs` (assert `#ea-title`, `.ea-view-tabs button`, `.ea-chart-stage svg`)
- `frontend/scripts/verify-visualizations.pw.cjs`
- `frontend/src/services/evaluationData.js` (data contract)
- `viz-prototype/*` (คนละ app)

## Functions

### ใหม่
- `formatScore(value, digits = 4)` → `atlasDisplay.js` — `null/undefined/NaN` → `'—'` อื่นใช้ `toLocaleString('en-US', …)`
- `formatSigned(value, digits = 4)` → `'+0.0941'` / `'−0.0070'` / `'—'`
- `formatPct(deltaReading)` → `'เพิ่มขึ้น 40.8%'` หรือ `null` เมื่อฐานไม่ใช่ศูนย์/ไม่มีค่า
- `metricStats(data, metricId)` → ดู [Types] ข้อ 2
- `familyDelta(data, metricId)` → `DeltaReading[]` ต่อ `ATLAS_PAIRS`
- `improvingFamilies(data, metricId)` → `{ improved, total }` สำหรับ KPI การ์ดที่ 4
- `kpiCards(data, metrics, metricId)` → `KpiCardModel[]`
- `useCountUp(target, { digits, duration, reduced })` → `atlasMotion.js`
- `AtlasKpiCards({ cards, reduced })` → `AtlasKpiCards.jsx`

### ที่แก้
- `ParallelChart` — gradient stroke, `<filter id="ea-glow">`, `motion.path` pathLength 0→1, ป้ายค่าถาวรระบบ selected ทุกแกน, chip ค่าสูงสุด/ต่ำสุดใต้ชื่อแกน, halo จุด active
- `PairedChart` — gradient connector bar พร้อม animation, delta badge pill, ป้าย `% เปลี่ยนแปลง` เมื่อคำนวณได้จริง, ป้ายค่าถาวรทั้งสองจุด, แถบ highlight แถว
- `DistributionChart` — gradient fill ใต้ KDE + glow, จุดรายเคสใหญ่ขึ้น, ป้าย median/q1–q3/n ถาวร, เส้น mean
- `FrontierChart` — halo ring, quadrant ซ้ายบน, ป้าย `quality / time` ถาวรทุกจุด, badge "ดีที่สุด"
- `AdvancedEvidenceAtlas({data})` — aurora layer, แทน `.ea-topline` ด้วย `<AtlasKpiCards>`, `<AnimatePresence mode="wait">` ต่อ view, การ์ด `.ea-reading` count-up + delta pill + mini bar, ตาราง `.ea-values` เพิ่มคอลัมน์ Δ + ไฮไลต์ดีสุด
- `atlasInspectionPoints(data, view, metrics, metric)` — ใช้ `ATLAS_GEOMETRY` (ค่าเดิมเท่าเดิม)

### ที่ลบ
- ไม่มีฟังก์ชันถูกลบ; คง `NoMeasurements`, `Grid`, `SystemMarker`, `MeasurementMarker`, `MeasurementInspector` ไว้

## Classes

ไม่มี class-based component — ทั้งหมดเป็น function component จึงไม่มีการเพิ่ม/แก้/ลบ class

## Dependencies

- **เพิ่มการใช้งาน (ไม่ต้องติดตั้งใหม่):** `framer-motion` `^11.5.4` — ใช้ `motion`, `AnimatePresence`, `useReducedMotion`, `useMotionValue`, `useTransform`, `animate`
- **ไม่เพิ่มแพ็กเกจใหม่:** SVG วาดเองต่อไป ไม่ย้ายไป recharts/d3
- ใช้ material-symbols-outlined เดิมตาม `glyph()`
- ตรวจ framer-motion กับ React 19 ผ่าน `npm run build`

## Testing

1. **หน่วย (ต้องผ่านก่อนถือว่าเสร็จ)**
   - `node --test frontend/tests/*.test.mjs frontend/src/services/*.test.mjs frontend/src/auth/*.test.mjs frontend/src/visualizations/*.test.mjs`
   - `frontend/tests/atlasInspection.test.mjs` ต้องผ่านโดยไม่แก้ assert
   - **ใหม่** `frontend/src/visualizations/atlasDisplay.test.mjs`
2. **Lint / Build:** `cd frontend && npm run lint && npm run build`
3. **E2E smoke:** `npm run smoke:cdp` และ `playwright-cli run-code --filename=frontend/scripts/verify-visualizations.pw.cjs`
4. **ตรวจสายตา:** 1440/390/320/375/768/1200 ไม่มี overflow; `prefers-reduced-motion` ปิดแอนิเมชันแต่ค่าครบ; dark mode อ่านออก; อัปเดตภาพ `output/playwright/atlas-*.png`

## Implementation Order

1. `atlasGeometry.js` + เปลี่ยน `atlasInspection.js` → รันเทสต์พิกัด
2. `atlasDisplay.js` + `atlasDisplay.test.mjs` → ผ่านเทสต์
3. `atlasMotion.js` (`useCountUp`)
4. `AtlasKpiCards.jsx/.css` → แทน `.ea-topline`
5. `AdvancedEvidenceAtlas.css` (aurora/glow/tab/badge/reduced-motion)
6. `ParallelChart` → 7. `PairedChart` → 8. `DistributionChart` → 9. `FrontierChart`
10. การ์ด `.ea-reading` + ตาราง `.ea-values`
11. `AnimatePresence` + entrance stagger
12. lint → build → test → smoke:cdp → ตรวจสายตา/อัปเดตภาพ

## ข้อจำกัด/สมมติฐาน

- ป้ายค่าถาวรต้องลดจำนวนบนจอ `<670px` (เฉพาะระบบ selected) เพื่อไม่ overflow
- แอนิเมชันต้องไม่บล็อกการอ่านค่า: `reduced === true` → แสดงผลทันที
- ห้ามแสดงตัวเลขใด ๆ ที่ไม่ได้มาจาก `data` (ไม่มีการประมาณการ/เติม 0/percent จากฐานที่ขาดหรือเป็น 0)
- พิกัด SVG คงค่าเดิมเพื่อไม่ให้ inspection/เทสต์ล้ม — ความพรีเมียมมาจากสี/แสง/ป้าย/แอนิเมชัน
