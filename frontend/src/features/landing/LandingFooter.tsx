import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import Typography from '@mui/material/Typography';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function LandingFooter() {
  return (
    <Box component="footer" sx={{ borderTop: 1, borderColor: 'divider', py: 3 }}>
      <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
        <Typography variant="body2" color="text.secondary">
          {fr.landing.footer.attribution}
        </Typography>
      </Container>
    </Box>
  );
}
