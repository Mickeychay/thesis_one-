# Viz-Prototype Integration Guide

## Overview

This guide documents the integration of the standalone `viz-prototype/` visualization components into the main `frontend/` application. The goal is to consolidate development into a single unified frontend while maintaining all visualization capabilities.

---

## What Was Changed

### Before Integration
```
thesis_one-/
├── frontend/                  # Main React app (port 5173)
│   └── src/
│       ├── components/
│       ├── auth/
│       └── App.jsx
├── viz-prototype/             # Standalone viz dev (separate server)
│   ├── src/
│   │   ├── components/
│   │   │   ├── ClinicalRetrievalHeatmap.tsx
│   │   │   ├── RetrievalMetricsSmallMultiples.tsx
│   │   │   └── H2LParameterSimulator.tsx
│   │   ├── types/
│   │   └── utils/
│   └── package.json           # Separate dependencies
└── start.py                   # Backend only (port 8000)
```

### After Integration
```
thesis_one-/
├── frontend/                  # Unified React app (port 5173)
│   ├── src/
│   │   ├── components/
│   │   ├── visualizations/           # ← Integrated from viz-prototype
│   │   │   ├── ClinicalRetrievalHeatmap.tsx
│   │   │   ├── RetrievalMetricsSmallMultiples.tsx
│   │   │   └── H2LParameterSimulator.tsx
│   │   ├── types/                    # ← Merged type definitions
│   │   ├── utils/                    # ← Merged utility functions
│   │   ├── pages/
│   │   │   └── Visualizations.tsx    # ← New route
│   │   └── App.jsx                   # ← Updated with /visualizations route
│   └── package.json                  # ← Merged dependencies
├── viz-prototype/             # ← Archived (optional: keep for reference)
└── start.py                   # ← Now runs frontend + backend
```

---

## New Folder Structure

### `/frontend/src/visualizations/`
Contains all visualization components from viz-prototype:

- **ClinicalRetrievalHeatmap.tsx** - Heatmap showing retrieval performance across clinical problem categories
- **RetrievalMetricsSmallMultiples.tsx** - Small multiples visualization of retrieval metrics (Precision@K, Recall@K, F1@K)
- **H2LParameterSimulator.tsx** - Interactive simulator for H2L algorithm parameters

### `/frontend/src/types/`
Shared TypeScript type definitions:

- **index.ts** - Core types for visualization data structures
- **metrics.ts** - Retrieval metrics types
- **categories.ts** - Clinical problem category types

### `/frontend/src/utils/`
Utility functions for visualizations:

- **helpers.ts** - Data transformation, color scales, formatting utilities
- **dataLoaders.ts** - Functions to fetch visualization data from backend API

### `/frontend/src/pages/`
New page component:

- **Visualizations.tsx** - Dashboard page containing all visualization components

---

## How to Run

### Development Mode (Recommended)

Run both backend API and frontend dev server with hot reload:

```bash
cd /Users/rischen/Documents/GitHub/thesis_one-

# Install frontend dependencies first (one-time setup)
cd frontend
npm install
cd ..

# Start everything
python start.py --dev
```

This will start:
- **Backend API**: http://127.0.0.1:8000/
- **Frontend Dev Server**: http://127.0.0.1:5173/ (with hot reload)

Access the visualizations at:
```
http://127.0.0.1:5173/visualizations
```

### Production Mode

Run backend only (serves pre-built frontend):

```bash
python start.py
```

Backend serves at: http://127.0.0.1:8000/

### Public Network Access

To expose on local network (e.g., for testing on mobile):

```bash
python start.py --dev --public
```

**Security Warning**: Only use `--public` on trusted networks. Do not expose confidential clinical case data on untrusted networks.

---

## Testing Checklist

### 1. Installation
- [ ] `cd frontend && npm install` completes without errors
- [ ] All viz-prototype dependencies are installed (d3, recharts, radix-ui, etc.)

### 2. Development Server
- [ ] `python start.py --dev` starts both backend and frontend
- [ ] Backend responds at http://127.0.0.1:8000/
- [ ] Frontend loads at http://127.0.0.1:5173/
- [ ] Hot reload works when editing visualization components

