import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';

import { fr } from '@/i18n/fr';

interface KpiCardsProps {
  gapLabel: string;
  coverageLabel: string;
  adsCount: number;
  skillsCount: number;
}

export function KpiCards({ gapLabel, coverageLabel, adsCount, skillsCount }: KpiCardsProps) {
  const items = [
    [fr.results.kpis.gap, gapLabel],
    [fr.results.kpis.coverage, coverageLabel],
    [fr.results.kpis.ads, String(adsCount)],
    [fr.results.kpis.skills, String(skillsCount)],
  ] as const;

  return (
    <Box
      sx={{
        display: 'grid',
        gridTemplateColumns: { xs: 'repeat(2, minmax(0, 1fr))', sm: 'repeat(4, 1fr)' },
        gap: 2,
        mb: 3,
      }}
    >
      {items.map(([label, value]) => (
        <Paper key={label} sx={{ p: 2 }}>
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="h4" component="p" sx={{ overflowWrap: 'anywhere' }}>
              {value}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {label}
            </Typography>
          </Box>
        </Paper>
      ))}
    </Box>
  );
}
