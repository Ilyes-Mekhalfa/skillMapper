/**
 * LoginPage — vertically centered login card with cobalt/teal styling,
 * subtle motion, and session-expired notice when redirected with reason="session_expired".
 */
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Container from '@mui/material/Container';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import ArrowBackOutlined from '@mui/icons-material/ArrowBackOutlined';
import InfoOutlined from '@mui/icons-material/InfoOutlined';
import LockOutlined from '@mui/icons-material/LockOutlined';
import { keyframes } from '@mui/material/styles';
import { Link as RouterLink, useLocation } from 'react-router';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { useAuth } from '@/features/auth/useAuth';
import { LoginForm } from '@/features/auth/login/LoginForm';
import { fr } from '@/i18n/fr';

const loginCardEnter = keyframes`
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
`;

function hasSessionExpiredReason(state: unknown): boolean {
  if (typeof state !== 'object' || state === null) {
    return false;
  }
  return (state as Record<string, unknown>)['reason'] === 'session_expired';
}

export function LoginPage() {
  const { sessionExpired } = useAuth();
  const location = useLocation();
  const showSessionExpired = sessionExpired || hasSessionExpiredReason(location.state);

  return (
    <Box
      component="main"
      sx={{
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        background: landingPalette.heroGradient,
        px: 2,
        py: 4,
      }}
    >
      <Container maxWidth="xs" disableGutters>
        <Box sx={{ mb: 2 }}>
          <Link
            component={RouterLink}
            to="/"
            underline="none"
            sx={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 0.75,
              fontSize: '0.9375rem',
              fontWeight: 500,
              color: 'text.secondary',
              transition: `color 160ms ${landingMotionTokens.revealEasing}, transform 160ms ${landingMotionTokens.revealEasing}`,
              '&:hover': {
                color: landingPalette.primaryVibrant,
                transform: 'translateX(-2px)',
              },
            }}
          >
            <ArrowBackOutlined fontSize="small" aria-hidden="true" />
            <span>{fr.common.backHome}</span>
          </Link>
        </Box>

        <Card
          data-landing-reveal="true"
          data-landing-card="true"
          sx={{
            position: 'relative',
            overflow: 'hidden',
            borderRadius: 3.5,
            borderColor: landingPalette.primaryBorder,
            boxShadow: '0 22px 48px -18px rgba(30, 64, 175, 0.2)',
            animation: `${loginCardEnter} ${landingMotionTokens.revealDurationMs}ms ${landingMotionTokens.revealEasing} both`,
            '&::before': {
              content: '""',
              display: 'block',
              height: 5,
              background: `linear-gradient(90deg, ${landingPalette.primaryVibrant} 0%, ${landingPalette.teal} 100%)`,
            },
          }}
        >
          <CardContent sx={{ p: { xs: 3, sm: 3.5 } }}>
            <Stack spacing={1.5} sx={{ mb: 3 }}>
              <Stack direction="row" spacing={1.5} alignItems="center">
                <Box
                  aria-hidden="true"
                  sx={{
                    width: 42,
                    height: 42,
                    borderRadius: 2.5,
                    background: `linear-gradient(135deg, ${landingPalette.primarySoft} 0%, ${landingPalette.tealSoft} 100%)`,
                    border: 1,
                    borderColor: landingPalette.primaryBorder,
                    color: landingPalette.primaryVibrant,
                    display: 'grid',
                    placeItems: 'center',
                    flexShrink: 0,
                  }}
                >
                  <LockOutlined fontSize="small" />
                </Box>
                <Box>
                  <Typography variant="h4" component="h1">
                    {fr.auth.loginForm.title}
                  </Typography>
                </Box>
              </Stack>

              <Typography variant="body2" color="text.secondary">
                {fr.auth.loginForm.subtitle}
              </Typography>
            </Stack>

            {showSessionExpired && (
              <Alert
                severity="info"
                role="status"
                icon={<InfoOutlined fontSize="small" />}
                sx={{
                  mb: 2.5,
                  borderRadius: 2.5,
                  bgcolor: landingPalette.primarySoft,
                  border: 1,
                  borderColor: landingPalette.primaryBorder,
                }}
              >
                {fr.auth.sessionExpired}
              </Alert>
            )}

            <LoginForm />
          </CardContent>
        </Card>
      </Container>
    </Box>
  );
}
