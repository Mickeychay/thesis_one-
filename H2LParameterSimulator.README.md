# H2L Parameter Simulator

A production-ready React component for real-time simulation of Hierarchical-to-Linear (H2L) retrieval behavior across parameter configurations.

## 🎯 Overview

This interactive tool allows researchers and clinicians to:
- **Explore** how H2L retrieval parameters affect ranking behavior
- **Compare** 5 clinical presets (Balanced, High-Risk, Precision, Research, Conservative)
- **Visualize** performance metrics in real-time
- **Understand** which parameters actually change ranking vs. display-only constants

## 🚀 Features

### Active Parameters (Affect Ranking)
- **Semantic Matching** — `MATCHING_MODE`, `MARGIN_M`, `MARGIN_TAU`
- **Boost Strength** — `ALPHA`, `ADAPTIVE_ALPHA_ENABLE`
- **Detection & Negation** — `DETECTION_THRESHOLD`, `NEG_LAMBDA`

### Real-time Feedback
- Performance metrics (Precision, Recall, F1)
- Document preview with problem contributions
- Performance evolution chart
- Problem distribution visualization

### Clinical Presets
1. **Balanced** — General-purpose clinical decision support
2. **High-Risk** — Maximize recall for critical conditions
3. **Precision** — Minimize false positives
4. **Research** — Maximum sensitivity for discovery
5. **Conservative** — High confidence, low noise

## 📦 Installation

### Dependencies

```bash
npm install react recharts lucide-react
```

### shadcn/ui Components

```bash
npx shadcn-ui@latest add button card slider tabs badge alert
```

### File Structure

```
your-project/
├── components/
│   ├── ui/           # shadcn/ui components
│   └── H2LParameterSimulator.tsx
├── H2LParameterSimulator.usage.tsx  # Usage examples
└── H2LParameterSimulator.README.md  # This file
```

## 🎨 Tech Stack

- **React** 18+ with TypeScript
- **shadcn/ui** (Radix UI primitives)
- **Tailwind CSS** for styling
- **Recharts** for data visualization
- **Lucide React** for icons

## 💻 Usage

### Basic Usage

```tsx
import { H2LParameterSimulator } from './H2LParameterSimulator';

export function App() {
  return (
    <div className="min-h-screen bg-[#0B0E14] py-8">
      <H2LParameterSimulator />
    </div>
  );
}
```

### With React Router

```tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { H2LParameterSimulator } from './H2LParameterSimulator';

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/simulator" element={<H2LParameterSimulator />} />
      </Routes>
    </BrowserRouter>
  );
}
```

### Next.js App Router

```tsx
// app/simulator/page.tsx
'use client';

import { H2LParameterSimulator } from '@/components/H2LParameterSimulator';

export default function SimulatorPage() {
  return <H2LParameterSimulator />;
}
```

See `H2LParameterSimulator.usage.tsx` for more examples including:
- State management with Zustand
- API integration
- Static export for thesis figures

## ⚙️ Configuration

### Tailwind CSS Setup

Ensure your `tailwind.config.js` includes the color palette:

```js
module.exports = {
  theme: {
    extend: {
      colors: {
        slate: {
          50: '#F8FAFC',
          400: '#94A3B8',
          500: '#64748B',
          600: '#475569',
          700: '#334155',
          800: '#1E293B',
          900: '#0F172A',
          950: '#0B0E14',
        },
        sky: {
          400: '#38BDF8',
        },
        cyan: {
          400: '#22D3EE',
        },
        teal: {
          400: '#4FD1C5',
        },
        orange: {
          500: '#F97316',
        },
        amber: {
          500: '#F59E0B',
        },
      },
    },
  },
};
```

### shadcn/ui Configuration

If not already set up:

```bash
npx shadcn-ui@latest init
```

Choose:
- Style: **Default**
- Base color: **Slate**
- CSS variables: **Yes**

## 🔧 Customization

### Replace Mock Simulation

The component currently uses `simulateRetrieval()` with mock data. For production:

