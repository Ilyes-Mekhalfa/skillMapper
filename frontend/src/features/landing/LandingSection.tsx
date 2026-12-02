// src/features/landing/LandingSection.tsx
import type { ReactNode } from 'react';
import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import Typography from '@mui/material/Typography';

import { landingPalette, layoutTokens } from '@/app/theme';

import { Reveal } from './Reveal';

interface LandingSectionProps {
  id: string;
  title: string;
  tinted?: boolean;
  children: ReactNode;
}

export function LandingSection({ id, title, tinted = false, children }: LandingSectionProps) {
  const titleId = `${id}-title`;

  return (
    <Box
      component="section"
      id={id}
      aria-labelledby={titleId}
      sx={{
        py: { xs: 7, md: 9 },
        scrollMarginTop: '96px',
        bgcolor: tinted ? 'background.default' : 'background.paper',
        borderTop: 1,
        borderColor: 'divider',
      }}
    >
      <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
        <Reveal>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Box
              aria-hidden="true"
              sx={{
                width: 6,
                height: 26,
                borderRadius: 99,
                background: `linear-gradient(180deg, ${landingPalette.primaryVibrant} 0%, ${landingPalette.teal} 100%)`,
                flexShrink: 0,
              }}
            />
            <Typography id={titleId} variant="h5" component="h2">
              {title}
            </Typography>
          </Box>
        </Reveal>
        <Box sx={{ mt: 4 }}>{children}</Box>
      </Container>
    </Box>
  );
}
