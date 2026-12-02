// src/features/results/components/ResultsSkeleton.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Skeleton from '@mui/material/Skeleton';

import { landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function ResultsSkeleton() {
  return (
    <Box aria-busy="true" aria-label={fr.results.loading}>
      <Skeleton variant="rounded" height={124} sx={{ mb: 3, borderRadius: 3.5 }} />
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', sm: 'repeat(4, 1fr)' },
          gap: 2,
          mb: 3,
        }}
      >
        {[0, 1, 2, 3].map((item) => (
          <Card
            key={item}
            variant="outlined"
            sx={{ borderRadius: 3, borderColor: landingPalette.divider }}
          >
            <CardContent sx={{ p: 2.5 }}>
              <Skeleton variant="rounded" width={38} height={38} sx={{ mb: 1.5, borderRadius: 2 }} />
              <Skeleton variant="text" width="55%" height={36} />
              <Skeleton variant="text" width="75%" />
            </CardContent>
          </Card>
        ))}
      </Box>
      <Skeleton
        variant="rounded"
        height={layoutTokens.chart.minimumHeight}
        sx={{ mb: 3, borderRadius: 3 }}
      />
      <Skeleton variant="rounded" height={layoutTokens.chart.minimumHeight} sx={{ borderRadius: 3 }} />
    </Box>
  );
}
