import Box from '@mui/material/Box';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';

import logoImage from './SkillMapper Book-to-Briefcase Logo-1.webp';

export function Logo() {
  return (
    <Box
      component="img"
      src={logoImage}
      alt={fr.app.name}
      width={layoutTokens.brandLogo.intrinsicWidth}
      height={layoutTokens.brandLogo.intrinsicHeight}
      sx={{
        display: 'block',
        width: {
          xs: layoutTokens.brandLogo.width.mobile,
          sm: layoutTokens.brandLogo.width.desktop,
        },
        height: 'auto',
        maxWidth: '100%',
        objectFit: 'contain',
      }}
    />
  );
}
