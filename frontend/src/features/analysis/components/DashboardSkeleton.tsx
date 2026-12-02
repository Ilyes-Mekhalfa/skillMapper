import Box from '@mui/material/Box';
import Skeleton from '@mui/material/Skeleton';

export function DashboardSkeleton() {
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Skeleton variant="rounded" height={56} />
      <Skeleton variant="rounded" height={56} />
      <Skeleton variant="rounded" height={56} />
      <Skeleton
        variant="rounded"
        sx={{ height: (currentTheme) => currentTheme.spacing(18) }}
      />
      <Skeleton
        variant="rounded"
        sx={{ height: (currentTheme) => currentTheme.spacing(6) }}
      />
    </Box>
  );
}
