import { useInfiniteQuery } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Link from '@mui/material/Link';
import List from '@mui/material/List';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link as RouterLink } from 'react-router';

import { analysisKeys, listAnalyses } from '@/api/analyses';
import { fr } from '@/i18n/fr';

import { HistoryItem } from './HistoryItem';
import { HISTORY_CONFIG } from './historyConfig';

function HistorySkeleton() {
  return (
    <Stack spacing={2} role="status" aria-label={fr.history.loading}>
      {Array.from({ length: 4 }, (_, index) => (
        <Paper key={index} variant="outlined" sx={{ p: 2 }}>
          <Skeleton variant="text" width="38%" height={30} />
          <Skeleton variant="text" width="24%" />
          <Skeleton variant="rounded" width="100%" height={28} sx={{ mt: 1 }} />
        </Paper>
      ))}
    </Stack>
  );
}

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
    <Stack spacing={3}>
      <Box
        component="header"
        sx={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 2,
        }}
      >
        <Typography variant="h4" component="h1">
          {fr.history.title}
        </Typography>
        <Link component={RouterLink} to="/dashboard" underline="hover">
          {fr.history.backToDashboard}
        </Link>
      </Box>

      {historyQuery.isPending ? (
        <HistorySkeleton />
      ) : historyQuery.isError && !historyQuery.data ? (
        <Stack spacing={2} alignItems="flex-start">
          <Alert severity="error" role="alert">
            {fr.history.loadError}
          </Alert>
          <Button
            variant="outlined"
            onClick={() => void historyQuery.refetch()}
            disabled={historyQuery.isFetching}
          >
            {fr.history.retry}
          </Button>
        </Stack>
      ) : analyses.length === 0 ? (
        <Stack spacing={2} alignItems="flex-start">
          <Typography variant="body1">{fr.history.empty}</Typography>
          <Button component={RouterLink} to="/dashboard" variant="contained">
            {fr.history.launchAnalysis}
          </Button>
        </Stack>
      ) : (
        <Stack spacing={2}>
          <Paper variant="outlined">
            <List disablePadding>
              {analyses.map((analysis) => (
                <HistoryItem key={analysis.id} analysis={analysis} />
              ))}
            </List>
          </Paper>

          {historyQuery.isFetchNextPageError && (
            <Alert severity="error" role="alert">
              {fr.history.loadMoreError}
            </Alert>
          )}

          {historyQuery.hasNextPage && (
            <Box display="flex" justifyContent="center">
              <Button
                variant="outlined"
                onClick={() => void historyQuery.fetchNextPage()}
                disabled={historyQuery.isFetchingNextPage}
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
  );
}
