// src/features/landing/LandingVisual.tsx
import Box from '@mui/material/Box';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import AutoAwesomeOutlined from '@mui/icons-material/AutoAwesomeOutlined';
import DescriptionOutlined from '@mui/icons-material/DescriptionOutlined';
import SyncAltOutlined from '@mui/icons-material/SyncAltOutlined';
import WorkOutlineOutlined from '@mui/icons-material/WorkOutlineOutlined';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function LandingVisual() {
  return (
    <Box
      aria-hidden="true"
      sx={{
        p: { xs: 2.5, sm: 3.5 },
        borderRadius: 3,
        border: 1,
        borderColor: landingPalette.primaryBorder,
        background: `linear-gradient(145deg, ${landingPalette.primarySoft} 0%, #FFFFFF 55%, ${landingPalette.tealSoft} 100%)`,
        boxShadow: '0 12px 30px -15px rgba(30, 64, 175, 0.2)',
      }}
    >
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={2}
        alignItems="center"
        justifyContent="space-between"
      >
        <Box
          sx={{
            flex: 1,
            width: '100%',
            p: 2,
            borderRadius: 2.5,
            bgcolor: 'background.paper',
            border: 1,
            borderColor: 'divider',
            display: 'flex',
            alignItems: 'center',
            gap: 1.5,
          }}
        >
          <Box
            sx={{
              width: 42,
              height: 42,
              borderRadius: 2,
              bgcolor: landingPalette.primarySoft,
              color: landingPalette.primaryVibrant,
              display: 'grid',
              placeItems: 'center',
              flexShrink: 0,
            }}
          >
            <DescriptionOutlined fontSize="small" />
          </Box>
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="body2" fontWeight={600} noWrap>
              {fr.dashboard.upload.label}
            </Typography>
            <Typography variant="caption" color="text.secondary" noWrap>
              {fr.landing.fields.it}
            </Typography>
          </Box>
        </Box>

        <Box
          sx={{
            position: 'relative',
            width: 46,
            height: 46,
            borderRadius: '50%',
            bgcolor: landingPalette.primaryVibrant,
            color: 'common.white',
            display: 'grid',
            placeItems: 'center',
            flexShrink: 0,
            boxShadow: '0 6px 16px rgba(37, 99, 235, 0.35)',
            '&::after': {
              content: '""',
              position: 'absolute',
              inset: -4,
              borderRadius: '50%',
              border: `2px solid ${landingPalette.primaryVibrant}`,
              animation: `landingPulseRing 2.6s ${landingMotionTokens.revealEasing} infinite`,
            },
          }}
          data-landing-pulse="true"
        >
          <SyncAltOutlined fontSize="small" />
        </Box>

        <Box
          sx={{
            flex: 1,
            width: '100%',
            p: 2,
            borderRadius: 2.5,
            bgcolor: 'background.paper',
            border: 1,
            borderColor: landingPalette.tealBorder,
            display: 'flex',
            alignItems: 'center',
            gap: 1.5,
          }}
        >
          <Box
            sx={{
              width: 42,
              height: 42,
              borderRadius: 2,
              bgcolor: landingPalette.tealSoft,
              color: landingPalette.teal,
              display: 'grid',
              placeItems: 'center',
              flexShrink: 0,
            }}
          >
            <WorkOutlineOutlined fontSize="small" />
          </Box>
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="body2" fontWeight={600} noWrap>
              {fr.results.kpis.ads}
            </Typography>
            <Stack direction="row" spacing={0.5} alignItems="center">
              <AutoAwesomeOutlined sx={{ fontSize: 14, color: landingPalette.teal }} />
              <Typography variant="caption" color="secondary.main" fontWeight={600} noWrap>
                {fr.landing.example.gapLabel} · {fr.landing.example.gapRate}
              </Typography>
            </Stack>
          </Box>
        </Box>
      </Stack>
    </Box>
  );
}
