// src/features/results/components/MissingSkillsTable.tsx
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableContainer from '@mui/material/TableContainer';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import Typography from '@mui/material/Typography';
import ErrorOutlineOutlined from '@mui/icons-material/ErrorOutlineOutlined';
import InfoOutlined from '@mui/icons-material/InfoOutlined';
import ReportProblemOutlined from '@mui/icons-material/ReportProblemOutlined';
import WarningAmberOutlined from '@mui/icons-material/WarningAmberOutlined';

import { landingPalette } from '@/app/theme';
import { fr } from '@/i18n/fr';
import type { MissingSkill, Severity } from '@/types/api';
import { formatPercent, sortMissing } from '../selectors';

function severityChip(severity: Severity) {
  const label = fr.results.severity[severity];
  if (severity === 'critique') {
    return (
      <Chip
        icon={<ErrorOutlineOutlined fontSize="small" />}
        label={label}
        size="small"
        color="error"
        variant="outlined"
        sx={{ bgcolor: landingPalette.roseSoft }}
      />
    );
  }
  if (severity === 'important') {
    return (
      <Chip
        icon={<WarningAmberOutlined fontSize="small" />}
        label={label}
        size="small"
        color="warning"
        variant="outlined"
        sx={{ bgcolor: landingPalette.amberSoft }}
      />
    );
  }
  return (
    <Chip
      icon={<InfoOutlined fontSize="small" />}
      label={label}
      size="small"
      color="info"
      variant="outlined"
      sx={{ bgcolor: landingPalette.primarySoft }}
    />
  );
}

export function MissingSkillsTable({ skills }: { skills: MissingSkill[] }) {
  const sorted = sortMissing(skills);
  return (
    <Box>
      <Stack direction="row" spacing={1.25} alignItems="center" sx={{ mb: 1.5 }}>
        <Box
          aria-hidden="true"
          sx={{
            width: 34,
            height: 34,
            borderRadius: 2,
            bgcolor: landingPalette.roseSoft,
            color: landingPalette.rose,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          <ReportProblemOutlined fontSize="small" />
        </Box>
        <Typography variant="h6" component="h2">
          {fr.results.sections.missing}
        </Typography>
      </Stack>

      {sorted.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {fr.results.empty.missing}
        </Typography>
      ) : (
        <TableContainer
          component={Card}
          variant="outlined"
          sx={{ maxWidth: '100%', borderRadius: 3, borderColor: landingPalette.divider }}
        >
          <Table aria-label={fr.results.sections.missing} size="small">
            <caption>{fr.results.sections.missing}</caption>
            <TableHead>
              <TableRow sx={{ bgcolor: 'background.default' }}>
                <TableCell scope="col">{fr.results.table.skill}</TableCell>
                <TableCell scope="col">{fr.results.table.category}</TableCell>
                <TableCell scope="col" align="right">
                  {fr.results.table.demand}
                </TableCell>
                <TableCell scope="col">{fr.results.table.priority}</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {sorted.map((item) => (
                <TableRow
                  key={`${item.skill}-${item.category}`}
                  hover
                  sx={{ '&:hover': { bgcolor: landingPalette.primarySoft } }}
                >
                  <TableCell sx={{ fontWeight: 600 }}>{item.skill}</TableCell>
                  <TableCell>{item.category}</TableCell>
                  <TableCell align="right" sx={{ fontWeight: 600 }}>
                    {formatPercent(item.demand)}
                  </TableCell>
                  <TableCell>{severityChip(item.severity)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Box>
  );
}
