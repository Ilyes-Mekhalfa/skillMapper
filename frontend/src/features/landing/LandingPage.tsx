import { useEffect } from 'react';
import Box from '@mui/material/Box';

import { fr } from '@/i18n/fr';

import { FinalCta } from './FinalCta';
import { Fields } from './Fields';
import { Hero } from './Hero';
import { HowItWorks } from './HowItWorks';
import { LandingFooter } from './LandingFooter';
import { LandingHeader } from './LandingHeader';
import { Problem } from './Problem';
import { ReportContents } from './ReportContents';
import { Trust } from './Trust';

export function LandingPage() {
  useEffect(() => {
    const previousTitle = document.title;
    const existingDescription = document.querySelector<HTMLMetaElement>('meta[name="description"]');
    const description = existingDescription ?? document.createElement('meta');
    const previousDescription = description.content;

    if (!existingDescription) {
      description.name = 'description';
      document.head.append(description);
    }

    document.title = fr.landing.metadata.title;
    description.content = fr.landing.metadata.description;

    return () => {
      document.title = previousTitle;
      if (existingDescription) {
        description.content = previousDescription;
      } else {
        description.remove();
      }
    };
  }, []);

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <LandingHeader />
      <Box component="main" sx={{ flexGrow: 1 }}>
        <Hero />
        <Problem />
        <HowItWorks />
        <ReportContents />
        <Fields />
        <Trust />
        <FinalCta />
      </Box>
      <LandingFooter />
    </Box>
  );
}
