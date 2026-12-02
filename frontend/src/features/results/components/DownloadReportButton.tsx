// src/features/results/components/DownloadReportButton.tsx
import { useRef, useState } from 'react';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import PictureAsPdfOutlined from '@mui/icons-material/PictureAsPdfOutlined';

import { downloadReport } from '@/api/analyses';
import { ApiError } from '@/api/errors';
import { landingPalette, visuallyHiddenSx } from '@/app/theme';
import { fr } from '@/i18n/fr';
import { fallbackReportFilename } from '../selectors';

interface DownloadReportButtonProps {
  id: string;
  moduleName: string;
}

export function DownloadReportButton({ id, moduleName }: DownloadReportButtonProps) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState('');
  const lockRef = useRef(false);

  const handleDownload = async () => {
    if (lockRef.current) return;
    lockRef.current = true;
    setDownloading(true);
    setError(null);
    setAnnouncement(fr.results.downloadStarted);

    let objectUrl: string | null = null;
    try {
      const report = await downloadReport(id);
      objectUrl = URL.createObjectURL(report.blob);
      const anchor = document.createElement('a');
      anchor.href = objectUrl;
      anchor.download = report.filename ?? fallbackReportFilename(moduleName);
      anchor.hidden = true;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      setAnnouncement(fr.results.downloadFinished);
    } catch (caught: unknown) {
      let message: string = fr.results.downloadFailed;
      if (caught instanceof ApiError) {
        if (caught.status === 404) message = fr.results.reportMissing;
        else if (caught.status === 409) message = fr.results.reportNotReady;
        else if (caught.status === 429) {
          message =
            caught.retryAfterSeconds !== null
              ? fr.results.rateLimit(
                  new Intl.NumberFormat('fr-FR').format(caught.retryAfterSeconds),
                )
              : fr.results.downloadFailed;
        } else if (caught.status !== null && caught.status >= 500) {
          message = fr.results.downloadFailed;
        } else if (caught.isNetworkError || caught.isTimeout) {
          message = fr.results.downloadFailed;
        } else if (caught.code === 'INVALID_REPORT_RESPONSE') {
          message = fr.results.downloadFailed;
        }
      }
      setError(message);
      setAnnouncement(message);
    } finally {
      if (objectUrl) {
        window.setTimeout(() => URL.revokeObjectURL(objectUrl as string), 0);
      }
      lockRef.current = false;
      setDownloading(false);
    }
  };

  return (
    <Box sx={{ minWidth: { xs: '100%', sm: 'auto' } }}>
      <Box component="span" role="status" aria-live="polite" sx={visuallyHiddenSx}>
        {announcement}
      </Box>
      <Button
        variant="contained"
        startIcon={
          downloading ? (
            <CircularProgress size={18} color="inherit" aria-hidden="true" />
          ) : (
            <PictureAsPdfOutlined fontSize="small" aria-hidden="true" />
          )
        }
        onClick={() => {
          void handleDownload();
        }}
        disabled={downloading}
        sx={{ width: { xs: '100%', sm: 'auto' } }}
      >
        {downloading ? fr.results.downloading : fr.results.download}
      </Button>
      {error && (
        <Alert
          severity="error"
          role="alert"
          sx={{
            mt: 1,
            borderRadius: 2,
            bgcolor: landingPalette.roseSoft,
            border: 1,
            borderColor: 'error.light',
          }}
        >
          {error}
        </Alert>
      )}
    </Box>
  );
}
