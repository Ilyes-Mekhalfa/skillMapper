// src/features/landing/Fields.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import AccountBalanceOutlined from '@mui/icons-material/AccountBalanceOutlined';
import CheckCircleOutlined from '@mui/icons-material/CheckCircleOutlined';
import ComputerOutlined from '@mui/icons-material/ComputerOutlined';
import ScheduleOutlined from '@mui/icons-material/ScheduleOutlined';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

export function Fields() {
  return (
    <LandingSection id="domaines" title={fr.landing.fields.title} tinted>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
          gap: 2.5,
        }}
      >
        <Reveal delayMs={0} hoverCard>
          <Card
            variant="outlined"
            data-landing-card="true"
            sx={{ borderColor: landingPalette.primaryBorder }}
          >
            <CardContent sx={{ p: 3 }}>
              <Stack direction="row" spacing={2} alignItems="center" justifyContent="space-between">
                <Stack direction="row" spacing={2} alignItems="center">
                  <Box
                    sx={{
                      width: 48,
                      height: 48,
                      borderRadius: 2.5,
                      bgcolor: landingPalette.primarySoft,
                      color: landingPalette.primaryVibrant,
                      display: 'grid',
                      placeItems: 'center',
                    }}
                  >
                    <ComputerOutlined aria-hidden="true" />
                  </Box>
                  <Typography variant="h6" component="h3">
                    {fr.landing.fields.it}
                  </Typography>
                </Stack>
                <Chip
                  icon={<CheckCircleOutlined fontSize="small" />}
                  label={fr.landing.fields.available}
                  color="success"
                  variant="outlined"
                  sx={{ bgcolor: landingPalette.tealSoft }}
                />
              </Stack>
            </CardContent>
          </Card>
        </Reveal>

        <Reveal delayMs={landingMotionTokens.stepStaggerMs} hoverCard>
          <Card variant="outlined" data-landing-card="true">
            <CardContent sx={{ p: 3 }}>
              <Stack direction="row" spacing={2} alignItems="center" justifyContent="space-between">
                <Stack direction="row" spacing={2} alignItems="center">
                  <Box
                    sx={{
                      width: 48,
                      height: 48,
                      borderRadius: 2.5,
                      bgcolor: 'background.default',
                      color: 'text.secondary',
                      display: 'grid',
                      placeItems: 'center',
                    }}
                  >
                    <AccountBalanceOutlined aria-hidden="true" />
                  </Box>
                  <Typography variant="h6" component="h3">
                    {fr.landing.fields.economy}
                  </Typography>
                </Stack>
                <Chip
                  icon={<ScheduleOutlined fontSize="small" />}
                  label={fr.landing.fields.comingSoon}
                  variant="outlined"
                />
              </Stack>
            </CardContent>
          </Card>
        </Reveal>
      </Box>
    </LandingSection>
  );
}
