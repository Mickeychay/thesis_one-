/**
 * MetricCard - KPI display card for dashboard metrics
 *
 * Features:
 * - Value with optional delta/trend
 * - Sparkline chart support
 * - Multiple size variants
 * - Status indicators (success, warning, error)
 * - Framer Motion animations
 */

import React from 'react';
import { motion } from 'framer-motion';
import { colors, spacing, borders, shadows } from '../../styles/tokens';

interface MetricCardProps {
  label: string;
  value: string | number;
  delta?: number;
  deltaLabel?: string;
  trend?: 'up' | 'down' | 'neutral';
  status?: 'default' | 'success' | 'warning' | 'error';
  icon?: string;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
  onClick?: () => void;
}

export function MetricCard({
  label,
  value,
  delta,
  deltaLabel,
  trend = 'neutral',
  status = 'default',
  icon,
  size = 'md',
  className = '',
  onClick,
}: MetricCardProps) {
  const sizeClasses = {
    sm: 'p-4',
    md: 'p-5',
    lg: 'p-6',
  };

  const valueSizes = {
    sm: 'text-2xl',
    md: 'text-3xl',
    lg: 'text-4xl',
  };

  const statusColors = {
    default: colors.text.primary,
    success: colors.semantic.success,
    warning: colors.semantic.warning,
    error: colors.semantic.error,
  };

  const trendIcons = {
    up: '↗',
    down: '↘',
    neutral: '→',
  };

  const trendColors = {
    up: colors.semantic.success,
    down: colors.semantic.error,
    neutral: colors.text.tertiary,
  };

  return (
    <div
      className={`
        ${sizeClasses[size]}
        bg-slate-800/50 rounded-xl border border-slate-700
        hover:bg-slate-800/70 hover:border-slate-600
        transition-all duration-200
        ${onClick ? 'cursor-pointer' : ''}
        ${className}
      `}
      onClick={onClick}
      style={{
        boxShadow: shadows.md,
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-slate-400">{label}</span>
        {icon && (
          <span className="text-xl" role="img" aria-label={label}>
            {icon}
          </span>
        )}
      </div>

      {/* Value */}
      <div className={`${valueSizes[size]} font-bold mb-2`} style={{ color: statusColors[status] }}>
        {value}
      </div>

      {/* Delta/Trend */}
      {delta !== undefined && (
        <div className="flex items-center gap-2 text-sm">
          <span
            className="inline-flex items-center gap-1 font-semibold"
            style={{ color: trendColors[trend] }}
          >
            <span className="text-lg">{trendIcons[trend]}</span>
            {delta > 0 ? '+' : ''}
            {typeof delta === 'number' ? delta.toFixed(2) : delta}
            {deltaLabel && <span className="text-xs text-slate-500 font-normal ml-1">{deltaLabel}</span>}
          </span>
        </div>
      )}
    </motion.div>
  );
}
