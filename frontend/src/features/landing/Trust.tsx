// src/features/landing/Trust.tsx
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import AccountBalanceOutlined from '@mui/icons-material/AccountBalanceOutlined';
import AdminPanelSettingsOutlined from '@mui/icons-material/AdminPanelSettingsOutlined';
import FindInPageOutlined from '@mui/icons-material/FindInPageOutlined';
import LightbulbOutlined from '@mui/icons-material/LightbulbOutlined';
import LockOutlined from '@mui/icons-material/LockOutlined';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

const trustPoints = [
  { text: fr.landing.trust.points[0], Icon: LightbulbOutlined },
  { text: fr.landing.trust.points[1], Icon: FindInPageOutlined },
  { text: fr.landing.trust.points[2], Icon: LockOutlined },
  { text: fr.landing.trust.points[3], Icon: AccountBalanceOutlined },
  { text: fr.landing.trust.points[4], Icon: AdminPanelSettingsOutlined },
] as const;

export function Trust() {
  return (
    <LandingSection id="confiance" title={fr.landing.trust.title}>
      <Box
        component="ul"
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
          gap: 2,
          listStyle: 'none',
          m: 0,
          p: 0,
        }}
      >
        {trustPoints.map(({ text, Icon }, index) => (
          <Box component="li" key={text}>
            <Reveal delayMs={index * landingMotionTokens.stepStaggerMs}>
              <Box
                sx={{
                  p: 2,
                  borderRadius: 2.5,
                  border: 1,
                  borderColor: 'divider',
                  bgcolor: 'background.paper',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 2,
                }}
              >
                <Box
                  sx={{
                    width: 38,
                    height: 38,
                    borderRadius: 2,
                    bgcolor: landingPalette.primarySoft,
                    color: landingPalette.primaryVibrant,
                    display: 'grid',
                    placeItems: 'center',
                    flexShrink: 0,
                  }}
                >
                  <Icon aria-hidden="true" fontSize="small" />
                </Box>
                <Typography variant="body2">{text}</Typography>
              </Box>
            </Reveal>
          </Box>
        ))}
      </Box>
    </LandingSection>
  );
}
