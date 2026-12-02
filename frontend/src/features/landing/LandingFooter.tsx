// src/features/landing/LandingFooter.tsx
import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import SchoolOutlined from '@mui/icons-material/SchoolOutlined';

import { landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function LandingFooter() {
  return (
    <Box
      component="footer"
      sx={{
        borderTop: 1,
        borderColor: 'divider',
        bgcolor: 'background.default',
        py: 3.5,
      }}
    >
      <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
        <Stack direction="row" spacing={1.25} alignItems="center">
          <SchoolOutlined sx={{ fontSize: 18, color: landingPalette.primaryVibrant }} aria-hidden="true" />
          <Typography variant="body2" color="text.secondary">
            {fr.landing.footer.attribution}
          </Typography>
        </Stack>
      </Container>
    </Box>
  );
}
