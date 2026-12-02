import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import AccountBalanceOutlined from '@mui/icons-material/AccountBalanceOutlined';
import ComputerOutlined from '@mui/icons-material/ComputerOutlined';

import { landingMotionTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

export function Fields() {
  return (
    <LandingSection id="domaines" title={fr.landing.fields.title}>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
          gap: 2,
        }}
      >
        <Reveal delayMs={0}>
          <Card variant="outlined" data-landing-card="true">
            <CardContent sx={{ p: 3 }}>
              <Stack direction="row" spacing={2} alignItems="center">
                <ComputerOutlined aria-hidden="true" color="primary" />
                <Box>
                  <Typography variant="h6" component="h3">
                    {fr.landing.fields.it}
                  </Typography>
                  <Typography variant="body2" color="primary">
                    {fr.landing.fields.available}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Reveal>
        <Reveal delayMs={landingMotionTokens.stepStaggerMs}>
          <Card variant="outlined" data-landing-card="true">
            <CardContent sx={{ p: 3 }}>
              <Stack direction="row" spacing={2} alignItems="center">
                <AccountBalanceOutlined aria-hidden="true" color="action" />
                <Box>
                  <Typography variant="h6" component="h3">
                    {fr.landing.fields.economy}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {fr.landing.fields.comingSoon}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Reveal>
      </Box>
    </LandingSection>
  );
}
