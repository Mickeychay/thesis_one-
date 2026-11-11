import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/**
 * Merge Tailwind CSS classes with proper precedence
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Format number to fixed decimal places
 */
export function formatNumber(value: number, decimals: number = 2): string {
  return value.toFixed(decimals);
}

/**
 * Format percentage
 */
export function formatPercentage(value: number, decimals: number = 1): string {
  return `${(value * 100).toFixed(decimals)}%`;
}

/**
 * Get color based on delta value (diverging scale)
 * @param delta - Change from baseline (-1 to 1)
 * @returns Tailwind color class
 */
export function getDeltaColor(delta: number): string {
  if (delta > 0.05) return 'text-sky-400';
  if (delta < -0.05) return 'text-red-400';
  return 'text-slate-400';
}

/**
 * Get severity badge color
 */
export function getSeverityColor(severity: 2 | 3 | 4 | 5): string {
  const colors = {
    2: 'bg-emerald-500',
    3: 'bg-amber-500',
    4: 'bg-orange-500',
    5: 'bg-red-500',
  };
  return colors[severity];
}

/**
 * Get difficulty color (0-1 scale)
 */
export function getDifficultyColor(difficulty: number): string {
  if (difficulty <= 0.33) return 'bg-emerald-500';
  if (difficulty <= 0.66) return 'bg-orange-400';
  return 'bg-red-500';
}

/**
 * Get detection quality glyph
 */
export function getDetectionGlyph(f1Score: number): '✓' | '⚠' | '✗' {
  if (f1Score >= 0.8) return '✓';
  if (f1Score >= 0.5) return '⚠';
  return '✗';
}

/**
 * Get detection quality color
 */
export function getDetectionGlyphColor(glyph: '✓' | '⚠' | '✗'): string {
  const colors = {
    '✓': 'text-emerald-400',
    '⚠': 'text-amber-400',
    '✗': 'text-red-400',
  };
  return colors[glyph];
}

/**
 * Format p-value to significance stars
 */
export function pValueToStars(pValue: number | null): string {
  if (pValue === null) return '';
  if (pValue < 0.001) return '***';
  if (pValue < 0.01) return '**';
  if (pValue < 0.05) return '*';
  return '';
}

/**
 * Interpolate color in CIELAB space (approximation)
 * For diverging scale: blue → white → red
 */
export function interpolateDivergingColor(value: number): string {
  // value: -0.3 to +0.3 (delta from baseline)
  const normalized = Math.max(-1, Math.min(1, value / 0.3));

  if (normalized < 0) {
    // Blue gradient (improvement)
    const intensity = Math.abs(normalized);
    const r = Math.round(59 + (248 - 59) * (1 - intensity));
    const g = Math.round(130 + (250 - 130) * (1 - intensity));
    const b = Math.round(246 + (252 - 246) * (1 - intensity));
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    // Red gradient (degradation)
    const intensity = normalized;
    const r = Math.round(248 + (239 - 248) * intensity);
    const g = Math.round(250 + (68 - 250) * intensity);
    const b = Math.round(252 + (68 - 252) * intensity);
    return `rgb(${r}, ${g}, ${b})`;
  }
}

/**
 * Debounce function
 */
export function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: ReturnType<typeof setTimeout> | null = null;

  return function executedFunction(...args: Parameters<T>) {
    const later = () => {
      timeout = null;
      func(...args);
    };

    if (timeout !== null) {
      clearTimeout(timeout);
    }
    timeout = setTimeout(later, wait);
  };
}

/**
 * Calculate clinical interpretation for metric value
 */
export function getClinicalInterpretation(
  metric: string,
  value: number
): { band: string; description: string } {
  const interpretations: Record<string, Array<{
    threshold: number;
    band: string;
    description: string;
  }>> = {
    ndcg: [
      { threshold: 0.45, band: 'good', description: 'Good prioritization—first relevant documents consistently in top 5' },
      { threshold: 0.35, band: 'acceptable', description: 'Acceptable prioritization—worker needs 1-2 query refinements' },
      { threshold: 0, band: 'poor', description: 'Poor prioritization—worker needs 3+ query refinements' },
    ],
    map: [
      { threshold: 0.30, band: 'high', description: 'High precision—most top results are on-target' },
      { threshold: 0.20, band: 'usable', description: 'Usable precision—some irrelevant documents in mix' },
      { threshold: 0, band: 'noisy', description: 'Too much noise—worker must sift through many irrelevant docs' },
    ],
    mrr: [
      { threshold: 0.60, band: 'fast', description: 'Fast discovery—first useful document consistently at rank 1-2' },
      { threshold: 0.40, band: 'moderate', description: 'Moderate speed—first useful document within top 2-3' },
      { threshold: 0, band: 'slow', description: 'Slow discovery—first useful document beyond rank 2.5' },
    ],
  };

  const metricInterpretations = interpretations[metric] || [];
  for (const interp of metricInterpretations) {
    if (value >= interp.threshold) {
      return { band: interp.band, description: interp.description };
    }
  }

  return { band: 'unknown', description: 'Unable to interpret' };
}

/**
 * Calculate rank from MRR value
 */
export function mrrToRank(mrr: number): number {
  return mrr > 0 ? 1 / mrr : Infinity;
}

/**
 * Export data to CSV
 */
export function exportToCSV(data: any[], filename: string): void {
  const headers = Object.keys(data[0]);
  const csvContent = [
    headers.join(','),
    ...data.map(row =>
      headers.map(header => {
        const value = row[header];
        if (typeof value === 'string' && value.includes(',')) {
          return `"${value}"`;
        }
        return value;
      }).join(',')
    )
  ].join('\n');

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
}

/**
 * Deep clone object
 */
export function deepClone<T>(obj: T): T {
  return JSON.parse(JSON.stringify(obj));
}
