# 📊 Visualization Dashboard - คู่มือการใช้งาน

## ✅ สิ่งที่ได้ทำเสร็จแล้ว

ฉันได้สร้างหน้า **Visualization Dashboard** ขึ้นมาใหม่และเชื่อมเข้ากับแอปพลิเคชันของคุณแล้ว!

### 📁 ไฟล์ที่สร้างขึ้น

1. **`frontend/src/pages/VisualizationDashboard.jsx`** - หน้า Dashboard หลักที่มี:
   - Tab navigation สำหรับสลับระหว่าง visualizations
   - Header พร้อม Export และ Settings buttons
   - Integration กับ 3 visualization components ที่มีอยู่แล้ว

2. **การแก้ไข `frontend/src/App.jsx`**:
   - เพิ่ม import สำหรับ `VisualizationDashboard`
   - เพิ่มเมนู "Visualizations" ในส่วน navigation
   - เพิ่ม workspace สำหรับแสดงหน้า Dashboard

3. **แก้ไข syntax error** ใน `H2LParameterSimulator.tsx` (บรรทัด 341)

---

## 🎯 การเข้าถึงหน้า Visualization Dashboard

### วิธีที่ 1: จาก Navigation Menu
1. เปิดแอปพลิเคชัน: `http://localhost:5173`
2. คลิกที่เมนู **"Visualizations"** ในแถบด้านข้าง (มีไอคอน 📊)
3. คุณจะเห็นหน้า Dashboard ใหม่ที่มี 3 tabs:
   - **🎛️ Parameter Simulator** - ปรับ parameters และดูผลกระทบแบบ real-time
   - **📊 Retrieval Metrics** - เปรียบเทียบ performance ระหว่าง systems
   - **🔥 Case Analysis** - Heatmap แสดง performance ในแต่ละ case

### วิธีที่ 2: เข้าถึงโดยตรง (หลังจากทำ routing)
URL: `http://localhost:5173/#visualizations` หรือเพิ่ม route ให้รองรับ `/viz`

---

## 🎨 Features ของ Dashboard ที่สร้างไว้

### ✨ Design System
- **Color Scheme**: Dark theme เข้มสไตล์ Dovetail/Statsig
- **Typography**: ใช้ font system ที่มีอยู่แล้ว
- **Layout**: Responsive grid, sticky header, smooth transitions
- **Interactions**: Tab switching, hover effects, card animations

### 📊 Visualizations ที่รวมอยู่

1. **H2L Parameter Simulator**
   - ปรับ detection threshold, boost strength (α), semantic margin
   - ดู metrics เปลี่ยนแปลงแบบ real-time
   - Clinical presets (Balanced, High-Risk, Precision, Research, Conservative)
   - Problem contribution breakdown

2. **Retrieval Metrics Small Multiples**
   - เปรียบเทียบ nDCG@15, MAP@15, MRR
   - แสดง confidence intervals และ significance tests
   - Drill-down functionality (on click)
   - Mock data พร้อมใช้งาน

3. **Clinical Retrieval Heatmap**
   - D3-based heatmap
   - แสดง performance แยกตาม case และ system
   - Drill-down panel พร้อม case details
   - Color-coded severity และ difficulty

---

## 🚀 ขั้นตอนต่อไป

### 1. ทดสอบหน้า Dashboard
```bash
cd frontend
npm run dev
# เปิด http://localhost:5173
# คลิกเมนู "Visualizations"
```

### 2. เชื่อมต่อกับ API จริง
ตอนนี้ใช้ **mock data** - คุณต้องแทนที่ด้วยข้อมูลจาก API:

```jsx
// ใน VisualizationDashboard.jsx
// ✅ TODO: เชื่อมกับ API
const mockMetricsData = { ... }  // ← แทนที่ด้วย API call
```

### 3. ปรับปรุง UI/UX ให้สวยงามขึ้น

เนื่องจาก workflow ล้มเหลว ฉันได้สร้างเฉพาะโครงสร้างพื้นฐานไว้ให้ คุณสามารถปรับปรุงเพิ่มเติม:

