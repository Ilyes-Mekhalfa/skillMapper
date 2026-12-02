/**
 * AnalysisForm — institution metadata + PDF upload + submit button.
 * Enforces anti-duplicate locking via `isLocked` and ref guard,
 * client-side French validation, and 429 countdown.
 */
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import MenuItem from '@mui/material/MenuItem';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';

import { DEFAULT_FIELD_VALUE, FIELD_MAX_LENGTHS, FIELDS } from '@/features/analysis/constants';
import { PdfDropzone } from '@/features/analysis/components/PdfDropzone';
import type { CountdownState } from '@/hooks/useCountdown';
import { formatRetryDelay, rateLimitMessage } from '@/i18n/format';
import { fr } from '@/i18n/fr';

export interface AnalysisFormValues {
  department: string;
  module_name: string;
  academic_year: string;
  file: File | null;
}

export interface AnalysisFormErrors {
  department: string | null;
  module_name: string | null;
  academic_year: string | null;
  file: string | null;
}

interface AnalysisFormProps {
  institutionName: string;
  values: AnalysisFormValues;
  errors: AnalysisFormErrors;
  isLocked: boolean;
  isSubmitting: boolean;
  countdown: CountdownState;
  isDailyLimit: boolean;
  departmentRef: React.RefObject<HTMLInputElement | null>;
  moduleRef: React.RefObject<HTMLInputElement | null>;
  academicYearRef: React.RefObject<HTMLInputElement | null>;
  onChangeField: (field: keyof Omit<AnalysisFormValues, 'file'>, value: string) => void;
  onBlurField: (field: keyof Omit<AnalysisFormValues, 'file'>) => void;
  onFileSelect: (file: File | null, validationError: string | null) => void;
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void;
}

export function AnalysisForm({
  institutionName,
  values,
  errors,
  isLocked,
  isSubmitting,
  countdown,
  isDailyLimit,
  departmentRef,
  moduleRef,
  academicYearRef,
  onChangeField,
  onBlurField,
  onFileSelect,
  onSubmit,
}: AnalysisFormProps) {
  const submitDisabled = isLocked || countdown.isActive;

  return (
    <Box
      component="form"
      noValidate
      onSubmit={onSubmit}
      sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
    >
      {countdown.isActive && (
        <Alert severity="warning" role="status">
          <span aria-hidden="true">
            {isDailyLimit
              ? fr.dashboard.apiErrors.dailyRateLimit(formatRetryDelay(countdown.remainingSeconds))
              : rateLimitMessage(countdown.remainingSeconds)}
          </span>
        </Alert>
      )}

      <Box>
        <Typography variant="caption" color="text.secondary">
          {fr.dashboard.fields.institutionDisplay}
        </Typography>
        <Typography variant="body1">{institutionName}</Typography>
      </Box>

      <TextField
        id="analysis-department"
        inputRef={departmentRef}
        label={fr.dashboard.fields.department}
        value={values.department}
        onChange={(e) => onChangeField('department', e.target.value)}
        onBlur={() => onBlurField('department')}
        disabled={isLocked}
        required
        fullWidth
        error={Boolean(errors.department)}
        helperText={errors.department ?? undefined}
        slotProps={{
          htmlInput: {
            maxLength: FIELD_MAX_LENGTHS.department,
            'aria-invalid': Boolean(errors.department),
          },
        }}
      />

      <TextField
        id="analysis-module"
        inputRef={moduleRef}
        label={fr.dashboard.fields.moduleName}
        value={values.module_name}
        onChange={(e) => onChangeField('module_name', e.target.value)}
        onBlur={() => onBlurField('module_name')}
        disabled={isLocked}
        required
        fullWidth
        error={Boolean(errors.module_name)}
        helperText={errors.module_name ?? undefined}
        slotProps={{
          htmlInput: {
            maxLength: FIELD_MAX_LENGTHS.module_name,
            'aria-invalid': Boolean(errors.module_name),
          },
        }}
      />

      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: '1fr',
          gap: 2,
        }}
      >
        <TextField
          id="analysis-academic-year"
          inputRef={academicYearRef}
          label={fr.dashboard.fields.academicYear}
          value={values.academic_year}
          onChange={(e) => onChangeField('academic_year', e.target.value)}
          onBlur={() => onBlurField('academic_year')}
          disabled={isLocked}
          required
          fullWidth
          error={Boolean(errors.academic_year)}
          helperText={errors.academic_year ?? fr.dashboard.fields.academicYearHelper}
          slotProps={{
            htmlInput: {
              maxLength: FIELD_MAX_LENGTHS.academic_year,
              'aria-invalid': Boolean(errors.academic_year),
            },
          }}
        />

        <TextField
          id="analysis-domain"
          select
          label={fr.dashboard.fields.domain}
          value={DEFAULT_FIELD_VALUE}
          disabled
          fullWidth
        >
          {FIELDS.map((opt) => (
            <MenuItem key={opt.value} value={opt.value} disabled={!opt.enabled}>
              {opt.label}
            </MenuItem>
          ))}
        </TextField>
      </Box>

      <PdfDropzone
        file={values.file}
        error={errors.file}
        disabled={isLocked}
        onFileSelect={onFileSelect}
      />

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
        <Button
          type="submit"
          variant="contained"
          fullWidth
          disabled={submitDisabled}
          startIcon={
            isSubmitting ? <CircularProgress size={18} color="inherit" aria-hidden="true" /> : null
          }
        >
          {isSubmitting ? fr.dashboard.actions.submitting : fr.dashboard.actions.submit}
        </Button>
      </Box>
    </Box>
  );
}
