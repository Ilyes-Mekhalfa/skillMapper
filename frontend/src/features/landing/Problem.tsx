// src/features/landing/Problem.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import CompareArrowsOutlined from '@mui/icons-material/CompareArrowsOutlined';
import MenuBookOutlined from '@mui/icons-material/MenuBookOutlined';
import UpdateOutlined from '@mui/icons-material/UpdateOutlined';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { LandingVisual } from './LandingVisual';
import { Reveal } from './Reveal';

const problemPoints = [
  {
    text: fr.landing.problem.points[0],
    Icon: UpdateOutlined,
    bg: landingPalette.primarySoft,
    color: landingPalette.primaryVibrant,
  },
  {
    text: fr.landing.problem.points[1],
    Icon: MenuBookOutlined,
    bg: landingPalette.amberSoft,
    color: landingPalette.amber,
  },
  {
    text: fr.landing.problem.points[2],
    Icon: CompareArrowsOutlined,
    bg: landingPalette.tealSoft,
    color: landingPalette.teal,
  },
] as const;

export function Problem() {
  return (
    <LandingSection id="problem" title={fr.landing.problem.title}>
      <Box
        component="ul"
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', md: 'repeat(3, minmax(0, 1fr))' },
          gap: 2.5,
          listStyle: 'none',
          m: 0,
          p: 0,
        }}
      >
        {problemPoints.map(({ text, Icon, bg, color }, index) => (
          <Box component="li" key={text} sx={{ display: 'flex' }}>
            <Reveal delayMs={index * landingMotionTokens.stepStaggerMs} hoverCard>
              <Card variant="outlined" data-landing-card="true" sx={{ height: '100%' }}>
                <CardContent sx={{ p: 3 }}>
                  <Stack spacing={2}>
                    <Box
                      sx={{
                        width: 44,
                        height: 44,
                        borderRadius: 2.5,
                        bgcolor: bg,
                        color,
                        display: 'grid',
                        placeItems: 'center',
                      }}
                    >
                      <Icon aria-hidden="true" fontSize="small" />
                    </Box>
                    <Typography variant="body1">{text}</Typography>
                  </Stack>
                </CardContent>
              </Card>
            </Reveal>
          </Box>
        ))}
      </Box>

      <Box sx={{ mt: 3.5 }}>
        <Reveal delayMs={180}>
          <LandingVisual />
        </Reveal>
      </Box>
    </LandingSection>
  );
}
