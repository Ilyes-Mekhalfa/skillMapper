import Box from '@mui/material/Box';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import CompareArrowsOutlined from '@mui/icons-material/CompareArrowsOutlined';
import MenuBookOutlined from '@mui/icons-material/MenuBookOutlined';
import UpdateOutlined from '@mui/icons-material/UpdateOutlined';

import { landingMotionTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { LandingVisual } from './LandingVisual';
import { Reveal } from './Reveal';

const problemPoints = [
  { text: fr.landing.problem.points[0], Icon: UpdateOutlined },
  { text: fr.landing.problem.points[1], Icon: MenuBookOutlined },
  { text: fr.landing.problem.points[2], Icon: CompareArrowsOutlined },
] as const;

export function Problem() {
  return (
    <LandingSection id="problem" title={fr.landing.problem.title}>
      <Box
        component="ul"
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
          gap: 3,
          listStyle: 'none',
          m: 0,
          p: 0,
        }}
      >
        {problemPoints.map(({ text, Icon }, index) => (
          <Box component="li" key={text} sx={{ borderTop: 1, borderColor: 'divider', pt: 2 }}>
            <Reveal delayMs={index * landingMotionTokens.stepStaggerMs}>
              <Stack direction="row" spacing={2} alignItems="flex-start">
                <Icon aria-hidden="true" color="primary" fontSize="small" />
                <Typography variant="body1">{text}</Typography>
              </Stack>
            </Reveal>
          </Box>
        ))}
      </Box>
      <Box sx={{ mt: 3, maxWidth: { xs: '100%', md: '50%' }, ml: 'auto' }}>
        <Reveal>
          <LandingVisual imageKey="problem" />
        </Reveal>
      </Box>
    </LandingSection>
  );
}
