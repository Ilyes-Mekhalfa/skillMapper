/**
 * Tests for src/api/errors.ts and src/i18n/format.ts
 */
import { describe, it, expect } from 'vitest';
import { AxiosError, AxiosHeaders } from 'axios';

import { toApiError, getErrorMessage, ApiError } from '@/api/errors';
import { formatRetryDelay, rateLimitMessage } from '@/i18n/format';
import { fr } from '@/i18n/fr';

// ---------------------------------------------------------------------------
// Helper: build a minimal AxiosError
// ---------------------------------------------------------------------------
function makeAxiosError(opts: {
  status?: number;
  data?: unknown;
  headers?: Record<string, string>;
  code?: string;
  message?: string;
  noResponse?: boolean;
}): AxiosError {
  const err = new AxiosError(
    opts.message ?? 'Request failed',
    opts.code,
    undefined,
    {},
    opts.noResponse
      ? undefined
      : {
          status: opts.status ?? 500,
          statusText: 'Error',
          data: opts.data ?? null,
          headers: new AxiosHeaders(opts.headers ?? {}),
          config: { headers: new AxiosHeaders() },
        },
  );
  return err;
}

// ---------------------------------------------------------------------------
// toApiError — envelope parsing
// ---------------------------------------------------------------------------
describe('toApiError', () => {
  it('parses a well-formed server error envelope', () => {
    const err = makeAxiosError({
      status: 401,
      data: {
        error: { code: 'NOT_AUTHENTICATED', message: 'Authentification requise.', details: null },
      },
    });
    const apiErr = toApiError(err);
    expect(apiErr).toBeInstanceOf(ApiError);
    expect(apiErr.status).toBe(401);
    expect(apiErr.code).toBe('NOT_AUTHENTICATED');
    expect(apiErr.message).toBe('Authentification requise.');
    expect(apiErr.isNetworkError).toBe(false);
    expect(apiErr.isTimeout).toBe(false);
  });

  it('parses Retry-After header as integer seconds', () => {
    const err = makeAxiosError({
      status: 429,
      data: {
        error: {
          code: 'RATE_LIMITED',
          message: 'Trop de requêtes. Réessayez dans 45 secondes.',
          details: { retry_after: 45, limit: 5, window_seconds: 60, rule: 'login_ip' },
        },
      },
      headers: { 'retry-after': '45' },
    });
    const apiErr = toApiError(err);
    expect(apiErr.retryAfterSeconds).toBe(45);
  });

  it('falls back to details.retry_after when Retry-After header is missing', () => {
    const err = makeAxiosError({
      status: 429,
      data: {
        error: {
          code: 'RATE_LIMITED',
          message: 'Trop de requêtes.',
          details: { retry_after: 60, limit: 5, window_seconds: 60, rule: 'login_ip' },
        },
      },
    });
    const apiErr = toApiError(err);
    expect(apiErr.retryAfterSeconds).toBe(60);
  });

  it('ignores a garbage Retry-After header', () => {
    const err = makeAxiosError({
      status: 429,
      data: {
        error: {
          code: 'RATE_LIMITED',
          message: 'Trop de requêtes.',
          details: { retry_after: 30, limit: 5, window_seconds: 60, rule: 'login_ip' },
        },
      },
      headers: { 'retry-after': 'Thu, 01 Jan 2026 00:00:00 GMT' },
    });
    const apiErr = toApiError(err);
    // HTTP-date in Retry-After should be ignored; falls back to details
    expect(apiErr.retryAfterSeconds).toBe(30);
  });

  it('produces isNetworkError for a request with no response', () => {
    const err = makeAxiosError({ noResponse: true });
    const apiErr = toApiError(err);
    expect(apiErr.isNetworkError).toBe(true);
    expect(apiErr.code).toBe('NETWORK_ERROR');
    expect(apiErr.message).toBe(fr.errors.network);
  });

  it('produces isTimeout for ECONNABORTED code', () => {
    const err = makeAxiosError({ noResponse: true, code: 'ECONNABORTED' });
    const apiErr = toApiError(err);
    expect(apiErr.isTimeout).toBe(true);
    expect(apiErr.code).toBe('TIMEOUT_CLIENT');
  });

  it('produces UNKNOWN_ERROR for an HTML 502 body', () => {
    const err = makeAxiosError({
      status: 502,
      data: '<html><body>Bad Gateway</body></html>',
    });
    const apiErr = toApiError(err);
    expect(apiErr.code).toBe('UNKNOWN_ERROR');
    expect(apiErr.message).toBe(fr.errors.generic);
    // Raw HTML must NOT be in the message
    expect(apiErr.message).not.toContain('<html>');
  });
});

// ---------------------------------------------------------------------------
// getErrorMessage
// ---------------------------------------------------------------------------
describe('getErrorMessage', () => {
  it('returns rateLimitMessage for RATE_LIMITED with retryAfterSeconds', () => {
    const err = new ApiError({
      status: 429,
      code: 'RATE_LIMITED',
      message: '',
      retryAfterSeconds: 45,
    });
    expect(getErrorMessage(err)).toBe(rateLimitMessage(45));
  });

  it('returns network message for isNetworkError', () => {
    const err = new ApiError({
      status: null,
      code: 'NETWORK_ERROR',
      message: '',
      isNetworkError: true,
    });
    expect(getErrorMessage(err)).toBe(fr.errors.network);
  });

  it('returns timeout message for isTimeout', () => {
    const err = new ApiError({
      status: null,
      code: 'TIMEOUT_CLIENT',
      message: '',
      isTimeout: true,
    });
    expect(getErrorMessage(err)).toBe(fr.errors.timeout);
  });

  it('returns generic message for UNKNOWN_ERROR', () => {
    const err = new ApiError({ status: 500, code: 'UNKNOWN_ERROR', message: 'some raw text' });
    expect(getErrorMessage(err)).toBe(fr.errors.generic);
  });

  it('returns server message for other codes', () => {
    const err = new ApiError({
      status: 401,
      code: 'INVALID_CREDENTIALS',
      message: 'Identifiants invalides.',
    });
    expect(getErrorMessage(err)).toBe('Identifiants invalides.');
  });

  it('returns genericError for non-ApiError', () => {
    expect(getErrorMessage(new Error('boom'))).toBe(fr.common.genericError);
    expect(getErrorMessage('string error')).toBe(fr.common.genericError);
  });
});

// ---------------------------------------------------------------------------
// formatRetryDelay
// ---------------------------------------------------------------------------
describe('formatRetryDelay', () => {
  it('formats 1 second as singular', () => {
    expect(formatRetryDelay(1)).toBe('1 seconde');
  });

  it('formats 45 seconds', () => {
    expect(formatRetryDelay(45)).toBe('45 secondes');
  });

  it('formats 119 seconds as seconds (< 120)', () => {
    expect(formatRetryDelay(119)).toBe('119 secondes');
  });

  it('formats 120 seconds as 2 minutes (boundary)', () => {
    expect(formatRetryDelay(120)).toBe('2 minutes');
  });

  it('formats 719 seconds as 12 minutes (rounded up)', () => {
    // 719 / 60 = 11.98... → ceil = 12
    expect(formatRetryDelay(719)).toBe('12 minutes');
  });
});
