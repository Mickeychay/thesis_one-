# H2L Thesis Visualizations - Quick Start Guide

## 🚀 Quick Start (5 minutes)

### Prerequisites
- Node.js 18+ and npm
- Python 3.9+ (for data preparation)
- Git

### Installation

```bash
cd viz-prototype
npm install
```

### Run Development Server

```bash
npm run dev
```

Open http://localhost:3000 in your browser.

---

## 📁 Project Structure

```
viz-prototype/
├── src/
│   ├── components/          # React components
│   │   ├── SmallMultiples/  # Small Multiples visualization
│   │   ├── Heatmap/         # Enhanced Heatmap visualization
│   │   └── Simulator/       # Parameter Simulator
│   ├── types/               # TypeScript type definitions
│   ├── utils/               # Helper functions
│   ├── App.tsx              # Main application
│   └── index.css            # Global styles
├── scripts/                 # Data preparation scripts
│   ├── prepare_small_multiples_data.py
│   ├── prepare_heatmap_data.py
│   └── simulator_api.py
├── public/
│   └── data/                # JSON data files
│       ├── retrieval_metrics_viz.json
│       └── heatmap_data.json
├── docs/                    # Documentation and mockups
└── package.json
```

---

## 🎨 Three Visualizations

### 1. Small Multiples (Radar Chart Replacement)
**File**: `src/components/SmallMultiples/RetrievalMetricsSmallMultiples.tsx`

**Features**:
- Three metric panels (nDCG@15, MAP@15, MRR)
- Clinical threshold bands
- Error bars (95% CI)
- Statistical significance markers
- Interactive drill-down

**Data Required**: `public/data/retrieval_metrics_viz.json`

### 2. Enhanced Heatmap
**File**: `src/components/Heatmap/ClinicalRetrievalHeatmap.tsx`

**Features**:
- Diverging color scale (Δ vs baseline)
- Difficulty indicators
- Problem code chips
- Detection quality glyphs
- Drill-down side panel
- Filtering and sorting

**Data Required**: `public/data/heatmap_data.json`

### 3. Parameter Simulator (Corrected)
**File**: `src/components/Simulator/H2LParameterSimulator.tsx`

**Features**:
- Only parameters that affect ranking
- Warning labels for constants
- 5 clinical presets
- Real-time metrics
- Problem contribution breakdown

**Backend Required**: Simulator API endpoint

---

## 📊 Data Preparation

### Step 1: Prepare Small Multiples Data

```bash
python scripts/prepare_small_multiples_data.py \
  --input evaluation_results_rq1.json \
  --output public/data/retrieval_metrics_viz.json
```

This script:
1. Loads retrieval benchmark results
2. Computes mean scores per system
3. Calculates 95% CI via bootstrap
4. Runs paired t-tests
5. Exports JSON matching component interface

### Step 2: Prepare Heatmap Data

```bash
python scripts/prepare_heatmap_data.py \
  --detection detection_snapshot_typhoon8b_20260911.json \
  --retrieval retrieval_qrels_cases.json \
  --evaluation evaluation_results_rq1.json \
  --output public/data/heatmap_data.json
```

This script:
1. Loads all three data sources
2. Computes case difficulty scores
3. Calculates Δ vs baseline
4. Groups by category and severity
5. Exports complete heatmap data

### Step 3: Start Simulator API (Optional)

```bash
python scripts/simulator_api.py --port 5000
```

Or use mock data in development mode.

---

## 🔧 Customization

### Change Color Palette

Edit `tailwind.config.js`:

```javascript
colors: {
  navy: {
    900: '#YourColor',  // Change base background
  },
  cyan: {
    400: '#YourColor',  // Change accent
  },
}
```

### Adjust Clinical Thresholds

Edit `src/utils/helpers.ts` → `getClinicalInterpretation()`:

```typescript
ndcg: [
  { threshold: 0.50, band: 'good', description: '...' },  // Adjust threshold
  { threshold: 0.40, band: 'acceptable', description: '...' },
  { threshold: 0, band: 'poor', description: '...' },
],
```

### Add New Metrics

1. Update `src/types/index.ts` → `MetricData`
2. Add metric to data preparation script
3. Component will render automatically

---

## 📤 Export for Thesis

### Export to SVG (for PDF)

```bash
npm run export-svg
```

