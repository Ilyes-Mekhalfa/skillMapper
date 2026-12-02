import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import { useNavigate, useParams } from 'react-router';

import { ApiError } from '@/api/errors';
import { fr } from '@/i18n/fr';
import { formatGapAndCoverage, fieldLabel, formatGeneratedAt } from './selectors';
import { useResults } from './useResults';
import { ResultsHeader } from './components/ResultsHeader';
import { ResultsSkeleton } from './components/ResultsSkeleton';
import { KpiCards } from './components/KpiCards';
import { CategoryChart } from './components/CategoryChart';
import { MissingSkillsTable } from './components/MissingSkillsTable';
import { CoveredSkills, OutdatedSkills } from './components/SkillLists';
import { Recommendations } from './components/Recommendations';

export function ResultsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { resultQuery, analysisQuery, valid } = useResults(id);

  const backToDashboard = () => {
    void navigate(id ? `/dashboard?analysis=${encodeURIComponent(id)}` : '/dashboard');
  };

  if (!valid) {
    return (
      <Stack spacing={2}>
        <Alert severity="info" role="status">
          {fr.results.notFound}
        </Alert>
        <Button
          variant="outlined"
          onClick={() => {
            void navigate('/dashboard');
          }}
        >
          {fr.results.backHome}
        </Button>
      </Stack>
    );
  }

  if (resultQuery.isLoading || analysisQuery.isLoading) {
    return <ResultsSkeleton />;
  }

  if (resultQuery.isError) {
    const error = resultQuery.error;
    if (error instanceof ApiError) {
      if (error.status === 404 || error.code === 'ANALYSIS_NOT_FOUND') {
        return (
          <Stack spacing={2}>
            <Alert severity="info" role="status">
              {fr.results.notFound}
            </Alert>
            <Button
              variant="outlined"
              onClick={() => {
                void navigate('/dashboard');
              }}
            >
              {fr.results.backHome}
            </Button>
          </Stack>
        );
      }
      if (error.status === 409 || error.code === 'ANALYSIS_NOT_READY') {
        return (
          <Stack spacing={2}>
            <Alert severity="info" role="status">
              {fr.results.notFinished}
            </Alert>
            <Button
              variant="outlined"
              onClick={() => {
                backToDashboard();
              }}
            >
              {fr.results.back}
            </Button>
          </Stack>
        );
      }
      if (error.status === 429) {
        const seconds = error.retryAfterSeconds;
        return (
          <Stack spacing={2}>
            <Alert severity="warning" role="status">
              {seconds !== null
                ? fr.results.rateLimit(new Intl.NumberFormat('fr-FR').format(seconds))
                : fr.results.networkError}
            </Alert>
            <Button variant="contained" onClick={() => void resultQuery.refetch()}>
              {fr.results.retry}
            </Button>
          </Stack>
        );
      }
    }
    return (
      <Stack spacing={2}>
        <Alert severity="error" role="alert">
          {fr.results.networkError}
        </Alert>
        <Button variant="contained" onClick={() => void resultQuery.refetch()}>
          {fr.results.retry}
        </Button>
      </Stack>
    );
  }

  const status = analysisQuery.data;
  if (status?.status === 'failed') {
    const failureMessage =
      status.error_code && status.error_code in fr.results.failures
        ? fr.results.failures[status.error_code as keyof typeof fr.results.failures]
        : fr.results.failed;
    return (
      <Stack spacing={2}>
        <Alert severity="error" role="alert">
          {failureMessage}
        </Alert>
        <Button
          variant="outlined"
          onClick={() => {
            backToDashboard();
          }}
        >
          {fr.results.back}
        </Button>
      </Stack>
    );
  }

  if (analysisQuery.isError) {
    // The result is required, but form metadata is optional for rendering.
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

  return (
    <Box>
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
      <Stack spacing={3}>
        <CategoryChart categories={result.by_category} />
        <MissingSkillsTable skills={result.missing} />
        <CoveredSkills skills={result.covered} />
        <OutdatedSkills skills={result.outdated} />
        <Recommendations recommendations={result.recommendations} />
      </Stack>
    </Box>
  );
}
