/**
 * useAnalysisFlow — explicit discriminated-union state machine for the dashboard.
 *
 * States:
 *   restoring  — initial lookup (?analysis= then /analyses/active)
 *   idle       — ready for input
 *   submitting — POST /analyses in flight (upload progress)
 *   active     — queued or processing
 *   failed     — terminal failure or submit error
 *   done       — analysis finished
 */
import { useReducer } from 'react';

import type { AnalysisFailureCode, AnalysisRead } from '@/types/api';

export type AnalysisFlowState =
  | { phase: 'restoring' }
  | { phase: 'idle'; infoMessage: string | null }
  | { phase: 'submitting'; uploadPercent: number }
  | { phase: 'active'; analysis: AnalysisRead; infoMessage: string | null }
  | {
      phase: 'failed';
      errorCode: AnalysisFailureCode | null;
      errorMessage: string;
      clearFileOnRetry: boolean;
    }
  | { phase: 'done'; analysis: AnalysisRead };

export type AnalysisFlowAction =
  | { type: 'RESTORE_IDLE'; infoMessage?: string | null }
  | { type: 'RESTORE_ACTIVE'; analysis: AnalysisRead; infoMessage?: string | null }
  | { type: 'RESTORE_DONE'; analysis: AnalysisRead }
  | {
      type: 'RESTORE_FAILED';
      errorCode: string | null;
      errorMessage: string;
      clearFileOnRetry: boolean;
    }
  | { type: 'START_SUBMIT' }
  | { type: 'UPLOAD_PROGRESS'; percent: number }
  | { type: 'SUBMIT_SUCCESS'; analysis: AnalysisRead }
  | { type: 'POLL_UPDATE'; analysis: AnalysisRead }
  | { type: 'FAIL'; errorCode: string | null; errorMessage: string; clearFileOnRetry: boolean }
  | { type: 'RETRY' }
  | { type: 'RESET' };

function reducer(state: AnalysisFlowState, action: AnalysisFlowAction): AnalysisFlowState {
  switch (action.type) {
    case 'RESTORE_IDLE':
      return { phase: 'idle', infoMessage: action.infoMessage ?? null };
    case 'RESTORE_ACTIVE':
      return {
        phase: 'active',
        analysis: action.analysis,
        infoMessage: action.infoMessage ?? null,
      };
    case 'RESTORE_DONE':
      return { phase: 'done', analysis: action.analysis };
    case 'RESTORE_FAILED':
      return {
        phase: 'failed',
        errorCode: action.errorCode,
        errorMessage: action.errorMessage,
        clearFileOnRetry: action.clearFileOnRetry,
      };
    case 'START_SUBMIT':
      return { phase: 'submitting', uploadPercent: 0 };
    case 'UPLOAD_PROGRESS':
      if (state.phase !== 'submitting') return state;
      return { phase: 'submitting', uploadPercent: action.percent };
    case 'SUBMIT_SUCCESS':
      if (action.analysis.status === 'done') {
        return { phase: 'done', analysis: action.analysis };
      }
      return { phase: 'active', analysis: action.analysis, infoMessage: null };
    case 'POLL_UPDATE':
      if (action.analysis.status === 'done') {
        return { phase: 'done', analysis: action.analysis };
      }
      return {
        phase: 'active',
        analysis: action.analysis,
        infoMessage: state.phase === 'active' ? state.infoMessage : null,
      };
    case 'FAIL':
      return {
        phase: 'failed',
        errorCode: action.errorCode,
        errorMessage: action.errorMessage,
        clearFileOnRetry: action.clearFileOnRetry,
      };
    case 'RETRY':
      return { phase: 'idle', infoMessage: null };
    case 'RESET':
      return { phase: 'idle', infoMessage: null };
  }
}

export const FILE_RELATED_FAILURE_CODES = new Set<string>([
  'INVALID_PDF',
  'EMPTY_TEXT',
  'FILE_INVALID',
  'FILE_TOO_LARGE',
  'PAYLOAD_TOO_LARGE',
  'UNSUPPORTED_MEDIA_TYPE',
]);

export function useAnalysisFlow() {
  const [state, dispatch] = useReducer(reducer, { phase: 'restoring' });
  const isLocked =
    state.phase === 'submitting' || state.phase === 'active' || state.phase === 'done';

  return { state, dispatch, isLocked };
}
