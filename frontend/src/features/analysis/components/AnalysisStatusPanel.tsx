import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import LinearProgress from '@mui/material/LinearProgress';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import AddCircleOutlineOutlined from '@mui/icons-material/AddCircleOutlineOutlined';
import AssessmentOutlined from '@mui/icons-material/AssessmentOutlined';
import AutorenewOutlined from '@mui/icons-material/AutorenewOutlined';
import CheckCircleOutlineOutlined from '@mui/icons-material/CheckCircleOutlineOutlined';
import CloudUploadOutlined from '@mui/icons-material/CloudUploadOutlined';
import ErrorOutlineOutlined from '@mui/icons-material/ErrorOutlineOutlined';
import { Link } from 'react-router';

import { landingPalette } from '@/app/theme';
import type { AnalysisFlowState } from '@/features/analysis/useAnalysisFlow';
import { fr } from '@/i18n/fr';
import type { AnalysisRead } from '@/types/api';

interface AnalysisStatusPanelProps {
  state: AnalysisFlowState;
  isReconnecting: boolean;
  hasPersistentError: boolean;
  onManualPollRetry: () => void;
  onRetry: () => void;
  onNewAnalysis: () => void;
}

const progressBarSx = {
  height: 8,
  borderRadius: 99,
  '& .MuiLinearProgress-bar': {
    borderRadius: 99,
    background: `linear-gradient(90deg, ${landingPalette.primaryVibrant} 0%, ${landingPalette.teal} 100%)`,
  },
} as const;

function UploadingStatus({ percent }: { percent: number }) {
  return (
    <Box
      sx={{
        p: 2.5,
        mb: 3,
        borderRadius: 2.5,
        bgcolor: landingPalette.primarySoft,
        border: 1,
        borderColor: landingPalette.primaryBorder,
        display: 'flex',
        flexDirection: 'column',
        gap: 1.5,
      }}
    >
      <Stack direction="row" spacing={1.25} alignItems="center">
        <CloudUploadOutlined
          fontSize="small"
          aria-hidden="true"
          sx={{ color: landingPalette.primaryVibrant }}
        />
        <Typography variant="subtitle1" fontWeight={600}>
          {fr.dashboard.status.uploading(percent)}
        </Typography>
      </Stack>
      <LinearProgress
        variant="determinate"
        value={percent}
        aria-label={fr.dashboard.status.uploading(percent)}
        sx={{ ...progressBarSx, bgcolor: 'background.paper' }}
      />
    </Box>
  );
}

