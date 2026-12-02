import { useInfiniteQuery } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Container from '@mui/material/Container';
import List from '@mui/material/List';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import AddCircleOutlineOutlined from '@mui/icons-material/AddCircleOutlineOutlined';
import ExpandMoreOutlined from '@mui/icons-material/ExpandMoreOutlined';
import FolderOpenOutlined from '@mui/icons-material/FolderOpenOutlined';
import RefreshOutlined from '@mui/icons-material/RefreshOutlined';
import { keyframes } from '@mui/material/styles';
import { Link as RouterLink } from 'react-router';

import { analysisKeys, listAnalyses } from '@/api/analyses';
import { landingMotionTokens, landingPalette, layoutTokens } from '@/app/theme';
import { Reveal } from '@/features/landing/Reveal';
import { fr } from '@/i18n/fr';

import { HistoryHeader } from './HistoryHeader';
import { HistoryItem } from './HistoryItem';
import { HistorySkeleton } from './HistorySkeleton';
import { HISTORY_CONFIG } from './historyConfig';

const historyEnter = keyframes`
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
`;

export function HistoryPage() {
  const historyQuery = useInfiniteQuery({
    queryKey: analysisKeys.history(),
    queryFn: ({ pageParam, signal }) =>
      listAnalyses({
        page: pageParam,
        pageSize: HISTORY_CONFIG.pageSize,
        signal,
      }),
    initialPageParam: 1,
    getNextPageParam: (lastPage) =>
      lastPage.page * lastPage.page_size < lastPage.total ? lastPage.page + 1 : undefined,
  });

  const analyses = historyQuery.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <Box
      sx={{
        minHeight: '100vh',
        background: landingPalette.heroGradient,
        py: { xs: 3, sm: 5 },
        px: 2,
      }}
    >
      <Container
        maxWidth={false}
        sx={{
          maxWidth: layoutTokens.container.results,
          animation: `${historyEnter} ${landingMotionTokens.revealDurationMs}ms ${landingMotionTokens.revealEasing} both`,
        }}
      >
        <Stack spacing={3.5}>
          <HistoryHeader />

          {historyQuery.isPending ? (
            <HistorySkeleton />
          ) : historyQuery.isError && !historyQuery.data ? (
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
                {fr.history.loadError}
              </Alert>
              <Button
                variant="outlined"
                startIcon={<RefreshOutlined fontSize="small" aria-hidden="true" />}
                onClick={() => void historyQuery.refetch()}
                disabled={historyQuery.isFetching}
              >
                {fr.history.retry}
              </Button>
            </Stack>
          ) : analyses.length === 0 ? (
            <Card
              variant="outlined"
              sx={{
                borderRadius: 3.5,
                borderColor: landingPalette.primaryBorder,
                textAlign: 'center',
              }}
            >
              <CardContent sx={{ py: 5, px: 3 }}>
                <Stack spacing={2} alignItems="center">
                  <Box
                    aria-hidden="true"
                    sx={{
                      width: 52,
                      height: 52,
                      borderRadius: 3,
                      bgcolor: landingPalette.primarySoft,
                      color: landingPalette.primaryVibrant,
                      display: 'grid',
                      placeItems: 'center',
                    }}
                  >
                    <FolderOpenOutlined />
                  </Box>
                  <Typography variant="body1" color="text.secondary">
                    {fr.history.empty}
                  </Typography>
                  <Button
                    component={RouterLink}
                    to="/dashboard"
                    variant="contained"
                    startIcon={<AddCircleOutlineOutlined fontSize="small" aria-hidden="true" />}
                  >
                    {fr.history.launchAnalysis}
                  </Button>
                </Stack>
              </CardContent>
            </Card>
          ) : (
            <Stack spacing={2.5}>
              <List disablePadding sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                {analyses.map((analysis, index) => (
                  <Reveal key={analysis.id} delayMs={index * landingMotionTokens.stepStaggerMs}>
                    <HistoryItem analysis={analysis} />
                  </Reveal>
                ))}
              </List>

              {historyQuery.isFetchNextPageError && (
                <Alert
                  severity="error"
                  role="alert"
                  sx={{
                    borderRadius: 2.5,
                    bgcolor: landingPalette.roseSoft,
                    border: 1,
                    borderColor: 'error.light',
                  }}
                >
                  {fr.history.loadMoreError}
                </Alert>
              )}

              {historyQuery.hasNextPage && (
                <Box display="flex" justifyContent="center" pt={0.5}>
                  <Button
                    variant="outlined"
                    size="large"
                    startIcon={
                      historyQuery.isFetchNextPageError ? (
                        <RefreshOutlined fontSize="small" aria-hidden="true" />
                      ) : (
                        <ExpandMoreOutlined fontSize="small" aria-hidden="true" />
                      )
                    }
                    onClick={() => void historyQuery.fetchNextPage()}
                    disabled={historyQuery.isFetchingNextPage}
                    sx={{
                      bgcolor: 'background.paper',
                      borderColor: landingPalette.primaryBorder,
                      '&:hover': {
                        borderColor: landingPalette.primaryVibrant,
                        bgcolor: landingPalette.primarySoft,
                      },
                    }}
                  >
                    {historyQuery.isFetchingNextPage
                      ? fr.history.loadingMore
                      : historyQuery.isFetchNextPageError
                        ? fr.history.retry
                        : fr.history.loadMore}
                  </Button>
                </Box>
              )}
            </Stack>
          )}
        </Stack>
      </Container>
    </Box>
  );
}
