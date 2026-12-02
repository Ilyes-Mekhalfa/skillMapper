import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import Skeleton from '@mui/material/Skeleton';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function ResultsSkeleton() {
  return (
    <Box aria-busy="true" aria-label={fr.results.loading}>
      <Skeleton variant="text" width="52%" height={48} sx={{ mb: 1 }} />
      <Skeleton variant="text" width="78%" height={24} sx={{ mb: 3 }} />
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' },
          gap: 2,
          mb: 3,
        }}
      >
        {[0, 1, 2, 3].map((item) => (
          <Card key={item} sx={{ p: 2 }}>
            <Skeleton variant="text" width="70%" />
            <Skeleton variant="text" width="45%" height={44} />
            <Skeleton variant="text" width="90%" />
          </Card>
        ))}
      </Box>
      <Skeleton variant="rounded" height={layoutTokens.chart.minimumHeight} sx={{ mb: 3 }} />
      <Skeleton variant="rounded" height={layoutTokens.chart.minimumHeight} />
    </Box>
  );
}
