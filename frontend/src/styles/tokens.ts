/**
 * Design Tokens for H2L Visualization Dashboard
 * Inspired by: Dovetail, Statsig, Ghost (Inspo references)
 *
 * Professional data visualization aesthetic:
 * - Deep backgrounds for reduced eye strain
 * - High-contrast data colors for clarity
 * - Consistent spacing and typography scale
 */

// ============================================================================
// COLOR PALETTE
// ============================================================================

export const colors = {
  // Primary data visualization colors (8 distinct hues for charts)
  primary: {
    cyan: '#22D3EE',      // Main accent, bright and technical
    sky: '#38BDF8',       // Secondary accent
    blue: '#3B82F6',      // Cool blue for data
    indigo: '#6366F1',    // Deep accent
    purple: '#A855F7',    // Highlight color
    fuchsia: '#D946EF',   // Vibrant accent
    rose: '#F43F5E',      // Alert/negative
    amber: '#F59E0B',     // Warning/attention
  },

  // Semantic colors
  semantic: {
    success: '#10B981',   // Green for positive metrics
    warning: '#F59E0B',   // Orange for warnings
    error: '#EF4444',     // Red for errors/critical
    info: '#06B6D4',      // Cyan for information
  },

  // Neutral grays (10 shades for backgrounds, text, borders)
  neutral: {
    50: '#F8FAFC',
    100: '#F1F5F9',
    200: '#E2E8F0',
    300: '#CBD5E1',
    400: '#94A3B8',
    500: '#64748B',
    600: '#475569',
    700: '#334155',
    800: '#1E293B',
    900: '#0F172A',
    950: '#020617',
  },

  // Background colors (dark theme)
  background: {
    base: '#0F172A',      // Main background (neutral-900)
    elevated: '#1E293B',  // Card backgrounds (neutral-800)
    overlay: '#334155',   // Overlay/modal backgrounds (neutral-700)
    subtle: '#0B1120',    // Deeper than base
  },

  // Text colors
  text: {
    primary: '#F8FAFC',   // High emphasis text
    secondary: '#CBD5E1', // Medium emphasis
    tertiary: '#94A3B8',  // Low emphasis
    disabled: '#64748B',  // Disabled state
    inverse: '#0F172A',   // Text on light backgrounds
  },

  // Interactive states
  interactive: {
    hover: {
      cyan: '#67E8F9',
      background: 'rgba(34, 211, 238, 0.1)',
    },
    active: {
      cyan: '#06B6D4',
      background: 'rgba(34, 211, 238, 0.2)',
    },
    focus: {
      ring: '#22D3EE',
      background: 'rgba(34, 211, 238, 0.1)',
    },
  },
};

// ============================================================================
// TYPOGRAPHY
// ============================================================================

export const typography = {
  // Font families
  families: {
    sans: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    mono: '"JetBrains Mono", "Fira Code", Menlo, Monaco, "Courier New", monospace',
    display: 'Inter Display, Inter, sans-serif',
  },

  // Font size scale (rem)
  sizes: {
    xs: '0.75rem',      // 12px
    sm: '0.875rem',     // 14px
    base: '1rem',       // 16px
    lg: '1.125rem',     // 18px
    xl: '1.25rem',      // 20px
    '2xl': '1.5rem',    // 24px
    '3xl': '1.875rem',  // 30px
    '4xl': '2.25rem',   // 36px
    '5xl': '3rem',      // 48px
    '6xl': '3.75rem',   // 60px
  },

  // Font weights
  weights: {
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    extrabold: 800,
  },

  // Line heights
  lineHeights: {
    none: 1,
    tight: 1.25,
    snug: 1.375,
    normal: 1.5,
    relaxed: 1.625,
    loose: 2,
  },

  // Letter spacing
  letterSpacing: {
    tighter: '-0.05em',
    tight: '-0.025em',
    normal: '0',
    wide: '0.025em',
    wider: '0.05em',
    widest: '0.1em',
  },
};

// ============================================================================
// SPACING SCALE
// ============================================================================

export const spacing = {
  // Base unit: 4px
  base: 4,

  // Scale (px)
  scale: {
    0: 0,
    1: 4,      // 0.25rem
    2: 8,      // 0.5rem
    3: 12,     // 0.75rem
    4: 16,     // 1rem
    5: 20,     // 1.25rem
    6: 24,     // 1.5rem
    8: 32,     // 2rem
    10: 40,    // 2.5rem
    12: 48,    // 3rem
    16: 64,    // 4rem
    20: 80,    // 5rem
    24: 96,    // 6rem
    32: 128,   // 8rem
  },

  // Layout patterns
  layout: {
    containerMaxWidth: 1400,   // Max width for content
    sidebarWidth: 280,         // Sidebar width
    headerHeight: 64,          // Header height
    gutter: 24,                // Grid gutter
    section: 80,               // Between sections
  },
};

