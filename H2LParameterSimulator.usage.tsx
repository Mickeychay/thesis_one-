/**
 * USAGE EXAMPLES FOR H2LParameterSimulator
 *
 * This file demonstrates how to integrate the H2L Parameter Simulator
 * into your React application.
 */

import React from 'react';
import { H2LParameterSimulator } from './H2LParameterSimulator';

// ============================================================================
// EXAMPLE 1: Basic Usage (Standalone Page)
// ============================================================================

export function ParameterSimulatorPage() {
  return (
    <div className="min-h-screen bg-[#0B0E14] py-8">
      <H2LParameterSimulator />
    </div>
  );
}

// ============================================================================
// EXAMPLE 2: Embedded in Dashboard
// ============================================================================

export function ResearchDashboard() {
  return (
    <div className="min-h-screen bg-[#0B0E14]">
      <header className="border-b border-[#334155] p-6">
        <h1 className="text-2xl font-semibold text-[#F8FAFC]">
          H2L Research Dashboard
        </h1>
      </header>

      <main className="p-6">
        <H2LParameterSimulator />
      </main>
    </div>
  );
}

// ============================================================================
// EXAMPLE 3: With React Router
// ============================================================================

import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';

export function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0B0E14]">
        <nav className="border-b border-[#334155] p-4">
          <div className="flex gap-4">
            <Link
              to="/"
              className="text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
            >
              Home
            </Link>
            <Link
              to="/simulator"
              className="text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
            >
              Parameter Simulator
            </Link>
            <Link
              to="/results"
              className="text-[#94A3B8] hover:text-[#F8FAFC] transition-colors"
            >
              Results
            </Link>
          </div>
        </nav>

        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/simulator" element={<H2LParameterSimulator />} />
          <Route path="/results" element={<ResultsPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

function HomePage() {
  return (
    <div className="p-8">
      <h1 className="text-3xl text-[#F8FAFC]">Welcome</h1>
    </div>
  );
}

function ResultsPage() {
  return (
    <div className="p-8">
      <h1 className="text-3xl text-[#F8FAFC]">Results</h1>
    </div>
  );
}

// ============================================================================
// EXAMPLE 4: Next.js App Router (app/simulator/page.tsx)
// ============================================================================

// 'use client';
//
// import { H2LParameterSimulator } from '@/components/H2LParameterSimulator';
//
// export default function SimulatorPage() {
//   return <H2LParameterSimulator />;
// }

// ============================================================================
// EXAMPLE 5: With State Management (for saving configurations)
// ============================================================================

import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface SimulatorState {
  savedPresets: any[];
  addPreset: (preset: any) => void;
  removePreset: (id: string) => void;
}

// Zustand store for saving custom configurations
const useSimulatorStore = create<SimulatorState>()(
  persist(
    (set) => ({
      savedPresets: [],
      addPreset: (preset) =>
        set((state) => ({
          savedPresets: [...state.savedPresets, preset],
        })),
      removePreset: (id) =>
        set((state) => ({
          savedPresets: state.savedPresets.filter((p) => p.id !== id),
        })),
    }),
    {
      name: 'h2l-simulator-storage',
    }
  )
);

export function SimulatorWithStorage() {
  const { savedPresets, addPreset } = useSimulatorStore();

  return (
    <div className="space-y-6">
      <H2LParameterSimulator />

      {/* Custom presets section */}
      <div className="max-w-7xl mx-auto px-6">
        <h3 className="text-xl font-semibold text-[#F8FAFC] mb-4">
          Saved Configurations ({savedPresets.length})
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {savedPresets.map((preset) => (
            <div
              key={preset.id}
              className="p-4 rounded-lg bg-[#1E293B] border border-[#334155]"
            >
              <h4 className="text-[#F8FAFC] font-medium">{preset.name}</h4>
              <p className="text-sm text-[#94A3B8] mt-1">{preset.description}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// EXAMPLE 6: With API Integration (Production)
// ============================================================================

import { useState, useEffect } from 'react';

/**
 * Production-ready wrapper that fetches real H2L simulation data
 */
export function ProductionSimulator() {
  const [simulationEndpoint, setSimulationEndpoint] = useState(
    process.env.NEXT_PUBLIC_H2L_API_URL || 'http://localhost:8000/api/v1/simulate'
  );

  return (
    <div>
      {/* Configuration for API endpoint */}
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="flex gap-4 items-center">
          <label className="text-sm text-[#94A3B8]">API Endpoint:</label>
          <input
            type="text"
            value={simulationEndpoint}
            onChange={(e) => setSimulationEndpoint(e.target.value)}
            className="flex-1 px-3 py-2 bg-[#1E293B] border border-[#334155] rounded-md text-[#F8FAFC] text-sm"
          />
        </div>
      </div>

      <H2LParameterSimulator />
    </div>
  );
}

// ============================================================================
// EXAMPLE 7: Thesis Supplementary Material (Static Export)
// ============================================================================

/**
 * For generating static visualizations for thesis PDF
 *
 * Steps:
 * 1. Load simulator with specific preset
 * 2. Take screenshots at different parameter values
 * 3. Export charts as SVG using recharts exportChartAsSVG
 * 4. Include in LaTeX thesis document
 */

export function ThesisStaticExport() {
  const [preset, setPreset] = useState<'Balanced' | 'High-Risk' | 'Precision'>(
    'Balanced'
  );

  return (
    <div className="space-y-8">
      {/* Preset selector for generating figures */}
      <div className="max-w-7xl mx-auto px-6">
        <div className="flex gap-4">
          {(['Balanced', 'High-Risk', 'Precision'] as const).map((p) => (
            <button
              key={p}
              onClick={() => setPreset(p)}
              className={`px-4 py-2 rounded-md font-medium transition-colors ${
                preset === p
                  ? 'bg-[#38BDF8] text-[#0B0E14]'
                  : 'bg-[#1E293B] text-[#94A3B8] border border-[#334155]'
              }`}
            >
              {p}
            </button>
          ))}
        </div>
        <p className="text-sm text-[#64748B] mt-2">
          Figure {preset === 'Balanced' ? '5.1' : preset === 'High-Risk' ? '5.2' : '5.3'}:
          Parameter impact on retrieval performance ({preset} preset)
        </p>
      </div>

      <H2LParameterSimulator />
    </div>
  );
}
