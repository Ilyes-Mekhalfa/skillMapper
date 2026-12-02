import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';

import { landingMotionTokens, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

export function ExampleReport() {
  return (
    <Card
      variant="outlined"
      data-landing-float="true"
      sx={{
        animation: `landingFloat ${landingMotionTokens.floatDurationSeconds}s ${landingMotionTokens.floatEasing} infinite`,
      }}
    >
      <CardContent sx={{ p: 3 }}>
        <Stack spacing={2}>
          <Typography variant="body2" color="text.secondary">
            {fr.landing.example.label}
          </Typography>

          <Box>
            <Typography variant="h4" component="p">
              {fr.landing.example.gapRate}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {fr.landing.example.gapLabel}
            </Typography>
          </Box>

          <Box>
            <Typography variant="body2" sx={{ mb: 1 }}>
              {fr.landing.example.categoryTitle}
            </Typography>
            <Stack spacing={1}>
              {fr.landing.example.categories.map((category) => (
                <Box
                  key={category.name}
                  sx={{
                    display: 'grid',
                    gridTemplateColumns: 'minmax(0, 1fr) auto',
                    alignItems: 'center',
                    gap: 2,
                  }}
                >
                  <Box>
                    <Typography variant="body2">{category.name}</Typography>
                    <Box
                      role="progressbar"
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-valuenow={category.value}
                      aria-label={fr.landing.example.categoryCoverageAria(
                        category.name,
                        category.valueLabel,
                      )}
                      sx={{
                        height: layoutTokens.landingVisual.progressHeight,
                        overflow: 'hidden',
                        bgcolor: 'background.default',
                        borderRadius: 1,
                      }}
                    >
                      <Box
                        data-landing-bar="true"
                        sx={{
                          width: `${category.value}%`,
                          height: '100%',
                          bgcolor: 'primary.main',
                          transformOrigin: 'left',
                          animation: `landingBar ${landingMotionTokens.barDurationMs}ms ${landingMotionTokens.revealEasing} both`,
                        }}
                      />
                    </Box>
                  </Box>
                  <Typography variant="body2" color="text.secondary">
                    {category.valueLabel}
                  </Typography>
                </Box>
              ))}
            </Stack>
          </Box>

          <Box>
            <Typography variant="body2" sx={{ mb: 1 }}>
              {fr.landing.example.missingTitle}
            </Typography>
            <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
              <Chip label={fr.landing.example.critical} color="error" variant="outlined" />
              <Chip label={fr.landing.example.important} color="warning" variant="outlined" />
            </Stack>
          </Box>
        </Stack>
      </CardContent>
    </Card>
  );
}
