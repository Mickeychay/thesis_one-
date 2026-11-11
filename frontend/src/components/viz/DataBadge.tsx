/**
 * DataBadge - Status badge for categories, severity levels, and tags
 *
 * Features:
 * - Multiple color variants
 * - Size variants (sm, md, lg)
 * - Optional icon support
 * - Clickable variant
 */

import React from 'react';
import { colors } from '../../styles/tokens';

interface DataBadgeProps {
  label: string;
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info' | 'cyan' | 'purple' | 'amber';
  size?: 'sm' | 'md' | 'lg';
  icon?: string;
  onClick?: () => void;
  className?: string;
}

export function DataBadge({
  label,
  variant = 'default',
  size = 'md',
  icon,
  onClick,
  className = '',
}: DataBadgeProps) {
  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm',
    lg: 'px-3 py-1.5 text-base',
  };

  const variantStyles = {
    default: {
      bg: colors.neutral[800],
      text: colors.text.secondary,
      border: colors.neutral[700],
    },
    success: {
      bg: 'rgba(16, 185, 129, 0.1)',
      text: colors.semantic.success,
      border: colors.semantic.success,
    },
    warning: {
      bg: 'rgba(245, 158, 11, 0.1)',
      text: colors.semantic.warning,
      border: colors.semantic.warning,
    },
    error: {
      bg: 'rgba(239, 68, 68, 0.1)',
      text: colors.semantic.error,
      border: colors.semantic.error,
    },
    info: {
      bg: 'rgba(6, 182, 212, 0.1)',
      text: colors.semantic.info,
      border: colors.semantic.info,
    },
    cyan: {
      bg: 'rgba(34, 211, 238, 0.1)',
      text: colors.primary.cyan,
      border: colors.primary.cyan,
    },
    purple: {
      bg: 'rgba(168, 85, 247, 0.1)',
      text: colors.primary.purple,
      border: colors.primary.purple,
    },
    amber: {
      bg: 'rgba(245, 158, 11, 0.1)',
      text: colors.primary.amber,
      border: colors.primary.amber,
    },
  };

  const style = variantStyles[variant];

  return (
    <span
      className={`
        inline-flex items-center gap-1.5 rounded-full font-semibold
        ${sizeClasses[size]}
        ${onClick ? 'cursor-pointer hover:opacity-80' : ''}
        transition-opacity duration-150
        ${className}
      `}
      onClick={onClick}
      style={{
        backgroundColor: style.bg,
        color: style.text,
        border: `1px solid ${style.border}`,
      }}
    >
      {icon && <span className="text-base">{icon}</span>}
      {label}
    </span>
  );
}
