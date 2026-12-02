import Box from '@mui/material/Box';
import Link from '@mui/material/Link';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import ArrowBackOutlined from '@mui/icons-material/ArrowBackOutlined';
import HistoryOutlined from '@mui/icons-material/HistoryOutlined';
import { Link as RouterLink } from 'react-router';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function HistoryHeader() {
  return (
    <Box
      component="header"
      sx={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 2,
      }}
    >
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
          <HistoryOutlined fontSize="small" />
        </Box>
        <Typography variant="h4" component="h1">
          {fr.history.title}
        </Typography>
      </Stack>

      <Link
        component={RouterLink}
        to="/dashboard"
        underline="none"
        sx={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 0.75,
          px: 1.5,
          py: 0.75,
          borderRadius: 2,
          fontSize: '0.9375rem',
          fontWeight: 600,
          color: landingPalette.primary,
          bgcolor: landingPalette.primarySoft,
          border: 1,
          borderColor: landingPalette.primaryBorder,
          transition: `background-color 160ms ${landingMotionTokens.revealEasing}, transform 160ms ${landingMotionTokens.revealEasing}`,
          '&:hover': {
            bgcolor: '#DBEAFE',
            transform: 'translateX(-2px)',
          },
        }}
      >
        <ArrowBackOutlined fontSize="small" aria-hidden="true" />
        <span>{fr.history.backToDashboard}</span>
      </Link>
    </Box>
  );
}
