import Chip from '@mui/material/Chip';
import Paper from '@mui/material/Paper';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableContainer from '@mui/material/TableContainer';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import Typography from '@mui/material/Typography';

import { fr } from '@/i18n/fr';
import type { MissingSkill, Severity } from '@/types/api';
import { formatPercent, sortMissing } from '../selectors';

function severityChip(severity: Severity) {
  const label = fr.results.severity[severity];
  const color = severity === 'critique' ? 'error' : severity === 'important' ? 'warning' : 'info';
  return <Chip label={label} size="small" color={color} />;
}

export function MissingSkillsTable({ skills }: { skills: MissingSkill[] }) {
  const sorted = sortMissing(skills);
  return (
    <>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        {fr.results.sections.missing}
      </Typography>
      {sorted.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {fr.results.empty.missing}
        </Typography>
      ) : (
        <TableContainer component={Paper} variant="outlined" sx={{ maxWidth: '100%' }}>
          <Table aria-label={fr.results.sections.missing} size="small">
            <caption>{fr.results.sections.missing}</caption>
            <TableHead>
              <TableRow>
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
                <TableRow key={`${item.skill}-${item.category}`} hover>
                  <TableCell>{item.skill}</TableCell>
                  <TableCell>{item.category}</TableCell>
                  <TableCell align="right">{formatPercent(item.demand)}</TableCell>
                  <TableCell>{severityChip(item.severity)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </>
  );
}
