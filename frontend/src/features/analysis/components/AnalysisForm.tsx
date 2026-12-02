import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import InputAdornment from '@mui/material/InputAdornment';
import MenuItem from '@mui/material/MenuItem';
import TextField from '@mui/material/TextField';
import ApartmentOutlined from '@mui/icons-material/ApartmentOutlined';
import ArrowForwardOutlined from '@mui/icons-material/ArrowForwardOutlined';
import CalendarMonthOutlined from '@mui/icons-material/CalendarMonthOutlined';
import CategoryOutlined from '@mui/icons-material/CategoryOutlined';
import MenuBookOutlined from '@mui/icons-material/MenuBookOutlined';

import { landingPalette } from '@/app/theme';
import { InstitutionBanner } from '@/features/analysis/components/InstitutionBanner';
import { PdfDropzone } from '@/features/analysis/components/PdfDropzone';
import { DEFAULT_FIELD_VALUE, FIELD_MAX_LENGTHS, FIELDS } from '@/features/analysis/constants';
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

const fieldSx = {
  '& .MuiOutlinedInput-root': {
    borderRadius: 2.5,
    bgcolor: 'background.paper',
    transition: 'border-color 160ms ease, box-shadow 160ms ease',
    '&:hover:not(.Mui-disabled) .MuiOutlinedInput-notchedOutline': {
      borderColor: landingPalette.primaryVibrant,
    },
  },
} as const;

export function AnalysisForm({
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
      sx={{ display: 'flex', flexDirection: 'column', gap: 2.25 }}
    >
      {countdown.isActive && (
        <Alert
          severity="warning"
          role="status"
          sx={{
            borderRadius: 2.5,
            bgcolor: landingPalette.amberSoft,
            border: 1,
            borderColor: 'warning.light',
          }}
        >
          <span aria-hidden="true">
            {isDailyLimit
              ? fr.dashboard.apiErrors.dailyRateLimit(formatRetryDelay(countdown.remainingSeconds))
              : rateLimitMessage(countdown.remainingSeconds)}
          </span>
        </Alert>
      )}

      <InstitutionBanner institutionName={"The Higher School Of Computer Science, Sidi Bel Abbes"} />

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
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <ApartmentOutlined
                  fontSize="small"
                  aria-hidden="true"
                  sx={{ color: errors.department ? 'error.main' : 'text.secondary' }}
                />
              </InputAdornment>
            ),
          },
        }}
        sx={fieldSx}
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
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <MenuBookOutlined
                  fontSize="small"
                  aria-hidden="true"
                  sx={{ color: errors.module_name ? 'error.main' : 'text.secondary' }}
                />
              </InputAdornment>
            ),
          },
        }}
        sx={fieldSx}
      />

      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' },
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
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <CalendarMonthOutlined
                    fontSize="small"
                    aria-hidden="true"
                    sx={{ color: errors.academic_year ? 'error.main' : 'text.secondary' }}
                  />
                </InputAdornment>
              ),
            },
          }}
          sx={fieldSx}
        />

        <TextField
          id="analysis-domain"
          select
          label={fr.dashboard.fields.domain}
          value={DEFAULT_FIELD_VALUE}
          disabled
          fullWidth
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <CategoryOutlined fontSize="small" aria-hidden="true" sx={{ color: 'text.secondary' }} />
                </InputAdornment>
              ),
            },
          }}
          sx={fieldSx}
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

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, pt: 0.5 }}>
        <Button
          type="submit"
          variant="contained"
          size="large"
          fullWidth
          disabled={submitDisabled}
          startIcon={
            isSubmitting ? <CircularProgress size={18} color="inherit" aria-hidden="true" /> : null
          }
          endIcon={
            !isSubmitting ? <ArrowForwardOutlined fontSize="small" aria-hidden="true" /> : null
          }
        >
          {isSubmitting ? fr.dashboard.actions.submitting : fr.dashboard.actions.submit}
        </Button>
      </Box>
    </Box>
  );
}
