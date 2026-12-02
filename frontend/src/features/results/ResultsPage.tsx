// src/features/results/ResultsPage.tsx
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Stack from '@mui/material/Stack';
import ArrowBackOutlined from '@mui/icons-material/ArrowBackOutlined';
import RefreshOutlined from '@mui/icons-material/RefreshOutlined';
import { keyframes } from '@mui/material/styles';
import { useNavigate, useParams } from 'react-router';

import { ApiError } from '@/api/errors';
import { landingMotionTokens, landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';
import { CategoryChart } from './components/CategoryChart';
import { KpiCards } from './components/KpiCards';
import { MissingSkillsTable } from './components/MissingSkillsTable';
import { Recommendations } from './components/Recommendations';
import { ResultsHeader } from './components/ResultsHeader';
import { ResultsSkeleton } from './components/ResultsSkeleton';
import { CoveredSkills, OutdatedSkills } from './components/SkillLists';
import { fieldLabel, formatGapAndCoverage, formatGeneratedAt } from './selectors';
import { useResults } from './useResults';

const resultsEnter = keyframes`
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
`;

export function ResultsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { resultQuery, analysisQuery, valid } = useResults(id);

  const backToDashboard = () => {
    void navigate(id ? `/dashboard?analysis=${encodeURIComponent(id)}` : '/dashboard');
  };

  const renderStateShell = (content: React.ReactNode) => (
    <Box
      sx={{
        minHeight: '100vh',
        background: landingPalette.heroGradient,
        py: { xs: 3, sm: 5 },
        px: 2,
      }}
    >
      <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.results }}>
        {content}
      </Container>
    </Box>
  );

  if (!valid) {
    return renderStateShell(
      <Stack spacing={2} alignItems="flex-start">
        <Alert
          severity="info"
          role="status"
          sx={{
            width: '100%',
            borderRadius: 2.5,
            bgcolor: landingPalette.primarySoft,
            border: 1,
            borderColor: landingPalette.primaryBorder,
          }}
        >
          {fr.results.notFound}
        </Alert>
        <Button
          variant="outlined"
          startIcon={<ArrowBackOutlined fontSize="small" aria-hidden="true" />}
          onClick={() => {
            void navigate('/dashboard');
          }}
        >
          {fr.results.backHome}
        </Button>
      </Stack>,
    );
  }

  if (resultQuery.isLoading || analysisQuery.isLoading) {
    return renderStateShell(<ResultsSkeleton />);
  }

  if (resultQuery.isError) {
    const error = resultQuery.error;
    if (error instanceof ApiError) {
      if (error.status === 404 || error.code === 'ANALYSIS_NOT_FOUND') {
        return renderStateShell(
          <Stack spacing={2} alignItems="flex-start">
            <Alert
              severity="info"
              role="status"
              sx={{
                width: '100%',
                borderRadius: 2.5,
                bgcolor: landingPalette.primarySoft,
                border: 1,
                borderColor: landingPalette.primaryBorder,
              }}
            >
              {fr.results.notFound}
            </Alert>
            <Button
              variant="outlined"
              startIcon={<ArrowBackOutlined fontSize="small" aria-hidden="true" />}
              onClick={() => {
                void navigate('/dashboard');
              }}
            >
              {fr.results.backHome}
            </Button>
          </Stack>,
        );
      }
      if (error.status === 409 || error.code === 'ANALYSIS_NOT_READY') {
        return renderStateShell(
          <Stack spacing={2} alignItems="flex-start">
            <Alert
              severity="info"
              role="status"
              sx={{
                width: '100%',
                borderRadius: 2.5,
                bgcolor: landingPalette.primarySoft,
                border: 1,
                borderColor: landingPalette.primaryBorder,
              }}
            >
              {fr.results.notFinished}
            </Alert>
            <Button
              variant="outlined"
              startIcon={<ArrowBackOutlined fontSize="small" aria-hidden="true" />}
              onClick={() => {
                backToDashboard();
              }}
            >
              {fr.results.back}
            </Button>
          </Stack>,
        );
      }
      if (error.status === 429) {
        const seconds = error.retryAfterSeconds;
        return renderStateShell(
          <Stack spacing={2} alignItems="flex-start">
            <Alert
              severity="warning"
              role="status"
              sx={{
                width: '100%',
                borderRadius: 2.5,
                bgcolor: landingPalette.amberSoft,
                border: 1,
                borderColor: 'warning.light',
              }}
            >
              {seconds !== null
                ? fr.results.rateLimit(new Intl.NumberFormat('fr-FR').format(seconds))
                : fr.results.networkError}
            </Alert>
            <Button
              variant="contained"
              startIcon={<RefreshOutlined fontSize="small" aria-hidden="true" />}
              onClick={() => void resultQuery.refetch()}
            >
              {fr.results.retry}
            </Button>
          </Stack>,
        );
      }
    }
    return renderStateShell(
      <Stack spacing={2} alignItems="flex-start">
        <Alert
          severity="error"
          role="alert"
          sx={{
            width: '100%',
            borderRadius: 2.5,
            bgcolor: landingPalette.roseSoft,
            border: 1,
            borderColor: 'error.light',
          }}
        >
          {fr.results.networkError}
        </Alert>
        <Button
          variant="contained"
          startIcon={<RefreshOutlined fontSize="small" aria-hidden="true" />}
          onClick={() => void resultQuery.refetch()}
        >
          {fr.results.retry}
        </Button>
      </Stack>,
    );
  }

  const status = analysisQuery.data;
  if (status?.status === 'failed') {
    const failureMessage =
      status.error_code && status.error_code in fr.results.failures
        ? fr.results.failures[status.error_code as keyof typeof fr.results.failures]
        : fr.results.failed;
    return renderStateShell(
      <Stack spacing={2} alignItems="flex-start">
        <Alert
          severity="error"
          role="alert"
          sx={{
            width: '100%',
            borderRadius: 2.5,
            bgcolor: landingPalette.roseSoft,
            border: 1,
            borderColor: 'error.light',
          }}
        >
          {failureMessage}
        </Alert>
        <Button
          variant="outlined"
          startIcon={<ArrowBackOutlined fontSize="small" aria-hidden="true" />}
          onClick={() => {
            backToDashboard();
          }}
        >
          {fr.results.back}
        </Button>
      </Stack>,
    );
  }

  const result = resultQuery.data;
  if (!result) return null;

  const analysis = analysisQuery.data;
  const display = formatGapAndCoverage(result.summary.gap_rate);
  const moduleName = analysis?.module_name ?? result.meta.module_name ?? fr.results.title;
  const generatedAt = formatGeneratedAt(result.meta.generated_at);
  const metaLine = fr.results.meta(
    generatedAt || fr.results.title,
    fieldLabel(result.meta.field),
    result.meta.taxonomy_version,
  );

  return renderStateShell(
    <Box
      sx={{
        animation: `${resultsEnter} ${landingMotionTokens.revealDurationMs}ms ${landingMotionTokens.revealEasing} both`,
      }}
    >
      <ResultsHeader
        id={id as string}
        moduleName={moduleName}
        analysis={analysis}
        metaLine={metaLine}
      />
      <KpiCards
        gapLabel={display.gapLabel}
        coverageLabel={display.coverageLabel}
        adsCount={result.meta.ads_count}
        skillsCount={result.summary.syllabus_skills_count}
      />
      <Stack spacing={3.5}>
        <CategoryChart categories={result.by_category} />
        <MissingSkillsTable skills={result.missing} />
        <CoveredSkills skills={result.covered} />
        <OutdatedSkills skills={result.outdated} />
        <Recommendations recommendations={result.recommendations} />
      </Stack>
    </Box>,
  );
}
