# H2L Parameter Simulator — Implementation Guide

Complete step-by-step guide for integrating the H2L Parameter Simulator into your project.

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation Steps](#installation-steps)
3. [Component Integration](#component-integration)
4. [Connecting to Real H2L API](#connecting-to-real-h2l-api)
5. [Deployment Options](#deployment-options)
6. [Thesis Integration](#thesis-integration)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

**Required:**
- Node.js 18+ and npm/yarn/pnpm
- React 18+
- TypeScript (recommended)

**Knowledge:**
- Basic React hooks
- Tailwind CSS
- REST API integration

---

## Installation Steps

### Step 1: Create New React Project (if starting fresh)

```bash
# Using Vite (recommended)
npm create vite@latest h2l-simulator -- --template react-ts
cd h2l-simulator
npm install
```

### Step 2: Install Dependencies

```bash
# Core dependencies
npm install recharts lucide-react

# Class utilities for Tailwind
npm install clsx tailwind-merge class-variance-authority

# Tailwind CSS
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

### Step 3: Set Up shadcn/ui

```bash
npx shadcn-ui@latest init
```

**Configuration prompts:**
- Style: `Default`
- Base color: `Slate`
- CSS variables: `Yes`

**Install required components:**

```bash
npx shadcn-ui@latest add button
npx shadcn-ui@latest add card
npx shadcn-ui@latest add slider
npx shadcn-ui@latest add tabs
npx shadcn-ui@latest add badge
npx shadcn-ui@latest add alert
```

### Step 4: Configure Tailwind CSS

Update `tailwind.config.js`:

```js
/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    './pages/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './app/**/*.{ts,tsx}',
    './src/**/*.{ts,tsx}',
  ],
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      colors: {
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      keyframes: {
        "accordion-down": {
          from: { height: 0 },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: 0 },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
}
```

### Step 5: Update Global CSS

Update `src/index.css`:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root {
    --background: 222.2 84% 4.9%;
    --foreground: 210 40% 98%;
    --card: 222.2 47.4% 11.2%;
    --card-foreground: 210 40% 98%;
    --popover: 222.2 47.4% 11.2%;
    --popover-foreground: 210 40% 98%;
    --primary: 198.6 93.2% 59.6%;
    --primary-foreground: 222.2 84% 4.9%;
    --secondary: 217.2 32.6% 17.5%;
    --secondary-foreground: 210 40% 98%;
    --muted: 217.2 32.6% 17.5%;
    --muted-foreground: 215 16.3% 56.9%;
    --accent: 217.2 32.6% 17.5%;
    --accent-foreground: 210 40% 98%;
    --destructive: 0 62.8% 30.6%;
    --destructive-foreground: 210 40% 98%;
    --border: 217.2 32.6% 17.5%;
    --input: 217.2 32.6% 17.5%;
    --ring: 198.6 93.2% 59.6%;
    --radius: 0.5rem;
  }
}

@layer base {
  * {
    @apply border-border;
  }
  body {
    @apply bg-background text-foreground;
  }
}
```

### Step 6: Copy Component Files

Copy these files to your project:

```bash
# Main component
cp H2LParameterSimulator.tsx src/components/

# Usage examples (optional)
cp H2LParameterSimulator.usage.tsx src/components/

# README
cp H2LParameterSimulator.README.md docs/
```

---

## Component Integration

### Basic Integration

**`src/App.tsx`:**

```tsx
import { H2LParameterSimulator } from './components/H2LParameterSimulator';

function App() {
  return (
    <div className="min-h-screen bg-[#0B0E14] py-8">
      <H2LParameterSimulator />
    </div>
  );
}

export default App;
```

### With React Router

```tsx
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import { H2LParameterSimulator } from './components/H2LParameterSimulator';

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0B0E14]">
        <nav className="border-b border-[#334155]">
          <div className="max-w-7xl mx-auto px-6 py-4">
            <div className="flex gap-6">
              <Link to="/" className="text-[#F8FAFC] hover:text-[#38BDF8]">
                Home
              </Link>
              <Link to="/simulator" className="text-[#F8FAFC] hover:text-[#38BDF8]">
                Simulator
              </Link>
            </div>
          </div>
        </nav>

        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/simulator" element={<H2LParameterSimulator />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
```

---

## Connecting to Real H2L API

### Step 1: Create API Client

**`src/lib/h2l-api.ts`:**

```typescript
import type { H2LParameters, SimulationMetrics, DocumentPreview } from '../components/H2LParameterSimulator';

const API_BASE_URL = import.meta.env.VITE_H2L_API_URL || 'http://localhost:8000/api/v1';

export interface SimulationResponse {
  metrics: SimulationMetrics;
  documents: DocumentPreview[];
  timeSeriesData: {
    iteration: number;
    precision: number;
    recall: number;
    f1: number;
  }[];
}

export async function simulateRetrieval(
  params: H2LParameters
): Promise<SimulationResponse> {
  const response = await fetch(`${API_BASE_URL}/h2l/simulate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      matching_mode: params.matchingMode,
      margin_m: params.marginM,
      margin_tau: params.marginTau,
      alpha: params.alpha,
      adaptive_alpha_enable: params.adaptiveAlphaEnable,
      neg_lambda: params.negLambda,
      detection_threshold: params.detectionThreshold,
    }),
  });

  if (!response.ok) {
    throw new Error(`H2L API error: ${response.statusText}`);
  }

  const data = await response.json();
  
  return {
    metrics: {
      precision: data.precision,
      recall: data.recall,
      f1: data.f1,
      avgConfidence: data.avg_confidence,
      detectedProblems: data.detected_problems,
      falsePositives: data.false_positives,
    },
    documents: data.documents.map((doc: any) => ({
      id: doc.id,
      title: doc.title,
      score: doc.score,
      problems: doc.problems.map((p: any) => ({
        code: p.code,
        contribution: p.contribution,
      })),
    })),
    timeSeriesData: data.time_series || [],
  };
}
```

### Step 2: Update Component

Replace the mock `simulateRetrieval` function in `H2LParameterSimulator.tsx`:

```typescript
import { simulateRetrieval as apiSimulateRetrieval } from '@/lib/h2l-api';

