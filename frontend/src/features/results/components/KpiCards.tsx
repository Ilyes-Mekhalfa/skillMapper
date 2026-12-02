// src/features/results/components/KpiCards.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import CheckCircleOutlineOutlined from '@mui/icons-material/CheckCircleOutlineOutlined';
import PsychologyOutlined from '@mui/icons-material/PsychologyOutlined';
import TrendingDownOutlined from '@mui/icons-material/TrendingDownOutlined';
import WorkOutlineOutlined from '@mui/icons-material/WorkOutlineOutlined';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { Reveal } from '@/features/landing/Reveal';
import { fr } from '@/i18n/fr';

interface KpiCardsProps {
  gapLabel: string;
  coverageLabel: string;
  adsCount: number;
  skillsCount: number;
}

export function KpiCards({ gapLabel, coverageLabel, adsCount, skillsCount }: KpiCardsProps) {
  const items = [
    {
      label: fr.results.kpis.gap,
      value: gapLabel,
      Icon: TrendingDownOutlined,
      bg: landingPalette.roseSoft,
      color: landingPalette.rose,
      border: '#FECACA',
    },
    {
      label: fr.results.kpis.coverage,
      value: coverageLabel,
      Icon: CheckCircleOutlineOutlined,
      bg: landingPalette.tealSoft,
      color: landingPalette.teal,
      border: landingPalette.tealBorder,
    },
    {
      label: fr.results.kpis.ads,
      value: String(adsCount),
      Icon: WorkOutlineOutlined,
      bg: landingPalette.primarySoft,
      color: landingPalette.primaryVibrant,
      border: landingPalette.primaryBorder,
    },
    {
      label: fr.results.kpis.skills,
      value: String(skillsCount),
      Icon: PsychologyOutlined,
      bg: landingPalette.amberSoft,
      color: landingPalette.amber,
      border: '#FDE68A',
    },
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
      {items.map(({ label, value, Icon, bg, color, border }, index) => (
        <Reveal key={label} delayMs={index * landingMotionTokens.stepStaggerMs} hoverCard>
          <Card
            variant="outlined"
            data-landing-card="true"
            sx={{
              height: '100%',
              borderRadius: 3,
              borderColor: border,
            }}
          >
            <CardContent sx={{ p: 2.5 }}>
              <Stack spacing={1.5}>
                <Box
                  aria-hidden="true"
                  sx={{
                    width: 38,
                    height: 38,
                    borderRadius: 2,
                    bgcolor: bg,
                    color,
                    display: 'grid',
                    placeItems: 'center',
                  }}
                >
                  <Icon fontSize="small" />
                </Box>
                <Box sx={{ minWidth: 0 }}>
                  <Typography
                    variant="h4"
                    component="p"
                    sx={{ fontWeight: 800, color: 'text.primary', overflowWrap: 'anywhere' }}
                  >
                    {value}
                  </Typography>
                  <Typography variant="caption" fontWeight={600} color="text.secondary">
                    {label}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Reveal>
      ))}
    </Box>
  );
}
