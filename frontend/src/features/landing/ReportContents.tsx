// src/features/landing/ReportContents.tsx
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import CheckCircleOutlineOutlined from '@mui/icons-material/CheckCircleOutlineOutlined';
import DonutLargeOutlined from '@mui/icons-material/DonutLargeOutlined';
import HistoryToggleOffOutlined from '@mui/icons-material/HistoryToggleOffOutlined';
import LightbulbOutlined from '@mui/icons-material/LightbulbOutlined';
import PictureAsPdfOutlined from '@mui/icons-material/PictureAsPdfOutlined';
import ReportProblemOutlined from '@mui/icons-material/ReportProblemOutlined';
import VerifiedOutlined from '@mui/icons-material/VerifiedOutlined';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

const reportIcons = [
  DonutLargeOutlined,
  CheckCircleOutlineOutlined,
  ReportProblemOutlined,
  VerifiedOutlined,
  HistoryToggleOffOutlined,
  LightbulbOutlined,
  PictureAsPdfOutlined,
] as const;

export function ReportContents() {
  return (
    <LandingSection id="le-rapport" title={fr.landing.report.title}>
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
        {fr.landing.report.contents.map((item, index) => {
          const Icon = reportIcons[index] ?? CheckCircleOutlineOutlined;
          return (
            <Box component="li" key={item}>
              <Reveal delayMs={index * landingMotionTokens.stepStaggerMs} hoverCard>
                <Box
                  data-landing-card="true"
                  sx={{
                    p: 2,
                    borderRadius: 2.5,
                    border: 1,
                    borderColor: 'divider',
                    bgcolor: 'background.default',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 1.75,
                  }}
                >
                  <Box
                    sx={{
                      width: 36,
                      height: 36,
                      borderRadius: 2,
                      bgcolor: landingPalette.tealSoft,
                      color: landingPalette.teal,
                      display: 'grid',
                      placeItems: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <Icon aria-hidden="true" fontSize="small" />
                  </Box>
                  <Typography variant="body2" fontWeight={500}>
                    {item}
                  </Typography>
                </Box>
              </Reveal>
            </Box>
          );
        })}
      </Box>
    </LandingSection>
  );
}
