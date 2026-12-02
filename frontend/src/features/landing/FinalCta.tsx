// src/features/landing/FinalCta.tsx
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import ArrowForwardOutlined from '@mui/icons-material/ArrowForwardOutlined';
import AutoGraphOutlined from '@mui/icons-material/AutoGraphOutlined';
import { Link as RouterLink } from 'react-router';

import { landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { Reveal } from './Reveal';

export function FinalCta() {
  return (
    <Box
      component="section"
      aria-labelledby="landing-final-cta"
      sx={{ bgcolor: 'background.default', py: { xs: 7, md: 9 }, borderTop: 1, borderColor: 'divider' }}
    >
      <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
        <Reveal>
          <Box
            sx={{
              p: { xs: 3.5, sm: 5 },
              borderRadius: 4,
              background: landingPalette.ctaGradient,
              color: 'common.white',
              boxShadow: '0 22px 44px -18px rgba(30, 58, 138, 0.45)',
            }}
          >
            <Stack
              direction={{ xs: 'column', md: 'row' }}
              alignItems={{ xs: 'flex-start', md: 'center' }}
              justifyContent="space-between"
              spacing={3}
            >
              <Stack direction="row" spacing={2.5} alignItems="center">
                <Box
                  sx={{
                    width: 52,
                    height: 52,
                    borderRadius: 3,
                    bgcolor: 'rgba(255, 255, 255, 0.14)',
                    border: '1px solid rgba(255, 255, 255, 0.24)',
                    display: { xs: 'none', sm: 'grid' },
                    placeItems: 'center',
                    flexShrink: 0,
                  }}
                >
                  <AutoGraphOutlined aria-hidden="true" />
                </Box>
                <Typography
                  id="landing-final-cta"
                  variant="h5"
                  component="h2"
                  sx={{ color: 'common.white', maxWidth: '42ch' }}
                >
                  {fr.landing.finalCta.title}
                </Typography>
              </Stack>

              <Button
                component={RouterLink}
                to="/login"
                variant="contained"
                size="large"
                endIcon={<ArrowForwardOutlined fontSize="small" />}
                sx={{
                  bgcolor: 'common.white',
                  color: landingPalette.primaryDark,
                  background: 'none',
                  backgroundColor: '#FFFFFF',
                  boxShadow: '0 8px 20px -6px rgba(15, 23, 42, 0.25)',
                  whiteSpace: 'nowrap',
                  '&:hover': {
                    backgroundColor: landingPalette.primarySoft,
                  },
                }}
              >
                {fr.landing.finalCta.login}
              </Button>
            </Stack>
          </Box>
        </Reveal>
      </Container>
    </Box>
  );
}
