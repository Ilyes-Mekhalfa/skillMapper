import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import LinearProgress from '@mui/material/LinearProgress';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router';

import { fr } from '@/i18n/fr';
import type { AnalysisHistoryItem as AnalysisHistoryItemType } from '@/types/api';

import { getCoverageLevel } from './historyConfig';

interface HistoryItemProps {
  analysis: AnalysisHistoryItemType;
}

const percentFormatter = new Intl.NumberFormat('fr-FR', {
  style: 'percent',
  maximumFractionDigits: 0,
});

const dateFormatter = new Intl.DateTimeFormat('fr-FR', {
  dateStyle: 'medium',
});

export function HistoryItem({ analysis }: HistoryItemProps) {
  const coverage = analysis.summary?.coverage_rate;
  const level = coverage === undefined ? null : getCoverageLevel(coverage);
  const coverageText =
    coverage === undefined ? fr.history.coverageUnavailable : percentFormatter.format(coverage);
  const date = dateFormatter.format(new Date(analysis.created_at));

  return (
    <ListItem disablePadding>
      <ListItemButton
        component={Link}
        to={`/analyses/${encodeURIComponent(analysis.id)}/resultat`}
        sx={{
          display: 'block',
          p: { xs: 2, sm: 2.5 },
          borderBottom: 1,
          borderColor: 'divider',
        }}
      >
        <Stack
          direction={{ xs: 'column', sm: 'row' }}
          spacing={1}
          justifyContent="space-between"
          alignItems={{ xs: 'flex-start', sm: 'center' }}
        >
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="subtitle1" component="h2" fontWeight={600}>
              {analysis.module_name}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {analysis.academic_year} · {date}
            </Typography>
          </Box>
          <Stack direction="row" spacing={1} alignItems="center">
            <Typography variant="body2" color="text.secondary">
              {fr.history.coverage}
            </Typography>
            <Typography variant="body2" fontWeight={600}>
              {coverageText}
            </Typography>
            {level && (
              <Chip
                size="small"
                color={level === 'low' ? 'error' : level === 'medium' ? 'warning' : 'success'}
                label={fr.history.levels[level]}
              />
            )}
          </Stack>
        </Stack>

        <Box sx={{ mt: 2 }}>
          <Typography variant="caption" color="text.secondary">
            {fr.history.categoryCoverage}
          </Typography>
          {analysis.by_category.length > 0 ? (
            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 150px), 1fr))',
                gap: 2,
                mt: 1,
              }}
            >
              {analysis.by_category.map((category) => {
                const categoryPercent = percentFormatter.format(category.coverage);
                return (
                  <Box key={category.category}>
                    <Stack direction="row" justifyContent="space-between" spacing={1}>
                      <Typography variant="caption">{category.category}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {categoryPercent}
                      </Typography>
                    </Stack>
                    <LinearProgress
                      variant="determinate"
                      value={category.coverage * 100}
                      aria-label={fr.history.categoryProgress(category.category, categoryPercent)}
                      sx={{ height: 3, mt: 1 }}
                    />
                  </Box>
                );
              })}
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary">
              {fr.history.noCategories}
            </Typography>
          )}
        </Box>
      </ListItemButton>
    </ListItem>
  );
}
