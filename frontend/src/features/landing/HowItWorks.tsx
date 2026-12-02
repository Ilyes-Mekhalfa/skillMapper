import Box from '@mui/material/Box';
import Step from '@mui/material/Step';
import StepLabel from '@mui/material/StepLabel';
import Stepper from '@mui/material/Stepper';
import Typography from '@mui/material/Typography';
import { useMediaQuery, useTheme } from '@mui/material';
import type { StepIconProps } from '@mui/material/StepIcon';
import CompareArrowsOutlined from '@mui/icons-material/CompareArrowsOutlined';
import InsightsOutlined from '@mui/icons-material/InsightsOutlined';
import ManageSearchOutlined from '@mui/icons-material/ManageSearchOutlined';
import UploadFileOutlined from '@mui/icons-material/UploadFileOutlined';

import { landingMotionTokens, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import { LandingSection } from './LandingSection';
import { Reveal } from './Reveal';

const stepIcons = [
  UploadFileOutlined,
  ManageSearchOutlined,
  CompareArrowsOutlined,
  InsightsOutlined,
] as const;

function LandingStepIcon({ className, icon }: StepIconProps) {
  const stepNumber = Number(icon);
  const Icon = stepIcons[stepNumber - 1];
  if (!Icon) return null;

  return (
    <Reveal className={className} delayMs={(stepNumber - 1) * landingMotionTokens.stepStaggerMs}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Box
          sx={{
            width: layoutTokens.landingVisual.iconCircleSize,
            height: layoutTokens.landingVisual.iconCircleSize,
            display: 'grid',
            placeItems: 'center',
            border: 1,
            borderColor: 'primary.main',
            borderRadius: '50%',
          }}
        >
          <Icon aria-hidden="true" color="primary" fontSize="small" />
        </Box>
        <Typography variant="body2">{stepNumber}</Typography>
      </Box>
    </Reveal>
  );
}

export function HowItWorks() {
  const theme = useTheme();
  const isDesktop = useMediaQuery(theme.breakpoints.up('md'));

  return (
    <LandingSection id="comment-ca-marche" title={fr.landing.howItWorks.title}>
      <Stepper
        activeStep={-1}
        orientation={isDesktop ? 'horizontal' : 'vertical'}
        alternativeLabel={isDesktop}
      >
        {fr.landing.howItWorks.steps.map((step, index) => (
          <Step key={step.title}>
            <StepLabel icon={index + 1} StepIconComponent={LandingStepIcon}>
              {step.title}
            </StepLabel>
            <Box
              sx={{
                mt: 1,
                ml: { xs: 9, md: 0 },
                textAlign: { xs: 'left', md: 'center' },
                px: { xs: 0, md: 1 },
              }}
            >
              <Typography variant="body2" color="text.secondary">
                {step.description}
              </Typography>
            </Box>
          </Step>
        ))}
      </Stepper>
    </LandingSection>
  );
}
