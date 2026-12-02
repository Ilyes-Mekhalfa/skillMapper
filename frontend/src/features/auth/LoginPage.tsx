/**
 * LoginPage — vertically centered Apple-inspired login card.
 * Displays session-expired notice when redirected with reason="session_expired".
 */
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Container from '@mui/material/Container';
import Typography from '@mui/material/Typography';
import { useLocation } from 'react-router';

import { useAuth } from '@/features/auth/useAuth';
import { LoginForm } from '@/features/auth/login/LoginForm';
import { fr } from '@/i18n/fr';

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
        bgcolor: 'background.default',
        px: 2,
        py: 3,
      }}
    >
      <Container maxWidth="xs" disableGutters>
        <Card>
          <CardContent sx={{ p: 3 }}>
            <Box sx={{ mb: 3 }}>
              <Typography variant="h4" component="h1">
                {fr.auth.loginForm.title}
              </Typography>
            </Box>

            {showSessionExpired && (
              <Alert severity="info" role="status" sx={{ mb: 2 }}>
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
