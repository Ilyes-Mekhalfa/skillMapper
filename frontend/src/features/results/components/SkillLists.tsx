// src/features/results/components/SkillLists.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import CheckCircleOutlineOutlined from '@mui/icons-material/CheckCircleOutlineOutlined';
import HistoryToggleOffOutlined from '@mui/icons-material/HistoryToggleOffOutlined';

import { landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';
import type { AnalysisSkill, OutdatedSkill } from '@/types/api';
import { formatPercent, sortCovered, sortOutdated } from '../selectors';

export function CoveredSkills({ skills }: { skills: AnalysisSkill[] }) {
  const sorted = sortCovered(skills);
  return (
    <Box>
      <Stack direction="row" spacing={1.25} alignItems="center" sx={{ mb: 1.5 }}>
        <Box
          aria-hidden="true"
          sx={{
            width: 34,
            height: 34,
            borderRadius: 2,
            bgcolor: landingPalette.tealSoft,
            color: landingPalette.teal,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          <CheckCircleOutlineOutlined fontSize="small" />
        </Box>
        <Typography variant="h6" component="h2">
          {fr.results.sections.covered}
        </Typography>
      </Stack>

      {sorted.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {fr.results.empty.covered}
        </Typography>
      ) : (
        <Card variant="outlined" sx={{ borderRadius: 3, borderColor: landingPalette.divider }}>
          <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
            <Box
              component="ul"
              sx={{
                m: 0,
                p: 0,
                listStyle: 'none',
                display: 'flex',
                flexWrap: 'wrap',
                gap: 1.25,
              }}
            >
              {sorted.map((item) => (
                <Box component="li" key={`${item.skill}-${item.category}`}>
                  <Chip
                    label={`${item.skill} · ${item.category} (${formatPercent(item.demand)})`}
                    variant="outlined"
                    sx={{
                      bgcolor: landingPalette.tealSoft,
                      borderColor: landingPalette.tealBorder,
                      color: 'text.primary',
                    }}
                  />
                </Box>
              ))}
            </Box>
          </CardContent>
        </Card>
      )}
    </Box>
  );
}

export function OutdatedSkills({ skills }: { skills: OutdatedSkill[] }) {
  const sorted = sortOutdated(skills);
  if (sorted.length === 0) {
    return null;
  }
  return (
    <Box>
      <Stack direction="row" spacing={1.25} alignItems="center" sx={{ mb: 0.75 }}>
        <Box
          aria-hidden="true"
          sx={{
            width: 34,
            height: 34,
            borderRadius: 2,
            bgcolor: landingPalette.amberSoft,
            color: landingPalette.amber,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          <HistoryToggleOffOutlined fontSize="small" />
        </Box>
        <Typography variant="h6" component="h2">
          {fr.results.sections.outdated}
        </Typography>
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        {fr.results.outdatedExplanation}
      </Typography>

      <Card variant="outlined" sx={{ borderRadius: 3, borderColor: landingPalette.divider }}>
        <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
          <Box
            component="ul"
            sx={{
              m: 0,
              p: 0,
              listStyle: 'none',
              display: 'flex',
              flexWrap: 'wrap',
              gap: 1.25,
            }}
          >
            {sorted.map((item) => (
              <Box component="li" key={`${item.skill}-${item.category}`}>
                <Chip
                  label={`${item.skill} · ${item.category} (${formatPercent(item.demand)})`}
                  variant="outlined"
                  sx={{
                    bgcolor: landingPalette.amberSoft,
                    borderColor: '#FDE68A',
                    color: 'text.primary',
                  }}
                />
              </Box>
            ))}
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
}
