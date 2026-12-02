/**
 * Normalized API error model.
 * Converts raw Axios errors into structured ApiError instances with French messages.
 */
import type { AxiosError } from 'axios';

import { fr } from '@/i18n/fr';
import { rateLimitMessage } from '@/i18n/format';
import type { ApiErrorBody, ApiErrorCode } from '@/types/api';

export class ApiError extends Error {
  public readonly status: number | null;
  public readonly code: ApiErrorCode;
  public override readonly message: string;
  public readonly details: unknown;
  public readonly retryAfterSeconds: number | null;
  public readonly isNetworkError: boolean;
  public readonly isTimeout: boolean;

  constructor(opts: {
    status: number | null;
    code: ApiErrorCode;
    message: string;
    details?: unknown;
    retryAfterSeconds?: number | null;
    isNetworkError?: boolean;
    isTimeout?: boolean;
  }) {
    super(opts.message);
    this.name = 'ApiError';
    this.status = opts.status;
    this.code = opts.code;
    this.message = opts.message;
    this.details = opts.details ?? null;
    this.retryAfterSeconds = opts.retryAfterSeconds ?? null;
    this.isNetworkError = opts.isNetworkError ?? false;
    this.isTimeout = opts.isTimeout ?? false;
  }
}

/** Parse the Retry-After header: integer seconds only; ignore HTTP-date or garbage. */
function parseRetryAfterHeader(value: string | undefined): number | null {
  if (!value) return null;
  const trimmed = value.trim();
  if (/^\d+$/.test(trimmed)) {
    return parseInt(trimmed, 10);
  }
  return null;
}

/** Check whether a value is a plain object (not null, not array). */
function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

/** Check whether the response body matches the backend error envelope. */
function isApiErrorBody(data: unknown): data is ApiErrorBody {
  if (!isObject(data)) return false;
  const { error } = data;
  if (!isObject(error)) return false;
  return typeof error['code'] === 'string' && typeof error['message'] === 'string';
}

/**
 * Convert a raw Axios error into a structured ApiError.
 *
 * Rules (spec §3.6):
 * 1. Server envelope present → use it.
 * 2. retryAfterSeconds: Retry-After header first, then details.retry_after.
 * 3. No response (network down) → isNetworkError = true.
 * 4. Axios timeout → isTimeout = true.
 * 5. Non-JSON / unexpected body → UNKNOWN_ERROR, generic French message.
 * 6. Never put request headers, tokens or bodies in the error object.
 */
export function toApiError(axiosError: AxiosError): ApiError {
  // Network error (no response at all)
  if (!axiosError.response) {
    if (
      axiosError.code === 'ECONNABORTED' ||
      axiosError.message.toLowerCase().includes('timeout')
    ) {
      return new ApiError({
        status: null,
        code: 'TIMEOUT_CLIENT',
        message: fr.errors.timeout,
        isTimeout: true,
      });
    }
    return new ApiError({
      status: null,
      code: 'NETWORK_ERROR',
      message: fr.errors.network,
      isNetworkError: true,
    });
  }

  const { status, data, headers } = axiosError.response;
  const retryAfterHeader = parseRetryAfterHeader(
    typeof headers['retry-after'] === 'string' ? headers['retry-after'] : undefined,
  );

  // Well-formed server error envelope
  if (isApiErrorBody(data)) {
    const { code, message, details } = data.error;

    // Extract retry_after from details if header missing
    let retryAfterSeconds = retryAfterHeader;
    if (
      retryAfterSeconds === null &&
      isObject(details) &&
      typeof details['retry_after'] === 'number'
    ) {
      retryAfterSeconds = details['retry_after'];
    }

    return new ApiError({
      status,
      code,
      message,
      details,
      retryAfterSeconds,
    });
  }

  // Non-JSON / proxy HTML error (e.g., nginx 502 HTML page)
  return new ApiError({
    status,
    code: 'UNKNOWN_ERROR',
    message: fr.errors.generic,
    retryAfterSeconds: retryAfterHeader,
  });
}

/**
 * Returns the French message to display for any error.
 * Handles rate-limit countdown, network/timeout/unknown, and server messages.
 */
export function getErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return fr.common.genericError;
  }
  if (error.code === 'RATE_LIMITED' && error.retryAfterSeconds !== null) {
    return rateLimitMessage(error.retryAfterSeconds);
  }
  if (error.isNetworkError) return fr.errors.network;
  if (error.isTimeout) return fr.errors.timeout;
  if (error.code === 'UNKNOWN_ERROR') return fr.errors.generic;
  return error.message;
}