// Inside the component, replace useMemo:
const simulation = useMemo(() => {
  const [result, setResult] = useState<SimulationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    
    async function fetchSimulation() {
      setLoading(true);
      setError(null);
      
      try {
        const data = await apiSimulateRetrieval(params);
        if (!cancelled) {
          setResult(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Unknown error');
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    fetchSimulation();

    return () => {
      cancelled = true;
    };
  }, [params]);

  return { result, loading, error };
}, [params]);
```

### Step 3: Environment Variables

**`.env`:**

```bash
VITE_H2L_API_URL=http://localhost:8000/api/v1
```

**`.env.production`:**

```bash
VITE_H2L_API_URL=https://your-production-api.com/api/v1
```

---

## Deployment Options

### Option 1: Static Hosting (GitHub Pages, Netlify, Vercel)

```bash
# Build for production
npm run build

# Deploy dist/ folder to your hosting provider
```

**GitHub Pages:**

```bash
npm install -D gh-pages

# Add to package.json scripts:
# "deploy": "gh-pages -d dist"

npm run deploy
```

### Option 2: Docker Container

**`Dockerfile`:**

```dockerfile
FROM node:18-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**`nginx.conf`:**

```nginx
events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    server {
        listen 80;
        root /usr/share/nginx/html;
        index index.html;

        location / {
            try_files $uri $uri/ /index.html;
        }
    }
}
```

Build and run:

```bash
docker build -t h2l-simulator .
docker run -p 8080:80 h2l-simulator
```

### Option 3: Embedded in Existing App

If you have an existing Flask/FastAPI backend:

**Flask:**

```python
from flask import Flask, send_from_directory

app = Flask(__name__, static_folder='dist')

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    else:
        return send_from_directory(app.static_folder, 'index.html')
```

---

## Thesis Integration

### For Static Figures (PDF Thesis)

**Step 1: Generate Screenshots**

```bash
# Run the app
npm run dev

# Use browser screenshot tools or Playwright:
npx playwright screenshot \
  http://localhost:5173/simulator \
  figures/h2l-simulator-balanced.png \
  --viewport-size 1920,1080
```

**Step 2: Export Charts as SVG**

Add export function to component:

```tsx
import { useRef } from 'react';

// Inside component:
const chartRef = useRef<any>(null);

const exportChartAsSVG = () => {
  if (chartRef.current) {
    const svg = chartRef.current.container.querySelector('svg');
    const serializer = new XMLSerializer();
    const svgString = serializer.serializeToString(svg);
    
    const blob = new Blob([svgString], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = 'h2l-performance-chart.svg';
    link.click();
  }
};

// Add to LineChart:
<LineChart ref={chartRef} data={simulation.timeSeriesData}>
```

**Step 3: Include in LaTeX**

```latex
\begin{figure}[ht]
  \centering
  \includegraphics[width=0.95\textwidth]{figures/h2l-simulator-balanced.png}
  \caption{
    H2L Parameter Simulator interface showing the Balanced clinical preset.
    Real-time performance metrics (precision, recall, F1) update as parameters
    are adjusted, with document rankings and problem contribution breakdowns.
  }
  \label{fig:h2l-simulator}
\end{figure}
```

### For Interactive Supplement

**Step 1: Build and Deploy**

```bash
npm run build
# Upload dist/ to supplementary materials server
```

**Step 2: Reference in Thesis**

```latex
Interactive parameter exploration tools are available in the online 
supplementary materials: \url{https://your-university.edu/thesis/supplements/h2l-simulator}
```

---

## Troubleshooting

### Common Issues

**1. Sliders not responding**

```bash
# Reinstall slider component
npx shadcn-ui@latest add slider --overwrite
```

**2. Charts not rendering**

```bash
# Check Recharts version
npm list recharts

# Update if needed
npm install recharts@latest
```

**3. TypeScript errors on imports**

Add to `tsconfig.json`:

```json
{
  "compilerOptions": {
    "paths": {
      "@/*": ["./src/*"]
    }
  }
}
```

**4. Tailwind classes not applying**

Ensure `content` in `tailwind.config.js` includes component path:

```js
content: [
  './src/**/*.{js,jsx,ts,tsx}',
  './components/**/*.{js,jsx,ts,tsx}',
],
```

**5. API CORS errors**

Add CORS headers to your backend:

```python
# Flask-CORS
from flask_cors import CORS
CORS(app, origins=['http://localhost:5173'])

# FastAPI
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Performance Optimization

### Code Splitting

```tsx
import { lazy, Suspense } from 'react';

const H2LParameterSimulator = lazy(() => 
  import('./components/H2LParameterSimulator').then(m => ({ 
    default: m.H2LParameterSimulator 
  }))
);

function App() {
  return (
    <Suspense fallback={<div>Loading simulator...</div>}>
      <H2LParameterSimulator />
    </Suspense>
  );
}
```

### Debounce Parameter Updates

```tsx
import { useMemo, useCallback } from 'react';
import debounce from 'lodash/debounce';

const debouncedUpdateParam = useCallback(
  debounce((key, value) => {
    setParams(prev => ({ ...prev, [key]: value }));
  }, 300),
  []
);
```

---

## Next Steps

1. ✅ Install dependencies
2. ✅ Set up shadcn/ui
3. ✅ Copy component files
4. ✅ Test with mock data
5. ⬜ Connect to real H2L API
6. ⬜ Deploy to hosting
7. ⬜ Generate thesis figures
8. ⬜ Add to supplementary materials

---

**Questions?** See `H2LParameterSimulator.README.md` or contact the research team.
