import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

import { fr } from '@/i18n/fr';
import type { AnalysisSkill, OutdatedSkill } from '@/types/api';
import { formatPercent, sortCovered, sortOutdated } from '../selectors';

export function CoveredSkills({ skills }: { skills: AnalysisSkill[] }) {
  const sorted = sortCovered(skills);
  return (
    <>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        {fr.results.sections.covered}
      </Typography>
      {sorted.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {fr.results.empty.covered}
        </Typography>
      ) : (
        <Box component="ul" sx={{ m: 0, pl: 2 }}>
          {sorted.map((item) => (
            <Box component="li" key={`${item.skill}-${item.category}`} sx={{ py: 1 }}>
              <Typography component="span" fontWeight="medium">
                {item.skill}
              </Typography>
              {' · '}
              <Typography component="span" color="text.secondary">
                {item.category} · {formatPercent(item.demand)}
              </Typography>
            </Box>
          ))}
        </Box>
      )}
    </>
  );
}

export function OutdatedSkills({ skills }: { skills: OutdatedSkill[] }) {
  const sorted = sortOutdated(skills);
  if (sorted.length === 0) {
    return null;
  }
  return (
    <>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        {fr.results.sections.outdated}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
        {fr.results.outdatedExplanation}
      </Typography>
      <Box component="ul" sx={{ m: 0, pl: 2 }}>
        {sorted.map((item) => (
          <Box component="li" key={`${item.skill}-${item.category}`} sx={{ py: 1 }}>
            <Typography component="span" fontWeight="medium">
              {item.skill}
            </Typography>
            {' · '}
            <Typography component="span" color="text.secondary">
              {item.category} · {formatPercent(item.demand)}
            </Typography>
          </Box>
        ))}
      </Box>
    </>
  );
}
