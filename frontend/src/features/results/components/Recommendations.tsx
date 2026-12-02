// src/features/results/components/Recommendations.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import LightbulbOutlined from '@mui/icons-material/LightbulbOutlined';

import { landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function Recommendations({ recommendations }: { recommendations: string[] }) {
  return (
    <Box>
      <Stack direction="row" spacing={1.25} alignItems="center" sx={{ mb: 1.5 }}>
        <Box
          aria-hidden="true"
          sx={{
            width: 34,
            height: 34,
            borderRadius: 2,
            bgcolor: landingPalette.primarySoft,
            color: landingPalette.primaryVibrant,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          <LightbulbOutlined fontSize="small" />
        </Box>
        <Typography variant="h6" component="h2">
          {fr.results.sections.recommendations}
        </Typography>
      </Stack>

      {recommendations.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {fr.results.empty.recommendations}
        </Typography>
      ) : (
        <Card
          variant="outlined"
          sx={{
            borderRadius: 3,
            borderColor: landingPalette.primaryBorder,
            background: `linear-gradient(145deg, ${landingPalette.primarySoft} 0%, #FFFFFF 65%)`,
          }}
        >
          <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
            <Box component="ol" sx={{ m: 0, pl: 2.5, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
              {recommendations.map((item, index) => (
                <li key={`${index}-${item}`}>
                  <Typography variant="body2" fontWeight={500}>
                    {item}
                  </Typography>
                </li>
              ))}
            </Box>
          </CardContent>
        </Card>
      )}
    </Box>
  );
}