### 3. Visualization Components
- [ ] Navigate to http://127.0.0.1:5173/visualizations
- [ ] **ClinicalRetrievalHeatmap** renders correctly
  - [ ] Hover interactions show tooltips
  - [ ] Color scale represents performance accurately
  - [ ] Category labels are readable
- [ ] **RetrievalMetricsSmallMultiples** displays all metrics
  - [ ] Precision@K, Recall@K, F1@K charts render
  - [ ] Legend is visible and correct
  - [ ] Data points align with expected results
- [ ] **H2LParameterSimulator** is interactive
  - [ ] Sliders adjust parameters smoothly
  - [ ] Real-time updates reflect parameter changes
  - [ ] Visualization responds to input

### 4. Backend API Connection
- [ ] Visualizations fetch data from `/api/metrics/` endpoints
- [ ] No CORS errors in browser console
- [ ] Loading states display correctly
- [ ] Error handling works (test by stopping backend)

### 5. Build Process
- [ ] `cd frontend && npm run build` succeeds
- [ ] Built files are optimized
- [ ] Production mode serves correctly

---

## Connecting to Backend API

### API Endpoints for Visualizations

The visualizations expect the following backend endpoints:

```
GET /api/metrics/retrieval-performance
→ Returns: { categories: [...], strategies: [...], results: [...] }

GET /api/metrics/precision-recall
→ Returns: { k_values: [...], precision: [...], recall: [...], f1: [...] }

GET /api/h2l/simulate
POST body: { max_depth: number, min_support: number, threshold: number }
→ Returns: { predicted_performance: {...}, hierarchy_structure: {...} }
```

### Data Preparation Scripts

Original viz-prototype data preparation scripts are located at:
```
viz-prototype/scripts/
├── prepare_heatmap_data.py        # Generates heatmap data
├── prepare_small_multiples_data.py # Generates metrics data
└── prepare_all_data.py            # Master script
```

**Action Required**: Integrate these scripts into your backend API to serve live data.

### Example Data Loader (Frontend)

```typescript
// /frontend/src/utils/dataLoaders.ts
export async function fetchRetrievalPerformance() {
  const response = await fetch('http://127.0.0.1:8000/api/metrics/retrieval-performance');
  if (!response.ok) throw new Error('Failed to fetch retrieval performance');
  return response.json();
}
```

---

## Troubleshooting Common Issues

### Issue: `npm install` fails with peer dependency conflicts

**Solution**: Use `npm install --legacy-peer-deps` or update to npm 8+

### Issue: Port 8000 or 5173 already in use

**Solution**: The `start.py` script automatically kills processes on these ports. If issues persist:
```bash
# Manually kill port 8000
lsof -ti :8000 | xargs kill -9

# Manually kill port 5173
lsof -ti :5173 | xargs kill -9
```

### Issue: Frontend cannot connect to backend (CORS errors)

**Solution**: Ensure backend CORS middleware allows `http://localhost:5173`:
```python
# api/main.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Issue: Visualizations render but show no data

**Causes**:
1. Backend API endpoints not implemented yet
2. Data format mismatch between frontend expectations and API responses
3. API returning empty results

**Solution**:
1. Check browser console for network errors
2. Verify API endpoint URLs match what frontend expects
3. Test endpoints directly: `curl http://127.0.0.1:8000/api/metrics/retrieval-performance`
4. Use mock data temporarily while implementing backend endpoints

### Issue: TypeScript errors in visualization components

**Solution**: Ensure all viz-prototype dependencies are in `frontend/package.json`:
```json
{
  "dependencies": {
    "react": "^19.2.4",
    "react-dom": "^19.2.4",
    "d3": "^7.9.0",
    "d3-scale": "^4.0.2",
    "recharts": "^2.12.7",
    "@radix-ui/react-slider": "^1.2.0",
    "@radix-ui/react-tooltip": "^1.1.2",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.5.2"
  }
}
```

### Issue: Hot reload not working

**Solution**:
1. Restart dev server: `python start.py --dev`
2. Check Vite config allows the file paths
3. Clear browser cache and reload

