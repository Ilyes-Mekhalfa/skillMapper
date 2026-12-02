import Box from '@mui/material/Box';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import logoImage from '@/components/SkillMapper Book-to-Briefcase Logo-1.webp';

type LandingImageKey = 'hero' | 'problem' | 'finalCta';

const landingPhotos = import.meta.glob<string>('../../assets/landing/*.webp', {
  eager: true,
  import: 'default',
  query: '?url',
});

const sources: Record<LandingImageKey, string | undefined> = {
  hero: landingPhotos['../../assets/landing/hero-campus.webp'],
  problem: landingPhotos['../../assets/landing/problem-study.webp'],
  finalCta: landingPhotos['../../assets/landing/final-workspace.webp'],
};

interface LandingVisualProps {
  imageKey: LandingImageKey;
}

export function LandingVisual({ imageKey }: LandingVisualProps) {
  const src = sources[imageKey];

  const frameSx = {
    display: 'block',
    width: '100%',
    aspectRatio: '3 / 2',
    border: 1,
    borderColor: 'divider',
    borderRadius: 1,
    overflow: 'hidden',
  };

  if (src) {
    return (
      <Box
        component="img"
        src={src}
        alt=""
        aria-hidden="true"
        width={layoutTokens.landingVisual.imageWidth}
        height={layoutTokens.landingVisual.imageHeight}
        loading={imageKey === 'hero' ? 'eager' : 'lazy'}
        decoding="async"
        sx={{ ...frameSx, objectFit: 'cover', bgcolor: 'background.paper' }}
      />
    );
  }

  return (
    <Box
      component="img"
      src={logoImage}
      alt={fr.app.name}
      width={layoutTokens.brandLogo.intrinsicWidth}
      height={layoutTokens.brandLogo.intrinsicHeight}
      loading={imageKey === 'hero' ? 'eager' : 'lazy'}
      decoding="async"
      sx={{
        ...frameSx,
        objectFit: 'contain',
        bgcolor: 'common.black',
        p: { xs: 2, sm: 3 },
      }}
    />
  );
}
