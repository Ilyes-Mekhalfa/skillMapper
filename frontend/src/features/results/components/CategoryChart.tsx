// src/features/results/components/CategoryChart.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import BarChartOutlined from '@mui/icons-material/BarChartOutlined';
import { BarChart } from '@mui/x-charts/BarChart';

import { landingPalette, layoutTokens } from '@/app/theme';
import { fr } from '@/i18n/fr';
import type { CategoryCoverage } from '@/types/api';
import { formatPercent, sortCategories } from '../selectors';

interface CategoryChartProps {
  categories: CategoryCoverage[];
}

export function CategoryChart({ categories }: CategoryChartProps) {
  const sorted = sortCategories(categories);
  if (sorted.length === 0) {
    return (
      <Typography variant="body2" color="text.secondary">
        {fr.results.empty.categories}
      </Typography>
    );
  }

  return (
    <Card
      variant="outlined"
      role="region"
      aria-label={fr.results.sections.categoryCoverage}
      sx={{
        borderRadius: 3,
        borderColor: landingPalette.divider,
        overflow: 'hidden',
      }}
    >
      <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
        <Stack direction="row" spacing={1.25} alignItems="center" sx={{ mb: 2 }}>
          <Box
            aria-hidden="true"
            sx={{
              width: 36,
              height: 36,
              borderRadius: 2,
              bgcolor: landingPalette.primarySoft,
              color: landingPalette.primaryVibrant,
              display: 'grid',
              placeItems: 'center',
            }}
          >
            <BarChartOutlined fontSize="small" />
          </Box>
          <Typography variant="h6" component="h2">
            {fr.results.sections.categoryCoverage}
          </Typography>
        </Stack>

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
                color: landingPalette.teal,
              },
            ]}
          />
        </Box>

        <Box
          component="table"
          sx={{
            width: '100%',
            mt: 2.5,
            borderCollapse: 'collapse',
            '& th, & td': {
              borderBottom: `1px solid ${landingPalette.divider}`,
              fontSize: '0.875rem',
            },
          }}
        >
          <Box component="caption" sx={{ textAlign: 'left', pb: 1, fontWeight: 600 }}>
            {fr.results.chartAlternative}
          </Box>
          <Box component="thead">
            <Box component="tr" sx={{ bgcolor: 'background.default' }}>
              <Box component="th" scope="col" sx={{ textAlign: 'left', py: 1, px: 1.5 }}>
                {fr.results.table.category}
              </Box>
              <Box component="th" scope="col" sx={{ textAlign: 'right', py: 1, px: 1.5 }}>
                {fr.results.kpis.coverage}
              </Box>
            </Box>
          </Box>
          <Box component="tbody">
            {sorted.map((item) => (
              <Box component="tr" key={item.category}>
                <Box component="td" sx={{ py: 1, px: 1.5, pr: 2 }}>
                  {item.category}
                </Box>
                <Box component="td" sx={{ py: 1, px: 1.5, textAlign: 'right', fontWeight: 600 }}>
                  {formatPercent(item.coverage)}
                </Box>
              </Box>
            ))}
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
}
