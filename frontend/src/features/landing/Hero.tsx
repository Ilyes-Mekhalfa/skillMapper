import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link as RouterLink } from 'react-router';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { ExampleReport } from './ExampleReport';
import { LandingVisual } from './LandingVisual';
import { Reveal } from './Reveal';

export function Hero() {
  return (
    <Reveal>
      <Box component="section" aria-labelledby="landing-title" sx={{ py: { xs: 6, md: 8 } }}>
        <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) minmax(0, 0.8fr)' },
              alignItems: 'center',
              gap: { xs: 4, md: 6 },
            }}
          >
            <Box>
              <Typography id="landing-title" variant="h1" component="h1">
                {fr.landing.hero.title}
              </Typography>
              <Typography variant="body1" color="text.secondary" sx={{ mt: 2 }}>
                {fr.landing.hero.subtitle}
              </Typography>
              <Stack
                direction={{ xs: 'column', sm: 'row' }}
                alignItems={{ xs: 'stretch', sm: 'center' }}
                spacing={2}
                sx={{ mt: 3 }}
              >
                <Button component={RouterLink} to="/login" variant="contained">
                  {fr.landing.hero.login}
                </Button>
                <Link href="#comment-ca-marche" aria-label={fr.landing.hero.howItWorksAria}>
                  {fr.landing.hero.howItWorks}
                </Link>
              </Stack>
            </Box>
            <Stack spacing={2}>
              <Reveal>
                <LandingVisual imageKey="hero" />
              </Reveal>
              <Reveal hoverCard>
                <ExampleReport />
              </Reveal>
            </Stack>
          </Box>
        </Container>
      </Box>
    </Reveal>
  );
}
