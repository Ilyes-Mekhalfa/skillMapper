/**
 * Auth context type definition.
 * Defined separately to avoid circular imports between AuthProvider and useAuth.
 */
import { createContext } from 'react';

import type { UserRead } from '@/types/api';

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'unavailable';

export interface AuthContextValue {
  status: AuthStatus;
  user: UserRead | null;
  /** True when the session ended because refresh failed (token reuse, expiry, etc.) */
  sessionExpired: boolean;
  /** Calls the login API, stores the token in memory, sets user. Does NOT navigate. */
  login: (email: string, password: string) => Promise<void>;
  /** Calls POST /auth/logout; clears state regardless of API result. */
  logout: () => Promise<void>;
  /** Re-attempt bootstrap when status === 'unavailable'. */
  retryBootstrap: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
