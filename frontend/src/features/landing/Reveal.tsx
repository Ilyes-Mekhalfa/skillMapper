// src/features/landing/Reveal.tsx
import type { ReactNode } from 'react';
import Box from '@mui/material/Box';

import { landingMotionTokens } from '@/app/theme';

import { useInView } from './hooks/useInView';

interface RevealProps {
  children: ReactNode;
  className?: string;
  delayMs?: number;
  hoverCard?: boolean;
}

export function Reveal({ children, className, delayMs = 0, hoverCard = false }: RevealProps) {
  const { ref, isInView, observerReady } = useInView();
  const visible = !observerReady || isInView;

  return (
    <Box
      ref={ref}
      className={className}
      data-landing-reveal="true"
      data-landing-card={hoverCard ? 'true' : undefined}
      sx={{
        opacity: visible ? 1 : 0,
        transform: visible ? 'translateY(0)' : `translateY(${landingMotionTokens.revealOffset})`,
        transition: `opacity ${landingMotionTokens.revealDurationMs}ms ${landingMotionTokens.revealEasing}, transform ${landingMotionTokens.revealDurationMs}ms ${landingMotionTokens.revealEasing}`,
        transitionDelay: `${Math.min(delayMs, 360)}ms`,
      }}
    >
      {children}
    </Box>
  );
}