// ============================================================================
// SHADOWS (Elevation system)
// ============================================================================

export const shadows = {
  none: 'none',
  sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
  base: '0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)',
  md: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
  lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
  xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)',
  '2xl': '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
  inner: 'inset 0 2px 4px 0 rgba(0, 0, 0, 0.06)',

  // Glow effects for data visualization
  glow: {
    cyan: '0 0 20px rgba(34, 211, 238, 0.4)',
    blue: '0 0 20px rgba(59, 130, 246, 0.4)',
    purple: '0 0 20px rgba(168, 85, 247, 0.4)',
  },
};

// ============================================================================
// BORDERS
// ============================================================================

export const borders = {
  // Border radius
  radius: {
    none: 0,
    sm: 4,
    base: 8,
    md: 12,
    lg: 16,
    xl: 24,
    full: 9999,
  },

  // Border widths
  widths: {
    0: 0,
    1: 1,
    2: 2,
    4: 4,
    8: 8,
  },

  // Common border styles
  styles: {
    default: `1px solid ${colors.neutral[700]}`,
    subtle: `1px solid ${colors.neutral[800]}`,
    focus: `2px solid ${colors.interactive.focus.ring}`,
  },
};

// ============================================================================
// ANIMATIONS
// ============================================================================

export const animations = {
  // Duration scale (ms)
  durations: {
    instant: 0,
    fast: 150,
    base: 200,
    slow: 300,
    slower: 500,
  },

  // Easing functions
  easings: {
    linear: 'linear',
    easeIn: 'cubic-bezier(0.4, 0, 1, 1)',
    easeOut: 'cubic-bezier(0, 0, 0.2, 1)',
    easeInOut: 'cubic-bezier(0.4, 0, 0.2, 1)',
    spring: 'cubic-bezier(0.68, -0.55, 0.265, 1.55)',
  },

  // Keyframes
  keyframes: {
    fadeIn: {
      from: { opacity: 0 },
      to: { opacity: 1 },
    },
    slideUp: {
      from: { transform: 'translateY(10px)', opacity: 0 },
      to: { transform: 'translateY(0)', opacity: 1 },
    },
    pulse: {
      '0%, 100%': { opacity: 1 },
      '50%': { opacity: 0.5 },
    },
  },
};

// ============================================================================
// CHART THEME
// ============================================================================

export const chartTheme = {
  // Colors for categorical data (8 colors)
  categorical: [
    colors.primary.cyan,
    colors.primary.amber,
    colors.primary.blue,
    colors.primary.purple,
    colors.semantic.success,
    colors.primary.rose,
    colors.primary.indigo,
    colors.primary.fuchsia,
  ],

  // Sequential color scales (light to dark)
  sequential: {
    blue: ['#DBEAFE', '#93C5FD', '#3B82F6', '#1E40AF', '#1E3A8A'],
    cyan: ['#CFFAFE', '#67E8F9', '#22D3EE', '#0891B2', '#164E63'],
    purple: ['#F3E8FF', '#D8B4FE', '#A855F7', '#7E22CE', '#581C87'],
  },

  // Diverging color scale (negative to positive)
  diverging: ['#EF4444', '#FB923C', '#F8FAFC', '#67E8F9', '#22D3EE'],

  // Chart styling
  grid: {
    stroke: colors.neutral[800],
    strokeWidth: 1,
    strokeDasharray: '3 3',
  },
  axis: {
    stroke: colors.neutral[700],
    tick: colors.neutral[400],
    label: colors.neutral[400],
  },
  tooltip: {
    background: colors.background.elevated,
    border: colors.neutral[700],
    text: colors.text.primary,
  },
};

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

/**
 * Generate a shade of a base color
 */
export function generateShade(baseColor: string, lightness: number): string {
  // Simple implementation - for production use a proper color library
  return baseColor;
}

/**
 * Get alpha version of a color
 */
export function withAlpha(color: string, alpha: number): string {
  return color + Math.round(alpha * 255).toString(16).padStart(2, '0');
}

/**
 * Check if color is light or dark
 */
export function isLightColor(color: string): boolean {
  // Simple check - implement proper luminance calculation for production
  return false;
}

export default {
  colors,
  typography,
  spacing,
  shadows,
  borders,
  animations,
  chartTheme,
};
