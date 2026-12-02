import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Container from '@mui/material/Container';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link as RouterLink } from 'react-router';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingVisual } from './LandingVisual';
import { Reveal } from './Reveal';

export function FinalCta() {
  return (
    <Reveal>
      <Box
        component="section"
        aria-labelledby="landing-final-cta"
        sx={{ bgcolor: 'background.paper', py: { xs: 6, md: 8 } }}
      >
        <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 0.8fr) minmax(0, 1.2fr)' },
              alignItems: 'center',
              gap: 3,
            }}
          >
            <Reveal>
              <LandingVisual imageKey="finalCta" />
            </Reveal>
            <Reveal>
              <Card variant="outlined" data-landing-card="true">
                <CardContent sx={{ p: { xs: 3, sm: 4 } }}>
                  <Stack
                    direction={{ xs: 'column', sm: 'row' }}
                    alignItems={{ xs: 'flex-start', sm: 'center' }}
                    justifyContent="space-between"
                    spacing={3}
                  >
                    <Typography id="landing-final-cta" variant="h5" component="h2">
                      {fr.landing.finalCta.title}
                    </Typography>
                    <Button component={RouterLink} to="/login" variant="contained">
                      {fr.landing.finalCta.login}
                    </Button>
                  </Stack>
                </CardContent>
              </Card>
            </Reveal>
          </Box>
        </Container>
      </Box>
    </Reveal>
  );
}