```tsx
// Replace in H2LParameterSimulator.tsx
async function simulateRetrieval(params: H2LParameters) {
  const response = await fetch('/api/v1/h2l/simulate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  
  const data = await response.json();
  return {
    metrics: data.metrics,
    documents: data.documents,
    timeSeriesData: data.timeSeries,
  };
}
```

### Add Custom Presets

```tsx
const MY_CUSTOM_PRESET: ClinicalPreset = {
  name: 'Pediatric',
  description: 'Optimized for pediatric cases',
  useCase: 'Pediatric emergency, age <18',
  params: {
    matchingMode: 'hybrid',
    marginM: 1.4,
    marginTau: 0.38,
    alpha: 1.1,
    adaptiveAlphaEnable: true,
    negLambda: 0.6,
    detectionThreshold: 0.35,
    bayesianPrior: 0.5,
    idfWeight: 1.0,
    polarityGateMin: 0.1,
  },
};

// Add to CLINICAL_PRESETS array
```

### Customize Colors

All colors follow the design system:
- **Background**: `#0B0E14`, `#0F172A`, `#1E293B`
- **Text**: `#F8FAFC`, `#CBD5E1`, `#94A3B8`, `#64748B`
- **Accent**: `#38BDF8` (sky), `#22D3EE` (cyan), `#4FD1C5` (teal)
- **Action**: `#F97316` (orange), `#F59E0B` (amber)

## ⚠️ Important Notes

### Parameter Classification

**Active Parameters** (change ranking):
- `MATCHING_MODE`, `MARGIN_M`, `MARGIN_TAU`
- `ALPHA`, `ADAPTIVE_ALPHA_ENABLE`
- `NEG_LAMBDA`, `DETECTION_THRESHOLD`

**Display-Only Parameters** (per-problem constants, do NOT change ranking):
- `P(p)` — Bayesian prior
- `IDF` — term frequency weighting
- `POLARITY_GATES` — polarity threshold

These are shown in a separate tab with warnings because changing them shifts all document scores equally without affecting relative ranking.

**Non-Functional Parameters** (removed from UI):
- `IDF_CORPUS_SIZE` — declared but never read
- `EPSILON` — unused in code
- `L1_WEIGHT_BETA` — legacy parameter

## 📊 For Thesis Integration

### Static Figures

1. Load the simulator with a specific preset
2. Adjust parameters to demonstrate effects
3. Take screenshots or export charts as SVG
4. Include in LaTeX:

```latex
\begin{figure}[h]
  \centering
  \includegraphics[width=\textwidth]{figures/h2l-simulator-balanced.png}
  \caption{H2L Parameter Simulator showing Balanced preset performance metrics}
  \label{fig:h2l-sim-balanced}
\end{figure}
```

### Interactive Supplement

Deploy as a standalone web app for thesis supplementary materials:

```bash
npm run build
# Upload dist/ to GitHub Pages or similar
```

## 🔍 Validation

The component includes:
- ✅ TypeScript type safety
- ✅ Real-time parameter validation
- ✅ Clear warnings for non-functional parameters
- ✅ Accessibility (ARIA labels, keyboard navigation)
- ✅ Responsive design (mobile, tablet, desktop)

## 🐛 Troubleshooting

### Sliders not working
Ensure shadcn/ui Slider component is properly installed:
```bash
npx shadcn-ui@latest add slider
```

### Charts not rendering
Check Recharts installation:
```bash
npm install recharts
```

### Colors not matching
Verify Tailwind config includes the slate color palette and CSS variables are enabled.

### Icons missing
Install Lucide React:
```bash
npm install lucide-react
```

## 📝 License

Part of the H2L retrieval system thesis project.

## 👤 Author

Created as part of medical informatics research on hierarchical clinical case retrieval.

## 🤝 Contributing

For bug reports or feature requests, please contact the research team.

---

**Last Updated**: October 2026  
**Version**: 1.0.0  
**Component**: H2LParameterSimulator.tsx
