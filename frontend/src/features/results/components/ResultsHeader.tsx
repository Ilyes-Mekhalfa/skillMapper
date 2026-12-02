import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Typography from '@mui/material/Typography';
import { useNavigate } from 'react-router';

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
    <Box sx={{ mb: 3 }}>
      <Box
        sx={{
          display: 'flex',
          alignItems: { xs: 'stretch', sm: 'center' },
          flexDirection: { xs: 'column', sm: 'row' },
          gap: 1,
          mb: 2,
        }}
      >
        <Button
          variant="text"
          sx={{ alignSelf: 'flex-start' }}
          onClick={() => {
            void navigate(`/dashboard?analysis=${encodeURIComponent(id)}`);
          }}
        >
          {fr.results.back}
        </Button>
        <DownloadReportButton id={id} moduleName={moduleName} />
      </Box>
      <Box sx={{ minWidth: 0 }}>
        <Typography variant="h4" component="h1" sx={{ overflowWrap: 'anywhere' }}>
          {moduleName}
        </Typography>
        {formLine && (
          <Typography variant="body1" color="text.secondary" sx={{ mt: 1 }}>
            {formLine}
          </Typography>
        )}
      </Box>
      <Typography variant="body2" color="text.secondary">
        {metaLine}
      </Typography>
    </Box>
  );
}
