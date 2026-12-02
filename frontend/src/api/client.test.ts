/**
 * Tests for src/api/client.ts
 * Covers: bearer token attachment, 401 → refresh → retry, single-flight,
 * session-expired events, non-logout refresh failures, loop prevention,
 * and /auth/login 401 bypass.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { http, HttpResponse } from 'msw';

import { server, mockTokenResponse, mockRefreshedTokenResponse } from '@/test/server';
import { apiClient, onSessionExpired } from '@/api/client';
import { clearAccessToken, getAccessToken, setAccessToken } from '@/api/tokenStore';
import { ApiError } from '@/api/errors';

// Reset token store before each test
beforeEach(() => {
  clearAccessToken();
});

// ---------------------------------------------------------------------------
// Bearer token attachment
// ---------------------------------------------------------------------------
describe('request interceptor', () => {
  it('attaches Authorization header when a token is present', async () => {
    setAccessToken('my-test-token');
    let capturedAuth: string | null = null;

    server.use(
      http.get('/api/v1/auth/me', ({ request }) => {
        capturedAuth = request.headers.get('Authorization');
        return HttpResponse.json({
          id: '1',
          email: 'x@x.com',
          full_name: 'X',
          is_active: true,
          created_at: '',
        });
      }),
    );

    await apiClient.get('/auth/me');
    expect(capturedAuth).toBe('Bearer my-test-token');
  });

  it('does not attach Authorization header when no token', async () => {
    let capturedAuth: string | null = 'initial';

    server.use(
      http.get('/api/v1/auth/me', ({ request }) => {
        capturedAuth = request.headers.get('Authorization');
        return HttpResponse.json({
          id: '1',
          email: 'x@x.com',
          full_name: 'X',
          is_active: true,
          created_at: '',
        });
      }),
    );

    await apiClient.get('/auth/me');
    expect(capturedAuth).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// 401 → silent refresh → retry
// ---------------------------------------------------------------------------
describe('401 → refresh → retry', () => {
  it('retries the original request with the new token after a successful refresh', async () => {
    setAccessToken('expired-token');
    let callCount = 0;

    server.use(
      http.get('/api/v1/auth/me', ({ request }) => {
        callCount++;
        const auth = request.headers.get('Authorization');
        if (auth === 'Bearer expired-token') {
          return HttpResponse.json(
            { error: { code: 'TOKEN_EXPIRED', message: 'Expired', details: null } },
            { status: 401 },
          );
        }
        return HttpResponse.json({
          id: '1',
          email: 'x@x.com',
          full_name: 'X',
          is_active: true,
          created_at: '',
        });
      }),
      http.post('/api/v1/auth/refresh', async () => {
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    const resp = await apiClient.get('/auth/me');
    expect(resp.status).toBe(200);
    expect(callCount).toBe(2); // initial 401 + retry
    expect(getAccessToken()).toBe(mockRefreshedTokenResponse.access_token);
  });

  it('single-flight: 5 parallel 401s produce exactly 1 refresh', async () => {
    setAccessToken('expired-token');
    let refreshCount = 0;

    server.use(
      http.get('/api/v1/protected', ({ request }) => {
        const auth = request.headers.get('Authorization');
        if (auth === 'Bearer expired-token') {
          return HttpResponse.json(
            { error: { code: 'TOKEN_EXPIRED', message: 'Expired', details: null } },
            { status: 401 },
          );
        }
        return HttpResponse.json({ ok: true });
      }),
      http.post('/api/v1/auth/refresh', () => {
        refreshCount++;
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    const results = await Promise.all([
      apiClient.get('/protected'),
      apiClient.get('/protected'),
      apiClient.get('/protected'),
      apiClient.get('/protected'),
      apiClient.get('/protected'),
    ]);

    expect(refreshCount).toBe(1);
    expect(results.every((r) => r.status === 200)).toBe(true);
  });

  it('fires session-expired event exactly once and clears token when refresh returns 401', async () => {
    setAccessToken('expired-token');
    const expiredSpy = vi.fn();
    const unsubscribe = onSessionExpired(expiredSpy);

    server.use(
      http.get('/api/v1/auth/me', () => {
        return HttpResponse.json(
          { error: { code: 'TOKEN_EXPIRED', message: 'Expired', details: null } },
          { status: 401 },
        );
      }),
      http.post('/api/v1/auth/refresh', () => {
        return HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_EXPIRED', message: 'Refresh expired.', details: null } },
          { status: 401 },
        );
      }),
    );

    await expect(apiClient.get('/auth/me')).rejects.toBeInstanceOf(ApiError);
    expect(expiredSpy).toHaveBeenCalledTimes(1);
    expect(getAccessToken()).toBeNull();

    unsubscribe();
  });

  it('does NOT fire session-expired when refresh fails with network error', async () => {
    setAccessToken('expired-token');
    const expiredSpy = vi.fn();
    const unsubscribe = onSessionExpired(expiredSpy);

    server.use(
      http.get('/api/v1/auth/me', () => {
        return HttpResponse.json(
          { error: { code: 'TOKEN_EXPIRED', message: 'Expired', details: null } },
          { status: 401 },
        );
      }),
      http.post('/api/v1/auth/refresh', () => {
        return HttpResponse.error();
      }),
    );

    await expect(apiClient.get('/auth/me')).rejects.toBeInstanceOf(ApiError);
    expect(expiredSpy).not.toHaveBeenCalled();
    // Token should still be present (session not destroyed)
    expect(getAccessToken()).toBe('expired-token');

    unsubscribe();
  });

  it('does NOT fire session-expired when refresh fails with 429', async () => {
    setAccessToken('expired-token');
    const expiredSpy = vi.fn();
    const unsubscribe = onSessionExpired(expiredSpy);

    server.use(
      http.get('/api/v1/auth/me', () => {
        return HttpResponse.json(
          { error: { code: 'TOKEN_EXPIRED', message: 'Expired', details: null } },
          { status: 401 },
        );
      }),
      http.post('/api/v1/auth/refresh', () => {
        return HttpResponse.json(
          {
            error: {
              code: 'RATE_LIMITED',
              message: 'Too many requests.',
              details: { retry_after: 30, limit: 30, window_seconds: 60, rule: 'refresh_ip' },
            },
          },
          { status: 429, headers: { 'Retry-After': '30' } },
        );
      }),
    );

    await expect(apiClient.get('/auth/me')).rejects.toBeInstanceOf(ApiError);
    expect(expiredSpy).not.toHaveBeenCalled();

    unsubscribe();
  });

  it('a retried request that gets 401 again is rejected without a second refresh', async () => {
    setAccessToken('expired-token');
    let refreshCount = 0;

    server.use(
      http.get('/api/v1/auth/me', () => {
        return HttpResponse.json(
          { error: { code: 'TOKEN_EXPIRED', message: 'Expired', details: null } },
          { status: 401 },
        );
      }),
      http.post('/api/v1/auth/refresh', () => {
        refreshCount++;
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    await expect(apiClient.get('/auth/me')).rejects.toBeInstanceOf(ApiError);
    expect(refreshCount).toBe(1); // Only one refresh attempt
  });

  it('/auth/login 401 (INVALID_CREDENTIALS) does NOT trigger a refresh', async () => {
    let refreshCount = 0;

    server.use(
      http.post('/api/v1/auth/login', () => {
        return HttpResponse.json(
          {
            error: {
              code: 'INVALID_CREDENTIALS',
              message: 'Identifiants invalides.',
              details: null,
            },
          },
          { status: 401 },
        );
      }),
      http.post('/api/v1/auth/refresh', () => {
        refreshCount++;
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    await expect(
      apiClient.post('/auth/login', { email: 'x', password: 'y' }),
    ).rejects.toBeInstanceOf(ApiError);
    expect(refreshCount).toBe(0);
  });
});

// Unused mockTokenResponse reference to satisfy import
void mockTokenResponse;
