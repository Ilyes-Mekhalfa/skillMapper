import Box from '@mui/material/Box';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import DashboardOutlined from '@mui/icons-material/DashboardOutlined';

import { landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function DashboardHeader() {
  return (
    <Stack spacing={1} sx={{ mb: 3 }}>
      <Stack direction="row" spacing={1.5} alignItems="center">
        <Box
          aria-hidden="true"
          sx={{
            width: 40,
            height: 40,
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
          <DashboardOutlined fontSize="small" />
        </Box>
        <Typography variant="h4" component="h1">
          {fr.dashboard.title}
        </Typography>
      </Stack>
      <Typography variant="body2" color="text.secondary">
        {fr.dashboard.subtitle}
      </Typography>
    </Stack>
  );
}