function ActiveStatus({
  analysis,
  infoMessage,
  isReconnecting,
  hasPersistentError,
  onManualPollRetry,
}: {
  analysis: AnalysisRead;
  infoMessage?: string | null;
  isReconnecting: boolean;
  hasPersistentError: boolean;
  onManualPollRetry: () => void;
}) {
  const isQueued = analysis.status === 'queued';
  const stepLabel = isQueued
    ? fr.dashboard.status.queued
    : analysis.current_step || fr.dashboard.status.processing;

  return (
    <Box
      sx={{
        p: 2.5,
        mb: 3,
        borderRadius: 2.5,
        bgcolor: 'background.default',
        border: 1,
        borderColor: landingPalette.primaryBorder,
        display: 'flex',
        flexDirection: 'column',
        gap: 2,
      }}
    >
      {infoMessage && (
        <Alert
          severity="info"
          role="status"
          sx={{
            borderRadius: 2,
            bgcolor: landingPalette.primarySoft,
            border: 1,
            borderColor: landingPalette.primaryBorder,
          }}
        >
          {infoMessage}
        </Alert>
      )}

      {isReconnecting && (
        <Alert
          severity="warning"
          role="status"
          sx={{
            borderRadius: 2,
            bgcolor: landingPalette.amberSoft,
            border: 1,
            borderColor: 'warning.light',
          }}
        >
          {fr.dashboard.status.reconnecting}
        </Alert>
      )}

      {hasPersistentError && (
        <Alert
          severity="error"
          role="alert"
          sx={{
            borderRadius: 2,
            bgcolor: landingPalette.roseSoft,
            border: 1,
            borderColor: 'error.light',
          }}
          action={
            <Button color="inherit" size="small" onClick={onManualPollRetry}>
              {fr.dashboard.actions.retry}
            </Button>
          }
        >
          {fr.dashboard.status.pollPersistentError}
        </Alert>
      )}

      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 2 }}>
        <Stack direction="row" spacing={1.25} alignItems="center">
          <AutorenewOutlined fontSize="small" aria-hidden="true" sx={{ color: landingPalette.teal }} />
          <Typography variant="subtitle1" fontWeight={600} aria-live="polite">
            {stepLabel}
          </Typography>
        </Stack>
        {!isQueued && (
          <Typography
            variant="body2"
            fontWeight={700}
            aria-hidden="true"
            sx={{
              px: 1.25,
              py: 0.25,
              borderRadius: 99,
              bgcolor: landingPalette.tealSoft,
              color: landingPalette.teal,
            }}
          >
            {`${analysis.progress} %`}
          </Typography>
        )}
      </Box>

      <LinearProgress
        variant={isQueued ? 'indeterminate' : 'determinate'}
        value={isQueued ? undefined : analysis.progress}
        aria-label={stepLabel}
        aria-valuenow={isQueued ? undefined : analysis.progress}
        sx={{ ...progressBarSx, bgcolor: landingPalette.track }}
      />
    </Box>
  );
}

function DoneStatus({ analysisId, onNewAnalysis }: { analysisId: string; onNewAnalysis: () => void }) {
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mb: 3 }}>
      <Alert
        severity="success"
        role="status"
        icon={<CheckCircleOutlineOutlined fontSize="small" />}
        sx={{
          borderRadius: 2.5,
          bgcolor: landingPalette.tealSoft,
          border: 1,
          borderColor: landingPalette.tealBorder,
        }}
      >
        <Typography variant="subtitle2" fontWeight={700}>
          {fr.dashboard.status.doneTitle}
        </Typography>
        <Typography variant="body2">{fr.dashboard.status.doneMessage}</Typography>
      </Alert>

      <Box
        sx={{
          display: 'flex',
          gap: 1.5,
          flexWrap: 'wrap',
          flexDirection: { xs: 'column', sm: 'row' },
        }}
      >
        <Button
          component={Link}
          to={`/analyses/${analysisId}/resultat`}
          variant="contained"
          startIcon={<AssessmentOutlined fontSize="small" aria-hidden="true" />}
        >
          {fr.dashboard.actions.viewResults}
        </Button>
        <Button
          variant="outlined"
          onClick={onNewAnalysis}
          startIcon={<AddCircleOutlineOutlined fontSize="small" aria-hidden="true" />}
          sx={{
            borderColor: landingPalette.primaryBorder,
            '&:hover': {
              borderColor: landingPalette.primaryVibrant,
              bgcolor: landingPalette.primarySoft,
            },
          }}
        >
          {fr.dashboard.actions.newAnalysis}
        </Button>
      </Box>
    </Box>
  );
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
    return <UploadingStatus percent={state.uploadPercent} />;
  }

  if (state.phase === 'active') {
    return (
      <ActiveStatus
        analysis={state.analysis}
        infoMessage={state.infoMessage}
        isReconnecting={isReconnecting}
        hasPersistentError={hasPersistentError}
        onManualPollRetry={onManualPollRetry}
      />
    );
  }

  if (state.phase === 'failed') {
    return (
      <Alert
        severity="error"
        role="alert"
        icon={<ErrorOutlineOutlined fontSize="small" />}
        sx={{
          mb: 3,
          borderRadius: 2.5,
          bgcolor: landingPalette.roseSoft,
          border: 1,
          borderColor: 'error.light',
        }}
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
    return <DoneStatus analysisId={state.analysis.id} onNewAnalysis={onNewAnalysis} />;
  }

  return null;
}
