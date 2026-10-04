// Minimal in-app navigation shim so AuthLayout can use a link to the
// dashboard ("/") without pulling in react-router (which isn't installed).
// The hash router listens for hashchange; we keep the URL clean by using
// a regular anchor with a sentinel href and onClick handler.

import { useCallback } from 'react';

export function NavLink({ to, className, children, onClick, ...rest }) {
  const handleClick = useCallback((event) => {
    event.preventDefault();
    if (onClick) onClick(event);
    if (event.defaultPrevented) return;
    if (typeof window !== 'undefined') {
      const target = String(to || '/');
      // We piggy-back on the existing SPA via a custom event so App.jsx can
      // decide routing. When the app has no router (current setup), this is a
      // no-op but does not error.
      window.dispatchEvent(new CustomEvent('h2l:navigate', { detail: { to: target } }));
      window.history.pushState({}, '', target);
    }
  }, [to, onClick]);
  return (
    <a className={className} href={to} onClick={handleClick} {...rest}>
      {children}
    </a>
  );
}
