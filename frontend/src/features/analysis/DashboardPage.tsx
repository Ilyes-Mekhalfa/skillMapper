/**
 * DashboardPage — single-page syllabus analysis submission & live progress.
 *
 * Restores state on load via:
 *   1. ?analysis=<uuid> → GET /analyses/{id}
 *   2. else GET /analyses/active
 *   3. else idle
 *
 * Uses useAnalysisFlow (reducer) + useAnalysisPolling (2 s interval).
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Container from '@mui/material/Container';
import Skeleton from '@mui/material/Skeleton';
import Typography from '@mui/material/Typography';
import { useSearchParams } from 'react-router';

import { createAnalysis, getActiveAnalysis, getAnalysis } from '@/api/analyses';
import { ApiError, getErrorMessage } from '@/api/errors';
import {
  AnalysisForm,
  type AnalysisFormErrors,
  type AnalysisFormValues,
} from '@/features/analysis/components/AnalysisForm';
import { AnalysisStatusPanel } from '@/features/analysis/components/AnalysisStatusPanel';
import {
  DEFAULT_FIELD_VALUE,
  DEFAULT_RATE_LIMIT_SECONDS,
  FIELD_MAX_LENGTHS,
} from '@/features/analysis/constants';
import { FILE_RELATED_FAILURE_CODES, useAnalysisFlow } from '@/features/analysis/useAnalysisFlow';
import { useAnalysisPolling } from '@/features/analysis/useAnalysisPolling';
import {
  validateAcademicYear,
  validatePdfFile,
  validateRequiredText,
} from '@/features/analysis/validators';
import { useCountdown } from '@/hooks/useCountdown';
import { useAuth } from '@/features/auth/useAuth';
import { fr } from '@/i18n/fr';
import type { AnalysisRead } from '@/types/api';

const EMPTY_VALUES: AnalysisFormValues = {
  department: '',
  module_name: '',
  academic_year: '',
  file: null,
};

const EMPTY_ERRORS: AnalysisFormErrors = {
  department: null,
  module_name: null,
  academic_year: null,
  file: null,
};

function mapFailureMessage(code: string | null, serverMessage: string | null): string {
  if (code && code in fr.dashboard.failures) {
    return fr.dashboard.failures[code as keyof typeof fr.dashboard.failures];
  }
  if (code && code in fr.dashboard.apiErrors) {
    const val = fr.dashboard.apiErrors[code as keyof typeof fr.dashboard.apiErrors];
    if (typeof val === 'string') return val;
  }
  return serverMessage || fr.common.genericError;
}

export function DashboardPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const { state, dispatch, isLocked } = useAnalysisFlow();
  const countdown = useCountdown();

  const [values, setValues] = useState<AnalysisFormValues>(EMPTY_VALUES);
  const [errors, setErrors] = useState<AnalysisFormErrors>(EMPTY_ERRORS);
  const [touched, setTouched] = useState<Record<keyof Omit<AnalysisFormValues, 'file'>, boolean>>({
    department: false,
    module_name: false,
    academic_year: false,
  });
  const [isDailyLimit, setIsDailyLimit] = useState(false);

  const submitLockRef = useRef(false);
  const restoredRef = useRef(false);
  const departmentRef = useRef<HTMLInputElement | null>(null);
  const moduleRef = useRef<HTMLInputElement | null>(null);
  const academicYearRef = useRef<HTMLInputElement | null>(null);

  const setAnalysisParam = useCallback(
    (id: string | null) => {
      if (id) {
        setSearchParams({ analysis: id }, { replace: true });
      } else {
        setSearchParams({}, { replace: true });
      }
    },
    [setSearchParams],
  );

  // Sync form values from a restored AnalysisRead if the backend returned them
  const syncValuesFromAnalysis = useCallback((a: AnalysisRead) => {
    setValues((prev) => ({
      ...prev,
      department: a.department ?? prev.department,
      module_name: a.module_name ?? prev.module_name,
      academic_year: a.academic_year ?? prev.academic_year,
    }));
  }, []);

  // Bootstrap restore: ?analysis= → GET /analyses/{id}, else GET /analyses/active
  useEffect(() => {
    if (restoredRef.current) return;
    restoredRef.current = true;

    const paramId = searchParams.get('analysis');

    const restore = async () => {
      try {
        if (paramId) {
          try {
            const analysis = await getAnalysis(paramId);
            syncValuesFromAnalysis(analysis);
            if (analysis.status === 'done') {
              dispatch({ type: 'RESTORE_DONE', analysis });
            } else if (analysis.status === 'failed') {
              dispatch({
                type: 'RESTORE_FAILED',
                errorCode: analysis.error_code,
                errorMessage: mapFailureMessage(analysis.error_code, analysis.error_message),
                clearFileOnRetry: FILE_RELATED_FAILURE_CODES.has(analysis.error_code ?? ''),
              });
            } else {
              dispatch({ type: 'RESTORE_ACTIVE', analysis });
            }
            return;
          } catch (err: unknown) {
            if (err instanceof ApiError && (err.status === 404 || err.status === 403)) {
              setAnalysisParam(null);
            } else {
              dispatch({ type: 'RESTORE_IDLE' });
              return;
            }
          }
        }

        const active = await getActiveAnalysis();
        if (active) {
          syncValuesFromAnalysis(active);
          setAnalysisParam(active.id);
          dispatch({ type: 'RESTORE_ACTIVE', analysis: active });
        } else {
          dispatch({ type: 'RESTORE_IDLE' });
        }
      } catch {
        dispatch({ type: 'RESTORE_IDLE' });
      }
    };

    void restore();
  }, [dispatch, searchParams, setAnalysisParam, syncValuesFromAnalysis]);

  // Warn beforeunload while uploading
  useEffect(() => {
    if (state.phase !== 'submitting') return;
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault();
    };
    window.addEventListener('beforeunload', handler);
    return () => window.removeEventListener('beforeunload', handler);
  }, [state.phase]);

  const activeAnalysisId = state.phase === 'active' ? state.analysis.id : null;

  const handlePollUpdate = useCallback(
    (analysis: AnalysisRead) => {
      dispatch({ type: 'POLL_UPDATE', analysis });
    },
    [dispatch],
  );

  const handlePollFailed = useCallback(
    (analysis: AnalysisRead) => {
      dispatch({
        type: 'FAIL',
        errorCode: analysis.error_code,
        errorMessage: mapFailureMessage(analysis.error_code, analysis.error_message),
        clearFileOnRetry: FILE_RELATED_FAILURE_CODES.has(analysis.error_code ?? ''),
      });
    },
    [dispatch],
  );

  const handlePollNotFound = useCallback(() => {
    setAnalysisParam(null);
    dispatch({ type: 'RESTORE_IDLE', infoMessage: fr.dashboard.status.notFound });
  }, [dispatch, setAnalysisParam]);

  const polling = useAnalysisPolling({
    analysisId: activeAnalysisId,
    enabled: state.phase === 'active',
    onUpdate: handlePollUpdate,
    onFailed: handlePollFailed,
    onNotFound: handlePollNotFound,
  });

  const validateSingleField = (
    field: keyof Omit<AnalysisFormValues, 'file'>,
    val: string,
  ): string | null => {
    if (field === 'academic_year') {
      return validateAcademicYear(val);
    }
    return validateRequiredText(val, FIELD_MAX_LENGTHS[field]);
  };

  const handleChangeField = (field: keyof Omit<AnalysisFormValues, 'file'>, value: string) => {
    setValues((prev) => ({ ...prev, [field]: value }));
    if (touched[field]) {
      setErrors((prev) => ({ ...prev, [field]: validateSingleField(field, value) }));
    }
  };

  const handleBlurField = (field: keyof Omit<AnalysisFormValues, 'file'>) => {
    if (touched[field]) {
      setErrors((prev) => ({ ...prev, [field]: validateSingleField(field, values[field]) }));
    }
  };

  const handleFileSelect = (file: File | null, validationError: string | null) => {
    setValues((prev) => ({ ...prev, file }));
    setErrors((prev) => ({ ...prev, file: validationError }));
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();

    // Layer 1 anti-duplicate guard
    if (submitLockRef.current || state.phase !== 'idle' || countdown.isActive) {
      return;
    }

    const nextErrors: AnalysisFormErrors = {
      department: validateRequiredText(values.department, FIELD_MAX_LENGTHS.department),
      module_name: validateRequiredText(values.module_name, FIELD_MAX_LENGTHS.module_name),
      academic_year: validateAcademicYear(values.academic_year),
      file: validatePdfFile(values.file),
    };

    setTouched({
      department: true,
      module_name: true,
      academic_year: true,
    });
    setErrors(nextErrors);

    if (
      nextErrors.department ||
      nextErrors.module_name ||
      nextErrors.academic_year ||
      nextErrors.file
    ) {
      if (nextErrors.department) departmentRef.current?.focus();
      else if (nextErrors.module_name) moduleRef.current?.focus();
      else if (nextErrors.academic_year) academicYearRef.current?.focus();
      return;
    }

    if (!values.file) return;

    submitLockRef.current = true;
    dispatch({ type: 'START_SUBMIT' });

    const formData = new FormData();
    formData.append('department', values.department.trim());
    formData.append('module_name', values.module_name.trim());
    formData.append('academic_year', values.academic_year.trim());
    formData.append('field', DEFAULT_FIELD_VALUE);
    formData.append('file', values.file);

    try {
      const created = await createAnalysis(formData, {
        onUploadProgress: (percent) => dispatch({ type: 'UPLOAD_PROGRESS', percent }),
      });

      setAnalysisParam(created.id);
      dispatch({
        type: 'SUBMIT_SUCCESS',
        analysis: {
          id: created.id,
          status: created.status,
          progress: 0,
          current_step: null,
          error_code: null,
          error_message: null,
        },
      });
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        // Layer 3 anti-duplicate: 409 ANALYSIS_ALREADY_RUNNING
        if (err.status === 409 && err.code === 'ANALYSIS_ALREADY_RUNNING') {
          try {
            const active = await getActiveAnalysis();
            if (active) {
              setAnalysisParam(active.id);
              dispatch({
                type: 'RESTORE_ACTIVE',
                analysis: active,
                infoMessage: fr.dashboard.status.alreadyRunning,
              });
              return;
            }
          } catch {
            // Fall through to FAIL
          }
        }

        if (err.status === 429) {
          const details = err.details as Record<string, unknown> | null;
          setIsDailyLimit(details?.['rule'] === 'analyses_day');
          countdown.start(err.retryAfterSeconds ?? DEFAULT_RATE_LIMIT_SECONDS);
          dispatch({ type: 'RESTORE_IDLE' });
          return;
        }

        const isFileErr =
          err.status === 413 || err.status === 415 || FILE_RELATED_FAILURE_CODES.has(err.code);

        dispatch({
          type: 'FAIL',
          errorCode: err.code,
          errorMessage: mapFailureMessage(err.code, getErrorMessage(err)),
          clearFileOnRetry: isFileErr,
        });
        return;
      }

      dispatch({
        type: 'FAIL',
        errorCode: null,
        errorMessage: getErrorMessage(err),
        clearFileOnRetry: false,
      });
    } finally {
      submitLockRef.current = false;
    }
  };

  const handleRetry = () => {
    if (state.phase === 'failed' && state.clearFileOnRetry) {
      setValues((prev) => ({ ...prev, file: null }));
    }
    dispatch({ type: 'RETRY' });
  };

  const handleNewAnalysis = () => {
    setValues(EMPTY_VALUES);
    setErrors(EMPTY_ERRORS);
    setTouched({
      department: false,
      module_name: false,
      academic_year: false,
    });
    setAnalysisParam(null);
    dispatch({ type: 'RESET' });
  };

  return (
    <Container maxWidth="sm" disableGutters>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" component="h1">
          {fr.dashboard.title}
        </Typography>
      </Box>

      <Card>
        <CardContent sx={{ p: 3 }}>
          {state.phase === 'idle' && state.infoMessage && (
            <Alert severity="info" role="status" sx={{ mb: 3 }}>
              {state.infoMessage}
            </Alert>
          )}

          <AnalysisStatusPanel
            state={state}
            isReconnecting={polling.isReconnecting}
            hasPersistentError={polling.hasPersistentError}
            onManualPollRetry={polling.manualRetry}
            onRetry={handleRetry}
            onNewAnalysis={handleNewAnalysis}
          />

          {state.phase === 'restoring' ? (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <Skeleton variant="text" />
              <Skeleton variant="text" />
              <Skeleton variant="text" />
              <Skeleton
                variant="rounded"
                sx={{ height: (currentTheme) => currentTheme.spacing(18) }}
              />
              <Skeleton
                variant="rounded"
                sx={{ height: (currentTheme) => currentTheme.spacing(6) }}
              />
            </Box>
          ) : (
            <AnalysisForm
              institutionName={user?.institution_name ?? ''}
              values={values}
              errors={errors}
              isLocked={isLocked}
              isSubmitting={state.phase === 'submitting'}
              countdown={countdown}
              isDailyLimit={isDailyLimit}
              departmentRef={departmentRef}
              moduleRef={moduleRef}
              academicYearRef={academicYearRef}
              onChangeField={handleChangeField}
              onBlurField={handleBlurField}
              onFileSelect={handleFileSelect}
              onSubmit={(e) => {
                void handleSubmit(e);
              }}
            />
          )}
        </CardContent>
      </Card>
    </Container>
  );
}
