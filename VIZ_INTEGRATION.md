# Visualization Integration Guide

## Overview

This system serves **3 interactive visualizations** for H2L thesis evaluation through a unified FastAPI backend. The visualizations are built as a separate React/Vite project (`viz-prototype/`) and served alongside the REST API.

## Architecture

```
thesis_one-/
├── start.py              # Main entry point (delegates to api/start.py)
├── api/
│   ├── main.py          # FastAPI app + static file serving
│   └── start.py         # Server orchestration (ports, processes)
├── viz-prototype/       # Visualization source code
│   ├── src/
│   │   ├── App.tsx                           # Main app with view switcher
│   │   └── components/
│   │       ├── RetrievalMetricsSmallMultiples.tsx
│   │       ├── ClinicalRetrievalHeatmap.tsx
│   │       └── H2LParameterSimulator.tsx
│   ├── scripts/
│   │   ├── prepare_heatmap_data.py
│   │   └── prepare_small_multiples_data.py
│   ├── package.json
│   ├── vite.config.ts
│   └── dist/            # Built static files (created by npm run build)
└── frontend/            # Original frontend (separate React app)
    └── dist/
```

### How It Works

1. **FastAPI serves both API and visualizations** on port 8000
2. **In development mode** (`--dev`):
   - Backend API runs on port 8000
   - Frontend dev server runs on port 5173 (hot reload)
   - Visualizations can be built and served statically or run separately
3. **In production mode**:
   - Everything served from port 8000
   - Visualizations served from `viz-prototype/dist/`

## Usage

### Development Mode

Start both backend and frontend with hot reload:

```bash
python start.py --dev
```

Access points:
- **Backend API**: http://localhost:8000/api
- **Frontend UI**: http://localhost:5173/ (hot reload enabled)
- **Visualizations**: Build and access via static serve or run `npm run dev` in viz-prototype

### Production Mode

Start unified server:

```bash
python start.py
```

Access point:
- **Everything**: http://localhost:8000/

### Public Network Access

Expose on local network (WARNING: only on trusted networks):

```bash
python start.py --public
# or
python start.py --dev --public
```

This binds to `0.0.0.0` and shows network IP in startup logs.

## Command Reference

### Server Control

| Command | Mode | Ports | Hot Reload | Use Case |
|---------|------|-------|------------|----------|
| `python start.py` | Production | 8000 | No | Deployment, stable testing |
| `python start.py --dev` | Development | 8000, 5173 | Yes (frontend) | Active development |
| `python start.py --public` | Production | 8000 | No | Demo on local network |
| `python start.py --dev --public` | Development | 8000, 5173 | Yes | Remote development |

### Environment Variables

| Variable | Default | Options | Purpose |
|----------|---------|---------|---------|
| `H2L_MODE` | (none) | `dev` | Alternative to `--dev` flag |
| `H2L_PUBLIC` | (none) | `true` | Alternative to `--public` flag |
| `HOST` | `127.0.0.1` | Any IP | Override bind address |
| `PORT` | `8000` | Any port | Override backend port |
| `H2L_SAFE_START` | `false` | `true`/`false` | Disable runtime features for compatibility |
| `ENABLE_DENSE_RUNTIME` | `true` | `true`/`false` | Enable dense embedding retrieval |
| `USE_RERANK` | `true` | `true`/`false` | Enable reranking module |

Example:
```bash
PORT=9000 H2L_MODE=dev python start.py
```

## Building Visualizations

### Initial Setup

```bash
cd viz-prototype
npm install
```

### Development (Standalone)

Run Vite dev server for visualizations only:

```bash
cd viz-prototype
npm run dev
```

Opens on http://localhost:8000 (configured in vite.config.ts)

### Production Build

Build optimized static files:

```bash
cd viz-prototype
npm run build
```

Output: `viz-prototype/dist/` (ready to serve via FastAPI)

### Verify Build

Preview production build locally:

```bash
cd viz-prototype
npm run preview
```

## Visualization Components

### 1. Small Multiples (Retrieval Metrics)
- **Component**: `RetrievalMetricsSmallMultiples.tsx`
- **Purpose**: Compare 5 retrieval systems across 3 metrics (nDCG@15, MAP@15, MRR)
- **Data**: System scores, confidence intervals, significance markers
- **Interaction**: Drill down by clicking metric/system cells

