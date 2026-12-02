/**
 * ProtectedRoute — renders children only when authenticated.
 * Shows FullPageLoader while bootstrap is in progress.
 * Redirects to /login when unauthenticated, with reason state if session expired.
 * Shows BackendUnavailable when status is 'unavailable'.
 */
import { Navigate, useLocation } from 'react-router';

import { useAuth } from '@/features/auth/useAuth';
import { FullPageLoader } from '@/components/FullPageLoader';
import { BackendUnavailable } from '@/components/BackendUnavailable';

interface Props {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: Props) {
  const { status, sessionExpired } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return <FullPageLoader />;
  }

  if (status === 'unavailable') {
    return <BackendUnavailable />;
  }

  if (status === 'unauthenticated') {
    return (
      <Navigate
        to="/"
        replace
        state={{ from: location, reason: sessionExpired ? 'session_expired' : undefined }}
      />
    );
  }

  return <>{children}</>;
}
