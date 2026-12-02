/**
 * useAuth — consume the AuthContext.
 * Throws if used outside of AuthProvider.
 */
import { useContext } from 'react';

import { AuthContext } from '@/features/auth/AuthContext';
import type { AuthContextValue } from '@/features/auth/AuthContext';

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (ctx === null) {
    throw new Error('useAuth must be used inside <AuthProvider>');
  }
  return ctx;
}
