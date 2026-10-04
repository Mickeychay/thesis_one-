import { useCallback, useState } from 'react';
import { LoginPage } from './pages/LoginPage.jsx';
import { RegisterPage } from './pages/RegisterPage.jsx';
import { OtpPage } from './pages/OtpPage.jsx';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage.jsx';
import { ResetPasswordPage } from './pages/ResetPasswordPage.jsx';
import { SsoCallbackPage } from './pages/SsoCallbackPage.jsx';

export const AUTH_ROUTES = ['login', 'register', 'otp', 'forgot', 'reset', 'sso'];

/**
 * AuthRouter decides which auth page to show and exposes a navigate handler
 * the inner pages can call. Once authentication succeeds the consumer is
 * expected to render the main app instead.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function AuthRouter({ initialRoute = 'login', initialPayload = null, onAuthenticated }) {
  const [route, setRoute] = useState(initialRoute);
  const [payload, setPayload] = useState(initialPayload);

  const navigate = useCallback((nextRoute, nextPayload = null) => {
    if (nextRoute === 'app') {
      onAuthenticated?.();
      return;
    }
    setRoute(nextRoute);
    setPayload(nextPayload);
  }, [onAuthenticated]);

  switch (route) {
    case 'register':
      return <RegisterPage onNavigate={navigate} />;
    case 'otp':
      return <OtpPage onNavigate={navigate} pendingUser={payload?.pendingUser} hint={payload?.hint} />;
    case 'forgot':
      return <ForgotPasswordPage onNavigate={navigate} />;
    case 'reset':
      return <ResetPasswordPage onNavigate={navigate} email={payload?.email || ''} />;
    case 'sso':
      return <SsoCallbackPage onNavigate={navigate} provider={payload?.provider || 'google'} />;
    case 'login':
    default:
      return <LoginPage onNavigate={navigate} />;
  }
}
