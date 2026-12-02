/**
 * PublicOnlyRoute — redirects authenticated users to their intended destination (or /).
 * Shows FullPageLoader while bootstrap is in progress.
 */
import { Navigate, useLocation } from 'react-router';

import { useAuth } from '@/features/auth/useAuth';
import { resolvePostLoginPath } from '@/features/auth/postLoginPath';
import { FullPageLoader } from '@/components/FullPageLoader';

interface Props {
  children: React.ReactNode;
}

export function PublicOnlyRoute({ children }: Props) {
  const { status } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return <FullPageLoader />;
  }

  if (status === 'authenticated') {
    const target = resolvePostLoginPath(location.state);
    return <Navigate to={target} replace />;
  }

  return <>{children}</>;
}
