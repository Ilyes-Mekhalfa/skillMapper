/**
 * NotFoundPage — French 404 with a link back to home.
 */
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router';

import { fr } from '@/i18n/fr';

export function NotFoundPage() {
  return (
    <Box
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
      <Typography variant="h3" component="h1" gutterBottom>
        {fr.notFound.title}
      </Typography>
      <Typography variant="body1" color="text.secondary" sx={{ maxWidth: 480 }}>
        {fr.notFound.message}
      </Typography>
      <Button component={Link} to="/" variant="contained">
        {fr.common.backHome}
      </Button>
    </Box>
  );
}
