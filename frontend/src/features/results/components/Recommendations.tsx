import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

import { fr } from '@/i18n/fr';

export function Recommendations({ recommendations }: { recommendations: string[] }) {
  return (
    <>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        {fr.results.sections.recommendations}
      </Typography>
      {recommendations.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          {fr.results.empty.recommendations}
        </Typography>
      ) : (
        <Box component="ol" sx={{ m: 0, pl: 3 }}>
          {recommendations.map((item, index) => (
            <li key={`${index}-${item}`}>
              <Typography variant="body2" sx={{ mb: 1 }}>
                {item}
              </Typography>
            </li>
          ))}
        </Box>
      )}
    </>
  );
}
