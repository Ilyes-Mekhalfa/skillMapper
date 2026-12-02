import type { ReactNode } from 'react';
import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import Typography from '@mui/material/Typography';

import { layoutTokens } from '@/app/theme';

import { Reveal } from './Reveal';

interface LandingSectionProps {
  id: string;
  title: string;
  children: ReactNode;
}

export function LandingSection({ id, title, children }: LandingSectionProps) {
  const titleId = `${id}-title`;

  return (
    <Reveal>
      <Box
        component="section"
        id={id}
        aria-labelledby={titleId}
        sx={{ py: { xs: 6, md: 8 }, scrollMarginTop: 12 }}
      >
        <Container maxWidth={false} sx={{ maxWidth: layoutTokens.container.landing }}>
          <Typography id={titleId} variant="h5" component="h2">
            {title}
          </Typography>
          <Box sx={{ mt: 3 }}>{children}</Box>
        </Container>
      </Box>
    </Reveal>
  );
}
