import { useState, useEffect, useCallback } from 'react';

/**
 * useResponsive - Breakpoint detection hook
 * Returns current breakpoint and helper functions
 */

const breakpoints = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  '2xl': 1536,
};

export function useResponsive() {
  const [windowWidth, setWindowWidth] = useState(
    typeof window !== 'undefined' ? window.innerWidth : 1024
  );

  useEffect(() => {
    const handleResize = () => setWindowWidth(window.innerWidth);
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const isMobile = windowWidth < breakpoints.md;
  const isTablet = windowWidth >= breakpoints.md && windowWidth < breakpoints.lg;
  const isDesktop = windowWidth >= breakpoints.lg;
  const isWide = windowWidth >= breakpoints.xl;
  const isUltraWide = windowWidth >= breakpoints['2xl'];

  const minWidth = useCallback(
    (breakpoint: keyof typeof breakpoints) => {
      return windowWidth >= breakpoints[breakpoint];
    },
    [windowWidth]
  );

  const maxWidth = useCallback(
    (breakpoint: keyof typeof breakpoints) => {
      return windowWidth < breakpoints[breakpoint];
    },
    [windowWidth]
  );

  return {
    windowWidth,
    isMobile,
    isTablet,
    isDesktop,
    isWide,
    isUltraWide,
    minWidth,
    maxWidth,
    breakpoints,
  };
}
