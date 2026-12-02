// src/features/landing/LandingHeader.tsx
import AppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Link from '@mui/material/Link';
import Toolbar from '@mui/material/Toolbar';
import LoginOutlined from '@mui/icons-material/LoginOutlined';
import { Link as RouterLink } from 'react-router';

import { landingPalette, layoutTokens } from '@/app/theme';
import { Logo } from '@/components/Logo';
import { fr } from '@/i18n/fr';

export function LandingHeader() {
  return (
    <AppBar component="header" position="sticky" color="default">
      <Toolbar disableGutters sx={{ minHeight: { xs: 64, sm: 72 } }}>
        <Container
          maxWidth={false}
          sx={{
            maxWidth: layoutTokens.container.landing,
            display: 'grid',
            gridTemplateColumns: {
              xs: 'minmax(0, 1fr) auto',
              sm: 'auto minmax(0, 1fr) auto',
            },
            gridTemplateAreas: {
              xs: '"brand login" "nav nav"',
              sm: '"brand nav login"',
            },
            alignItems: 'center',
            columnGap: { xs: 1.5, sm: 3 },
            rowGap: { xs: 1, sm: 0 },
            py: { xs: 1.25, sm: 0 },
          }}
        >
          <Box sx={{ gridArea: 'brand', minWidth: 0 }}>
            <Logo />
          </Box>

          <Box
            component="nav"
            aria-label={fr.landing.header.navigationLabel}
            sx={{
              gridArea: 'nav',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexWrap: 'wrap',
              gap: { xs: 2.5, sm: 4 },
            }}
          >
            <Link
              href="#comment-ca-marche"
              underline="none"
              sx={{
                color: 'text.secondary',
                fontWeight: 500,
                transition: 'color 150ms ease',
                '&:hover': { color: landingPalette.primaryVibrant },
              }}
            >
              {fr.landing.header.howItWorks}
            </Link>
            <Link
              href="#le-rapport"
              underline="none"
              sx={{
                color: 'text.secondary',
                fontWeight: 500,
                transition: 'color 150ms ease',
                '&:hover': { color: landingPalette.primaryVibrant },
              }}
            >
              {fr.landing.header.report}
            </Link>
          </Box>

          <Button
            component={RouterLink}
            to="/login"
            variant="outlined"
            startIcon={<LoginOutlined fontSize="small" />}
            sx={{
              gridArea: 'login',
              justifySelf: 'end',
              minWidth: 'auto',
              px: { xs: 1.75, sm: 2.5 },
              borderColor: landingPalette.primaryBorder,
              bgcolor: 'background.paper',
              whiteSpace: 'nowrap',
              '&:hover': {
                borderColor: landingPalette.primaryVibrant,
                bgcolor: landingPalette.primarySoft,
              },
            }}
          >
            {fr.landing.header.login}
          </Button>
        </Container>
      </Toolbar>
    </AppBar>
  );
}
