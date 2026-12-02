/**
 * Axios client with single-flight silent-refresh interceptor.
 *
 * Key design decisions (spec §3.7):
 * - `apiClient`    — full interceptor stack for all app requests.
 * - `refreshClient`— bare Axios instance with NO interceptors, used ONLY for
 *                    /auth/refresh to make recursion impossible.
 * - Single-flight  — one `refreshPromise` guards parallel 401s; the second
 *                    parallel refresh with the same cookie triggers reuse
 *                    detection on the backend and kills the entire token family.
 * - Session bus    — tiny typed event emitter; AuthProvider subscribes so
 *                    client.ts never imports from features/ (no circular dep).
 */
import axios, { AxiosError } from 'axios';
import type { AxiosInstance, InternalAxiosRequestConfig } from 'axios';

import { toApiError, ApiError } from '@/api/errors';
import { getAccessToken, setAccessToken, clearAccessToken } from '@/api/tokenStore';
import type { TokenResponse } from '@/types/api';

// ---------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------
const BASE_URL = (import.meta.env['VITE_API_BASE_URL'] as string | undefined) ?? '/api/v1';

/** Validate VITE_API_BASE_URL once at startup. */
(function validateConfig() {
  if (!BASE_URL || BASE_URL.endsWith('/')) {
    console.error(
      '[SkillMapper] VITE_API_BASE_URL is missing or has a trailing slash. ' +
        'Copy frontend/.env.example to frontend/.env and check the value.',
    );
  }
})();

// ---------------------------------------------------------------------------
// Session event bus
// ---------------------------------------------------------------------------
type SessionExpiredListener = () => void;
const _listeners = new Set<SessionExpiredListener>();

/** Subscribe to the session-expired event; returns an unsubscribe function. */
export function onSessionExpired(listener: SessionExpiredListener): () => void {
  _listeners.add(listener);
  return () => {
    _listeners.delete(listener);
  };
}

function emitSessionExpired(): void {
  _listeners.forEach((fn) => fn());
}

// ---------------------------------------------------------------------------
// Axios instances
// ---------------------------------------------------------------------------
const sharedDefaults = {
  baseURL: BASE_URL,
  withCredentials: true,
  timeout: 15_000,
  headers: { Accept: 'application/json' },
} as const;

/** Main client — has request + response interceptors. */
export const apiClient: AxiosInstance = axios.create(sharedDefaults);

/** Bare client — NO interceptors; used ONLY for /auth/refresh. */
export const refreshClient: AxiosInstance = axios.create(sharedDefaults);

// ---------------------------------------------------------------------------
// Single-flight refresh promise
// ---------------------------------------------------------------------------
// Also used by AuthProvider bootstrap so both share the same in-flight promise.
let _refreshPromise: Promise<TokenResponse> | null = null;

/** Update the user callback — AuthProvider sets this after mounting. */
let _onRefreshSuccess: ((resp: TokenResponse) => void) | null = null;

export function setRefreshSuccessCallback(cb: (resp: TokenResponse) => void): void {
  _onRefreshSuccess = cb;
}

/** Export refreshAccessToken for use by AuthProvider bootstrap. */
export function refreshAccessToken(): Promise<TokenResponse> {
  if (_refreshPromise) return _refreshPromise;
  _refreshPromise = refreshClient
    .post<TokenResponse>('/auth/refresh')
    .then((res) => res.data)
    .finally(() => {
      _refreshPromise = null;
    });
  return _refreshPromise;
}

// ---------------------------------------------------------------------------
// Request interceptor: attach Bearer token
// ---------------------------------------------------------------------------
apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getAccessToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers['Authorization'] = `Bearer ${token}`;
  }
  return config;
});

// ---------------------------------------------------------------------------
// Response interceptor: normalize errors + silent refresh
// ---------------------------------------------------------------------------

/** Mark a request as already retried to prevent infinite loops. */
interface RetriableConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

/** Paths that should NEVER trigger a silent refresh. */
const NO_REFRESH_PATHS = ['/auth/login', '/auth/refresh', '/auth/logout'];

apiClient.interceptors.response.use(
  (response) => response,
  async (rawError: unknown) => {
    if (!axios.isAxiosError(rawError)) {
      return Promise.reject(
        rawError instanceof Error ? rawError : new Error('Erreur de communication avec le serveur'),
      );
    }

    const axiosError = rawError as AxiosError;
    const config = axiosError.config as RetriableConfig | undefined;

    // Blob download errors arrive as Blob bodies. Parse the JSON error envelope
    // before normalizing it, while preserving the same silent-refresh path.
    if (config?.responseType === 'blob' && axiosError.response?.data instanceof Blob) {
      try {
        const blob = axiosError.response.data;
        if (blob.type.includes('json')) {
          const parsed: unknown = JSON.parse(await blob.text());
          axiosError.response.data = parsed;
        }
      } catch {
        // Leave the blob unreadable; toApiError will return a generic error.
      }
    }

    // Convert to ApiError
    const apiError = toApiError(axiosError);

    // Check conditions for silent refresh
    const isUnauthorized = apiError.status === 401;
    const alreadyRetried = config?._retried === true;
    const requestUrl = config?.url ?? '';
    const isAuthPath = NO_REFRESH_PATHS.some((p) => requestUrl.includes(p));

    if (!isUnauthorized || alreadyRetried || isAuthPath || !config) {
      return Promise.reject(apiError);
    }

    // -----------------------------------------------------------------------
    // Single-flight refresh
    // -----------------------------------------------------------------------
    try {
      const tokenResp = await refreshAccessToken();
      setAccessToken(tokenResp.access_token);
      _onRefreshSuccess?.(tokenResp);

      // Retry the original request exactly once with the new token
      config._retried = true;
      config.headers = config.headers ?? {};
      config.headers['Authorization'] = `Bearer ${tokenResp.access_token}`;
      return await apiClient(config);
    } catch (refreshErr: unknown) {
      const refreshApiError =
        refreshErr instanceof ApiError ? refreshErr : toApiError(refreshErr as AxiosError);

      // 401 on refresh → session is over
      if (refreshApiError.status === 401) {
        clearAccessToken();
        emitSessionExpired();
        return Promise.reject(apiError); // reject with original 401 error
      }

      // Other error (network, 429, 5xx) → keep session, let caller handle
      return Promise.reject(refreshApiError);
    }
  },
);
