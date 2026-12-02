/**
 * useAnalysisPolling — TanStack Query polling for an active analysis.
 *
 * - Polls every POLL_INTERVAL_MS (2 s) while status is queued/processing.
 * - Pauses when the tab is hidden (refetchIntervalInBackground: false).
 * - Refetches immediately when the tab regains focus (refetchOnWindowFocus: true).
 * - Handles 429 by pausing for retryAfterSeconds, 404 by notifying caller,
 *   and transient network/5xx errors without losing progress.
 */
import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';

import { analysisKeys, getAnalysis } from '@/api/analyses';
import { ApiError } from '@/api/errors';
import {
  DEFAULT_RATE_LIMIT_SECONDS,
  MAX_CONSECUTIVE_POLL_ERRORS,
  POLL_INTERVAL_MS,
} from '@/features/analysis/constants';
import type { AnalysisRead } from '@/types/api';

interface UseAnalysisPollingOptions {
  analysisId: string | null;
  enabled: boolean;
  onUpdate: (analysis: AnalysisRead) => void;
  onFailed: (analysis: AnalysisRead) => void;
  onNotFound: () => void;
}

export function useAnalysisPolling({
  analysisId,
  enabled,
  onUpdate,
  onFailed,
  onNotFound,
}: UseAnalysisPollingOptions) {
  const [consecutiveErrors, setConsecutiveErrors] = useState(0);
  const [rateLimitUntil, setRateLimitUntil] = useState<number | null>(null);
  const handledTerminalRef = useRef<string | null>(null);

  const query = useQuery({
    queryKey: analysisKeys.detail(analysisId ?? ''),
    queryFn: () => getAnalysis(analysisId ?? ''),
    enabled: enabled && Boolean(analysisId),
    refetchOnWindowFocus: true,
    refetchIntervalInBackground: false,
    retry: false,
    refetchInterval: (q) => {
      if (rateLimitUntil !== null && Date.now() < rateLimitUntil) {
        return Math.max(1000, rateLimitUntil - Date.now());
      }
      const data = q.state.data;
      if (data && (data.status === 'done' || data.status === 'failed')) {
        return false;
      }
      return POLL_INTERVAL_MS;
    },
  });

  // Handle data updates
  useEffect(() => {
    const data = query.data;
    if (!data) return;

    setConsecutiveErrors(0);
    setRateLimitUntil(null);

    if (data.status === 'failed') {
      if (handledTerminalRef.current !== `${data.id}:failed`) {
        handledTerminalRef.current = `${data.id}:failed`;
        onFailed(data);
      }
      return;
    }

    onUpdate(data);
  }, [query.data, onUpdate, onFailed]);

  // Handle polling errors
  useEffect(() => {
    const err = query.error;
    if (!err) return;

    if (err instanceof ApiError) {
      if (err.status === 404 || err.status === 403) {
        onNotFound();
        return;
      }
      if (err.status === 429) {
        const waitSec = err.retryAfterSeconds ?? DEFAULT_RATE_LIMIT_SECONDS;
        setRateLimitUntil(Date.now() + waitSec * 1000);
        return;
      }
    }

    setConsecutiveErrors((c) => c + 1);
  }, [query.error, query.errorUpdatedAt, onNotFound]);

  const isReconnecting = consecutiveErrors > 0 && consecutiveErrors < MAX_CONSECUTIVE_POLL_ERRORS;
  const hasPersistentError = consecutiveErrors >= MAX_CONSECUTIVE_POLL_ERRORS;

  return {
    isReconnecting,
    hasPersistentError,
    manualRetry: () => {
      setConsecutiveErrors(0);
      void query.refetch();
    },
  };
}
