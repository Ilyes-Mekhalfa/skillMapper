/**
 * AuthProvider — manages auth state, bootstrap, login, logout, and
 * the session-expired event subscription.
 *
 * Key invariants (spec §3.8):
 * - Bootstrap calls refreshAccessToken() exactly once, even under React StrictMode
 *   double-invocation, by sharing the single-flight promise from client.ts.
 * - The access token is NEVER exposed via the context — only user and status.
 * - 401 on bootstrap → 'unauthenticated' (silent, normal "not logged in" case).
 * - Network / 429 / 5xx on bootstrap → 'unavailable' (backend is down).
 */
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';

import { refreshAccessToken, onSessionExpired, setRefreshSuccessCallback } from '@/api/client';
import { clearAccessToken, setAccessToken } from '@/api/tokenStore';
import { login as apiLogin, logout as apiLogout } from '@/api/auth';
import { ApiError } from '@/api/errors';
import { AuthContext } from '@/features/auth/AuthContext';
import type { AuthStatus } from '@/features/auth/AuthContext';
import type { UserRead, TokenResponse } from '@/types/api';

interface Props {
  children: React.ReactNode;
}

export function AuthProvider({ children }: Props) {
  const queryClient = useQueryClient();

  const [status, setStatus] = useState<AuthStatus>('loading');
  const [user, setUser] = useState<UserRead | null>(null);
  const [sessionExpired, setSessionExpired] = useState(false);

  // Guard against double-invocation in React StrictMode.
  // The bootstrap effect may run twice in dev; this ref ensures we only
  // attempt one refresh (the shared _refreshPromise handles concurrency).
  const bootstrappedRef = useRef(false);

  const handleTokenResponse = useCallback((resp: TokenResponse) => {
    setAccessToken(resp.access_token);
    setUser(resp.user);
  }, []);

  // Register callback so the interceptor can update user on successful refresh.
  useEffect(() => {
    setRefreshSuccessCallback(handleTokenResponse);
  }, [handleTokenResponse]);

  // Subscribe to session-expired events from the Axios interceptor.
  useEffect(() => {
    const unsubscribe = onSessionExpired(() => {
      clearAccessToken();
      setUser(null);
      setStatus('unauthenticated');
      setSessionExpired(true);
      queryClient.clear();
    });
    return unsubscribe;
  }, [queryClient]);

  // Bootstrap: attempt silent refresh on mount.
  const bootstrap = useCallback(() => {
    setStatus('loading');
    // The shared single-flight promise in client.ts ensures at most one
    // /auth/refresh POST even if this callback is invoked twice (StrictMode).
    void refreshAccessToken()
      .then((resp) => {
        handleTokenResponse(resp);
        setStatus('authenticated');
      })
      .catch((err: unknown) => {
        const apiErr = err instanceof ApiError ? err : null;
        if (apiErr?.status === 401) {
          // Normal case: no valid refresh cookie → unauthenticated silently.
          setStatus('unauthenticated');
        } else {
          // Network error, 429, 5xx → backend unavailable.
          setStatus('unavailable');
        }
      });
  }, [handleTokenResponse]);

  useEffect(() => {
    // StrictMode calls effects twice in dev; skip the second invocation.
    if (bootstrappedRef.current) return;
    bootstrappedRef.current = true;
    bootstrap();
  }, [bootstrap]);

  const login = useCallback(
    async (email: string, password: string): Promise<void> => {
      const resp = await apiLogin(email, password);
      handleTokenResponse(resp);
      setStatus('authenticated');
      setSessionExpired(false);
    },
    [handleTokenResponse],
  );

  const logout = useCallback(async (): Promise<void> => {
    // Always clear local state regardless of API result.
    try {
      await apiLogout();
    } catch {
      // Ignore — we still clear session.
    } finally {
      clearAccessToken();
      setUser(null);
      setStatus('unauthenticated');
      setSessionExpired(false);
      queryClient.clear();
    }
  }, [queryClient]);

  const retryBootstrap = useCallback(() => {
    bootstrap();
  }, [bootstrap]);

  return (
    <AuthContext.Provider value={{ status, user, sessionExpired, login, logout, retryBootstrap }}>
      {children}
    </AuthContext.Provider>
  );
}
