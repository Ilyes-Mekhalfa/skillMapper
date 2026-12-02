/**
 * AnalysisStatusPanel — renders upload progress, active polling progress,
 * failure alert with Retry, and done state with View Results + New Analysis.
 *
 * Accessibility:
 * - Progress bar exposes role="progressbar" and aria-valuenow.
 * - A polite live region announces ONLY step changes (never every % tick).
 */
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import LinearProgress from '@mui/material/LinearProgress';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router';

import type { AnalysisFlowState } from '@/features/analysis/useAnalysisFlow';
import { fr } from '@/i18n/fr';

interface AnalysisStatusPanelProps {
  state: AnalysisFlowState;
  isReconnecting: boolean;
  hasPersistentError: boolean;
  onManualPollRetry: () => void;
  onRetry: () => void;
  onNewAnalysis: () => void;
}

export function AnalysisStatusPanel({
  state,
  isReconnecting,
  hasPersistentError,
  onManualPollRetry,
  onRetry,
  onNewAnalysis,
}: AnalysisStatusPanelProps) {
  if (state.phase === 'restoring' || state.phase === 'idle') {
    return null;
  }

  if (state.phase === 'submitting') {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, mb: 3 }}>
        <Typography variant="subtitle1">
          {fr.dashboard.status.uploading(state.uploadPercent)}
        </Typography>
        <LinearProgress
          variant="determinate"
          value={state.uploadPercent}
          aria-label={fr.dashboard.status.uploading(state.uploadPercent)}
        />
      </Box>
    );
  }

  if (state.phase === 'active') {
    const { analysis, infoMessage } = state;
    const isQueued = analysis.status === 'queued';
    const stepLabel = isQueued
      ? fr.dashboard.status.queued
      : analysis.current_step || fr.dashboard.status.processing;

    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mb: 3 }}>
        {infoMessage && (
          <Alert severity="info" role="status">
            {infoMessage}
          </Alert>
        )}

        {isReconnecting && (
          <Alert severity="warning" role="status">
            {fr.dashboard.status.reconnecting}
          </Alert>
        )}

        {hasPersistentError && (
          <Alert
            severity="error"
            role="alert"
            action={
              <Button color="inherit" size="small" onClick={onManualPollRetry}>
                {fr.dashboard.actions.retry}
              </Button>
            }
          >
            {fr.dashboard.status.pollPersistentError}
          </Alert>
        )}

        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'baseline',
            gap: 2,
          }}
        >
          <Typography variant="subtitle1" aria-live="polite">
            {stepLabel}
          </Typography>
          {!isQueued && (
            <Typography variant="body2" color="text.secondary" aria-hidden="true">
              {`${analysis.progress} %`}
            </Typography>
          )}
        </Box>

        <LinearProgress
          variant={isQueued ? 'indeterminate' : 'determinate'}
          value={isQueued ? undefined : analysis.progress}
          aria-label={stepLabel}
          aria-valuenow={isQueued ? undefined : analysis.progress}
        />
      </Box>
    );
  }

  if (state.phase === 'failed') {
    return (
      <Alert
        severity="error"
        role="alert"
        sx={{ mb: 3 }}
        action={
          <Button color="inherit" size="small" onClick={onRetry}>
            {fr.dashboard.actions.retry}
          </Button>
        }
      >
        {state.errorMessage}
      </Alert>
    );
  }

  if (state.phase === 'done') {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mb: 3 }}>
        <Alert severity="success" role="status">
          <Typography variant="subtitle2">{fr.dashboard.status.doneTitle}</Typography>
          <Typography variant="body2">{fr.dashboard.status.doneMessage}</Typography>
        </Alert>

        <Box
          sx={{
            display: 'flex',
            gap: 1,
            flexWrap: 'wrap',
            flexDirection: { xs: 'column', sm: 'row' },
          }}
        >
          <Button
            component={Link}
            to={`/analyses/${state.analysis.id}/resultat`}
            variant="contained"
          >
            {fr.dashboard.actions.viewResults}
          </Button>
          <Button variant="outlined" onClick={onNewAnalysis}>
            {fr.dashboard.actions.newAnalysis}
          </Button>
        </Box>
      </Box>
    );
  }

  return null;
}
