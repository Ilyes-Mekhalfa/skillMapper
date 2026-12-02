/**
 * PdfDropzone — accessible single-PDF drag-and-drop & file picker.
 * Rejects non-PDF, empty, > 10 MB, or multiple files client-side.
 * Completely disabled (including drop events) when `disabled` is true.
 */
import { useRef, useState } from 'react';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import FormHelperText from '@mui/material/FormHelperText';
import Typography from '@mui/material/Typography';

import { ACCEPTED_PDF_EXT, ACCEPTED_PDF_MIME } from '@/features/analysis/constants';
import { validatePdfFile } from '@/features/analysis/validators';
import { formatFileSize } from '@/i18n/format';
import { fr } from '@/i18n/fr';

interface PdfDropzoneProps {
  file: File | null;
  error: string | null;
  disabled: boolean;
  onFileSelect: (file: File | null, validationError: string | null) => void;
}

export function PdfDropzone({ file, error, disabled, onFileSelect }: PdfDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const openPicker = () => {
    if (disabled) return;
    inputRef.current?.click();
  };

  const processFiles = (files: FileList | null) => {
    if (disabled || !files || files.length === 0) return;
    if (files.length > 1) {
      onFileSelect(null, fr.dashboard.upload.errors.multipleFiles);
      return;
    }
    const picked = files[0] ?? null;
    const validationErr = validatePdfFile(picked);
    if (validationErr) {
      onFileSelect(null, validationErr);
    } else {
      onFileSelect(picked, null);
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (!disabled) {
      setIsDragging(true);
    }
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (disabled) return;
    processFiles(e.dataTransfer.files);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (disabled) return;
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openPicker();
    }
  };

  return (
    <Box>
      <Typography
        variant="subtitle2"
        component="label"
        htmlFor="syllabus-pdf-input"
        sx={{ mb: 1, display: 'block' }}
      >
        {fr.dashboard.upload.label}
      </Typography>

      <input
        ref={inputRef}
        id="syllabus-pdf-input"
        type="file"
        accept={`${ACCEPTED_PDF_EXT},${ACCEPTED_PDF_MIME}`}
        disabled={disabled}
        style={{ display: 'none' }}
        onChange={(e) => {
          processFiles(e.target.files);
          e.target.value = '';
        }}
      />

      <Box
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled}
        aria-label={fr.dashboard.upload.chooseFile}
        onClick={openPicker}
        onKeyDown={handleKeyDown}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        sx={{
          border: 1,
          borderStyle: 'dashed',
          borderColor: error ? 'error.main' : isDragging ? 'primary.main' : 'divider',
          borderRadius: 1,
          p: 3,
          textAlign: 'center',
          bgcolor: isDragging ? 'action.hover' : 'background.paper',
          opacity: disabled ? 0.6 : 1,
          cursor: disabled ? 'not-allowed' : 'pointer',
          '&:focus-visible': {
            outline: '2px solid',
            outlineColor: (currentTheme) => currentTheme.palette.primary.main,
            outlineOffset: 2,
          },
        }}
      >
        {file ? (
          <Box
            sx={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 1 }}
            onClick={(e) => e.stopPropagation()}
          >
            <Box>
              <Typography variant="body1" fontWeight="medium" sx={{ wordBreak: 'break-word' }}>
                {file.name}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {formatFileSize(file.size)}
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
              <Button size="small" variant="outlined" disabled={disabled} onClick={openPicker}>
                {fr.dashboard.upload.replaceFile}
              </Button>
              <Button
                size="small"
                color="inherit"
                disabled={disabled}
                onClick={() => onFileSelect(null, null)}
              >
                {fr.dashboard.upload.removeFile}
              </Button>
            </Box>
          </Box>
        ) : (
          <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 1 }}>
            <Typography variant="body2" color="text.secondary">
              {fr.dashboard.upload.dropPrompt}
            </Typography>
            <Button variant="outlined" size="small" disabled={disabled} tabIndex={-1}>
              {fr.dashboard.upload.chooseFile}
            </Button>
            <Typography variant="caption" color="text.secondary">
              {fr.dashboard.upload.maxSizeHint}
            </Typography>
          </Box>
        )}
      </Box>

      {error && (
        <FormHelperText error sx={{ mt: 1 }}>
          {error}
        </FormHelperText>
      )}
    </Box>
  );
}
