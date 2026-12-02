import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import { BarChart } from '@mui/x-charts/BarChart';
import { useTheme } from '@mui/material/styles';

import { layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';
import type { CategoryCoverage } from '@/types/api';
import { formatPercent, sortCategories } from '../selectors';

interface CategoryChartProps {
  categories: CategoryCoverage[];
}

export function CategoryChart({ categories }: CategoryChartProps) {
  const theme = useTheme();
  const sorted = sortCategories(categories);
  if (sorted.length === 0) {
    return (
      <Typography variant="body2" color="text.secondary">
        {fr.results.empty.categories}
      </Typography>
    );
  }

  return (
    <Paper
      variant="outlined"
      role="region"
      aria-label={fr.results.sections.categoryCoverage}
      sx={{ p: 2, overflow: 'hidden' }}
    >
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        {fr.results.sections.categoryCoverage}
      </Typography>
      <Box sx={{ width: '100%', minHeight: layoutTokens.chart.minimumHeight }}>
        <BarChart
          layout="horizontal"
          height={Math.max(
            layoutTokens.chart.minimumHeight,
            layoutTokens.chart.rowHeight * sorted.length,
          )}
          skipAnimation
          yAxis={[
            {
              scaleType: 'band',
              data: sorted.map((item) => item.category),
              width: layoutTokens.chart.categoryAxisWidth,
            },
          ]}
          xAxis={[
            {
              min: 0,
              max: 100,
              valueFormatter: (value: number | null) => `${value ?? 0} %`,
            },
          ]}
          series={[
            {
              data: sorted.map((item) => Number((item.coverage * 100).toFixed(1))),
              label: fr.results.kpis.coverage,
              color: theme.palette.primary.main,
            },
          ]}
        />
      </Box>
      <Box component="table" sx={{ width: '100%', mt: 2, borderCollapse: 'collapse' }}>
        <Box component="caption" sx={{ textAlign: 'left' }}>
          {fr.results.chartAlternative}
        </Box>
        <Box component="thead">
          <Box component="tr">
            <Box component="th" scope="col" sx={{ textAlign: 'left', py: 1 }}>
              {fr.results.table.category}
            </Box>
            <Box component="th" scope="col" sx={{ textAlign: 'right', py: 1 }}>
              {fr.results.kpis.coverage}
            </Box>
          </Box>
        </Box>
        <Box component="tbody">
          {sorted.map((item) => (
            <Box component="tr" key={item.category}>
              <Box component="td" sx={{ py: 1, pr: 2 }}>
                {item.category}
              </Box>
              <Box component="td" sx={{ py: 1, textAlign: 'right' }}>
                {formatPercent(item.coverage)}
              </Box>
            </Box>
          ))}
        </Box>
      </Box>
    </Paper>
  );
}
