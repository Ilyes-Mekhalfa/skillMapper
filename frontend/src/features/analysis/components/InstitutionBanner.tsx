import Box from '@mui/material/Box';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import SchoolOutlined from '@mui/icons-material/SchoolOutlined';

import { landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

interface InstitutionBannerProps {
  institutionName: string;
}

export function InstitutionBanner({ institutionName }: InstitutionBannerProps) {
  return (
    <Box
      sx={{
        p: 2,
        borderRadius: 2.5,
        bgcolor: landingPalette.primarySoft,
        border: 1,
        borderColor: landingPalette.primaryBorder,
        display: 'flex',
        alignItems: 'center',
        gap: 1.5,
      }}
    >
      <Box
        aria-hidden="true"
        sx={{
          width: 38,
          height: 38,
          borderRadius: 2,
          bgcolor: 'background.paper',
          color: landingPalette.primaryVibrant,
          display: 'grid',
          placeItems: 'center',
          flexShrink: 0,
        }}
      >
        <SchoolOutlined fontSize="small" />
      </Box>
      <Stack spacing={0.1} sx={{ minWidth: 0 }}>
        <Typography variant="caption" color="text.secondary" fontWeight={600}>
          {fr.dashboard.fields.institutionDisplay}
        </Typography>
        <Typography variant="body1" fontWeight={600} noWrap>
          {institutionName}
        </Typography>
      </Stack>
    </Box>
  );
}
