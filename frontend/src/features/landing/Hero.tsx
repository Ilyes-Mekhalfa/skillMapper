// src/features/landing/Hero.tsx
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import ArrowForwardOutlined from '@mui/icons-material/ArrowForwardOutlined';
import PlayCircleOutlineOutlined from '@mui/icons-material/PlayCircleOutlineOutlined';
import { Link as RouterLink } from 'react-router';

import { landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { ExampleReport } from './ExampleReport';
import { Reveal } from './Reveal';

export function Hero() {
  return (
    <Box
      component="section"
      aria-labelledby="landing-title"
      sx={{
        py: { xs: 7, md: 10 },
        background: landingPalette.heroGradient,
      }}
    >
      <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1.08fr) minmax(0, 0.92fr)' },
            alignItems: 'center',
            gap: { xs: 5, md: 7 },
          }}
        >
          <Reveal>
            <Box>
              <Typography
                id="landing-title"
                variant="h1"
                component="h1"
                sx={{
                  fontSize: { xs: '1.85rem', sm: '2.25rem', md: '2.55rem' },
                  lineHeight: 1.2,
                  color: 'text.primary',
                }}
              >
                {fr.landing.hero.title}
              </Typography>
              <Typography
                variant="body1"
                color="text.secondary"
                sx={{ mt: 2.5, fontSize: { xs: '1rem', md: '1.08rem' }, maxWidth: '54ch' }}
              >
                {fr.landing.hero.subtitle}
              </Typography>
              <Stack
                direction={{ xs: 'column', sm: 'row' }}
                alignItems={{ xs: 'stretch', sm: 'center' }}
                spacing={2.5}
                sx={{ mt: 4 }}
              >
                <Button
                  component={RouterLink}
                  to="/login"
                  variant="contained"
                  size="large"
                  endIcon={<ArrowForwardOutlined fontSize="small" />}
                >
                  {fr.landing.hero.login}
                </Button>
                <Link
                  href="#comment-ca-marche"
                  aria-label={fr.landing.hero.howItWorksAria}
                  underline="none"
                  sx={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 1,
                    px: 2,
                    py: 1.25,
                    borderRadius: 2.5,
                    fontWeight: 600,
                    color: landingPalette.primary,
                    bgcolor: landingPalette.primarySoft,
                    border: 1,
                    borderColor: landingPalette.primaryBorder,
                    transition: 'background-color 160ms ease, transform 160ms ease',
                    '&:hover': {
                      bgcolor: '#DBEAFE',
                      transform: 'translateY(-1px)',
                    },
                  }}
                >
                  <PlayCircleOutlineOutlined fontSize="small" aria-hidden="true" />
                  <span>{fr.landing.hero.howItWorks}</span>
                </Link>
              </Stack>
            </Box>
          </Reveal>

          <Reveal delayMs={120} hoverCard>
            <ExampleReport />
          </Reveal>
        </Box>
      </Container>
    </Box>
  );
}
