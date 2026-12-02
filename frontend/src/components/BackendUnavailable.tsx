/**
 * BackendUnavailable — shown when the backend is unreachable during bootstrap.
 * Shows a French message and a "Réessayer" button that calls retryBootstrap().
 */
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Typography from '@mui/material/Typography';

import { useAuth } from '@/features/auth/useAuth';
import { fr } from '@/i18n/fr';

export function BackendUnavailable() {
  const { retryBootstrap } = useAuth();

  return (
    <Box
      role="alert"
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        gap: 2,
        p: 3,
        textAlign: 'center',
      }}
    >
      <Typography variant="h5" component="h1" gutterBottom>
        {fr.errors.unavailable}
      </Typography>
      <Typography variant="body1" color="text.secondary" sx={{ maxWidth: 480 }}>
        {fr.errors.backendUnavailable}
      </Typography>
      <Button variant="contained" onClick={retryBootstrap}>
        {fr.common.retry}
      </Button>
    </Box>
  );
}
