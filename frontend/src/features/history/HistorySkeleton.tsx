import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';

import { landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function HistorySkeleton() {
  return (
    <Stack spacing={2} role="status" aria-label={fr.history.loading}>
      {Array.from({ length: 3 }, (_, index) => (
        <Card
          key={index}
          variant="outlined"
          sx={{ borderRadius: 3, borderColor: landingPalette.divider }}
        >
          <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
            <Skeleton variant="text" width="42%" height={28} />
            <Skeleton variant="text" width="28%" height={20} />
            <Skeleton variant="rounded" width="100%" height={44} sx={{ mt: 2, borderRadius: 2 }} />
          </CardContent>
        </Card>
      ))}
    </Stack>
  );
}
