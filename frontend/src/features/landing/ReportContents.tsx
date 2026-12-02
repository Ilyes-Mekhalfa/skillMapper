import Box from '@mui/material/Box';
import CheckOutlined from '@mui/icons-material/CheckOutlined';
import Typography from '@mui/material/Typography';

import { landingMotionTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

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
        {fr.landing.report.contents.map((item, index) => (
          <Box component="li" key={item}>
            <Reveal delayMs={index * landingMotionTokens.stepStaggerMs}>
              <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 1 }}>
                <CheckOutlined aria-hidden="true" color="primary" fontSize="small" />
                <Typography variant="body2">{item}</Typography>
              </Box>
            </Reveal>
          </Box>
        ))}
      </Box>
    </LandingSection>
  );
}