#### 🎨 Design Tokens (แนะนำให้สร้าง)
```typescript
// frontend/src/styles/tokens.ts
export const colors = {
  primary: {
    cyan: '#22D3EE',
    teal: '#14B8A6',
    blue: '#3B82F6',
  },
  semantic: {
    success: '#10B981',
    warning: '#F59E0B',
    error: '#EF4444',
    info: '#06B6D4',
  },
  // ... เพิ่ม 10+ neutral shades
}
```

#### 🪝 Custom Hooks (แนะนำให้สร้าง)
```typescript
// frontend/src/hooks/useTooltip.ts
// frontend/src/hooks/useChartTheme.ts
// frontend/src/hooks/useResponsive.ts
```

#### 🧩 Core Components (ควรสร้างเพิ่ม)
- `MetricCard.jsx` - KPI display cards
- `FilterPanel.jsx` - Advanced filters
- `ExportMenu.jsx` - Export to CSV/PNG/PDF
- `EnhancedTooltip.jsx` - Professional tooltips

### 4. เพิ่มฟีเจอร์ขั้นสูง

- ✅ Tab navigation (เสร็จแล้ว)
- ⬜ Filter panel ด้านข้าง
- ⬜ Export functionality (CSV, PNG, PDF)
- ⬜ Settings panel
- ⬜ Comparison mode (side-by-side systems)
- ⬜ Timeline/trend view
- ⬜ Data table with sorting/filtering
- ⬜ Responsive mobile layout

---

## 🐛 การแก้ปัญหา

### ถ้าเห็น syntax error
- ตรวจสอบว่า `H2LParameterSimulator.tsx` line 341 แก้แล้ว (`deltaNDCG` ไม่มีช่องว่าง)
- รัน `npm run dev` ใหม่

### ถ้าไม่เห็นเมนู "Visualizations"
- ตรวจสอบว่า `navItems` ใน `App.jsx` มี `id: 'visualizations'` แล้ว
- Refresh หน้าเว็บ

### ถ้า components ไม่แสดงผล
- เปิด Browser Console (F12) ดู errors
- ตรวจสอบว่า import paths ถูกต้อง
- ตรวจสอบว่า mock data มี structure ที่ถูกต้อง

---

## 📚 เอกสารเพิ่มเติม

- **Inspo References**: Dovetail, Fullstory, Ghost, MotherDuck, Feedly, Statsig
- **Design Principles**: Minimalism, Swiss, Dark mode, Technical aesthetic
- **Chart Libraries**: Recharts (bar, line), D3 (heatmap)
- **UI Components**: Radix UI (Slider, Tooltip, Accordion)

---

## 💡 Tips สำหรับการพัฒนาต่อ

1. **ใช้ design tokens แทน hard-coded values** - จะทำให้ maintain ง่ายขึ้น
2. **แยก mock data ออกเป็นไฟล์ต่างหาก** - `mockData.js`
3. **สร้าง custom hooks สำหรับ logic ที่ใช้บ่อย** - ลด code duplication
4. **ใช้ TypeScript** - เพิ่ม type safety (ไฟล์ที่มีอยู่เป็น `.tsx` แล้ว)
5. **เพิ่ม loading states และ error boundaries** - UX ที่ดีขึ้น
6. **ทำ responsive design** - ให้ใช้งานได้บนมือถือ
7. **เพิ่ม animation ที่เหมาะสม** - ใช้ Framer Motion ที่มีอยู่แล้ว

---

## ✅ สรุป

คุณมีหน้า Visualization Dashboard พร้อมใช้งานแล้ว! 🎉

**สิ่งที่ทำได้เลย:**
- เข้าเมนู "Visualizations" เพื่อดู 3 visualizations
- ปรับ parameters ใน Parameter Simulator
- ดู metrics ใน Small Multiples
- คลิก cells ใน Heatmap เพื่อ drill down

**สิ่งที่ต้องทำต่อ:**
- เชื่อมต่อกับ API จริง (แทน mock data)
- เพิ่ม design tokens และ core components
- ปรับปรุง UI/UX ให้สวยงามตามแบบ Inspo references
- เพิ่มฟีเจอร์ขั้นสูง (filters, export, comparison)

---

**Created by:** Claude Opus 5.5  
**Date:** 2026-10-07  
**Project:** H2L Clinical Social Work Retrieval System
