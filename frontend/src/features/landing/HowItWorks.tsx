// src/features/landing/HowItWorks.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import CompareArrowsOutlined from '@mui/icons-material/CompareArrowsOutlined';
import InsightsOutlined from '@mui/icons-material/InsightsOutlined';
import ManageSearchOutlined from '@mui/icons-material/ManageSearchOutlined';
import UploadFileOutlined from '@mui/icons-material/UploadFileOutlined';

import { landingMotionTokens, landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

const stepIcons = [
  UploadFileOutlined,
  ManageSearchOutlined,
  CompareArrowsOutlined,
  InsightsOutlined,
] as const;

export function HowItWorks() {
  return (
    <LandingSection id="comment-ca-marche" title={fr.landing.howItWorks.title} tinted>
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: {
            xs: '1fr',
            sm: 'repeat(2, minmax(0, 1fr))',
            md: 'repeat(4, minmax(0, 1fr))',
          },
          gap: 2.5,
        }}
      >
        {fr.landing.howItWorks.steps.map((step, index) => {
          const Icon = stepIcons[index] ?? InsightsOutlined;
          return (
            <Reveal
              key={step.title}
              delayMs={index * landingMotionTokens.stepStaggerMs}
              hoverCard
            >
              <Card variant="outlined" data-landing-card="true" sx={{ height: '100%' }}>
                <CardContent sx={{ p: 3 }}>
                  <Stack spacing={2}>
                    <Stack direction="row" alignItems="center" justifyContent="space-between">
                      <Box
                        sx={{
                          width: layoutTokens.landingVisual.iconCircleSize,
                          height: layoutTokens.landingVisual.iconCircleSize,
                          borderRadius: 2.5,
                          background: `linear-gradient(135deg, ${landingPalette.primarySoft} 0%, ${landingPalette.tealSoft} 100%)`,
                          border: 1,
                          borderColor: landingPalette.primaryBorder,
                          color: landingPalette.primaryVibrant,
                          display: 'grid',
                          placeItems: 'center',
                        }}
                      >
                        <Icon aria-hidden="true" fontSize="small" />
                      </Box>
                      <Typography
                        variant="caption"
                        sx={{
                          px: 1.25,
                          py: 0.4,
                          borderRadius: 99,
                          fontWeight: 700,
                          bgcolor: landingPalette.primarySoft,
                          color: landingPalette.primary,
                        }}
                      >
                        0{index + 1}
                      </Typography>
                    </Stack>

                    <Box>
                      <Typography variant="h6" component="h3" sx={{ fontSize: '1.05rem', mb: 0.75 }}>
                        {step.title}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        {step.description}
                      </Typography>
                    </Box>
                  </Stack>
                </CardContent>
              </Card>
            </Reveal>
          );
        })}
      </Box>
    </LandingSection>
  );
}
