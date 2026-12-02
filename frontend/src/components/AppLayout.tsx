/**
 * AppLayout — the main shell for authenticated pages.
 * Contains: AppBar with Logo + user name + logout button, main landmark,
 * and a responsive Container for page content.
 */
import { useState } from 'react';
import AppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Link from '@mui/material/Link';
import Toolbar from '@mui/material/Toolbar';
import Typography from '@mui/material/Typography';
import { Link as RouterLink, Outlet, useLocation } from 'react-router';

import { useAuth } from '@/features/auth/useAuth';
import { Logo } from '@/components/Logo';
import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function AppLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [loggingOut, setLoggingOut] = useState(false);

  const handleLogout = () => {
    setLoggingOut(true);
    void logout().finally(() => {
      setLoggingOut(false);
    });
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <AppBar position="static" color="default">
        <Toolbar disableGutters>
          <Container
            maxWidth="lg"
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'flex-end',
              flexWrap: { xs: 'wrap', sm: 'nowrap' },
              gap: 1,
              minWidth: 0,
              py: { xs: 1, sm: 0 },
            }}
          >
            <Link
              component={RouterLink}
              to="/dashboard"
              aria-label={fr.nav.dashboard}
              color="inherit"
              underline="none"
              sx={{ flexGrow: 1, flexBasis: { xs: '100%', sm: 'auto' }, minWidth: 0 }}
            >
              <Logo />
            </Link>
            {user && (
              <Typography
                variant="body2"
                sx={{
                  maxWidth: {
                    xs: layoutTokens.headerUserWidth.mobile,
                    sm: layoutTokens.headerUserWidth.desktop,
                  },
                  ml: { xs: 'auto', sm: 0 },
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap',
                  flexShrink: 1,
                }}
              >
                {user.full_name}
              </Typography>
            )}
            <Button
              component={RouterLink}
              to="/historique"
              variant="text"
              aria-current={location.pathname === '/historique' ? 'page' : undefined}
              sx={{ minWidth: 'auto', px: { xs: 1, sm: 2 }, whiteSpace: 'nowrap' }}
            >
              {fr.nav.history}
            </Button>
            <Button
              variant="text"
              onClick={handleLogout}
              disabled={loggingOut}
              aria-label={loggingOut ? fr.auth.loggingOut : fr.auth.logout}
              sx={{ minWidth: 'auto', px: { xs: 1, sm: 2 }, whiteSpace: 'nowrap' }}
            >
              {loggingOut ? fr.auth.loggingOut : fr.auth.logout}
            </Button>
          </Container>
        </Toolbar>
      </AppBar>
      <Box component="main" sx={{ flexGrow: 1, py: 4 }}>
        <Container maxWidth="lg">
          <Outlet />
        </Container>
      </Box>
    </Box>
  );
}
