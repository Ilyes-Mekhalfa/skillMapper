// src/features/results/components/ResultsHeader.tsx
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import ArrowBackOutlined from '@mui/icons-material/ArrowBackOutlined';
import AssessmentOutlined from '@mui/icons-material/AssessmentOutlined';
import SchoolOutlined from '@mui/icons-material/SchoolOutlined';
import { useNavigate } from 'react-router';

import { landingMotionTokens, landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';
import type { AnalysisRead } from '@/types/api';
import { DownloadReportButton } from './DownloadReportButton';

interface ResultsHeaderProps {
  id: string;
  moduleName: string;
  analysis: AnalysisRead | undefined;
  metaLine: string;
}

export function ResultsHeader({ id, moduleName, analysis, metaLine }: ResultsHeaderProps) {
  const navigate = useNavigate();
  const formLine = analysis
    ? [analysis.institution_name, analysis.department, analysis.academic_year]
        .filter(Boolean)
        .join(' · ')
    : null;

  return (
    <Box component="header" sx={{ mb: 3 }}>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        alignItems={{ xs: 'stretch', sm: 'center' }}
        justifyContent="space-between"
        spacing={1.5}
        sx={{ mb: 2.5 }}
      >
        <Button
          variant="outlined"
          startIcon={<ArrowBackOutlined fontSize="small" aria-hidden="true" />}
          onClick={() => {
            void navigate(`/dashboard?analysis=${encodeURIComponent(id)}`);
          }}
          sx={{
            alignSelf: { xs: 'stretch', sm: 'flex-start' },
            bgcolor: 'background.paper',
            borderColor: landingPalette.primaryBorder,
            transition: `transform 160ms ${landingMotionTokens.revealEasing}, border-color 160ms ease`,
            '&:hover': {
              borderColor: landingPalette.primaryVibrant,
              bgcolor: landingPalette.primarySoft,
              transform: 'translateX(-2px)',
            },
          }}
        >
          {fr.results.back}
        </Button>
        <DownloadReportButton id={id} moduleName={moduleName} />
      </Stack>

      <Card
        variant="outlined"
        sx={{
          overflow: 'hidden',
          borderRadius: 3.5,
          borderColor: landingPalette.primaryBorder,
          boxShadow: '0 16px 36px -18px rgba(30, 64, 175, 0.16)',
          '&::before': {
            content: '""',
            display: 'block',
            height: 5,
            background: `linear-gradient(90deg, ${landingPalette.primaryVibrant} 0%, ${landingPalette.teal} 100%)`,
          },
        }}
      >
        <CardContent sx={{ p: { xs: 2.5, sm: 3.5 } }}>
          <Stack direction="row" spacing={2} alignItems="flex-start">
            <Box
              aria-hidden="true"
              sx={{
                width: 46,
                height: 46,
                borderRadius: 2.5,
                background: `linear-gradient(135deg, ${landingPalette.primarySoft} 0%, ${landingPalette.tealSoft} 100%)`,
                border: 1,
                borderColor: landingPalette.primaryBorder,
                color: landingPalette.primaryVibrant,
                display: 'grid',
                placeItems: 'center',
                flexShrink: 0,
              }}
            >
              <AssessmentOutlined />
            </Box>

            <Stack spacing={0.75} sx={{ minWidth: 0, flex: 1 }}>
              <Typography variant="h4" component="h1" sx={{ overflowWrap: 'anywhere' }}>
                {moduleName}
              </Typography>

              {formLine && (
                <Stack direction="row" spacing={0.75} alignItems="center">
                  <SchoolOutlined
                    sx={{ fontSize: 16, color: landingPalette.teal, flexShrink: 0 }}
                    aria-hidden="true"
                  />
                  <Typography variant="body2" fontWeight={600} color="text.secondary">
                    {formLine}
                  </Typography>
                </Stack>
              )}

              <Typography variant="caption" color="text.secondary">
                {metaLine}
              </Typography>
            </Stack>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  );
}