### 2. Enhanced Heatmap (Case-Level Performance)
- **Component**: `ClinicalRetrievalHeatmap.tsx`
- **Purpose**: Per-case performance matrix with problem detection quality
- **Data**: Case metadata, detected codes, system performance per case
- **Features**: Sortable by multiple attributes, severity/category filters

### 3. H2L Parameter Simulator
- **Component**: `H2LParameterSimulator.tsx`
- **Purpose**: Interactive exploration of H2L parameter effects
- **Data**: Real-time calculation based on user inputs
- **Features**: Alpha, severity entropy, KL penalty, polarity gate adjustments

## Data Preparation

### Generate Visualization Data

Run data preparation scripts:

```bash
cd viz-prototype
npm run prepare-data
```

This executes `scripts/prepare_all_data.py` which:
1. Reads evaluation results from `evaluation_results/`
2. Processes case metadata and system performances
3. Outputs JSON files for each visualization

Individual scripts:
```bash
python viz-prototype/scripts/prepare_heatmap_data.py
python viz-prototype/scripts/prepare_small_multiples_data.py
```

## Integration with FastAPI

### Static File Serving

`api/main.py` serves visualizations via:

```python
from fastapi.staticfiles import StaticFiles
from pathlib import Path

VIZ_DIST = Path(__file__).parent.parent / "viz-prototype" / "dist"

if VIZ_DIST.exists():
    app.mount("/viz", StaticFiles(directory=VIZ_DIST, html=True), name="viz")
```

Access: http://localhost:8000/viz/

### API Endpoints for Data

Add endpoints in `api/main.py` to serve real data:

```python
@app.get("/api/viz/heatmap-data")
async def get_heatmap_data():
    # Load and return processed case data
    pass

@app.get("/api/viz/metrics-data")
async def get_metrics_data():
    # Load and return system comparison data
    pass
```

Update React components to fetch from these endpoints instead of using sample data.

## Testing Checklist

### Backend
- [ ] `python start.py` starts without errors
- [ ] API responds at http://localhost:8000/api/health (if health check exists)
- [ ] Port 8000 is accessible
- [ ] Models load into RAM (check startup logs: "Loading models into RAM...")
- [ ] H2L detector initializes successfully

### Frontend (Dev Mode)
- [ ] `python start.py --dev` starts both servers
- [ ] Frontend accessible at http://localhost:5173/
- [ ] Hot reload works (edit a file, see changes without refresh)
- [ ] No CORS errors in browser console
- [ ] API calls from frontend succeed

### Visualizations
- [ ] Build completes: `cd viz-prototype && npm run build`
- [ ] Static files exist in `viz-prototype/dist/`
- [ ] Visualizations load at http://localhost:8000/viz/
- [ ] All 3 components render correctly:
  - [ ] Small Multiples
  - [ ] Heatmap
  - [ ] Parameter Simulator
- [ ] Interactive features work (hover, click, filters)
- [ ] Data loads correctly (check browser console for errors)

### Data Pipeline
- [ ] Data preparation scripts run: `cd viz-prototype && npm run prepare-data`
- [ ] JSON output files created
- [ ] Data connects to visualization components
- [ ] Real evaluation results display correctly

## Troubleshooting

### Port Already in Use

**Symptom**: `Address already in use` error on startup

**Solution**: The startup script automatically kills processes on ports 8000 and 5173. If this fails:

```bash
# Manual cleanup
lsof -ti :8000 | xargs kill -9
lsof -ti :5173 | xargs kill -9
```

### Frontend Build Fails

**Symptom**: `npm run build` errors in viz-prototype

**Solution**:
1. Delete node_modules and reinstall:
   ```bash
   cd viz-prototype
   rm -rf node_modules package-lock.json
   npm install
   ```
2. Check TypeScript errors: `npm run build` shows compilation issues
3. Verify all dependencies installed correctly

### Models Won't Load

**Symptom**: "Loading models into RAM" hangs or fails

**Solution**:
1. Check available RAM (H2L needs 2-4 GB free)
2. Disable features for testing:
   ```bash
   H2L_SAFE_START=true ENABLE_DENSE_RUNTIME=false python start.py
   ```
3. See memory notes: `.claude/projects/-Users-rischen-Documents-GitHub-thesis-one-/memory/ollama-latency-depends-on-free-ram.md`

### Visualizations Don't Load

**Symptom**: http://localhost:8000/viz/ shows 404

