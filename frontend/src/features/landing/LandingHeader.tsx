import AppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Link from '@mui/material/Link';
import Toolbar from '@mui/material/Toolbar';
import { Link as RouterLink } from 'react-router';

import { layoutTokens } from '@/app/theme';
import { Logo } from '@/components/Logo';
import { fr } from '@/i18n/fr';

export function LandingHeader() {
  return (
    <AppBar component="header" position="sticky" color="default">
      <Toolbar disableGutters>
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
            columnGap: { xs: 1, sm: 3 },
            rowGap: { xs: 1, sm: 0 },
            py: { xs: 1, sm: 0 },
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
              gap: { xs: 2, sm: 3 },
            }}
          >
            <Link href="#comment-ca-marche" aria-label={fr.landing.header.howItWorks}>
              {fr.landing.header.howItWorks}
            </Link>
            <Link href="#le-rapport" aria-label={fr.landing.header.report}>
              {fr.landing.header.report}
            </Link>
            <Button
              component={RouterLink}
              to="/login"
              variant="outlined"
              sx={{
                gridArea: 'login',
                minWidth: 'auto',
                px: { xs: 1, sm: 2 },
                whiteSpace: 'nowrap',
              }}
            >
              {fr.landing.header.login}
            </Button>
          </Box>
        </Container>
      </Toolbar>
    </AppBar>
  );
}