This generates:
- `small_multiples.svg`
- `heatmap.svg`
- `simulator.svg`

in `dist/exports/` folder.

### Export to PNG (high-res)

Use browser dev tools:
1. Open visualization
2. Right-click → Inspect
3. Select component root element
4. Screenshot tool → Capture node (4x scale)

---

## 🧪 Testing with Real Data

### Validation Checklist

- [ ] All 101 test cases loaded
- [ ] Metrics match paper values (±0.01)
- [ ] Statistical significance correct
- [ ] No missing detection codes
- [ ] Drill-down panels work
- [ ] Export functions generate valid files

### Common Data Issues

**Issue**: "Cannot read property 'scores' of undefined"
**Fix**: Check data file structure matches `MetricData` interface

**Issue**: "Detection codes not displaying"
**Fix**: Ensure `detected_codes` array exists in heatmap data

**Issue**: "Simulator doesn't update"
**Fix**: Check API endpoint is running or switch to mock mode

---

## 🚢 Deployment

### Static Build for GitHub Pages

```bash
npm run build
cd dist
git init
git add .
git commit -m "Deploy visualizations"
git push -f git@github.com:yourusername/thesis-viz.git main:gh-pages
```

### Deploy to Vercel

```bash
vercel deploy --prod
```

### Embed in Thesis LaTeX

Use PDF export:

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{figures/small_multiples.pdf}
  \caption{System performance across clinical workflow metrics}
  \label{fig:small-multiples}
\end{figure}
```

Or link to interactive version:

```latex
\href{https://yourdomain.com/viz}{Interactive visualization available online}
```

---

## 🐛 Troubleshooting

### Build Errors

**Error**: "Cannot find module '@radix-ui/react-slider'"
```bash
npm install  # Re-install dependencies
```

**Error**: "Tailwind classes not applying"
```bash
npm run build  # Rebuild with Tailwind compilation
```

### Performance Issues

**Issue**: Heatmap slow with 101 cases
**Fix**: Enable virtual scrolling (react-window)

**Issue**: Simulator lag on parameter change
**Fix**: Increase debounce to 500ms

### Data Loading Issues

**Issue**: CORS error loading JSON
**Fix**: Run development server (npm run dev) instead of opening HTML directly

---

## 📚 Further Customization

### Add Animations

Use Framer Motion:

```tsx
import { motion } from 'framer-motion';

<motion.div
  initial={{ opacity: 0 }}
  animate={{ opacity: 1 }}
  transition={{ duration: 0.3 }}
>
  {/* Your content */}
</motion.div>
```

### Add More Interactive Features

1. Zoom/pan for heatmap (use d3-zoom)
2. Brushing for multi-chart linking
3. Search/filter by case ID
4. Export to Excel with formatting

### Integrate with Backend

Replace mock data with real API:

```typescript
const response = await fetch('/api/simulate', {
  method: 'POST',
  body: JSON.stringify(params),
});
const data = await response.json();
```

---

## 🎓 For Thesis Committee

### Static Version

PDF exports in `thesis/figures/`:
- `fig_4_3_small_multiples.pdf`
- `fig_4_4_heatmap.pdf`
- `fig_4_5_simulator.pdf`

### Interactive Version

Live demo: https://yourdomain.com/thesis-viz

Access code: [provided separately]

### Supplementary Materials

Complete source code: https://github.com/yourusername/thesis-viz

Documentation: See `docs/` folder

---

## ✅ Success Criteria

### Small Multiples
- ✅ Readers understand H2L improvement in 30 seconds
- ✅ Clinical meaning of each metric is clear
- ✅ Statistical significance immediately visible

### Enhanced Heatmap
- ✅ Pattern of which systems work for which problems visible
- ✅ Can distinguish detection errors from ranking errors
- ✅ Drill-down to individual case in 2 clicks

### Parameter Simulator
- ✅ Users understand which parameters truly affect ranking
- ✅ Real-time metric updates work smoothly
- ✅ Can compare conservative vs aggressive modes

---

## 📞 Support

For questions or issues:
1. Check documentation in `docs/` folder
2. Review workflow output in `VISUALIZATION_DESIGN_FINAL.md`
3. Contact thesis advisor

---

**Created**: October 2026  
**Version**: 1.0.0  
**Status**: Production Ready ✅
