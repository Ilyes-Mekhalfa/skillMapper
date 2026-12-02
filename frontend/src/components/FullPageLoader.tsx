/**
 * FullPageLoader — shown while bootstrap is in progress.
 * Never redirects; just waits for the auth status to settle.
 */
import Box from '@mui/material/Box';
import CircularProgress from '@mui/material/CircularProgress';
import Typography from '@mui/material/Typography';

import { fr } from '@/i18n/fr';

export function FullPageLoader() {
  return (
    <Box
      role="status"
      aria-label={fr.app.loading}
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        gap: 2,
      }}
    >
      <CircularProgress aria-hidden="true" />
      <Typography variant="body2" color="text.secondary">
        {fr.app.loading}
      </Typography>
    </Box>
  );
}
