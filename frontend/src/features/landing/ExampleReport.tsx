// src/features/landing/ExampleReport.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Divider from '@mui/material/Divider';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import AnalyticsOutlined from '@mui/icons-material/AnalyticsOutlined';
import ErrorOutlineOutlined from '@mui/icons-material/ErrorOutlineOutlined';
import WarningAmberOutlined from '@mui/icons-material/WarningAmberOutlined';

import { landingMotionTokens, landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

const barColors = [
  landingPalette.teal,
  landingPalette.primaryVibrant,
  landingPalette.amber,
] as const;

export function ExampleReport() {
  return (
    <Card
      variant="outlined"
      data-landing-float="true"
      data-landing-card="true"
      sx={{
        position: 'relative',
        overflow: 'hidden',
        borderRadius: 3.5,
        borderColor: landingPalette.primaryBorder,
        boxShadow: '0 22px 48px -18px rgba(30, 64, 175, 0.22)',
        animation: `landingFloat ${landingMotionTokens.floatDurationSeconds}s ${landingMotionTokens.floatEasing} infinite`,
        '&::before': {
          content: '""',
          display: 'block',
          height: 5,
          background: `linear-gradient(90deg, ${landingPalette.primaryVibrant} 0%, ${landingPalette.teal} 100%)`,
        },
      }}
    >
      <CardContent sx={{ p: { xs: 3, sm: 3.5 } }}>
        <Stack spacing={2.5}>
          <Stack direction="row" justifyContent="space-between" alignItems="center" spacing={1}>
            <Stack direction="row" spacing={1} alignItems="center">
              <Box
                sx={{
                  width: 30,
                  height: 30,
                  borderRadius: 1.5,
                  bgcolor: landingPalette.primarySoft,
                  color: landingPalette.primaryVibrant,
                  display: 'grid',
                  placeItems: 'center',
                }}
              >
                <AnalyticsOutlined fontSize="small" aria-hidden="true" />
              </Box>
              <Typography variant="caption" fontWeight={600} color="text.secondary">
                {fr.landing.example.label}
              </Typography>
            </Stack>
          </Stack>

          <Box
            sx={{
              p: 2,
              borderRadius: 2.5,
              bgcolor: landingPalette.primarySoft,
              border: 1,
              borderColor: landingPalette.primaryBorder,
              display: 'flex',
              alignItems: 'baseline',
              justifyContent: 'space-between',
              gap: 2,
            }}
          >
            <Typography variant="body2" fontWeight={600} color="text.primary">
              {fr.landing.example.gapLabel}
            </Typography>
            <Typography
              variant="h4"
              component="p"
              sx={{
                fontSize: '2rem',
                fontWeight: 800,
                color: landingPalette.primary,
                lineHeight: 1,
              }}
            >
              {fr.landing.example.gapRate}
            </Typography>
          </Box>

          <Box>
            <Typography variant="body2" fontWeight={600} sx={{ mb: 1.5 }}>
              {fr.landing.example.categoryTitle}
            </Typography>
            <Stack spacing={1.5}>
              {fr.landing.example.categories.map((category, idx) => {
                const fill = barColors[idx % barColors.length];
                return (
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
                      <Typography variant="body2" sx={{ mb: 0.5 }}>
                        {category.name}
                      </Typography>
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
                          bgcolor: landingPalette.track,
                          borderRadius: 99,
                        }}
                      >
                        <Box
                          data-landing-bar="true"
                          sx={{
                            width: `${category.value}%`,
                            height: '100%',
                            bgcolor: fill,
                            borderRadius: 99,
                            transformOrigin: 'left',
                            animation: `landingBar ${landingMotionTokens.barDurationMs}ms ${landingMotionTokens.revealEasing} both`,
                            animationDelay: `${idx * 140}ms`,
                          }}
                        />
                      </Box>
                    </Box>
                    <Typography variant="body2" fontWeight={600} color="text.primary">
                      {category.valueLabel}
                    </Typography>
                  </Box>
                );
              })}
            </Stack>
          </Box>

          <Divider />

          <Box>
            <Typography variant="body2" fontWeight={600} sx={{ mb: 1.25 }}>
              {fr.landing.example.missingTitle}
            </Typography>
            <Stack direction="row" spacing={1.25} useFlexGap flexWrap="wrap">
              <Chip
                icon={<ErrorOutlineOutlined fontSize="small" />}
                label={fr.landing.example.critical}
                color="error"
                variant="outlined"
                sx={{ bgcolor: landingPalette.roseSoft }}
              />
              <Chip
                icon={<WarningAmberOutlined fontSize="small" />}
                label={fr.landing.example.important}
                color="warning"
                variant="outlined"
                sx={{ bgcolor: landingPalette.amberSoft }}
              />
            </Stack>
          </Box>
        </Stack>
      </CardContent>
    </Card>
  );
}
