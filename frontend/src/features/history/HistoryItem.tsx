import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import Chip from '@mui/material/Chip';
import Divider from '@mui/material/Divider';
import LinearProgress from '@mui/material/LinearProgress';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import CalendarTodayOutlined from '@mui/icons-material/CalendarTodayOutlined';
import ChevronRightOutlined from '@mui/icons-material/ChevronRightOutlined';
import MenuBookOutlined from '@mui/icons-material/MenuBookOutlined';
import { Link } from 'react-router';

import { landingMotionTokens, landingPalette } from '@/app/theme';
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

const levelStyles = {
  low: {
    color: 'error' as const,
    bg: landingPalette.roseSoft,
    bar: landingPalette.rose,
  },
  medium: {
    color: 'warning' as const,
    bg: landingPalette.amberSoft,
    bar: landingPalette.amber,
  },
  good: {
    color: 'success' as const,
    bg: landingPalette.tealSoft,
    bar: landingPalette.teal,
  },
} as const;

export function HistoryItem({ analysis }: HistoryItemProps) {
  const coverage = analysis.summary?.coverage_rate;
  const level = coverage === undefined ? null : getCoverageLevel(coverage);
  const coverageText =
    coverage === undefined ? fr.history.coverageUnavailable : percentFormatter.format(coverage);
  const date = dateFormatter.format(new Date(analysis.created_at));
  const activeStyle = level ? levelStyles[level] : null;

  return (
    <ListItem disablePadding sx={{ display: 'block' }}>
      <Card
        variant="outlined"
        data-landing-card="true"
        sx={{
          borderRadius: 3,
          borderColor: landingPalette.divider,
          overflow: 'hidden',
        }}
      >
        <ListItemButton
          component={Link}
          to={`/analyses/${encodeURIComponent(analysis.id)}/resultat`}
          sx={{
            display: 'block',
            p: { xs: 2, sm: 2.5 },
            transition: `background-color 160ms ${landingMotionTokens.revealEasing}`,
            '&:hover': {
              bgcolor: 'transparent',
            },
          }}
        >
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            spacing={1.5}
            justifyContent="space-between"
            alignItems={{ xs: 'flex-start', sm: 'center' }}
          >
            <Stack direction="row" spacing={1.5} alignItems="center" sx={{ minWidth: 0 }}>
              <Box
                aria-hidden="true"
                sx={{
                  width: 38,
                  height: 38,
                  borderRadius: 2,
                  bgcolor: landingPalette.primarySoft,
                  color: landingPalette.primaryVibrant,
                  display: 'grid',
                  placeItems: 'center',
                  flexShrink: 0,
                }}
              >
                <MenuBookOutlined fontSize="small" />
              </Box>
              <Box sx={{ minWidth: 0 }}>
                <Typography variant="subtitle1" component="h2" fontWeight={700} noWrap>
                  {analysis.module_name}
                </Typography>
                <Stack direction="row" spacing={0.75} alignItems="center" sx={{ mt: 0.25 }}>
                  <CalendarTodayOutlined
                    sx={{ fontSize: 13, color: 'text.secondary' }}
                    aria-hidden="true"
                  />
                  <Typography variant="caption" color="text.secondary">
                    {`${analysis.academic_year} · ${date}`}
                  </Typography>
                </Stack>
              </Box>
            </Stack>

            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
              <Typography variant="body2" color="text.secondary">
                {fr.history.coverage}
              </Typography>
              <Typography variant="body2" fontWeight={700} color="text.primary">
                {coverageText}
              </Typography>
              {level && activeStyle && (
                <Chip
                  size="small"
                  color={activeStyle.color}
                  variant="outlined"
                  label={fr.history.levels[level]}
                  sx={{ bgcolor: activeStyle.bg }}
                />
              )}
              <ChevronRightOutlined
                fontSize="small"
                aria-hidden="true"
                sx={{ color: 'text.secondary' }}
              />
            </Stack>
          </Stack>

          <Divider sx={{ my: 2 }} />

          <Box>
            <Typography variant="caption" fontWeight={600} color="text.secondary">
              {fr.history.categoryCoverage}
            </Typography>
            {analysis.by_category.length > 0 ? (
              <Box
                sx={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 160px), 1fr))',
                  gap: 2,
                  mt: 1.25,
                }}
              >
                {analysis.by_category.map((category) => {
                  const categoryPercent = percentFormatter.format(category.coverage);
                  const catLevel = getCoverageLevel(category.coverage);
                  const barColor = levelStyles[catLevel].bar;
                  return (
                    <Box key={category.category}>
                      <Stack direction="row" justifyContent="space-between" spacing={1}>
                        <Typography variant="caption" fontWeight={500} noWrap>
                          {category.category}
                        </Typography>
                        <Typography variant="caption" fontWeight={600} color="text.secondary">
                          {categoryPercent}
                        </Typography>
                      </Stack>
                      <LinearProgress
                        variant="determinate"
                        value={category.coverage * 100}
                        aria-label={fr.history.categoryProgress(category.category, categoryPercent)}
                        sx={{
                          height: 6,
                          mt: 0.75,
                          borderRadius: 99,
                          bgcolor: landingPalette.track,
                          '& .MuiLinearProgress-bar': {
                            borderRadius: 99,
                            bgcolor: barColor,
                          },
                        }}
                      />
                    </Box>
                  );
                })}
              </Box>
            ) : (
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                {fr.history.noCategories}
              </Typography>
            )}
          </Box>
        </ListItemButton>
      </Card>
    </ListItem>
  );
}