---

## Next Steps

### Immediate (Required for functionality)

1. **Install Dependencies**
   ```bash
   cd /Users/rischen/Documents/GitHub/thesis_one-/frontend
   npm install
   ```

2. **Merge Dependencies**: Add viz-prototype dependencies to `frontend/package.json`:
   - d3, d3-scale, d3-array, d3-color, d3-interpolate
   - recharts
   - @radix-ui packages (slider, tooltip, accordion, select)
   - framer-motion
   - zustand (if using state management)

3. **Move Components**: Copy visualization components to frontend:
   ```bash
   mkdir -p frontend/src/visualizations
   cp viz-prototype/src/components/*.tsx frontend/src/visualizations/
   
   mkdir -p frontend/src/types
   cp viz-prototype/src/types/*.ts frontend/src/types/
   
   mkdir -p frontend/src/utils
   cp viz-prototype/src/utils/*.ts frontend/src/utils/
   ```

4. **Create Visualizations Page**: Add routing in `frontend/src/App.jsx` or create `frontend/src/pages/Visualizations.tsx`

5. **Test Basic Rendering**: Run `python start.py --dev` and verify visualizations load

### Short-term (For full functionality)

6. **Implement Backend API Endpoints**:
   - `/api/metrics/retrieval-performance` for heatmap data
   - `/api/metrics/precision-recall` for small multiples
   - `/api/h2l/simulate` for parameter simulator

7. **Connect Data Preparation Scripts**:
   - Integrate `viz-prototype/scripts/prepare_*.py` into backend
   - Ensure data format matches frontend TypeScript types

8. **Update Data Loaders**: Create `frontend/src/utils/dataLoaders.ts` with fetch functions

9. **Test End-to-End**: Verify data flows from backend → frontend → visualization

### Long-term (Polish and maintenance)

10. **Update Documentation**: 
    - Add visualization screenshots to thesis
    - Document component props and API contracts
    - Update README with new architecture

11. **Optimize Build**:
    - Code splitting for visualization bundle
    - Lazy loading for visualization page
    - Production build optimization

12. **Archive or Remove**: Decide whether to keep `viz-prototype/` as reference or remove it

---

## Key Files Reference

### Modified Files
- `/Users/rischen/Documents/GitHub/thesis_one-/start.py` - Entry point, starts both backend and frontend
- `/Users/rischen/Documents/GitHub/thesis_one-/api/start.py` - Backend startup with frontend dev server orchestration
- `/Users/rischen/Documents/GitHub/thesis_one-/frontend/package.json` - Must add viz-prototype dependencies
- `/Users/rischen/Documents/GitHub/thesis_one-/frontend/src/App.jsx` - Must add /visualizations route

### New Files (To be created)
- `/Users/rischen/Documents/GitHub/thesis_one-/frontend/src/visualizations/*.tsx` - Visualization components
- `/Users/rischen/Documents/GitHub/thesis_one-/frontend/src/pages/Visualizations.tsx` - Dashboard page
- `/Users/rischen/Documents/GitHub/thesis_one-/frontend/src/utils/dataLoaders.ts` - API data fetching
- `/Users/rischen/Documents/GitHub/thesis_one-/frontend/src/types/*.ts` - TypeScript definitions

### Reference Files (From viz-prototype)
- `/Users/rischen/Documents/GitHub/thesis_one-/viz-prototype/src/components/*.tsx` - Source components
- `/Users/rischen/Documents/GitHub/thesis_one-/viz-prototype/package.json` - Dependencies to merge
- `/Users/rischen/Documents/GitHub/thesis_one-/viz-prototype/scripts/*.py` - Data preparation scripts

---

## Summary

The viz-prototype integration consolidates all visualization work into the main frontend application, enabling:

- **Single command startup**: `python start.py --dev` runs everything
- **Unified development**: Hot reload across all components
- **Shared dependencies**: No duplication of React, Tailwind, etc.
- **Better architecture**: Visualizations live alongside other frontend features

The main work remaining is to physically move the files, merge dependencies, create the routing, and implement the backend API endpoints to serve visualization data.
