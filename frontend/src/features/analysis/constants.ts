/**
 * Constants and domain configuration for the analysis dashboard.
 */
import { fr } from '@/i18n/fr';

export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024; // 10 MB (spec §6)
export const ACCEPTED_PDF_MIME = 'application/pdf';
export const ACCEPTED_PDF_EXT = '.pdf';

/** Polling interval: 2 s (30 req/min, within the 60 req/min user_default budget). */
export const POLL_INTERVAL_MS = 2_000;
export const MAX_CONSECUTIVE_POLL_ERRORS = 3;
export const DEFAULT_RATE_LIMIT_SECONDS = 60;

export const FIELD_MAX_LENGTHS = {
  department: 200,
  module_name: 200,
  academic_year: 9,
} as const;

/** Academic year pattern: YYYY-YYYY (consecutive years validated in form). */
export const ACADEMIC_YEAR_PATTERN = /^(\d{4})-(\d{4})$/;

export interface DomainFieldOption {
  value: string;
  label: string;
  enabled: boolean;
}

/**
 * Extensible domain list (spec §12).
 * MVP renders it disabled with "Informatique" preselected.
 */
export const FIELDS: readonly DomainFieldOption[] = [
  { value: 'it', label: fr.dashboard.fields.it, enabled: true },
] as const;

export const DEFAULT_FIELD_VALUE = 'it';