**Solution**:
1. Build visualizations first:
   ```bash
   cd viz-prototype
   npm run build
   ```
2. Verify dist exists: `ls viz-prototype/dist/`
3. Restart server: `python start.py`

### Data Not Showing in Visualizations

**Symptom**: Visualizations show sample data only

**Solution**:
1. Run data preparation: `cd viz-prototype && npm run prepare-data`
2. Check data files exist in expected locations
3. Update component imports to use real data instead of sample data
4. Or: implement API endpoints and update components to fetch dynamically

### CORS Errors (Dev Mode)

**Symptom**: Browser console shows CORS policy errors

**Solution**: `api/main.py` should have CORS middleware enabled:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Frontend dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Project Structure Details

### Key Files

| File | Purpose |
|------|---------|
| `start.py` | Entry point, delegates to `api/start.py` |
| `api/start.py` | Server orchestration, port management, process spawning |
| `api/main.py` | FastAPI app, routes, static file serving (large file, 279KB+) |
| `viz-prototype/src/App.tsx` | Main visualization app with view switcher |
| `viz-prototype/vite.config.ts` | Vite build configuration |
| `viz-prototype/package.json` | Dependencies and scripts |

### Tech Stack

**Backend**:
- FastAPI (REST API)
- Uvicorn (ASGI server)
- H2L detector (custom retrieval system)

**Frontend** (original):
- React
- Vite
- Port 5173 in dev mode

**Visualizations** (viz-prototype):
- React 18
- TypeScript
- D3.js (scales, colors, interpolation)
- Recharts (charts)
- Radix UI (components)
- Tailwind CSS (styling)
- Framer Motion (animations)

## Next Steps

### 1. Connect Real Data

Replace sample data in `App.tsx` with API calls:

```typescript
// Instead of:
const sampleHeatmapData = { ... };

// Use:
const [heatmapData, setHeatmapData] = useState(null);
useEffect(() => {
  fetch('http://localhost:8000/api/viz/heatmap-data')
    .then(res => res.json())
    .then(setHeatmapData);
}, []);
```

### 2. Add API Endpoints

Create data endpoints in `api/main.py`:
- `/api/viz/heatmap-data` - Case-level performance matrix
- `/api/viz/metrics-data` - System comparison metrics
- `/api/viz/simulator-presets` - H2L parameter presets

### 3. Automate Build on Deploy

Add build step to deployment script:

```bash
cd viz-prototype
npm ci  # Clean install
npm run build
cd ..
python start.py
```

### 4. Export Static Visualizations

For thesis figures:

```bash
cd viz-prototype
npm run export-svg
```

Generates publication-ready SVG files from visualizations.

## Performance Notes

### Startup Time
- **Cold start**: 1-2 minutes (models load into RAM)
- **Warm start**: 10-20 seconds (models already cached)
- See: `.claude/projects/-Users-rischen-Documents-GitHub-thesis-one-/memory/ollama-latency-depends-on-free-ram.md`

### Memory Requirements
- **Minimum**: 4 GB free RAM
- **Recommended**: 8 GB+ for smooth operation
- **Low memory mode**: Set `H2L_SAFE_START=true` to disable dense retrieval

### Network Performance
- **Localhost only** (`127.0.0.1`): Fast, secure for confidential data
- **Public network** (`0.0.0.0`): Accessible on LAN, use only on trusted networks

## Security Considerations

### Confidential Clinical Data

This system processes confidential clinical case narratives. Security controls:

1. **Default to localhost**: Binds to `127.0.0.1` unless `--public` specified
2. **Warning on public mode**: Startup logs show security notice
3. **No external services**: All processing happens locally
4. **No logging of case content**: API logs exclude case narratives

### Safe Deployment

For untrusted networks:
- DO NOT use `--public` flag
- DO NOT bind to `0.0.0.0`
- DO NOT expose port 8000 to internet
- Use SSH tunnel for remote access: `ssh -L 8000:localhost:8000 user@host`

## References

- H2L Retrieval System: `h2l/retriever.py`
- Problem Categories: `h2l/problem_categories.py`
- Evaluation Results: `evaluation_results/` directory
- Memory Notes: `.claude/projects/-Users-rischen-Documents-GitHub-thesis-one-/memory/`
- Frontend Integration: `frontend/` directory

---

**Last Updated**: 2026-10-07
**System Version**: H2L Thesis v3.8
**Visualization Version**: 1.0.0
